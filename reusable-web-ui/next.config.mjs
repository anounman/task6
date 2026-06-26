/** @type {import('next').NextConfig} */
const isStaticExport = process.env.STATIC_EXPORT === "1";
const backend = process.env.BACKEND_URL || "http://127.0.0.1:8000";

const nextConfig = {
  outputFileTracingRoot: process.cwd(),
  ...(isStaticExport
    ? { output: "export", images: { unoptimized: true } }
    : {
        async rewrites() {
          return [
            {
              source: "/api/:path*",
              destination: `${backend}/api/:path*`,
            },
            {
              source: "/health",
              destination: `${backend}/health`,
            },
          ];
        },
      }),
};
export default nextConfig;
