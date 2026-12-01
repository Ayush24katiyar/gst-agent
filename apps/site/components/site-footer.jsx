import Link from "next/link";
import { siteConfig } from "@/lib/site-config";

export function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="container footer-inner">
        <div>
          <p className="footer-title">{siteConfig.name}</p>
          <p className="muted">
            A CA reviews and signs every output. This tool does not file returns, is not
            legal advice, and does not decide whether a credit is admissible.
          </p>
        </div>
        <nav aria-label="Footer">
          <ul className="footer-links">
            <li><Link href="/features">Features</Link></li>
            <li><Link href="/how-it-works">How it works</Link></li>
            <li><Link href="/guides">Guides</Link></li>
            <li><Link href="/pricing">Pricing</Link></li>
            <li><Link href="/security">Security and privacy</Link></li>
            <li><Link href="/contact">Contact</Link></li>
          </ul>
        </nav>
      </div>
    </footer>
  );
}
