/**
 * A new organization is empty (US-001/C7): created by the operator through the product, it holds
 * no ontology, no concept, no relationship and no figure, every page of the frame shows its empty
 * state, and the Studio loads no module of the showcase, whose demo animation is not part of the
 * product.
 */
import { expect, test, type Page } from '../../apps/studio/test-support/playwright';
import { call, closeContexts, createOrganization, superAdminPage } from './organization';

test.afterEach(({ browser }) => closeContexts(browser));

async function open(page: Page, path: string): Promise<ReturnType<Page['locator']>> {
  await page.goto(path);
  await page.waitForFunction(() => document.documentElement.dataset.ontaixReady === 'ready');
  const section = page.locator('section[data-page]');
  await expect(section).toBeVisible();
  await expect(section).not.toHaveAttribute('data-state', 'loading');
  return section;
}

/** The modules the page loaded from the showcase. */
function showcaseModules(page: Page): Promise<string[]> {
  return page.evaluate(() => performance.getEntriesByType('resource').map((e) => e.name).filter((n) => /\/showcase\//.test(n)));
}

// proves: US-001/C7
test('a new organization holds no ontology, no concept and no figure, and no demo animation runs', async ({ browser }) => {
  const org = await createOrganization(browser, await superAdminPage(browser), ['administrator', 'governor']);
  const admin = org.pages.administrator;
  const governor = org.pages.governor;

  const ontologies = await call<{ items: unknown[] }>(admin, 'GET', `/v2/ontologies?filter[workspaceId]=${org.workspaceId}`);
  expect(ontologies.items).toEqual([]);
  const scene = await call<{ companies: unknown[]; nodes?: unknown[]; links?: unknown[] }>(admin, 'GET', '/scene');
  expect(scene.companies).toEqual([]);
  expect(scene.nodes ?? []).toEqual([]);
  expect(scene.links ?? []).toEqual([]);

  await admin.goto('/');
  await admin.waitForFunction(() => document.documentElement.dataset.ontaixReady === 'ready');
  await expect(admin.locator('#companySel option')).toHaveCount(0);
  expect(await showcaseModules(admin)).toEqual([]);

  for (const path of ['/catalog/concepts', '/catalog/relationships', '/monitor/cost']) {
    const section = await open(admin, path);
    await expect(section, path).toHaveAttribute('data-state', 'empty');
    expect(await showcaseModules(admin), path).toEqual([]);
  }

  const overview = await open(governor, '/governance/overview');
  const figures = await overview.locator('[data-testid^="figure-"] b').allInnerTexts();
  expect(figures).toEqual(['0', '0', '0', '0']);
  expect(await showcaseModules(governor)).toEqual([]);
});
