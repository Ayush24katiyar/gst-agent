import { listContent } from "@/lib/content";
import { siteConfig } from "@/lib/site-config";

const STATIC_ROUTES = [
  { path: "/", priority: 1.0 },
  { path: "/features", priority: 0.8 },
  { path: "/how-it-works", priority: 0.8 },
  { path: "/guides", priority: 0.8 },
  { path: "/faq", priority: 0.7 },
  { path: "/pricing", priority: 0.6 },
  { path: "/for-ca-firms", priority: 0.7 },
  { path: "/security", priority: 0.5 },
  { path: "/contact", priority: 0.5 },
];

export default function sitemap() {
  const lastModified = new Date();
  const staticEntries = STATIC_ROUTES.map((route) => ({
    url: `${siteConfig.url}${route.path === "/" ? "" : route.path}`,
    lastModified,
    changeFrequency: "monthly",
    priority: route.priority,
  }));

  const guideEntries = listContent("guides").map((guide) => ({
    url: `${siteConfig.url}/guides/${guide.slug}`,
    lastModified: new Date(guide.reviewed),
    changeFrequency: "monthly",
    priority: 0.6,
  }));

  return [...staticEntries, ...guideEntries];
}
