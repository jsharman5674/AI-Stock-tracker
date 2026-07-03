# API Architecture

REST + JSON via FastAPI; OpenAPI docs auto-served at `/docs`. The MVP
endpoints below are implemented in `backend/app/main.py` and tested in
`backend/tests/`. V2 additions are marked.

## Conventions

- Auth: `Authorization: Bearer <supabase-jwt>` (V2 — MVP is open/local).
- Errors: FastAPI problem-shape `{"detail": ...}` with proper status codes.
- AI endpoints degrade gracefully: without `ANTHROPIC_API_KEY` they return a
  structured `error` + `hint` instead of failing, so the rest of the product
  is testable in isolation.
- Data gaps are always first-class fields (`data_gaps`, `skipped`,
  `inactive_alert_types`) — never omitted silently.

## Endpoints (MVP — implemented)

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness + which data provider + AI enabled |
| GET | `/companies` | Universe list ranked by score |
| GET | `/companies/{ticker}` | Full dashboard payload (price, statements, metrics, ownership, announcements, score) |
| GET | `/companies/{ticker}/score` | 10-factor score with explanations & gaps |
| GET | `/companies/{ticker}/analysis` | AI research report (8 sections, cited, gap-listed) |
| GET | `/screener/price-disconnect` | Falling price + rising revenue & profit |
| GET | `/screener/price-disconnect/{ticker}/explain` | AI explanation grounded in announcements |
| POST | `/portfolio/build` | Suggested allocation `{tickers?, max_position?, max_sector?}` |
| GET | `/alerts` | All firing alerts + declared-inactive alert types |
| POST | `/chat` | Research chat `{messages: [{role, content}]}` |

### Example: score payload shape

```json
{
  "ticker": "IEL.AX",
  "total": 66.8,
  "confidence": "high",
  "factors": [
    {
      "factor": "growth",
      "score": 7.9,
      "weight": 12,
      "weighted": 9.5,
      "explanation": "Revenue CAGR 15.3% and EPS CAGR 22.4% over 5 reported years...",
      "data_gaps": []
    }
  ]
}
```

### Example: AI analysis grounding contract

Every section: `{"text": "...", "sources": ["announcement_0", "fundamentals"]}`
plus top-level `data_gaps: ["5-year insider transaction history", ...]` and a
`disclaimer`. Enforced by a JSON schema through Claude structured outputs —
the model *cannot* return an unstructured blob.

## V2 additions

| Method | Path | Purpose |
|---|---|---|
| POST | `/auth/*` | Delegated to Supabase |
| GET/POST | `/watchlists`, `/portfolios` | Persistence (RLS-protected) |
| POST | `/alerts/subscriptions` | Per-user alert routing (email/push/webhook) |
| GET | `/companies/{t}/analysis?async=1` | Job id + webhook/polling for long reports |
| GET | `/screeners/custom` | User-defined screens (query DSL) |
| GET | `/compare?tickers=A,B` | Server-rendered comparison used by chat too |
| WS | `/chat/stream` | Token streaming for chat UX |

## Cross-cutting

- **Caching:** dashboard + score payloads cached in Redis, keyed by
  (ticker, data-version), invalidated by the ingestion pipeline.
- **Rate limiting:** per-user token bucket; AI endpoints metered per tier.
- **Versioning:** breaking changes via `/v2/...` prefix; scoring engine
  version travels inside score payloads (`engine_version`) for reproducibility.
- **Idempotent ingestion:** provider fetches upsert on natural keys; raw
  payloads audited in `ingest_raw`.
