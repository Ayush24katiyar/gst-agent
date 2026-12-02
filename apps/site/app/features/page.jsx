import { Breadcrumbs } from "@/components/breadcrumbs";
import { JsonLd } from "@/components/json-ld";
import { breadcrumbJsonLd, buildMetadata } from "@/lib/seo";
import { facts } from "@/lib/facts";

export const metadata = buildMetadata({
  title: "Features: matching, IMS, Rule 37A and filing checks",
  description:
    "Deterministic GSTR-2B matching, explainable mismatch buckets, IMS action planning, Rule 37A tracking and a pre-filing credit check for CA firms.",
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
        <li>Reads GSTR-2B JSON downloaded from the GST portal, in both public envelope formats.</li>
        <li>Reads purchase registers from Excel or CSV using the official column names, with a mapping step.</li>
        <li>Reads the IMS download (Excel, CSV or JSON) from the portal&apos;s IMS dashboard.</li>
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
        <li>Each item has an owner, status, notes and a due date.</li>
        <li>An append-only audit log records who changed what and when.</li>
        <li>Export the queue to CSV for the working file; IMS actions export as CSV or JSON.</li>
      </ul>

      <h2>IMS action planning</h2>
      <p className="prose">
        Before GSTR-2B is generated on the 14th, IMS lets a recipient accept, reject or keep a
        supplier&apos;s record pending. The tool runs the same deterministic matcher between the
        IMS download and the purchase register, then suggests one action per record with a
        reason. Records in the books but absent from IMS become vendor follow-ups, because the
        supplier probably has not filed GSTR-1/IFF yet.
      </p>

      <h2>Rule 37A tracking</h2>
      <p className="prose">
        Rule 37A requires ITC reversal where a supplier reported a document in GSTR-1/IFF but
        did not file GSTR-3B by 30 September of the following financial year. Upload the
        supplier filing-status list and the tracker flags every books document as safe,
        reversal due, or unknown, with the deadline and a supplier message you can copy.{" "}
        <a href="/guides/rule-37a-explained">Read the Rule 37A guide</a>.
      </p>

      <h2>Check before filing</h2>
      <ul className="prose">
        <li>Enter the planned credit claim for the period.</li>
        <li>The tool compares it with the amount the 2B data supports and warns if you are above it.</li>
        <li>The warning is evidence, not permission. The CA decides.</li>
      </ul>

      <h2>Where the data lives</h2>
      <p className="prose">{facts.product.dataLocation}</p>

      <p className="callout">
        Not yet available: notice reading and reply drafting. Those belong to a later phase and
        will only cite provisions from an official law library.
      </p>
    </div>
  );
}
