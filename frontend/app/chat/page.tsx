"use client";

import { useState } from "react";
import { apiPost } from "@/lib/api";

type Msg = { role: "user" | "assistant"; content: string };

const SUGGESTIONS = [
  "Should I buy CSL?",
  "Compare CSL.AX vs MSFT",
  "Explain IDP Education's latest results",
  "Why is IEL.AX falling while profits grow?",
];

export default function ChatPage() {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  async function send(text?: string) {
    const content = (text ?? input).trim();
    if (!content || busy) return;
    const next: Msg[] = [...messages, { role: "user", content }];
    setMessages(next);
    setInput("");
    setBusy(true);
    try {
      const res = await apiPost<any>("/chat", { messages: next });
      setMessages([
        ...next,
        {
          role: "assistant",
          content: res.reply ?? res.hint ?? res.error ?? "No reply.",
        },
      ]);
    } catch (e) {
      setMessages([...next, { role: "assistant", content: `Error: ${e}` }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <h1>AI research chat</h1>
      <p className="sub">
        Grounded in platform data only — the assistant cites what it knows and
        flags what it doesn&apos;t. Requires ANTHROPIC_API_KEY on the backend.
      </p>
      <div style={{ marginBottom: 14 }}>
        {SUGGESTIONS.map((s) => (
          <button key={s} onClick={() => send(s)} disabled={busy}
            style={{ marginRight: 8, marginBottom: 8, background: "var(--panel)",
                     border: "1px solid var(--border)" }}>
            {s}
          </button>
        ))}
      </div>
      {messages.map((m, i) => (
        <div key={i} className={`chat-msg ${m.role === "user" ? "chat-user" : "chat-ai"}`}>
          <b>{m.role === "user" ? "You" : "Analyst"}</b>
          <div>{m.content}</div>
        </div>
      ))}
      <div style={{ display: "flex", gap: 10, marginTop: 14 }}>
        <input
          value={input}
          placeholder="Ask about any covered company…"
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
        />
        <button onClick={() => send()} disabled={busy}>
          {busy ? "…" : "Send"}
        </button>
      </div>
    </>
  );
}
