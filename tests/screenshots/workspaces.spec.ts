/**
 * Screenshot regression of the area Workspaces in wave 0: a workspace (B-02), New ontology (B-09),
 * Import (B-08) and the states of the Model (B-10) that the canvas scenes do not take. Each scene
 * runs under the same seed and clock as the canvas scenes, at the three widths of the UI contract,
 * and is compared with its stored baseline at 0.1 percent tolerance.
 *
 * Every scene starts from the organization the in-browser API starts with and builds what it
 * shows through the product: ontologies through New ontology, concepts through the bar, decisions
 * through Approve all. The loading, error, no-access and empty states of a workspace answer the
 * request for its ontologies in the page (`answerInPage`): the in-browser API always holds the
 * organization's first ontology, and it has no failure or refusal to give. So are a proposer erased
 * and a Builder who is not an Owner. A definition changed under its proposal is made through the
 * product: two changes of one definition, the first approved.
 *
 * `--update-snapshots` writes the baselines of the running platform.
 */
import { expect, test, type Page } from '../../apps/studio/test-support/playwright';
import {
  addCompany,
  advance,
  animationsOff,
  answerInPage,
  approveAll,
  cellAt,
  CONTRACT_VIEWPORTS,
  HOME,
  expectScene,
  FIRST_DOMAIN_PRODUCT,
  fontsReady,
  openAt,
  openChanges,
  openStudio,
  openWorkspace,
  pageSettled,
  showOntology,
  teachFirstModel,
  teachSecondModel,
} from './harness';

interface SceneScript {
  name: string;
  /** Opens the page the scene starts on, when it is not the usual one of its list. */
  open?: (page: Page) => Promise<void>;
  /** Drives the page from load to the frame under test. */
  play: (page: Page) => Promise<void>;
}

const SECOND = 'Second line';
const SECOND_DESCRIPTION = 'industrial valves';
const TURTLE = '@prefix ex: <https://example.org/> .\nex:Pump a <http://www.w3.org/2002/07/owl#Class> .\n';
const NOTES = 'A customer places sales orders. A sales order contains products.';
/** The first bytes of a picture, which neither import reads. */
const PICTURE = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0, 0, 0, 0x0d]);

/** A first model taught through the bar and approved. */
async function seeded(page: Page) {
  await teachFirstModel(page);
  await advance(page, 1100);
  await approveAll(page);
  await advance(page, 4000);
}

/** The workspace, from the breadcrumb of the Model. */
async function backToWorkspace(page: Page) {
  await page.click('[data-page="B-10"] .ph-crumbs a');
  await pageSettled(page, 'B-02');
}

/** New › Ontology from the workspace. */
async function newOntology(page: Page) {
  await page.click('[data-testid="workspace-new"]');
  await page.click('[data-testid="workspace-new-menu"] [data-action="new-ontology"]');
  await pageSettled(page, 'B-09');
}

/** Import in the header of the Model, then a file chosen on its File step. */
async function importPage(page: Page, file: { name: string; mimeType: string; buffer: Buffer }) {
  await page.click('[data-page="B-10"] .ph-actions button:text-is("Import")');
  await pageSettled(page, 'B-08');
  await page.setInputFiles('#importFile', file);
  await page.waitForSelector('[data-testid="import-detected"], [data-testid="import-chosen"] .field-error');
}

/** Clicks a cell of the canvas as a person does. */
async function clickCell(page: Page, label: string, modifiers: ('Shift' | 'Control')[] = []) {
  const [x, y] = await cellAt(page, label);
  for (const m of modifiers) await page.keyboard.down(m);
  await page.mouse.click(x, y);
  for (const m of modifiers) await page.keyboard.up(m);
  await advance(page, 400);
}

/** The labels of the living concepts on the canvas, in the order they were drawn. */
function conceptLabels(page: Page): Promise<string[]> {
  return page.evaluate(() => {
    type N = { label: string; kind: string; dying: unknown };
    const { store } = (window as unknown as { __ontaix: { store: { s: { nodes: N[] } } } }).__ontaix;
    return store.s.nodes.filter((n) => n.kind === 'concept' && !n.dying).map((n) => n.label);
  });
}

const DEFINITION = 'An item the company sells.';
const DEFINITION_EDITED = 'An item the company sells, with its unit price and its stock.';
const DEFINITION_OTHER = 'A good or a service the company sells to its customers.';

/**
 * Proposes a definition of a concept from its inspector: the concept selected, Add definition or
 * Edit definition, the text (empty to remove it), Propose.
 */
async function proposeDefinition(page: Page, label: string, text: string) {
  await clickCell(page, label);
  await page.click('.cp-definition-block button.cp-link');
  await page.fill('#cpDefinition', text);
  await page.click('[data-testid="definition-form"] button.primary');
  await page.waitForSelector('[data-testid="definition-form"]', { state: 'detached' });
  await advance(page, 400);
}

/** A first model approved, then a definition of Product proposed and approved. */
async function defined(page: Page) {
  await seeded(page);
  await proposeDefinition(page, 'Product', DEFINITION);
  await closeInspectorSheet(page);
  await approveAll(page);
  await advance(page, 1500);
}

/** Below 1280 px the inspector of a selected concept is a sheet over the canvas; its × closes it. */
async function closeInspectorSheet(page: Page) {
  const close = page.locator('button[aria-label="Close inspector"]:visible');
  if (await close.count()) await close.click();
}

/** The Changes tab, from the inspector the selection left open or folded, once a card shows `what`. */
async function showChanges(page: Page, what = '.mc-definition') {
  const tab = page.locator('[data-testid="inspector-tab-changes"]:visible');
  if (await tab.count()) await tab.click();
  else await openChanges(page);
  await page.waitForSelector(`[data-testid="proposal-card"] ${what}`);
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
  await advance(page, 1500);
}

const PROPERTY = 'Unit price';

