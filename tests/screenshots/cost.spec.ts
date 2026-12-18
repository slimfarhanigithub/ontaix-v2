/**
 * Screenshot regression of Cost (G-15) with a month of language model use: scene `G-15-ready`.
 * The in-browser API calls no language model, so its cost is zero (scene `G-15-no-call`). Here the
 * Studio is opened with `?api=real` and this spec answers the API from recorded usage: one row per
 * call, as the API stores it (`llm_call`), summed by purpose the way `GET /cost` sums them. No
 * figure is written by hand; each comes from the records.
 *
 * `--update-snapshots` writes the baselines of the running platform.
 */
import { expect, test, type Route } from '../../apps/studio/test-support/playwright';
import { animationsSettled, expectSceneText, fontsReady, TOLERANCE, VIEWPORTS } from './harness';

const CSRF = 'screenshot-csrf-'.padEnd(43, 'x');
/** The wall clock of the scene: the 17th of the month whose use is shown. */
const NOW = new Date('2026-12-17T10:00:00Z');
const MONTH = '2026-12-01';
const TOKEN_CAP = 2_000_000;
const OCR_PAGE_CAP = 1_000;

const json = (body: unknown, status = 200) => ({ status, contentType: 'application/json', body: JSON.stringify(body) });

const ORGANIZATION = { id: 'org-1', name: 'Main organization', slug: 'main' };
const PERSON = { id: 'u-1', name: 'Elena Varga', email: 'elena.varga@org.example' };

const session = {
  kind: 'member',
  account: { id: 'acc-1', email: PERSON.email, name: PERSON.name },
  organization: ORGANIZATION,
  organizations: [ORGANIZATION],
  userId: PERSON.id,
  support: null,
  csrfToken: CSRF,
  mustChangePassword: false,
  idleExpiresAt: '2026-12-17T10:30:00Z',
  absoluteExpiresAt: '2026-12-17T22:00:00Z',
};

const me = {
  user: { ...PERSON, groups: [{ id: 'g-1', name: 'Administrators' }] },
  organization: { id: ORGANIZATION.id, name: ORGANIZATION.name },
  roles: [
    {
      id: 'r-1',
      group: { id: 'g-1', name: 'Administrators' },
      role: 'administrator',
      scope: { kind: 'organization', id: null, name: ORGANIZATION.name },
      grantedBy: null,
      grantedAt: '2026-09-01T09:00:00Z',
    },
  ],
  areas: ['workspaces', 'catalog', 'monitor', 'governance', 'admin_portal'],
};

/** One recorded call, as the API keeps it: its purpose, tokens, cost and, for text recognition, pages. */
interface CallRecord {
  purpose: 'teach_extraction' | 'concept_expansion' | 'document_extraction' | 'document_ocr';
  inputTokens: number;
  outputTokens: number;
  costEur: number;
  pages: number | null;
}

const call = (purpose: CallRecord['purpose'], inputTokens: number, outputTokens: number, costEur: number, pages: number | null = null): CallRecord => ({
  purpose,
  inputTokens,
  outputTokens,
  costEur,
  pages,
});

/** The month's calls: teaching through the proposal bar, two expansions, one document read, and its scanned pages. */
const CALLS: CallRecord[] = [
  call('teach_extraction', 2_140, 380, 0.0041),
  call('teach_extraction', 1_960, 342, 0.0037),
  call('teach_extraction', 2_305, 415, 0.0044),
  call('teach_extraction', 2_010, 366, 0.0039),
  call('teach_extraction', 2_222, 401, 0.0043),
  call('concept_expansion', 3_480, 920, 0.0089),
  call('concept_expansion', 3_215, 874, 0.0083),
  call('document_extraction', 18_400, 2_960, 0.0412),
  call('document_ocr', 0, 0, 0.018, 12),
];

/** `GET /cost` for the month, summed from the records by purpose in the order the API sorts them. */
function costSummary(records: CallRecord[]) {
  const purposes = [...new Set(records.map((r) => r.purpose))].sort();
  const sum = (rs: CallRecord[], f: (r: CallRecord) => number) => rs.reduce((n, r) => n + f(r), 0);
  const byPurpose = purposes.map((purpose) => {
    const rs = records.filter((r) => r.purpose === purpose);
    const pages = rs.some((r) => r.pages !== null) ? sum(rs, (r) => r.pages ?? 0) : null;
    return { purpose, calls: rs.length, pages, costEur: Math.round(sum(rs, (r) => r.costEur) * 1e6) / 1e6 };
  });
  const tokens = sum(records, (r) => r.inputTokens + r.outputTokens);
  return {
    month: MONTH,
    measuredEur: 0,
    allocatedEur: 0,
    agentsRegistered: 0,
    agentsWithAccess: 0,
    reads: 0,
    byPlatform: [],
    llm: {
      calls: records.length,
      inputTokens: sum(records, (r) => r.inputTokens),
      outputTokens: sum(records, (r) => r.outputTokens),
      tokensUsed: tokens,
      tokenCap: TOKEN_CAP,
      ocrPagesUsed: sum(records, (r) => r.pages ?? 0),
      ocrPageCap: OCR_PAGE_CAP,
      costEur: Math.round(sum(records, (r) => r.costEur) * 1e6) / 1e6,
      byPurpose,
    },
  };
}

const ROUTES: Record<string, ReturnType<typeof json>> = {
  'GET /auth/session': json(session),
  'GET /me': json(me),
  'GET /cost': json(costSummary(CALLS)),
};

/** Answers the routes above; any other call of the API is refused as not found, so nothing else is invented. */
async function serve(route: Route): Promise<void> {
  const url = new URL(route.request().url());
  const path = url.pathname.replace(/^\/api\/v\d+/, '');
  const answer = ROUTES[`${route.request().method()} ${path}`];
  if (answer) return route.fulfill(answer);
  return route.fulfill({
    status: 404,
    contentType: 'application/problem+json',
    body: JSON.stringify({ type: 'urn:ontaix:problem:not_found', title: 'Not Found', status: 404, code: 'not_found', detail: `${path} is not served in this scene` }),
  });
}

for (const vp of VIEWPORTS) {
  test(`G-15-ready · ${vp.width}x${vp.height}`, async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: vp, timezoneId: 'UTC' });
    const page = await ctx.newPage();
    try {
      await page.clock.setFixedTime(NOW);
      await page.route(/\/api\/v\d+\//, serve);
      await page.goto('/monitor/cost?api=real');
      await page.waitForSelector('[data-page="G-15"][data-state="ready"]');
      await fontsReady(page);
      await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
      await animationsSettled(page);
      const picture = `G-15-ready-light-${vp.width}x${vp.height}.png`;
      await expect.soft(page).toHaveScreenshot(picture, { animations: 'disabled', caret: 'hide', maxDiffPixelRatio: TOLERANCE });
      await expectSceneText(page, picture);
    } finally {
      await ctx.close();
    }
  });
}
