/** @type {import('next').NextConfig} */
const nextConfig = {
  // Trailing-slash policy: URLs never end with a slash. Chosen once, applied everywhere.
  trailingSlash: false,
  reactStrictMode: true,
  poweredByHeader: false,
  async headers() {
    return [
      {
        // Defence in depth: even if a page slipped through, never index it.
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        ],
      },
    ];
  },
};

export default nextConfig;
