import { Breadcrumbs } from "@/components/breadcrumbs";
import { JsonLd } from "@/components/json-ld";
import { breadcrumbJsonLd, buildMetadata, faqJsonLd } from "@/lib/seo";

export const metadata = buildMetadata({
  title: "Pricing for CA firms: per client-month",
  description:
    "Pricing is set per firm after a pilot. No public price list yet. See what a pilot includes and how billing will work for CA firms.",
  path: "/pricing",
});

const trail = [
  { name: "Home", path: "/" },
  { name: "Pricing", path: "/pricing" },
];

const faqs = [
  {
    question: "Is there a public price list?",
    answer:
      "Not yet. Pricing is being set with design partners after a pilot, so we do not publish numbers that may change. Contact us for a pilot.",
  },
  {
    question: "How will billing work?",
    answer:
      "The intention is a per-firm subscription billed per client or per client-month. The final basis will be confirmed in writing before any charge.",
  },
  {
    question: "Is there a free trial?",
    answer:
      "Design partners run a pilot at no charge while the matcher is being validated on their own files.",
  },
  {
    question: "What happens to my data if I stop?",
    answer:
      "You can export everything to Excel, and deletion of a client removes its files and records. See the security and privacy page.",
  },
];

export default function PricingPage() {
  return (
    <div className="container">
      <JsonLd data={breadcrumbJsonLd(trail)} />
      <JsonLd data={faqJsonLd(faqs)} />
      <Breadcrumbs items={trail} />

      <h1>Pricing</h1>
      <p className="lede">
        Pricing is not finalised. We are validating the tool with design partners before
        setting a price, and we will not publish numbers we cannot stand behind.
      </p>

      <div className="grid">
        <div className="card">
          <h3>Pilot</h3>
          <p className="muted">Design partners</p>
          <p>No charge while you help validate the matcher on your own anonymised files.</p>
        </div>
        <div className="card">
          <h3>Firm plan</h3>
          <p className="muted">After pilot</p>
          <p className="todo">TODO: confirm final price with partners before publishing.</p>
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
    </div>
  );
}
