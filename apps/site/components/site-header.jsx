import Link from "next/link";
import { navigation, siteConfig } from "@/lib/site-config";

export function SiteHeader() {
  return (
    <header className="site-header">
      <a className="skip-link" href="#main">
        Skip to main content
      </a>
      <div className="container header-inner">
        <Link href="/" className="brand" aria-label={`${siteConfig.name} home`}>
          {siteConfig.shortName}
        </Link>
        <nav aria-label="Main">
          <ul className="nav-list">
            {navigation.map((item) => (
              <li key={item.href}>
                <Link href={item.href}>{item.label}</Link>
              </li>
            ))}
          </ul>
        </nav>
        <a className="button" href={siteConfig.appUrl} rel="nofollow">
          Open workspace
        </a>
      </div>
    </header>
  );
}
