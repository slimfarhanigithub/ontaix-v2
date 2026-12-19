/**
 * The canvas of the Model against the real API on the local stack: no cell stands for the ontology
 * (the company cell of v1 is gone, UX specification section 13), a concept with no parent stands
 * directly in its domain product, and a concept taught from another is born from it by division.
 * The run creates its organization, members, ontology and first concept through the product and
 * reads the cells from the store the test hooks expose.
 */
import { expect, test, type Page } from '../../apps/studio/test-support/playwright';
import { approvedConcepts, closeContexts, createOntology, createOrganization, openModel, superAdminPage } from './organization';

test.afterEach(({ browser }) => closeContexts(browser));

interface Cell {
  label: string;
  kind: string;
  parent: string | null;
  domain: string | null;
  pending: boolean;
  bornFrom: string | null;
}

/** The living cells of the canvas, as the store holds them. */
function cells(page: Page): Promise<Cell[]> {
  return page.evaluate(() => {
    type N = {
      label: string;
      kind: string;
      dying: unknown;
      pending?: boolean;
      parent?: { label: string } | null;
      domain?: { name: string } | null;
      split?: { from: { label: string } } | null;
    };
    const { store } = (window as unknown as { __ontaix: { store: { s: { nodes: N[] } } } }).__ontaix;
    return store.s.nodes
      .filter((n) => !n.dying)
      .map((n) => ({
        label: n.label,
        kind: n.kind,
        parent: n.parent?.label ?? null,
        domain: n.domain?.name ?? null,
        pending: !!n.pending,
        bornFrom: n.split?.from.label ?? null,
      }));
  });
}

/**
 * Proposes as the Studio does when a person proposes from the canvas or the inspector: through its
 * own client, which draws what the API answers.
 */
function propose(page: Page, draft: Record<string, unknown>): Promise<unknown> {
  return page.evaluate((d) => {
    const { store } = (window as unknown as { __ontaix: { store: { propose: (x: unknown) => Promise<unknown> } } }).__ontaix;
    return store.propose(d);
  }, draft);
}

// proves: US-025/C3 US-025/C6 FR-MOD-13
// proves: FR-MOD-08
test('the canvas has no cell for the ontology, a concept with no parent stands in its domain product, and one taught from another divides from it', async ({ browser }) => {
  const org = await createOrganization(browser, await superAdminPage(browser), ['administrator', 'builder', 'governor']);
  const ontology = await createOntology(org, 'Maintenance', 'the upkeep of the plant', 'Assets');
  await approvedConcepts(org, ontology, [{ label: 'Pump', domainKey: ontology.domainKey }]);
  const builder = org.pages.builder;
  await openModel(builder, ontology.name);
  await expect.poll(async () => (await cells(builder)).map((c) => c.label)).toContain('Pump');

  const drawn = await cells(builder);
  // No starter vocabulary: the ontology holds only what someone proposed.
  expect(drawn.filter((c) => c.kind === 'concept').map((c) => c.label), 'the concepts of a new ontology').toEqual(['Pump']);
  expect.soft(drawn.filter((c) => c.kind !== 'concept').map((c) => `${c.kind} ${c.label}`), 'cells that are not concepts').toEqual([]);
  expect.soft(drawn.find((c) => c.label === 'Pump'), 'an approved concept with no parent').toMatchObject({ parent: null, domain: 'Assets', pending: false });

  // A concept taught from another: born from it by division, as in v1.
  await propose(builder, {
    type: 'concept',
    companyId: ontology.id,
    parentLabel: 'Pump',
    label: 'Impeller',
    domainKey: ontology.domainKey,
    action: 'has',
  });
  await expect
    .poll(async () => (await cells(builder)).find((c) => c.label === 'Impeller') ?? null, { timeout: 15_000 })
    .toMatchObject({ kind: 'concept', parent: 'Pump', domain: 'Assets', pending: true, bornFrom: 'Pump' });

  // A concept with no parent, proposed: drawn at once, lighter, in its domain product, from no cell.
  await propose(builder, {
    type: 'concept',
    companyId: ontology.id,
    parentId: ontology.id,
    label: 'Valve',
    domainKey: ontology.domainKey,
    action: 'has',
  });
  await expect
    .poll(async () => (await cells(builder)).find((c) => c.label === 'Valve') ?? null, { timeout: 15_000 })
    .toMatchObject({ kind: 'concept', parent: null, domain: 'Assets', pending: true, bornFrom: null });
  expect.soft((await cells(builder)).filter((c) => c.kind !== 'concept').map((c) => `${c.kind} ${c.label}`), 'cells that are not concepts').toEqual([]);
});
