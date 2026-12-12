/** @type {import('next').NextConfig} */
const nextConfig = {
  // Send every /api request to the Python backend, so the browser only talks to one address.
  async rewrites() {
    const backend = process.env.BACKEND_URL || "http://127.0.0.1:8000";
    return [{ source: "/api/:path*", destination: `${backend}/api/:path*` }];
  },
  experimental: {
    proxyTimeout: 180_000, // a large file plus the AI call can take a while
    proxyClientMaxBodySize: "25mb", // a little above the backend limit of 20 MB
  },
  turbopack: {
    rules: {
      "*.css": { loaders: ["@tailwindcss/turbopack"], as: "*.css" },
    },
  },
};

export default nextConfig;
