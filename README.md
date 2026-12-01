# GST ITC Resolution Tool

A tool for CA firms that compares GSTR-2B with a client's purchase register, shows every
mismatch, tracks resolution, and warns before filing if the planned credit exceeds what
2B supports. Matching is deterministic code — no LLM decides a match or eligibility.

Production layout: `packages/recon_core` (parsers + matcher), `apps/api` (FastAPI
workspace), `apps/web` (React/Vite), `infra` (Docker Compose + Postgres RLS),
`alembic.ini` (migrations).

## 1. Requirements

- Python 3.12, [uv](https://docs.astral.sh/uv/) (`pip install uv`)
- Node.js 18+ (only for the web UI)
- Docker Desktop (only for the full stack / Postgres)

## 2. Install

```powershell
uv sync
```

This creates `.venv`, installs FastAPI, SQLAlchemy, Pydantic, Postgres driver, Alembic
and the `recon_core` package from `packages/`.

## 3. Create the first user

```powershell
python -m apps.api.bootstrap --firm "My CA Firm" --username partner --password "choose-a-password"
```

Output contains a firm id and an API token. Save the token:

```powershell
$env:GST_TOKEN = "paste-the-token-here"
```

(To create a second user in the same firm, use `python -m apps.api.bootstrap` again —
note it creates a new firm each time. Additional users inside a firm are created by
inserting a row into `users`, or via your own admin endpoint.)

## 4. Start the API

```powershell
uv run fastapi dev          # development, auto-reload, http://127.0.0.1:8000
uv run fastapi run          # production-style, no reload
uv run uvicorn main:app     # plain uvicorn also works
```

`main.py` at the repo root re-exports the app, so the FastAPI CLI finds `main:app`
automatically (no path argument needed). Add a port with `--port 8123` if needed.

Open http://localhost:8000/docs for the interactive API reference and
http://localhost:8000/health for a readiness check. On first start the app creates
the SQLite database `gst_agent.db` in the project root.

For a fresh database with migrations instead of auto-create:

```powershell
alembic upgrade head
```

Set `DATABASE_URL` to use Postgres instead of SQLite:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://gst:gst_local_only@localhost:5432/gst_agent"
```

## 5. Start the web UI

```powershell
cd apps/web
npm install
npm run dev
```

Open the URL Vite prints (usually http://localhost:5173), sign in with the username and
password from step 3, then paste a period id to load its mismatch items.

## 6. Start the whole stack (Docker)

```powershell
docker compose -f infra/docker-compose.yml up --build
```

Brings up Postgres, Redis, MinIO and the API on port 8000. The Postgres init script
`infra/row_level_security.sql` enables row-level security on every tenant table.

## 7. API walkthrough (curl / PowerShell)

All requests except login need `Authorization: Bearer <token>`.

```powershell
$h = @{ Authorization = "Bearer $env:GST_TOKEN" }

# 1. create a client, its GSTIN, and a return period
$client = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/clients `
  -Headers $h -ContentType application/json -Body '{"name":"Client A"}'
$gstin = Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/clients/$($client.id)/gstins" `
  -Headers $h -ContentType application/json -Body '{"gstin":"27AAAAA0000A1Z0"}'
$period = Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/gstins/$($gstin.id)/periods" `
  -Headers $h -ContentType application/json -Body '{"fp":"112025"}'

# 2. upload the two files (GSTR-2B JSON from the portal, purchase register CSV/XLSX)
curl.exe -X POST -H "Authorization: Bearer $env:GST_TOKEN" `
  -F "file=@path\to\gstr2b.json" `
  "http://localhost:8000/api/periods/$($period.id)/uploads?kind=2b"
curl.exe -X POST -H "Authorization: Bearer $env:GST_TOKEN" `
  -F "file=@path\to\purchase_register.csv" `
  "http://localhost:8000/api/periods/$($period.id)/uploads?kind=books"

# 3. run the matcher
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/periods/$($period.id)/match-runs" -Headers $h

# 4. see the results and work the items
Invoke-RestMethod -Uri "http://localhost:8000/api/periods/$($period.id)/items?bucket=matched_with_differences" -Headers $h
Invoke-RestMethod -Method Patch -Uri "http://localhost:8000/api/items/ITEM_ID" -Headers $h `
  -ContentType application/json -Body '{"status":"chased","owner":"Supplier contact"}'
Invoke-RestMethod -Uri "http://localhost:8000/api/items/ITEM_ID/events" -Headers $h   # append-only audit log

# 5. pre-filing check and export
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/periods/$($period.id)/claims/check" `
  -Headers $h -ContentType application/json -Body '{"planned_credit":150000}'
Invoke-WebRequest -Uri "http://localhost:8000/api/periods/$($period.id)/export" -Headers $h `
  -OutFile items.csv
```

Other useful endpoints: `GET /api/clients`, `GET /api/periods/{id}/pairs`,
`DELETE /api/clients/{id}`.

The pre-filing formula is provisional and marked UNVERIFIED in `docs/domain-notes.md` —
a CA must verify it before a pilot. Real client data must be anonymised first; never
paste it into an AI tool.

## 8. Development commands (local only — tests/tools are gitignored)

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

## 9. Troubleshooting

- `401 Invalid or expired token` — run the bootstrap command again with a new username,
  or log in at `POST /api/auth/token` to get a fresh token (12-hour expiry).
- `404 Not found` from any id-based endpoint — the id belongs to another firm, or no
  longer exists. Tenant isolation deliberately hides both cases.
- `no such table` — run `python -m apps.api.bootstrap ...` once, or `alembic upgrade head`.
