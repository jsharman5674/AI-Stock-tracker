"""API + engine tests. Run with `pytest` from backend/ (uses sample data)."""
import os

os.environ["DATA_PROVIDER"] = "sample"
os.environ.pop("ANTHROPIC_API_KEY", None)  # AI endpoints degrade gracefully

from fastapi.testclient import TestClient  # noqa: E402

from app.data.sample_provider import SampleProvider  # noqa: E402
from app.main import app  # noqa: E402
from app.scoring.engine import WEIGHTS, compute_score  # noqa: E402

client = TestClient(app)
provider = SampleProvider()


def test_weights_sum_to_100():
    assert sum(WEIGHTS.values()) == 100


def test_scores_in_range_and_explained():
    for t in provider.list_tickers():
        s = compute_score(provider.get_company(t))
        assert 0 <= s.total <= 100, t
        assert len(s.factors) == 10
        for f in s.factors:
            assert 0 <= f.score <= 10
            assert f.explanation  # every factor must explain itself


def test_quality_ordering():
    """A quality compounder must outscore the leveraged junk anchor."""
    msft = compute_score(provider.get_company("MSFT")).total
    lev = compute_score(provider.get_company("LEV.AX")).total
    assert msft > lev + 15


def test_companies_endpoints():
    r = client.get("/companies")
    assert r.status_code == 200 and len(r.json()) >= 5

    r = client.get("/companies/CSL.AX")
    assert r.status_code == 200
    body = r.json()
    # dashboard spec fields
    assert body["price"]["last"] and body["financial_statements"]
    for key in ["roe", "roic", "net_debt_to_ebitda", "dividend_yield"]:
        assert key in body["metrics"]
    assert "insider" in body["ownership"]
    assert body["score"]["total"] > 0

    assert client.get("/companies/NOPE").status_code == 404


def test_price_disconnect_screener():
    r = client.get("/screener/price-disconnect")
    assert r.status_code == 200
    tickers = [m["ticker"] for m in r.json()["matches"]]
    assert "IEL.AX" in tickers          # designed disconnect case
    assert "MSFT" not in tickers        # rising price, must not match


def test_portfolio_build():
    r = client.post("/portfolio/build", json={})
    assert r.status_code == 200
    body = r.json()
    p = body["portfolio"]
    assert 0 < p["expected_return"] < 0.30
    assert 0 < p["risk_volatility"] < 0.60
    weights = [h["weight"] for h in body["holdings"]]
    assert abs(sum(weights) - 1.0) < 1e-3        # 4dp rounding tolerance
    caps = body["effective_caps"]
    assert max(weights) <= caps["max_position"] + 1e-3
    for share in p["sector_diversification"].values():
        assert share <= caps["max_sector"] + 1e-3
    # low-quality anchor excluded by quality floor
    assert any(e["ticker"] == "LEV.AX" for e in body["excluded"])


def test_alerts():
    r = client.get("/alerts")
    assert r.status_code == 200
    body = r.json()
    types = {a["type"] for a in body["alerts"]}
    assert "director_buying" in types            # IEL.AX has +5 net buys
    assert "large_price_move" in types
    assert body["inactive_alert_types"]          # gaps declared, not hidden


def test_ai_endpoints_degrade_without_key():
    r = client.get("/companies/CSL.AX/analysis")
    assert r.status_code == 200 and "error" in r.json()
    r = client.post("/chat", json={"messages": [{"role": "user",
                                                 "content": "Compare CSL and MSFT"}]})
    assert r.status_code == 200 and "error" in r.json()
