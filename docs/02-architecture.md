# Technical Architecture

## 1. Recommended stack (and why)

| Layer | Choice | Rationale |
|---|---|---|
| Frontend | **Next.js 14 (React, TypeScript)** on Vercel | Server components for fast data-heavy pages, easy SEO for public company pages (acquisition channel), huge hiring pool |
| API | **FastAPI (Python 3.11+)** | Python owns the financial-data ecosystem (pandas, yfinance) and the AI SDKs; FastAPI gives typed contracts + OpenAPI docs for free |
| Workers | **Celery + Redis** (V2) | Scheduled ingestion, alert evaluation, async AI report jobs |
| Database | **PostgreSQL 16** (+ TimescaleDB extension for prices) | Relational fits fundamentals; Timescale handles price series without a second store |
| Cache | **Redis** | Dashboard payloads, score cache, rate limiting |
| AI | **Claude API (Anthropic)** | Best-in-class long-context grounded reasoning; structured outputs enforce the citation schema |
| Auth | **Supabase Auth** (or Clerk) | Email+OAuth+MFA out of the box; row-level security pairs with Postgres |
| Hosting | **Vercel** (frontend) + **Railway/Fly.io** (API+workers) + **Neon/Supabase** (Postgres) | Zero-ops at MVP scale; clean migration path to AWS (ECS/RDS) at ~50k users |
| Observability | Sentry + Grafana Cloud | Error and cost tracking (AI spend per feature is a first-class metric) |

```
Browser ── Next.js (Vercel) ── FastAPI (Railway) ──┬── PostgreSQL (+Timescale)
                                                    ├── Redis (cache/queue)
                                                    ├── Celery workers ── data providers
                                                    └── Claude API (analysis/chat)
```

## 2. Data providers

| Need | MVP (free/cheap) | V2 (production-grade) |
|---|---|---|
| Prices (EOD, ASX+US) | yfinance | **EODHD** (~US$80/mo All-World) |
| Fundamentals (5yr statements) | yfinance (limited) | EODHD Fundamentals / **Financial Modeling Prep** (~US$50–150/mo) |
| ASX announcements (AI grounding) | manual/sample | **ASX announcements API / Markit Digital**, or scrape+parse PDFs (~$0–500/mo) |
| Insider transactions | US: SEC Form 4 (free) | ASX: Appendix 3Y parsing from announcements feed |
| Consensus estimates & revisions | — (declared gap) | Visible Alpha / Refinitiv / FactSet (US$1k+/mo — gate behind revenue) |
| Credit ratings | — (declared gap) | S&P/Moody's feeds (V2+, enterprise pricing) |

The provider abstraction (`backend/app/data/provider.py`) means each upgrade
is a new adapter, not a rewrite. Missing fields flow through as `None` and
surface as scored data gaps — this is a product feature, keep it.

## 3. AI architecture

| Task | Model | Cost control |
|---|---|---|
| Research reports, disconnect explanations, chat | `claude-opus-4-8` ($5/$25 per MTok) | Prompt caching: the system prompt + company payload are cached across the 8 sections and follow-up chat (~90% input savings on cache reads) |
| Alert summaries, announcement classification | `claude-haiku-4-5` ($1/$5 per MTok) | Batch API for overnight jobs = 50% off |
| Nightly batch re-analysis of the universe | Opus via **Batch API** | 50% discount; results within hours is fine overnight |

**Grounding pipeline** (implemented in `backend/app/ai/analysis.py`):
1. Assemble source payload: structured fundamentals + deterministic score + announcement texts, each with a source id.
2. System prompt forbids outside knowledge for factual claims; requires per-section `sources` and a `data_gaps` array (enforced by a JSON schema via structured outputs).
3. Store payload + output + model + prompt version for audit (V2: `ai_reports` table).
4. Eval suite in CI: golden companies with known-answer checks + hallucination probes (claims must match injected sources).

**Per-unit AI cost estimate** (Opus 4.8, cached):
- Research report: ~15k input (mostly cached) + ~4k output ≈ **$0.12–0.25**
- Chat turn: ~8k input + 800 output ≈ **$0.04–0.06**
- Haiku alert summary: ≈ **$0.002**

## 4. Authentication & authorization

- Supabase Auth: email/password + Google/Apple OAuth, MFA for paid tiers.
- JWT verified in FastAPI middleware; user tier claims gate AI endpoints.
- Postgres row-level security on portfolios/watchlists/alert subscriptions.
- API rate limits per tier (Redis token bucket): free 20 AI-calls/mo, pro 500.

## 5. Cost model (monthly, AUD ≈ USD×1.5)

| Item | MVP (≤2k users) | Growth (≈25k users) |
|---|---|---|
| Hosting (Vercel+Railway+Neon+Redis) | US$50–120 | US$800–1,500 |
| Market data (EODHD+FMP) | US$130 | US$500–1,500 |
| Announcements feed | $0 (scrape) | US$300–800 |
| Claude API | US$150–400 | US$3,000–8,000 (usage-gated by tier) |
| Auth/email/monitoring | US$50 | US$400 |
| **Total** | **≈US$400–700/mo** | **≈US$5,000–12,000/mo** |

Rule of thumb at scale: AI cost ≈ US$0.30–0.60 per weekly-active user per
month — priced into the subscription tiers (see monetisation doc).

## 6. Delivery timeline

| Phase | Duration | Outcome |
|---|---|---|
| 0. Foundations | 2 wks | Repo, CI, auth, deploy pipeline (this repo is the seed) |
| 1. MVP hardening | 6 wks | EODHD adapter, Postgres persistence, user accounts, watchlists, deploy |
| 2. AI depth | 6 wks | Announcements ingestion (PDF→text), report persistence + citations UI, eval suite |
| 3. Alerts & portfolio v2 | 6 wks | Scheduled alert engine + email/push, shrinkage-covariance optimizer |
| 4. Beta → paid launch | 4 wks | Billing (Stripe), tier gating, compliance review, marketing site |
| **Total to paid launch** | **≈6 months** | with 2 engineers + 1 designer/PM |
