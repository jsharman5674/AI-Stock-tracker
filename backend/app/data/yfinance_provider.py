"""Yahoo Finance data provider (free tier, production-ready starting point).

Covers ASX with the `.AX` suffix (CSL.AX, WES.AX...) and all US listings.
Yahoo's fundamentals are adequate for an MVP; upgrade path is EODHD or
Financial Modeling Prep for point-in-time statements, and an ASX announcements
feed for the AI grounding documents (see docs/02-architecture.md).

Fields Yahoo can't supply reliably (net insider transactions on ASX names,
analyst revision trends) are returned as None — the scoring engine treats
None as a data gap and says so in the score explanation.
"""
from __future__ import annotations

from .provider import AnnualFigures, CompanySnapshot, DataProvider

DEFAULT_UNIVERSE = [
    "CSL.AX", "WES.AX", "XRO.AX", "IEL.AX", "NAN.AX",
    "BHP.AX", "WOW.AX", "COL.AX", "MQG.AX", "REA.AX",
    "AAPL", "MSFT", "GOOGL", "V", "COST",
]


class YFinanceProvider(DataProvider):
    def __init__(self, universe: list[str] | None = None):
        self.universe = universe or DEFAULT_UNIVERSE

    def list_tickers(self) -> list[str]:
        return self.universe

    def get_company(self, ticker: str) -> CompanySnapshot | None:
        import yfinance as yf  # imported lazily so sample mode needs no install

        t = yf.Ticker(ticker)
        info = t.info or {}
        if not info.get("longName") and not info.get("shortName"):
            return None

        # --- Annual history from statements ---
        history: list[AnnualFigures] = []
        try:
            fin = t.financials          # income statement, columns = fiscal years
            cf = t.cashflow
            for col in sorted(fin.columns):
                year = col.year
                rev = _row(fin, col, "Total Revenue")
                ebitda = _row(fin, col, "EBITDA") or _row(fin, col, "Normalized EBITDA")
                ni = _row(fin, col, "Net Income")
                fcf = _row(cf, col, "Free Cash Flow")
                shares = _row(fin, col, "Basic Average Shares")
                eps = _row(fin, col, "Basic EPS")
                history.append(AnnualFigures(
                    year=year,
                    revenue=_m(rev), ebitda=_m(ebitda), net_income=_m(ni),
                    eps=eps, free_cash_flow=_m(fcf),
                    shares_outstanding=_m(shares),
                ))
        except Exception:
            pass

        hist_px = t.history(period="1y")
        price = info.get("currentPrice") or info.get("regularMarketPrice")
        price_1y = float(hist_px["Close"].iloc[0]) if len(hist_px) else None
        price_6m = (
            float(hist_px["Close"].iloc[len(hist_px) // 2]) if len(hist_px) else None
        )

        ebit = info.get("ebitda")  # yahoo lacks clean EBIT; approximation noted
        interest = None

        return CompanySnapshot(
            ticker=ticker.upper(),
            name=info.get("longName") or info.get("shortName"),
            exchange=info.get("exchange", ""),
            country=info.get("country", ""),
            sector=info.get("sector", ""),
            currency=info.get("currency", ""),
            price=price,
            price_1y_ago=price_1y,
            price_6m_ago=price_6m,
            ma_200d=info.get("twoHundredDayAverage"),
            market_cap=_m(info.get("marketCap")),
            roe=info.get("returnOnEquity"),
            roic=None,  # computed properly with a statements API in V2
            gross_margin=info.get("grossMargins"),
            operating_margin=info.get("operatingMargins"),
            net_debt=_m((info.get("totalDebt") or 0) - (info.get("totalCash") or 0)),
            interest_coverage=interest,
            insider_ownership=info.get("heldPercentInsiders"),
            institutional_ownership=info.get("heldPercentInstitutions"),
            net_insider_buys_12m=None,
            analyst_eps_revision_3m=None,
            dividend_yield=info.get("dividendYield"),
            history=history,
            announcements=[],  # requires an announcements feed (see architecture doc)
        )


def _row(df, col, name):
    try:
        v = df.loc[name, col]
        return None if v is None or v != v else float(v)  # NaN check
    except Exception:
        return None


def _m(v):
    """Convert absolute currency to millions."""
    return None if v is None else round(float(v) / 1e6, 1)
