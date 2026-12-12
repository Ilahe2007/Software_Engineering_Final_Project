import type { NextConfig } from "next";
const config: NextConfig = {
  async redirects() {
    return [{ source: "/sign-in", destination: "/login", permanent: false }];
  },
  // Flask accepts 5 MiB plus multipart headers.
  experimental: { serverActions: { bodySizeLimit: "6mb" } },
};
export default config;
