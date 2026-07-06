# Upwork Radar

Personal desktop tool (local web app) that pulls your Upwork data — marketplace **jobs**,
your **profile**, your **contracts** — into a local **SQLite** database and scores jobs with
transparent, editable rules so you can see which ones are worth applying to.

Data is pulled and stored (no live streaming). The database (`backend/data/upwork.db`) is the
foundation for future work: analytics, proposal drafting, trend tracking.

## Run it

Backend (Python 3.12 + [uv](https://docs.astral.sh/uv/)):

```powershell
cd backend
uv sync
uv run uvicorn app.main:app --port 8600
```

Frontend (Node 20+):

```powershell
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** and click **Sync now**.

Out of the box the app runs in **mock mode** (`UPWORK_MOCK=true`) with 20 realistic sample
jobs, a profile, and 6 contracts — everything works end-to-end without any API key.

## Switch to the real Upwork API

1. Request an API key at <https://www.upwork.com/developer> — individual freelancers on any
   plan can apply (describe it as a personal tool; Upwork replies within ~2 weeks).
2. Copy `backend/.env.example` to `backend/.env`, fill in `UPWORK_CLIENT_ID` and
   `UPWORK_CLIENT_SECRET`, set `UPWORK_MOCK=false`, and set your app's redirect URI at Upwork
   to `http://127.0.0.1:8600/api/auth/callback`.
3. Restart the backend, open **Settings → Connect Upwork account**, approve in the browser.
4. Click **Sync now**.

> The GraphQL field names in `backend/app/upwork/queries.py` were written from public docs.
> When your key is approved, validate them against the live schema (Upwork's GraphQL
> explorer) and adjust — the response mappers read defensively, so mismatches degrade to
> empty fields rather than crashes.

## How scoring works

`score(job) = Σ weights of active rules that match`. Rules live in the DB (seeded from
`backend/app/default_rules.json`) and are editable in **Settings**: field (dot-path like
`client.payment_verified`), operator (`eq ne gt gte lt lte contains not_contains in`),
value, weight. Scores are computed at read time, so rule edits apply instantly. Every job
shows a receipt-style breakdown of exactly which rules fired.

## Layout

- `backend/` — FastAPI + SQLAlchemy 2.0 + SQLite. Providers behind one interface:
  `app/upwork/mock.py` (fixtures) and `app/upwork/api.py` (OAuth2 + GraphQL). Sync service
  upserts jobs/profile/contracts; every run is recorded in `sync_runs`.
- `frontend/` — React 19 + TypeScript + Vite + TanStack Query. Pages: Jobs, Job detail,
  Profile, Contracts, Settings.
- `docs/superpowers/specs/` — design spec.

Tests: `cd backend; uv run pytest`
