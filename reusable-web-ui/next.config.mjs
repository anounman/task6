/** @type {import('next').NextConfig} */
const isStaticExport = process.env.STATIC_EXPORT === "1";

const nextConfig = {
  outputFileTracingRoot: process.cwd(),
  ...(isStaticExport
    ? { output: "export", images: { unoptimized: true } }
    : {
        async rewrites() {
          return [
            {
              source: "/api/:path*",
              destination: "http://127.0.0.1:8006/api/:path*",
            },
            {
              source: "/health",
              destination: "http://127.0.0.1:8006/health",
            },
          ];
        },
      }),
};
export default nextConfig;
