# GST ITC Resolution Tool

A tool for CA firms that compares GSTR-2B with a client's purchase register, shows every
mismatch, tracks each one until it is fixed, and warns before filing if the planned
credit exceeds what 2B supports. Matching is deterministic code — no LLM decides a match
or eligibility.

Repo: https://github.com/Ayush24katiyar/gst-agent

Production layout: `packages/recon_core` (parsers + matcher), `apps/api` (FastAPI
workspace), `apps/web` (React/Vite), `infra` (Docker Compose + Postgres RLS),
`alembic.ini` (migrations), `main.py` (FastAPI CLI entrypoint).

**Auth note:** there is no login or logout yet. The API runs in single-tenant mode and
needs no token. Sign-in/out and multi-tenancy will be added later.

## Quick start

```powershell
uv sync
uv run fastapi dev
# open http://localhost:8000/docs  (health: http://localhost:8000/health)
```

Web UI:

```powershell
cd apps/web
npm install
npm run dev      # http://localhost:5173
```

The Vite dev server proxies `/api` to `http://localhost:8000`, so start the API first.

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

## 3. Start the API

```powershell
uv run fastapi dev          # development, auto-reload, http://127.0.0.1:8000
uv run fastapi run          # production-style, no reload
uv run uvicorn main:app     # plain uvicorn also works
```

`main.py` at the repo root re-exports `app`, so the FastAPI CLI discovers `main:app`
automatically. Add `--port 8123` to change the port.

- Swagger UI: http://localhost:8000/docs
- Health check: http://localhost:8000/health
- On first start the app creates SQLite database `gst_agent.db` in the project root
  and a single local firm record.

To create the schema with Alembic instead of auto-create:

```powershell
alembic upgrade head
```

To use Postgres instead of SQLite:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://gst:gst_local_only@localhost:5432/gst_agent"
```

## 4. Start the web UI

The frontend lives in **`apps/web/`** (React + TypeScript + Vite + Tailwind). Its entry
point is `apps/web/src/main.tsx`; the app shell is in `src/components/layout/AppShell.tsx`.

```powershell
cd apps/web
npm install
npm run dev      # dev server on http://localhost:5173
npm run build    # type-check + production bundle in apps/web/dist
```

The UI covers the whole workflow:

- **Dashboard** — firm-wide KPIs (clients, periods, open items, ITC supported by 2B) and a
  per-period table with bucket breakdowns.
- **Clients** — create clients, add GSTINs, create return periods.
- **Period workspace** — upload GSTR-2B JSON and the purchase register (CSV/XLSX), run the
  matcher, then work four tabs:
  - **Mismatch queue** — filter by bucket/status, search, and open a drawer to see the 2B vs
    books comparison, reason codes, owner/status/due/notes, and the append-only audit trail.
  - **Match decisions** — every pair with tier, score, confidence and reason text.
  - **Files & runs** — upload state and run history.
  - **Pre-filing check** — planned credit vs 2B-supported amount, with saved history.
- **Export CSV** — downloads the latest run's items with document and amount columns.

No login is needed; the API is single-tenant.

## 5. Start the whole stack (Docker)

```powershell
docker compose -f infra/docker-compose.yml up --build
```

Brings up Postgres, Redis, MinIO and the API on port 8000. `infra/row_level_security.sql`
enables row-level security on every tenant table; the API sets `app.firm_id` for the
single local tenant.

## 6. API walkthrough

No authorization header is needed.

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/health` | Readiness check |
| GET | `/api/dashboard` | Firm-wide totals and per-period summary |
| POST | `/api/clients` | Create a client |
| GET | `/api/clients` | List clients (with GSTIN/period counts) |
| GET | `/api/clients/{id}/gstins` | List a client's GSTINs, each with its periods |
| POST | `/api/clients/{id}/gstins` | Add a GSTIN to a client |
| GET | `/api/gstins/{id}/periods` | List a GSTIN's return periods |
| POST | `/api/gstins/{id}/periods` | Create a return period |
| GET | `/api/periods/{id}` | Period detail (client, GSTIN, fp) |
| POST | `/api/periods/{id}/uploads?kind=2b\|books\|ims` | Upload and parse 2B JSON / register CSV/XLSX / IMS download |
| POST | `/api/periods/{id}/match-runs` | Run the deterministic matcher |
| GET | `/api/periods/{id}/items?bucket=` | List mismatch items (latest run; enriched) |
| GET | `/api/items/{id}` | One item with both source documents and pair |
| GET | `/api/periods/{id}/pairs` | List match decisions with reasons and documents |
| GET | `/api/periods/{id}/summary` | Uploads, invoice counts, safe ITC, item counts, runs, claims |
| PATCH | `/api/items/{id}` | Set owner/status/notes/due date (writes an audit event) |
| GET | `/api/items/{id}/events` | Append-only audit log |
| POST | `/api/periods/{id}/ims/actions` | Suggest IMS Accept/Reject/Pending per record + vendor follow-ups |
| GET | `/api/periods/{id}/ims/actions/export?format=csv\|json` | Download the action sheet / offline-tool JSON |
| POST | `/api/gstins/{id}/rule37a/status` | Upload supplier GSTR-3B filing-status list (CSV/XLSX) |
| GET | `/api/gstins/{id}/rule37a` | Rule 37A tracker: per-document reversal state + supplier messages |
| GET | `/api/gstins/{id}/rule37a/export` | Download the 37A tracker as CSV |
| POST | `/api/periods/{id}/claims/check` | Pre-filing warning |
| GET | `/api/periods/{id}/claims` | Pre-filing check history |
| GET | `/api/periods/{id}/export` | Download items as CSV |
| DELETE | `/api/clients/{id}` | Delete a client and all its data |

