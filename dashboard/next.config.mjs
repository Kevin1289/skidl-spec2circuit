/** @type {import('next').NextConfig} */
// GitHub project Pages serve under /<repo>/. The Pages workflow sets
// PAGES_BASE_PATH=/<repo>; locally it's unset (root). App fetches are relative.
const basePath = process.env.PAGES_BASE_PATH || "";

const nextConfig = {
  output: "export",
  images: { unoptimized: true },
  trailingSlash: true,
  basePath,
  assetPrefix: basePath || undefined,
};

export default nextConfig;
