import Link from "next/link";
import { Breadcrumbs } from "@/components/breadcrumbs";
import { JsonLd } from "@/components/json-ld";
import { breadcrumbJsonLd, buildMetadata, faqJsonLd } from "@/lib/seo";
import { facts } from "@/lib/facts";

export const metadata = buildMetadata({
  title: "GST ITC reconciliation FAQ",
  description:
    "Answers about where data is stored, accounts, uploads, matching, IMS, Rule 37A, backups and pricing for the local-first workspace.",
  path: "/faq",
});

const trail = [
  { name: "Home", path: "/" },
  { name: "FAQ", path: "/faq" },
];

const faqs = [
  {
    question: "Where is my data stored?",
    answer: facts.product.dataLocation,
  },
  {
    question: "Do I need an account or login?",
    answer:
      "No. There is no account, password or server session. A workspace is created automatically in your browser and identified by a local session name.",
  },
  {
    question: "Can someone else see my clients?",
    answer:
      "No, not through this tool. Each browser profile has its own local workspace, so data never leaves your machine. If two people share one browser profile, they share one workspace; use separate profiles on shared machines.",
  },
  {
    question: "What files do I upload?",
    answer: `The workspace accepts ${facts.product.inputs}. For Rule 37A you also upload the supplier GSTR-3B filing-status list.`,
  },
  {
    question: "Does the tool file returns?",
    answer:
      "No. It prepares evidence and exports; it never submits anything to the GST portal. Filing and the final claim remain the CA's decision and responsibility.",
  },
  {
    question: "How does the matching decide?",
    answer: `${facts.product.matching} Each decision carries a reason code, a score and a confidence tier, and one 2B document is never matched twice.`,
  },
  {
    question: "What is IMS and what does the tool do with it?",
    answer:
      "IMS is the portal's invoice management system, where a recipient can accept, reject or keep a supplier's record pending. The tool suggests one action per IMS record before the 14th and lists vendor follow-ups for documents missing from IMS.",
  },
  {
    question: "What is Rule 37A?",
    answer:
      "Rule 37A requires ITC reversal where a supplier reported a document in GSTR-1/IFF but did not file GSTR-3B by 30 September of the following financial year. The tracker flags each document as safe, reversal due or unknown, with the deadline and a supplier message.",
  },
  {
    question: "What happens if I clear my browser data?",
    answer:
      "The workspace is deleted with the site data. Download a backup (one JSON file) from the sidebar first; you can restore it on the same or another machine.",
  },
  {
    question: "How much does it cost?",
    answer: `${facts.pricing.pilot} ${facts.pricing.afterPilot}`,
  },
];

export default function FaqPage() {
  return (
    <div className="container">
      <JsonLd data={breadcrumbJsonLd(trail)} />
      <JsonLd data={faqJsonLd(faqs)} />
      <Breadcrumbs items={trail} />

      <h1>Frequently asked questions</h1>
      <p className="lede">
        Short answers about the workspace, where data lives, and what the tool does and does
        not do.
      </p>

      <dl className="faq">
        {faqs.map((faq) => (
          <div key={faq.question}>
            <dt>{faq.question}</dt>
            <dd>{faq.answer}</dd>
          </div>
        ))}
      </dl>

      <p>
        Still unsure? <Link href="/contact">Contact us</Link>, or read{" "}
        <Link href="/security">how your data is handled</Link>.
      </p>
    </div>
  );
}
