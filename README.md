# AI Stock Tracker

An AI-powered investing research platform — company dashboards, a transparent
10-factor stock score, **grounded** AI analysis (every claim cited, every gap
declared), a price/fundamentals disconnect screener, portfolio builder,
alerts, and research chat. Built to compete with Morningstar, Simply Wall St
and Seeking Alpha on the strength of due-diligence-grade honesty: the AI
never fills evidence gaps with plausible-sounding inventions.

## Repository map

```
backend/            FastAPI app (Python 3.11+)
  app/data/         provider abstraction: sample data (default) + yfinance
  app/scoring/      deterministic 10-factor score engine
  app/ai/           Claude-powered analysis & chat (grounding contract)
  app/portfolio/    allocation builder with quality floor + caps
  app/screener.py   price/fundamentals disconnect screen
  app/alerts.py     alert rules engine
  tests/            pytest suite (8 tests, all passing)
frontend/           Next.js 14 app (6 pages, builds clean)
docs/               PRD, architecture, DB schema, API spec, scoring
                    methodology, wireframes, roadmap, monetisation
```

## Quickstart

```bash
# Backend (sample data, no keys needed)
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload          # http://localhost:8000/docs

# Frontend
cd frontend
npm install
npm run dev                             # http://localhost:3000

# Tests
cd backend && pytest
```

### Enable live data and AI

```bash
export DATA_PROVIDER=yfinance           # free live prices/fundamentals (ASX via .AX)
export ANTHROPIC_API_KEY=sk-ant-...     # enables /analysis, /explain, /chat
```

Without an API key, AI endpoints return a structured explanation instead of
failing — everything else works offline on the bundled sample universe
(realistic but illustrative figures; not live market data).

## What to read first

1. `docs/01-PRD.md` — product scope and success metrics
2. `docs/05-scoring-methodology.md` — how the 0–100 score is built and defended
3. `docs/02-architecture.md` — stack recommendation, data providers, AI costs, timeline
4. `docs/07-roadmap.md` — what's shipped (MVP) vs Phase 1–3 vs V2

## Design principles

1. **Deterministic score, AI narrative.** The number is reproducible math;
   the LLM explains and contextualises but cannot move it.
2. **Data gaps are product.** Missing inputs are named in score explanations,
   AI reports (`data_gaps`), the screener (`skipped`), and alerts
   (`inactive_alert_types`) — never silently absent.
3. **Grounding contract.** AI may only assert what the injected sources
   support, must cite them per section, and is schema-forced to do so.
4. **Evidence, not advice.** The AI presents the case for and against and
   names the judgement the investor must make; it never issues buy/sell
   instructions.

## Disclaimer

General information only — not personal financial advice. Sample data is
illustrative, not current market data.
