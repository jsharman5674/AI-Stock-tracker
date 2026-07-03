# AI Stock Score — Methodology

**The number is deterministic; the narrative is AI.** Scores come from fixed,
auditable formulas over reported fundamentals (implemented in
`backend/app/scoring/engine.py`). The LLM explains and contextualises but can
never move the score — this is what makes the score comparable across the
universe and defensible to a professional audience.

## Weights (sum = 100)

Chosen to encode a quality-at-reasonable-price philosophy: business quality
(profitability, growth, moat, capital allocation, balance sheet = 54) and
price (valuation = 12) dominate; market-timing signals (momentum, insider
buying = 16) are deliberately light; information-flow signals (revisions = 10,
management proxies = 8) sit between.

| Factor | Weight | Core inputs | 0 ←→ 10 anchors |
|---|---|---|---|
| Profitability | 12 | ROIC, ROE, operating margin | ROIC 2% → 25%+; margin 0% → 30%+ |
| Growth | 12 | 5-yr revenue CAGR, EPS CAGR | 0% → 20%+ rev; 0% → 25%+ EPS |
| Balance sheet | 10 | Net debt/EBITDA, interest coverage | 4x levered → net cash; coverage 1x → 15x |
| Capital allocation | 10 | FCF/NPAT conversion, share-count change | 30% → 110% conversion; −5% p.a. dilution → +3% buyback |
| Valuation | 12 | FCF yield, trailing P/E | 1% → 7%+ FCF yield; P/E 50x → 8x |
| Competitive moat | 10 | Gross margin, ROIC persistence | GM 15% → 70%; ROIC 5% → 25% |
| Management | 8 | Insider ownership, dilution discipline | 0% → 5%+ ownership |
| Technical momentum | 8 | 12-m return, price vs 200-day MA | −30% → +40%; −15% → +15% vs MA |
| Insider buying | 8 | Net director transactions, 12m | −5 → +5 net buys |
| Analyst revisions | 10 | 3-m consensus EPS revision | −10% → +10% |

Each factor maps its inputs linearly between the anchors, clamps to 0–10,
averages available sub-metrics, and emits:
- `score` (0–10) and `weighted` contribution,
- `explanation` quoting the actual input values and the banding logic,
- `data_gaps` naming any missing input.

**Missing data policy:** a factor with no computable inputs scores the neutral
5.0 and says so. Total data-gap count drives the report-level `confidence`
(high = 0 gaps, medium ≤ 3, low > 3). We never let missing data quietly
punish or reward — a candidate for V2 is sector-median imputation with an
explicit flag.

## Design choices worth defending

1. **Absolute, not sector-relative valuation.** Expensive quality loses
   valuation points and must earn them back on quality factors. This keeps a
   single interpretable scale; sector-relative views come in V2 as an overlay.
2. **ROIC appears in three factors** (profitability, moat, and via trend in
   capital allocation). Intentional: for this investor profile, sustained
   ROIC *is* the closest thing to a measurable moat.
3. **Momentum is small but present.** Pure-quality investors still benefit
   from knowing when they're catching a falling knife; 8/100 nudges without
   dominating.
4. **Caps against distortion:** ROE capped at 60% (leveraged ROE illusions,
   e.g. heavy-buyback balance sheets), growth extrapolation capped at
   15% p.a. in the portfolio expected-return model.
5. **Anchors are opinionated constants**, versioned in code
   (`engine_version` travels with every stored score) so any recalibration is
   visible in history rather than silently rewriting the past.

## Validation roadmap

- Unit tests assert ordering invariants (quality compounder ≫ leveraged
  junk) and factor-range/explanation presence — shipped in `backend/tests/`.
- V2: quintile backtest of score vs forward 12-m total return on ASX300 +
  S&P500 (point-in-time fundamentals from the `fundamentals_annual` table),
  published openly — accuracy transparency is a marketing asset.
- Recalibrations happen at most quarterly, with changelog entries.
