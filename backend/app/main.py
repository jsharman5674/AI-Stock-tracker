"""AI Stock Tracker — API.

Run:  uvicorn app.main:app --reload   (from backend/)
Docs: http://localhost:8000/docs
"""
from __future__ import annotations

from dataclasses import asdict

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .alerts import INACTIVE_ALERT_TYPES, evaluate
from .ai.analysis import explain_price_disconnect, generate_analysis
from .ai.chat import chat as ai_chat
from .config import settings
from .data.provider import get_provider
from .portfolio.optimizer import build_portfolio
from .scoring.engine import compute_score
from .screener import is_price_disconnect, price_disconnect_metrics

app = FastAPI(
    title="AI Stock Tracker",
    description="AI-powered investing research platform — company dashboards, "
                "10-factor stock scores, grounded AI analysis, screeners, "
                "portfolio builder, alerts and research chat.",
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware, allow_origins=settings.CORS_ORIGINS,
    allow_methods=["*"], allow_headers=["*"],
)

provider = get_provider(settings.DATA_PROVIDER)


@app.get("/health")
def health():
    return {"status": "ok", "data_provider": settings.DATA_PROVIDER,
            "ai_enabled": bool(settings.ANTHROPIC_API_KEY)}


# ------------------------------------------------------------- companies ---

@app.get("/companies")
def list_companies():
    out = []
    for c in provider.get_all():
        s = compute_score(c)
        out.append({
            "ticker": c.ticker, "name": c.name, "exchange": c.exchange,
            "sector": c.sector, "country": c.country, "price": c.price,
            "market_cap": c.market_cap, "score": round(s.total, 1),
            "confidence": s.confidence,
        })
    return sorted(out, key=lambda x: -(x["score"] or 0))


def _get_or_404(ticker: str):
    c = provider.get_company(ticker)
    if not c:
        raise HTTPException(404, f"unknown ticker {ticker}")
    return c


@app.get("/companies/{ticker}")
def company_dashboard(ticker: str):
    """Full dashboard payload: price, statements history, growth, ratios,
    ownership — everything on the product spec's dashboard list."""
    c = _get_or_404(ticker)
    s = compute_score(c)
    latest = c.history[-1] if c.history else None
    prior = c.history[-2] if len(c.history) >= 2 else None

    def growth(cur, prev):
        return None if not cur or not prev else round(cur / prev - 1, 4)

    return {
        "ticker": c.ticker, "name": c.name, "exchange": c.exchange,
        "sector": c.sector, "country": c.country, "currency": c.currency,
        "price": {
            "last": c.price,
            "change_1y": growth(c.price, c.price_1y_ago),
            "change_6m": growth(c.price, c.price_6m_ago),
            "vs_200d_ma": growth(c.price, c.ma_200d),
            "market_cap_m": c.market_cap,
        },
        "financial_statements": [asdict(y) for y in c.history],
        "metrics": {
            "revenue_growth_yoy": growth(latest.revenue, prior.revenue)
            if latest and prior else None,
            "ebitda_latest_m": latest.ebitda if latest else None,
            "eps_latest": latest.eps if latest else None,
            "free_cash_flow_m": latest.free_cash_flow if latest else None,
            "roe": c.roe, "roic": c.roic,
            "gross_margin": c.gross_margin,
            "operating_margin": c.operating_margin,
            "net_debt_m": c.net_debt,
            "net_debt_to_ebitda": round(c.net_debt / latest.ebitda, 2)
            if c.net_debt is not None and latest and latest.ebitda else None,
            "interest_coverage": c.interest_coverage,
            "dividend_yield": c.dividend_yield,
        },
        "ownership": {
            "insider": c.insider_ownership,
            "institutional": c.institutional_ownership,
            "net_insider_buys_12m": c.net_insider_buys_12m,
        },
        "announcements": c.announcements,
        "score": s.as_dict(),
    }


@app.get("/companies/{ticker}/score")
def company_score(ticker: str):
    return compute_score(_get_or_404(ticker)).as_dict()


@app.get("/companies/{ticker}/analysis")
def company_analysis(ticker: str):
    """AI research report: summary, bull/bear, risks, moat, industry,
    valuation, management — grounded in injected sources with explicit gaps."""
    c = _get_or_404(ticker)
    return generate_analysis(c, compute_score(c))


# -------------------------------------------------------------- screener ---

@app.get("/screener/price-disconnect")
def screener_price_disconnect():
    """Declining share price + rising revenue AND profit."""
    hits, skipped = [], []
    for c in provider.get_all():
        m = price_disconnect_metrics(c)
        if m is None:
            skipped.append({"ticker": c.ticker,
                            "reason": "insufficient price or statement history"})
            continue
        if is_price_disconnect(m):
            hits.append({
                "ticker": c.ticker, "name": c.name, "sector": c.sector,
                "price_change_1y": round(m["price_change_1y"], 4),
                "revenue_growth": round(m["revenue_growth"], 4),
                "profit_growth": round(m["profit_growth"], 4),
                "explain_url": f"/screener/price-disconnect/{c.ticker}/explain",
            })
    return {"matches": hits, "skipped": skipped,
            "criteria": "price ≤ -10% over 12m; revenue and profit ≥ +2% YoY"}


@app.get("/screener/price-disconnect/{ticker}/explain")
def screener_explain(ticker: str):
    """AI explanation of the disconnect, grounded in announcements/reports."""
    c = _get_or_404(ticker)
    m = price_disconnect_metrics(c)
    if m is None:
        raise HTTPException(422, "insufficient data to compute disconnect metrics")
    return explain_price_disconnect(c, m)


# -------------------------------------------------------------- portfolio ---

class PortfolioRequest(BaseModel):
    tickers: list[str] | None = None   # default: whole universe
    max_position: float = 0.15
    max_sector: float = 0.35


@app.post("/portfolio/build")
def portfolio_build(req: PortfolioRequest):
    universe = req.tickers or provider.list_tickers()
    pairs = []
    for t in universe:
        c = provider.get_company(t)
        if c:
            pairs.append((c, compute_score(c)))
    if not pairs:
        raise HTTPException(422, "no valid tickers supplied")
    return build_portfolio(pairs, req.max_position, req.max_sector)


# ----------------------------------------------------------------- alerts ---

@app.get("/alerts")
def alerts():
    firing = []
    for c in provider.get_all():
        firing.extend(evaluate(c, compute_score(c)))
    return {"alerts": firing, "inactive_alert_types": INACTIVE_ALERT_TYPES}


# ------------------------------------------------------------------- chat ---

class ChatRequest(BaseModel):
    messages: list[dict]  # [{role, content}]


@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    if not req.messages:
        raise HTTPException(422, "messages required")
    return ai_chat(req.messages, provider)
