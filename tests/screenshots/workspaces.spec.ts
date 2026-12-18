/**
 * Screenshot regression of the area Workspaces in wave 0: a workspace (B-02), New ontology (B-09),
 * Import (B-08) and the states of the Model (B-10) that the canvas scenes do not take. Each scene
 * runs under the same seed and clock as the canvas scenes, at the three widths of the UI contract,
 * and is compared with its stored baseline at 0.1 percent tolerance.
 *
 * Every scene starts from the organization the in-browser API starts with and builds what it
 * shows through the product: ontologies through New ontology, concepts through the bar, decisions
 * through Approve all. The loading, error, no-access and empty states of a workspace answer the
 * request for its ontologies in the page (`answerInPage`): the in-browser API always holds the
 * organization's first ontology, and it has no failure or refusal to give.
 *
 * `--update-snapshots` writes the baselines of the running platform.
 */
import { test, type Page } from '../../apps/studio/test-support/playwright';
import {
  advance,
  answerInPage,
  approveAll,
  cellAt,
  CONTRACT_VIEWPORTS,
  HOME,
  expectScene,
  fontsReady,
  openAt,
  openChanges,
  openStudio,
  openWorkspace,
  pageSettled,
  teachFirstModel,
} from './harness';

interface SceneScript {
  name: string;
  /** Opens the page the scene starts on, when it is not the usual one of its list. */
  open?: (page: Page) => Promise<void>;
  /** Drives the page from load to the frame under test. */
  play: (page: Page) => Promise<void>;
}

const SECOND = 'Aurora Valves';
const SECOND_DESCRIPTION = 'industrial valves';
const TURTLE = '@prefix ex: <https://example.org/> .\nex:Pump a <http://www.w3.org/2002/07/owl#Class> .\n';
const NOTES = 'A customer places sales orders. A sales order contains products.';
/** The first bytes of a picture, which neither import reads. */
const PICTURE = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0, 0, 0, 0x0d]);

/** A first model taught through the bar and approved. */
async function seeded(page: Page) {
  await teachFirstModel(page);
  await advance(page, 1100);
  await approveAll(page);
  await advance(page, 4000);
}

/** The workspace, from the breadcrumb of the Model. */
async function backToWorkspace(page: Page) {
  await page.click('[data-page="B-10"] .ph-crumbs a');
  await pageSettled(page, 'B-02');
}

/** New › Ontology from the workspace. */
async function newOntology(page: Page) {
  await page.click('[data-testid="workspace-new"]');
  await page.click('[data-testid="workspace-new-menu"] [data-action="new-ontology"]');
  await pageSettled(page, 'B-09');
}

/** Import in the header of the Model, then a file chosen on its File step. */
async function importPage(page: Page, file: { name: string; mimeType: string; buffer: Buffer }) {
  await page.click('[data-page="B-10"] .ph-actions button:text-is("Import")');
  await pageSettled(page, 'B-08');
  await page.setInputFiles('#importFile', file);
  await page.waitForSelector('[data-testid="import-detected"], [data-testid="import-chosen"] .field-error');
}

/** Clicks a cell of the canvas as a person does. */
async function clickCell(page: Page, label: string, modifiers: ('Shift' | 'Control')[] = []) {
  const [x, y] = await cellAt(page, label);
  for (const m of modifiers) await page.keyboard.down(m);
  await page.mouse.click(x, y);
  for (const m of modifiers) await page.keyboard.up(m);
  await advance(page, 400);
}

const scenes: SceneScript[] = [
  { name: 'B-02-ready', play: (page) => fontsReady(page) },
  {
    name: 'B-02-new-menu',
    play: async (page) => {
      await fontsReady(page);
      await page.click('[data-testid="workspace-new"]');
    },
  },
  {
    name: 'B-02-item-selected',
    play: async (page) => {
      await fontsReady(page);
      await page.click('[data-testid="workspace-items"] tbody tr td:nth-child(2)');
    },
  },
  {
    name: 'B-02-delete-impact',
    play: async (page) => {
      await fontsReady(page);
      await newOntology(page);
      await page.fill('#noName', SECOND);
      await page.fill('#noDescription', SECOND_DESCRIPTION);
      await page.click('button:text-is("Create ontology")');
      await pageSettled(page, 'B-10');
      await backToWorkspace(page);
      const row = page.locator(`[data-testid="workspace-items"] tbody tr:has(a:text-is("${SECOND}"))`);
      await row.locator('button.more').click();
      await page.click('.dr-menu [data-action="delete"]');
      await page.waitForSelector('[data-testid="delete-impact"] .props');
    },
  },
  ...(
    [
      ['B-02-loading', 'loading', 'hold'],
      ['B-02-error', 'error', { status: 500 }],
      ['B-02-no-permission', 'no-permission', { status: 403 }],
      ['B-02-empty', 'empty', { status: 200, body: { items: [], page: 1, pageSize: 200, total: 0 } }],
    ] as const
  ).map(
    ([name, state, answer]): SceneScript => ({
      name,
      // The scene opens on another area, answers the ontologies of the workspace, then opens Workspaces.
      open: async (page) => {
        await openAt(page, '/governance/overview', 'G-01');
        await answerInPage(page, '^/api/v2/ontologies$', answer);
        await page.click('[data-testid="rail-item-workspaces"]');
        await page.waitForSelector('[data-page="B-02"][data-state="' + state + '"]');
      },
      play: (page) => fontsReady(page),
    }),
  ),
  {
    name: 'B-09-ready',
    play: async (page) => {
      await fontsReady(page);
      await newOntology(page);
      await page.fill('#noName', SECOND);
      await page.fill('#noDescription', SECOND_DESCRIPTION);
    },
  },
  {
    name: 'B-09-file',
    play: async (page) => {
      await fontsReady(page);
      await newOntology(page);
      await page.fill('#noName', SECOND);
      await page.check('input[name="noStart"][value="file"]');
      await page.setInputFiles('#noFile', { name: 'valves.ttl', mimeType: 'text/turtle', buffer: Buffer.from(TURTLE, 'utf-8') });
    },
  },
];

