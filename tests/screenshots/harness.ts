/**
 * Drives the Studio under one seeded random source and one fake clock, so every run draws the
 * same numbers in the same frames, and compares each scene with its stored baseline under
 * tests/screenshots/baselines (one image per scene, viewport and platform).
 */
import { expect, type Page } from '../../apps/studio/test-support/playwright';

/** Seed the Studio draws from; fixed so that a run is reproducible on every machine. */
export const SEED = 42;
/** Fake wall clock at page load. */
export const START_TIME = new Date('2026-09-28T09:00:00Z');
/** Fraction of pixels allowed to differ from the baseline. */
export const TOLERANCE = 0.001;

export interface Viewport {
  width: number;
  height: number;
}

/** The two viewports the UI contract names. */
export const VIEWPORTS: Viewport[] = [
  { width: 1440, height: 900 },
  { width: 1920, height: 1080 },
];

/** The three widths of the UI contract (section 2.9), one in each band of the layout. */
export const CONTRACT_VIEWPORTS: Viewport[] = [
  { width: 1440, height: 900 },
  { width: 1024, height: 768 },
  { width: 360, height: 780 },
];

/** The localStorage key of the Studio's open teach bar; cleared so every run starts collapsed. */
export const TEACH_BAR_EXPANDED_KEY = 'ontaix.teachBar.expanded';

/**
 * The baseline name of a scene: `{scene}-light-{width}x{height}.png`, the platform added by the
 * config. `light` names the Studio's one theme.
 */
export const snapshotName = (scene: string, vp: Viewport): string => `${scene}-light-${vp.width}x${vp.height}.png`;

/**
 * Installs the fake clock and pauses it before navigation, so no frame runs until the test
 * advances time, and clears the remembered teach bar state.
 */
export async function prepare(page: Page): Promise<void> {
  await page.clock.install({ time: START_TIME });
  await page.clock.pauseAt(START_TIME);
  await page.addInitScript((key) => {
    try {
      localStorage.removeItem(key);
    } catch {
      // No storage: the teach bar starts collapsed anyway.
    }
  }, TEACH_BAR_EXPANDED_KEY);
}

/**
 * The fake clock accrues a few milliseconds of real time, different on every run, between its
 * install and its pause while the document is created. Everything the page does at load happens
 * inside that offset, and nothing there depends on time; from the first frame on, births and
 * clicks must land on identical ticks on every run. Advancing to the first frame boundary (tick
 * 16) removes the offset before any interaction.
 */
export async function alignClock(page: Page): Promise<void> {
  const ticks = await page.evaluate(() => performance.now());
  const toFrame = (16 - (Math.ceil(ticks) % 16)) % 16;
  if (toFrame) await page.clock.runFor(toFrame);
}

/** The name of the ontology the in-browser mock starts with, the organization's first. */
export const HOME = 'First line';

/** Waits until the page with this identifier has settled in a state other than loading. */
export async function pageSettled(page: Page, id: string): Promise<void> {
  await page.waitForSelector(`[data-page="${id}"][data-state]:not([data-state="loading"])`);
}

/**
 * Opens the Studio on the in-browser mock with the fixed seed, at Workspaces, its first page, and
 * goes to the Model of the first ontology the way a person does: its name in the table of the
 * workspace.
 */
export async function openStudio(page: Page): Promise<void> {
  await openWorkspace(page);
  await page.click(`[data-testid="workspace-items"] a.row-open:text-is("${HOME}")`);
  await pageSettled(page, 'B-10');
  await alignClock(page);
}

/** Opens the Studio on the in-browser mock with the fixed seed, on the workspace of the organization (B-02). */
export async function openWorkspace(page: Page): Promise<void> {
  await prepare(page);
  await page.goto(`/?seed=${SEED}&api=mock`);
  await page.waitForFunction(() => document.documentElement.dataset.ontaixReady === 'ready');
  await pageSettled(page, 'B-02');
}

