"""Alerts engine.

Rule-based detection over the data snapshot. In production this runs on a
schedule (e.g. every 15 min during market hours) and pushes via email/webhook;
here it exposes evaluate() so /alerts returns everything currently firing.

Alert types map 1:1 to the product spec:
  director_buying, insider_selling, earnings_surprise, guidance_change,
  credit_rating_change, dividend_change, large_price_move,
  valuation_attractive
Types that need data feeds we don't have yet (credit ratings, consensus for
surprise calculation) report themselves as inactive with the reason, instead
of silently not existing.
"""
from __future__ import annotations

from .data.provider import CompanySnapshot
from .scoring.engine import StockScore

LARGE_MOVE_6M = 0.20        # ±20% in 6 months
ATTRACTIVE_FCF_YIELD = 0.05
ATTRACTIVE_MIN_SCORE = 60.0


def evaluate(c: CompanySnapshot, score: StockScore) -> list[dict]:
    alerts: list[dict] = []

    def add(type_, severity, message):
        alerts.append({"ticker": c.ticker, "type": type_,
                       "severity": severity, "message": message})

    if c.net_insider_buys_12m is not None:
        if c.net_insider_buys_12m >= 3:
            add("director_buying", "info",
                f"Clustered director buying: net +{c.net_insider_buys_12m} "
                f"transactions in 12 months.")
        elif c.net_insider_buys_12m <= -3:
            add("insider_selling", "warning",
                f"Heavy insider selling: net {c.net_insider_buys_12m} "
                f"transactions in 12 months.")

    if c.price and c.price_6m_ago:
        move = c.price / c.price_6m_ago - 1
        if abs(move) >= LARGE_MOVE_6M:
            add("large_price_move", "warning" if move < 0 else "info",
                f"Price moved {move:+.1%} over 6 months.")

    if c.analyst_eps_revision_3m is not None and abs(c.analyst_eps_revision_3m) >= 0.08:
        direction = "upgraded" if c.analyst_eps_revision_3m > 0 else "downgraded"
        add("guidance_change", "warning" if c.analyst_eps_revision_3m < 0 else "info",
            f"Consensus EPS {direction} {c.analyst_eps_revision_3m:+.1%} in 3 "
            f"months — often follows a guidance change.")

    h = c.history
    if len(h) >= 2 and h[-2].dividends_per_share is not None \
            and h[-1].dividends_per_share is not None:
        prev, cur = h[-2].dividends_per_share, h[-1].dividends_per_share
        if prev > 0:
            chg = cur / prev - 1
            if abs(chg) >= 0.10:
                add("dividend_change", "warning" if chg < 0 else "info",
                    f"Dividend per share changed {chg:+.1%} "
                    f"({prev:.2f} → {cur:.2f}).")

    if h and h[-1].free_cash_flow and c.market_cap:
        fcf_yield = h[-1].free_cash_flow / c.market_cap
        if fcf_yield >= ATTRACTIVE_FCF_YIELD and score.total >= ATTRACTIVE_MIN_SCORE:
            add("valuation_attractive", "info",
                f"Quality at a reasonable price: FCF yield {fcf_yield:.1%} "
                f"with a stock score of {score.total:.0f}/100.")

    return alerts


INACTIVE_ALERT_TYPES = [
    {"type": "earnings_surprise",
     "reason": "requires a consensus-estimates feed (V2: Refinitiv/Visible Alpha "
               "or broker consensus scrape)"},
    {"type": "credit_rating_change",
     "reason": "requires a ratings feed (V2: S&P/Moody's RSS or paid API)"},
]
