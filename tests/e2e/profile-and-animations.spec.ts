/**
 * The profile keeps the password of v1 and holds no setting for motion and no language choice;
 * Animations is one switch of the organization, in the Admin portal, saved with Save changes by
 * an Administrator and refused to anyone else (US-007/C3). The run creates its organization and
 * members through the product; each password is generated for this run.
 */
import { randomBytes } from 'node:crypto';

import { expect, test, type Browser, type Page } from '../../apps/studio/test-support/playwright';
import { call, closeContexts, createOrganization, generated, GROUPS, signIn, superAdminPage } from './organization';

test.afterEach(({ browser }) => closeContexts(browser));

/** The status of a call from inside the signed-in page, with the session's CSRF token. */
function status(page: Page, method: string, path: string, body?: unknown): Promise<number> {
  return page.evaluate(
    async ({ method, path, body }) => {
      const session = await (await fetch('/api/v1/auth/session')).json();
      const res = await fetch(`/api/v1${path}`, {
        method,
        headers: { 'content-type': 'application/json', 'X-CSRF-Token': session.csrfToken },
        body: body === undefined ? undefined : JSON.stringify(body),
      });
      return res.status;
    },
    { method, path, body },
  );
}

/** Every key of a JSON value, at any depth. */
function keys(value: unknown): string[] {
  if (Array.isArray(value)) return value.flatMap(keys);
  if (value && typeof value === 'object') return Object.entries(value).flatMap(([k, v]) => [k, ...keys(v)]);
  return [];
}

async function ready(page: Page): Promise<void> {
  await page.waitForFunction(() => document.documentElement.dataset.ontaixReady === 'ready');
}

/** An account created by the operator, signed in with the password they chose. */
async function newPerson(browser: Browser, operator: Page, orgId: string, role: 'member' | 'builder'): Promise<{ page: Page; email: string; password: string }> {
  const groups = await call<{ id: string; name: string }[]>(operator, 'GET', `/admin/organizations/${orgId}/groups`);
  const group = groups.find((g) => g.name === GROUPS[role])!;
  const email = `e2e-profile-${randomBytes(4).toString('hex')}@org.test`;
  const first = generated();
  await call(operator, 'POST', `/admin/organizations/${orgId}/users`, { email, name: 'E2E profile', password: first, groupIds: [group.id] });
  const page = await (await browser.newContext()).newPage();
  await signIn(page, { email, password: first });
  const password = generated();
  await page.getByLabel('Current password').fill(first);
  await page.getByLabel('New password', { exact: true }).fill(password);
  await page.getByLabel('Confirm new password').fill(password);
  await page.getByRole('button', { name: 'Save password' }).click();
  await ready(page);
  return { page, email, password };
}

// proves: US-007/C1, US-007/C3, US-001/C11
test('a Member can change their password without gaining an area', async ({ browser }) => {
  const operator = await superAdminPage(browser);
  const org = await createOrganization(browser, operator, ['administrator']);
  const { page, email, password } = await newPerson(browser, operator, org.id, 'member');
  const noArea = page.locator('section[data-page="C-04"]');
  await expect(noArea).toHaveAttribute('data-state', 'no-permission');
  await page.getByRole('button', { name: 'Account menu' }).click();
  await page.getByRole('menuitem', { name: 'Profile' }).click();
  await expect(page).toHaveURL(/\/profile$/);
  await expect(page.locator('section[data-page="C-05"]')).toBeVisible();
  await expect(page.getByRole('navigation', { name: 'Areas' }).getByRole('link')).toHaveCount(0);
  await page.reload();
  await page.getByRole('button', { name: 'Change password' }).click();
  const next = generated();
  await page.getByLabel('Current password').fill(password);
  await page.getByLabel('New password', { exact: true }).fill(next);
  await page.getByLabel('Confirm new password').fill(next);
  await page.getByRole('button', { name: 'Save password' }).click();
  await expect(page.getByText('Password changed')).toBeVisible();
  await page.goto('/catalog/concepts');
  await expect(noArea).toHaveAttribute('data-state', 'no-permission');
  const again = await (await browser.newContext()).newPage();
  await signIn(again, { email, password: next });
  await expect(again.locator('section[data-page="C-04"]')).toHaveAttribute('data-state', 'no-permission');
});

// proves: US-007/C3
test('the profile keeps the password and has no motion or language setting; Animations is a switch of the organization', async ({ browser }) => {
  const operator = await superAdminPage(browser);
  const org = await createOrganization(browser, operator, ['administrator']);
  const person = await newPerson(browser, operator, org.id, 'builder');
  const page = person.page;

  const me = await call<unknown>(page, 'GET', '/v2/me');
  expect(keys(me).filter((k) => /lang|locale|motion|animation/i.test(k)), 'the person holds no language or motion').toEqual([]);

  await page.goto('/catalog/concepts');
  await ready(page);
  await page.getByRole('button', { name: 'Account menu' }).click();
  const menu = page.getByRole('menu', { name: 'Account' });
  await expect(menu.getByRole('menuitem')).toHaveText(['Profile', 'Sign out']);
  await menu.getByRole('menuitem', { name: 'Profile' }).click();
  const profile = page.locator('section[data-page="C-05"]');
  await expect(profile).toBeVisible();
  await expect(profile.getByRole('heading', { name: 'Password' })).toBeVisible();
  await expect(profile.getByRole('switch')).toHaveCount(0);
  await expect(profile.getByRole('combobox')).toHaveCount(0);
  await expect(profile.getByRole('radio')).toHaveCount(0);
  expect(await profile.innerText()).not.toMatch(/animation|motion|language|english|locale/i);

  await profile.getByRole('button', { name: 'Change password' }).click();
  const next = generated();
  await page.getByLabel('Current password').fill(person.password);
  await page.getByLabel('New password', { exact: true }).fill(next);
  await page.getByLabel('Confirm new password').fill(next);
  await page.getByRole('button', { name: 'Save password' }).click();
  await expect(page.getByText('Password changed')).toBeVisible();

  const again = await (await browser.newContext()).newPage();
  await signIn(again, { email: person.email, password: person.password });
  await expect(again.getByRole('button', { name: 'Sign in' })).toBeVisible();
  await expect(again.locator('section[data-page]')).toHaveCount(0);
  await signIn(again, { email: person.email, password: next });
  await ready(again);

  expect(await status(again, 'PATCH', '/settings', { animations: false }), 'a Builder may not change Animations').toBe(403);
  expect((await call<{ animations: boolean }>(again, 'GET', '/settings')).animations).toBe(true);

  const admin = org.pages.administrator;
  await admin.goto('/admin/organization');
  await ready(admin);
  const animations = admin.getByRole('switch', { name: 'Animations' });
  await expect(animations).toHaveAttribute('aria-checked', 'true');
  await animations.click();
  await expect(animations).toHaveAttribute('aria-checked', 'false');
  expect((await call<{ animations: boolean }>(admin, 'GET', '/settings')).animations, 'a switch waits for Save changes').toBe(true);
  await admin.getByRole('button', { name: 'Save changes' }).click();
  await expect(admin.getByRole('button', { name: 'Save changes' })).toBeDisabled();
  expect((await call<{ animations: boolean }>(admin, 'GET', '/settings')).animations).toBe(false);
  expect((await call<{ animations: boolean }>(again, 'GET', '/settings')).animations, 'the switch is the organization’s, for everyone').toBe(false);

  await admin.reload();
  await ready(admin);
  await expect(admin.getByRole('switch', { name: 'Animations' })).toHaveAttribute('aria-checked', 'false');
});
