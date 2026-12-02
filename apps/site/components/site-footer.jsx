import Link from "next/link";
import { siteConfig } from "@/lib/site-config";

export function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="container footer-inner">
        <div>
          <p className="footer-title">{siteConfig.name}</p>
          <p className="muted">
            A CA reviews and signs every output. Your workspace stays on your device; the
            compute service stores nothing. This tool does not file returns and is not legal
            advice.
          </p>
        </div>
        <nav aria-label="Footer">
          <ul className="footer-links">
            <li><Link href="/features">Features</Link></li>
            <li><Link href="/how-it-works">How it works</Link></li>
            <li><Link href="/guides">Guides</Link></li>
            <li><Link href="/guides/rule-37a-explained">Rule 37A explained</Link></li>
            <li><Link href="/faq">FAQ</Link></li>
            <li><Link href="/pricing">Pricing</Link></li>
            <li><Link href="/for-ca-firms">For CA firms</Link></li>
            <li><Link href="/security">Privacy and security</Link></li>
            <li><Link href="/contact">Contact</Link></li>
          </ul>
        </nav>
      </div>
    </footer>
  );
}
