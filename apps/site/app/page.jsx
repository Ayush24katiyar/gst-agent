import Link from "next/link";
import Image from "next/image";
import { buildMetadata, organizationJsonLd, softwareApplicationJsonLd } from "@/lib/seo";
import { JsonLd } from "@/components/json-ld";
import { siteConfig } from "@/lib/site-config";
import { facts } from "@/lib/facts";

export const metadata = buildMetadata({
  title: "GSTR-2B reconciliation for CA firms",
  description:
    "Compare GSTR-2B with the purchase register, track every mismatch, and check an ITC claim before filing — with your data staying on your device.",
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

      <p className="actions">
        <a className="button" href={siteConfig.appUrl}>
          Open the workspace
        </a>{" "}
        <Link className="button secondary" href="/how-it-works">
          See how it works
        </Link>
      </p>

      <p className="callout">
        <strong>Local-first by design.</strong> {facts.product.dataLocation}{" "}
        <Link href="/security">How your data is handled</Link>.
      </p>

      <figure>
        <Image
          src="/workspace.png"
          alt="The workspace showing a mismatch queue with matched, books-only and 2B-only buckets, statuses, owners and amounts"
          width={1012}
          height={640}
          priority
          className="screenshot"
        />
        <figcaption>
          The mismatch queue: every bucket, reason and owner for one return period, in the
          browser.
        </figcaption>
      </figure>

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
          <h3>IMS actions before the 14th</h3>
          <p>
            Upload the IMS download and get one suggested Accept, Reject or Pending action per
            record, with vendor follow-ups for documents missing from IMS.{" "}
            <Link href="/features">See all features</Link>.
          </p>
        </div>
        <div className="card">
          <h3>Rule 37A tracker</h3>
          <p>
            Compare claimed ITC with supplier GSTR-3B filing status and list the documents that
            need reversal by 30 September.{" "}
            <Link href="/guides/rule-37a-explained">Rule 37A explained</Link>.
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
        <li><Link href="/guides/ims-explained">IMS explained</Link></li>
        <li><Link href="/guides/rule-37a-explained">Rule 37A explained</Link></li>
        <li><Link href="/guides/gst-notices-and-replies">GST notices and how replies work</Link></li>
        <li><Link href="/guides/gst-glossary">Glossary of GST terms</Link></li>
      </ul>

      <p>
        <Link className="button secondary" href="/faq">
          Read the FAQ
        </Link>
      </p>
    </div>
  );
}