/** Opens the showcase build, the v1 Studio full screen at `/`, on the in-browser mock with the fixed seed. */
export async function openShowcase(page: Page): Promise<void> {
  await prepare(page);
  await page.goto(`/?seed=${SEED}&api=mock`);
  await page.waitForFunction(() => document.documentElement.dataset.ontaixReady === 'ready');
  await alignClock(page);
}

/**
 * Opens the Changes tab of the inspector of the Model, where the proposals wait; below 1280 px the
 * inspector is a sheet that starts closed, so it is unfolded first. Answers true when it unfolded
 * the sheet. The showcase has no tabs.
 */
export async function openChanges(page: Page): Promise<boolean> {
  const unfold = page.locator('button[aria-label="Unfold inspector"]');
  const unfolded = (await unfold.count()) > 0 && (await page.locator('[data-page="B-10"]').count()) > 0;
  if (unfolded) await unfold.click();
  const tab = page.locator('[data-testid="inspector-tab-changes"]');
  if (await tab.count()) await tab.click();
  return unfolded;
}

/** Waits for the UI typeface so the canvas and the DOM use the final glyphs. */
export async function fontsReady(page: Page): Promise<void> {
  await page.evaluate(async () => {
    const weights = ['300', '400', '500', '600'];
    await Promise.all(weights.map((w) => document.fonts.load(`${w} 13px 'Hanken Grotesk Variable'`)));
    await document.fonts.load("400 12px 'IBM Plex Mono'");
    await document.fonts.ready;
  });
}

/**
 * Waits until every finite CSS animation and transition on the page has run to its end, then two
 * frames so the compositor shows that end state. For pages without a fake clock, where entrance
 * animations (`propin`, `fade`) run in real time: a capture with `animations: 'disabled'` jumps
 * a running animation to its end on the main thread, and Chromium sometimes keeps showing the
 * composited mid-way frame of an opacity and transform animation, the same frame in every
 * capture. An animation that finished on its own leaves no such frame. Infinite animations
 * (spinners) are left to the capture, which cancels them.
 */
export async function animationsSettled(page: Page): Promise<void> {
  await page.evaluate(async () => {
    const finite = document.getAnimations().filter((a) => Number.isFinite(a.effect?.getComputedTiming().endTime ?? Infinity));
    await Promise.all(finite.map((a) => a.finished.catch(() => undefined)));
    await new Promise<void>((done) => requestAnimationFrame(() => requestAnimationFrame(() => done())));
  });
}

/** Advances the fake clock in steps so timers and animation frames interleave as in real time. */
export async function advance(page: Page, ms: number, stepMs = 250): Promise<void> {
  let left = ms;
  while (left > 0) {
    const step = Math.min(stepMs, left);
    await page.clock.runFor(step);
    left -= step;
  }
}

/** The Studio's caption sequence, bumped by every caption. */
async function captionSeq(page: Page): Promise<number> {
  return page.evaluate(() => (window as unknown as { __ontaix: { store: { ui: { caption: { seq: number } } } } }).__ontaix.store.ui.caption.seq);
}

/** Waits until the Studio has captioned the outcome of an action whose API calls resolve in microtasks. */
async function captioned(page: Page, before: number): Promise<void> {
  await page.waitForFunction(
    (seq) => (window as unknown as { __ontaix: { store: { ui: { caption: { seq: number } } } } }).__ontaix.store.ui.caption.seq > seq,
    before,
  );
}

const blur = (page: Page) => page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());

/** Teaches the active company one sentence typed into the teach bar. */
export async function teachText(page: Page, sentence: string): Promise<void> {
  const seq = await captionSeq(page);
  await page.fill('#say', sentence);
  await page.press('#say', 'Enter');
  await blur(page);
  await captioned(page, seq);
}

/**
 * Answers the Studio's whole-document job with `503`, as the e2e suite does, so an imported
 * document is read sentence by sentence. The mock API answers `fetch` in the page, so the refusal
 * wraps `window.fetch` there rather than a Playwright route.
 */