/** A first model approved, then a property of Product declared from the + of Properties and approved. */
async function declaredProperty(page: Page) {
  await seeded(page);
  await clickCell(page, 'Product');
  await page.click('button[aria-label="Add property"]');
  await page.fill('#cpPropertyName', PROPERTY);
  await page.selectOption('#cpPropertyType', 'number');
  await page.click('[data-testid="property-form"] button.primary');
  await page.waitForSelector('[data-testid="property-form"]', { state: 'detached' });
  await closeInspectorSheet(page);
  await approveAll(page);
  await advance(page, 1500);
}

const TAUGHT = 'list price';

/**
 * A first model approved, then a property of Product taught with a value and approved in Changes.
 * The in-browser API makes no taught property from a sentence or an ontology file, so the scene
 * proposes it through that API in the page, as the import of an ontology file with
 * `ox:attributeType` does on the API.
 */
async function taughtProperty(page: Page) {
  await seeded(page);
  await page.evaluate(async (name) => {
    type N = { label: string; sid?: string; dying?: unknown };
    const { store } = (window as unknown as { __ontaix: { store: { s: { nodes: N[] } } } }).__ontaix;
    const product = store.s.nodes.find((n) => n.label === 'Product' && !n.dying);
    const res = await fetch('/api/v1/proposals', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ type: 'attr', conceptId: product?.sid, name, attributeType: 'number', value: '12.50' }),
    });
    if (!res.ok) throw new Error(`the taught property was refused: ${res.status}`);
  }, TAUGHT);
  await advance(page, 400);
  await approveAll(page);
  await advance(page, 1500);
}

/** The form of a property of Product, opened from its row. */
async function propertyRowForm(page: Page, property = PROPERTY) {
  await clickCell(page, 'Product');
  await page.locator('[data-testid="concept-section-properties"] button.cp-row-open', { hasText: property }).click();
  await page.waitForSelector('[data-testid="property-edit-form"]');
}

/** Proposes from the property form: a new name and type, or the removal of the property. */
async function proposeProperty(page: Page, change: { name: string; type: string } | 'remove') {
  await propertyRowForm(page);
  const form = page.locator('[data-testid="property-edit-form"]');
  if (change === 'remove') await form.locator('button.cp-delete').click();
  else {
    await form.locator('input').fill(change.name);
    await form.locator('select').selectOption(change.type);
    await form.locator('button.primary').click();
  }
  await page.waitForSelector('[data-testid="property-edit-form"]', { state: 'detached' });
  await advance(page, 400);
}

const scenes: SceneScript[] = [
  { name: 'B-02-ready', play: (page) => fontsReady(page) },
  {
    name: 'B-02-new-menu',
    play: async (page) => {
      await fontsReady(page);
      await page.click('[data-testid="workspace-new"]');
    },
  },
  {
    name: 'B-02-item-selected',
    play: async (page) => {
      await fontsReady(page);
      await page.click('[data-testid="workspace-items"] tbody tr td:nth-child(2)');
    },
  },
  {
    name: 'B-02-delete-impact',
    play: async (page) => {
      await fontsReady(page);
      await newOntology(page);
      await page.fill('#noName', SECOND);
      await page.fill('#noDescription', SECOND_DESCRIPTION);
      await page.fill('#noFirstDomain', FIRST_DOMAIN_PRODUCT);
      await page.click('button:text-is("Create ontology")');
      await pageSettled(page, 'B-10');
      await backToWorkspace(page);
      const row = page.locator(`[data-testid="workspace-items"] tbody tr:has(a:text-is("${SECOND}"))`);
      await row.locator('button.more').click();
      await page.click('.dr-menu [data-action="delete"]');
      await page.waitForSelector('[data-testid="delete-impact"] .props');
    },
  },
  ...(
    [
      ['B-02-loading', 'loading', 'hold'],
      ['B-02-error', 'error', { status: 500 }],
      ['B-02-no-permission', 'no-permission', { status: 403 }],
      ['B-02-empty', 'empty', { status: 200, body: { items: [], page: 1, pageSize: 200, total: 0 } }],
    ] as const
  ).map(
    ([name, state, answer]): SceneScript => ({
      name,
      // The scene opens on another area, answers the ontologies of the workspace, then opens Workspaces.
      open: async (page) => {
        await openAt(page, '/governance/overview', 'G-01');
        await answerInPage(page, '^/api/v2/ontologies$', answer);
        await page.click('[data-testid="rail-item-workspaces"]');
        await page.waitForSelector('[data-page="B-02"][data-state="' + state + '"]');
      },
      play: (page) => fontsReady(page),
    }),
  ),
  {
    name: 'B-09-ready',
    play: async (page) => {
      await fontsReady(page);
      await newOntology(page);
      await page.fill('#noName', SECOND);
      await page.fill('#noDescription', SECOND_DESCRIPTION);
      await page.fill('#noFirstDomain', FIRST_DOMAIN_PRODUCT);
    },
  },
  {
    // Create with Name and First domain product empty: both fields invalid, Name focused.
    name: 'B-09-error',
    play: async (page) => {
      await fontsReady(page);
      await newOntology(page);
      await page.click('button:text-is("Create ontology")');
      await page.waitForSelector('#noName[aria-invalid="true"]');
      await page.waitForSelector('#noFirstDomain[aria-invalid="true"]');
      await expect(page.locator('[data-page="B-09"] .field-error')).toHaveCount(2);
      // Both borders in the danger colour; the focused one keeps the global focus ring as well (US-001/C8).
      const danger = 'rgb(192, 24, 29)';
      await expect(page.locator('#noName')).toBeFocused();
      await expect(page.locator('#noName')).toHaveCSS('border-top-color', danger);
      await expect(page.locator('#noFirstDomain')).toHaveCSS('border-top-color', danger);
      await expect(page.locator('#noName')).toHaveCSS('outline-style', 'solid');
      // Chromium floors a 2.5px outline to whole device pixels: 2px at a device scale factor of 1.
      await expect(page.locator('#noName')).toHaveCSS('outline-width', '2px');
      const link = await page.evaluate(() => {
        const probe = document.createElement('i');
        probe.style.color = 'var(--link)';
        document.body.append(probe);
        const colour = getComputedStyle(probe).color;
        probe.remove();
        return colour;
      });
      await expect(page.locator('#noName')).toHaveCSS('outline-color', link);
      await expect(page.locator('#noName')).toHaveCSS('outline-offset', '2px');
      await expect(page.locator('#noFirstDomain')).toHaveCSS('outline-style', 'none');
    },
  },
  {
    name: 'B-09-file',
    play: async (page) => {
      await fontsReady(page);
      await newOntology(page);
      await page.fill('#noName', SECOND);
      await page.fill('#noFirstDomain', FIRST_DOMAIN_PRODUCT);
      await page.check('input[name="noStart"][value="file"]');
      await page.setInputFiles('#noFile', { name: 'valves.ttl', mimeType: 'text/turtle', buffer: Buffer.from(TURTLE, 'utf-8') });
    },
  },
];

