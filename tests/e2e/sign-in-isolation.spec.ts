/**
 * Sign in and see only your own organization (ADR 0017). The super admin created by the global
 * setup signs in on the sign-in page and creates two organizations, each with an Administrator
 * whose password is generated for this run. Each member signs in on the sign-in page, chooses a
 * new password, finds the first workspace their organization received at once, and creates
 * ontologies in it; the Studio then shows only the ontologies of their own organization.
 */
import { expect, test, type Page } from '../../apps/studio/test-support/playwright';
import { call, closeContexts, createOntology, createOrganization, openModel, superAdminPage } from './organization';

test.afterEach(({ browser }) => closeContexts(browser));

const FIRST = ['Billing', 'Second line'];
const OTHER = 'Elsewhere';

async function ontologyNames(page: Page): Promise<string[]> {
  const scene = await call<{ companies: { name: string }[] }>(page, 'GET', '/scene');
  return scene.companies.map((c) => c.name).sort();
}

/** The names of the ontologies the Studio loaded for the Model. */
async function studioOntologies(page: Page): Promise<string[]> {
  return page.evaluate(() =>
    (window as unknown as { __ontaix: { store: { s: { companies: { name: string }[] } } } }).__ontaix.store.s.companies.map((c) => c.name).sort(),
  );
}

// proves: US-007/C1
test('a member signs in and sees only their own organization', async ({ browser }) => {
  const admin = await superAdminPage(browser);
  const first = await createOrganization(browser, admin, ['administrator']);
  const other = await createOrganization(browser, admin, ['administrator'], 'single');

  for (const name of FIRST) await createOntology(first, name, 'an ontology of the first organization');
  await createOntology(other, OTHER, 'the other organization');

  const otherPage = other.pages.administrator;
  const ontologies = await call<{ items: { item: { name: string } }[] }>(
    otherPage,
    'GET',
    `/v2/ontologies?filter[workspaceId]=${other.workspaceId}`,
  );
  expect(ontologies.items.map((o) => o.item.name)).toEqual([OTHER]);
  expect(await ontologyNames(otherPage)).toEqual([OTHER]);

  const firstPage = first.pages.administrator;
  await openModel(firstPage, 'Billing');
  const names = await ontologyNames(firstPage);
  expect(names).toEqual([...FIRST].sort());
  expect(names).not.toContain(OTHER);
  // The ontologies the Studio holds for the Model are those of the first organization only.
  expect(await studioOntologies(firstPage)).toEqual([...FIRST].sort());
  const otherWorkspace = await call<{ items: unknown[] }>(
    firstPage,
    'GET',
    `/v2/ontologies?filter[workspaceId]=${other.workspaceId}`,
  );
  expect(otherWorkspace.items).toEqual([]);

  await otherPage.reload();
  await otherPage.waitForFunction(() => document.documentElement.dataset.ontaixReady === 'ready');
  expect(await ontologyNames(otherPage)).toEqual([OTHER]);
});
