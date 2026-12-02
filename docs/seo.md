# SEO decisions and checklist

Scope: **apps/site** (public marketing site). **apps/web** (the workspace) is private and
noindex.

## Decisions

### Architecture
- Next.js App Router, SSR/SSG. Every public page is pre-rendered (`next build` → `○ Static`
  / `● SSG`); no content depends on client JS.
- Guides live in `apps/site/content/guides/*.md`, read at build time with react-markdown +
  remark-gfm.

### URLs
- Canonical on every page, absolute, from `metadataBase = NEXT_PUBLIC_SITE_URL`.
- No trailing slashes (`trailingSlash: false`); canonicals never end in `/`.
- Clean lowercase slugs (`/guides/rule-37a-explained`).

### Titles, descriptions, headings
- `lib/seo.js#buildMetadata` throws if a title exceeds 60 chars or a description 160, so
  the build fails instead of shipping a bad meta tag.
- One `<h1>` per page; the h1 is in the page body, not the header.
- Site-level `robots: index, follow`; the check script fails if any page contains noindex.

### Sitemap and robots
- `app/sitemap.js`: static routes + every guide, with change frequency and priority.
- `app/robots.js`: allow all, explicit allow blocks for Googlebot, OAI-SearchBot,
  Claude-SearchBot, PerplexityBot and GPTBot; lists the sitemap.
- Submit `https://<site>/sitemap.xml` in Search Console after the first deploy, and leave
  "Search generative AI" set to Include.

### Structured data (JSON-LD)
- Organization + SoftwareApplication on the home page.
- BreadcrumbList on every inner page and guide.
- Article on each guide.
- FAQPage on `/faq`; the JSON-LD is built from the same array that renders the visible Q&A.
- Validate with Google's Rich Results Test before launch.

### Open Graph / Twitter
- `og:*` and `twitter:card=summary_large_image` on every page.
- Still missing: an OG image route (`app/opengraph-image`). Add before a social launch.

### Performance / CWV
- Server-rendered HTML; almost no interactive JS on the site.
- System font stack (no web-font layout shift); one `next/image` screenshot on the home page
  (auto WebP/AVIF, explicit width/height, alt text).
- Target: LCP < 2.5s, INP < 200ms, CLS < 0.1; verify with Lighthouse after deployment.

### Accessibility and internal linking
- Semantic landmarks, skip link, visible focus, mobile-first grid, 404 page, breadcrumbs.
- Header and footer link every public page; the guides index links every guide. A link audit
  over the built HTML must report no broken or orphan routes.

### The workspace is NOT indexed
- `apps/web/index.html` sets `robots: noindex`; the workspace host has its own robots policy
  and nothing in its sitemap. It is a private tool, not content.

### Fact consistency
- Pricing and product claims come from `lib/facts.js`; pages import it instead of repeating
  numbers or promises. There is no public price list, and no page quotes a price.
