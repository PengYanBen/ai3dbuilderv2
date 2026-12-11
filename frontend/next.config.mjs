/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Backend base is read at build/runtime from NEXT_PUBLIC_API_BASE (default localhost:8000)
  async rewrites() {
    const api = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";
    return [
      { source: "/api/:path*", destination: `${api}/api/:path*` },
      { source: "/files/:path*", destination: `${api}/files/:path*` },
    ];
  },
};
export default nextConfig;
