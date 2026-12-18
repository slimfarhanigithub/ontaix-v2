/**
 * Builds what a spec needs through the product, as a client does (D-153): the super admin made
 * by the global setup signs in, creates an organization and one account per role in it, and
 * each member signs in and chooses a new password. Every password is generated for this run.
 * The organization's first workspace comes with it; ontologies and concepts are created through
 * the API by the members who may create them, and every concept is approved by a Governor.
 */
import { randomBytes } from 'node:crypto';

import { expect, type Browser, type Page } from '../../apps/studio/test-support/playwright';

export const SUPER_ADMIN = {
  email: process.env.E2E_SUPER_ADMIN_EMAIL || '',
  password: process.env.E2E_SUPER_ADMIN_PASSWORD || '',
};

/** The starter groups an organization is created with, by the role each holds. */
export const GROUPS = {
  administrator: 'Administrators',
  governor: 'Governors',
  builder: 'Builders',
  member: 'Members',
} as const;
export type Role = keyof typeof GROUPS;

export interface Account {
  email: string;
  password: string;
}

export interface Organization {
  id: string;
  name: string;
  workspaceId: string;
  /** A signed-in page of each member, ready on the Studio. */
  pages: Record<Role, Page>;
}

export interface Ontology {
  id: string;
  name: string;
  /** The key of the domain of the ontology's first domain product, as the API lists it. */
  domainKey: string;
}

export function generated(): string {
  return randomBytes(18).toString('base64url');
}

export async function signIn(page: Page, account: Account): Promise<void> {
  await page.goto('/');
  await expect(page.getByRole('button', { name: 'Sign in' })).toBeVisible();
  await page.getByLabel('Email').fill(account.email);
  await page.getByLabel('Password', { exact: true }).fill(account.password);
  await page.getByRole('button', { name: 'Sign in' }).click();
}

/**
 * A JSON call from inside the signed-in page, with the session's CSRF token on writes. A path
 * under `/v2/` goes to the V2 groups, any other to the carried v1 surface; a V2 write carries a
 * fresh `Idempotency-Key`.
 */
export async function call<T>(page: Page, method: string, path: string, body?: unknown): Promise<T> {
  return page.evaluate(
    async ({ method, path, body }) => {
      const session = await (await fetch('/api/v1/auth/session')).json();
      const res = await fetch(path.startsWith('/v2/') ? `/api${path}` : `/api/v1${path}`, {
        method,
        headers: {
          'content-type': 'application/json',
          'X-CSRF-Token': session.csrfToken,
          ...(path.startsWith('/v2/') && method !== 'GET' ? { 'Idempotency-Key': crypto.randomUUID() } : {}),
        },
        body: body === undefined ? undefined : JSON.stringify(body),
      });
      const text = await res.text();
      if (!res.ok) throw new Error(`${method} ${path} answered ${res.status}: ${text}`);
      return (text ? JSON.parse(text) : undefined) as T;
    },
    { method, path, body },
  );
}

/** Signs a new member in, chooses a new password and waits for the Studio. */
export async function memberSignsIn(browser: Browser, account: Account): Promise<Page> {
  const page = await (await browser.newContext()).newPage();
  await signIn(page, account);
  await expect(page.getByText('Choose a new password')).toBeVisible();
  const chosen = generated();
  await page.getByLabel('Current password').fill(account.password);
  await page.getByLabel('New password', { exact: true }).fill(chosen);
  await page.getByLabel('Confirm new password').fill(chosen);
  await page.getByRole('button', { name: 'Save password' }).click();
  await page.waitForFunction(() => document.documentElement.dataset.ontaixReady === 'ready');
  return page;
}

/**
 * Closes every context a test opened. The browser is shared by all the tests of a run, so a page
 * left open keeps its Studio running (canvas, polling) and slows every test after it; each spec
 * calls this after each test.
 */
export async function closeContexts(browser: Browser): Promise<void> {
  await Promise.all(browser.contexts().map((c) => c.close()));
}

/**
 * The super admin, signed in on the operator's portal: the shell's header names the place, and
 * the portal opens on its Organizations page at its own address.
 */
export async function superAdminPage(browser: Browser): Promise<Page> {
  expect(SUPER_ADMIN.email, 'the global setup creates the super admin').not.toBe('');
  const page = await (await browser.newContext()).newPage();
  await signIn(page, SUPER_ADMIN);
  await expect(page.getByTestId('shell-header').getByText("Operator's portal", { exact: true })).toBeVisible();
  await expect(page).toHaveURL(/\/operator\/organizations$/);
  await expect(page.locator('section[data-page="O-01"]')).not.toHaveAttribute('data-state', 'loading');
  return page;
}

