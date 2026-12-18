/**
 * Every page of the frame of wave 0, on the real stack: the layout regions and what may float over
 * the work (US-001/C6), the keyboard alone and the visible focus (US-001/C8), and the wording of
 * every label, action and status (US-001/C12). The run creates its organization, its members, an
 * ontology and approved concepts through the product, then opens each page as the member whose
 * roles open it. The list of pages is checked against the panel of every area the members see, so
 * a page that joins the frame fails this suite until it is listed here.
 */
import { expect, test, type Browser, type Page } from '../../apps/studio/test-support/playwright';
import { approvedConcepts, createDomain, createOntology, createOrganization, superAdminPage, type Organization, type Role } from './organization';

/** Each page of the frame, opened by a member whose roles open it. */
const PAGES: { path: string; role: Role }[] = [
  { path: '/catalog/domain-products', role: 'administrator' },
  { path: '/catalog/concepts', role: 'administrator' },
  { path: '/catalog/relationships', role: 'administrator' },
  { path: '/monitor/cost', role: 'administrator' },
  { path: '/governance/overview', role: 'governor' },
  { path: '/governance/audit-log', role: 'governor' },
  { path: '/admin/organization', role: 'administrator' },
  { path: '/admin/policies', role: 'administrator' },
  { path: '/profile', role: 'administrator' },
];

/** Every page, the workspace of the run's organization included, which exists once the run made it. */
const pages = (): { path: string; role: Role }[] => [...PAGES, { path: `/workspaces/${org.workspaceId}`, role: 'administrator' }];

const ONTOLOGY = 'Purchasing';
/** The ontology's first domain product, and a second domain the run creates for it. */
const FIRST_DOMAIN = 'Supply';
const SECOND_DOMAIN = 'Logistics';
const CONCEPTS = [
  { label: 'Supplier', domain: FIRST_DOMAIN },
  { label: 'Purchase order', domain: FIRST_DOMAIN },
  { label: 'Shipment', domain: SECOND_DOMAIN },
];

let org: Organization;

test.beforeAll(async ({ browser }) => {
  org = await createOrganization(browser, await superAdminPage(browser), ['administrator', 'builder', 'governor']);
  const ontology = await createOntology(org, ONTOLOGY, 'The purchasing of the organization', FIRST_DOMAIN);
  const keys = { [FIRST_DOMAIN]: ontology.domainKey, [SECOND_DOMAIN]: await createDomain(org, SECOND_DOMAIN, '#5b7f95') };
  await approvedConcepts(org, ontology, CONCEPTS.map((c) => ({ label: c.label, domainKey: keys[c.domain] })));
});

test.afterAll(async ({ browser }: { browser: Browser }) => {
  await Promise.all(browser.contexts().map((c) => c.close()));
});

async function open(path: string, role: Role): Promise<Page> {
  const page = org.pages[role];
  await page.goto(path);
  await page.waitForFunction(() => document.documentElement.dataset.ontaixReady === 'ready');
  const section = page.locator('section[data-page]');
  await expect(section).toBeVisible();
  await expect(section).not.toHaveAttribute('data-state', 'loading');
  await page.mouse.move(0, 0);
  return page;
}

// proves: US-001/C6 US-001/C8 US-001/C12 [part]
test('the list of pages holds every page of the panels of the areas the members open', async () => {
  const listed = new Set(pages().map((p) => p.path));
  const found = new Set<string>();
  for (const role of ['administrator', 'governor'] as const) {
    const page = await open(PAGES.find((p) => p.role === role)!.path, role);
    const rail = await page.getByRole('navigation', { name: 'Areas' }).locator('a').evaluateAll((as) => as.map((a) => a.getAttribute('href') ?? ''));
    for (const area of rail) {
      if (area === '/') continue;
      await page.goto(area);
      await expect(page.locator('section[data-page]')).toBeVisible();
      const items = await page.locator('.panel-item').evaluateAll((as) => as.map((a) => a.getAttribute('href') ?? ''));
      for (const href of [area, ...items]) found.add(href);
    }
  }
  expect([...found].filter((p) => !listed.has(p))).toEqual([]);
});