/** Scenes that start on the Model of the first ontology. */
const modelScenes: SceneScript[] = [
  {
    name: 'B-08-file',
    play: async (page) => {
      await fontsReady(page);
      await importPage(page, { name: 'sales-notes.txt', mimeType: 'text/plain', buffer: Buffer.from(NOTES, 'utf-8') });
    },
  },
  {
    name: 'B-08-read-as',
    play: async (page) => {
      await fontsReady(page);
      await importPage(page, { name: 'sales-notes.txt', mimeType: 'text/plain', buffer: Buffer.from(NOTES, 'utf-8') });
      await page.selectOption('#importReadAs', 'sentences');
    },
  },
  {
    name: 'B-08-failed',
    play: async (page) => {
      await fontsReady(page);
      await importPage(page, { name: 'diagram.png', mimeType: 'image/png', buffer: PICTURE });
    },
  },
  {
    name: 'B-08-ocr-cap',
    play: async (page) => {
      await fontsReady(page);
      await answerInPage(page, '/import/sentences$', {
        status: 429,
        body: { code: 'ocr_monthly_cap_reached', title: 'Too Many Requests', status: 429 },
      });
      await importPage(page, { name: 'scan.pdf', mimeType: 'application/pdf', buffer: Buffer.from('%PDF-1.7\n') });
      await page.click('#importConfirm');
      await expect(page.getByRole('alert')).toContainText("this month's pages for text recognition are used up");
      await expect(page.locator('#importConfirm')).toBeDisabled();
    },
  },
  {
    name: 'B-10-concept-selected',
    play: async (page) => {
      await seeded(page);
      await clickCell(page, 'Sales order');
    },
  },
  {
    name: 'B-10-concept-menu',
    play: async (page) => {
      await seeded(page);
      await clickCell(page, 'Sales order');
      await page.click('#drMore');
      await page.waitForSelector('#drMoreMenu [role^="menuitem"]');
      await advance(page, 300);
    },
  },
  {
    name: 'B-10-concept-card',
    play: async (page) => {
      await seeded(page);
      const [x, y] = await cellAt(page, 'Product');
      await page.mouse.move(x, y, { steps: 4 });
      await advance(page, 600);
    },
  },
  {
    name: 'B-10-relationship-box',
    play: async (page) => {
      await seeded(page);
      const [a, b] = [await cellAt(page, 'Product'), await cellAt(page, 'Customer')];
      await page.mouse.move(a[0], a[1]);
      await page.mouse.down();
      await page.mouse.move(b[0], b[1], { steps: 6 });
      await page.mouse.up();
      await advance(page, 600);
    },
  },
  {
    name: 'B-10-selection',
    play: async (page) => {
      await seeded(page);
      await clickCell(page, 'Product', ['Shift']);
      await clickCell(page, 'Customer', ['Shift']);
    },
  },
  {
    name: 'B-10-domains-menu',
    play: async (page) => {
      await seeded(page);
      await page.keyboard.press('d');
      await advance(page, 300);
    },
  },
  {
    name: 'B-10-changes-empty',
    play: async (page) => {
      await fontsReady(page);
      await advance(page, 500);
      await openChanges(page);
      await advance(page, 300);
    },
  },
  {
    name: 'B-10-export',
    play: async (page) => {
      await seeded(page);
      await page.click('[data-page="B-10"] .ph-actions button:text-is("Export")');
      // The dialog focuses its first field 30 ms of page time after it mounts: the clock runs once
      // it is there, which also runs its entrance to the end.
      await page.waitForSelector('.dlg-back .dlg');
      await advance(page, 600);
      await page.waitForFunction(() => !!document.activeElement?.closest('.dlg'));
      await entranceFinished(page);
    },
  },
  {
    name: 'B-10-loading',
    // The scene holds the read of the ontology, then opens its Model from the workspace.
    open: async (page) => {
      await openWorkspace(page);
      await answerInPage(page, '^/api/v2/ontologies/[^/]+$', 'hold');
      await page.click('[data-testid="workspace-items"] a.row-open:text-is("' + HOME + '")');
      await page.waitForSelector('[data-page="B-10"][data-state="loading"]');
    },
    play: (page) => fontsReady(page),
  },
  {
    name: 'B-10-delete-impact',
    play: async (page) => {
      await seeded(page);
      await clickCell(page, 'Product');
      await page.click('#drMore');
      await page.click('#drMoreMenu #drDelete');
      await page.waitForSelector('[data-testid="concept-delete-impact"] .props');
      await advance(page, 300);
    },
  },
  {
    name: 'B-10-property-form',
    play: async (page) => {
      await seeded(page);
      await clickCell(page, 'Product');
      await page.click('button[aria-label="Add property"]');
      await page.fill('#cpPropertyName', 'Unit price');
      await page.selectOption('#cpPropertyType', 'number');
      await advance(page, 300);
    },
  },
  {
    // A click on a relationship row opens the relationship form on it, with Delete relationship (decision 101).
    name: 'B-10-relationship-form',
    play: async (page) => {
      await seeded(page);
      await clickCell(page, 'Sales order');
      await page.locator('[data-testid="concept-section-relationships"] button.cp-row-open').first().click();
      await page.waitForSelector('[data-testid="relationship-form"]');
      await advance(page, 300);
    },
  },
  {
    // A click on a declared property's row opens its form: Name, Type, Remove property (decision 103).
    name: 'B-10-property-row-form',
    play: async (page) => {
      await declaredProperty(page);
      await propertyRowForm(page);
      await advance(page, 300);
    },
  },
  {
    // A taught property's row opens its form with its type as text: only a declared property changes type (decision 103).
    name: 'B-10-property-row-form-taught',
    play: async (page) => {
      await taughtProperty(page);
      await propertyRowForm(page, TAUGHT);
      await page.waitForSelector('[data-testid="property-edit-form"] [data-testid="property-type"]');
      await advance(page, 300);
    },
  },
  {
    // A second change of a property that an open proposal changes stays in the form (`409 property_in_use`).
    name: 'B-10-property-in-use',
    play: async (page) => {
      await declaredProperty(page);
      await proposeProperty(page, 'remove');
      await propertyRowForm(page);
      const form = page.locator('[data-testid="property-edit-form"]');
      await form.locator('input').fill('Price');
      await form.locator('button.primary').click();
      await page.waitForSelector('[data-testid="property-in-use"]');
      await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
      await advance(page, 300);
    },
  },
  {
    name: 'B-10-changes-property',
    play: async (page) => {
      await declaredProperty(page);
      await proposeProperty(page, { name: 'List price', type: 'text' });
      await showChanges(page, '.mc-property');
    },
  },
  {
    name: 'B-10-changes-property-removed',
    play: async (page) => {
      await declaredProperty(page);
      await proposeProperty(page, 'remove');
      await showChanges(page, '.mc-property');
    },
  },
  {
    // The property is gone under its proposal: Product is deleted first, so the removal is refused `409 property_changed`.
    name: 'B-10-changes-property-changed',
    play: async (page) => {
      await declaredProperty(page);
      await proposeProperty(page, 'remove');
      await clickCell(page, 'Product');
      await page.click('#drMore');
      await page.click('#drMoreMenu #drDelete');
      await page.waitForSelector('[data-testid="concept-delete-impact"] .props');
      await page.click('[data-testid="concept-delete-impact"] button.danger');
      await page.click('.dlg .df .btn.danger');
      await page.waitForSelector('.dlg-back .dlg', { state: 'detached' });
      await advance(page, 400);
      await showChanges(page, '.mc-property');
      await page.locator('[data-testid="proposal-card"]:has-text("Delete Product") button.ok').click();
      await page.waitForSelector('[data-testid="proposal-card"]:has-text("Delete Product")', { state: 'detached' });
      await showChanges(page, '.mc-property');
      await page.locator('[data-testid="proposal-card"]:has(.mc-property) button.ok').click();
      await page.waitForSelector('[data-testid="proposal-card"] .mc-property .mc-stale');
      await advance(page, 1500);
    },
  },
  {
    // A concept the model suggested through Expand and a person approved: its Evidence row reads
    // Drafted by AI, then Approved and the date (decision 92).
    name: 'B-10-evidence-approved',
    play: async (page) => {
      await seeded(page);
      const before = await conceptLabels(page);
      await clickCell(page, 'Product');
      await page.click('#drMore');
      await page.click('#drMoreMenu #drExpand');
      await page.waitForSelector('.dlg-back .dlg');
      await page.click('.dlg .df .btn.primary');
      for (let i = 0; i < 40 && (await page.locator('.dlg-back .dlg').count()); i++) await advance(page, 250);
      await page.waitForSelector('.dlg-back .dlg', { state: 'detached' });
      await approveAll(page);
      // Below 1280 px Changes, opened by Expand, is a sheet over the canvas: its × closes it.
      await closeInspectorSheet(page);
      await advance(page, 1500);
      const grown = (await conceptLabels(page)).filter((l) => !before.includes(l));
      expect(grown.length, 'concepts Expand added').toBeGreaterThan(0);
      await clickCell(page, grown[0]);
      await page.waitForSelector('[data-testid="concept-section-evidence"] .mc-outcome');
      await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
      await advance(page, 300);
    },
  },
  {
    name: 'B-10-changes-not-owner',
    play: async (page) => {
      await notOwner(page);
      await teachFirstModel(page);
      await openChanges(page);
      await page.waitForSelector('[data-testid="proposal-card"] .mc-why');
      await advance(page, 1500);
    },
  },
  {
    name: 'B-10-changes-definition',
    play: async (page) => {
      await defined(page);
      await proposeDefinition(page, 'Product', DEFINITION_EDITED);
      await showChanges(page);
    },
  },
  {
    name: 'B-10-changes-definition-removed',
    play: async (page) => {
      await defined(page);
      await proposeDefinition(page, 'Product', '');
      await showChanges(page);
    },
  },
  {
    // Two changes of one definition: the first approved, the second is refused `409 definition_changed`.
    name: 'B-10-changes-definition-changed',
    play: async (page) => {
      await defined(page);
      await proposeDefinition(page, 'Product', DEFINITION_EDITED);
      await proposeDefinition(page, 'Product', DEFINITION_OTHER);
      await showChanges(page);
      await page.locator(`[data-testid="proposal-card"]:has-text("${DEFINITION_EDITED}") button.ok`).click();
      await page.waitForSelector(`[data-testid="proposal-card"]:has-text("${DEFINITION_EDITED}")`, { state: 'detached' });
      // The approval shows the concept it changed: Changes is opened again.
      await showChanges(page);
      await page.locator(`[data-testid="proposal-card"]:has-text("${DEFINITION_OTHER}") button.ok`).click();
      await page.waitForSelector('[data-testid="proposal-card"] .mc-stale');
      await advance(page, 1500);
    },
  },
  {
    name: 'B-10-evidence-erased',
    play: async (page) => {
      await evidenceErased(page);
      await teachFirstModel(page);
      await openChanges(page);
      await page.waitForSelector('[data-testid="proposal-card"] .mc-erased');
      await advance(page, 1500);
    },
  },
  {
    name: 'B-10-language-model-unavailable',
    play: async (page) => {
      await fontsReady(page);
      await advance(page, 500);
      await languageModelDown(page);
      await page.fill('#say', 'A customer places sales orders.');
      await page.press('#say', 'Enter');
      await page.waitForSelector('[data-testid="model-unavailable"]');
      await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
      await advance(page, 1500);
    },
  },
];

