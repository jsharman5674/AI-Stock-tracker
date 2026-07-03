# Development Roadmap

## MVP — shipped in this repository

Runnable today with zero keys (sample data) and production-pointable via env
vars (`DATA_PROVIDER=yfinance`, `ANTHROPIC_API_KEY=...`).

| Area | Delivered |
|---|---|
| Company dashboard | Price/momentum, 5-yr statements, growth, EBITDA, EPS, FCF, ROE, ROIC, debt ratios, insider & institutional ownership, announcements |
| AI Stock Score | 10 deterministic factors /100, per-factor explanations, data-gap surfacing, confidence rating; 8 passing tests |
| Disconnect screener | Falling price + rising revenue & profit; AI explanation endpoint grounded in announcements |
| AI analysis | 8-section report, structured-output enforced citations + data_gaps |
| Portfolio builder | Quality floor, position/sector caps (joint-feasibility safe), expected return, risk proxy, sector/country/dividend breakdowns |
| Alerts | 6 rule types live; 2 declared inactive pending data feeds |
| AI chat | Grounded chat with ticker detection and evidence-not-advice framing |
| Frontend | Next.js 14, 6 pages, builds clean, end-to-end verified against the API |

## Phase 1 (weeks 1–8): production foundations

- Postgres persistence per `03-database-schema.md`; ingestion workers (Celery)
- EODHD adapter (prices + fundamentals, ASX300 + S&P500 universe)
- Supabase auth, watchlists, saved portfolios
- Deploy: Vercel + Railway + Neon; CI runs backend tests + frontend build
- **Exit criteria:** 500-company universe refreshed nightly; signup → watchlist → dashboard journey live

## Phase 2 (weeks 9–16): AI depth — the differentiator

- ASX announcements ingestion (PDF → text → Haiku classification/summary)
- Annual report ingestion (long-context Opus over full filings)
- Report persistence + citation UI (source chips per paragraph)
- Insider transactions: SEC Form 4 (US) + Appendix 3Y parsing (ASX) → activates real insider-buying factor & alerts
- AI eval suite in CI: hallucination probes, citation coverage, golden reports
- **Exit criteria:** every factual sentence in a report clickable to its source

## Phase 3 (weeks 17–24): alerts, portfolio v2, launch

- Scheduled alert engine + email/push delivery + per-user subscriptions
- Consensus estimates feed (activates earnings-surprise alerts + real revisions factor)
- Portfolio v2: Ledoit-Wolf shrinkage covariance, max-Sharpe with same caps, franking-credit awareness for AU investors
- Stripe billing, tier gating, compliance/legal review, marketing site
- **Exit criteria:** paid launch

## Version 2 (months 7–18)

| Theme | Items |
|---|---|
| Coverage | Full ASX + US + NZX/LSE; ETFs; point-in-time backtest data |
| Research | Score backtest published; sector-relative valuation overlay; thesis tracker (user thesis vs subsequent results — "was I right?") |
| AI | Chat streaming; portfolio-level AI review ("stress my portfolio"); earnings-call ingestion; multi-company thematic reports |
| Alerts | Credit ratings feed; announcement-driven real-time alerts (price-sensitive flag) |
| Portfolio | Tax/franking optimisation, DRP modelling, rebalancing suggestions with turnover budget |
| Platform | Mobile PWA; adviser edition (multi-client, compliance exports); public API |

## Team & budget assumption

2 senior engineers + 1 designer/PM through month 6 (≈A$60–90k/mo fully
loaded), infra + data ≈ US$700/mo rising with usage. Seed budget to paid
launch ≈ **A$450–600k**.
