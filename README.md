# GST ITC Resolution Tool

A tool for CA firms that compares GSTR-2B with a client's purchase register, shows every
mismatch, tracks each one until it is fixed, and warns before filing if the planned
credit exceeds what 2B supports. Matching is deterministic code — no LLM decides a match
or eligibility.

Repo: https://github.com/Ayush24katiyar/gst-agent

Production layout: `packages/recon_core` (parsers + matcher), `apps/api` (FastAPI
workspace), `apps/web` (React/Vite), `infra` (Docker Compose + Postgres RLS),
`alembic.ini` (migrations), `main.py` (FastAPI CLI entrypoint).

## Quick start

```powershell
uv sync
python -m apps.api.bootstrap --firm "My CA Firm" --username partner --password "choose-a-password"
$env:GST_TOKEN = "paste-the-token-from-bootstrap"
uv run fastapi dev
# open http://localhost:8000/docs  (health: http://localhost:8000/health)
```

## 1. Requirements

- Python 3.12 and [uv](https://docs.astral.sh/uv/) (`pip install uv`)
- Node.js 18+ (only for the web UI)
- Docker Desktop (only for the full Postgres/Redis/MinIO stack)

## 2. Install

```powershell
uv sync
```

Creates `.venv`, installs FastAPI, SQLAlchemy, Pydantic, the Postgres driver, Alembic
and the local `recon_core` package from `packages/`.

## 3. Create a user and get a token

```powershell
python -m apps.api.bootstrap --firm "My CA Firm" --username partner --password "choose-a-password"
```

Prints a firm id and a token (valid 12 hours). Save it:

```powershell
$env:GST_TOKEN = "paste-the-token-here"
```

To get a fresh token later, log in instead:

```powershell
$token = (Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/auth/token `
  -ContentType application/json -Body '{"username":"partner","password":"choose-a-password"}').token
$env:GST_TOKEN = $token
```

`--role` accepts `partner`, `ca` or `staff`. Only partner/ca may write.

## 4. Start the API

```powershell
uv run fastapi dev          # development, auto-reload, http://127.0.0.1:8000
uv run fastapi run          # production-style, no reload
uv run uvicorn main:app     # plain uvicorn also works
```

`main.py` at the repo root re-exports `app`, so the FastAPI CLI discovers `main:app`
automatically. Add `--port 8123` to change the port.

- Swagger UI: http://localhost:8000/docs
- Health check: http://localhost:8000/health
- On first start the app creates SQLite database `gst_agent.db` in the project root.

To create the schema with Alembic instead of auto-create:

```powershell
alembic upgrade head
```

To use Postgres instead of SQLite:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://gst:gst_local_only@localhost:5432/gst_agent"
```

## 5. Start the web UI

```powershell
cd apps/web
npm install
npm run dev
npm run build      # production bundle in apps/web/dist
```

