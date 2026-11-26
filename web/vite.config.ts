import { svelte } from "@sveltejs/vite-plugin-svelte";
import { defineConfig } from "vite";

const BACKEND = "http://127.0.0.1:8737";

export default defineConfig({
  plugins: [svelte()],
  build: {
    outDir: "../src/objectselector/server/static",
    emptyOutDir: true,
  },
  server: {
    proxy: { "/api": { target: BACKEND, ws: true } },
  },
});
