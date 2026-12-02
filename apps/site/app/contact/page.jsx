import Link from "next/link";
import { Breadcrumbs } from "@/components/breadcrumbs";
import { JsonLd } from "@/components/json-ld";
import { breadcrumbJsonLd, buildMetadata } from "@/lib/seo";
import { siteConfig } from "@/lib/site-config";

export const metadata = buildMetadata({
  title: "Contact the team about a pilot",
  description:
    "Talk to us about a pilot, a design partnership, or a question about GSTR-2B reconciliation and ITC mismatches for your firm.",
  path: "/contact",
});

const trail = [
  { name: "Home", path: "/" },
  { name: "Contact", path: "/contact" },
];

export default function ContactPage() {
  return (
    <div className="container">
      <JsonLd data={breadcrumbJsonLd(trail)} />
      <Breadcrumbs items={trail} />

      <h1>Contact</h1>
      <p className="lede">
        We are talking to CA firms about pilots and design partnerships. Tell us your filing
        volume and the mismatch pain you see most.
      </p>

      <h2>Email</h2>
      <p className="prose">
        <a href={`mailto:${siteConfig.org.email}`}>{siteConfig.org.email}</a>
      </p>

      <h2>What helps us reply faster</h2>
      <ul className="prose">
        <li>Number of clients and GSTINs you reconcile each month.</li>
        <li>Whether you use Tally, Busy, Zoho or Excel for the purchase register.</li>
        <li>The kind of mismatch that costs you the most time.</li>
      </ul>

      <p className="callout">
        Please do not send real client files by email. The tool runs on your own machine, so
        there is usually no need to share a file at all. If a sample is needed, we will agree a
        safe, anonymised way to share it first. See{" "}
        <Link href="/security">how your data is handled</Link>.
      </p>
    </div>
  );
}
