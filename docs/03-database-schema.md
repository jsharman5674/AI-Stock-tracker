# Database Schema (PostgreSQL 16 + TimescaleDB)

The MVP in this repo computes from provider snapshots in memory; this schema
is the persistence target for Phase 1 (see roadmap). Principles:

- **Point-in-time correctness:** fundamentals rows are immutable per
  (company, fiscal_year, filing_date) so backtests never see restated data
  they couldn't have known.
- **AI auditability:** every AI output stores its exact input payload.
- **Provider-agnostic:** raw provider payloads land in `ingest_raw`; the
  normalised tables are the only thing app code reads.

```sql
-- ============ reference ============
CREATE TABLE companies (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticker          TEXT NOT NULL,            -- CSL.AX
    exchange        TEXT NOT NULL,            -- ASX, NASDAQ
    name            TEXT NOT NULL,
    country         TEXT,
    sector          TEXT,
    industry        TEXT,
    currency        TEXT,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (ticker, exchange)
);

-- ============ market data ============
CREATE TABLE prices (                          -- Timescale hypertable
    company_id      BIGINT NOT NULL REFERENCES companies(id),
    ts              TIMESTAMPTZ NOT NULL,
    open NUMERIC, high NUMERIC, low NUMERIC, close NUMERIC,
    adj_close       NUMERIC,
    volume          BIGINT,
    PRIMARY KEY (company_id, ts)
);
SELECT create_hypertable('prices', 'ts');

CREATE TABLE fundamentals_annual (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    company_id      BIGINT NOT NULL REFERENCES companies(id),
    fiscal_year     INT NOT NULL,
    filing_date     DATE,                      -- point-in-time key
    revenue NUMERIC, ebitda NUMERIC, ebit NUMERIC, net_income NUMERIC,
    eps NUMERIC, free_cash_flow NUMERIC, dividends_per_share NUMERIC,
    shares_outstanding NUMERIC,
    total_debt NUMERIC, cash NUMERIC, interest_expense NUMERIC,
    equity NUMERIC, invested_capital NUMERIC,
    gross_margin NUMERIC, operating_margin NUMERIC,
    roe NUMERIC, roic NUMERIC,
    source          TEXT NOT NULL,             -- eodhd | fmp | manual
    UNIQUE (company_id, fiscal_year, filing_date)
);

CREATE TABLE ownership_snapshots (
    company_id      BIGINT NOT NULL REFERENCES companies(id),
    as_of           DATE NOT NULL,
    insider_pct NUMERIC, institutional_pct NUMERIC,
    PRIMARY KEY (company_id, as_of)
);

CREATE TABLE insider_transactions (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    company_id      BIGINT NOT NULL REFERENCES companies(id),
    announced       DATE NOT NULL,
    insider_name    TEXT,
    direction       TEXT NOT NULL CHECK (direction IN ('buy','sell')),
    value           NUMERIC,
    on_market       BOOLEAN,
    source_doc      TEXT                        -- e.g. Appendix 3Y url
);

CREATE TABLE announcements (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    company_id      BIGINT NOT NULL REFERENCES companies(id),
    published       TIMESTAMPTZ NOT NULL,
    type            TEXT,                       -- results, guidance, agm...
    title           TEXT NOT NULL,
    url             TEXT,
    raw_text        TEXT,                       -- extracted from PDF
    summary         TEXT,                       -- Haiku-generated
    price_sensitive BOOLEAN
);
CREATE INDEX ON announcements (company_id, published DESC);

CREATE TABLE consensus_estimates (              -- V2, needs licensed feed
    company_id      BIGINT NOT NULL REFERENCES companies(id),
    as_of           DATE NOT NULL,
    fiscal_year     INT NOT NULL,
    eps_mean NUMERIC, revenue_mean NUMERIC, num_analysts INT,
    PRIMARY KEY (company_id, as_of, fiscal_year)
);

-- ============ derived ============
CREATE TABLE scores (
    company_id      BIGINT NOT NULL REFERENCES companies(id),
    computed_at     TIMESTAMPTZ NOT NULL,
    total NUMERIC NOT NULL,
    confidence      TEXT NOT NULL,
    factors         JSONB NOT NULL,             -- 10 factor objects w/ explanations
    engine_version  TEXT NOT NULL,              -- reproducibility
    PRIMARY KEY (company_id, computed_at)
);

CREATE TABLE ai_reports (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    company_id      BIGINT NOT NULL REFERENCES companies(id),
    kind            TEXT NOT NULL,              -- analysis | disconnect | chat
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    model           TEXT NOT NULL,
    prompt_version  TEXT NOT NULL,
    input_payload   JSONB NOT NULL,             -- exact grounding sources
    output          JSONB NOT NULL,             -- sections + citations + gaps
    input_tokens INT, output_tokens INT, cost_usd NUMERIC
);

-- ============ users ============
CREATE TABLE users (
    id              UUID PRIMARY KEY,           -- Supabase auth uid
    email           TEXT UNIQUE NOT NULL,
    tier            TEXT NOT NULL DEFAULT 'free',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE watchlists (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id         UUID NOT NULL REFERENCES users(id),
    name            TEXT NOT NULL DEFAULT 'Watchlist'
);
CREATE TABLE watchlist_items (
    watchlist_id    BIGINT NOT NULL REFERENCES watchlists(id) ON DELETE CASCADE,
    company_id      BIGINT NOT NULL REFERENCES companies(id),
    PRIMARY KEY (watchlist_id, company_id)
);

CREATE TABLE portfolios (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id         UUID NOT NULL REFERENCES users(id),
    name            TEXT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE portfolio_holdings (
    portfolio_id    BIGINT NOT NULL REFERENCES portfolios(id) ON DELETE CASCADE,
    company_id      BIGINT NOT NULL REFERENCES companies(id),
    weight NUMERIC, units NUMERIC, cost_base NUMERIC,
    PRIMARY KEY (portfolio_id, company_id)
);

CREATE TABLE alert_subscriptions (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id         UUID NOT NULL REFERENCES users(id),
    company_id      BIGINT REFERENCES companies(id),  -- NULL = whole watchlist
    alert_type      TEXT NOT NULL,
    channel         TEXT NOT NULL DEFAULT 'email',
    params          JSONB
);
CREATE TABLE alert_events (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    company_id      BIGINT NOT NULL REFERENCES companies(id),
    alert_type      TEXT NOT NULL,
    fired_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    severity        TEXT,
    message         TEXT NOT NULL,
    delivered       BOOLEAN NOT NULL DEFAULT FALSE
);

-- ============ ingestion audit ============
CREATE TABLE ingest_raw (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    provider        TEXT NOT NULL,
    entity          TEXT NOT NULL,              -- prices | fundamentals | ...
    ticker          TEXT,
    fetched_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    payload         JSONB NOT NULL
);
```

**Retention/partitioning:** `prices` compressed by Timescale after 90 days;
`ingest_raw` partitioned monthly, dropped after 12 months; `ai_reports` kept
indefinitely (audit trail is a compliance asset).
