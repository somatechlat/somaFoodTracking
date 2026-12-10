import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
import tailwindcss from "@tailwindcss/vite";

// soma-console is served by Django over Inertia (SFT-38 §1): the build emits a
// manifest that apps/networkcore/templatetags/sft_vite.py reads to inject the
// hashed entry into the root template (somafoodtracking/templates/inertia.html).
// With SOMA_VITE_DEV=1 the template points at this dev server instead (HMR).
// The Tailwind plugin processes the soma-ui theme (src/theme.css) so the token
// utilities used by the console screens exist in the bundle (REQ-UI-01).
//
// The build entry is the TS module itself, NOT index.html: sft_vite looks the
// entry up in the manifest as "src/main.ts" (the template contract), and with
// an HTML input Vite 8 keys the entry chunk as "index.html" instead — the tag
// then correctly fails closed. index.html remains the dev-server entry only.
export default defineConfig({
  plugins: [tailwindcss(), vue()],
  // Relative asset URLs: the bundle is served from /static/soma-console/* in
  // deployment (absolute /assets/... paths would 404 outside the domain root).
  base: "./",
  build: {
    manifest: true,
    outDir: "dist",
    emptyOutDir: true,
    rollupOptions: {
      input: "src/main.ts",
    },
  },
  server: {
    origin: "http://localhost:5173",
    port: 5173,
    strictPort: true,
  },
});
