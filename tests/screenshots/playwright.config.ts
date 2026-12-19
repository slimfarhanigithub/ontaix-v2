import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';

import { defineConfig } from '../../apps/studio/test-support/playwright';

const here = dirname(fileURLToPath(import.meta.url));
const studio = resolve(here, '../../apps/studio');

/** Port the built Studio is served on for the run. */
export const STUDIO_PORT = 4787;
/** Port the showcase build (the Studio with the demo brain, deployed nowhere) is served on for the run. */
export const SHOWCASE_PORT = 4788;

/** Test hooks (seeded random source, in-browser mock API) are compiled in only for these builds. */
const TEST_HOOKS = { VITE_ONTAIX_TEST_HOOKS: 'true' };

export default defineConfig({
  testDir: here,
  outputDir: resolve(here, 'output/test-results'),
  // Each project keeps its baselines beside its specs: baselines/ and showcase/baselines/. A text
  // baseline (`.text.yml`) is one file for every platform; an image is one per platform, since
  // fonts rasterise differently (the pathTemplate of toHaveScreenshot below).
  snapshotPathTemplate: '{testDir}/baselines/{arg}{ext}',
  // Each test opens its own pages, so CI shards the suite test by test (`--shard`); one worker per machine.
  fullyParallel: true,
  workers: 1,
  retries: 0,
  // The longest scenes teach, add a company, relate and open the portal on both pages.
  timeout: 360_000,
  // The JUnit file feeds the trace of requirements to tests (tools/trace.py).
  reporter: [
    ['list'],
    ['html', { outputFolder: resolve(here, 'output/report'), open: 'never' }],
    ['junit', { outputFile: resolve(here, 'output/junit.xml') }],
  ],
  // A pixel counts as different at a small colour distance (pixelmatch threshold 0.05 of the YIQ
  // range), so a surface or text colour that shifts a few levels is a difference; the default 0.2
  // lets a dark surface change colour unnoticed. Each scene allows 0.1 percent of such pixels; its
  // text baseline catches the changed word or control that fits inside them.
  expect: { toHaveScreenshot: { threshold: 0.05, pathTemplate: '{testDir}/baselines/{arg}-{platform}{ext}' } },
  use: {
    browserName: 'chromium',
    viewport: { width: 1440, height: 900 },
    deviceScaleFactor: 1,
    // Every platform shows times in one zone, so a scene says the same on every machine and its
    // one text baseline holds for all of them; CI runs in UTC.
    timezoneId: 'UTC',
  },
  projects: [
    // The product build: every scene of the Studio.
    {
      name: 'studio',
      testDir: here,
      testIgnore: 'showcase/**',
      use: { baseURL: `http://127.0.0.1:${STUDIO_PORT}` },
    },
    // The showcase build: the scenes of the demo brain, which the product build does not carry.
    {
      name: 'showcase',
      testDir: resolve(here, 'showcase'),
      use: { baseURL: `http://127.0.0.1:${SHOWCASE_PORT}` },
    },
  ],
  webServer: [
    {
      command: `pnpm exec vite build && pnpm exec vite preview --port ${STUDIO_PORT} --strictPort --host 127.0.0.1`,
      cwd: studio,
      env: TEST_HOOKS,
      url: `http://127.0.0.1:${STUDIO_PORT}/`,
      reuseExistingServer: false,
      timeout: 180_000,
    },
    {
      command: `pnpm exec vite build -c vite.showcase.config.ts && pnpm exec vite preview -c vite.showcase.config.ts --port ${SHOWCASE_PORT} --strictPort --host 127.0.0.1`,
      cwd: studio,
      env: TEST_HOOKS,
      url: `http://127.0.0.1:${SHOWCASE_PORT}/`,
      reuseExistingServer: false,
      timeout: 180_000,
    },
  ],
});