// proves: US-001/C6 [part]
test('navigation is on the left, the work in the centre, one inspector on the right, and nothing floats over the work', async () => {
  for (const { path, role } of pages()) {
    const page = await open(path, role);
    const rail = await page.getByRole('navigation', { name: 'Areas' }).boundingBox();
    const main = await page.getByRole('main').boundingBox();
    expect(rail, path).not.toBeNull();
    expect(main, path).not.toBeNull();
    expect(rail!.x, path).toBe(0);
    expect(rail!.x + rail!.width, `${path}: the rail ends before the work starts`).toBeLessThanOrEqual(main!.x + 1);
    const panel = page.getByTestId('shell-panel');
    if (await panel.count()) {
      const box = (await panel.boundingBox())!;
      expect(box.x, `${path}: the panel follows the rail`).toBeGreaterThanOrEqual(rail!.x + rail!.width - 1);
      expect(box.x + box.width, `${path}: the panel ends before the work`).toBeLessThanOrEqual(main!.x + 1);
    }
    expect(await overWork(page), `${path}: what covers the work`).toEqual([]);
  }

  const page = await open('/catalog/domain-products', 'administrator');
  await page.locator('main table button.row-open').first().click();
  const inspector = page.getByTestId('shell-inspector');
  await expect(inspector).toBeVisible();
  const main = (await page.getByRole('main').boundingBox())!;
  const box = (await inspector.boundingBox())!;
  expect(box.x, 'the inspector starts where the work ends').toBeGreaterThanOrEqual(main.x + main.width - 1);
  expect(Math.round(box.x + box.width)).toBe(page.viewportSize()!.width);
  expect(await page.locator('[data-testid="shell-inspector"]').count(), 'one inspector').toBe(1);
  expect(await overWork(page), 'what covers the work with the inspector open').toEqual([]);

  await page.getByRole('button', { name: 'Account menu' }).click();
  const menu = page.getByRole('menu', { name: 'Account' });
  await expect(menu).toBeVisible();
  const covering = await overWork(page);
  expect(covering.filter((c) => !c.startsWith('menu')), 'what covers the work with a menu open').toEqual([]);
  await page.keyboard.press('Escape');
});

/**
 * The elements on top of the work area at a grid of points over its visible part that are not
 * inside the work area, each described by its role or tag and its class.
 */
function overWork(page: Page): Promise<string[]> {
  return page.evaluate(() => {
    const main = document.getElementById('main') as HTMLElement;
    const r = main.getBoundingClientRect();
    const left = Math.max(r.left, 0),
      top = Math.max(r.top, 0),
      right = Math.min(r.right, innerWidth),
      bottom = Math.min(r.bottom, innerHeight);
    const out = new Set<string>();
    for (let i = 0; i < 16; i++)
      for (let j = 0; j < 12; j++) {
        const x = left + ((right - left) * (i + 0.5)) / 16,
          y = top + ((bottom - top) * (j + 0.5)) / 12;
        const el = document.elementFromPoint(x, y);
        if (!el || main.contains(el)) continue;
        const holder = el.closest('[role]') ?? el;
        out.add(`${holder.getAttribute('role') ?? holder.tagName.toLowerCase()}.${(holder as HTMLElement).className}`);
      }
    return [...out];
  });
}

/** What the person sees of an element, focused or not. */
const LOOK = ['outlineStyle', 'outlineWidth', 'outlineColor', 'boxShadow', 'backgroundColor', 'borderTopColor', 'borderBottomColor', 'color', 'textDecorationLine'] as const;

interface Stop {
  key: string;
  desc: string;
  visible: boolean;
  focused: Record<string, string>;
}

