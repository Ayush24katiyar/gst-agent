import Link from "next/link";
import { buildMetadata, organizationJsonLd, softwareApplicationJsonLd } from "@/lib/seo";
import { JsonLd } from "@/components/json-ld";

export const metadata = buildMetadata({
  title: "GSTR-2B reconciliation for CA firms",
  description:
    "Compare GSTR-2B with a client's purchase register, track every mismatch to resolution, and check a planned ITC claim before filing.",
  path: "/",
});

export default function HomePage() {
  return (
    <div className="container">
      <JsonLd data={organizationJsonLd()} />
      <JsonLd data={softwareApplicationJsonLd()} />

      <h1>GSTR-2B reconciliation that ends in a signed-off claim</h1>
      <p className="lede">
        Match the government&apos;s invoice list against the client&apos;s books, see every
        mismatch with a reason, work each one to resolution, and check the planned ITC claim
        before filing. Your CA reviews and signs every output.
      </p>

      <p>
        <Link className="button" href="/how-it-works">See how it works</Link>{" "}
        <Link className="button secondary" href="/guides">Read the GST guides</Link>
      </p>

      <h2>What it does</h2>
      <div className="grid">
        <div className="card">
          <h3>Deterministic matching</h3>
          <p>
            Invoices are matched by supplier GSTIN, normalised invoice number, date and tax
            heads using fixed rules, not a language model. The same files always give the same
            result.
          </p>
        </div>
        <div className="card">
          <h3>Every mismatch has a reason</h3>
          <p>
            Matched, matched with differences, in the books only, or in 2B only. Each comes
            with a reason code and a confidence tier.
          </p>
        </div>
        <div className="card">
          <h3>Tracked until resolved</h3>
          <p>
            Assign an owner, set a status and due date, keep notes, and rely on an append-only
            audit log of who changed what.
          </p>
        </div>
        <div className="card">
          <h3>Check before filing</h3>
          <p>
            Enter the planned credit and see whether it is above the amount the 2B data
            supports. You decide what to claim.
          </p>
        </div>
      </div>

      <h2>What it deliberately does not do</h2>
      <ul className="prose">
        <li>It never files a return or submits anything to the GST portal.</li>
        <li>It never decides whether a credit is legally admissible; that is the CA&apos;s call.</li>
        <li>It never asks a language model to match invoices or judge eligibility.</li>
      </ul>

      <h2>Start with the guides</h2>
      <ul className="prose">
        <li><Link href="/guides/gstr-2b-reconciliation-explained">GSTR-2B reconciliation explained</Link></li>
        <li><Link href="/guides/itc-mismatch-how-to-fix">ITC mismatches and how to fix them</Link></li>
        <li><Link href="/guides/gst-notices-and-replies">GST notices and how replies work</Link></li>
        <li><Link href="/guides/ims-explained">IMS explained</Link></li>
        <li><Link href="/guides/gst-glossary">Glossary of GST terms</Link></li>
      </ul>
    </div>
  );
}