/**
 * The person is a Builder who is not an Owner of what the proposals touch: the list of proposals
 * answers each with the decision the API computes for such a person, `not_approver` and the owners
 * of its domain product. The in-browser API's person may decide everything, so the answer is given
 * in the page, as the error and no-access scenes do. Keep the final decision for mixed permissions.
 */
async function notOwner(page: Page, keepLast = false) {
  await page.evaluate((keepLast) => {
    type Item = { domainProductId?: string | null; decision?: unknown };
    type Domain = { sid: string | null; name: string };
    const domains = () => (window as unknown as { __ontaix: { store: { s: { DOMAINS: Domain[] } } } }).__ontaix.store.s.DOMAINS;
    const previous = window.fetch.bind(window);
    window.fetch = async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
      const res = await previous(input, init);
      const method = (init?.method ?? 'GET').toUpperCase();
      if (method !== 'GET' || !/\/proposals$/.test(new URL(url, location.origin).pathname) || !res.ok) return res;
      const page = (await res.json()) as { items: Item[] };
      for (const p of keepLast ? page.items.slice(0, -1) : page.items) {
        const name = domains().find((d) => d.sid === p.domainProductId)?.name;
        p.decision = {
          canDecide: false,
          reason: 'not_approver',
          approvers: name ? [{ kind: 'domain_product_owners', domainProductId: p.domainProductId, domainProductName: name }] : [{ kind: 'governors' }],
        };
      }
      return new Response(JSON.stringify(page), { status: 200, headers: { 'content-type': 'application/json' } });
    };
  }, keepLast);
}

