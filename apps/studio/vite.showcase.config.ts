import { fileURLToPath } from 'node:url';

import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

/**
 * The showcase build: the Studio with the demo brain (`showcase/`), built into `dist-showcase/`.
 * It is served for the screenshot scenes of the demo and deployed nowhere; the product build is
 * `vite.config.ts`.
 */
const studio = fileURLToPath(new URL('.', import.meta.url));

export default defineConfig({
  root: fileURLToPath(new URL('./showcase', import.meta.url)),
  envDir: studio,
  plugins: [react()],
  build: {
    outDir: fileURLToPath(new URL('./dist-showcase', import.meta.url)),
    emptyOutDir: true,
  },
});
