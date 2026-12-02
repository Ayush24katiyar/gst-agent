export default function robots() {
  // The app host is private: disallow everything, on every path.
  return {
    rules: [{ userAgent: "*", disallow: "/" }],
  };
}
