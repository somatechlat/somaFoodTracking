import { mergeConfig } from 'vite'
import { defineConfig } from 'vitest/config'
import baseConfig from './vite.config.ts'

// Vitest shares the library's Vite pipeline (Vue SFCs + Tailwind CSS v4),
// so tests exercise the exact transforms consumers will run.
export default mergeConfig(
  baseConfig,
  defineConfig({
    test: {
      environment: 'happy-dom',
      setupFiles: ['./tests/setup.ts'],
      include: ['tests/**/*.test.ts'],
      css: true,
    },
  }),
)
