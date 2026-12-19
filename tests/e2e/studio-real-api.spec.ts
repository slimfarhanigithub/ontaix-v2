/**
 * The Studio against the real API on the local stack. The run creates what it needs through the
 * product: an organization with an Administrator, a Builder and a Governor, two ontologies in
 * its first workspace and approved concepts in one of them. Both ontologies render with the
 * concept counts the API reports on the Model of the first, a Builder teaches one concept, a Governor approves it in Changes, and
 * the cell turns green while its domain product's revision goes up. A Builder then draws one
 * relation between two approved cells through the link dialog and a Governor approves it.
 */
import { mkdirSync } from 'node:fs';
import { GREEN } from '../../apps/studio/src/canvas/constants';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import { expect, test, type Page } from '../../apps/studio/test-support/playwright';
import { approvedConcepts, call, closeContexts, createOntology, createOrganization, openModel, superAdminPage } from './organization';

test.afterEach(({ browser }) => closeContexts(browser));

const here = dirname(fileURLToPath(import.meta.url));
const OUTPUT_DIR = resolve(here, 'output');

/** Names an existing concept and one new one. */
const SENTENCE = 'Invoice has due date';
const TAUGHT = 'Due date';
/** The taught cell and the cell it divided off, joined by an action they do not hold yet. */
const RELATION = { a: TAUGHT, b: 'Invoice', action: 'is printed on' };

interface ApiCompany {
  id: string;
  name: string;
  counts: { concepts: number };
}

/** Concept cells per company name, read from the store the test hooks expose. */
function conceptCounts(page: Page): Promise<Record<string, number>> {
  return page.evaluate(() => {
    const { store } = (window as unknown as { __ontaix: { store: { s: { nodes: { kind: string; company: { name: string } | null }[] } } } }).__ontaix;
    const counts: Record<string, number> = {};
    for (const n of store.s.nodes) {
      if (n.kind !== 'concept' || !n.company) continue;
      counts[n.company.name] = (counts[n.company.name] || 0) + 1;
    }
    return counts;
  });
}


