import { Breadcrumbs } from "@/components/breadcrumbs";
import { JsonLd } from "@/components/json-ld";
import { breadcrumbJsonLd, buildMetadata } from "@/lib/seo";

export const metadata = buildMetadata({
  title: "Security and privacy for client data",
  description:
    "How client files are handled: tenant isolation, no client data in logs or analytics, export and deletion, and what is still to be reviewed.",
  path: "/security",
});

const trail = [
  { name: "Home", path: "/" },
  { name: "Security and privacy", path: "/security" },
];

export default function SecurityPage() {
  return (
    <div className="container">
      <JsonLd data={breadcrumbJsonLd(trail)} />
      <Breadcrumbs items={trail} />

      <h1>Security and privacy</h1>
      <p className="lede">
        Client files contain GSTINs, invoice numbers and values. Here is how they are handled,
        and what is still outstanding.
      </p>

      <h2>Tenant isolation</h2>
      <p className="prose">
        Every record is tied to a firm. Queries are filtered by firm, and the database can
        enforce the same rule with row-level security when deployed on Postgres. A deliberate
        attempt to read another firm&apos;s data is expected to fail.
      </p>

      <h2>No client data in logs or analytics</h2>
      <p className="prose">
        Error messages name the field or table, never the value. Analytics, where used, must not
        collect GSTINs, invoice contents or notice text. A log scan is part of the test suite.
      </p>

      <h2>Export and deletion</h2>
      <p className="prose">
        Everything can be exported for your working papers. Deleting a client removes its
        uploads, invoices, matches, items and audit entries.
      </p>

      <h2>What we do not claim yet</h2>
      <p className="todo">
        TODO: an independent security review, a privacy policy, terms and legal advice on data
        protection obligations are still to be completed before paid use. Do not treat this page
        as a certification.
      </p>

      <h2>Your responsibilities</h2>
      <ul className="prose">
        <li>Only upload data you are permitted to process for that client.</li>
        <li>Keep credentials private and remove access when someone leaves.</li>
        <li>Never paste real client data into an AI chat tool.</li>
      </ul>
    </div>
  );
}
