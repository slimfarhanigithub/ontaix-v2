/**
 * Screenshot regression of the canvas scenes of the Model (B-10): the Studio, same seed, same
 * clock, same viewport, compared with its stored baseline at 0.1 percent tolerance.
 *
 * The Studio is driven through the paths the product keeps: Workspaces to open the Model,
 * sentences through the bar, documents through the Import page, ontologies through New ontology,
 * relations through the relationship box, decisions through Approve all in Changes.
 *
 * Scenes: no concepts yet (an empty canvas: an ontology has no cell of its own), a first model taught through text and
 * approved, its proposals waiting in Changes, a second ontology created from New ontology, the
 * Legend open, each at the three widths of the UI contract; the full model (text, document import, a second
 * ontology taught through text, the panel and the inspector folded for room, equivalences, everything
 * approved) at 1440x900.
 *
 * `--update-snapshots` writes the baselines of the running platform.
 */
import { test, type Page } from '../../apps/studio/test-support/playwright';
import {
  addCompany,
  advance,
  animationsOff,
  showOntology,
  approveAll,
  expectScene,
  fontsReady,
  importText,
  openChanges,
  openStudio,
  relate,
  teachFirstModel,
  teachSecondModel,
  CONTRACT_VIEWPORTS,
  type Viewport,
} from './harness';

interface SceneScript {
  name: string;
  /** Drives the page from load to the frame under test. */
  play: (page: Page) => Promise<void>;
  /** Viewports the scene runs at; every contract viewport when left out. */
  viewports?: Viewport[];
}

const HOME = 'First line';
const SECOND = 'Second line';
const SECOND_SUB = 'the second line of business · two plants';

/** A small document taught after the first model: each sentence names a concept already there. */
const DOCUMENT = 'Every sales order is billed by invoices. A customer holds contracts. Short line.';

/** Settles the page: fonts, then enough frames for the caption typer and the toggles to land. */
async function settle(page: Page, ms: number) {
  await fontsReady(page);
  await advance(page, ms);
}

const scenes: SceneScript[] = [
  {
    name: 'B-10-empty',
    play: (page) => settle(page, 5000),
  },
  {
    name: 'B-10-ready',
    play: async (page) => {
      await teachFirstModel(page);
      await advance(page, 1100);
      await approveAll(page);
      await advance(page, 4000);
    },
  },
  {
    name: 'B-10-changes',
    play: async (page) => {
      await teachFirstModel(page);
      await openChanges(page);
      await advance(page, 5000);
    },
  },
  {
    name: 'B-10-several-ontologies',
    play: async (page) => {
      await settle(page, 500);
      await animationsOff(page);
      await addCompany(page, SECOND, SECOND_SUB);
      await showOntology(page, HOME);
      await advance(page, 5000);
    },
  },
  {
    name: 'B-10-full-model',
    viewports: [CONTRACT_VIEWPORTS[0]],
    play: async (page) => {
      await teachFirstModel(page);
      await importText(page, 'firstLine-sales.txt', DOCUMENT);
      await advance(page, 1000);
      await approveAll(page);
      await advance(page, 2000);
      await addCompany(page, SECOND, SECOND_SUB);
      await showOntology(page, HOME);
      await advance(page, 1500);
      await teachSecondModel(page);
      await advance(page, 1000);
      await approveAll(page);
      // Two ontologies side by side need the room of the panel and the inspector: both fold.
      await page.click('button[aria-label="Fold panel"]');
      await page.click('button[aria-label="Fold inspector"]');
      await advance(page, 3000);
      for (const [a, b] of [
        ['Client', 'Customer'],
        ['Client order', 'Sales order'],
        ['Article', 'Product'],
      ]) {
        await relate(page, [a, SECOND], [b, HOME], 'equivalent to');
        await advance(page, 400);
      }
      await approveAll(page);
      await advance(page, 6000);
    },
  },
  {
    name: 'B-10-legend',
    play: async (page) => {
      await settle(page, 500);
      await page.keyboard.press('l');
      await advance(page, 4500);
    },
  },
];

/** Optional filters for a partial run: scene name fragments (comma-separated), one viewport. */
const only = process.env.ONTAIX_SCENE?.split(',');
const onlyViewport = process.env.ONTAIX_VIEWPORT;

for (const vp of CONTRACT_VIEWPORTS) {
  if (onlyViewport && onlyViewport !== `${vp.width}x${vp.height}`) continue;
  for (const scene of scenes) {
    if (scene.viewports && !scene.viewports.includes(vp)) continue;
    if (only && !only.some((o) => scene.name.includes(o))) continue;
    test(`${scene.name} · ${vp.width}x${vp.height}`, async ({ browser }) => {
      const ctx = await browser.newContext({ viewport: vp });
      const page = await ctx.newPage();
      try {
        await openStudio(page);
        await scene.play(page);
        await expectScene(page, scene.name, vp);
      } finally {
        await ctx.close();
      }
    });
  }
}