async function refuseWholeDocument(page: Page): Promise<void> {
  await page.evaluate(() => {
    const w = window as Window & { __ontaixRefuseWholeDocument?: boolean };
    if (w.__ontaixRefuseWholeDocument) return;
    w.__ontaixRefuseWholeDocument = true;
    const previous = window.fetch.bind(window);
    window.fetch = (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
      if (!/\/api\/v1\/import\/[^/]+\/extraction$/.test(new URL(url, location.origin).pathname)) return previous(input, init);
      const problem = { title: 'Unavailable', status: 503, code: 'unavailable', detail: 'not in this scene' };
      return Promise.resolve(
        new Response(JSON.stringify(problem), { status: 503, headers: { 'content-type': 'application/problem+json' } }),
      );
    };
  });
}

/**
 * Imports a text document the way a person does: Import in the header of the Model opens the
 * Import page, the file is chosen there and detected, and Import reads it back on the Model. Every
 * sentence then runs.
 */
export async function importText(page: Page, name: string, text: string, ms = 2000): Promise<void> {
  await refuseWholeDocument(page);
  await openChanges(page);
  const before = await page.locator('#propList .prop').count();
  await page.click('[data-page="B-10"] .ph-actions button:text-is("Import")');
  await pageSettled(page, 'B-08');
  await page.setInputFiles('#importFile', { name, mimeType: 'text/plain', buffer: Buffer.from(text, 'utf-8') });
  await page.waitForSelector('#importConfirm:not([disabled])');
  await page.click('#importConfirm');
  await pageSettled(page, 'B-10');
  await openChanges(page);
  // The file is read in real time; the first sentence is taught at once after the refused
  // whole-document read, so the clock stays put until then.
  const proposals = () => page.locator('#propList .prop').count();
  const started = Date.now();
  while ((await proposals()) <= before) {
    if (Date.now() - started > 30_000) throw new Error('the import proposed nothing within 30 s');
    await page.waitForTimeout(20);
  }
  // Sentences are taught one clock tick apart; the clock advances until the import has finished.
  const finished = () => page.evaluate(() => /^Import (finished|failed)/.test(document.getElementById('captionKicker')?.textContent || ''));
  let spent = 0;
  while (!(await finished())) {
    if (spent >= 30_000) throw new Error('the import did not finish within 30 s of page time');
    await advance(page, 50, 50);
    spent += 50;
  }
  if (spent < ms) await advance(page, ms - spent);
}

/** The first domain product a new ontology is created with. */
export const FIRST_DOMAIN_PRODUCT = 'Valves';

/**
 * Creates an ontology the way a person does: the workspace in the breadcrumb, New, Ontology, its
 * name, description and first domain product, an empty start, Create ontology. Its Model opens and
 * it becomes the ontology the bar proposes to.
 */
export async function addCompany(page: Page, name: string, sub: string): Promise<void> {
  await page.click('[data-page="B-10"] .ph-crumbs a');
  await pageSettled(page, 'B-02');
  await page.click('[data-testid="workspace-new"]');
  await page.click('[data-testid="workspace-new-menu"] [data-action="new-ontology"]');
  await pageSettled(page, 'B-09');
  await page.fill('#noName', name);
  await page.fill('#noDescription', sub);
  await page.fill('#noFirstDomain', FIRST_DOMAIN_PRODUCT);
  await page.click('button:text-is("Create ontology")');
  await page.waitForFunction((n) => document.querySelector('[data-page="B-10"][data-state="ready"] .ph-crumbs')?.textContent?.includes(n), name);
  await blur(page);
}

/** Draws another ontology beside the open one: its check in the Ontologies menu of the toolbar. */
export async function showOntology(page: Page, name: string): Promise<void> {
  await page.click('[data-testid="toolbar-ontologies"]');
  await page.click(`[data-testid="toolbar-ontologies-popover"] [role="menuitemcheckbox"]:has-text("${name}")`);
  await page.keyboard.press('Escape');
}

/**
 * Proposes a relation through the relationship box: cell `a` is dragged onto cell `b`, the action
 * is typed and Enter proposes. Across companies, `equivalent to` proposes an equivalence. The
 * drag reads the cells' screen positions from the Studio's store.
 */