// proves: US-025/C1
// proves: US-025/C7 [part]
test('Studio shows the ontologies from the real API, a taught concept and a drawn relation are approved', async ({ browser }) => {
  const org = await createOrganization(browser, await superAdminPage(browser), ['administrator', 'builder', 'governor']);
  const home = await createOntology(org, 'Billing', 'invoices and payments', 'Finance');
  const second = await createOntology(org, 'Second line', 'a second line of business', 'Production');
  await approvedConcepts(org, home, [{ label: 'Invoice', domainKey: home.domainKey }]);
  await approvedConcepts(org, second, [{ label: 'Valve', domainKey: second.domainKey }]);
  const scene = await call<{ companies: ApiCompany[] }>(org.pages.governor, 'GET', '/scene');
  const companies = scene.companies;
  const expected = Object.fromEntries(companies.map((c) => [c.name, c.counts.concepts]));
  expect(expected).toEqual({ Billing: 1, 'Second line': 1 });

  // Both ontologies render, with the API's concept counts.
  const governor = org.pages.governor;
  await openModel(governor, home.name);
  expect(await governor.evaluate(() => (window as unknown as { __ontaix: { store: { s: { companies: { name: string }[] } } } }).__ontaix.store.s.companies.map((c) => c.name))).toEqual(companies.map((c) => c.name));
  expect(await conceptCounts(governor)).toEqual(expected);
  await governor.waitForTimeout(4000);
  mkdirSync(OUTPUT_DIR, { recursive: true });
  await governor.screenshot({ path: resolve(OUTPUT_DIR, 'studio-both-companies.png') });

  // A Builder teaches one concept; it divides off Invoice as a pending cell.
  const builder = org.pages.builder;
  await openModel(builder, home.name);
  await builder.locator('#say').fill(SENTENCE);
  await builder.locator('#teach').click();
  const taught = builder.locator('#propList .prop', { hasText: TAUGHT });
  await expect(taught).toHaveCount(1);
  // The grammar drafted it from the Builder's own sentence: the server records the person and the
  // sentence. A Builder who is not an Owner decides nothing: the card names who approves.
  await expect(taught.locator('.mc-origin')).toHaveText(/^Proposed by \S/);
  await expect(taught.locator('.mc-evidence')).toHaveText(`“${SENTENCE}”`);
  await expect(taught.locator('button.ok')).toHaveCount(0);
  await expect(taught.locator('.mc-why')).toHaveText(/ approve this\.$/);

  // The Governor opens the Model again, sees it and approves it. The fake clock runs until paused
  // below. A reload would keep the Model's address, which carries no seed, and lose the test hooks.
  await governor.clock.install();
  await openModel(governor, home.name);
  const before = await governor.evaluate((label) => {
    const { store } = (window as unknown as { __ontaix: { store: { s: { nodes: { label: string; pending: boolean; domain: { version: number } | null }[] } } } }).__ontaix;
    const n = store.s.nodes.find((x) => x.label === label);
    return n ? { pending: n.pending, version: n.domain?.version ?? null } : null;
  }, TAUGHT);
  expect(before).toEqual({ pending: true, version: expect.any(Number) });

  // Freeze frames so the 0.9 s green flash is still on the cell when it is read.
  await governor.clock.pauseAt(new Date(Date.now() + 1000));
  const row = governor.locator('#propList .prop', { hasText: TAUGHT });
  await expect(row.locator('.mc-why')).toHaveCount(0);
  await row.locator('button.ok').click();
  await expect(row).toHaveCount(0);
  const after = await governor.evaluate((label) => {
    const { store } = (window as unknown as { __ontaix: { store: { s: { nodes: { label: string; pending: boolean; flash: { color: string } | null; domain: { version: number } | null }[] } } } }).__ontaix;
    const n = store.s.nodes.find((x) => x.label === label);
    return n ? { pending: n.pending, flash: n.flash?.color ?? null, version: n.domain?.version ?? null } : null;
  }, TAUGHT);
  expect(after?.pending).toBe(false);
  expect(after?.flash).toBe(GREEN);
  expect(after?.version).toBeGreaterThan(before!.version as number);
  await governor.clock.resume();

  // A Builder draws a relation through the link dialog; the draft reaches the API by ids.
  const drawer = builder;
  await openModel(drawer, home.name);
  await drawer.evaluate(({ a, b, ontology }) => {
    type N = { label: string; kind: string; company: { name: string } | null };
    const { store } = (window as unknown as { __ontaix: { store: { s: { nodes: N[] }; openLinkBox(a: N, b: N, x: number, y: number): void } } }).__ontaix;
    const find = (label: string) => store.s.nodes.find((n) => n.label === label && n.company?.name === ontology)!;
    store.openLinkBox(find(a), find(b), 400, 300);
  }, { ...RELATION, ontology: home.name });
  await drawer.locator('#lbAction').fill(RELATION.action);
  await drawer.locator('#lbAction').press('Enter');
  const drawn = drawer.locator('#propList .prop', { hasText: RELATION.action });
  await expect(drawn).toHaveCount(1);

  // The Governor approves it and the relation is no longer pending.
  const approver = await (await browser.newContext({ storageState: await governor.context().storageState() })).newPage();
  await openModel(approver, home.name);
  const relationRow = approver.locator('#propList .prop', { hasText: RELATION.action });
  await expect(relationRow).toHaveCount(1);
  await relationRow.locator('button.ok').click();
  await expect(relationRow).toHaveCount(0);
  await expect
    .poll(() =>
      approver.evaluate(({ a, b, action }) => {
        type L = { label: string; pending: boolean; a: { label: string }; b: { label: string } };
        const { store } = (window as unknown as { __ontaix: { store: { s: { links: L[] } } } }).__ontaix;
        const l = store.s.links.find((x) => x.label === action && x.a.label === a && x.b.label === b);
        return l ? l.pending : null;
      }, RELATION),
    )
    .toBe(false);
  await approver.close();
});

