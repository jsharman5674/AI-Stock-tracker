"""Sample data provider.

Realistic (but illustrative — NOT live) figures for a small ASX + US universe
so the whole platform runs with zero network access or API keys. Numbers are
loosely modelled on FY2023-24 public filings but should never be presented to
end users as current market data.

Includes deliberate variety so every feature has something to show:
- Quality compounders (CSL, MSFT)
- A "price disconnect" case (declining share price, rising revenue/profit):
  IEL.AX and PME-like profile via NAN.AX
- A leveraged, low-quality name (LEV.AX, fictional) to anchor the low end
"""
from __future__ import annotations

from .provider import AnnualFigures, CompanySnapshot, DataProvider


def _hist(rows: list[tuple]) -> list[AnnualFigures]:
    return [
        AnnualFigures(
            year=r[0], revenue=r[1], ebitda=r[2], net_income=r[3], eps=r[4],
            free_cash_flow=r[5], dividends_per_share=r[6], shares_outstanding=r[7],
        )
        for r in rows
    ]


_COMPANIES: dict[str, CompanySnapshot] = {}


def _add(c: CompanySnapshot):
    _COMPANIES[c.ticker] = c


_add(CompanySnapshot(
    ticker="CSL.AX", name="CSL Limited", exchange="ASX", country="Australia",
    sector="Healthcare", currency="USD",
    price=285.0, price_1y_ago=270.0, price_6m_ago=295.0, ma_200d=282.0,
    market_cap=138_000,
    roe=0.17, roic=0.13, gross_margin=0.54, operating_margin=0.27,
    net_debt=10_900, interest_coverage=8.5,
    insider_ownership=0.006, institutional_ownership=0.62,
    net_insider_buys_12m=3, analyst_eps_revision_3m=0.02, dividend_yield=0.012,
    history=_hist([
        # year, revenue, ebitda, net_income, eps, fcf, dps, shares (M)
        (2020, 9_151, 3_264, 2_103, 4.63, 1_650, 2.02, 454),
        (2021, 10_310, 3_741, 2_375, 5.22, 2_010, 2.22, 455),
        (2022, 10_562, 3_835, 2_255, 4.81, 1_820, 2.22, 469),
        (2023, 13_310, 4_463, 2_194, 4.56, 1_640, 2.36, 481),
        (2024, 14_800, 5_240, 2_642, 5.48, 2_580, 2.64, 482),
    ]),
    announcements=[
        {"date": "2024-08-13", "type": "FY24 Results",
         "title": "CSL FY24 full year results",
         "summary": "NPATA of $2.9bn up 11% at constant currency. Behring gross "
                    "margin recovery on track; plasma collection costs down. "
                    "FY25 guidance: NPATA $3.2-3.3bn."},
        {"date": "2024-10-15", "type": "AGM",
         "title": "AGM trading update",
         "summary": "Reaffirmed FY25 guidance; noted softer vaccine (Seqirus) "
                    "season affecting near-term revenue mix."},
    ],
))

# Price-disconnect case: revenue & profit up strongly, share price down.
_add(CompanySnapshot(
    ticker="IEL.AX", name="IDP Education", exchange="ASX", country="Australia",
    sector="Consumer Services", currency="AUD",
    price=13.50, price_1y_ago=22.0, price_6m_ago=16.0, ma_200d=16.8,
    market_cap=3_760,
    roe=0.28, roic=0.24, gross_margin=0.55, operating_margin=0.22,
    net_debt=-180, interest_coverage=25.0,
    insider_ownership=0.011, institutional_ownership=0.71,
    net_insider_buys_12m=5, analyst_eps_revision_3m=-0.09, dividend_yield=0.033,
    history=_hist([
        (2020, 587, 108, 68, 0.25, 55, 0.13, 272),
        (2021, 528, 92, 40, 0.14, 60, 0.08, 278),
        (2022, 793, 190, 103, 0.37, 140, 0.27, 278),
        (2023, 982, 260, 149, 0.53, 175, 0.42, 278),
        (2024, 1_037, 285, 155, 0.56, 190, 0.44, 279),
    ]),
    announcements=[
        {"date": "2024-08-21", "type": "FY24 Results",
         "title": "IDP Education FY24 results",
         "summary": "Revenue up 6% to $1.04bn, NPAT up 4%. IELTS volumes fell "
                    "18% in H2 as Canada, UK and Australia tightened student "
                    "visa policy. Management flagged a 20-25% decline in the "
                    "international student placement market for FY25."},
        {"date": "2024-05-09", "type": "Market Update",
         "title": "Trading update: student visa policy changes",
         "summary": "Canada capped international student permits; Australia "
                    "raised visa financial requirements. Company expects "
                    "material volume headwinds despite market share gains."},
    ],
))

