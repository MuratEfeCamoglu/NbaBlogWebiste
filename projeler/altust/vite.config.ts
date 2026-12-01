import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";

const root = (path: string) => fileURLToPath(new URL(path, import.meta.url));

/**
 * Static multi-page site. It is served at nba-ppg-tahmin.vercel.app/altust (that site proxies
 * /altust/* here), so every URL starts with /altust/ and the pages are built into dist/altust/.
 */
export default defineConfig({
  base: "/altust/",
  appType: "mpa",
  resolve: {
    alias: { "@config": root("./config"), "@": root("./src") },
  },
  build: {
    outDir: "dist/altust",
    emptyOutDir: true,
    rollupOptions: {
      input: {
        index: root("./index.html"),
        siralama: root("./siralama.html"),
        "alt-ust": root("./alt-ust.html"),
        ozet: root("./ozet.html"),
      },
    },
  },
});
