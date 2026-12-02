import Link from "next/link";
import { Breadcrumbs } from "@/components/breadcrumbs";
import { JsonLd } from "@/components/json-ld";
import { breadcrumbJsonLd, buildMetadata } from "@/lib/seo";

export const metadata = buildMetadata({
  title: "For CA firms: reconciliation without the rework",
  description:
    "Built around how a practice works: client and period structure, owner assignment, supplier chase lists, audit trail and CSV exports.",
  path: "/for-ca-firms",
});

const trail = [
  { name: "Home", path: "/" },
  { name: "For CA firms", path: "/for-ca-firms" },
];

export default function ForCaFirmsPage() {
  return (
    <div className="container">
      <JsonLd data={breadcrumbJsonLd(trail)} />
      <Breadcrumbs items={trail} />

      <h1>Built for how a practice actually works</h1>
      <p className="lede">
        Reconciliation is repetitive during filing season and the rework comes from mismatches
        discovered late. This tool is organised around fixing each mismatch in time.
      </p>

      <h2>Organise by firm, client and period</h2>
      <p className="prose">
        Each client can have more than one GSTIN, and each GSTIN has monthly periods. Uploads,
        matches, items and audit history all hang off that structure, so month two is easier
        than month one.
      </p>

      <h2>Assign the work, not just the exception</h2>
      <p className="prose">
        Every mismatch has an owner: the supplier contact, the client, or your team. That turns a
        list of exceptions into a short set of follow-ups, including a supplier chase list.
      </p>

      <h2>Keep the evidence</h2>
      <p className="prose">
        The audit log is append-only and records who changed what and when. When a query comes
        later, the history is already there.
      </p>

      <h2>Stay in control</h2>
      <ul className="prose">
        <li>Matching rules are fixed and documented, so the same files always give the same result.</li>
        <li>Eligibility flags are yours to set; the tool does not decide them.</li>
        <li>Everything exports to CSV so your working papers stay yours.</li>
        <li>The workspace stays on your machine; the compute service stores nothing.</li>
      </ul>

      <p className="callout">
        We are looking for design partners willing to share one anonymised GSTR-2B file and a
        purchase register, with written permission, so the matcher can be validated on real data.
      </p>

      <p>
        <Link className="button" href="/contact">
          Talk about a pilot
        </Link>
      </p>
    </div>
  );
}