# Second disconnect-flavoured case: profitable growth, price flat/down on valuation.
_add(CompanySnapshot(
    ticker="NAN.AX", name="Nanosonics", exchange="ASX", country="Australia",
    sector="Healthcare", currency="AUD",
    price=3.10, price_1y_ago=4.40, price_6m_ago=3.40, ma_200d=3.55,
    market_cap=940,
    roe=0.09, roic=0.08, gross_margin=0.78, operating_margin=0.09,
    net_debt=-120, interest_coverage=None,
    insider_ownership=0.052, institutional_ownership=0.48,
    net_insider_buys_12m=2, analyst_eps_revision_3m=-0.04, dividend_yield=0.0,
    history=_hist([
        (2020, 100, 15, 10, 0.033, 8, 0.0, 300),
        (2021, 103, 12, 9, 0.030, 6, 0.0, 301),
        (2022, 121, 16, 11, 0.036, 9, 0.0, 302),
        (2023, 166, 28, 20, 0.066, 16, 0.0, 303),
        (2024, 170, 26, 13, 0.043, 18, 0.0, 304),
    ]),
    announcements=[
        {"date": "2024-08-26", "type": "FY24 Results",
         "title": "Nanosonics FY24 results",
         "summary": "Revenue up 2% in a year of US hospital capital budget "
                    "freezes; installed base grew 8%. Coris regulatory "
                    "submission on track. Profit fell on R&D step-up."},
    ],
))

_add(CompanySnapshot(
    ticker="WES.AX", name="Wesfarmers", exchange="ASX", country="Australia",
    sector="Consumer Discretionary", currency="AUD",
    price=71.0, price_1y_ago=64.0, price_6m_ago=66.0, ma_200d=68.0,
    market_cap=80_500,
    roe=0.30, roic=0.15, gross_margin=0.34, operating_margin=0.09,
    net_debt=8_600, interest_coverage=12.0,
    insider_ownership=0.004, institutional_ownership=0.55,
    net_insider_buys_12m=1, analyst_eps_revision_3m=0.01, dividend_yield=0.027,
    history=_hist([
        (2020, 30_846, 3_942, 1_697, 1.50, 2_800, 1.52, 1_133),
        (2021, 33_941, 4_402, 2_380, 2.10, 2_500, 1.78, 1_133),
        (2022, 36_838, 4_502, 2_352, 2.08, 2_300, 1.80, 1_133),
        (2023, 43_550, 5_390, 2_465, 2.18, 3_300, 1.91, 1_133),
        (2024, 44_189, 5_780, 2_557, 2.26, 3_800, 1.98, 1_134),
    ]),
    announcements=[
        {"date": "2024-08-29", "type": "FY24 Results",
         "title": "Wesfarmers FY24 results",
         "summary": "NPAT up 3.7%; Bunnings and Kmart earnings growth offset "
                    "lithium (Covalent) start-up losses and a weaker WesCEF."},
    ],
))

_add(CompanySnapshot(
    ticker="XRO.AX", name="Xero", exchange="ASX", country="Australia",
    sector="Technology", currency="NZD",
    price=150.0, price_1y_ago=118.0, price_6m_ago=135.0, ma_200d=138.0,
    market_cap=23_000,
    roe=0.12, roic=0.11, gross_margin=0.88, operating_margin=0.13,
    net_debt=-800, interest_coverage=15.0,
    insider_ownership=0.015, institutional_ownership=0.66,
    net_insider_buys_12m=0, analyst_eps_revision_3m=0.06, dividend_yield=0.0,
    history=_hist([
        (2020, 718, 139, 3, 0.02, 27, 0.0, 142),
        (2021, 849, 191, 20, 0.14, 57, 0.0, 148),
        (2022, 1_100, 212, -9, -0.06, 2, 0.0, 150),
        (2023, 1_400, 302, -114, -0.76, 102, 0.0, 151),
        (2024, 1_714, 527, 175, 1.16, 342, 0.0, 152),
    ]),
    announcements=[
        {"date": "2024-05-23", "type": "FY24 Results",
         "title": "Xero FY24 results",
         "summary": "Rule of 40 achieved: revenue +22%, FCF margin 20%. "
                    "Price increases and product bundling drove ARPU."},
    ],
))

