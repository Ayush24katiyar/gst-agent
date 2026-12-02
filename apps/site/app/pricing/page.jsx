import Link from "next/link";
import { Breadcrumbs } from "@/components/breadcrumbs";
import { JsonLd } from "@/components/json-ld";
import { breadcrumbJsonLd, buildMetadata } from "@/lib/seo";
import { facts } from "@/lib/facts";

export const metadata = buildMetadata({
  title: "Pricing: set with design partners after a pilot",
  description:
    "There is no public price list yet. Design partners run the pilot at no charge; billing after the pilot is confirmed in writing before any charge.",
  path: "/pricing",
});

const trail = [
  { name: "Home", path: "/" },
  { name: "Pricing", path: "/pricing" },
];

const faqs = [
  {
    question: "Is there a public price list?",
    answer: facts.pricing.nonePublished,
  },
  {
    question: "How will billing work after the pilot?",
    answer: facts.pricing.afterPilot,
  },
  {
    question: "Is there a free trial?",
    answer: facts.pricing.pilot,
  },
  {
    question: "What happens to my data if I stop?",
    answer:
      "Your data is already on your device, so it stays there. You can download a backup at any time, and deleting a client removes its files and records from the local workspace.",
  },
];

export default function PricingPage() {
  return (
    <div className="container">
      <JsonLd data={breadcrumbJsonLd(trail)} />
      <Breadcrumbs items={trail} />

      <h1>Pricing</h1>
      <p className="lede">
        {facts.pricing.headline} {facts.pricing.nonePublished}
      </p>

      <div className="grid">
        <div className="card">
          <h3>Pilot</h3>
          <p className="muted">Design partners</p>
          <p>{facts.pricing.pilot}</p>
        </div>
        <div className="card">
          <h3>Firm plan</h3>
          <p className="muted">After pilot</p>
          <p>{facts.pricing.afterPilot}</p>
        </div>
      </div>

      <h2>Frequently asked questions</h2>
      <dl className="faq">
        {faqs.map((faq) => (
          <div key={faq.question}>
            <dt>{faq.question}</dt>
            <dd>{faq.answer}</dd>
          </div>
        ))}
      </dl>

      <p>
        <Link href="/contact">Talk to us about a pilot</Link> or{" "}
        <Link href="/faq">read the full FAQ</Link>.
      </p>
    </div>
  );
}