/** Scenes that start on the Model of the first ontology. */
const modelScenes: SceneScript[] = [
  {
    name: 'B-08-file',
    play: async (page) => {
      await fontsReady(page);
      await importPage(page, { name: 'sales-notes.txt', mimeType: 'text/plain', buffer: Buffer.from(NOTES, 'utf-8') });
    },
  },
  {
    name: 'B-08-read-as',
    play: async (page) => {
      await fontsReady(page);
      await importPage(page, { name: 'sales-notes.txt', mimeType: 'text/plain', buffer: Buffer.from(NOTES, 'utf-8') });
      await page.selectOption('#importReadAs', 'sentences');
    },
  },
  {
    name: 'B-08-failed',
    play: async (page) => {
      await fontsReady(page);
      await importPage(page, { name: 'diagram.png', mimeType: 'image/png', buffer: PICTURE });
    },
  },
  {
    name: 'B-10-concept-selected',
    play: async (page) => {
      await seeded(page);
      await clickCell(page, 'Sales order');
    },
  },
  {
    name: 'B-10-concept-menu',
    play: async (page) => {
      await seeded(page);
      await clickCell(page, 'Sales order');
      await page.click('#drMore');
      await advance(page, 300);
    },
  },
  {
    name: 'B-10-concept-card',
    play: async (page) => {
      await seeded(page);
      const [x, y] = await cellAt(page, 'Product');
      await page.mouse.move(x, y, { steps: 4 });
      await advance(page, 600);
    },
  },
  {
    name: 'B-10-relationship-box',
    play: async (page) => {
      await seeded(page);
      const [a, b] = [await cellAt(page, 'Product'), await cellAt(page, 'Customer')];
      await page.mouse.move(a[0], a[1]);
      await page.mouse.down();
      await page.mouse.move(b[0], b[1], { steps: 6 });
      await page.mouse.up();
      await advance(page, 600);
    },
  },
  {
    name: 'B-10-selection',
    play: async (page) => {
      await seeded(page);
      await clickCell(page, 'Product', ['Shift']);
      await clickCell(page, 'Customer', ['Shift']);
    },
  },
  {
    name: 'B-10-domains-menu',
    play: async (page) => {
      await seeded(page);
      await page.keyboard.press('d');
      await advance(page, 300);
    },
  },
  {
    name: 'B-10-changes-empty',
    play: async (page) => {
      await fontsReady(page);
      await advance(page, 500);
      await openChanges(page);
      await advance(page, 300);
    },
  },
  {
    name: 'B-10-export',
    play: async (page) => {
      await seeded(page);
      await page.click('[data-page="B-10"] .ph-actions button:text-is("Export")');
      await advance(page, 600);
    },
  },
  {
    name: 'B-10-loading',
    // The scene holds the read of the ontology, then opens its Model from the workspace.
    open: async (page) => {
      await openWorkspace(page);
      await answerInPage(page, '^/api/v2/ontologies/[^/]+$', 'hold');
      await page.click('[data-testid="workspace-items"] a.row-open:text-is("' + HOME + '")');
      await page.waitForSelector('[data-page="B-10"][data-state="loading"]');
    },
    play: (page) => fontsReady(page),
  },
];

/** Optional filters for a partial run: scene name fragments (comma-separated), one viewport. */
const only = process.env.ONTAIX_SCENE?.split(',');
const onlyViewport = process.env.ONTAIX_VIEWPORT;

for (const vp of CONTRACT_VIEWPORTS) {
  if (onlyViewport && onlyViewport !== `${vp.width}x${vp.height}`) continue;
  for (const [list, open] of [
    [scenes, openWorkspace],
    [modelScenes, openStudio],
  ] as const) {
    for (const scene of list) {
      if (only && !only.some((o) => scene.name.includes(o))) continue;
      test(`${scene.name} · ${vp.width}x${vp.height}`, async ({ browser }) => {
        const ctx = await browser.newContext({ viewport: vp });
        const page = await ctx.newPage();
        try {
          await (scene.open ?? open)(page);
          await scene.play(page);
          await expectScene(page, scene.name, vp, { animations: 'disabled', caret: 'hide' });
        } finally {
          await ctx.close();
        }
      });
    }
  }
}