// proves: US-020/C4 [part]
test('a change of definition reaches Changes with the concept, Before and After, and changes it on approval', async ({ browser }) => {
  const org = await createOrganization(browser, await superAdminPage(browser), ['administrator', 'builder', 'governor']);
  const home = await createOntology(org, 'Billing', 'invoices and payments', 'Finance');
  await approvedConcepts(org, home, [{ label: 'Invoice', domainKey: home.domainKey }]);
  const scene = await call<{ nodes: { id: string; label: string; definition?: string | null }[] }>(org.pages.governor, 'GET', '/scene');
  const invoice = scene.nodes.find((n) => n.label === 'Invoice');
  expect(invoice?.definition ?? null).toBeNull();
  const definition = 'A request for payment for goods or services delivered.';
  await call(org.pages.builder, 'POST', '/proposals', { type: 'change', changeKind: 'edit_definition', payload: { conceptId: invoice?.id, definition } });

  const governor = org.pages.governor;
  await openModel(governor, home.name);
  const card = governor.locator('#propList .prop', { hasText: 'Invoice' });
  await expect(card.locator('.mc-type')).toHaveText('Definition');
  await expect(card.locator('.mc-definition dt')).toHaveText(['Before', 'After']);
  await expect(card.locator('.mc-definition dd')).toHaveText(['No definition', definition]);
  await card.locator('button.ok').click();
  await expect(card).toHaveCount(0);
  const after = await call<{ nodes: { id: string; definition?: string | null }[] }>(governor, 'GET', '/scene');
  expect(after.nodes.find((n) => n.id === invoice?.id)?.definition).toBe(definition);
});

// proves: US-022/C1 [part]
test('a definition change whose definition moved on stays open, says so, and cannot be approved', async ({ browser }) => {
  const org = await createOrganization(browser, await superAdminPage(browser), ['administrator', 'builder', 'governor']);
  const home = await createOntology(org, 'Billing', 'invoices and payments', 'Finance');
  await approvedConcepts(org, home, [{ label: 'Invoice', domainKey: home.domainKey }]);
  const scene = await call<{ nodes: { id: string; label: string }[] }>(org.pages.governor, 'GET', '/scene');
  const invoice = scene.nodes.find((n) => n.label === 'Invoice');
  const propose = (definition: string) =>
    call<{ id: string; revision?: number }>(org.pages.builder, 'POST', '/proposals', { type: 'change', changeKind: 'edit_definition', payload: { conceptId: invoice?.id, definition } });
  await propose('A request for payment.');
  const second = await propose('A bill for goods delivered.');

  const governor = org.pages.governor;
  await openModel(governor, home.name);
  // The second is approved first, elsewhere: the first no longer changes what it saw.
  await call(governor, 'POST', `/proposals/${second.id}/approve?expectedRevision=${second.revision ?? 0}`);
  const card = governor.locator('#propList .prop', { hasText: 'A request for payment.' });
  await card.locator('button.ok').click();
  await expect(card.locator('.mc-stale')).toHaveText('The definition changed after this proposal. Reject it, then propose again from the current definition.');
  await expect(card.locator('button.ok')).toBeDisabled();
  await expect(card.locator('button.no')).toBeEnabled();
});

/** The properties of a concept as the API's scene holds them: name and type. */
async function propertiesOf(page: Page, conceptId: string): Promise<[string, string][]> {
  const scene = await call<{ nodes: { id: string; attributes?: { name: string; type: string }[] }[] }>(page, 'GET', '/scene');
  return (scene.nodes.find((n) => n.id === conceptId)?.attributes ?? []).map((a) => [a.name, a.type]);
}

