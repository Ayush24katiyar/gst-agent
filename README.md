# GST ITC Resolution Tool

CA-firm tool: compare **GSTR-2B** with a client's purchase register, track every mismatch
to resolution, and warn before filing. Deterministic matching; no LLM decides matches or
eligibility; a CA reviews and signs. **No login yet.**

## Setup (under 10 lines)

```powershell
uv sync                                  # Python backend + recon_core
uv run fastapi dev                       # API on http://localhost:8000  (/docs, /health)
npm install                              # one-time, at repo root
npm run app:dev                          # private Next.js app on http://localhost:3001
npm run site:dev                         # marketing site on http://localhost:3000
cd apps/web; npm install; npm run dev    # Vite workspace UI on http://localhost:5173
```

Backend tests/lint: `python -m pytest -q` · `python -m ruff check packages apps/api tools tests`
Site build + SEO check: `npm run site:build` · `node apps/site/scripts/check-seo.mjs`
Full Docker stack: `docker compose -f infra/docker-compose.yml up --build`
DB migrations: `alembic upgrade head`

## Layout

```
packages/recon_core   matching core, no web/db deps      apps/api   FastAPI (routers/services)
apps/web              Vite workspace UI                  apps/app   private app (Next.js, noindex)
apps/site             public site (Next.js SSG)          docs       domain notes, architecture, seo
infra                 Docker + Postgres RLS
```

## Web workspace (`apps/web`)

React + TypeScript + Vite + Tailwind. Start the API first; the dev server proxies `/api`
and also calls `http://localhost:8000` via CORS. If those ports are taken, override them
without editing the config:

```powershell
uv run fastapi dev --port 8010                        # API elsewhere
$env:GST_API_TARGET = "http://localhost:8010"; $env:GST_WEB_PORT = "5175"
npm run dev                                            # UI on :5175, proxying :8010
```

- **Dashboard** — firm-wide KPIs and a per-period table with bucket breakdowns.
- **Clients** — create clients, add GSTINs, create return periods.
- **Period workspace** — upload GSTR-2B JSON, the purchase register (CSV/XLSX) and the
  IMS download, run the matcher, then review:
  - **Mismatch queue** — filter/search, item drawer with 2B vs books, reasons and audit trail.
  - **Match decisions** — every pair with tier, score, confidence and reason.
  - **Files & runs** — upload state and run history.
  - **IMS** — suggested Accept/Reject/Pending actions and vendor follow-ups.
  - **Pre-filing check** — planned credit vs 2B-supported amount, with saved history.
- **Rule 37A** — per-GSTIN supplier filing-status tracker and reversal warnings.

## New in this merge

- **IMS workflow (pre-2B)** — parse the IMS Excel/JSON download (`kind=ims`), suggest
  Accept/Reject/Pending deterministically (`POST /api/periods/{id}/ims/actions`), and
  export the action sheet or offline-tool JSON. The JSON schema is UNVERIFIED against a
  real IMS offline-tool sample — validate before a pilot.
- **Rule 37A tracker** — upload a supplier GSTR-3B filing-status list per GSTIN; every
  books document is flagged safe / reversal due / verify on portal, with the 30-Sept
  deadline per financial year and ready-to-send vendor messages. Confirm amounts with a CA
  before a pilot.
- **Synthetic sample data** — fixtures in `sample-data/` (2B JSON, purchase register,
  IMS CSV, supplier 3B status) so the full flow can be exercised without client data.

## API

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
| POST | `/api/periods/{id}/uploads?kind=2b\|books\|ims` | Upload and parse 2B / register / IMS |
| POST | `/api/periods/{id}/match-runs` | Run the deterministic matcher |
| GET | `/api/periods/{id}/items?bucket=&run_id=` | List mismatch items (latest run, enriched) |
| GET | `/api/items/{id}` | One item with both source documents and pair |
| GET | `/api/periods/{id}/pairs` | Match decisions with reasons and documents |
| GET | `/api/periods/{id}/summary` | Uploads, invoice counts, safe ITC, items, runs, claims |
| PATCH | `/api/items/{id}` | Set owner/status/notes/due date (writes an audit event) |
| GET | `/api/items/{id}/events` | Append-only audit log |
| POST | `/api/periods/{id}/ims/actions` | Suggest IMS actions + vendor follow-ups |
| GET | `/api/periods/{id}/ims/actions/export?format=csv\|json` | Action sheet / offline-tool JSON |
| POST | `/api/gstins/{id}/rule37a/status` | Upload supplier GSTR-3B filing-status list |
| GET | `/api/gstins/{id}/rule37a` | Rule 37A tracker per document + supplier messages |
| GET | `/api/gstins/{id}/rule37a/export` | Download the 37A tracker as CSV |
| POST | `/api/periods/{id}/claims/check` | Pre-filing warning |
| GET | `/api/periods/{id}/claims` | Pre-filing check history |
| GET | `/api/periods/{id}/export` | Download items as CSV |
| DELETE | `/api/clients/{id}` | Delete a client and all its data |

## Development commands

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

## Read next

`PROJECT_BRIEF.md` · `WHAT_NOT_TO_DO.md` · `docs/architecture.md` · `docs/domain-notes.md`
· `docs/seo.md`. Sample/anonymised data tooling is in `tools/`; tests in `tests/`.
`.env.example` lists every setting (no secrets committed).

## Caveats

Pricing, final domain, and a CA-verified pre-filing formula are **not** finalised. No tax
rule is asserted as fact unless marked VERIFIED in `docs/domain-notes.md`. The app never
gives legal advice or files anything. Real client data must be anonymised first; never
paste it into an AI tool. Login/logout and multi-tenant switching are intentionally
deferred; the API is single-tenant and needs no token.
