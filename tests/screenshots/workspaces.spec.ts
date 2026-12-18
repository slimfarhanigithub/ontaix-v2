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
import { expect, test, type Page } from '../../apps/studio/test-support/playwright';
import {
  addCompany,
  advance,
  animationsOff,
  answerInPage,
  approveAll,
  cellAt,
  CONTRACT_VIEWPORTS,
  HOME,
  expectScene,
  FIRST_DOMAIN_PRODUCT,
  fontsReady,
  openAt,
  openChanges,
  openStudio,
  openWorkspace,
  pageSettled,
  showOntology,
  teachFirstModel,
  teachSecondModel,
} from './harness';

interface SceneScript {
  name: string;
  /** Opens the page the scene starts on, when it is not the usual one of its list. */
  open?: (page: Page) => Promise<void>;
  /** Drives the page from load to the frame under test. */
  play: (page: Page) => Promise<void>;
}

const SECOND = 'Second line';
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
      await page.fill('#noFirstDomain', FIRST_DOMAIN_PRODUCT);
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
      await page.fill('#noFirstDomain', FIRST_DOMAIN_PRODUCT);
    },
  },
  {
    name: 'B-09-file',
    play: async (page) => {
      await fontsReady(page);
      await newOntology(page);
      await page.fill('#noName', SECOND);
      await page.fill('#noFirstDomain', FIRST_DOMAIN_PRODUCT);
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
      await page.waitForSelector('#drMoreMenu [role^="menuitem"]');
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
  {
    name: 'B-10-delete-impact',
    play: async (page) => {
      await seeded(page);
      await clickCell(page, 'Product');
      await page.click('#drMore');
      await page.click('#drMoreMenu #drDelete');
      await page.waitForSelector('[data-testid="concept-delete-impact"] .props');
      await advance(page, 300);
    },
  },
  {
    name: 'B-10-property-form',
    play: async (page) => {
      await seeded(page);
      await clickCell(page, 'Product');
      await page.click('button[aria-label="Add property"]');
      await page.fill('#cpPropertyName', 'Unit price');
      await page.selectOption('#cpPropertyType', 'number');
      await advance(page, 300);
    },
  },
  {
    name: 'B-10-changes-not-owner',
    play: async (page) => {
      await notOwner(page);
      await teachFirstModel(page);
      await openChanges(page);
      await page.waitForSelector('[data-testid="proposal-card"] .mc-why');
      await advance(page, 1500);
    },
  },
  {
    name: 'B-10-language-model-unavailable',
    play: async (page) => {
      await fontsReady(page);
      await advance(page, 500);
      await languageModelDown(page);
      await page.fill('#say', 'A customer places sales orders.');
      await page.press('#say', 'Enter');
      await page.waitForSelector('[data-testid="model-unavailable"]');
      await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
      await advance(page, 1500);
    },
  },
];

/**
 * The person is a Builder who is not an Owner of what the proposals touch: the list of proposals
 * answers each with the decision the API computes for such a person, `not_approver` and the owners
 * of its domain product. The in-browser API's person may decide everything, so the answer is given
 * in the page, as the error and no-access scenes do.
 */
async function notOwner(page: Page) {
  await page.evaluate(() => {
    type Item = { domainProductId?: string | null; decision?: unknown };
    type Domain = { sid: string | null; name: string };
    const domains = () => (window as unknown as { __ontaix: { store: { s: { DOMAINS: Domain[] } } } }).__ontaix.store.s.DOMAINS;
    const previous = window.fetch.bind(window);
    window.fetch = async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
      const res = await previous(input, init);
      const method = (init?.method ?? 'GET').toUpperCase();
      if (method !== 'GET' || !/\/proposals$/.test(new URL(url, location.origin).pathname) || !res.ok) return res;
      const page = (await res.json()) as { items: Item[] };
      for (const p of page.items) {
        const name = domains().find((d) => d.sid === p.domainProductId)?.name;
        p.decision = {
          canDecide: false,
          reason: 'not_approver',
          approvers: name ? [{ kind: 'domain_product_owners', domainProductId: p.domainProductId, domainProductName: name }] : [{ kind: 'governors' }],
        };
      }
      return new Response(JSON.stringify(page), { status: 200, headers: { 'content-type': 'application/json' } });
    };
  });
}

/**
 * The language model does not answer: the parse of a sentence answers as the API does when its
 * provider fails, nothing drafted and the outcome `provider_error`. The in-browser API has no
 * language model to fail, so the answer is given in the page, for the plain and the streamed parse.
 */
