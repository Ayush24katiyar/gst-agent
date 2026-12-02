/**
 * Post-build SEO check: every prerendered page must have a unique title,
 * a description, a canonical URL, exactly one h1, and Open Graph tags.
 * Run after `next build`:  node scripts/check-seo.mjs
 */
import fs from "node:fs";
import path from "node:path";

const ROOT = path.join(process.cwd(), ".next", "server", "app");

function walk(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const full = path.join(dir, entry.name);
    return entry.isDirectory() ? walk(full) : full.endsWith(".html") ? [full] : [];
  });
}

const files = walk(ROOT).filter((file) => !file.includes("_not-found"));
const seenTitles = new Map();
const failures = [];

for (const file of files) {
  const html = fs.readFileSync(file, "utf8");
  const rel = path.relative(ROOT, file);
  const title = /<title>(.*?)<\/title>/s.exec(html)?.[1];
  const description = /name="description" content="(.*?)"/s.exec(html)?.[1];
  const canonical = /rel="canonical" href="(.*?)"/s.exec(html)?.[1];
  const h1Count = (html.match(/<h1[ >]/g) || []).length;
  const ogTitle = /property="og:title"/.test(html);
  const twitter = /name="twitter:card"/.test(html);

  const problems = [];
  if (!title) problems.push("missing title");
  if (title && title.length > 60) problems.push(`title too long (${title.length})`);
  if (!description) problems.push("missing description");
  if (description && description.length > 160) problems.push(`description too long (${description.length})`);
  if (!canonical) problems.push("missing canonical");
  if (canonical && canonical.endsWith("/") && canonical.replace(/^https?:\/\/[^/]+/, "") !== "/") {
    problems.push("canonical has trailing slash");
  }
  if (h1Count !== 1) problems.push(`h1 count ${h1Count}`);
  if (!ogTitle) problems.push("missing og:title");
  if (!twitter) problems.push("missing twitter card");
  if (/<meta name="robots" content="[^"]*noindex/i.test(html)) problems.push("noindex present");
  if (!/"@context":"https:\/\/schema\.org"/.test(html)) problems.push("missing JSON-LD");

  if (title) {
    if (seenTitles.has(title)) problems.push(`duplicate title with ${seenTitles.get(title)}`);
    else seenTitles.set(title, rel);
  }
  if (problems.length) failures.push(`${rel}: ${problems.join(", ")}`);
  else console.log(`OK  ${rel}`);
}

if (!fs.existsSync(path.join(process.cwd(), ".next", "server", "app", "sitemap.xml.body"))) {
  console.log("note: sitemap is generated on demand by the route handler");
}

if (failures.length) {
  console.error(`\n${failures.length} page(s) failed the SEO check:`);
  for (const failure of failures) console.error(` - ${failure}`);
  process.exit(1);
}
console.log(`\nAll ${files.length} pages passed the SEO check.`);