/** Selects a concept as a click on its cell does, and opens the form of one of its properties from its row. */
async function openPropertyForm(page: Page, concept: string, property: string) {
  await page.evaluate((label) => {
    type N = { label: string; dying?: unknown };
    const { store } = (window as unknown as { __ontaix: { store: { s: { nodes: N[] }; openDrawer: (n: N) => void } } }).__ontaix;
    const n = store.s.nodes.find((x) => x.label === label && !x.dying);
    if (!n) throw new Error(`no cell ${label}`);
    store.openDrawer(n);
  }, concept);
  await page.locator('[data-testid="concept-section-properties"] button.cp-row-open', { hasText: property }).click();
  return page.getByTestId('property-edit-form');
}

// proves: US-020/C4 US-020/C7
test('a declared property is renamed and retyped through its form, approved by the Governor, then removed the same way', async ({ browser }) => {
  const org = await createOrganization(browser, await superAdminPage(browser), ['administrator', 'builder', 'governor']);
  const home = await createOntology(org, 'Billing', 'invoices and payments', 'Finance');
  await approvedConcepts(org, home, [{ label: 'Invoice', domainKey: home.domainKey }]);
  const scene = await call<{ nodes: { id: string; label: string }[] }>(org.pages.governor, 'GET', '/scene');
  const invoiceId = scene.nodes.find((n) => n.label === 'Invoice')?.id as string;
  const declared = await call<{ id: string }>(org.pages.builder, 'POST', '/proposals', { type: 'attr', conceptId: invoiceId, name: 'amount', attributeType: 'number' });
  await call(org.pages.governor, 'POST', `/proposals/${declared.id}/approve`);
  expect(await propertiesOf(org.pages.governor, invoiceId)).toEqual([['amount', 'number']]);

  // The Builder renames and retypes it from its row; nothing changes before approval.
  const builder = org.pages.builder;
  await openModel(builder, home.name);
  let form = await openPropertyForm(builder, 'Invoice', 'amount');
  await expect(form.getByLabel('Type')).toHaveValue('number');
  await form.getByLabel('Name').fill('Total');
  await form.getByLabel('Type').selectOption('text');
  await form.getByRole('button', { name: 'Propose' }).click();
  await expect(form).toHaveCount(0);
  expect(await propertiesOf(builder, invoiceId)).toEqual([['amount', 'number']]);

  // The Governor sees Before and After in full on the card and approves it.
  const governor = org.pages.governor;
  await openModel(governor, home.name);
  let card = governor.locator('#propList .prop', { has: governor.locator('.mc-property') });
  await expect(card.locator('.mc-type')).toHaveText('Property');
  await expect(card.locator('.mc-property > b')).toHaveText('Invoice');
  await expect(card.locator('.mc-property dt')).toHaveText(['Before', 'After']);
  await expect(card.locator('.mc-property dd')).toHaveText(['amount · Number', 'total · Text']);
  await card.locator('button.ok').click();
  await expect(card).toHaveCount(0);
  expect(await propertiesOf(governor, invoiceId)).toEqual([['total', 'text']]);

  // The Builder removes it from its row; it stays until the Governor approves the removal.
  await openModel(builder, home.name);
  form = await openPropertyForm(builder, 'Invoice', 'total');
  await form.getByRole('button', { name: 'Remove property' }).click();
  await expect(form).toHaveCount(0);
  expect(await propertiesOf(builder, invoiceId)).toEqual([['total', 'text']]);
  await openModel(governor, home.name);
  card = governor.locator('#propList .prop', { has: governor.locator('.mc-property') });
  await expect(card.locator('.mc-property dd')).toHaveText(['total · Text', 'Property removed']);
  await card.locator('button.ok').click();
  await expect(card).toHaveCount(0);
  expect(await propertiesOf(governor, invoiceId)).toEqual([]);
});