PowerShell walkthrough:

```powershell
# 1. client -> GSTIN -> period
$client = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/clients `
  -ContentType application/json -Body '{"name":"Client A"}'
$gstin = Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/clients/$($client.id)/gstins" `
  -ContentType application/json -Body '{"gstin":"27AAAAA0000A1Z0"}'
$period = Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/gstins/$($gstin.id)/periods" `
  -ContentType application/json -Body '{"fp":"112025"}'

# 2. upload GSTR-2B JSON and the purchase register
curl.exe -X POST -F "file=@path\to\gstr2b.json" `
  "http://localhost:8000/api/periods/$($period.id)/uploads?kind=2b"
curl.exe -X POST -F "file=@path\to\purchase_register.csv" `
  "http://localhost:8000/api/periods/$($period.id)/uploads?kind=books"

# 3. match, then work the items
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/periods/$($period.id)/match-runs"
Invoke-RestMethod -Uri "http://localhost:8000/api/periods/$($period.id)/items"
Invoke-RestMethod -Method Patch -Uri "http://localhost:8000/api/items/ITEM_ID" `
  -ContentType application/json -Body '{"status":"chased","owner":"Supplier contact"}'
Invoke-RestMethod -Uri "http://localhost:8000/api/items/ITEM_ID/events"

# 4. pre-filing check and export
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/periods/$($period.id)/claims/check" `
  -ContentType application/json -Body '{"planned_credit":150000}'
curl.exe -s "http://localhost:8000/api/periods/$($period.id)/export" -o items.csv
```

The pre-filing formula is provisional and marked UNVERIFIED in `docs/domain-notes.md` —
a CA must verify it before a pilot. Real client data must be anonymised first; never
paste it into an AI tool.

## 7. Development commands (local files are gitignored)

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

## 8. Current status

- Phases 1–3 built: dual-schema 2B parser, four-tier deterministic matcher, FastAPI
  workspace with append-only audit log, provisional pre-filing check, CSV export.
- **IMS workflow built** (pre-2B): parse the IMS Excel/JSON download (`kind=ims`),
  deterministic Accept/Reject/Pending suggester (`POST /api/periods/{id}/ims/actions`),
  action sheet + offline-tool JSON export, and vendor follow-up messages for
  in-books-not-in-IMS records. The JSON export schema is UNVERIFIED against a real
  IMS offline-tool sample — validate before a pilot.
- **Rule 37A tracker built**: upload the supplier GSTR-3B filing-status list per
  GSTIN, and every books document is flagged safe / reversal due / verify on
  portal, with the 30-Sept deadline per financial year and ready-to-send vendor
  messages. The claimed-ITC basis is the tax total of the books row; a CA must
  confirm amounts before a pilot.
- Web workspace built: dashboard, client/GSTIN/period navigation, uploads, mismatch queue
  with an item drawer and audit trail, match-decision review, and pre-filing check.
- Login/logout and multi-tenant switching are intentionally deferred; the API is
  single-tenant and needs no token.
- Still needed before pilot: a real anonymised partner 2B + register, ~200 CA-labelled
  rows to agree the precision bar, CA sign-off on the pre-filing formula, and one real
  client-month run.

## 9. Troubleshooting

- `404 Not found` from an id-based endpoint — that id does not exist.
- `no such table` — start the API once (it creates tables) or run `alembic upgrade head`.
- `fastapi` command not found — re-run `uv sync`; `fastapi[standard]` provides the CLI.
