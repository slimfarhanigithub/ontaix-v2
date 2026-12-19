/** Bulk decisions must cover the complete list the person reviewed, even across sessions. */
import { expect, test } from '../../apps/studio/test-support/playwright';
import { call, closeContexts, createOntology, createOrganization, openModel, superAdminPage } from './organization';

test.afterEach(({ browser }) => closeContexts(browser));

// proves: US-022/C1
test('a single decision keeps every remaining card in Changes and in the Reject all confirmation', async ({ browser }) => {
  const org = await createOrganization(browser, await superAdminPage(browser), ['administrator', 'builder', 'governor']);
  const ontology = await createOntology(org, 'Equipment', 'Maintenance equipment', 'Assets');
  const drafts = Array.from({ length: 42 }, (_, index) => ({
    type: 'concept', companyId: ontology.id, parentId: ontology.id,
    label: `Station ${index + 1}`, domainKey: ontology.domainKey, action: 'has',
  }));
  await call(org.pages.builder, 'POST', '/proposals/batch', { drafts });
  const page = org.pages.governor;
  await openModel(page, ontology.name);
  const cards = page.getByTestId('proposal-card');
  await expect(cards).toHaveCount(drafts.length);
  const partial = page.waitForResponse((response) =>
    new URL(response.url()).pathname.endsWith('/proposals') && response.request().method() === 'GET',
  );
  await cards.first().getByRole('button', { name: 'Reject', exact: true }).click();
  const result = await (await partial).json();
  expect(result.total).toBe(41);
  expect(result.items.length).toBeLessThan(result.total);
  await expect(cards).toHaveCount(41);
  const reject = page.getByRole('button', { name: 'Reject all', exact: true });
  await reject.click();
  const dialog = page.getByRole('dialog');
  await expect(dialog.getByText('Reject 41 proposals?', { exact: true })).toBeVisible();
  await dialog.getByRole('button', { name: 'Reject all' }).click();
  await expect(page.getByTestId('changes-empty')).toBeVisible();
  const remaining = await call<{ total: number }>(page, 'GET', '/proposals');
  expect(remaining.total).toBe(0);
});

for (const operation of ['approve-all', 'reject-all'] as const) {
  // proves: US-022/C1
  test(`${operation} stops when another person adds a proposal after the click`, async ({ browser }) => {
    const org = await createOrganization(browser, await superAdminPage(browser), ['administrator', 'builder', 'governor']);
    const ontology = await createOntology(org, 'Equipment', 'Maintenance equipment', 'Assets');
    const propose = (label: string) => call<{ id: string }>(org.pages.builder, 'POST', '/proposals', {
      type: 'concept', companyId: ontology.id, parentId: ontology.id,
      label, domainKey: ontology.domainKey, action: 'has',
    });
    const first = await propose('Pump');
    const page = org.pages.governor;
    await openModel(page, ontology.name);
    const cards = page.getByTestId('proposal-card');
    await expect(cards).toHaveCount(1);

    // Keep the real request in flight until the other session has committed its proposal.
    const path = '/api/v1/proposals/' + operation;
    await page.route('**' + path, async (route) => {
      await propose('Valve');
      await route.continue();
    }, { times: 1 });
    const submit = async (count: number) => {
      const result = page.waitForResponse((response) =>
        new URL(response.url()).pathname === path && response.request().method() === 'POST',
      );
      if (operation === 'approve-all') {
        await page.getByRole('button', { name: 'Approve all', exact: true }).click();
      } else {
        await page.getByRole('button', { name: 'Reject all', exact: true }).click();
        const dialog = page.getByRole('dialog');
        await expect(dialog.getByText(count === 1 ? 'Reject 1 proposal?' : 'Reject 2 proposals?', { exact: true })).toBeVisible();
        await dialog.getByRole('button', { name: 'Reject all' }).click();
      }
      return result;
    };

    const announcements = page.locator('#toasts2');
    await expect(page.getByTestId('proposal-bar-history')).toBeHidden();
    await expect(announcements).toHaveAttribute('aria-live', 'polite');
    const stale = await submit(1);
    expect(stale.status()).toBe(409);
    expect((await stale.json()).code).toBe('proposal_queue_changed');
    expect(stale.request().postDataJSON()).toEqual({
      reviewed: [{ id: first.id, revision: 0, state: 'pending', canDecide: true, ready: true }],
    });
    await expect(announcements.getByText('Refused The list has changed. Review the changes again.', { exact: true })).toBeVisible();
    await expect(cards).toHaveCount(2);
    expect((await call<{ total: number }>(page, 'GET', '/proposals')).total).toBe(2);

    const retry = await submit(2);
    expect(retry.status()).toBe(200);
    expect((await retry.json())[operation === 'approve-all' ? 'approved' : 'rejected']).toBe(2);
    await expect(page.getByTestId('changes-empty')).toBeVisible();
    expect((await call<{ total: number }>(page, 'GET', '/proposals')).total).toBe(0);
  });
}
