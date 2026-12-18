/**
 * Baselines of the proposal bar of the Model (B-10), the compact teach bar of v1, in each of its
 * states (the canvas scenes capture it at rest). Each state is captured at the three widths of the
 * UI contract and compared with a stored baseline under
 * tests/screenshots/baselines at 0.1 percent tolerance. Only the bottom of the page, where the
 * bar, the tools row and the open history sit, is captured; the text of the whole page is compared
 * exactly with its text baseline.
 *
 * States: collapsed and idle; collapsed with a long caption; listening; processing with a queued
 * sentence; not understood with the sentence put back; open with the history and a long sentence;
 * a draft refused as expired, the sentence kept, and as already proposed, with Open; live teaching
 * off. Every run starts collapsed.
 *
 * `--update-snapshots` writes the baselines of the running platform.
 */
import { test, expect, type Page } from '../../apps/studio/test-support/playwright';
import { advance, CONTRACT_VIEWPORTS, expectSceneText, fontsReady, openStudio, TOLERANCE } from './harness';

/** Height of the captured strip at the bottom of the page. */
const STRIP = 440;

const LONG_CAPTION =
  'Pump is a product · Plant produces Pump · Production line assembles Pump · Quality inspects every batch before it leaves the plant. Waiting for your approval on the right.';
const LONG_SENTENCE =
  'In quality, an inspection checks every batch of pumps before it leaves the plant, and each failed inspection opens a non-conformity that the quality engineer owns until it is closed.';
const HINT = 'Try "<subject> <action> <object>", "A is a B", or "A that … is a B". Start with "In quality, …" to choose the domain product.';

type StoreHandle = {
  caption(kicker: string, text: string): void;
  setSay(v: string): void;
  bump(): void;
  ui: { listening: boolean; processing: number; settings: Record<string, unknown> | null };
};

/** Runs `fn` in the page against the Studio's store, which the test build exposes. */
async function withStore<A>(page: Page, fn: (store: StoreHandle, arg: A) => void, arg?: A): Promise<void> {
  const store = await page.evaluateHandle(() => (window as unknown as { __ontaix: { store: StoreHandle } }).__ontaix.store);
  await store.evaluate(fn, arg as A);
}

/**
 * A sentence sent from the bar whose drafts the API refuses for their record: `POST /proposals/batch`
 * answers with this problem, as the API does for a record older than seven days or one that already
 * made a proposal. The in-browser API parses and proposes in one go, so neither can happen there,
 * and the answer is given in the page.
 */
async function refusedDraft(page: Page, problem: { status: number; code: string }): Promise<void> {
  await page.evaluate((problem) => {
    const previous = window.fetch.bind(window);
    window.fetch = (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
      if (!/\/proposals\/batch$/.test(new URL(url, location.origin).pathname)) return previous(input, init);
      const body = { title: 'Refused', status: problem.status, code: problem.code, detail: 'answered by the scene' };
      return Promise.resolve(new Response(JSON.stringify(body), { status: problem.status, headers: { 'content-type': 'application/problem+json' } }));
    };
  }, problem);
  await page.fill('#say', 'In sales, a customer places sales orders.');
  await page.press('#say', 'Enter');
  // The parse and the batch answer on timers of the page's clock, which runs until the bar says so.
  const kicker = page.locator('#captionKicker');
  for (let spent = 0; (await kicker.textContent()) !== 'Refused'; spent += 100) {
    if (spent >= 10_000) throw new Error('the bar did not show the refusal within 10 s of page time');
    await advance(page, 100);
  }
  // A sentence put back is focused and selected for the person to fix, a frame after the refusal
  // shows, or before it: the field is left at rest once the bar has answered, its selection
  // collapsed and its text scrolled to the start, so every run draws it the same way.
  await advance(page, 100);
  await page.evaluate(() => {
    const field = document.getElementById('say') as HTMLInputElement | HTMLTextAreaElement | null;
    field?.setSelectionRange(0, 0);
    if (field) field.scrollLeft = 0;
    (document.activeElement as HTMLElement | null)?.blur();
  });
}

interface State {
  name: string;
  drive: (page: Page) => Promise<void>;
}

const STATES: State[] = [
  { name: 'collapsed-idle', drive: async () => undefined },
  {
    name: 'collapsed-long-caption',
    drive: (page) => withStore(page, (store, text) => store.caption('Understood 4 statements', text), LONG_CAPTION),
  },
  {
    name: 'listening',
    drive: (page) =>
      withStore(
        page,
        (store, words) => {
          store.ui.listening = true;
          store.setSay(words);
        },
        'In sales, a customer places',
      ),
  },
  {
    name: 'processing',
    drive: (page) =>
      withStore(page, (store) => {
        store.caption('Understood 2 statements', 'Pump is a product · Plant produces Pump.');
        store.ui.processing = 2;
        store.bump();
      }),
  },
  {
    name: 'not-understood',
    drive: (page) =>
      withStore(
        page,
        (store, arg) => {
          store.caption('Not understood', arg.hint);
          store.setSay(arg.say);
        },
        { hint: HINT, say: 'purple elephants dance' },
      ),
  },
  {
    name: 'expanded',
    drive: async (page) => {
      await withStore(
        page,
        (store, arg) => {
          store.caption('Approved', 'Pump is now part of Production, version 3.');
          store.caption('Not understood', arg.hint);
          store.caption('Understood 2 statements', 'Pump is a product · Plant produces Pump. Waiting for your approval on the right.');
          store.setSay(arg.say);
        },
        { hint: HINT, say: LONG_SENTENCE },
      );
      await page.focus('#teachMore');
      await page.keyboard.press('Enter');
      await expect(page.locator('#teachMore')).toHaveAttribute('aria-expanded', 'true');
      await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
    },
  },
  {
    name: 'draft-expired',
    drive: (page) => refusedDraft(page, { status: 422, code: 'draft_ref_expired' }),
  },
  {
    name: 'draft-used',
    drive: (page) => refusedDraft(page, { status: 409, code: 'draft_ref_used' }),
  },
  {
    name: 'live-teaching-off',
    drive: (page) =>
      withStore(page, (store) => {
        store.ui.settings = { ...(store.ui.settings || {}), liveTeaching: false };
        store.bump();
      }),
  },
];

const only = process.env.ONTAIX_SCENE?.split(',');

for (const vp of CONTRACT_VIEWPORTS) {
  for (const state of STATES) {
    if (only && !only.some((o) => state.name.includes(o))) continue;
    // `light` names the Studio's one theme.
    const name = `B-10-bar-${state.name}-light-${vp.width}x${vp.height}`;
    test(`${state.name} · ${vp.width}x${vp.height}`, async ({ browser }) => {
      const ctx = await browser.newContext({ viewport: vp });
      const page = await ctx.newPage();
      try {
        await openStudio(page);
        await fontsReady(page);
        await advance(page, 500);
        await state.drive(page);
        // The caption typer, the status delay and the log's entrance finish before the capture.
        await advance(page, 5000);
        await expect.soft(page).toHaveScreenshot(`${name}.png`, {
          clip: { x: 0, y: vp.height - STRIP, width: vp.width, height: STRIP },
          animations: 'disabled',
          caret: 'hide',
          maxDiffPixelRatio: TOLERANCE,
        });
        await expectSceneText(page, `${name}.png`);
      } finally {
        await ctx.close();
      }
    });
  }
}
