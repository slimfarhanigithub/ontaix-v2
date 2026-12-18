/**
 * Screenshot regression of the pages carried from the v1 admin portal, each at its address in its
 * area: Catalog (Concepts, Relationships, Domain products), Monitor (Cost), Governance (Overview,
 * Audit log), Admin portal (Organization, Policies); Empty model shown in place on Concepts; Cost
 * with no language model call (the in-browser API calls none); the relationship box opened from
 * the Relationships page, on the Model of its ontology.
 * The Studio runs each script under the same seed and clock and is compared with its stored
 * baseline at 0.1 percent tolerance.
 *
 * Every scene starts from a first model taught through text and approved. Pages are opened by
 * address inside the running page. CSS animations (window and dialog entrances, spinners) do not
 * follow the fake clock, so screenshots are taken with animations finished.
 *
 * `--update-snapshots` writes the baselines of the running platform.
 */
import { test, type Page } from '../../apps/studio/test-support/playwright';
import {
  advance,
  approveAll,
  expectScene,
  openAddress,
  openStudio,
  teachFirstModel,
  VIEWPORTS,
} from './harness';

interface SceneScript {
  name: string;
  /** Drives the page from load to the frame under test. */
  play: (page: Page) => Promise<void>;
}

/** A first model taught through text and approved: one company with its first concepts. */
async function seeded(page: Page) {
  await teachFirstModel(page);
  await advance(page, 1100);
  await approveAll(page);
  await advance(page, 4000);
}

/** Opens the page at `path` and lets it settle. */
async function areaPage(page: Page, path: string) {
  await openAddress(page, path);
  await advance(page, 600);
}

const PAGES: [string, string][] = [
  ['G-08-concepts', '/catalog/concepts'],
  ['G-08-relationships', '/catalog/relationships'],
  ['G-05-ready', '/catalog/domain-products'],
  ['G-15-no-call', '/monitor/cost'],
  ['G-01-ready', '/governance/overview'],
  ['G-19-organization', '/admin/organization'],
  ['G-19-policies', '/admin/policies'],
];

const scenes: SceneScript[] = [
  ...PAGES.map(
    ([name, path]): SceneScript => ({
      name,
      play: async (page) => {
        await seeded(page);
        await areaPage(page, path);
      },
    }),
  ),
  {
    // The approvals of the first model, then one policy saved, so the log holds two categories.
    name: 'G-17-ready',
    play: async (page) => {
      await seeded(page);
      await areaPage(page, '/admin/policies');
      await page.getByRole('switch').first().click();
      await page.click('[data-act="saveChanges"]');
      await advance(page, 600);
      await areaPage(page, '/governance/audit-log');
    },
  },
  {
    // The Settings chip on: only setting changes, each `{setting}: {value}` from its detail (decision 88).
    name: 'G-17-settings',
    play: async (page) => {
      await seeded(page);
      await areaPage(page, '/admin/policies');
      await page.getByRole('switch').first().click();
      await page.click('[data-act="saveChanges"]');
      await advance(page, 600);
      await areaPage(page, '/governance/audit-log');
      await page.click('.filters button[data-f="settings"]');
      await advance(page, 300);
    },
  },
  {
    name: 'G-08-empty-model',
    play: async (page) => {
      await seeded(page);
      await areaPage(page, '/catalog/concepts');
      await page.click('#entResetModel');
      await advance(page, 300);
    },
  },
  {
    name: 'relationship-dialog',
    play: async (page) => {
      await seeded(page);
      await areaPage(page, '/catalog/relationships');
      await page.click('#lstRelations tbody tr:first-child td.act button.more');
      await advance(page, 100);
      await page.click('.dr-menu button[data-fn="edit"]');
      await advance(page, 1500);
    },
  },
];

/** Optional filters for a partial run: scene name fragments (comma-separated), one viewport. */
const only = process.env.ONTAIX_SCENE?.split(',');
const onlyViewport = process.env.ONTAIX_VIEWPORT;

for (const vp of VIEWPORTS) {
  if (onlyViewport && onlyViewport !== `${vp.width}x${vp.height}`) continue;
  for (const scene of scenes) {
    if (only && !only.some((o) => scene.name.includes(o))) continue;
    test(`${scene.name} · ${vp.width}x${vp.height}`, async ({ browser }) => {
      const ctx = await browser.newContext({ viewport: vp });
      const page = await ctx.newPage();
      try {
        await openStudio(page);
        await scene.play(page);
        await expectScene(page, scene.name, vp, { animations: 'disabled', caret: 'hide' });
      } finally {
        await ctx.close();
      }
    });
  }
}
