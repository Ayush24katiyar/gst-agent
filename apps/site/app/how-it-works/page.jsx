import { Breadcrumbs } from "@/components/breadcrumbs";
import { JsonLd } from "@/components/json-ld";
import { breadcrumbJsonLd, buildMetadata } from "@/lib/seo";

export const metadata = buildMetadata({
  title: "How GSTR-2B reconciliation works, step by step",
  description:
    "Upload GSTR-2B and the purchase register, review explained mismatch buckets, resolve each item, then check the claim before filing.",
  path: "/how-it-works",
});

const trail = [
  { name: "Home", path: "/" },
  { name: "How it works", path: "/how-it-works" },
];

export default function HowItWorksPage() {
  return (
    <div className="container">
      <JsonLd data={breadcrumbJsonLd(trail)} />
      <Breadcrumbs items={trail} />

      <h1>How it works</h1>
      <p className="lede">
        Five steps from two files to a claim you can defend, with the CA in control at every
        step.
      </p>

      <h2>1. Upload</h2>
      <p className="prose">
        Download GSTR-2B from the GST portal and export the client&apos;s purchase register.
        Upload both for the same return period. The tool stores the source file and row for
        every record.
      </p>

      <h2>2. Match</h2>
      <p className="prose">
        Invoices are compared within each supplier. Numbers are normalised, dates are compared
        with a tolerance, and tax heads are checked separately from totals. Each pair lands in a
        bucket with a reason.
      </p>

      <h2>3. Review the buckets</h2>
      <p className="prose">
        <strong>Matched</strong> needs no action. <strong>Matched with differences</strong>
        shows what differs. <strong>In books only</strong> is credit at risk because the supplier
        has not reported it. <strong>In 2B only</strong> is a document you have not recorded.
      </p>

      <h2>4. Resolve</h2>
      <p className="prose">
        Assign each item to a supplier contact, the client, or your team. Set a due date, log
        notes, and keep the audit trail. When a supplier corrects their filing, re-upload and
        match again.
      </p>

      <h2>5. Check before filing</h2>
      <p className="prose">
        Enter the credit you plan to claim. The tool compares it with what the 2B data supports
        and warns if you are above it. You then decide, review and sign.
      </p>

      <p className="callout">
        The pre-filing comparison is arithmetic on the data you uploaded. It is not a statement
        of legal entitlement.
      </p>
    </div>
  );
}
