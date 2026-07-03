# UI Wireframes

The MVP frontend in `frontend/` implements these layouts (dark, data-dense,
desktop-first). Wireframes below document the intended structure including V2
elements not yet built.

## 1. Universe / home

```
┌──────────────────────────────────────────────────────────────┐
│ AI Stock Tracker   Companies  Screener  Portfolio  Alerts  Chat│
├──────────────────────────────────────────────────────────────┤
│ Coverage universe                    [search ticker… ] [+Add] │
│ Ranked by 10-factor AI Stock Score                            │
│ ┌────┬────────┬──────────────┬───────────┬───────┬─────────┐ │
│ │ 68 │ MSFT   │ Microsoft    │ Technology│ 440.0 │ high    │ │
│ │ 67 │ IEL.AX │ IDP Education│ Cons Svcs │ 13.50 │ high ⚠︎ │ │
│ │ …  │        │              │           │       │         │ │
│ └────┴────────┴──────────────┴───────────┴───────┴─────────┘ │
│ ⚠︎ = firing alerts (V2: inline chips)                         │
└──────────────────────────────────────────────────────────────┘
```

## 2. Company dashboard

```
┌──────────────────────────────────────────────────────────────┐
│ IDP Education  IEL.AX · ASX · Consumer Services      [★Watch] │
│ AI Stock Score  66.8/100  (confidence: high)   [AI Report ▶]  │
├───────────────┬───────────────┬──────────────────────────────┤
│ Price 13.50   │ Rev growth    │ EBITDA 285m │ EPS 0.56       │
│ 1y −38.6% 6m− │ +5.6%         │ FCF 190m    │ ROE/ROIC 28/24%│
│ NetDebt/EBITDA│ Insider/Inst  │ Div yield   │ (metric grid)  │
│ net cash      │ 1.1% / 71%    │ 3.3%        │                │
├───────────────┴───────────────┴──────────────────────────────┤
│ SCORE BREAKDOWN (every factor explained)                      │
│ profitability  ████████░░ 8.2/10 (w12)                        │
│   "ROIC 24.0%, ROE 28.0%, operating margin 22.0%…"            │
│ growth         ███████▉░░ 7.9/10 (w12)  …                     │
│   ⚠ data gaps listed inline in amber                          │
├──────────────────────────────────────────────────────────────┤
│ FINANCIAL STATEMENTS (5yr table: rev/EBITDA/NPAT/EPS/FCF/DPS) │
│ [price & fundamentals chart — V2]                             │
├──────────────────────────────────────────────────────────────┤
│ ANNOUNCEMENTS (AI grounding sources)      [Explain with AI ▶] │
│ • FY24 results — 21 Aug 2024 …                                │
├──────────────────────────────────────────────────────────────┤
│ AI RESEARCH REPORT (V2 UI; API live now)                      │
│ Tabs: Summary | Bull | Bear | Risks | Moat | Industry |       │
│       Valuation | Management                                  │
│ Each paragraph shows [source chips]; report footer lists      │
│ DATA GAPS in amber — what we could not verify.                │
└──────────────────────────────────────────────────────────────┘
```

## 3. Disconnect screener

```
┌──────────────────────────────────────────────────────────────┐
│ Price / fundamentals disconnect                               │
│ criteria: price ≤ −10% (12m); revenue & profit ≥ +2% YoY      │
│ ┌────────┬──────────────┬────────┬────────┬────────┬───────┐ │
│ │ IEL.AX │ IDP Education│ −38.6% │ +5.6%  │ +4.0%  │Explain│ │
│ └────────┴──────────────┴────────┴────────┴────────┴───────┘ │
│ Explain ▶ modal: AI drivers list, each with source citations, │
│ plus "what we couldn't determine" (data gaps)                 │
└──────────────────────────────────────────────────────────────┘
```

## 4. Portfolio builder

```
┌──────────────────────────────────────────────────────────────┐
│ Portfolio builder            [universe ▾] [caps ▾] [Build ▶]  │
│ ┌ Expected return ┐ ┌ Risk (vol) ┐ ┌ Dividend yield ┐         │
│ │     13.3%       │ │   19.0%    │ │     1.3%       │         │
│ └─────────────────┘ └────────────┘ └────────────────┘         │
│ HOLDINGS (weight, score, exp return, yield, sector, country)  │
│ DIVERSIFICATION: sector bars | country bars                   │
│ EXCLUDED: LEV.AX (9.3) — below quality floor 45               │
│ methodology note + disclaimer footer                          │
└──────────────────────────────────────────────────────────────┘
```

## 5. Alerts

```
│ Alerts                       [filters: type ▾ severity ▾]     │
│ IEL.AX  director buying   info    "net +5 transactions…"      │
│ IEL.AX  large price move  warn    "−15.6% over 6 months"      │
│ NOT YET ACTIVE: earnings surprise (needs consensus feed) …    │
│ V2: per-user subscriptions, email/push delivery, digest       │
```

## 6. AI chat

```
│ AI research chat                                              │
│ [Should I buy CSL?] [Compare CSL vs MSFT] [Explain IEL FY24]  │
│ ┌ You: Compare CSL.AX vs MSFT ─────────────────────────────┐  │
│ ┌ Analyst: table of ROIC/growth/valuation + judgement ─────┐  │
│ │  footer: "based on platform data as of <date>"           │  │
│ [ask about any covered company…                    ] [Send]   │
```

**Design language:** dark navy surface, generous data density, green/red
reserved for direction, amber exclusively for data gaps — the "honesty
colour" is a deliberate brand element.