/** A new organization with one signed-in member per role. */
export async function createOrganization(
  browser: Browser,
  admin: Page,
  roles: readonly Role[],
  companyMode: 'single' | 'multiple' = 'multiple',
): Promise<Organization> {
  const name = `E2E ${randomBytes(3).toString('hex')}`;
  const org = await call<{ id: string }>(admin, 'POST', '/admin/organizations', { name, companyMode });
  const groups = await call<{ id: string; name: string }[]>(admin, 'GET', `/admin/organizations/${org.id}/groups`);
  const pages = {} as Record<Role, Page>;
  for (const role of roles) {
    const group = groups.find((g) => g.name === GROUPS[role]);
    if (!group) throw new Error(`no group ${GROUPS[role]}`);
    const account = { email: `e2e-${role}-${randomBytes(4).toString('hex')}@org.test`, password: generated() };
    await call(admin, 'POST', `/admin/organizations/${org.id}/users`, {
      email: account.email,
      name: `E2E ${role}`,
      password: account.password,
      groupIds: [group.id],
    });
    pages[role] = await memberSignsIn(browser, account);
  }
  const first = roles[0];
  const workspaces = await call<{ items: { id: string }[] }>(pages[first], 'GET', '/v2/workspaces');
  expect(workspaces.items, 'an organization receives its first workspace at once').toHaveLength(1);
  return { id: org.id, name, workspaceId: workspaces.items[0].id, pages };
}

/**
 * A new ontology of the organization's first workspace, created by its Administrator with its
 * first domain product, which is a new domain of the organization.
 */
export async function createOntology(
  org: Organization,
  name: string,
  description: string,
  firstDomainProduct: string,
): Promise<Ontology> {
  const created = await call<{ ontology: { item: { id: string; name: string } } }>(
    org.pages.administrator,
    'POST',
    `/v2/workspaces/${org.workspaceId}/ontologies`,
    { name, description, firstDomainProduct: { name: firstDomainProduct }, start: { kind: 'empty' } },
  );
  return {
    id: created.ontology.item.id,
    name: created.ontology.item.name,
    domainKey: await domainKey(org.pages.administrator, firstDomainProduct),
  };
}

/**
 * A new domain of the organization: the Builder proposes it (`create_domain`) and the Governor
 * approves it. Returns the key the API gave it.
 */
export async function createDomain(org: Organization, name: string, color: string): Promise<string> {
  const proposal = await call<{ id: string }>(org.pages.builder, 'POST', '/domains', { name, color });
  await call(org.pages.governor, 'POST', `/proposals/${proposal.id}/approve`);
  return domainKey(org.pages.builder, name);
}

/** The key of the organization's domain with this name, as the API lists it. */
async function domainKey(page: Page, name: string): Promise<string> {
  const domains = await call<{ key: string; name: string }[]>(page, 'GET', '/domains');
  const found = domains.find((d) => d.name === name);
  if (!found) throw new Error(`no domain ${name} among ${domains.map((d) => d.name).join(', ')}`);
  return found.key;
}

/** Top-level concepts proposed by the Builder and approved by the Governor. */
export async function approvedConcepts(
  org: Organization,
  ontology: Ontology,
  concepts: readonly { label: string; domainKey: string }[],
): Promise<void> {
  for (const c of concepts) {
    const proposal = await call<{ id: string }>(org.pages.builder, 'POST', '/concepts', {
      type: 'concept',
      companyId: ontology.id,
      parentId: ontology.id,
      label: c.label,
      domainKey: c.domainKey,
      action: 'has',
    });
    await call(org.pages.governor, 'POST', `/proposals/${proposal.id}/approve`);
  }
}

/**
 * Opens the Studio the way a person does: `/` opens Workspaces on the organization's workspace,
 * and the name of the ontology in its table opens its Model, the page of the canvas, with the
 * Changes tab of its inspector open.
 */
export async function openModel(page: Page, ontology: string): Promise<void> {
  await page.goto('/?seed=7');
  await page.waitForFunction(() => document.documentElement.dataset.ontaixReady !== undefined);
  expect(await page.evaluate(() => document.documentElement.dataset.ontaixReady)).toBe('ready');
  await page.locator('[data-testid="workspace-items"] a.row-open', { hasText: ontology }).click();
  await expect(page.locator('[data-page="B-10"]')).toHaveAttribute('data-state', 'ready');
  await openChanges(page);
}

/** Opens the Changes tab of the inspector of the Model, where the proposals wait. */
export async function openChanges(page: Page): Promise<void> {
  await page.getByTestId('inspector-tab-changes').click();
}

/**
 * Chooses a file on the Import page of the Model, opened from Import in its header, and imports it
 * read the way it was detected; the Model opens again with Changes, and the file is read there.
 */
export async function importThroughPage(page: Page, file: string): Promise<void> {
  await page.locator('[data-page="B-10"] .ph-actions').getByRole('button', { name: 'Import' }).click();
  await expect(page.locator('[data-page="B-08"]')).toHaveAttribute('data-state', 'ready');
  await page.setInputFiles('#importFile', file);
  await expect(page.locator('#importConfirm')).toBeEnabled();
  await page.locator('#importConfirm').click();
  await expect(page.locator('[data-page="B-10"]')).toHaveAttribute('data-state', 'ready');
  await openChanges(page);
}
