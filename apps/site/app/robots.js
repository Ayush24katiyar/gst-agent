import { siteConfig } from "@/lib/site-config";

// robots.txt governs this host only. The workspace lives on its own host and is
// deliberately noindex: it is a private tool, not content.
export default function robots() {
  const allowAll = (userAgent) => ({ userAgent, allow: "/" });
  return {
    rules: [
      {
        userAgent: "*",
        allow: "/",
        disallow: ["/api/", "/app/", "/login", "/private/"],
      },
      allowAll("Googlebot"),
      allowAll("OAI-SearchBot"),
      allowAll("Claude-SearchBot"),
      allowAll("PerplexityBot"),
      allowAll("GPTBot"),
    ],
    sitemap: `${siteConfig.url}/sitemap.xml`,
    host: siteConfig.url,
  };
}
