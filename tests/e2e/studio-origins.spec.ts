/**
 * Content enters the Studio three ways against the real API: a Builder types a sentence
 * (origin `text`), speaks one (the microphone's final transcript, origin `speech`), and imports a
 * text file and a Word document (origin `document`, with the file name, media type, sentence
 * index and position the server copied from its stored import). A Governor approves one proposal
 * of each origin in the Studio, and the audit log records the origin of each decision. The run
 * creates its organization, its members, its ontology and the concepts the sentences name
 * through the product.
 */
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import { expect, test, type Page } from '../../apps/studio/test-support/playwright';
import { approvedConcepts, call, closeContexts, createDomain, createOntology, createOrganization, superAdminPage } from './organization';

test.afterEach(({ browser }) => closeContexts(browser));

const here = dirname(fileURLToPath(import.meta.url));
const FIXTURES = resolve(here, 'fixtures');

const DOCX = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document';

/** Each sentence names an existing concept and one new one. */
const TYPED = { sentence: 'A shipment has pallets.', taught: 'Pallet' };
const SPOKEN = { transcript: 'A warehouse has loading docks', taught: 'Loading dock' };
const TEXT_FILE = { file: 'logistics.txt', taught: 'Tracking number' };
const WORD_FILE = { file: 'purchasing.docx', taught: 'Payment term' };
/** The existing concepts the four sentences name, by the domain each belongs to. */
const EXISTING_LOGISTICS = ['Shipment', 'Warehouse', 'Carrier'];
const EXISTING_SUPPLY = ['Supplier'];

interface ApiProposal {
  id: string;
  title: string;
  state: string;
  origin: 'text' | 'speech' | 'document';
  originDetail: { fileName: string; mediaType: string; sentenceIndex: number; position?: { unit: string; index: number } } | null;
}

/**
 * A stand-in for the browser's speech recognition: `start` reports the transcript the test set
 * on `window.__transcript` as one final result, the way the recogniser ends an utterance.
 */
const FAKE_SPEECH = `(() => {
  class FakeRecognition {
    constructor() { this.onstart = null; this.onresult = null; this.onerror = null; this.onend = null; }
    start() {
      setTimeout(() => {
        this.onstart && this.onstart();
        const result = [{ transcript: window.__transcript || '' }];
        result.isFinal = true;
        this.onresult && this.onresult({ results: [result] });
        this.onend && this.onend();
      }, 0);
    }
    stop() { this.onend && this.onend(); }
  }
  window.SpeechRecognition = FakeRecognition;
  window.webkitSpeechRecognition = FakeRecognition;
})();`;

async function openStudio(page: Page): Promise<void> {
  await page.goto('/?seed=7');
  await page.waitForFunction(() => document.documentElement.dataset.ontaixReady !== undefined);
  expect(await page.evaluate(() => document.documentElement.dataset.ontaixReady)).toBe('ready');
}

async function openProposals(page: Page): Promise<ApiProposal[]> {
  return (await call<{ items: ApiProposal[] }>(page, 'GET', '/proposals?pageSize=200')).items;
}

/**
 * Imports a document read sentence by sentence. A detected document is read whole first; the
 * test answers the whole-document job with `503`, so the Studio falls back to sentence by
 * sentence whether or not the stack has a model configured.
 *
 * The import has ended when the caption reads `Import finished` with a text that starts with this
 * file's name: the Studio writes that caption after the last sentence is taught and the proposals
 * are refreshed. The kicker alone is not enough, because the caption of the previous import still
 * reads `Import finished` while the next file is detected, uploaded and tried whole. Two imports in
 * a row must therefore use files of different names.
 */
async function importFile(page: Page, file: string): Promise<void> {
  await page.route('**/api/v1/import/*/extraction', (route) =>
    route.fulfill({
      status: 503,
      contentType: 'application/problem+json',
      body: JSON.stringify({ title: 'Unavailable', status: 503, code: 'unavailable', detail: 'not in this test' }),
    }),
  );
  await page.setInputFiles('#importFile', resolve(FIXTURES, file));
  await expect(page.locator('#captionText')).toContainText(`${file}:`, { timeout: 30_000 });
  await expect(page.locator('#captionKicker')).toHaveText('Import finished');
}

