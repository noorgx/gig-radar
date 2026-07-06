# Upwork Job Radar — Design Spec

**Date:** 2026-07-06
**Status:** Approved by user
**Owner:** Noor Zakaria

## Purpose

A personal desktop tool (local web app) for a freelancer to pull their Upwork data —
marketplace jobs, own profile, own contracts — into a local SQLite database, and score
jobs with transparent, configurable rules to decide which are worth applying to.
Data is **pulled and persisted** (no live streaming); the DB is the foundation for
future backend work (analytics, proposal drafting, trend tracking).

## Decisions

| Decision | Choice | Why |
|---|---|---|
| Upwork access | **Official GraphQL API** (OAuth2) | ToS-compliant; individual freelancers on any plan can request an API key (approval ≤ ~2 weeks). No scraping. |
| Interim mode | **Mock provider** behind the same interface | App is fully usable end-to-end before API key approval; flip `UPWORK_MOCK=false` later, nothing else changes. |
| Packaging | **Local web app first** (FastAPI + React in browser) | Fastest iteration; can be wrapped in Electron/Tauri later without rework. |
| Job scoring | **Rule-based**, rules stored in DB, seeded from config | Transparent score + per-rule breakdown; zero hardcoded values, everything editable in Settings. |
| DB | **SQLite** via SQLAlchemy 2.0 | Single-file, local, perfect for desktop; future services read the same DB. |
| Proposals | Out of scope | Upwork API has no proposal-submission mutation by design. Read-only data collection only. |

## Architecture

```
C:\Work\upwork\
├── backend/                     Python 3.12, uv, FastAPI
│   ├── pyproject.toml
│   ├── .env.example             # all runtime config; nothing hardcoded
│   └── app/
│       ├── main.py              # FastAPI app, CORS, routers, startup init/seed
│       ├── config.py            # pydantic-settings Settings
│       ├── db.py                # engine + session factory
│       ├── models.py            # SQLAlchemy models
│       ├── schemas.py           # Pydantic request/response schemas
│       ├── upwork/
│       │   ├── provider.py      # UpworkProvider protocol: search_jobs / get_profile / get_contracts
│       │   ├── mock.py          # MockUpworkProvider — realistic fixtures
│       │   ├── fixtures/        # jobs.json, profile.json, contracts.json
│       │   ├── api.py           # Real provider: OAuth2 + GraphQL client
│       │   └── queries.py       # GraphQL query documents
│       ├── services/
│       │   ├── sync.py          # provider → normalize → upsert → SyncRun record
│       │   └── scoring.py       # evaluate ScoringRules against a job, return score + breakdown
│       └── api/                 # routers: jobs, profile, contracts, sync, searches, rules, auth
└── frontend/                    React 18 + TypeScript + Vite
    └── src/
        ├── api/                 # typed client over /api (fetch + TanStack Query)
        ├── pages/               # Jobs, JobDetail, Profile, Contracts, Settings
        └── components/          # ScoreBadge, ScoreBreakdown, filters, tables, forms
```

## Data model (SQLite)

- **jobs** — `id` (Upwork job id, PK), title, description, job_type (hourly|fixed),
  budget, hourly_min, hourly_max, currency, skills (JSON), category, subcategory,
  experience_level, duration, workload, proposals_count, posted_at, url,
  client_id → job_clients, source_search_id → saved_searches, raw (JSON),
  first_seen_at, last_seen_at. Upsert key: `id`.
- **job_clients** — id, country, city, total_spent, total_hires, total_posted_jobs,
  payment_verified (bool), avg_rating, reviews_count, raw (JSON).
- **profiles** — id, full_name, title, description, hourly_rate, skills (JSON),
  total_earnings, job_success_score, raw (JSON), synced_at. (Single row in practice.)
- **contracts** — id, title, status, client_name, contract_type, rate, budget,
  started_at, ended_at, total_charged, raw (JSON), synced_at.
- **saved_searches** — id, name, query, filters (JSON: category, job_type, budget_min…),
  active (bool), created_at. User-defined; sync iterates active ones.
- **scoring_rules** — id, name, field (dot-path e.g. `client.payment_verified`),
  operator (eq|ne|gt|gte|lt|lte|contains|not_contains|in), value (JSON), weight (int),
  active (bool). Seeded on first run from `default_rules.json`.
- **sync_runs** — id, started_at, finished_at, status (running|success|error),
  stats (JSON: jobs_upserted, contracts, …), error (text).
- **oauth_tokens** — id, access_token, refresh_token, expires_at, token_type.

`raw` JSON columns keep the full provider payload so future work never needs a re-fetch.

## Scoring

`score(job) = Σ weight of active rules whose predicate matches`. The API returns both
the total and a breakdown `[{rule_name, matched, weight}]`. Computed at read time —
always reflects current rules, no recompute jobs needed at v1 volumes.

Default seed rules (all editable/deletable in Settings): payment verified +20;
client total spent > $10k +15; client rating ≥ 4.5 +10; proposals < 10 +10;
hourly max ≥ $40 +15; description length > 500 chars +5; client total hires > 5 +10.

## REST API (backend → frontend)

- `GET /api/jobs` — filters: `q`, `search_id`, `job_type`, `min_score`, `sort` (score|posted_at), paging. Returns jobs + score + breakdown.
- `GET /api/jobs/{id}` — full job + client + breakdown.
- `GET /api/profile`, `GET /api/contracts`
- `POST /api/sync` — starts background sync; `GET /api/sync/runs` + `GET /api/sync/latest` for status.
- `GET/POST/PUT/DELETE /api/searches`, `GET/POST/PUT/DELETE /api/rules`
- `GET /api/auth/status`, `GET /api/auth/login` (redirect to Upwork), `GET /api/auth/callback`
- `GET /api/health`

## Upwork integration (Phase 2)

- OAuth2 authorization-code flow. Authorize: `https://www.upwork.com/ab/account-security/oauth2/authorize`;
  token: `https://www.upwork.com/api/v3/oauth2/token`; GraphQL: `https://api.upwork.com/graphql`.
  Client ID/secret + redirect URI from `.env`. Tokens persisted in `oauth_tokens`, auto-refresh.
- Queries: `marketplaceJobPostingsSearch` (jobs), freelancer profile query, contracts query.
  **Field names must be validated against the live schema once the API key is approved** —
  they are written from documentation and may need adjustment.
- Provider selection at startup: `UPWORK_MOCK=true` → mock; else real (errors clearly if unauthenticated).

## Error handling

- Sync failures recorded on `sync_runs` (status=error, message); UI shows last run status.
- Real provider: 401 → attempt token refresh once, then surface "reconnect" in UI.
- Rule evaluation on missing fields → rule simply doesn't match (never crashes scoring).

## Testing / verification

- pytest for scoring service (operators, missing fields, weights) and sync upsert idempotency (re-sync doesn't duplicate).
- End-to-end manual verify: mock sync → jobs listed with scores → edit rule → scores change → profile/contracts render.

## Build phases

1. **Phase 1 (now):** scaffold both apps, schema, mock provider, sync, scoring, full UI. Working app on mock data.
2. **Phase 2 (now, dormant):** real OAuth2 + GraphQL provider, activated when the user's API key arrives.
3. **Future (out of scope):** analytics on collected data, proposal drafting, scheduling/auto-sync, desktop shell packaging.
