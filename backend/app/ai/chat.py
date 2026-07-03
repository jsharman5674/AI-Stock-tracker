"""AI chat — conversational research over the same grounded context.

Supported intents (all fulfilled with injected platform data, same grounding
rules as analysis.py):
- "Should I buy X?"            → evidence summary, never an instruction
- "Compare A vs B"             → side-by-side on the injected fundamentals
- "Explain this earnings report / annual report" → uses announcements payload
- "Summarise today's news"     → uses announcements; flags recency gaps

The API is stateless; the client sends conversation history each turn.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict

from ..config import settings
from ..data.provider import DataProvider

CHAT_SYSTEM = """You are the research assistant of an AI investing platform. \
The user is a sophisticated long-term investor (Chartered Accountant, prefers \
quality: strong cash flow, high ROIC, reasonable valuations).

Rules:
1. Ground every factual claim in the COMPANY DATA block injected into the \
conversation. If asked about a company or period not covered there, say what \
is missing rather than answering from memory.
2. You may reason analytically and compare companies, but label opinion as \
opinion.
3. Never give personal financial advice or buy/sell instructions. For \
"should I buy" questions: lay out the evidence for and against, reference the \
stock score factors, and end with the key judgement the investor must make \
themselves.
4. Be concise and quantitative. Tables are welcome for comparisons.
5. If data in the block is from the sample dataset, remind the user it is \
illustrative."""

_TICKER_RE = re.compile(r"\b[A-Z]{1,5}(?:\.AX)?\b")


def _detect_tickers(text: str, provider: DataProvider) -> list[str]:
    known = set(provider.list_tickers())
    hits = []
    for m in _TICKER_RE.findall(text.upper()):
        for cand in (m, f"{m}.AX"):
            if cand in known and cand not in hits:
                hits.append(cand)
    # also match by company name
    for t in known:
        c = provider.get_company(t)
        if c and c.name.split()[0].lower() in text.lower() and t not in hits:
            hits.append(t)
    return hits[:4]


def chat(messages: list[dict], provider: DataProvider) -> dict:
    """messages: [{role: user|assistant, content: str}, ...]"""
    if not settings.ANTHROPIC_API_KEY:
        return {"error": "ANTHROPIC_API_KEY not configured",
                "reply": "AI chat requires an Anthropic API key. All other "
                         "endpoints work without it."}

    import anthropic
    from ..scoring.engine import compute_score

    latest_user = next((m["content"] for m in reversed(messages)
                        if m["role"] == "user"), "")
    tickers = _detect_tickers(latest_user, provider)

    context_blocks = []
    for t in tickers:
        c = provider.get_company(t)
        if not c:
            continue
        context_blocks.append({
            "ticker": t,
            "fundamentals": {k: v for k, v in asdict(c).items()
                             if k != "announcements"},
            "announcements": c.announcements,
            "stock_score": compute_score(c).as_dict(),
        })

    context = (
        "COMPANY DATA (sole permitted factual basis):\n"
        + json.dumps(context_blocks, default=str)
        if context_blocks else
        "COMPANY DATA: none matched this question. Tell the user which "
        "tickers are covered: " + ", ".join(provider.list_tickers())
    )

    client = anthropic.Anthropic()
    api_messages = list(messages)
    # Inject context into the final user turn rather than the system prompt so
    # the cached system prefix stays byte-stable across users.
    api_messages[-1] = {
        "role": "user",
        "content": f"{context}\n\nUSER QUESTION:\n{latest_user}",
    }
    with client.messages.stream(
        model=settings.ANALYSIS_MODEL,
        max_tokens=16000,
        system=[{"type": "text", "text": CHAT_SYSTEM,
                 "cache_control": {"type": "ephemeral"}}],
        messages=api_messages,
    ) as stream:
        msg = stream.get_final_message()
    if msg.stop_reason == "refusal":
        return {"reply": "That request was declined by the safety system.",
                "tickers_used": tickers}
    reply = "".join(b.text for b in msg.content if b.type == "text")
    return {"reply": reply, "tickers_used": tickers}