Open the URL Vite prints (usually http://localhost:5173), sign in with the username and
password from step 3, then paste a period id to load its mismatch items.

## 6. Start the whole stack (Docker)

```powershell
docker compose -f infra/docker-compose.yml up --build
```

Brings up Postgres, Redis, MinIO and the API on port 8000. `infra/row_level_security.sql`
enables row-level security on every tenant table via `app.firm_id`.

## 7. API walkthrough

All endpoints except `POST /api/auth/token` need `Authorization: Bearer <token>`.

| Method | Path | What it does |
| --- | --- | --- |
| POST | `/api/auth/token` | Log in, returns a 12-hour token |
| POST | `/api/clients` | Create a client |
| GET | `/api/clients` | List this firm's clients |
| POST | `/api/clients/{id}/gstins` | Add a GSTIN to a client |
| POST | `/api/gstins/{id}/periods` | Create a return period |
| POST | `/api/periods/{id}/uploads?kind=2b\|books` | Upload and parse 2B JSON / register CSV/XLSX |
| POST | `/api/periods/{id}/match-runs` | Run the deterministic matcher |
| GET | `/api/periods/{id}/items?bucket=` | List mismatch items |
| GET | `/api/periods/{id}/pairs` | List match decisions with reasons |
| PATCH | `/api/items/{id}` | Set owner/status/notes/due date (writes an audit event) |
| GET | `/api/items/{id}/events` | Append-only audit log |
| POST | `/api/periods/{id}/claims/check` | Pre-filing warning |
| GET | `/api/periods/{id}/export` | Download items as CSV |
| DELETE | `/api/clients/{id}` | Delete a client and all its data |

PowerShell walkthrough:

```powershell
$h = @{ Authorization = "Bearer $env:GST_TOKEN" }

# 1. client -> GSTIN -> period
$client = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/clients `
  -Headers $h -ContentType application/json -Body '{"name":"Client A"}'
$gstin = Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/clients/$($client.id)/gstins" `
  -Headers $h -ContentType application/json -Body '{"gstin":"27AAAAA0000A1Z0"}'
$period = Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/gstins/$($gstin.id)/periods" `
  -Headers $h -ContentType application/json -Body '{"fp":"112025"}'

# 2. upload GSTR-2B JSON and the purchase register
curl.exe -X POST -H "Authorization: Bearer $env:GST_TOKEN" `
  -F "file=@path\to\gstr2b.json" `
  "http://localhost:8000/api/periods/$($period.id)/uploads?kind=2b"
curl.exe -X POST -H "Authorization: Bearer $env:GST_TOKEN" `
  -F "file=@path\to\purchase_register.csv" `
  "http://localhost:8000/api/periods/$($period.id)/uploads?kind=books"

# 3. match, then work the items
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/periods/$($period.id)/match-runs" -Headers $h
Invoke-RestMethod -Uri "http://localhost:8000/api/periods/$($period.id)/items" -Headers $h
Invoke-RestMethod -Method Patch -Uri "http://localhost:8000/api/items/ITEM_ID" -Headers $h `
  -ContentType application/json -Body '{"status":"chased","owner":"Supplier contact"}'
Invoke-RestMethod -Uri "http://localhost:8000/api/items/ITEM_ID/events" -Headers $h

# 4. pre-filing check and export
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/periods/$($period.id)/claims/check" `
  -Headers $h -ContentType application/json -Body '{"planned_credit":150000}'
curl.exe -s -H "Authorization: Bearer $env:GST_TOKEN" `
  "http://localhost:8000/api/periods/$($period.id)/export" -o items.csv
```

The pre-filing formula is provisional and marked UNVERIFIED in `docs/domain-notes.md` —
a CA must verify it before a pilot. Real client data must be anonymised first; never
paste it into an AI tool.

## 8. Development commands (local files are gitignored)

```powershell
python tools/synth_gen.py                      # regenerate synthetic fixtures
python -m pytest -q                            # golden, matcher, property and API tests
python -m ruff check packages apps/api tools tests
python -m mypy packages apps/api
python tools/score_matcher.py --two-b tests/synthetic/sample_2b.json `
  --books tests/synthetic/sample_purchase_register.csv `
  --truth tests/synthetic/ground_truth.json
python tools/anonymise.py original.csv anonymised.csv --mapping private/map.json --names "Acme Traders"
```

## 9. Current status

- Phases 1–3 built: dual-schema 2B parser, four-tier deterministic matcher, FastAPI
  workspace with tenant isolation, append-only audit log, pre-filing check, CSV export.
- Verified locally: 45 tests pass, ruff/mypy clean, live API and web UI tested.
- Still needed before pilot: a real anonymised partner 2B + register, ~200 CA-labelled
  rows to agree the precision bar, CA sign-off on the pre-filing formula, and one real
  client-month run.

## 10. Troubleshooting

- `401 Invalid or expired token` — log in again at `POST /api/auth/token` (12-hour expiry).
- `404 Not found` from an id-based endpoint — the id belongs to another firm or no longer
  exists; tenant isolation deliberately hides both cases.
- `no such table` — run the bootstrap command once, or `alembic upgrade head`.
- `fastapi` command not found — re-run `uv sync`; `fastapi[standard]` provides the CLI.