// proves: US-001/C8 [part]
test('every page works with the keyboard alone and shows where the focus is', async () => {
  for (const { path, role } of pages()) {
    const page = await open(path, role);
    await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
    const stops: Stop[] = [];
    for (let n = 0; n < 200; n++) {
      await page.keyboard.press('Tab');
      const stop = await page.evaluate((look) => {
        const el = document.activeElement as HTMLElement | null;
        if (!el || el === document.body) return null;
        let key = el.getAttribute('data-e2e-stop');
        if (!key) {
          key = String(document.querySelectorAll('[data-e2e-stop]').length);
          el.setAttribute('data-e2e-stop', key);
        }
        const r = el.getBoundingClientRect();
        const cx = r.left + r.width / 2,
          cy = r.top + r.height / 2;
        const top = document.elementFromPoint(cx, cy);
        const visible = r.width > 0 && r.height > 0 && cx >= 0 && cy >= 0 && cx <= innerWidth && cy <= innerHeight && !!top && (el.contains(top) || top.contains(el));
        const cs = getComputedStyle(el);
        const focused = Object.fromEntries(look.map((p) => [p, cs[p as keyof CSSStyleDeclaration] as string]));
        const desc = `${el.tagName.toLowerCase()} "${(el.getAttribute('aria-label') ?? el.textContent ?? '').trim().slice(0, 40)}"`;
        return { key, desc, visible, focused };
      }, LOOK as unknown as string[]);
      if (!stop) {
        if (stops.length) break;
        continue;
      }
      if (stops.some((s) => s.key === stop.key)) break;
      stops.push(stop);
    }
    expect(stops.length, `${path}: Tab reaches the controls`).toBeGreaterThan(2);
    expect(stops.filter((s) => !s.visible).map((s) => s.desc), `${path}: focus lands on what cannot be seen`).toEqual([]);

    await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
    const unfocused = await page.evaluate(
      ({ keys, look }) =>
        keys.map((k) => {
          const cs = getComputedStyle(document.querySelector(`[data-e2e-stop="${k}"]`) as HTMLElement);
          return Object.fromEntries(look.map((p) => [p, cs[p as keyof CSSStyleDeclaration] as string]));
        }),
      { keys: stops.map((s) => s.key), look: LOOK as unknown as string[] },
    );
    const unmarked = stops.filter((s, i) => LOOK.every((p) => s.focused[p] === unfocused[i][p])).map((s) => s.desc);
    expect(unmarked, `${path}: focus that does not show`).toEqual([]);

    const missed = await page.evaluate(() => {
      const controls = document.querySelectorAll<HTMLElement>(
        'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), summary, [tabindex]:not([tabindex="-1"])',
      );
      return [...controls]
        .filter((el) => {
          const r = el.getBoundingClientRect();
          if (r.width === 0 || r.height === 0 || getComputedStyle(el).visibility === 'hidden') return false;
          const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
          return !!top && (el.contains(top) || top.contains(el)) && !el.hasAttribute('data-e2e-stop');
        })
        .map((el) => `${el.tagName.toLowerCase()} "${(el.getAttribute('aria-label') ?? el.textContent ?? '').trim().slice(0, 40)}"`);
    });
    expect(missed, `${path}: controls Tab never reaches`).toEqual([]);
  }

  const page = await open(PAGES[0].path, 'administrator');
  for (const { path } of pages().filter((p) => p.role === 'administrator' && p.path !== '/profile')) {
    const area = `/${path.split('/')[1]}/`;
    if (!new URL(page.url()).pathname.startsWith(area)) {
      await keyTo(page, (href) => !!href?.startsWith(area), `the rail link to ${area}`);
      await page.keyboard.press('Enter');
      await expect(page).toHaveURL(new RegExp(area));
    }
    if (!new URL(page.url()).pathname.endsWith(path)) {
      await keyTo(page, (href) => href === path, `the panel link to ${path}`);
      await page.keyboard.press('Enter');
    }
    await expect(page).toHaveURL(new RegExp(`${path}$`));
  }
  for (let n = 0; n < 100 && (await page.evaluate(() => document.activeElement?.getAttribute('aria-label'))) !== 'Account menu'; n++) await page.keyboard.press('Tab');
  await page.keyboard.press('Enter');
  await expect(page.getByRole('menu', { name: 'Account' })).toBeVisible();
  await expect(page.getByRole('menuitem', { name: 'Profile' })).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.locator('section[data-page="C-05"]')).toBeVisible();
  await page.keyboard.press('Control+k');
  await expect(page.getByRole('dialog', { name: 'Command menu' })).toBeVisible();
  await page.keyboard.type('cost');
  await page.keyboard.press('Enter');
  await expect(page.locator('section[data-page="G-15"]')).toBeVisible();
});

/** Presses Tab until the focused element's address matches, from wherever the focus is. */
async function keyTo(page: Page, match: (href: string | null) => boolean, what: string): Promise<void> {
  for (let n = 0; n < 150; n++) {
    if (match(await page.evaluate(() => document.activeElement?.getAttribute('href') ?? null))) return;
    await page.keyboard.press('Tab');
  }
  throw new Error(`Tab never reaches ${what}`);
}

/** The statuses of the fixed list (UX specification section 6). */
const STATUSES = new Set([
  'Draft', 'Proposed', 'Approved', 'In test', 'Live', 'Published', 'Deprecated', 'At risk', 'Blocked', 'Rejected', 'Retired', 'Paused', 'Synced',
  'Uncommitted', 'Excluded', 'Passed', 'Failed', 'Running', 'Waiting', 'Expired', 'Ready', 'Question', 'Conflict', 'Confirmed', 'Contradicted',
  'No data', 'Open', 'Resolved', 'Merged',
]);

/** Words that never appear in the product, and the words the market's word replaces (section 10.1 and 10.4). */
const NEVER: RegExp[] = [
  /\bdemo\b/i, /\bsample\b/i, /\btest data\b/i, /\blorem\b/i, /\bmagic\b/i, /\bAI-powered\b/i,
  /\battributes?\b/i, /\brelations?\b/i, /\brow scope\b/i, /\bstate of an element\b/i,
  /(?<!data )\bsources?\b/i, /\bplug\b/i, /\bkind\b/i,
  /\bdecisions?\b/i, /\bwould ask\b/i, /\brefuse\b/i,
  /\bcannot tell\b/i, /\bleft out\b/i, /\bstop switch\b/i, /\bteach(es|ing)?\b/i,
];

