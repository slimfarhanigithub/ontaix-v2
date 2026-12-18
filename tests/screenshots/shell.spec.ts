/**
 * Screenshot regression of the frame of the areas: the panel folded, the inspector folded after
 * a domain product was selected, and Not found (C-04) for an address that names nothing. The
 * Studio runs each script under the same seed and clock and is compared with its stored baseline
 * at 0.1 percent tolerance. Pages are opened by address inside the running page.
 *
 * `--update-snapshots` writes the baselines of the running platform.
 */
import { expect, test, type Page } from '../../apps/studio/test-support/playwright';
import { advance, approveAll, expectScene, openAddress, openStudio, teachFirstModel, VIEWPORTS } from './harness';

interface SceneScript {
  name: string;
  play: (page: Page) => Promise<void>;
}

async function seeded(page: Page) {
  await teachFirstModel(page);
  await advance(page, 1100);
  await approveAll(page);
  await advance(page, 4000);
}

const scenes: SceneScript[] = [
  {
    name: 'shell-panel-folded',
    play: async (page) => {
      await seeded(page);
      await openAddress(page, '/catalog/concepts');
      await page.click('button[aria-label="Fold panel"]');
      await advance(page, 300);
    },
  },
  {
    name: 'shell-inspector-folded',
    play: async (page) => {
      await seeded(page);
      await openAddress(page, '/catalog/domain-products');
      await page.click('button[data-fn="select"]');
      await advance(page, 300);
      await page.keyboard.press('p');
      await advance(page, 300);
    },
  },
  {
    name: 'G-05-domain-product-selected',
    play: async (page) => {
      await seeded(page);
      await openAddress(page, '/catalog/domain-products');
      await page.click('button[data-fn="select"]');
      await advance(page, 300);
    },
  },
  {
    name: 'C-04-not-found',
    play: async (page) => {
      await seeded(page);
      await openAddress(page, '/catalog/nothing-here');
      await advance(page, 300);
    },
  },
];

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

/** The left edge of each line of the label of the active rail item, and the right edge of its accent bar. */
async function activeRailEdges(page: Page): Promise<{ bar: number; label: number }> {
  return page.evaluate(() => {
    const item = document.querySelector('[data-testid^="rail-item-"][aria-current="page"]') as HTMLElement;
    const before = getComputedStyle(item, '::before');
    const bar = item.getBoundingClientRect().left + item.clientLeft + parseFloat(before.left) + parseFloat(before.width);
    const range = document.createRange();
    range.selectNodeContents(item.querySelector('span') as HTMLElement);
    const label = Math.min(...[...range.getClientRects()].map((r) => r.left));
    return { bar, label };
  });
}

for (const [area, path] of [
  ['governance', '/governance/overview'],
  ['admin', '/admin/organization'],
] as const) {
  test(`the accent bar of the active rail item leaves its label clear · ${area}`, async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await ctx.newPage();
    try {
      await openStudio(page);
      await openAddress(page, path);
      await advance(page, 300);
      const { bar, label } = await activeRailEdges(page);
      expect(label).toBeGreaterThanOrEqual(bar + 1);
    } finally {
      await ctx.close();
    }
  });
}