interface Box {
  x: number;
  y: number;
  width: number;
  height: number;
}

/**
 * Where the name and the subtitle over each ontology shown lie on the screen: the box of both
 * lines, measured in the canvas's own font and placed as the renderer places them, above the
 * highest cell of the ontology and moved in from an edge of the canvas it would cross.
 */
async function ontologyNames(page: Page): Promise<(Box & { text: string })[]> {
  return page.evaluate(() => {
    type N = { x: number; y: number; dying?: unknown; kind: string; company: { name: string; hidden?: boolean } | null };
    const { store } = (
      window as unknown as {
        __ontaix: { store: { s: { nodes: N[]; cam: { x: number; y: number; s: number } }; renderer: { v: { W: number; H: number; ctx: CanvasRenderingContext2D } } } };
      }
    ).__ontaix;
    const { s, renderer } = store;
    const box = (document.getElementById('brain') as HTMLCanvasElement).getBoundingClientRect();
    const zoom = s.cam.s;
    // The scale of the name: the same on screen from 50%, smaller down to 28%, then fixed.
    const k = zoom > 0.28 ? 1 / Math.max(zoom, 0.5) : 0.9 / zoom;
    const screenX = (x: number) => box.left + (x - s.cam.x) * zoom + renderer.v.W / 2;
    const screenY = (y: number) => box.top + (y - s.cam.y) * zoom + renderer.v.H / 2;
    const ctx = renderer.v.ctx;
    const companies = new Map<string, N[]>();
    for (const n of s.nodes) {
      if (!n.company || n.company.hidden || n.dying || n.kind === 'source') continue;
      companies.set(n.company.name, [...(companies.get(n.company.name) ?? []), n]);
    }
    return [...companies].map(([name, members]) => {
      const minY = Math.min(...members.map((n) => n.y));
      const cx = members.reduce((a, n) => a + n.x, 0) / members.length;
      ctx.save();
      ctx.font = `600 ${Math.round(15 * k)}px sans-serif`;
      const width = ctx.measureText(name.toUpperCase()).width * zoom;
      ctx.restore();
      const top = screenY(minY - 175 - 8 - Math.round(18 * k) - 15 * k);
      const bottom = screenY(minY - 175 - 8) + 4;
      const centre = Math.min(Math.max(screenX(cx), box.left + width / 2 + 8), box.right - width / 2 - 8);
      return { text: name, x: centre - width / 2, y: top, width, height: bottom - top };
    });
  });
}

/**
 * Ends the animations of a dialog for the capture: its entrance (`fade`, `propin`) and any
 * other finite animation of its elements. They follow the fake clock on the main thread, but one
 * can still be short of its end when the capture is taken, and the compositor plays its own copy
 * of an opacity or transform animation and can keep showing a frame of it after the page has
 * finished it, a different one on every run. Each is jumped to its end, then cancelled: the element
 * keeps the style it ends on, its own, and the compositor drops its copy. An endless animation in
 * the dialog is a state of its own, not an entrance, and fails the scene.
 */
async function entranceFinished(page: Page) {
  await page.evaluate(async () => {
    const own = document.getAnimations().filter((a) => {
      const target = (a.effect as KeyframeEffect | null)?.target;
      return target instanceof Element && !!target.closest('.dlg-back');
    });
    for (const a of own) {
      if (!Number.isFinite(a.effect?.getComputedTiming().endTime ?? Infinity))
        throw new Error(`an endless animation runs in the dialog: ${(a as CSSAnimation).animationName ?? 'transition'}`);
      a.finish();
      await a.finished;
      a.cancel();
    }
  });
}

/**
 * The person who proposed is erased: the list of proposals answers each with its evidence marked
 * `erased`, its sentence, speaker and file name gone, and its proposer without a name, as the API
 * does after the erasure of a proposer. The in-browser API erases nobody, so the answer is given in the page.
 */