async function languageModelDown(page: Page) {
  await page.evaluate(() => {
    const result = {
      outcome: 'not_understood',
      domainKey: null,
      intents: [],
      drafts: [],
      caption: 'The language model did not answer.',
      origin: 'text',
      originDetail: null,
      extractor: 'rules+llm',
      degraded: true,
      llmOutcome: 'provider_error',
      draftNotes: [],
      unresolved: [],
      segments: [],
    };
    const previous = window.fetch.bind(window);
    window.fetch = (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
      const path = new URL(url, location.origin).pathname;
      if (/\/teach\/parse\/stream$/.test(path))
        return Promise.resolve(new Response(JSON.stringify({ type: 'result', result }) + '\n', { status: 200, headers: { 'content-type': 'application/x-ndjson' } }));
      if (/\/teach\/parse$/.test(path)) return Promise.resolve(new Response(JSON.stringify(result), { status: 200, headers: { 'content-type': 'application/json' } }));
      return previous(input, init);
    };
  });
}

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

/** What the baselines cannot say in numbers: the proposal bar's width and the Import page on a phone. */
test.describe('the layout of the Model and of Import', () => {
  test('the proposal bar is up to 600 px wide at 1440 px, its field readable', async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: CONTRACT_VIEWPORTS.find((v) => v.width === 1440) });
    const page = await ctx.newPage();
    try {
      await openStudio(page);
      const bar = (await page.getByTestId('proposal-bar').boundingBox()) as { width: number };
      expect(bar.width).toBeGreaterThan(560);
      expect(bar.width).toBeLessThanOrEqual(600);
      const field = (await page.getByTestId('proposal-bar-input').boundingBox()) as { width: number };
      expect(field.width).toBeGreaterThan(280);
    } finally {
      await ctx.close();
    }
  });

  test('the inspector sheet at 1024 px lies over the toolbar: Approve all takes the click at its centre', async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: CONTRACT_VIEWPORTS.find((v) => v.width === 1024) });
    const page = await ctx.newPage();
    try {
      await openStudio(page);
      await openChanges(page);
      const top = await page.evaluate(() => {
        const r = (document.getElementById('approveAll') as HTMLElement).getBoundingClientRect();
        return document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)?.closest('#approveAll') !== null;
      });
      expect(top).toBe(true);
    } finally {
      await ctx.close();
    }
  });

  for (const vp of [CONTRACT_VIEWPORTS[0], CONTRACT_VIEWPORTS[2]])
    test(`the card of a concept stays inside the canvas and clear of the proposal bar at ${vp.width} px`, async ({ browser }) => {
      const ctx = await browser.newContext({ viewport: vp });
      const page = await ctx.newPage();
      try {
        await openStudio(page);
        await seeded(page);
        for (const label of ['Product', 'Delivery', 'Customer']) {
          await page.mouse.move(1, 1);
          await advance(page, 300);
          const [x, y] = await cellAt(page, label);
          await page.mouse.move(x, y, { steps: 4 });
          await advance(page, 600);
          const card = (await page.getByTestId('concept-card').boundingBox()) as { x: number; y: number; width: number; height: number };
          const canvas = (await page.locator('#brain').boundingBox()) as { x: number; y: number; width: number; height: number };
          const bar = (await page.getByTestId('proposal-bar').boundingBox()) as { y: number };
          expect(card.x, `${label}: left edge`).toBeGreaterThanOrEqual(canvas.x);
          expect(card.x + card.width, `${label}: right edge`).toBeLessThanOrEqual(canvas.x + canvas.width);
          expect(card.y + card.height, `${label}: above the bar`).toBeLessThanOrEqual(bar.y);
          const r = 12;
          const overConcept = x > card.x - r && x < card.x + card.width + r && y > card.y - r && y < card.y + card.height + r;
          expect(overConcept, `${label}: never over its concept`).toBe(false);
        }
      } finally {
        await ctx.close();
      }
    });

  test('Fit frames every ontology shown at 1440 px: its region and its name inside the canvas', async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: CONTRACT_VIEWPORTS[0] });
    const page = await ctx.newPage();
    try {
      await openStudio(page);
      await teachFirstModel(page);
      await addCompany(page, SECOND, SECOND_DESCRIPTION);
      await teachSecondModel(page);
      await showOntology(page, HOME);
      await advance(page, 2000);
      await page.click('[data-testid="toolbar-zoom"]');
      await page.getByRole('menuitem', { name: 'Fit' }).click();
      await advance(page, 3000);
      // Each shown ontology: its region (the hull of its concepts, padded 175 as the renderer
      // pads it) and the baseline of its name, drawn above the region, in page pixels.
      const shown = await page.evaluate(() => {
        type N = { x: number; y: number; dying?: boolean; kind: string; company: { name: string; hidden?: boolean } | null };
        const { store } = (
          window as unknown as {
            __ontaix: { store: { s: { nodes: N[]; companies: { name: string; hidden?: boolean }[]; cam: { x: number; y: number; s: number } }; renderer: { v: { W: number; H: number } } } };
          }
        ).__ontaix;
        const { s, renderer } = store;
        const box = (document.getElementById('brain') as HTMLCanvasElement).getBoundingClientRect();
        const sx = (x: number) => box.left + (x - s.cam.x) * s.cam.s + renderer.v.W / 2;
        const sy = (y: number) => box.top + (y - s.cam.y) * s.cam.s + renderer.v.H / 2;
        const pad = 175;
        const k = 1 / Math.max(s.cam.s, 0.5);
        return {
          canvas: { left: box.left, top: box.top, right: box.right, bottom: box.bottom },
          ontologies: s.companies
            .filter((c) => !c.hidden)
            .map((c) => {
              const members = s.nodes.filter((n) => n.company === c && !n.dying && n.kind !== 'source');
              if (!members.length) return { name: c.name, concepts: 0, region: null, nameAt: null };
              const xs = members.map((n) => n.x),
                ys = members.map((n) => n.y);
              const minY = Math.min(...ys);
              const cx = xs.reduce((a, x) => a + x, 0) / xs.length;
              return {
                name: c.name,
                concepts: members.length,
                region: { left: sx(Math.min(...xs) - pad), right: sx(Math.max(...xs) + pad), top: sy(minY - pad), bottom: sy(Math.max(...ys) + pad) },
                // The name's baseline, and the top of its capitals, 15 px scaled as the renderer draws it.
                nameAt: { x: sx(cx), baseline: sy(minY - pad - 8 - Math.round(18 * k)), top: sy(minY - pad - 8 - Math.round(18 * k) - Math.round(15 * k)) },
              };
            }),
        };
      });
      expect(shown.ontologies.map((o) => o.name).sort()).toEqual([HOME, SECOND].sort());
      const { canvas } = shown;
      for (const o of shown.ontologies) {
        expect(o.concepts, `${o.name} has concepts drawn`).toBeGreaterThan(0);
        const r = o.region as { left: number; right: number; top: number; bottom: number };
        const n = o.nameAt as { x: number; baseline: number; top: number };
        expect.soft(r.left, `${o.name}: region left edge`).toBeGreaterThanOrEqual(canvas.left);
        expect.soft(r.right, `${o.name}: region right edge`).toBeLessThanOrEqual(canvas.right);
        expect.soft(r.top, `${o.name}: region top edge`).toBeGreaterThanOrEqual(canvas.top);
        expect.soft(r.bottom, `${o.name}: region bottom edge`).toBeLessThanOrEqual(canvas.bottom);
        expect.soft(n.x, `${o.name}: name across`).toBeGreaterThan(canvas.left);
        expect.soft(n.x, `${o.name}: name across`).toBeLessThan(canvas.right);
        expect.soft(n.top, `${o.name}: name below the top of the canvas`).toBeGreaterThanOrEqual(canvas.top);
        expect.soft(n.baseline, `${o.name}: name above the bottom of the canvas`).toBeLessThanOrEqual(canvas.bottom);
      }
    } finally {
      await ctx.close();
    }
  });

  test('the count of a selection stays on one line, and the toolbar stays inside a 360 px screen', async ({ browser }) => {
    const vp = CONTRACT_VIEWPORTS[2];
    const ctx = await browser.newContext({ viewport: vp });
    const page = await ctx.newPage();
    try {
      await openStudio(page);
      await seeded(page);
      await clickCell(page, 'Product', ['Shift']);
      await clickCell(page, 'Customer', ['Shift']);
      const count = page.locator('#selBar .tb-text');
      const lineHeight = await count.evaluate((el) => parseFloat(getComputedStyle(el).lineHeight) || 18);
      expect(((await count.boundingBox()) as { height: number }).height).toBeLessThan(lineHeight * 1.5);
      for (const control of await page.locator('.editor-toolbar > *').all()) {
        const box = (await control.boundingBox()) as { x: number; width: number };
        expect(box.x + box.width).toBeLessThanOrEqual(vp.width);
      }
    } finally {
      await ctx.close();
    }
  });

  test('the drop zone, Choose file and Import fit a 360 px screen', async ({ browser }) => {
    const vp = CONTRACT_VIEWPORTS.find((v) => v.width === 360) as { width: number; height: number };
    const ctx = await browser.newContext({ viewport: vp });
    const page = await ctx.newPage();
    try {
      await openStudio(page);
      await importPage(page, { name: 'sales-notes.txt', mimeType: 'text/plain', buffer: Buffer.from(NOTES, 'utf-8') });
      for (const target of [page.locator('.drop-zone'), page.locator('.drop-zone button'), page.locator('[data-page="B-08"] button:text-is("Import")')]) {
        const box = (await target.boundingBox()) as { x: number; width: number };
        expect(box.x).toBeGreaterThanOrEqual(0);
        expect(box.x + box.width).toBeLessThanOrEqual(vp.width);
      }
    } finally {
      await ctx.close();
    }
  });
});
