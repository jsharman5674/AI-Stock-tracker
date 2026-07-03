# Product Requirements Document — AI Stock Tracker

**Version:** 1.0 · **Date:** July 2026 · **Status:** MVP shipped (this repo), V2 planned

## 1. Vision

An AI-powered equity research platform for serious long-term investors that
competes with Morningstar (data depth), Simply Wall St (visual scoring) and
Seeking Alpha (narrative research) — but differentiates on **grounded AI
research**: every AI-generated claim is traceable to a source document, and
every gap in the evidence is declared instead of papered over.

**Positioning statement:** *"Due-diligence-grade research, automated."*

## 2. Target user

Primary persona (v1): the sophisticated self-directed investor —
professionally financially literate (accountants, finance professionals,
ex-analysts), long-term horizon, quality-at-reasonable-price philosophy
(strong cash flow, high ROIC, sensible valuations). Australian-first market
focus (ASX coverage is weak in US-centric competitors), expanding to US/global.

Secondary personas (V2): financial advisers (compliance-friendly citations are
a feature), SMSF trustees, boutique fund analysts.

## 3. Problems we solve

| Problem | Today's workaround | Our answer |
|---|---|---|
| Reading annual reports and announcements takes hours per company | Skim or skip | AI reports grounded in the actual filings, with citations |
| Screeners find *cheap*, not *quality-at-a-fair-price* | Manual spreadsheets | 10-factor quality score with transparent formulas |
| "Price fell but the business is fine — why?" takes real digging | Broker notes, forums | Disconnect screener + AI explanation from announcements |
| Generic AI chatbots hallucinate financial figures | Distrust, re-verification | Hard grounding: platform data only, gaps declared |
| ASX data is an afterthought in global tools | Multiple subscriptions | ASX-first coverage incl. announcements feed |

## 4. Feature requirements

### 4.1 Company dashboard (MVP — shipped)
Share price & momentum, 5-year financial statements, revenue growth, EBITDA,
EPS, free cash flow, ROE, ROIC, debt ratios (net debt/EBITDA, interest
coverage), insider & institutional ownership, announcement feed, score badge.

### 4.2 AI Stock Score (MVP — shipped)
0–100, ten weighted factors (profitability, growth, balance sheet, capital
allocation, valuation, moat, management, momentum, insider buying, analyst
revisions). **Deterministic formulas, not LLM output.** Every factor carries a
plain-English explanation and a list of data gaps; overall confidence rating
reflects data coverage. Full methodology: `05-scoring-methodology.md`.

### 4.3 AI Analysis (MVP — shipped; feeds expand in V2)
Eight sections: investment summary, bull case, bear case, key risks,
competitive advantages, industry outlook, valuation summary, management
assessment. Grounding contract:
- Only injected sources (financials, announcements, score) may support factual claims.
- Each section cites its source ids.
- Insufficient evidence → the section says so and `data_gaps` lists exactly
  what document would resolve it. **The model must never invent specifics.**

### 4.4 Price/fundamentals disconnect screener (MVP — shipped)
Finds companies with share price ≤ −10% over 12 months while revenue and
profit both grew ≥ +2%. One-click AI explanation drawing only on annual
reports and announcements (guidance changes, policy shocks, de-rating from a
high multiple, margin outlook).

### 4.5 Portfolio builder (MVP — shipped; optimizer upgraded in V2)
Suggests allocations across chosen tickers: quality floor (score ≥ 45),
15% position cap, 35% sector cap, score-tilted weights. Outputs expected
return (building-block model), risk (volatility proxy), sector & country
diversification, dividend yield, and the exclusions with reasons.

### 4.6 Alerts (MVP rules shipped; delivery + more feeds in V2)
Director buying, insider selling, guidance changes (via consensus revisions),
dividend changes, large price moves, valuation-becomes-attractive.
Earnings-surprise and credit-rating alerts require paid feeds → V2; until
then they are listed as *inactive with reasons*, never silently absent.

### 4.7 AI Chat (MVP — shipped)
"Should I buy X?" (evidence, never instructions), "Compare A vs B",
"Explain this earnings report / annual report", "Summarise today's news".
Same grounding contract as analysis; unknown companies are declared unknown.

### 4.8 Non-functional requirements
- **Compliance:** general information only, not personal advice (Australia:
  operate under general-advice/publisher framing; take licensing advice
  before launch — see monetisation doc). Persistent disclaimers; no
  buy/sell instructions from AI, ever.
- **Auditability:** every AI output stores its full source payload + model
  + prompt version (V2: persisted to DB).
- **Latency:** dashboards < 500 ms (cached); AI report generation ≤ 60 s
  (async job + notification).
- **Accuracy:** data provider discrepancies surfaced, not averaged away.

## 5. Success metrics

| Metric | MVP target (month 6) | V2 target (month 18) |
|---|---|---|
| Registered users | 2,000 | 25,000 |
| Paid conversion | 4% | 8% |
| Weekly active / registered | 25% | 35% |
| AI reports generated / week | 500 | 15,000 |
| Churn (monthly, paid) | < 6% | < 3.5% |

## 6. Out of scope (deliberately)

Brokerage/execution, real-time tick data, options/crypto, social feeds,
personal-advice robo features (licensing burden), mobile apps before PMF.

## 7. Key risks

1. **Data licensing cost creep** — mitigated by provider abstraction layer
   (swap EODHD/FMP/yfinance without code changes).
2. **AI hallucination reputational risk** — mitigated by the grounding
   contract, citations, gap declarations, and eval suite in CI.
3. **Regulatory (AFSL)** — general-advice framing reviewed by counsel before
   charging; adviser edition needs its own review.
4. **Incumbent response** — our moat is ASX-depth + grounding trust, not
   feature count; ship the trust story first.
