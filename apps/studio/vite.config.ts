import { fileURLToPath } from 'node:url';

import react from '@vitejs/plugin-react';
import { loadEnv } from 'vite';
import { defineConfig } from 'vitest/config';

import { productBundleGuard } from './build/productBundleGuard';

/** Where the dev server forwards `/api`; the in-browser mock answers before the proxy when no API is configured. */
const apiProxy = process.env.ONTAIX_API_PROXY || "http://127.0.0.1:8000";

const studio = fileURLToPath(new URL('.', import.meta.url));

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, studio, 'VITE_');
  // A test-hook build (and any non-production mode) carries the in-browser mock API; no product build carries the showcase.
  const allowMock = mode !== 'production' || env.VITE_ONTAIX_TEST_HOOKS === 'true';
  return {
    plugins: [react(), productBundleGuard({ root: studio, allowMock })],
    server: {
      port: 5173,
      proxy: {
        "/api": { target: apiProxy, changeOrigin: true },
      },
    },
    test: {
      environment: "jsdom",
      globals: true,
      setupFiles: ["./src/test-setup.ts"],
    },
  };
});