export async function relate(page: Page, a: [string, string], b: [string, string], action: string): Promise<void> {
  // The pointer leaves the canvas first, so the card of a concept it rested on closes and covers nothing.
  await page.mouse.move(1, 1);
  await advance(page, 300);
  const [from, to] = await page.evaluate(
    ({ a, b }) => {
      type N = { label: string; x: number; y: number; company: { name: string } | null };
      const { store } = (
        window as unknown as {
          __ontaix: { store: { s: { nodes: N[]; cam: { x: number; y: number; s: number } }; renderer: { v: { W: number; H: number } } } };
        }
      ).__ontaix;
      const { s, renderer } = store;
      // The canvas fills the picture of the Model; no changes panel covers it.
      const box = (document.getElementById('brain') as HTMLCanvasElement).getBoundingClientRect();
      const screen = ([label, company]: [string, string]): [number, number] => {
        const n = s.nodes.find((x) => x.label === label && x.company?.name === company);
        if (!n) throw new Error(`no cell ${label} in ${company}`);
        return [box.left + (n.x - s.cam.x) * s.cam.s + renderer.v.W / 2, box.top + (n.y - s.cam.y) * s.cam.s + renderer.v.H / 2];
      };
      return [screen(a), screen(b)];
    },
    { a, b },
  );
  await page.mouse.move(from[0], from[1]);
  await page.mouse.down();
  await page.mouse.move(to[0], to[1], { steps: 6 });
  await page.mouse.up();
  await advance(page, 300);
  const seq = await captionSeq(page);
  await page.fill('#lbAction', action);
  await page.press('#lbAction', 'Enter');
  await blur(page);
  await captioned(page, seq);
}

/**
 * Sentences that grow the home company one concept at a time, each from a concept already there,
 * in Sales, the first domain product of the first ontology and the one domain it holds.
 */
export const FIRST_MODEL = [
  'In sales, First line serves customers.',
  'In sales, a customer places sales orders.',
  'In sales, a sales order contains products.',
  'In sales, a sales order is fulfilled by deliveries.',
];

/** Sentences that grow a second company, Second line, after it was added; each from a concept already there. */
export const SECOND_MODEL = [
  'In sales, Second line serves clients.',
  'In sales, a client places client orders.',
  'In sales, a client order contains articles.',
];

/** Teaches the second model to the company being taught, sentence by sentence. */
export async function teachSecondModel(page: Page): Promise<void> {
  for (const sentence of SECOND_MODEL) {
    await teachText(page, sentence);
    await advance(page, 400);
  }
}

/**
 * Turns the organization's Animations off the way an administrator does, in Admin portal ›
 * Organization, then comes back to the page the scene was on. The key S of v1 does nothing on the
 * Model; the showcase build, the v1 Studio alone, still takes it.
 */
export async function animationsOff(page: Page): Promise<void> {
  const back = await page.evaluate(() => location.pathname);
  const model = (await page.locator('[data-page="B-10"]').count()) > 0;
  if (!model) {
    await page.keyboard.press('s');
    return;
  }
  await page.evaluate(() => {
    history.pushState(null, '', '/admin/organization');
    dispatchEvent(new PopStateEvent('popstate'));
  });
  await pageSettled(page, 'G-19');
  const animations = page.locator('button[role="switch"][data-set="animations"]');
  if ((await animations.getAttribute('aria-checked')) === 'true') {
    await animations.click();
    await page.click('[data-act="saveChanges"]');
    await page.waitForFunction(() => (window as unknown as { __ontaix: { store: { s: { SKIP: boolean } } } }).__ontaix.store.s.SKIP);
  }
  await page.evaluate((to) => {
    history.pushState(null, '', to);
    dispatchEvent(new PopStateEvent('popstate'));
  }, back);
  await pageSettled(page, 'B-10');
}

/** Fonts, animations off, then the first model taught sentence by sentence. */
export async function teachFirstModel(page: Page): Promise<void> {
  await fontsReady(page);
  await advance(page, 500);
  await animationsOff(page);
  for (const sentence of FIRST_MODEL) {
    await teachText(page, sentence);
    await advance(page, 400);
  }
}

