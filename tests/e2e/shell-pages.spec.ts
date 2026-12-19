/**
 * Every page of the frame of wave 0, on the real stack: the layout regions and what may float over
 * the work (US-001/C6), the keyboard alone and the visible focus (US-001/C8), and the wording of
 * every label, action and status (US-001/C12). The run creates its organization, its members, an
 * ontology and approved concepts through the product, then opens each page as the member whose
 * roles open it. The list of pages is checked against the panel of every area the members see, so
 * a page that joins the frame fails this suite until it is listed here.
 */
import { randomBytes } from 'node:crypto';

import { expect, test, type Browser, type Page } from '../../apps/studio/test-support/playwright';
import {
  approvedConcepts,
  call,
  createDomain,
  createOntology,
  createOrganization,
  generated,
  GROUPS,
  memberSignsIn,
  signIn,
  superAdminPage,
  type Organization,
  type Role,
} from './organization';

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

/**
 * Every page, the pages of the run's workspace and ontology included, which exist once the run
 * made them: the workspace (B-02), New ontology (B-09), the Model (B-10) and its Import page (B-08).
 * Then the pages that stand in for a page: Not found, and No access to an area the role may not open.
 */
const pages = (): { path: string; role: Role }[] => [
  ...PAGES,
  { path: `/workspaces/${org.workspaceId}`, role: 'administrator' },
  { path: `/workspaces/${org.workspaceId}/new/ontology`, role: 'administrator' },
  { path: `/workspaces/${org.workspaceId}/items/${ontologyId}/model`, role: 'administrator' },
  { path: `/workspaces/${org.workspaceId}/items/${ontologyId}/import`, role: 'administrator' },
  { path: '/catalog/no-such-page', role: 'administrator' },
  { path: '/admin/organization', role: 'governor' },
];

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
let ontologyId: string;