async function evidenceErased(page: Page) {
  await page.evaluate(() => {
    type Item = { evidence?: { kind: string; erased?: boolean } | null; proposer?: { name?: string | null } };
    const previous = window.fetch.bind(window);
    window.fetch = async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
      const res = await previous(input, init);
      const method = (init?.method ?? 'GET').toUpperCase();
      if (method !== 'GET' || !/\/proposals$/.test(new URL(url, location.origin).pathname) || !res.ok) return res;
      const page = (await res.json()) as { items: Item[] };
      for (const p of page.items) {
        if (p.evidence) p.evidence = { kind: p.evidence.kind, erased: true };
        if (p.proposer) p.proposer = { ...p.proposer, name: null };
      }
      return new Response(JSON.stringify(page), { status: 200, headers: { 'content-type': 'application/json' } });
    };
  });
}

/**
 * The language model does not answer: the parse of a sentence answers as the API does when its
 * provider fails, nothing drafted and the outcome `provider_error`. The in-browser API has no
 * language model to fail, so the answer is given in the page, for the plain and the streamed parse.
 */
async function languageModelDown(page: Page) {
  await page.evaluate(() => {
    const result = {
      outcome: 'not_understood',
      domainKey: null,
      intents: [],
      drafts: [],
      caption: 'The language model did not answer.',
      origin: 'text',
      originDetail: null,
      extractor: 'rules+llm',
      degraded: true,
      llmOutcome: 'provider_error',
      draftNotes: [],
      unresolved: [],
      segments: [],
    };
    const previous = window.fetch.bind(window);
    window.fetch = (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
      const path = new URL(url, location.origin).pathname;
      if (/\/teach\/parse\/stream$/.test(path))
        return Promise.resolve(new Response(JSON.stringify({ type: 'result', result }) + '\n', { status: 200, headers: { 'content-type': 'application/x-ndjson' } }));
      if (/\/teach\/parse$/.test(path)) return Promise.resolve(new Response(JSON.stringify(result), { status: 200, headers: { 'content-type': 'application/json' } }));
      return previous(input, init);
    };
  });
}

/** Optional filters for a partial run: scene name fragments (comma-separated), one viewport. */
const only = process.env.ONTAIX_SCENE?.split(',');
const onlyViewport = process.env.ONTAIX_VIEWPORT;

for (const vp of CONTRACT_VIEWPORTS) {
  if (onlyViewport && onlyViewport !== `${vp.width}x${vp.height}`) continue;
  for (const [list, open] of [
    [scenes, openWorkspace],
    [modelScenes, openStudio],
  ] as const) {
    for (const scene of list) {
      if (only && !only.some((o) => scene.name.includes(o))) continue;
      test(`${scene.name} · ${vp.width}x${vp.height}`, async ({ browser }) => {
        const ctx = await browser.newContext({ viewport: vp });
        const page = await ctx.newPage();
        try {
          await (scene.open ?? open)(page);
          await scene.play(page);
          await expectScene(page, scene.name, vp, { animations: 'disabled', caret: 'hide' });
        } finally {
          await ctx.close();
        }
      });
    }
  }
}

/** What the baselines cannot say in numbers: the proposal bar's width and the Import page on a phone. */
/**
 * The screen boxes of the names and subtitles of the empty ontologies the canvas draws, as the
 * renderer places them: at each ontology's centre under the camera, 24 px above and below it and
 * 90 px to each side, the size of a name and its subtitle on screen.
 */
function emptyNameBoxes(page: Page): Promise<{ name: string; x0: number; y0: number; x1: number; y1: number }[]> {
  return page.evaluate(() => {
    type C = { name: string; x: number; y: number; hidden?: boolean };
    type N = { company: C | null; kind: string; dying: unknown };
    const { store } = (window as unknown as { __ontaix: { store: { s: { companies: C[]; nodes: N[]; cam: { x: number; y: number; s: number } } } } }).__ontaix;
    const r = (document.getElementById('brain') as HTMLCanvasElement).getBoundingClientRect();
    const { cam, companies, nodes } = store.s;
    return companies
      .filter((c) => !c.hidden && !nodes.some((n) => n.company === c && n.kind === 'concept' && !n.dying))
      .map((c) => {
        const x = r.left + r.width / 2 + (c.x - cam.x) * cam.s,
          y = r.top + r.height / 2 + (c.y - cam.y) * cam.s;
        return { name: c.name, x0: Math.max(r.left, x - 90), y0: y - 24, x1: Math.min(r.right, x + 90), y1: y + 24 };
      });
  });
}

// see decision 102
for (const vp of [
  { width: 390, height: 844 },
  { width: 360, height: 780 },
])
  for (const several of [false, true])
    test(`the No concepts block covers the name of no empty ontology at ${vp.width} px, with ${several ? 'several ontologies' : 'one ontology'}`, async ({ browser }) => {
      const ctx = await browser.newContext({ viewport: vp, isMobile: vp.width === 390, hasTouch: vp.width === 390 });
      const page = await ctx.newPage();
      try {
        await openStudio(page);
        await fontsReady(page);
        await animationsOff(page);
        if (several) {
          await addCompany(page, SECOND, SECOND_DESCRIPTION);
          await showOntology(page, HOME);
        }
        await advance(page, 5000);
        const block = (await page.getByTestId('model-empty').boundingBox()) as { x: number; y: number; width: number; height: number };
        const names = await emptyNameBoxes(page);
        expect(names.length).toBe(several ? 2 : 1);
        for (const n of names) {
          const apart = n.x1 <= block.x || n.x0 >= block.x + block.width || n.y1 <= block.y || n.y0 >= block.y + block.height;
          expect(apart, `${n.name} at ${JSON.stringify(n)}, the block at ${JSON.stringify(block)}`).toBe(true);
        }
      } finally {
        await ctx.close();
      }
    });

