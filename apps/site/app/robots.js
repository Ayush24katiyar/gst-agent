import { siteConfig } from "@/lib/site-config";

// robots.txt only governs this host. The app lives on its own subdomain and sets
// X-Robots-Tag: noindex plus its own robots.txt (see apps/app/next.config.mjs).
export default function robots() {
  return {
    rules: [
      {
        userAgent: "*",
        allow: "/",
        disallow: ["/api/", "/app/", "/login", "/private/"],
      },
    ],
    sitemap: `${siteConfig.url}/sitemap.xml`,
    host: siteConfig.url,
  };
}
