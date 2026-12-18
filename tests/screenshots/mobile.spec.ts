/**
 * Screenshot regression of the Studio on a phone: 390x844, a touch screen (coarse pointer), the
 * same seed and fake clock as the canvas scenes, compared with its stored baseline at 0.1 percent
 * tolerance. Under 900 px the inspector of the Model is a full-screen sheet, closed until a concept
 * is selected or it is unfolded, the rail is a bar at the bottom, and every control a finger aims at
 * offers at least 40 px.
 *
 * Scenes: the Model with no concepts; pending proposals; Changes open in the sheet; the first
 * model approved through the sheet; the Domains menu open; a concept selected, in the sheet;
 * Governance Overview; the Catalog's Concepts list, one card per row.
 *
 * `--update-snapshots` writes the baselines of the running platform.
 */
import { test, type Page } from '../../apps/studio/test-support/playwright';
import { advance, approveAll, expectScene, fontsReady, openAddress, openStudio, teachFirstModel, type Viewport } from './harness';

/** The phone of the UI contract's teach bar baselines. */
const PHONE: Viewport = { width: 390, height: 844 };

interface PhoneScene {
  name: string;
  play: (page: Page) => Promise<void>;
}

/** Unfolds the inspector, a full-screen sheet on a phone. */
const openSheet = (page: Page) => page.tap('button[aria-label="Unfold inspector"]');
/** Closes the sheet with its ×. */
const closeSheet = (page: Page) => page.tap('button[aria-label="Close inspector"]');

/** Teaches the first model, approves it from Changes in the sheet and closes the sheet. */
async function approvedModel(page: Page): Promise<void> {
  await teachFirstModel(page);
  await advance(page, 1100);
  await openSheet(page);
  await approveAll(page);
  await closeSheet(page);
  await advance(page, 4000);
}

const scenes: PhoneScene[] = [
  {
    name: 'B-10-empty',
    play: async (page) => {
      await fontsReady(page);
      await advance(page, 5000);
    },
  },
  {
    name: 'B-10-pending-proposals',
    play: async (page) => {
      await teachFirstModel(page);
      await advance(page, 5000);
    },
  },
  {
    name: 'B-10-changes',
    play: async (page) => {
      await teachFirstModel(page);
      await advance(page, 1100);
      await openSheet(page);
      await page.tap('[data-testid="inspector-tab-changes"]');
      await advance(page, 1000);
    },
  },
  {
    name: 'B-10-ready',
    play: approvedModel,
  },
  {
    name: 'B-10-domains-menu',
    play: async (page) => {
      await approvedModel(page);
      await page.tap('[data-testid="toolbar-domains"]');
      await advance(page, 1000);
    },
  },
  {
    name: 'B-10-concept-selected',
    play: async (page) => {
      await approvedModel(page);
      await page.evaluate(() => {
        type N = { label: string };
        const store = (window as unknown as { __ontaix: { store: { s: { nodes: N[] }; openDrawer(n: N): void } } }).__ontaix.store;
        const n = store.s.nodes.find((x) => x.label === 'Sales order');
        if (!n) throw new Error('no Sales order cell');
        store.openDrawer(n);
      });
      await advance(page, 1000);
    },
  },
  {
    name: 'G-01-ready',
    play: async (page) => {
      await fontsReady(page);
      await advance(page, 500);
      await openAddress(page, '/governance/overview');
      await advance(page, 1500);
    },
  },
  {
    name: 'G-08-concepts',
    play: async (page) => {
      await approvedModel(page);
      await openAddress(page, '/catalog/concepts');
      await advance(page, 1500);
    },
  },
  {
    // The panel is a menu opened by the title of the page.
    name: 'G-08-sections',
    play: async (page) => {
      await approvedModel(page);
      await openAddress(page, '/catalog/concepts');
      await advance(page, 1500);
      await page.getByRole('heading', { level: 1, name: 'Concepts' }).getByRole('button').click();
      await advance(page, 300);
    },
  },
];

const only = process.env.ONTAIX_SCENE?.split(',');

for (const scene of scenes) {
  if (only && !only.some((o) => scene.name.includes(o))) continue;
  const name = `phone-${scene.name}`;
  test(`${name} · ${PHONE.width}x${PHONE.height}`, async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: PHONE, isMobile: true, hasTouch: true, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    try {
      await openStudio(page);
      await scene.play(page);
      await expectScene(page, name, PHONE, { animations: 'disabled', caret: 'hide' });
    } finally {
      await ctx.close();
    }
  });
}