_add(CompanySnapshot(
    ticker="MSFT", name="Microsoft", exchange="NASDAQ", country="United States",
    sector="Technology", currency="USD",
    price=440.0, price_1y_ago=370.0, price_6m_ago=415.0, ma_200d=420.0,
    market_cap=3_270_000,
    roe=0.35, roic=0.28, gross_margin=0.70, operating_margin=0.44,
    net_debt=-30_000, interest_coverage=40.0,
    insider_ownership=0.001, institutional_ownership=0.73,
    net_insider_buys_12m=-4, analyst_eps_revision_3m=0.03, dividend_yield=0.007,
    history=_hist([
        (2020, 143_015, 65_755, 44_281, 5.76, 45_234, 2.04, 7_610),
        (2021, 168_088, 81_602, 61_271, 8.05, 56_118, 2.24, 7_547),
        (2022, 198_270, 97_982, 72_738, 9.65, 65_149, 2.48, 7_496),
        (2023, 211_915, 102_384, 72_361, 9.68, 59_475, 2.72, 7_446),
        (2024, 245_122, 125_982, 88_136, 11.80, 74_071, 3.00, 7_433),
    ]),
    announcements=[
        {"date": "2024-07-30", "type": "FY24 Results",
         "title": "Microsoft FY24 Q4 earnings",
         "summary": "Azure +29% cc; AI services contributed 8 points of Azure "
                    "growth. Capex guidance raised materially for AI capacity."},
    ],
))

_add(CompanySnapshot(
    ticker="AAPL", name="Apple", exchange="NASDAQ", country="United States",
    sector="Technology", currency="USD",
    price=228.0, price_1y_ago=192.0, price_6m_ago=215.0, ma_200d=210.0,
    market_cap=3_460_000,
    roe=1.60, roic=0.55, gross_margin=0.46, operating_margin=0.31,
    net_debt=50_000, interest_coverage=30.0,
    insider_ownership=0.001, institutional_ownership=0.62,
    net_insider_buys_12m=-6, analyst_eps_revision_3m=0.00, dividend_yield=0.004,
    history=_hist([
        (2020, 274_515, 77_344, 57_411, 3.28, 73_365, 0.80, 17_528),
        (2021, 365_817, 120_233, 94_680, 5.61, 92_953, 0.85, 16_865),
        (2022, 394_328, 130_541, 99_803, 6.11, 111_443, 0.90, 16_326),
        (2023, 383_285, 125_820, 96_995, 6.13, 99_584, 0.94, 15_813),
        (2024, 391_035, 134_661, 93_736, 6.08, 108_807, 0.98, 15_408),
    ]),
    announcements=[
        {"date": "2024-11-01", "type": "FY24 Results",
         "title": "Apple FY24 Q4 earnings",
         "summary": "Services revenue at all-time high; iPhone 16 cycle begins. "
                    "EPS flat on one-off EU tax charge."},
    ],
))

# Fictional low-quality leveraged name to anchor the bottom of the score range.
_add(CompanySnapshot(
    ticker="LEV.AX", name="Leverage Corp (illustrative)", exchange="ASX",
    country="Australia", sector="Industrials", currency="AUD",
    price=1.20, price_1y_ago=2.10, price_6m_ago=1.55, ma_200d=1.60,
    market_cap=480,
    roe=0.04, roic=0.03, gross_margin=0.18, operating_margin=0.04,
    net_debt=950, interest_coverage=1.6,
    insider_ownership=0.002, institutional_ownership=0.21,
    net_insider_buys_12m=-3, analyst_eps_revision_3m=-0.18, dividend_yield=0.0,
    history=_hist([
        (2020, 890, 95, 22, 0.06, 12, 0.02, 380),
        (2021, 920, 88, 15, 0.04, -8, 0.02, 392),
        (2022, 905, 72, 5, 0.012, -25, 0.0, 401),
        (2023, 940, 78, 8, 0.02, -5, 0.0, 400),
        (2024, 955, 80, 10, 0.025, 3, 0.0, 400),
    ]),
    announcements=[
        {"date": "2024-08-30", "type": "FY24 Results",
         "title": "FY24 results and refinancing update",
         "summary": "Covenant waiver obtained; refinancing of $400m facility "
                    "due FY26 remains under negotiation."},
    ],
))


class SampleProvider(DataProvider):
    def list_tickers(self) -> list[str]:
        return list(_COMPANIES.keys())

    def get_company(self, ticker: str) -> CompanySnapshot | None:
        return _COMPANIES.get(ticker.upper())
