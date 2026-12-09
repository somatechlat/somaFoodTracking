import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'

// Vite library-mode build for the soma-ui design system (SFT-38).
// Consumers in the workspace normally import the TypeScript source directly
// (see package.json "exports"); this build produces a standalone bundle for
// size-sensitive targets and publishing.
export default defineConfig({
  plugins: [vue(), tailwindcss()],
  build: {
    target: 'es2022',
    sourcemap: true,
    lib: {
      entry: 'src/index.ts',
      name: 'SomaUi',
      formats: ['es'],
      fileName: 'soma-ui',
      cssFileName: 'soma-ui',
    },
    rollupOptions: {
      external: ['vue', 'vue-i18n'],
    },
  },
})
