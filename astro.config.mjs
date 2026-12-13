import { defineConfig } from "astro/config";
import react from "@astrojs/react";

export default defineConfig({
  site: "https://yople.org",
  output: "static",
  outDir: "./site",
  publicDir: "./public",
  trailingSlash: "never",
  integrations: [react()],
  build: {format: "file", inlineStylesheets: "never"},
  vite: {build: {assetsInlineLimit: 0}},
});
