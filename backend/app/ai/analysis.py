"""AI analysis — grounded generation with explicit gap identification.

Core rule, enforced in the system prompt AND the output schema: the model may
only make claims supported by the structured data and source documents we
inject into the prompt (financials, announcements, the deterministic score).
Anything it cannot support must go into `data_gaps`, not into the narrative.

Every section carries `sources` (which injected documents supported it), so
the UI can render citations, and a compliance reviewer can audit any claim.

Model choice: claude-opus-4-8 for analysis depth; the fast model handles
high-volume summarisation (alerts). Prompt caching keeps the per-report cost
low because the system prompt and company payload are stable across the
sections generated in one run.
"""
from __future__ import annotations

import json
from dataclasses import asdict

from ..config import settings
from ..data.provider import CompanySnapshot
from ..scoring.engine import StockScore

SYSTEM_PROMPT = """You are the research engine of an investing platform used by \
experienced, long-term investors (the reference user is a Chartered Accountant \
with financial due diligence experience who favours quality companies: strong \
cash flow, high ROIC, reasonable valuations).

NON-NEGOTIABLE GROUNDING RULES:
1. Use ONLY the structured data and source documents provided in the user \
message. Do not use your general knowledge of the company for any factual \
claim (figures, guidance, events, management names, market share).
2. Every factual claim must be attributable to a provided source. Cite the \
source ids you relied on in each section's `sources` array.
3. If the provided data is insufficient for a section, say so briefly in the \
section text and add a precise entry to `data_gaps` describing what document \
or dataset would be needed (e.g. "FY24 annual report segment note", "5-year \
insider transaction history"). NEVER fill gaps with plausible-sounding \
invented specifics.
4. General analytical reasoning (e.g. "high leverage increases refinancing \
risk") is allowed and does not need a source; specific facts do.
5. This is research, not personal financial advice. Do not give buy/sell \
instructions; present evidence and let the investor decide. Note this once in \
the disclaimer field, not in every section.
6. Write plainly and quantitatively, like a good sell-side initiation note \
with the fluff removed."""

_SECTION = {
    "type": "object",
    "properties": {
        "text": {"type": "string"},
        "sources": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["text", "sources"],
    "additionalProperties": False,
}
_S = _SECTION

ANALYSIS_SCHEMA = {
    "type": "object",
    "properties": {
        "investment_summary": _S,
        "bull_case": _S,
        "bear_case": _S,
        "key_risks": _S,
        "competitive_advantages": _S,
        "industry_outlook": _S,
        "valuation_summary": _S,
        "management_assessment": _S,
        "data_gaps": {"type": "array", "items": {"type": "string"}},
        "disclaimer": {"type": "string"},
    },
    "required": [
        "investment_summary", "bull_case", "bear_case", "key_risks",
        "competitive_advantages", "industry_outlook", "valuation_summary",
        "management_assessment", "data_gaps", "disclaimer",
    ],
    "additionalProperties": False,
}


def _company_payload(c: CompanySnapshot, score: StockScore) -> str:
    """Serialize everything the model is allowed to know, with source ids."""
    sources = [
        {"id": "fundamentals", "type": "structured_data",
         "description": "financial history and current metrics",
         "data": {k: v for k, v in asdict(c).items() if k != "announcements"}},
        {"id": "stock_score", "type": "structured_data",
         "description": "deterministic 10-factor quality score",
         "data": score.as_dict()},
    ]
    for i, a in enumerate(c.announcements):
        sources.append({"id": f"announcement_{i}", "type": a.get("type", "announcement"),
                        "date": a.get("date"), "title": a.get("title"),
                        "content": a.get("summary")})
    return json.dumps(sources, default=str)


def generate_analysis(c: CompanySnapshot, score: StockScore) -> dict:
    """Full 8-section research report. Requires ANTHROPIC_API_KEY."""
    if not settings.ANTHROPIC_API_KEY:
        return _no_key_response()

    import anthropic

    client = anthropic.Anthropic()
    user_msg = (
        f"Produce the research report for {c.name} ({c.ticker}).\n\n"
        f"SOURCES (the only permitted factual basis):\n{_company_payload(c, score)}"
    )
    with client.messages.stream(
        model=settings.ANALYSIS_MODEL,
        max_tokens=16000,
        system=[{"type": "text", "text": SYSTEM_PROMPT,
                 "cache_control": {"type": "ephemeral"}}],
        output_config={"format": {"type": "json_schema", "schema": ANALYSIS_SCHEMA}},
        messages=[{"role": "user", "content": user_msg}],
    ) as stream:
        msg = stream.get_final_message()
    if msg.stop_reason == "refusal":
        return {"error": "analysis declined by safety system", "data_gaps": []}
    text = next(b.text for b in msg.content if b.type == "text")
    return json.loads(text)


def explain_price_disconnect(c: CompanySnapshot, metrics: dict) -> dict:
    """Explain why price fell while revenue/profit rose, using announcements.

    `metrics` carries the screener's computed figures (price change, revenue
    and profit growth) so the explanation and the screen never disagree.
    """
    if not settings.ANTHROPIC_API_KEY:
        return _no_key_response()

    import anthropic

    client = anthropic.Anthropic()
    schema = {
        "type": "object",
        "properties": {
            "explanation": {"type": "string"},
            "drivers": {"type": "array", "items": {"type": "string"}},
            "sources": {"type": "array", "items": {"type": "string"}},
            "data_gaps": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["explanation", "drivers", "sources", "data_gaps"],
        "additionalProperties": False,
    }
    user_msg = (
        f"{c.name} ({c.ticker}) shows a price/fundamentals disconnect: "
        f"share price {metrics['price_change_1y']:+.1%} over 12 months while "
        f"revenue grew {metrics['revenue_growth']:+.1%} and net profit "
        f"{metrics['profit_growth']:+.1%} (latest FY vs prior). Using ONLY the "
        f"sources below (company announcements and reported figures), explain "
        f"the most likely reasons for the disconnect — e.g. guidance downgrades, "
        f"regulatory/policy changes, margin outlook, multiple de-rating from a "
        f"high starting valuation, sector rotation evidenced in the documents. "
        f"List concrete drivers, cite sources, and record what you could not "
        f"determine in data_gaps.\n\nSOURCES:\n"
        + json.dumps({
            "fundamentals": {k: v for k, v in asdict(c).items()
                             if k != "announcements"},
            "announcements": c.announcements,
        }, default=str)
    )
    msg = client.messages.create(
        model=settings.ANALYSIS_MODEL,
        max_tokens=4000,
        system=[{"type": "text", "text": SYSTEM_PROMPT,
                 "cache_control": {"type": "ephemeral"}}],
        output_config={"format": {"type": "json_schema", "schema": schema}},
        messages=[{"role": "user", "content": user_msg}],
    )
    if msg.stop_reason == "refusal":
        return {"error": "analysis declined by safety system"}
    text = next(b.text for b in msg.content if b.type == "text")
    return json.loads(text)


def _no_key_response() -> dict:
    return {
        "error": "ANTHROPIC_API_KEY not configured",
        "hint": "Set the ANTHROPIC_API_KEY environment variable to enable AI "
                "analysis. All non-AI endpoints (dashboard, score, screener, "
                "portfolio) work without it.",
        "data_gaps": ["AI analysis unavailable: no API key configured"],
    }
