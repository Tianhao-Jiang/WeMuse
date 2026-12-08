import type { NextConfig } from "next";

const API_ORIGIN = process.env.WEMUSE_API_ORIGIN ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // Lets a production build run next to `next dev` without sharing .next.
  distDir: process.env.NEXT_DIST_DIR ?? ".next",
  // Plain JSON calls go through this rewrite. The SSE endpoint has its own route handler
  // (app/api/looks/generate/stream) because the rewrite proxy may buffer streamed bodies.
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_ORIGIN}/api/:path*` }];
  },
  devIndicators: false,
};

export default nextConfig;