test.describe('the layout of the Model and of Import', () => {
  for (const vp of CONTRACT_VIEWPORTS)
    // proves: US-022/C1, NFR-UXA-04 [part]
    test(`mixed permissions and a failed Changes refresh at ${vp.width} px`, async ({ browser }) => {
      const ctx = await browser.newContext({ viewport: vp });
      const page = await ctx.newPage();
      try {
        await openStudio(page);
        await notOwner(page, true);
        await teachFirstModel(page);
        await openChanges(page);
        await expect(page.getByTestId('proposal-card').nth(1)).toBeVisible();
        await expect(page.locator('.mc-why').first()).toBeVisible();
        const reject = page.getByTestId('proposal-card').getByRole('button', { name: 'Reject', exact: true });
        await expect(reject).toHaveCount(1);
        await page.locator('#rejectAll').click();
        await advance(page, 500);
        const dialog = page.getByRole('dialog', { name: 'Reject 1 proposal?' });
        await expect(dialog).toContainText('This rejects the proposals you can decide. This cannot be undone.');
        await expect(dialog.getByRole('button', { name: 'Reject all' })).toBeInViewport({ ratio: 1 });
        await dialog.getByRole('button', { name: 'Cancel' }).click();
        await answerInPage(page, '/proposals$', { status: 500 });
        await reject.click();
        const cascade = page.getByRole('dialog').getByRole('button', { name: 'Reject', exact: true });
        if (await cascade.count()) await cascade.click();
        const error = page.getByRole('alert').filter({ hasText: 'Changes did not load' });
        await expect(error.getByRole('button', { name: 'Retry' })).toBeInViewport({ ratio: 1 });
        await expect(page.getByTestId('inspector-tab-changes')).toHaveText('Changes');
        await expect(page.getByTestId('proposal-card')).toHaveCount(0);
        await expect(page.locator('#approveAll, #rejectAll')).toHaveCount(0);
      } finally {
        await ctx.close();
      }
    });

  test('the proposal bar is up to 600 px wide at 1440 px, its field readable', async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: CONTRACT_VIEWPORTS.find((v) => v.width === 1440) });
    const page = await ctx.newPage();
    try {
      await openStudio(page);
      const bar = (await page.getByTestId('proposal-bar').boundingBox()) as { width: number };
      expect(bar.width).toBeGreaterThan(560);
      expect(bar.width).toBeLessThanOrEqual(600);
      const field = (await page.getByTestId('proposal-bar-input').boundingBox()) as { width: number };
      expect(field.width).toBeGreaterThan(280);
    } finally {
      await ctx.close();
    }
  });

  test('the inspector sheet at 1024 px lies over the toolbar: Approve all takes the click at its centre', async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: CONTRACT_VIEWPORTS.find((v) => v.width === 1024) });
    const page = await ctx.newPage();
    try {
      await openStudio(page);
      await openChanges(page);
      const top = await page.evaluate(() => {
        const r = (document.getElementById('approveAll') as HTMLElement).getBoundingClientRect();
        return document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)?.closest('#approveAll') !== null;
      });
      expect(top).toBe(true);
    } finally {
      await ctx.close();
    }
  });

  for (const vp of [CONTRACT_VIEWPORTS[0], CONTRACT_VIEWPORTS[2]])
    test(`the card of a concept stays inside the canvas and clear of the proposal bar at ${vp.width} px`, async ({ browser }) => {
      const ctx = await browser.newContext({ viewport: vp });
      const page = await ctx.newPage();
      try {
        await openStudio(page);
        await seeded(page);
        for (const label of ['Product', 'Delivery', 'Customer']) {
          await page.mouse.move(1, 1);
          await advance(page, 300);
          const [x, y] = await cellAt(page, label);
          await page.mouse.move(x, y, { steps: 4 });
          await advance(page, 600);
          const card = (await page.getByTestId('concept-card').boundingBox()) as { x: number; y: number; width: number; height: number };
          const canvas = (await page.locator('#brain').boundingBox()) as { x: number; y: number; width: number; height: number };
          const bar = (await page.getByTestId('proposal-bar').boundingBox()) as { y: number };
          expect(card.x, `${label}: left edge`).toBeGreaterThanOrEqual(canvas.x);
          expect(card.x + card.width, `${label}: right edge`).toBeLessThanOrEqual(canvas.x + canvas.width);
          expect(card.y + card.height, `${label}: above the bar`).toBeLessThanOrEqual(bar.y);
          const r = 12;
          const overConcept = x > card.x - r && x < card.x + card.width + r && y > card.y - r && y < card.y + card.height + r;
          expect(overConcept, `${label}: never over its concept`).toBe(false);
        }
      } finally {
        await ctx.close();
      }
    });

  test('Fit frames every ontology shown at 1440 px: its region and its name inside the canvas', async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: CONTRACT_VIEWPORTS[0] });
    const page = await ctx.newPage();
    try {
      await openStudio(page);
      await teachFirstModel(page);
      await addCompany(page, SECOND, SECOND_DESCRIPTION);
      await teachSecondModel(page);
      await showOntology(page, HOME);
      await advance(page, 2000);
      await page.click('[data-testid="toolbar-zoom"]');
      await page.getByRole('menuitem', { name: 'Fit' }).click();
      await advance(page, 3000);
      // Each shown ontology: its region (the hull of its concepts, padded 175 as the renderer
      // pads it) and the baseline of its name, drawn above the region, in page pixels.
      const shown = await page.evaluate(() => {
        type N = { x: number; y: number; dying?: boolean; kind: string; company: { name: string; hidden?: boolean } | null };
        const { store } = (
          window as unknown as {
            __ontaix: { store: { s: { nodes: N[]; companies: { name: string; hidden?: boolean }[]; cam: { x: number; y: number; s: number } }; renderer: { v: { W: number; H: number } } } };
          }
        ).__ontaix;
        const { s, renderer } = store;
        const box = (document.getElementById('brain') as HTMLCanvasElement).getBoundingClientRect();
        const sx = (x: number) => box.left + (x - s.cam.x) * s.cam.s + renderer.v.W / 2;
        const sy = (y: number) => box.top + (y - s.cam.y) * s.cam.s + renderer.v.H / 2;
        const pad = 175;
        const k = 1 / Math.max(s.cam.s, 0.5);
        return {
          canvas: { left: box.left, top: box.top, right: box.right, bottom: box.bottom },
          ontologies: s.companies
            .filter((c) => !c.hidden)
            .map((c) => {
              const members = s.nodes.filter((n) => n.company === c && !n.dying && n.kind !== 'source');
              if (!members.length) return { name: c.name, concepts: 0, region: null, nameAt: null };
              const xs = members.map((n) => n.x),
                ys = members.map((n) => n.y);
              const minY = Math.min(...ys);
              const cx = xs.reduce((a, x) => a + x, 0) / xs.length;
              return {
                name: c.name,
                concepts: members.length,
                region: { left: sx(Math.min(...xs) - pad), right: sx(Math.max(...xs) + pad), top: sy(minY - pad), bottom: sy(Math.max(...ys) + pad) },
                // The name's baseline, and the top of its capitals, 15 px scaled as the renderer draws it.
                nameAt: { x: sx(cx), baseline: sy(minY - pad - 8 - Math.round(18 * k)), top: sy(minY - pad - 8 - Math.round(18 * k) - Math.round(15 * k)) },
              };
            }),
        };
      });
      expect(shown.ontologies.map((o) => o.name).sort()).toEqual([HOME, SECOND].sort());
      const { canvas } = shown;
      for (const o of shown.ontologies) {
        expect(o.concepts, `${o.name} has concepts drawn`).toBeGreaterThan(0);
        const r = o.region as { left: number; right: number; top: number; bottom: number };
        const n = o.nameAt as { x: number; baseline: number; top: number };
        expect.soft(r.left, `${o.name}: region left edge`).toBeGreaterThanOrEqual(canvas.left);
        expect.soft(r.right, `${o.name}: region right edge`).toBeLessThanOrEqual(canvas.right);
        expect.soft(r.top, `${o.name}: region top edge`).toBeGreaterThanOrEqual(canvas.top);
        expect.soft(r.bottom, `${o.name}: region bottom edge`).toBeLessThanOrEqual(canvas.bottom);
        expect.soft(n.x, `${o.name}: name across`).toBeGreaterThan(canvas.left);
        expect.soft(n.x, `${o.name}: name across`).toBeLessThan(canvas.right);
        expect.soft(n.top, `${o.name}: name below the top of the canvas`).toBeGreaterThanOrEqual(canvas.top);
        expect.soft(n.baseline, `${o.name}: name above the bottom of the canvas`).toBeLessThanOrEqual(canvas.bottom);
      }
    } finally {
      await ctx.close();
    }
  });

  for (const vp of CONTRACT_VIEWPORTS)
    test(`with several ontologies shown, No concepts docks above the bar and covers no ontology name at ${vp.width} px`, async ({ browser }) => {
      const ctx = await browser.newContext({ viewport: vp });
      const page = await ctx.newPage();
      try {
        await openStudio(page);
        await fontsReady(page);
        await animationsOff(page);
        await addCompany(page, SECOND, SECOND_DESCRIPTION);
        await showOntology(page, HOME);
        await advance(page, 5000);
        const block = (await page.getByTestId('model-empty').boundingBox()) as Box;
        const bar = (await page.getByTestId('proposal-bar').boundingBox()) as Box;
        expect(block.y + block.height, 'its bottom, 16 px above the bar').toBeCloseTo(bar.y - 16, 0);
        expect(block.width, 'as wide as the bar').toBeCloseTo(bar.width, 0);
        expect(block.x + block.width / 2, 'centred with the bar').toBeCloseTo(bar.x + bar.width / 2, 0);
        for (const name of await ontologyNames(page)) {
          const apart = name.x + name.width <= block.x || name.x >= block.x + block.width || name.y + name.height <= block.y || name.y >= block.y + block.height;
          expect(apart, `${name.text} clear of No concepts`).toBe(true);
        }
      } finally {
        await ctx.close();
      }
    });

  test('with one ontology shown, No concepts stays at the top of the canvas', async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: CONTRACT_VIEWPORTS[0] });
    const page = await ctx.newPage();
    try {
      await openStudio(page);
      await fontsReady(page);
      await advance(page, 500);
      const block = (await page.getByTestId('model-empty').boundingBox()) as Box;
      const canvas = (await page.locator('#brain').boundingBox()) as Box;
      expect(block.y - canvas.y).toBeCloseTo(96, 0);
      expect(block.x + block.width / 2).toBeCloseTo(canvas.x + canvas.width / 2, 0);
    } finally {
      await ctx.close();
    }
  });

  // proves: NFR-UXA-04 [part]
  test('the count of a selection stays on one line, and the toolbar stays inside a 360 px screen', async ({ browser }) => {
    const vp = CONTRACT_VIEWPORTS[2];
    const ctx = await browser.newContext({ viewport: vp });
    const page = await ctx.newPage();
    try {
      await openStudio(page);
      await seeded(page);
      await clickCell(page, 'Product', ['Shift']);
      await clickCell(page, 'Customer', ['Shift']);
      const count = page.locator('#selBar .tb-text');
      const lineHeight = await count.evaluate((el) => parseFloat(getComputedStyle(el).lineHeight) || 18);
      expect(((await count.boundingBox()) as { height: number }).height).toBeLessThan(lineHeight * 1.5);
      for (const control of await page.locator('.editor-toolbar > *').all()) {
        const box = (await control.boundingBox()) as { x: number; width: number };
        expect(box.x + box.width).toBeLessThanOrEqual(vp.width);
      }
    } finally {
      await ctx.close();
    }
  });

  // proves: NFR-UXA-04 [part]
  test('the drop zone, Choose file and Import fit a 360 px screen', async ({ browser }) => {
    const vp = CONTRACT_VIEWPORTS.find((v) => v.width === 360) as { width: number; height: number };
    const ctx = await browser.newContext({ viewport: vp });
    const page = await ctx.newPage();
    try {
      await openStudio(page);
      await importPage(page, { name: 'sales-notes.txt', mimeType: 'text/plain', buffer: Buffer.from(NOTES, 'utf-8') });
      for (const target of [page.locator('.drop-zone'), page.locator('.drop-zone button'), page.locator('[data-page="B-08"] button:text-is("Import")')]) {
        const box = (await target.boundingBox()) as { x: number; width: number };
        expect(box.x).toBeGreaterThanOrEqual(0);
        expect(box.x + box.width).toBeLessThanOrEqual(vp.width);
      }
    } finally {
      await ctx.close();
    }
  });
});
