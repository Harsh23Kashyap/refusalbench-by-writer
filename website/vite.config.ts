import { readFileSync, writeFileSync } from "node:fs";
import { transform } from "esbuild";
import { defineConfig, type Plugin } from "vite";

// SITE_BASE is the path the host serves the site under; SITE_URL the address used for the share card, canonical
// link (proposed, not deployed). Both are set at deploy time.
const SITE_URL = (process.env.SITE_URL ?? "https://refusalbench-by-writer.pages.dev/").replace(/\/?$/, "/");

// The kit stylesheets block the first paint; the built copies in dist/kit are minified (the sources in public/ and the scripts stay verbatim).
const KIT_CSS = ["kit/system.css", "kit/ui/cards.css", "kit/motion/motion.css", "kit/layout/layout.css", "kit/moments/pinned-chapters/moment.css"];

function buildExtras(): Plugin {
  return {
    name: "build-extras",
    apply: "build",
    transformIndexHtml: {
      order: "post",
      handler(html, ctx) {
        if (!ctx.filename.endsWith("index.html")) return html;
        const fonts = Object.keys(ctx.bundle ?? {}).filter((n) => /instrument-(sans-latin-wght-normal|serif-latin-400-normal).*\.woff2$/.test(n));
        const head = fonts.map((n) => `<link rel="preload" href="./${n}" as="font" type="font/woff2" crossorigin>`).join("\n");
        return html.replace("<style>", `${head}\n<style>`);
      },
    },
    generateBundle() {
      this.emitFile({ type: "asset", fileName: "robots.txt", source: "User-agent: *\nAllow: /\n" });
    },
    async closeBundle() {
      for (const f of KIT_CSS) writeFileSync(`dist/${f}`, (await transform(readFileSync(`public/${f}`, "utf8"), { loader: "css", minify: true })).code);
    },
  };
}

export default defineConfig({
  base: process.env.SITE_BASE ?? "/",
  plugins: [{ name: "site-url", transformIndexHtml: (html) => html.replaceAll("%SITE_URL%", SITE_URL) }, buildExtras()],
  build: { outDir: "dist", emptyOutDir: true, assetsInlineLimit: 0, rollupOptions: { input: { main: "index.html", notfound: "404.html" } } },
});
