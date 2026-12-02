// Single source of truth for URLs, names and navigation.
// Replace the placeholders with the real domain before launch: set NEXT_PUBLIC_SITE_URL
// and NEXT_PUBLIC_APP_URL at build time (see docs/seo.md).

export const siteConfig = {
  name: "GST ITC Resolution Tool",
  shortName: "ITC Resolution",
  description:
    "Compare GSTR-2B with a client's purchase register, track every mismatch to resolution, and check a planned ITC claim before filing. A CA reviews and signs every output.",
  url: (process.env.NEXT_PUBLIC_SITE_URL || "https://example.com").replace(/\/$/, ""),
  appUrl: (process.env.NEXT_PUBLIC_APP_URL || "https://app.example.com").replace(/\/$/, ""),
  locale: "en_IN",
  // Change in one place; used for Organization JSON-LD.
  org: {
    name: "GST ITC Resolution Tool",
    legalName: "TODO: registered legal entity name (human review required)",
    email: "TODO@example.com",
    country: "IN",
  },
};

export const navigation = [
  { href: "/features", label: "Features" },
  { href: "/how-it-works", label: "How it works" },
  { href: "/guides", label: "Guides" },
  { href: "/pricing", label: "Pricing" },
  { href: "/for-ca-firms", label: "For CA firms" },
  { href: "/security", label: "Security" },
  { href: "/contact", label: "Contact" },
];

export function absoluteUrl(path = "/") {
  return `${siteConfig.url}${path === "/" ? "" : path}`;
}
