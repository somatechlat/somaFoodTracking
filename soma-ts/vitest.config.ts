// SPDX-License-Identifier: Apache-2.0
import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    include: ['packages/*/test/**/*.test.ts', 'apps/*/test/**/*.test.ts'],
    environment: 'node',
    // The bounded-queue/dead-letter parity suites persist up to 505 entries
    // through fake-indexeddb on every mutation; allow headroom on slow CI.
    testTimeout: 30000,
  },
});
