// Single source of truth for URLs, names and navigation.
// Override at build time with NEXT_PUBLIC_SITE_URL / NEXT_PUBLIC_APP_URL.

export const siteConfig = {
  name: "GST ITC Resolution Tool",
  shortName: "ITC Resolution",
  description:
    "Compare GSTR-2B with the purchase register, track every mismatch, and check a planned ITC claim before filing. Your data stays on your device.",
  url: (process.env.NEXT_PUBLIC_SITE_URL || "https://gst-agent-site.vercel.app").replace(/\/$/, ""),
  appUrl: (process.env.NEXT_PUBLIC_APP_URL || "https://gst-agent.vercel.app").replace(/\/$/, ""),
  locale: "en_IN",
  org: {
    name: "GST ITC Resolution Tool",
    legalName: "GST ITC Resolution Tool",
    email: "ayush24katiyar@gmail.com",
    country: "IN",
  },
};

export const navigation = [
  { href: "/features", label: "Features" },
  { href: "/how-it-works", label: "How it works" },
  { href: "/guides", label: "Guides" },
  { href: "/faq", label: "FAQ" },
  { href: "/pricing", label: "Pricing" },
  { href: "/for-ca-firms", label: "For CA firms" },
  { href: "/security", label: "Privacy" },
  { href: "/contact", label: "Contact" },
];

export function absoluteUrl(path = "/") {
  return `${siteConfig.url}${path === "/" ? "" : path}`;
}
