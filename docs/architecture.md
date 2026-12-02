# Architecture

Local-first monorepo. The browser owns the data; the API is a stateless compute service;
the domain rules live in one pure Python package.

```
apps/web ──HTTPS (records in, results out)──► apps/api ──import──► packages/recon_core
(Vite + React + IndexedDB)                    (FastAPI controllers)  (parsers, matcher,
                                                                     IMS, Rule 37A,
                                                                     claims, exports)

apps/site   public marketing site (Next.js App Router, SSR/SSG, SEO)
```

## Layout

```
apps/api/
├── main.py                 app factory, CORS, error handler, /health
├── api/
│   ├── routes/             parse, match, ims, rule37a, claims, export (thin controllers)
│   └── __init__.py
├── schemas/contracts.py    pydantic request/response models + record_json
└── tests/                  TestClient contract tests

apps/web/src/
├── app/                    AppShell (responsive), PageHeader, routes
├── pages/                  thin route screens
├── features/
│   ├── clients/            client/GSTIN/period hooks
│   ├── dashboard/          dashboard hook
│   ├── workspace/          period workspace hooks + components
│   └── rule37a/            tracker hooks
├── core/
│   ├── db/                 IndexedDB wrapper (schema, indexes, helpers)
│   ├── repo.ts             local data service (the browser repository)
│   ├── compute.ts          typed client for the stateless API
│   ├── export.ts           CSV/JSON export downloads
│   ├── backup.ts           workspace backup/restore
│   ├── session.ts          localStorage workspace session
│   ├── types.ts            shared shapes
│   └── format.ts, labels.tsx, utils.ts
└── shared/ui/              design system (button, card, table, tabs, drawer, form, ...)

apps/site/
├── app/                    routes: /, features, how-it-works, guides/[slug], faq, pricing,
│                           for-ca-firms, security, contact, sitemap, robots, not-found
├── components/             header, footer, breadcrumbs, JSON-LD
├── content/guides/         Markdown guides (Article schema)
├── lib/                    site-config, facts (single source of truth), seo, content
└── scripts/check-seo.mjs   post-build SEO gate

packages/recon_core/        pure domain: parsers/, matcher, scoring, normalise, reason_codes,
                            ims_actions, ims_export, rule37a, claims, exports, models,
                            config, errors, tests/
```

## Dependency rules

- `apps/web` → HTTP only. It never imports Python.
- `apps/api` → `recon_core`. Controllers translate JSON to domain calls; no persistence.
- `packages/recon_core` imports nothing from `apps`. No web/database dependencies.
- `apps/site` is independent content; it links to the workspace by URL.

## Conventions

- One responsibility per folder; no `utils` dumping grounds.
- Python: `snake_case`, package `recon_core`; TypeScript: `camelCase`, components `PascalCase`.
- Tests live next to the code they cover (`packages/recon_core/tests`, `apps/api/tests`).
- No secrets committed; `.env.example` only; `.env*` gitignored.
- The workspace is noindex; only the public site is indexed.
