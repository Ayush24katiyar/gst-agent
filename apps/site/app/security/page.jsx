import Link from "next/link";
import { Breadcrumbs } from "@/components/breadcrumbs";
import { JsonLd } from "@/components/json-ld";
import { breadcrumbJsonLd, buildMetadata } from "@/lib/seo";
import { facts } from "@/lib/facts";

export const metadata = buildMetadata({
  title: "Privacy: your workspace stays on your device",
  description:
    "The workspace lives in your browser, the compute service stores nothing, and you can download a backup or delete everything at any time.",
  path: "/security",
});

const trail = [
  { name: "Home", path: "/" },
  { name: "Privacy and security", path: "/security" },
];

export default function SecurityPage() {
  return (
    <div className="container">
      <JsonLd data={breadcrumbJsonLd(trail)} />
      <Breadcrumbs items={trail} />

      <h1>Privacy and security</h1>
      <p className="lede">
        Client files contain GSTINs, invoice numbers and values. This tool is local-first:
        your workspace is stored in your browser, on your own machine.
      </p>

      <h2>Where your data lives</h2>
      <p className="prose">{facts.product.dataLocation}</p>
      <ul className="prose">
        <li>The workspace is stored in IndexedDB for this browser profile; the session name is in localStorage.</li>
        <li>There is no account and no shared server database, so another person using their own browser cannot see your clients.</li>
        <li>Two people who share one browser profile share one workspace; use separate profiles on shared machines.</li>
      </ul>

      <h2>What the compute service sees</h2>
      <p className="prose">
        Parsing and matching run on a stateless service: the browser sends the uploaded
        records over HTTPS, receives the result, and the service keeps no copy. It writes no
        database and no logs containing invoice content.
      </p>

      <h2>Backups and deletion</h2>
      <p className="prose">
        Because the data lives on your device, clearing your browser&apos;s site data deletes
        the workspace. Download a backup (a single JSON file) from the sidebar before clearing
        anything, and restore it on the same or another machine. Deleting a client removes its
        GSTINs, periods, uploads, matches, items and audit entries from the local store.
      </p>

      <h2>No tracking</h2>
      <p className="prose">
        The workspace sets no advertising cookies and runs no third-party analytics that
        receives client data. The marketing site you are reading now is ordinary static
        content.
      </p>

      <h2>What we do not claim yet</h2>
      <p className="prose">
        There is no third-party security certification or audit of this tool. The pre-filing
        and Rule 37A calculations are arithmetic on the files you upload and remain marked as
        requiring CA verification. Treat this page as a description of the design, not a
        certification.
      </p>

      <h2>Your responsibilities</h2>
      <ul className="prose">
        <li>Only upload data you are permitted to process for that client.</li>
        <li>Keep the device and browser profile secure; use a separate profile per person.</li>
        <li>Keep a recent backup and never paste real client data into an AI chat tool.</li>
      </ul>

      <p>
        <Link className="button" href="/faq">
          Read the FAQ
        </Link>
      </p>
    </div>
  );
}