// Regression of issue #162: the helper must return when its own import has ended, not when the
// caption still shows the end of the previous import. The second file's upload is held for 3 s, so
// a helper that reads the previous caption returns before that upload has even answered.
test('importing a second file waits for that import to end, not for the caption of the first', async ({ browser }) => {
  const org = await createOrganization(browser, await superAdminPage(browser), ['administrator', 'builder']);
  await createOntology(org, 'Meetings', 'notes of meetings', 'Meeting notes');
  const page = org.pages.builder;
  await openStudio(page);
  await importFile(page, 'import-wait-first.txt');

  let secondUploadAnswered = false;
  await page.route('**/api/v1/import/sentences', async (route) => {
    const name = route.request().postDataBuffer()?.toString('latin1') ?? '';
    if (!name.includes('import-wait-second.txt')) return route.continue();
    await new Promise((ok) => setTimeout(ok, 3_000));
    const response = await route.fetch();
    secondUploadAnswered = true;
    await route.fulfill({ response });
  });
  await importFile(page, 'import-wait-second.txt');
  expect(secondUploadAnswered, 'the helper returned before the upload of the second file answered').toBe(true);
});

// proves: US-010/C1
test('text, speech and document imports become proposals with their origin, and one of each is approved', async ({ browser }) => {
  const org = await createOrganization(browser, await superAdminPage(browser), ['administrator', 'builder', 'governor']);
  const ontology = await createOntology(org, 'Logistics', 'shipments and suppliers', 'Logistics');
  const supply = await createDomain(org, 'Supply', '#8a6f4f');
  await approvedConcepts(org, ontology, [
    ...EXISTING_LOGISTICS.map((label) => ({ label, domainKey: ontology.domainKey })),
    ...EXISTING_SUPPLY.map((label) => ({ label, domainKey: supply })),
  ]);

  const builder = org.pages.builder;
  await builder.context().addInitScript(FAKE_SPEECH);
  await openStudio(builder);
  const row = (label: string) => builder.locator('#propList .prop', { hasText: label });

  // Typed text.
  await builder.locator('#say').fill(TYPED.sentence);
  await builder.locator('#teach').click();
  await expect(row(TYPED.taught)).toHaveCount(1);

  // Speech: the microphone's final transcript is taught as it is heard.
  await builder.evaluate((t) => ((window as unknown as { __transcript: string }).__transcript = t), SPOKEN.transcript);
  await builder.locator('#mic').click();
  await expect(row(SPOKEN.taught)).toHaveCount(1);

  // Documents: the API extracts and stores the sentences, the Studio teaches each by reference.
  await importFile(builder, TEXT_FILE.file);
  await expect(row(TEXT_FILE.taught)).toHaveCount(1);
  await importFile(builder, WORD_FILE.file);
  await expect(row(WORD_FILE.taught)).toHaveCount(1);

  const governor = org.pages.governor;
  const open = await openProposals(governor);
  const byTitle = (title: string) => {
    const found = open.filter((p) => p.title === title);
    expect(found, `one open proposal titled ${title} among ${open.map((p) => p.title).join(', ')}`).toHaveLength(1);
    return found[0];
  };
  const typed = byTitle(TYPED.taught);
  const spoken = byTitle(SPOKEN.taught);
  const fromText = byTitle(TEXT_FILE.taught);
  const fromWord = byTitle(WORD_FILE.taught);
  expect([typed.origin, typed.originDetail]).toEqual(['text', null]);
  expect([spoken.origin, spoken.originDetail]).toEqual(['speech', null]);
  expect(fromText.origin).toBe('document');
  expect(fromText.originDetail).toMatchObject({ fileName: TEXT_FILE.file, mediaType: 'text/plain', sentenceIndex: 0 });
  expect(fromWord.origin).toBe('document');
  expect(fromWord.originDetail).toMatchObject({
    fileName: WORD_FILE.file,
    mediaType: DOCX,
    sentenceIndex: 0,
    position: { unit: 'paragraph', index: 2 },
  });

  // A Governor approves one proposal of each origin from the changes panel.
  await openStudio(governor);
  for (const p of [typed, spoken, fromText, fromWord]) {
    const pending = governor.locator('#propList .prop', { hasText: p.title });
    await expect(pending).toHaveCount(1);
    await pending.locator('button.ok').click();
    await expect(pending).toHaveCount(0);
  }

  for (const p of [typed, spoken, fromText, fromWord]) {
    const decided = await call<ApiProposal>(governor, 'GET', `/proposals/${p.id}`);
    expect([decided.title, decided.state, decided.origin]).toEqual([p.title, 'approved', p.origin]);
  }
  const audit = await call<{ items: { proposalId: string | null; origin: string | null; ok: boolean }[] }>(governor, 'GET', '/audit?pageSize=200');
  const entries = audit.items;
  for (const p of [typed, spoken, fromText, fromWord])
    expect(entries.find((e) => e.proposalId === p.id && e.ok)?.origin, `audit origin of ${p.title}`).toBe(p.origin);
});
