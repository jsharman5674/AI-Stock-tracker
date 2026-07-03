"""Screeners, including the price/fundamentals disconnect screen:

companies whose share price fell over 12 months while revenue AND profit grew
in the latest fiscal year — the classic "market de-rated it, is the market
right?" setup a due-diligence-minded investor wants surfaced automatically.
"""
from __future__ import annotations

from .data.provider import CompanySnapshot


def price_disconnect_metrics(c: CompanySnapshot) -> dict | None:
    """Return the screen's metrics if computable, else None."""
    if not (c.price and c.price_1y_ago and len(c.history) >= 2):
        return None
    latest, prior = c.history[-1], c.history[-2]
    if not (latest.revenue and prior.revenue and latest.net_income
            and prior.net_income):
        return None
    return {
        "price_change_1y": c.price / c.price_1y_ago - 1,
        "revenue_growth": latest.revenue / prior.revenue - 1,
        "profit_growth": (latest.net_income / prior.net_income - 1)
        if prior.net_income > 0 else None,
    }


def is_price_disconnect(m: dict | None,
                        min_price_fall: float = -0.10,
                        min_growth: float = 0.02) -> bool:
    if m is None or m["profit_growth"] is None:
        return False
    return (m["price_change_1y"] <= min_price_fall
            and m["revenue_growth"] >= min_growth
            and m["profit_growth"] >= min_growth)
