/** The Changes list and bulk confirmation must cover more than one page of proposals. */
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
