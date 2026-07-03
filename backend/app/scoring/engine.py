"""AI Stock Score — deterministic 10-factor engine.

Design principles (see docs/05-scoring-methodology.md for the full rationale):

1. **Deterministic, not LLM-generated.** Scores are computed from reported
   fundamentals with fixed formulas so they are reproducible, auditable and
   comparable across the universe. The LLM explains and contextualises; it
   never invents the number.
2. **Every factor returns an explanation** citing the actual inputs used.
3. **Missing data is a visible gap**, not a silent zero. A factor with
   insufficient data scores the neutral midpoint and says so, and the
   overall confidence rating drops.

Factor weights (sum = 100) reflect a quality-at-reasonable-price philosophy —
profitability, growth and valuation carry the most weight; trading signals
(momentum, insider activity) the least.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..data.provider import CompanySnapshot

WEIGHTS = {
    "profitability": 12,
    "growth": 12,
    "balance_sheet": 10,
    "capital_allocation": 10,
    "valuation": 12,
    "moat": 10,
    "management": 8,
    "momentum": 8,
    "insider_buying": 8,
    "analyst_revisions": 10,
}
assert sum(WEIGHTS.values()) == 100


@dataclass
class FactorScore:
    factor: str
    score: float          # 0-10
    weight: int           # its share of the 100 points
    weighted: float       # score/10 * weight
    explanation: str
    data_gaps: list[str]


@dataclass
class StockScore:
    ticker: str
    total: float          # 0-100
    confidence: str       # high / medium / low, driven by data coverage
    factors: list[FactorScore]

    def as_dict(self) -> dict:
        return {
            "ticker": self.ticker,
            "total": round(self.total, 1),
            "confidence": self.confidence,
            "factors": [
                {
                    "factor": f.factor,
                    "score": round(f.score, 1),
                    "weight": f.weight,
                    "weighted": round(f.weighted, 1),
                    "explanation": f.explanation,
                    "data_gaps": f.data_gaps,
                }
                for f in self.factors
            ],
        }


def _clamp(x: float, lo: float = 0.0, hi: float = 10.0) -> float:
    return max(lo, min(hi, x))


def _scale(value: float, floor: float, ceiling: float) -> float:
    """Linear 0-10 mapping of value between floor and ceiling."""
    if ceiling == floor:
        return 5.0
    return _clamp(10.0 * (value - floor) / (ceiling - floor))


def _cagr(first: float | None, last: float | None, years: int) -> float | None:
    if not first or not last or first <= 0 or last <= 0 or years <= 0:
        return None
    return (last / first) ** (1 / years) - 1


def _pct(x: float | None) -> str:
    return "n/a" if x is None else f"{x * 100:.1f}%"


# ---------------------------------------------------------------- factors ---

def score_profitability(c: CompanySnapshot) -> FactorScore:
    gaps, parts = [], []
    if c.roic is not None:
        parts.append(_scale(c.roic, 0.02, 0.25))   # 2% poor → 25%+ excellent
    else:
        gaps.append("ROIC unavailable")
    if c.roe is not None:
        parts.append(_scale(min(c.roe, 0.60), 0.02, 0.30))  # cap distorted ROE
    else:
        gaps.append("ROE unavailable")
    if c.operating_margin is not None:
        parts.append(_scale(c.operating_margin, 0.0, 0.30))
    else:
        gaps.append("operating margin unavailable")

    score = sum(parts) / len(parts) if parts else 5.0
    expl = (
        f"ROIC {_pct(c.roic)}, ROE {_pct(c.roe)}, operating margin "
        f"{_pct(c.operating_margin)}. Scored against a 2-25% ROIC band and "
        f"0-30% margin band; consistently >15% ROIC marks a high-quality business."
    )
    return _mk("profitability", score, expl, gaps)


def score_growth(c: CompanySnapshot) -> FactorScore:
    gaps = []
    h = c.history
    rev_cagr = eps_cagr = None
    if len(h) >= 3:
        yrs = h[-1].year - h[0].year
        rev_cagr = _cagr(h[0].revenue, h[-1].revenue, yrs)
        eps_cagr = _cagr(h[0].eps, h[-1].eps, yrs)
    else:
        gaps.append("fewer than 3 years of financial history")

    parts = []
    if rev_cagr is not None:
        parts.append(_scale(rev_cagr, 0.0, 0.20))   # 0% → 20%+ p.a.
    else:
        gaps.append("revenue CAGR not computable")
    if eps_cagr is not None:
        parts.append(_scale(eps_cagr, 0.0, 0.25))
    elif rev_cagr is not None:
        gaps.append("EPS CAGR not computable (loss years or missing EPS)")

    score = sum(parts) / len(parts) if parts else 5.0
    expl = (
        f"Revenue CAGR {_pct(rev_cagr)} and EPS CAGR {_pct(eps_cagr)} over "
        f"{len(h)} reported years. 10%+ revenue growth with faster EPS growth "
        f"(operating leverage) earns top marks."
    )
    return _mk("growth", score, expl, gaps)


def score_balance_sheet(c: CompanySnapshot) -> FactorScore:
    gaps, parts = [], []
    latest = c.history[-1] if c.history else None
    nd_ebitda = None
    if c.net_debt is not None and latest and latest.ebitda:
        nd_ebitda = c.net_debt / latest.ebitda
        # net cash (negative) = 10; 4x+ levered = 0
        parts.append(_scale(-nd_ebitda, -4.0, 0.5))
    else:
        gaps.append("net debt / EBITDA not computable")
    if c.interest_coverage is not None:
        parts.append(_scale(c.interest_coverage, 1.0, 15.0))
    else:
        gaps.append("interest coverage unavailable")

    score = sum(parts) / len(parts) if parts else 5.0
    nd_txt = "n/a" if nd_ebitda is None else f"{nd_ebitda:.1f}x"
    cov_txt = "n/a" if c.interest_coverage is None else f"{c.interest_coverage:.1f}x"
    expl = (
        f"Net debt/EBITDA {nd_txt}, interest coverage {cov_txt}. Net cash "
        f"scores 10; leverage above ~4x EBITDA or coverage below ~2x scores 0."
    )
    return _mk("balance_sheet", score, expl, gaps)


def score_capital_allocation(c: CompanySnapshot) -> FactorScore:
    gaps, parts = [], []
    h = c.history
    # FCF conversion: FCF / net income, averaged over available years
    convs = [
        y.free_cash_flow / y.net_income
        for y in h
        if y.free_cash_flow is not None and y.net_income and y.net_income > 0
    ]
    if convs:
        avg_conv = sum(convs) / len(convs)
        parts.append(_scale(avg_conv, 0.3, 1.1))
    else:
        gaps.append("FCF conversion not computable")
        avg_conv = None
    # Share count discipline: dilution punished, buybacks rewarded
    if len(h) >= 2 and h[0].shares_outstanding and h[-1].shares_outstanding:
        yrs = max(h[-1].year - h[0].year, 1)
        dilution = _cagr(h[0].shares_outstanding, h[-1].shares_outstanding, yrs)
        if dilution is not None:
            parts.append(_scale(-dilution, -0.05, 0.03))  # -5% (dilution) → +3% (buyback)
    else:
        dilution = None
        gaps.append("share count history unavailable")

    score = sum(parts) / len(parts) if parts else 5.0
    conv_txt = "n/a" if avg_conv is None else f"{avg_conv:.0%}"
    dil_txt = "n/a" if dilution is None else f"{dilution:+.1%}/yr"
    expl = (
        f"Average FCF conversion of net profit {conv_txt}; share count change "
        f"{dil_txt}. High cash conversion plus stable-or-shrinking share count "
        f"signals disciplined capital allocation."
    )
    return _mk("capital_allocation", score, expl, gaps)


def score_valuation(c: CompanySnapshot) -> FactorScore:
    gaps, parts = [], []
    latest = c.history[-1] if c.history else None
    fcf_yield = pe = None
    if latest and latest.free_cash_flow and c.market_cap:
        fcf_yield = latest.free_cash_flow / c.market_cap
        parts.append(_scale(fcf_yield, 0.01, 0.07))  # 1% expensive → 7%+ cheap
    else:
        gaps.append("FCF yield not computable")
    if c.price and latest and latest.eps and latest.eps > 0:
        pe = c.price / latest.eps
        parts.append(_scale(-pe, -50.0, -8.0))       # PE 50 → 0, PE 8 → 10
    else:
        gaps.append("P/E not computable")

    score = sum(parts) / len(parts) if parts else 5.0
    fy_txt = "n/a" if fcf_yield is None else f"{fcf_yield:.1%}"
    pe_txt = "n/a" if pe is None else f"{pe:.1f}x"
    expl = (
        f"FCF yield {fy_txt}, trailing P/E {pe_txt}. Valuation is scored "
        f"absolutely, not sector-relative — expensive quality still costs "
        f"points here and must earn them back on quality factors."
    )
    return _mk("valuation", score, expl, gaps)


def score_moat(c: CompanySnapshot) -> FactorScore:
    gaps, parts = [], []
    if c.gross_margin is not None:
        parts.append(_scale(c.gross_margin, 0.15, 0.70))
    else:
        gaps.append("gross margin unavailable")
    if c.roic is not None:
        # Persistent high ROIC is the most direct moat evidence
        parts.append(_scale(c.roic, 0.05, 0.25))
    else:
        gaps.append("ROIC unavailable for moat persistence check")

    score = sum(parts) / len(parts) if parts else 5.0
    expl = (
        f"Gross margin {_pct(c.gross_margin)} and ROIC {_pct(c.roic)} as moat "
        f"proxies: pricing power shows up in gross margin, and a durable "
        f"competitive advantage shows up as ROIC sustained above the ~8-10% "
        f"cost of capital. Qualitative moat analysis is in the AI report."
    )
    return _mk("moat", score, expl, gaps)


def score_management(c: CompanySnapshot) -> FactorScore:
    gaps, parts = [], []
    if c.insider_ownership is not None:
        # 0% → 2 points; 5%+ meaningful skin in the game → 10
        parts.append(_clamp(2 + _scale(c.insider_ownership, 0.0, 0.05) * 0.8))
    else:
        gaps.append("insider ownership unavailable")
    # Dilution discipline doubles as a management signal
    h = c.history
    if len(h) >= 2 and h[0].shares_outstanding and h[-1].shares_outstanding:
        yrs = max(h[-1].year - h[0].year, 1)
        dil = _cagr(h[0].shares_outstanding, h[-1].shares_outstanding, yrs) or 0
        parts.append(_scale(-dil, -0.05, 0.02))
    else:
        gaps.append("share count history unavailable")

    score = sum(parts) / len(parts) if parts else 5.0
    expl = (
        f"Insider ownership {_pct(c.insider_ownership)}; share issuance "
        f"discipline as above. Quantitative proxies only — tenure, incentive "
        f"structure and track record are assessed in the AI management review."
    )
    return _mk("management", score, expl, gaps)


def score_momentum(c: CompanySnapshot) -> FactorScore:
    gaps, parts = [], []
    if c.price and c.price_1y_ago:
        ret_1y = c.price / c.price_1y_ago - 1
        parts.append(_scale(ret_1y, -0.30, 0.40))
    else:
        ret_1y = None
        gaps.append("12-month return unavailable")
    if c.price and c.ma_200d:
        vs_ma = c.price / c.ma_200d - 1
        parts.append(_scale(vs_ma, -0.15, 0.15))
    else:
        vs_ma = None
        gaps.append("200-day moving average unavailable")

    score = sum(parts) / len(parts) if parts else 5.0
    r_txt = "n/a" if ret_1y is None else f"{ret_1y:+.1%}"
    ma_txt = "n/a" if vs_ma is None else f"{vs_ma:+.1%}"
    expl = (
        f"12-month return {r_txt}; price vs 200-day average {ma_txt}. "
        f"Momentum is deliberately a small weight (8%) — it informs entry "
        f"timing, not business quality."
    )
    return _mk("momentum", score, expl, gaps)


def score_insider_buying(c: CompanySnapshot) -> FactorScore:
    gaps = []
    if c.net_insider_buys_12m is None:
        gaps.append("insider transaction data unavailable")
        score = 5.0
        detail = "no data — scored neutral"
    else:
        score = _scale(c.net_insider_buys_12m, -5, 5)
        detail = f"net {c.net_insider_buys_12m:+d} director transactions in 12 months"
    expl = (
        f"Director dealing signal: {detail}. Clustered on-market director "
        f"buying is one of the few reliable positive insider signals; "
        f"routine sales are weighted lightly."
    )
    return _mk("insider_buying", score, expl, gaps)


def score_analyst_revisions(c: CompanySnapshot) -> FactorScore:
    gaps = []
    if c.analyst_eps_revision_3m is None:
        gaps.append("consensus revision data unavailable")
        score = 5.0
        detail = "no data — scored neutral"
    else:
        score = _scale(c.analyst_eps_revision_3m, -0.10, 0.10)
        detail = f"consensus FY EPS revised {c.analyst_eps_revision_3m:+.1%} over 3 months"
    expl = (
        f"Earnings revision momentum: {detail}. Upgrades tend to persist "
        f"(post-earnings-announcement drift), so direction matters more than size."
    )
    return _mk("analyst_revisions", score, expl, gaps)


def _mk(factor: str, score: float, expl: str, gaps: list[str]) -> FactorScore:
    w = WEIGHTS[factor]
    s = _clamp(score)
    return FactorScore(
        factor=factor, score=s, weight=w, weighted=s / 10 * w,
        explanation=expl, data_gaps=gaps,
    )


FACTOR_FUNCS = [
    score_profitability, score_growth, score_balance_sheet,
    score_capital_allocation, score_valuation, score_moat,
    score_management, score_momentum, score_insider_buying,
    score_analyst_revisions,
]


def compute_score(c: CompanySnapshot) -> StockScore:
    factors = [fn(c) for fn in FACTOR_FUNCS]
    total = sum(f.weighted for f in factors)
    gap_count = sum(len(f.data_gaps) for f in factors)
    confidence = "high" if gap_count == 0 else "medium" if gap_count <= 3 else "low"
    return StockScore(ticker=c.ticker, total=total, confidence=confidence,
                      factors=factors)
