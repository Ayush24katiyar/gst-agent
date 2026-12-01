# GST ITC Resolution Tool

CA-firm tool: compare **GSTR-2B** with a client's purchase register, track every mismatch
to resolution, and warn before filing. Deterministic matching; no LLM decides matches or
eligibility; a CA reviews and signs. **No login yet.**

## Setup (under 10 lines)

```powershell
uv sync                                  # Python backend + recon_core
uv run fastapi dev                       # API on http://localhost:8000  (/docs, /health)
npm install                              # one-time, at repo root
npm run app:dev                          # private app on http://localhost:3001
npm run site:dev                         # marketing site on http://localhost:3000
```

Backend tests/lint: `python -m pytest -q` · `python -m ruff check packages apps/api tools tests`
Site build + SEO check: `npm run site:build` · `node apps/site/scripts/check-seo.mjs`
Full Docker stack: `docker compose -f infra/docker-compose.yml up --build`
DB migrations: `alembic upgrade head`

## Layout

```
packages/recon_core   matching core, no web/db deps      apps/api   FastAPI (routers/services)
apps/app              private app (Next.js, noindex)     apps/site  public site (Next.js SSG)
docs                  domain notes, architecture, seo    infra      Docker + Postgres RLS
```

## Read next

`PROJECT_BRIEF.md` · `WHAT_NOT_TO_DO.md` · `docs/architecture.md` · `docs/domain-notes.md`
· `docs/seo.md`. Sample/anonymised data tooling is in `tools/`; tests in `tests/`.
`.env.example` lists every setting (no secrets committed).

## Caveats

Pricing, final domain, and a CA-verified pre-filing formula are **not** finalised. No tax
rule is asserted as fact unless marked VERIFIED in `docs/domain-notes.md`. The app never
gives legal advice or files anything.