/** Words written with a capital inside a label: the product, the areas, the keys and formats. */
const PROPER = new Set(['Ontaix', 'Home', 'Inbox', 'Workspaces', 'Catalog', 'Apps', 'Monitor', 'Governance', 'Admin', 'Ctrl', 'Cmd', 'K', 'Word', 'Excel']);

/** The verbs an action starts with. A new action whose first word is not here is reviewed and its verb added. */
const VERBS = new Set([
  'Add', 'Apply', 'Approve', 'Back', 'Cancel', 'Change', 'Clear', 'Close', 'Copy', 'Create', 'Delete', 'Discard', 'Download', 'Edit', 'Empty', 'Export', 'Filter',
  'Fold', 'Go', 'Hide', 'Import', 'Move', 'Next', 'Open', 'Previous', 'Propose', 'Reject', 'Remove', 'Rename', 'Reset', 'Retry', 'Save',
  'Search', 'Select', 'Show', 'Sign', 'Skip', 'Sort', 'Switch', 'Try', 'Unfold', 'Undo', 'View', 'Resize',
]);

// proves: US-001/C12 [part]
test('a label is a noun, an action starts with a verb and has no article, a status comes from the fixed list, one word per thing', async () => {
  const data = new Set([org.name, ONTOLOGY, ...CONCEPTS.map((c) => c.label), 'E2E administrator', 'E2E governor', 'E2E builder']);
  const problems: string[] = [];
  for (const { path, role } of pages()) {
    const page = await open(path, role);
    const seen = await page.evaluate(() => {
      const shown = (el: Element) => {
        const r = el.getBoundingClientRect();
        return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== 'hidden';
      };
      /** The accessible name: aria-labelledby, aria-label, title, then the text. */
      const name = (el: Element) => {
        const by = el.getAttribute('aria-labelledby');
        const named = by ? by.split(' ').map((id) => document.getElementById(id)?.textContent ?? '').join(' ') : null;
        return (named || el.getAttribute('aria-label') || el.getAttribute('title') || (el as HTMLElement).innerText || '').replace(/\s+/g, ' ').trim();
      };
      const inData = (el: Element) => !!el.closest('td, [role="cell"], .property-value');
      const pick = (sel: string) => [...document.querySelectorAll(sel)].filter((el) => shown(el) && !inData(el));
      /** A filter chip or a switch names what it filters or sets: a label, not an action. */
      const isLabel = (el: Element) => !!el.closest('.filters') || ['switch', 'tab', 'radio', 'option'].includes(el.getAttribute('role') ?? '');
      return {
        actions: pick('button, [role="button"], a.btn').filter((el) => el.getAttribute('aria-haspopup') === null && !isLabel(el)).map(name),
        menus: pick('[aria-haspopup]').map(name),
        labels: [...pick('h1, h2, h3, th, [role="columnheader"], label, .panel-heading, .panel-item, .property-label'), ...pick('button, [role]').filter(isLabel)].map(name),
        statuses: [...document.querySelectorAll('.badge')].filter(shown).map(name),
        text: document.body.innerText,
      };
    });
    const isData = (s: string) => [...data].some((d) => s.includes(d));
    const sentenceCase = (s: string) => s.split(' ').slice(1).every((w) => !/^[A-Z]/.test(w) || /^[A-Z0-9]{2,}$/.test(w) || PROPER.has(w));
    for (const a of seen.actions.filter((s) => s && !isData(s))) {
      const first = a.split(' ')[0];
      if (/^(a|an|the)$/i.test(a.split(' ')[1] ?? '')) problems.push(`${path}: action with an article: "${a}"`);
      if (!VERBS.has(first) && first !== 'New') problems.push(`${path}: action that does not start with a verb: "${a}"`);
    }
    for (const l of seen.labels.filter((s) => s && !isData(s))) {
      if (VERBS.has(l.split(' ')[0]) && !/^(Sign|Search|Filter)/.test(l)) problems.push(`${path}: label that starts with a verb: "${l}"`);
    }
    for (const s of [...seen.actions, ...seen.menus, ...seen.labels].filter((x) => x && !isData(x))) {
      if (/[.!?:;,]$/.test(s)) problems.push(`${path}: end punctuation: "${s}"`);
      if (!sentenceCase(s)) problems.push(`${path}: not in sentence case: "${s}"`);
    }
    for (const s of seen.statuses) if (!STATUSES.has(s)) problems.push(`${path}: status outside the fixed list: "${s}"`);
    if (seen.text.includes('!')) problems.push(`${path}: exclamation mark`);
    for (const re of NEVER) {
      const m = seen.text.match(re);
      if (m) problems.push(`${path}: "${m[0]}"`);
    }
  }
  expect(problems).toEqual([]);
});
