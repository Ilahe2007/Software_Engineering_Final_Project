import type { NextConfig } from "next";
const config: NextConfig = {
  ...(process.env.BUILD_STANDALONE === "1"
    ? { output: "standalone" as const }
    : {}),
  async redirects() {
    return [{ source: "/sign-in", destination: "/login", permanent: false }];
  },
  // Flask accepts 5 MiB plus multipart headers.
  experimental: { serverActions: { bodySizeLimit: "6mb" } },
};
export default config;
