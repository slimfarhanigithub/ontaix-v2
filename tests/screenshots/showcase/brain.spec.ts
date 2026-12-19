/**
 * Screenshot regression of the demo brain built on a first model, same seed and fake clock as the
 * canvas scenes, compared with its stored baseline at 0.1 percent tolerance. The scenes run against
 * the showcase build (`apps/studio/vite.showcase.config.ts`, the `showcase` project of the
 * config), since the product build carries no demo; their baselines are in `showcase/baselines/`.
 *
 * Scenes, each a moment of the demo's own plan: the new concepts mapped to the sources close up
 * (1.8 s after the first one buds); the brain growing, the sources over it connected to it (7 s
 * into the growth); the third lobe firing; the whole brain firing in the cascade; the first
 * agent's question, its route lit; its proposal just approved; every agent at work (1 s after the
 * demo has played). The mapping, the growing brain and the agents at work run at 1440x900 and on
 * a phone (390x844, touch); the others at 1440x900.
 *
 * The first model is taught with Skip animation on, as every canvas scene is; the scene turns it
 * off with `S` before starting the demo, so the demo plays.
 *
 * `--update-snapshots` writes the baselines of the running platform.
 */
import { test, type Page } from '../../../apps/studio/test-support/playwright';
import { advance, approveAll, expectScene, openShowcase, teachFirstModel, type Viewport } from '../harness';

const DESKTOP: Viewport = { width: 1440, height: 900 };
const PHONE: Viewport = { width: 390, height: 844 };

interface Plan {
  mapping: number;
  connected: number;
  firing: number;
  cascade: number;
  question: number;
  approved: number;
  agents: number;
}

interface BrainScene {
  name: string;
  /** Seconds after the demo starts at which the frame is taken. */
  at: (p: Plan) => number;
  viewports: Viewport[];
}

const scenes: BrainScene[] = [
  { name: 'brain-mapping', at: (p) => p.mapping, viewports: [DESKTOP, PHONE] },
  { name: 'brain-connected', at: (p) => p.connected, viewports: [DESKTOP, PHONE] },
  { name: 'brain-firing', at: (p) => p.firing, viewports: [DESKTOP] },
  { name: 'brain-cascade', at: (p) => p.cascade, viewports: [DESKTOP] },
  { name: 'brain-question', at: (p) => p.question, viewports: [DESKTOP] },
  { name: 'brain-approved', at: (p) => p.approved, viewports: [DESKTOP] },
  { name: 'brain-agents', at: (p) => p.agents, viewports: [DESKTOP, PHONE] },
];

/**
 * The demo's agents work across the domains of v1's templates; the in-browser API starts with the
 * first ontology's first domain product only, so the others are proposed and approved through its
 * API first, as a person adds them, and the scene reloads them.
 */
async function templateDomains(page: Page): Promise<void> {
  await page.evaluate(async () => {
    const names: [string, string][] = [
      ['Production', '#d30c55'],
      ['Supply', '#2563eb'],
      ['Logistics', '#a07621'],
      ['Quality', '#6f6a64'],
      ['Maintenance', '#7c3aed'],
      ['Finance', '#0e7490'],
      ['People', '#c2410c'],
      ['Engineering', '#4d7c0f'],
    ];
    const json = { 'content-type': 'application/json' };
    for (const [name, color] of names) {
      const res = await fetch('/api/v1/domains', { method: 'POST', headers: json, body: JSON.stringify({ name, color }) });
      if (!res.ok) throw new Error(`the domain ${name} was refused: ${res.status}`);
      const p = (await res.json()) as { id: string };
      const ok = await fetch(`/api/v1/proposals/${p.id}/approve`, { method: 'POST', headers: json });
      if (!ok.ok) throw new Error(`the domain ${name} was not approved: ${ok.status}`);
    }
    await (window as unknown as { __ontaix: { store: { reloadScene(): Promise<void> } } }).__ontaix.store.reloadScene();
  });
}

/** Teaches and approves the first model, turns animations back on and starts the demo; answers its plan. */
async function startDemo(page: Page, phone: boolean): Promise<Plan> {
  await templateDomains(page);
  await teachFirstModel(page);
  await advance(page, 1100);
  if (phone) await page.tap('#panelShow');
  await approveAll(page);
  if (phone) await page.tap('#panelHide');
  await advance(page, 4000);
  await page.keyboard.press('s');
  if (phone) await page.tap('#brainDemo');
  else await page.click('#brainDemo');
  return page.evaluate(() => {
    type Demo = {
      stories: number;
      growAt: number;
      duration: number;
      cells: { born: number; story: { source: boolean } | null }[];
      rig: { runs: { at: number }[]; allAt: number; question: { answerAt: number }; proposal: { approveAt: number } };
    };
    const d = (window as unknown as { __ontaix: { store: { s: { overlay: { brain: Demo } } } } }).__ontaix.store.s.overlay.brain;
    const mapped = d.cells.slice(0, d.stories).filter((c) => !c.story?.source);
    const firstMapped = Math.min(...mapped.map((c) => c.born));
    return {
      mapping: firstMapped + 1.8,
      connected: d.growAt + 7,
      firing: d.rig.runs[2].at + 1.1,
      cascade: d.rig.allAt + 1,
      question: d.rig.question.answerAt - 0.7,
      approved: d.rig.proposal.approveAt + 0.3,
      agents: d.duration + 1,
    };
  });
}

/** The showcase plan uses elapsed time. Keep the final 500 animation frames for the
 * camera to settle, and jump whole 16 ms ticks so the capture stays on the same frame. */
async function advanceToScene(page: Page, targetMs: number): Promise<void> {
  const frameMs = 16;
  const settleMs = 500 * frameMs;
  const jumpMs = Math.max(0, Math.floor((targetMs - settleMs) / frameMs) * frameMs);
  if (jumpMs) await page.clock.fastForward(jumpMs);
  await advance(page, targetMs - jumpMs);
}

const only = process.env.ONTAIX_SCENE?.split(',');

for (const scene of scenes) {
  if (only && !only.some((o) => scene.name.includes(o))) continue;
  for (const vp of scene.viewports) {
    const phone = vp === PHONE;
    const name = phone ? `phone-${scene.name}` : scene.name;
    test(`${name} · ${vp.width}x${vp.height}`, async ({ browser }) => {
      test.setTimeout(180_000);
      const ctx = await browser.newContext(phone ? { viewport: vp, isMobile: true, hasTouch: true, deviceScaleFactor: 1 } : { viewport: vp });
      const page = await ctx.newPage();
      try {
        await openShowcase(page);
        const plan = await startDemo(page, phone);
        await advanceToScene(page, Math.round(scene.at(plan) * 1000));
        await expectScene(page, name, vp, phone ? { animations: 'disabled', caret: 'hide' } : {});
      } finally {
        await ctx.close();
      }
    });
  }
}
