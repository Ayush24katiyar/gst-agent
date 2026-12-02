# GST ITC Resolution Tool

A local-first workspace for CA firms: compare **GSTR-2B** with a client's purchase register,
track every mismatch to resolution, plan **IMS** actions before the 14th, track **Rule 37A**
reversals, and warn before filing. Matching is deterministic; no LLM decides matches or
eligibility; a CA reviews and signs every output.

**Your data stays on your device.** The workspace (clients, uploads, matches, audit trail)
lives in your browser's IndexedDB. The backend is a stateless compute service: it parses and
matches records, returns the result, and stores nothing. There is no account and no shared
database.

## Architecture

```
apps/web ──HTTPS (compute only)──► apps/api ──import──► packages/recon_core
 (Vite UI + IndexedDB)             (FastAPI, stateless)  (pure domain: parsers,
                                                          matcher, IMS, Rule 37A)

apps/site ── public marketing site (Next.js, SSR/SSG, SEO)
```

One dependency direction: UI → HTTP → domain. `recon_core` has no web or database imports.

## Local development

```powershell
uv sync                                          # Python + recon_core
uv run uvicorn apps.api.main:app --reload        # API on http://localhost:8000 (/docs)

cd apps/web; npm install; npm run dev            # workspace UI on http://localhost:5173
cd apps/site; npm install; npm run dev           # marketing site on http://localhost:3000
```

The workspace calls `/api`; Vite proxies it to `http://localhost:8000`. Override ports with
`apps/web/.env.local` (gitignored):

```ini
GST_API_TARGET=http://localhost:8010
GST_WEB_PORT=5175
```

Sample files for the full flow are in `sample-data/` (2B JSON, purchase register, IMS CSV,
supplier 3B status). Upload them in the workspace for period `112025`.

## Quality gates

```powershell
uv run pytest -q                                   # domain + API contract tests
uv run ruff check packages apps/api tools
uv run mypy packages apps/api

cd apps/web; npm run build                         # type check + production build
cd apps/site; npm run build; node scripts/check-seo.mjs
```

The SEO check fails the build if any page misses a unique title, description, canonical,
exactly one H1, Open Graph/Twitter tags, JSON-LD, or contains a noindex tag.

## Deployment

| Piece | Host | Settings |
| --- | --- | --- |
| `apps/site` | Vercel project (root directory `apps/site`) | Next.js; env `NEXT_PUBLIC_SITE_URL`, `NEXT_PUBLIC_APP_URL`, optional `GOOGLE_SITE_VERIFICATION` |
| `apps/web` | Vercel project (root directory `apps/web`) | Vite; `vercel.json` rewrites `/api/*` to the Render API and adds the SPA fallback |
| `apps/api` | Render web service (Docker) | No database, no migrations; `start.sh` runs uvicorn on `$PORT` |

Live: <https://gst-agent.vercel.app> (workspace) · <https://gst-agent-api.onrender.com>
(API) · <https://gst-agent-site.vercel.app> (site).

## Data, privacy and backups

- The workspace is stored in **IndexedDB**; the session name is in **localStorage**.
- Clearing site data deletes the workspace. Use **Backup** in the sidebar to download a
  single JSON file, and **Restore** to import it on the same or another machine.
- Two people on separate browser profiles have separate, isolated workspaces. Sharing a
  profile shares a workspace.
- The compute API receives uploaded records over HTTPS while it parses/matches them and keeps
  no copy, no database and no invoice content in logs.

## Repo layout

```
apps/api/            FastAPI compute service: api/routes/, schemas/, main.py, tests/
apps/web/            Vite + React workspace (local-first UI)
apps/site/           Next.js public site (SEO, guides, FAQ, pricing)
packages/recon_core/ Pure domain engine: parsers/, matcher, IMS, Rule 37A, claims, exports, tests/
sample-data/         Synthetic files for the full demo flow
docs/                architecture, domain notes, SEO decisions, reference material
tools/               synthetic data generator, anonymiser, matcher scoring
```

## Compute API (stateless)

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/health` | Readiness check |
| POST | `/api/parse/file?kind=2b\|books\|ims&expected_period=` | Parse an upload, return normalised records |
| POST | `/api/parse/status3b` | Parse a supplier GSTR-3B filing-status list |
| POST | `/api/match` | Deterministic matching: decisions + queue rows |
| POST | `/api/ims/plan` | Suggested Accept/Reject/Pending actions + follow-ups |
| POST | `/api/ims/export?format=csv\|json` | IMS action sheet / offline-tool JSON |
| POST | `/api/rule37a/tracker` | Rule 37A states, deadlines and supplier messages |
| POST | `/api/rule37a/export` | Rule 37A tracker CSV |
| POST | `/api/claims/check` | Pre-filing credit check |
| POST | `/api/export/items` | Mismatch queue CSV |

## Caveats

- The IMS offline-tool JSON schema is **UNVERIFIED** against a real portal sample; validate
  before a pilot.
- The pre-filing formula and the Rule 37A claimed-ITC basis are arithmetic on uploaded data
  and must be confirmed by a CA.
- The tool never files returns, never submits to the portal, and never decides legal
  admissibility.
- Render's free service spins down when idle, so the first compute call can take ~50s.