/**
 * Opens an address of the Studio inside the running page, as a link does: the router moves and
 * the in-browser API keeps what the scene made. A reload would start the API empty.
 */
export async function openAddress(page: Page, path: string): Promise<void> {
  await page.evaluate((to) => {
    history.pushState(null, '', to);
    dispatchEvent(new PopStateEvent('popstate'));
  }, path);
  await page.waitForSelector('[data-page][data-state]:not([data-state="loading"])');
}

/** Where a cell of the canvas is on the screen, from the camera the Studio's store holds. */
export async function cellAt(page: Page, label: string, company: string = HOME): Promise<[number, number]> {
  return page.evaluate(
    ({ label, company }) => {
      type N = { label: string; x: number; y: number; company: { name: string } | null };
      const { store } = (
        window as unknown as {
          __ontaix: { store: { s: { nodes: N[]; cam: { x: number; y: number; s: number } }; renderer: { v: { W: number; H: number } } } };
        }
      ).__ontaix;
      const { s, renderer } = store;
      const box = (document.getElementById('brain') as HTMLCanvasElement).getBoundingClientRect();
      const n = s.nodes.find((x) => x.label === label && x.company?.name === company);
      if (!n) throw new Error(`no cell ${label} in ${company}`);
      return [box.left + (n.x - s.cam.x) * s.cam.s + renderer.v.W / 2, box.top + (n.y - s.cam.y) * s.cam.s + renderer.v.H / 2] as [number, number];
    },
    { label, company },
  );
}

/**
 * Answers the requests of the page whose path matches `path` itself, from now on: with a problem of
 * this status, with this body, or never (`'hold'`), so the page shows its loading state. The
 * in-browser API answers `fetch` in the page, so the answer wraps `window.fetch` there; a scene
 * calls it before the page that reads `path` opens for the first time, since a page shows what it
 * read last while it reads again.
 */
export async function answerInPage(page: Page, path: string, answer: { status: number; body?: unknown } | 'hold'): Promise<void> {
  await page.evaluate(
    ({ path, answer }) => {
      const previous = window.fetch.bind(window);
      const pattern = new RegExp(path);
      window.fetch = (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
        const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
        if (!pattern.test(new URL(url, location.origin).pathname)) return previous(input, init);
        if (answer === 'hold') return new Promise<Response>(() => undefined);
        const body = answer.body ?? { title: 'Refused', status: answer.status, code: answer.status === 403 ? 'forbidden' : 'internal', detail: 'answered by the scene' };
        const type = answer.body ? 'application/json' : 'application/problem+json';
        return Promise.resolve(new Response(JSON.stringify(body), { status: answer.status, headers: { 'content-type': type } }));
      };
    },
    { path, answer },
  );
}

/** Opens the Studio on the in-browser mock with the fixed seed at `path`, a page of an area, and waits until it has settled. */
export async function openAt(page: Page, path: string, id: string): Promise<void> {
  await prepare(page);
  await page.goto(`${path}?seed=${SEED}&api=mock`);
  await page.waitForFunction(() => document.documentElement.dataset.ontaixReady === 'ready');
  await pageSettled(page, id);
}
/** Approves every ready proposal from Changes. */
export async function approveAll(page: Page): Promise<void> {
  const unfolded = await openChanges(page);
  const seq = await captionSeq(page);
  await page.click('#approveAll');
  await captioned(page, seq);
  // An inspector unfolded to approve folds again: its × below 1280 px, its fold button above.
  if (unfolded) await page.locator('button[aria-label="Close inspector"]:visible, button[aria-label="Fold inspector"]:visible').first().click();
}

export interface ShotOptions {
  animations?: 'disabled' | 'allow';
  caret?: 'hide' | 'initial';
  clip?: { x: number; y: number; width: number; height: number };
}

/** Compares the page with the scene's baseline at the tolerance; `--update-snapshots` writes the baseline. */
export async function expectScene(page: Page, scene: string, vp: Viewport, options: ShotOptions = {}): Promise<void> {
  await expect(page).toHaveScreenshot(snapshotName(scene, vp), { maxDiffPixelRatio: TOLERANCE, ...options });
}