test.beforeAll(async ({ browser }) => {
  org = await createOrganization(browser, await superAdminPage(browser), ['administrator', 'builder', 'governor']);
  const ontology = await createOntology(org, ONTOLOGY, 'The purchasing of the organization', FIRST_DOMAIN);
  ontologyId = ontology.id;
  const keys = { [FIRST_DOMAIN]: ontology.domainKey, [SECOND_DOMAIN]: await createDomain(org, SECOND_DOMAIN, '#0e7490') };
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

// proves: US-001/C6
// proves: FR-WSP-25 [part]
test('navigation is on the left, the work in the centre, one inspector on the right, and nothing floats over the work', async () => {
  // The Model: the canvas is the work, its inspector the one on the right, and nothing but the
  // proposal bar lies over the canvas while no menu, card or box is open; a menu may.
  const model = await open(`/workspaces/${org.workspaceId}/items/${ontologyId}/model`, 'administrator');
  const modelMain = (await model.getByRole('main').boundingBox())!;
  await expect(model.getByTestId('shell-inspector')).toBeVisible();
  expect(await model.getByTestId('shell-inspector').count(), 'one inspector on the Model').toBe(1);
  const modelInspector = (await model.getByTestId('shell-inspector').boundingBox())!;
  expect(modelInspector.x, 'the inspector of the Model starts where the work ends').toBeGreaterThanOrEqual(modelMain.x + modelMain.width - 1);
  expect(Math.round(modelInspector.x + modelInspector.width)).toBe(model.viewportSize()!.width);
  expect(await overCanvas(model), 'what lies over the canvas').toEqual([]);
  await model.getByTestId('toolbar-domains').click();
  await expect(model.getByTestId('toolbar-domains-popover')).toBeVisible();
  expect((await overCanvas(model)).filter((c) => !c.startsWith('menu')), 'what lies over the canvas with a menu open').toEqual([]);
  await model.keyboard.press('Escape');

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

// proves: US-001/C8 [part]
test('the full-screen inspector keeps keyboard focus and closes back to its opener', async () => {
  const page = org.pages.administrator;
  const desktop = page.viewportSize()!;
  try {
    await page.setViewportSize({ width: 360, height: 780 });
    await open('/catalog/domain-products', 'administrator');
    const product = page.getByRole('button', { name: FIRST_DOMAIN, exact: true });
    await product.focus();
    await page.keyboard.press('Enter');
    const close = page.getByRole('button', { name: 'Close inspector' });
    await expect(close).toBeFocused();
    for (const key of ['Tab', 'Shift+Tab']) {
      await page.keyboard.press(key);
      await expect(close).toBeFocused();
    }
    await page.keyboard.press('Control+k');
    await expect(page.getByRole('dialog')).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(close).toBeFocused();
    await page.keyboard.press('Escape');
    await expect(product).toBeFocused();
    await expect(product).toHaveAttribute('aria-pressed', 'true');
    await page.keyboard.press('Enter');
    await close.click();
    await expect(product).toBeFocused();

    await open(`/workspaces/${org.workspaceId}/items/${ontologyId}/model`, 'administrator');
    const unfold = page.getByRole('button', { name: 'Unfold inspector' });
    await unfold.focus();
    await page.keyboard.press('Enter');
    await expect(close).toBeFocused();
    await page.keyboard.press('Tab');
    await expect(page.getByTestId('inspector-tab-details')).toBeFocused();
    await page.keyboard.press('ArrowRight');
    await expect(page.getByTestId('inspector-tab-changes')).toBeFocused();
    await expect(page.getByTestId('inspector-tab-changes')).toHaveAttribute('aria-selected', 'true');
    await page.keyboard.press('ArrowLeft');
    await expect(page.getByTestId('inspector-tab-details')).toBeFocused();
    await page.keyboard.press('Shift+Tab');
    await expect(close).toBeFocused();
    await page.keyboard.press('Shift+Tab');
    await expect(page.getByTestId('shell-inspector').locator(':focus')).toHaveCount(1);
    await page.keyboard.press('Tab');
    await expect(close).toBeFocused();
    const sheet = page.getByTestId('shell-inspector');
    await sheet.getByRole('button', { name: 'Add domain product' }).click();
    await sheet.getByRole('button', { name: 'Cancel' }).press('Enter');
    await page.keyboard.press('Tab');
    await expect(sheet.locator(':focus')).toHaveCount(1);
    await page.keyboard.press('Escape');
    await expect(unfold).toBeFocused();
  } finally {
    await page.setViewportSize(desktop);
  }
});

// proves: US-001/C8 [part]
test('a command dialog stays above the full-screen inspector after resizing', async () => {
  const page = await open('/catalog/domain-products', 'administrator');
  const desktop = page.viewportSize()!;
  try {
    await page.getByRole('button', { name: FIRST_DOMAIN, exact: true }).click();
    await expect(page.getByTestId('shell-inspector')).toBeVisible();
    await page.keyboard.press('Control+k');
    const input = page.getByTestId('command-input');
    await expect(input).toBeFocused();
    await page.setViewportSize({ width: 360, height: 780 });
    const close = page.getByRole('button', { name: 'Close inspector' });
    await expect(close).toBeVisible();
    await page.keyboard.press('Tab');
    await expect(input).toBeFocused();
    await page.keyboard.press('Escape');
    await expect(input).toHaveCount(0);
    await expect(close).toBeFocused();
  } finally {
    await page.setViewportSize(desktop);
  }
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

/**
 * The elements on top of the canvas of the Model at a grid of points over it, other than the
 * canvas and the proposal bar, each described by its role or tag and its class.
 */
function overCanvas(page: Page): Promise<string[]> {
  return page.evaluate(() => {
    const canvas = document.getElementById('brain') as HTMLCanvasElement;
    const r = canvas.getBoundingClientRect();
    const out = new Set<string>();
    for (let i = 0; i < 16; i++)
      for (let j = 0; j < 12; j++) {
        const el = document.elementFromPoint(r.left + (r.width * (i + 0.5)) / 16, r.top + (r.height * (j + 0.5)) / 12);
        if (!el || el === canvas || el.closest('form.bar')) continue;
        const holder = el.closest('[role]') ?? el;
        out.add(`${holder.getAttribute('role') ?? holder.tagName.toLowerCase()}.${(holder as HTMLElement).className}`);
      }
    return [...out];
  });
}

interface Stop {
  key: string;
  desc: string;
  visible: boolean;
  focused: string;
}

/**
 * Installs in the page what the person sees of the focus of a control, as one string to compare
 * focused and unfocused. An outline whose style is none or whose width is 0 is no outline, whatever
 * its width or colour. A field marked `data-focus-ring="none"` draws no ring of its own: its focus
 * is the ring of the nearest ancestor that draws an outline while the field holds the focus (the
 * pill of the proposal bar, by `:focus-within`), and that ancestor is the one read.
 */
async function installFocusLook(page: Page): Promise<void> {
  await page.evaluate(() => {
    const outlined = (cs: CSSStyleDeclaration) => cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0;
    const look = (el: Element) => {
      const cs = getComputedStyle(el);
      const outline = outlined(cs) ? `${cs.outlineStyle} ${cs.outlineWidth} ${cs.outlineColor}` : 'none';
      return [outline, cs.boxShadow, cs.backgroundColor, cs.borderTopColor, cs.borderBottomColor, cs.color, cs.textDecorationLine].join(' | ');
    };
    const ringOf = (el: Element) => {
      if (el.getAttribute('data-focus-ring') !== 'none') return el;
      for (let p = el.parentElement; p; p = p.parentElement) if (outlined(getComputedStyle(p))) return p;
      return el;
    };
    (window as unknown as { __focusLook: unknown }).__focusLook = { look, ringOf };
  });
}

type FocusLook = { __focusLook: { look: (el: Element) => string; ringOf: (el: Element) => Element } };

// proves: US-001/C8
test('every page works with the keyboard alone and shows where the focus is', async ({ browser }) => {
  for (const { path, role } of pages()) await keyboardAlone(await open(path, role), path);
  for (const { label, page } of await outsideTheFrame(browser)) await keyboardAlone(page, label);

  const page = await open(PAGES[0].path, 'administrator');
  // The pages the rail and the panels link to, reached with the keys alone.
  const linked = [...PAGES, { path: `/workspaces/${org.workspaceId}`, role: 'administrator' as Role }];
  for (const { path } of linked.filter((p) => p.role === 'administrator' && p.path !== '/profile')) {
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

/**
 * Tab from the top of the page reaches every control that can be seen, lands only on what can be
 * seen, and each control looks different while it holds the focus.
 */
async function keyboardAlone(page: Page, path: string): Promise<void> {
  // Tab starts from the top of the document, wherever a click or a focus left the starting point.
  await page.evaluate(() => {
    document.body.tabIndex = -1;
    document.body.focus();
    document.body.removeAttribute('tabindex');
  });
  await installFocusLook(page);
  const stops: Stop[] = [];
  for (let n = 0; n < 200; n++) {
    await page.keyboard.press('Tab');
    const stop = await page.evaluate(() => {
      const { look, ringOf } = (window as unknown as FocusLook).__focusLook;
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
      const ring = ringOf(el);
      ring.setAttribute('data-e2e-ring', `${ring.getAttribute('data-e2e-ring') ?? ''} ${key}`.trim());
      const focused = look(ring);
      const field = el as HTMLInputElement;
      const named = el.getAttribute('aria-label') ?? field.labels?.[0]?.textContent ?? el.textContent ?? '';
      const desc = `${el.tagName.toLowerCase()}${el.id ? `#${el.id}` : ''}${field.type && el.tagName === 'INPUT' ? `[${field.type}]` : ''} "${named.trim().slice(0, 40)}"`;
      return { key, desc, visible, focused };
    });
    if (!stop) {
      if (stops.length) break;
      continue;
    }
    if (stops.some((s) => s.key === stop.key)) break;
    stops.push(stop);
  }
  expect.soft(stops.length, `${path}: Tab reaches the controls`).toBeGreaterThan(2);
  expect.soft(stops.filter((s) => !s.visible).map((s) => s.desc), `${path}: focus lands on what cannot be seen`).toEqual([]);

  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
  const unfocused = await page.evaluate(
    (keys) => keys.map((k) => (window as unknown as FocusLook).__focusLook.look(document.querySelector(`[data-e2e-ring~="${k}"]`) as Element)),
    stops.map((s) => s.key),
  );
  const unmarked = stops.filter((s, i) => s.focused === unfocused[i]).map((s) => s.desc);
  expect.soft(unmarked, `${path}: focus that does not show`).toEqual([]);

  const missed = await page.evaluate(() => {
    const controls = document.querySelectorAll<HTMLElement>(
      'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), summary, [tabindex]:not([tabindex="-1"])',
    );
    return [...controls]
      .filter((el) => {
        const r = el.getBoundingClientRect();
        if (r.width === 0 || r.height === 0 || getComputedStyle(el).visibility === 'hidden') return false;
        const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
        // Tab enters a group of radio buttons, and a list of tabs, once; the arrow keys move inside it.
        const radio = el instanceof HTMLInputElement && el.type === 'radio' && !!el.name;
        const tabs = el.getAttribute('role') === 'tab' ? el.closest('[role="tablist"]') : null;
        const groupReached =
          (radio && !!document.querySelector(`input[type="radio"][name="${(el as HTMLInputElement).name}"][data-e2e-stop]`)) ||
          (!!tabs && !!tabs.querySelector('[role="tab"][data-e2e-stop]'));
        return !!top && (el.contains(top) || top.contains(el)) && !el.hasAttribute('data-e2e-stop') && !groupReached;
      })
      .map((el) => `${el.tagName.toLowerCase()} "${(el.getAttribute('aria-label') ?? el.textContent ?? '').trim().slice(0, 40)}"`);
  });
  expect.soft(missed, `${path}: controls Tab never reaches`).toEqual([]);
}

/**
 * The pages a person sees outside the frame, each opened the way a person reaches it: Sign in
 * (C-01) signed out; Choose a new password (C-03) at a first sign-in; No area (C-04) for a Member,
 * whose roles open no area in wave 0; and the two pages of the operator's portal (O-01).
 */
async function outsideTheFrame(browser: Browser): Promise<{ label: string; page: Page }[]> {
  const out: { label: string; page: Page }[] = [];
  const signedOut = await (await browser.newContext()).newPage();
  await signedOut.goto('/');
  await expect(signedOut.getByRole('button', { name: 'Sign in' })).toBeVisible();
  out.push({ label: 'Sign in (C-01)', page: signedOut });

  const operator = await superAdminPage(browser);
  const groups = await call<{ id: string; name: string }[]>(operator, 'GET', `/admin/organizations/${org.id}/groups`);
  const members = groups.find((g) => g.name === GROUPS.member);
  if (!members) throw new Error(`no group ${GROUPS.member}`);
  const newMember = async (): Promise<{ email: string; password: string }> => {
    const account = { email: `e2e-member-${randomBytes(4).toString('hex')}@org.test`, password: generated() };
    await call(operator, 'POST', `/admin/organizations/${org.id}/users`, { ...account, name: 'E2E member', groupIds: [members.id] });
    return account;
  };
  const first = await (await browser.newContext()).newPage();
  await signIn(first, await newMember());
  await expect(first.getByText('Choose a new password')).toBeVisible();
  out.push({ label: 'Choose a new password (C-03)', page: first });

  const member = await memberSignsIn(browser, await newMember());
  await expect(member.locator('section[data-page="C-04"]')).toHaveAttribute('data-state', 'no-permission');
  out.push({ label: 'No area (C-04)', page: member });

  // The operator's portal: its header, its rail of Organizations and Audit log, and the users of an
  // organization with Add user, each a page of its own (decisions 95 and 96).
  const rail = (page: Page, name: string) => page.getByTestId('operator-rail').getByRole('link', { name, exact: true });
  const portal = async (path: string): Promise<Page> => {
    const page = await (await browser.newContext({ storageState: await operator.context().storageState() })).newPage();
    await page.goto(path);
    await expect(page.getByTestId('shell-header').getByText("Operator's portal", { exact: true })).toBeVisible();
    return page;
  };
  await expect(rail(operator, 'Organizations')).toHaveAttribute('aria-current', 'page');
  out.push({ label: 'Organizations (O-01)', page: operator });

  const audit = await portal('/operator/organizations');
  await rail(audit, 'Audit log').click();
  await expect(audit).toHaveURL(/\/operator\/audit-log$/);
  await expect(rail(audit, 'Audit log')).toHaveAttribute('aria-current', 'page');
  await expect(audit.locator('section[data-page="O-01"]')).toHaveAttribute('data-state', /^(ready|empty)$/);
  out.push({ label: 'Platform audit log (O-01)', page: audit });

  const users = await portal(`/operator/organizations/${org.id}/users`);
  await expect(rail(users, 'Organizations')).toHaveAttribute('aria-current', 'page');
  await expect(users.locator('section[data-page="O-01"]')).toHaveAttribute('data-state', 'ready');
  out.push({ label: 'Users of an organization (O-01)', page: users });

  const addUser = await portal(`/operator/organizations/${org.id}/users`);
  await expect(addUser.locator('section[data-page="O-01"]')).toHaveAttribute('data-state', 'ready');
  await addUser.locator('[data-act="addUser"]').click();
  await expect(addUser).toHaveURL(new RegExp(`/operator/organizations/${org.id}/users/new$`));
  await expect(addUser.locator('#auName')).toBeVisible();
  await expect(rail(addUser, 'Organizations')).toHaveAttribute('aria-current', 'page');
  out.push({ label: 'Add user (O-01)', page: addUser });
  for (const { page } of out) await page.mouse.move(0, 0);
  return out;
}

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
  'Search', 'Select', 'Show', 'Sign', 'Skip', 'Sort', 'Switch', 'Try', 'Unfold', 'Undo', 'View', 'Resize', 'Choose', 'Speak', 'Arrange',
]);

/**
 * Whole labels the UI contract gives that are names spelt like a verb: the page Import
 * (`model.import.title`, B-08), the start Empty of a new ontology (`workspaces.start.empty`, B-09)
 * and the page Add user of the operator's portal (`platform.users.addUser`, O-01, its title by
 * section 12.5 of the UI contract).
 */
const NAMES_SPELT_AS_VERBS = new Set(['Import', 'Empty', 'Add user']);

// proves: US-001/C12
// proves: NFR-UXA-01 [part]
test('a label is a noun, an action starts with a verb and has no article, a status comes from the fixed list, one word per thing', async ({ browser }) => {
  const problems: string[] = [];
  for (const { path, role } of pages()) problems.push(...(await wordingOf(await open(path, role), path)));
  for (const { label, page } of await outsideTheFrame(browser)) problems.push(...(await wordingOf(page, label)));
  expect(problems).toEqual([]);
});

/** What breaks the wording rules on the page as it stands, each line naming the page. */
async function wordingOf(page: Page, path: string): Promise<string[]> {
  const data = new Set([org.name, ONTOLOGY, ...CONCEPTS.map((c) => c.label), 'E2E administrator', 'E2E governor', 'E2E builder', 'E2E member']);
  const problems: string[] = [];
  const seen = await page.evaluate(() => {
    const shown = (el: Element) => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== 'hidden';
    };
    /**
     * The accessible name, in the order a browser computes it: aria-labelledby, aria-label, the
     * text, then the title, which is a description when there is text. Two marks the UI contract
     * puts beside a label are not part of it: `Required` after the label of a field (section 4.10)
     * and the value of a toolbar menu after its label (`Domains` then `All`).
     */
    const name = (el: Element) => {
      const by = el.getAttribute('aria-labelledby');
      const named = by ? by.split(' ').map((id) => document.getElementById(id)?.textContent ?? '').join(' ') : null;
      let text = (el as HTMLElement).innerText || '';
      for (const mark of el.querySelectorAll<HTMLElement>('.req, .tb-value')) text = text.replace(mark.innerText, '');
      return (named || el.getAttribute('aria-label') || text.trim() || el.getAttribute('title') || '').replace(/\s+/g, ' ').trim();
    };
    const inData = (el: Element) => !!el.closest('td, [role="cell"], .property-value');
    const pick = (sel: string) => [...document.querySelectorAll(sel)].filter((el) => shown(el) && !inData(el));
    /**
     * A filter chip or a switch names what it filters or sets, and an entry of a navigation, which
     * names the page it opens, names where it goes: a label, not an action.
     */
    const isLabel = (el: Element) =>
      !!el.closest('.filters') ||
      (!!el.closest('nav') && (el.hasAttribute('data-page') || el.hasAttribute('aria-current'))) ||
      ['switch', 'tab', 'radio', 'option'].includes(el.getAttribute('role') ?? '');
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
  for (const l of seen.labels.filter((s) => s && !isData(s) && !NAMES_SPELT_AS_VERBS.has(s))) {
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
  return problems;
}
