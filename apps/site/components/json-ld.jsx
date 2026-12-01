export function JsonLd({ data }) {
  return (
    <script
      type="application/ld+json"
      // Structured data is static, build-time content only.
      dangerouslySetInnerHTML={{ __html: JSON.stringify(data) }}
    />
  );
}
