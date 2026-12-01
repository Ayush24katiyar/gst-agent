# Architecture

Monorepo. Clear boundaries; no cross-imports between apps except through shared
`packages`. Core matching has no web or database dependencies.

```
.
├── PROJECT_BRIEF.md / WHAT_NOT_TO_DO.md / README.md
├── docs/            domain-notes.md, architecture.md, seo.md, reference/
├── packages/recon_core/   parsers, normalisation, matcher, reason codes, scoring
├── apps/api/        FastAPI backend: routers/, services/, models.py, db.py, migrations/
├── apps/app/        private CA web app (Next.js, noindex, app.[domain])
├── apps/site/       public marketing site (Next.js SSG, SEO)
│   ├── content/     Markdown pages/guides
│   ├── components/  shared components
│   ├── app/         routes, root layout (app/layout.jsx), sitemap, robots, 404
│   └── public/      static assets
├── tools/           synthetic data generator, anonymisation, scoring, scripts
├── tests/           golden/, synthetic/, api/, labeled/ (gitignored real data)
├── infra/           Docker Compose, Postgres RLS, deployment config
└── main.py          FastAPI CLI entrypoint -> apps.api.main:app
```

## Dependency direction

- `apps/api` → `recon_core`, `apps.api.*`.
- `apps/app` and `apps/site` → HTTP API (apps/app) / nothing (apps/site); never import
  Python core.
- `packages/recon_core` imports nothing from `apps`. No circular imports.
- `apps.api.routers` (HTTP) → `apps.api.services` (business logic) → `apps.api.models`
  + `recon_core`.

## Conventions

- One responsibility per folder. No `utils`/`misc` dumping grounds.
- Python: `snake_case`, PEP 8, package `recon_core`.
- Web (TS/JSX/MD): `kebab-case` filenames. React components `PascalCase`.
- No secrets committed; `.env.example` only; `.env*` gitignored.
- Behaviour-preserving refactors are separate commits from behaviour changes.
- Public site must not be indexed-with-app; app must not be indexed at all.

## Current state vs target

- Private app named `apps/app` (was `apps/web`). Public `apps/site` added.
- API is single-tenant with **no login** today; `User`/`Firm` tables exist for the planned
  login + multi-tenancy. `firm_id` is on every row and every query already filters on it,
  and Postgres RLS (`infra/row_level_security.sql`) matches.
