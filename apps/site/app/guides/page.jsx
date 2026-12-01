import Link from "next/link";
import { Breadcrumbs } from "@/components/breadcrumbs";
import { JsonLd } from "@/components/json-ld";
import { listContent } from "@/lib/content";
import { breadcrumbJsonLd, buildMetadata } from "@/lib/seo";

export const metadata = buildMetadata({
  title: "GST guides on 2B, ITC mismatches and notices",
  description:
    "Practical guides for CA firms on GSTR-2B reconciliation, ITC mismatches, GST notices, IMS and the language of GST, each citing official sources.",
  path: "/guides",
});

const trail = [
  { name: "Home", path: "/" },
  { name: "Guides", path: "/guides" },
];

export default function GuidesIndexPage() {
  const guides = listContent("guides");
  return (
    <div className="container">
      <JsonLd data={breadcrumbJsonLd(trail)} />
      <Breadcrumbs items={trail} />

      <h1>GST guides</h1>
      <p className="lede">
        Each guide cites official sources and shows when it was last reviewed. Where a rule is
        not yet verified, it says so instead of guessing.
      </p>

      <div className="grid">
        {guides.map((guide) => (
          <article className="card" key={guide.slug}>
            <h3>
              <Link href={`/guides/${guide.slug}`}>{guide.title}</Link>
            </h3>
            <p className="muted">{guide.summary}</p>
            <p className="muted">Last reviewed: {guide.reviewed}</p>
          </article>
        ))}
      </div>
    </div>
  );
}
