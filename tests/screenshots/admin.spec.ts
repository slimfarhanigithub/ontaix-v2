/**
 * Screenshot regression of the pages carried from the v1 admin portal, each at its address in its
 * area: Catalog (Concepts, Relationships, Domain products), Monitor (Cost), Governance (Overview,
 * Audit log), Admin portal (Organization, Policies); Empty model shown in place on Concepts; Cost
 * with no language model call (the in-browser API calls none); the relationship box opened from
 * the Relationships page, on the Model of its ontology; the Audit log with an entry of the platform
 * itself and one of an erased account, which the in-browser API cannot make and the page answers.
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
    // The newest entry made by the platform itself, the next by an account erased since.
    name: 'G-17-actors',
    play: async (page) => {
      await seeded(page);
      await auditActors(page);
      await areaPage(page, '/governance/audit-log');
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

/**
 * The audit log answers its newest entry with a null actor, as the API does for what the platform
 * itself does, and the next with an actor whose name is null, as it does for an erased account.
 * The in-browser API has neither, so the answer is given in the page.
 */
async function auditActors(page: Page) {
  await page.evaluate(() => {
    type Entry = { actor: { kind: string; id?: string | null; name?: string | null } };
    const previous = window.fetch.bind(window);
    window.fetch = async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
      const res = await previous(input, init);
      const method = (init?.method ?? 'GET').toUpperCase();
      if (method !== 'GET' || !/\/audit$/.test(new URL(url, location.origin).pathname) || !res.ok) return res;
      const page = (await res.json()) as { items: Entry[] };
      const [system, erased] = page.items;
      if (system) system.actor = { kind: 'system', id: null, name: null };
      if (erased) erased.actor = { kind: 'user', id: '3f9c2a7e-51d4-4b8e-9a61-0c2d7e4f8b13', name: null };
      return new Response(JSON.stringify(page), { status: 200, headers: { 'content-type': 'application/json' } });
    };
  });
}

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
