# Upwork API key request — submission pack

Apply at: https://www.upwork.com/developer/keys/apply (log in with your Upwork account first).

## Description (980/1024 chars — paste as-is)

I am an individual freelancer building a personal productivity tool (Upwork Radar) to organize my own freelance workflow. The application uses the GraphQL API for read-only access to: (1) marketplace job postings matching my saved searches, (2) my own freelancer profile, and (3) my own contracts. The data is stored in a local SQLite database on my machine and shown in a local dashboard, where jobs are scored against transparent, configurable rules (client payment verified, client history, hourly rate, competition) so I can decide which jobs are worth applying to. The tool does not submit proposals, send messages, or automate any actions on Upwork - applying remains fully manual through the Upwork website. It is strictly for my personal, internal use as a single user; it is not exposed to third parties, resold, or made public. Request volume is low: a few manual sync runs per day. Stack: Python/FastAPI backend with OAuth2 authorization-code flow and a local React UI.

## Other form fields

| Field | Answer |
|---|---|
| Purpose of the project | Personal tool to filter and prioritize Upwork jobs worth applying to, and to keep a local record of my profile and contracts. |
| Internal or public use | **Internal / personal use only** — single user (me), never exposed to third parties. |
| Client or developer on behalf of a client | Neither — I am a **freelancer requesting for my own account** (pick "freelancer"/self if offered; do NOT pick "developer on behalf of a client"). |
| Company representative email | The email on your Upwork account (use noor.zakaria@jigsol.ai only if that IS your Upwork login email). |
| Key purpose (if asked) | Production (the tool is ready; pre-production only if you prefer to test first). |
| OAuth grant type (if asked) | Authorization Code (web application / confidential client). |
| Callback / redirect URL | `http://127.0.0.1:8600/api/auth/callback` |

## After approval

1. `cd backend`, copy `.env.example` → `.env`
2. Set `UPWORK_CLIENT_ID`, `UPWORK_CLIENT_SECRET`, `UPWORK_MOCK=false`
3. Restart the backend, open Settings → **Connect Upwork account**, approve
4. Validate the GraphQL field names in `backend/app/upwork/queries.py` against the live schema (Upwork GraphQL explorer) — they were written from public docs
5. Click **Sync now**
