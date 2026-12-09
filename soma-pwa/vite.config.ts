import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
import tailwindcss from "@tailwindcss/vite";

// soma-pwa is a standalone Vite app (SFT-38 §1): an installable PWA shell whose
// manifest and service worker live in public/. `sft-web` serves the production
// build at the cutover; until then the app runs from this dev server.
// The Tailwind plugin processes the soma-ui theme (src/theme.css) so the token
// utilities used by the app shell exist in the bundle (REQ-UI-01).
export default defineConfig({
  plugins: [tailwindcss(), vue()],
  build: {
    outDir: "dist",
    emptyOutDir: true,
  },
});