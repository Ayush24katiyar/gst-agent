import { Breadcrumbs } from "@/components/breadcrumbs";
import { JsonLd } from "@/components/json-ld";
import { breadcrumbJsonLd, buildMetadata } from "@/lib/seo";

export const metadata = buildMetadata({
  title: "Features: matching, tracking and filing checks",
  description:
    "Deterministic GSTR-2B matching, explainable mismatch buckets, item tracking with an audit log, and a pre-filing credit check for CA firms.",
  path: "/features",
});

const trail = [
  { name: "Home", path: "/" },
  { name: "Features", path: "/features" },
];

export default function FeaturesPage() {
  return (
    <div className="container">
      <JsonLd data={breadcrumbJsonLd(trail)} />
      <Breadcrumbs items={trail} />

      <h1>Features</h1>
      <p className="lede">
        Everything here supports a CA&apos;s reconciliation work. Nothing here decides legal
        eligibility or files on your behalf.
      </p>

      <h2>Import</h2>
      <ul className="prose">
        <li>Reads the GSTR-2B JSON downloaded from the GST portal, in both public envelope formats.</li>
        <li>Reads purchase registers from Excel or CSV using the official column names, with a mapping step.</li>
        <li>Adds the source file and row to every record so you can trace a number back to its origin.</li>
        <li>Rejects malformed files with a clear message instead of failing silently.</li>
      </ul>

      <h2>Match</h2>
      <ul className="prose">
        <li>Blocks comparisons by supplier GSTIN, so invoices are never matched across suppliers.</li>
        <li>Normalises invoice numbers so <code>INV/001</code>, <code>inv-1</code> and <code>0001</code> compare equal.</li>
        <li>Four tiers: exact, normalised number, tolerant match, and grouped totals.</li>
        <li>One 2B document is never matched twice, and results do not depend on row order.</li>
        <li>Every decision carries a reason code, a score and a confidence tier.</li>
      </ul>

      <h2>Resolve</h2>
      <ul className="prose">
        <li>Buckets: matched, matched with differences, in books only, in 2B only.</li>
        <li>Each item has an owner, status, notes, due date and attachments.</li>
        <li>An append-only audit log records who changed what and when.</li>
        <li>Export everything to Excel or CSV for the working file.</li>
      </ul>

      <h2>Check before filing</h2>
      <ul className="prose">
        <li>Enter the planned credit claim for the period.</li>
        <li>The tool compares it with the amount the 2B data supports and warns if you are above it.</li>
        <li>The warning is evidence, not permission. The CA decides.</li>
      </ul>

      <p className="callout">
        Not yet available: notice reading and reply drafting. Those belong to a later phase and
        will only cite provisions from an official law library.
      </p>
    </div>
  );
}
