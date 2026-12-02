import { absoluteUrl, siteConfig } from "./site-config";

/**
 * Every page must supply a unique title (<60 chars) and description (<160 chars).
 * Canonical URLs never carry a trailing slash.
 */
export function buildMetadata({ title, description, path, type = "website", published, modified }) {
  if (!title || title.length > 60) {
    throw new Error(`Title must be present and under 60 characters: "${title}"`);
  }
  if (!description || description.length > 160) {
    throw new Error(`Description must be present and under 160 characters: "${description}"`);
  }
  const canonical = absoluteUrl(path);
  return {
    // Absolute so the site-wide title template cannot push it past 60 characters.
    title: { absolute: title },
    description,
    alternates: { canonical },
    openGraph: {
      type,
      siteName: siteConfig.name,
      locale: siteConfig.locale,
      url: canonical,
      title,
      description,
      ...(published ? { publishedTime: published } : {}),
      ...(modified ? { modifiedTime: modified } : {}),
    },
    twitter: { card: "summary_large_image", title, description },
  };
}

export function organizationJsonLd() {
  return {
    "@context": "https://schema.org",
    "@type": "Organization",
    name: siteConfig.org.name,
    url: siteConfig.url,
    email: siteConfig.org.email,
    areaServed: "IN",
  };
}

export function softwareApplicationJsonLd() {
  return {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    name: siteConfig.name,
    applicationCategory: "BusinessApplication",
    operatingSystem: "Web",
    description: siteConfig.description,
    url: siteConfig.url,
    offers: {
      "@type": "Offer",
      priceCurrency: "INR",
      price: "0",
      description:
        "Free during the pilot; pricing after the pilot is confirmed in writing before any charge.",
    },
  };
}

export function breadcrumbJsonLd(items) {
  return {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: items.map((item, index) => ({
      "@type": "ListItem",
      position: index + 1,
      name: item.name,
      item: absoluteUrl(item.path),
    })),
  };
}

export function faqJsonLd(faqs) {
  return {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: faqs.map((faq) => ({
      "@type": "Question",
      name: faq.question,
      acceptedAnswer: { "@type": "Answer", text: faq.answer },
    })),
  };
}

export function articleJsonLd({ title, description, path, published, modified }) {
  return {
    "@context": "https://schema.org",
    "@type": "Article",
    headline: title,
    description,
    datePublished: published,
    dateModified: modified,
    mainEntityOfPage: absoluteUrl(path),
    publisher: { "@type": "Organization", name: siteConfig.org.name },
  };
}
