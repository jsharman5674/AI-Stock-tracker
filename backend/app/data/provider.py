"""Data provider interface.

Every market-data source (yfinance, EODHD, Financial Modeling Prep, sample
data) implements this interface, so the scoring engine, screener, and AI
modules never care where the numbers came from.

The canonical company payload (`CompanySnapshot`) is deliberately flat and
explicit — every field the 10-factor score needs is named here, and a `None`
means "data gap", which the scoring and AI layers must surface rather than
silently fill in.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class AnnualFigures:
    """One fiscal year of headline figures (in reporting currency, millions)."""

    year: int
    revenue: float | None = None
    ebitda: float | None = None
    net_income: float | None = None
    eps: float | None = None
    free_cash_flow: float | None = None
    dividends_per_share: float | None = None
    shares_outstanding: float | None = None  # millions


@dataclass
class CompanySnapshot:
    ticker: str
    name: str
    exchange: str
    country: str
    sector: str
    currency: str

    # Price
    price: float | None = None
    price_1y_ago: float | None = None
    price_6m_ago: float | None = None
    ma_200d: float | None = None
    market_cap: float | None = None  # millions

    # Profitability / returns (latest FY, as decimals: 0.22 = 22%)
    roe: float | None = None
    roic: float | None = None
    gross_margin: float | None = None
    operating_margin: float | None = None

    # Balance sheet
    net_debt: float | None = None           # millions; negative = net cash
    interest_coverage: float | None = None  # EBIT / interest expense

    # Ownership
    insider_ownership: float | None = None       # decimal
    institutional_ownership: float | None = None # decimal
    net_insider_buys_12m: int | None = None      # buy minus sell transactions

    # Sell-side
    analyst_eps_revision_3m: float | None = None  # % change in consensus EPS
    dividend_yield: float | None = None

    # History, oldest first (5 years ideal)
    history: list[AnnualFigures] = field(default_factory=list)

    # Source documents for AI grounding: announcements, report extracts
    announcements: list[dict] = field(default_factory=list)


class DataProvider(ABC):
    @abstractmethod
    def list_tickers(self) -> list[str]: ...

    @abstractmethod
    def get_company(self, ticker: str) -> CompanySnapshot | None: ...

    def get_all(self) -> list[CompanySnapshot]:
        out = []
        for t in self.list_tickers():
            snap = self.get_company(t)
            if snap:
                out.append(snap)
        return out


def get_provider(name: str) -> DataProvider:
    if name == "yfinance":
        from .yfinance_provider import YFinanceProvider
        return YFinanceProvider()
    from .sample_provider import SampleProvider
    return SampleProvider()
