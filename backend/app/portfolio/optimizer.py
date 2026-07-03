"""Portfolio builder.

MVP approach: score-tilted allocation with hard diversification caps, not
full mean-variance optimisation. Rationale (agreed trade-off for v1):

- Covariance estimates from short histories are noisy; a Markowitz optimiser
  happily puts 60% in one lucky stock. Score-weighting with caps is robust,
  explainable, and matches a quality-investor mental model.
- V2 upgrades to Ledoit-Wolf shrinkage covariance + max-Sharpe with the same
  cap structure (see docs/07-roadmap.md).

Expected return per holding uses a transparent building-block model:
    expected return ≈ earnings growth + shareholder yield ± valuation drag
Risk is a category proxy (volatility band by sector/size) until price
histories are wired in.
"""
from __future__ import annotations

from ..data.provider import CompanySnapshot
from ..scoring.engine import StockScore

MAX_POSITION = 0.15      # no single stock above 15%
MAX_SECTOR = 0.35        # no sector above 35%
MIN_SCORE = 45.0         # quality floor: exclude weak businesses entirely

# crude sector volatility proxies (annualised) until live covariance in V2
SECTOR_VOL = {
    "Technology": 0.28, "Healthcare": 0.22, "Consumer Discretionary": 0.24,
    "Consumer Services": 0.26, "Industrials": 0.25, "Financials": 0.22,
    "default": 0.25,
}


def _expected_return(c: CompanySnapshot, score: StockScore) -> float:
    """Building-block expected return, decimal p.a."""
    h = c.history
    growth = 0.04
    if len(h) >= 3 and h[0].revenue and h[-1].revenue and h[0].revenue > 0:
        yrs = h[-1].year - h[0].year
        g = (h[-1].revenue / h[0].revenue) ** (1 / max(yrs, 1)) - 1
        growth = max(min(g, 0.15), -0.05)  # haircut extrapolation
    yield_ = c.dividend_yield or 0.0
    # valuation drag/tailwind from the valuation factor (0-10 → ±2% p.a.)
    val_factor = next(f for f in score.factors if f.factor == "valuation")
    val_adj = (val_factor.score - 5.0) / 5.0 * 0.02
    return growth + yield_ + val_adj


def build_portfolio(
    companies: list[tuple[CompanySnapshot, StockScore]],
    max_position: float = MAX_POSITION,
    max_sector: float = MAX_SECTOR,
) -> dict:
    eligible = [(c, s) for c, s in companies if s.total >= MIN_SCORE]
    excluded = [
        {"ticker": c.ticker, "score": round(s.total, 1),
         "reason": f"score below quality floor of {MIN_SCORE}"}
        for c, s in companies if s.total < MIN_SCORE
    ]
    if not eligible:
        return {"holdings": [], "excluded": excluded,
                "note": "no companies passed the quality floor"}

    # score-proportional weights, then apply caps iteratively
    raw = {c.ticker: s.total for c, s in eligible}
    weights = {t: v / sum(raw.values()) for t, v in raw.items()}
    by_ticker = {c.ticker: (c, s) for c, s in eligible}

    # Caps must be *jointly* feasible: the most the portfolio can hold is
    # sum over sectors of min(sector_cap, names_in_sector * position_cap).
    # With a small eligible universe that can fall below 100%, so relax both
    # caps proportionally (scaling both by f scales achievable weight by f)
    # and report the effective caps in the output.
    sector_counts: dict[str, int] = {}
    for c, _ in eligible:
        sector_counts[c.sector] = sector_counts.get(c.sector, 0) + 1
    achievable = sum(min(max_sector, n * max_position)
                     for n in sector_counts.values())
    if achievable < 1.0:
        factor = 1.0 / achievable + 1e-9
        max_position *= factor
        max_sector *= factor

    for _ in range(20):  # iterative cap-and-redistribute
        changed = False
        # position cap
        excess = 0.0
        for t in weights:
            if weights[t] > max_position:
                excess += weights[t] - max_position
                weights[t] = max_position
                changed = True
        if excess > 0:
            room = {t: max_position - w for t, w in weights.items() if w < max_position}
            total_room = sum(room.values())
            if total_room > 0:
                for t, r in room.items():
                    weights[t] += excess * r / total_room
        # sector cap
        sectors: dict[str, float] = {}
        for t, w in weights.items():
            sec = by_ticker[t][0].sector
            sectors[sec] = sectors.get(sec, 0) + w
        for sec, tot in sectors.items():
            if tot > max_sector + 1e-9:
                scale = max_sector / tot
                freed = 0.0
                for t in weights:
                    if by_ticker[t][0].sector == sec:
                        freed += weights[t] * (1 - scale)
                        weights[t] *= scale
                others = [t for t in weights if by_ticker[t][0].sector != sec]
                other_total = sum(weights[t] for t in others)
                if other_total > 0:
                    for t in others:
                        weights[t] += freed * weights[t] / other_total
                changed = True
        if not changed:
            break

    total_w = sum(weights.values())
    weights = {t: w / total_w for t, w in weights.items()}

    holdings, port_ret, port_yield = [], 0.0, 0.0
    sector_mix: dict[str, float] = {}
    country_mix: dict[str, float] = {}
    var_sum = 0.0
    for t, w in sorted(weights.items(), key=lambda kv: -kv[1]):
        c, s = by_ticker[t]
        er = _expected_return(c, s)
        vol = SECTOR_VOL.get(c.sector, SECTOR_VOL["default"])
        holdings.append({
            "ticker": t, "name": c.name, "weight": round(w, 4),
            "score": round(s.total, 1),
            "expected_return": round(er, 4),
            "volatility_proxy": vol,
            "dividend_yield": c.dividend_yield or 0.0,
            "sector": c.sector, "country": c.country,
        })
        port_ret += w * er
        port_yield += w * (c.dividend_yield or 0.0)
        sector_mix[c.sector] = sector_mix.get(c.sector, 0) + w
        country_mix[c.country] = country_mix.get(c.country, 0) + w
        var_sum += (w * vol) ** 2
    # assume 0.5 average pairwise correlation for the portfolio risk proxy
    port_vol = (var_sum + 0.5 * ((sum(w * SECTOR_VOL.get(by_ticker[t][0].sector,
                0.25) for t, w in weights.items())) ** 2 - var_sum)) ** 0.5

    return {
        "holdings": holdings,
        "excluded": excluded,
        "effective_caps": {"max_position": round(max_position, 4),
                           "max_sector": round(max_sector, 4)},
        "portfolio": {
            "expected_return": round(port_ret, 4),
            "risk_volatility": round(port_vol, 4),
            "dividend_yield": round(port_yield, 4),
            "sector_diversification": {k: round(v, 3) for k, v in
                                       sorted(sector_mix.items(), key=lambda x: -x[1])},
            "country_diversification": {k: round(v, 3) for k, v in
                                        sorted(country_mix.items(), key=lambda x: -x[1])},
        },
        "methodology": (
            "Score-tilted weights with a 15% position cap, 35% sector cap and "
            "a quality floor (score ≥ 45). Expected return = revenue growth "
            "(capped) + dividend yield ± valuation adjustment. Risk is a "
            "sector-volatility proxy assuming 0.5 average correlation. "
            "Illustrative, not advice."
        ),
    }
