import { api } from '../api/client';
import { ApiError, type DocumentExtraction, type ImportResult } from '../api/types';
import { store } from '../store/store';
import { importDocument, readImportedDocument } from './teach';
import { POLL_MS, readWholeDocument } from './wholeDocument';

const imported: ImportResult = {
  importId: 'imp-1',
  expiresAt: '2026-09-29T13:00:00Z',
  fileName: 'handbook.docx',
  origin: 'document',
  originDetail: { fileName: 'handbook.docx', mediaType: 'text/plain' },
  sentences: ['The plant runs production lines.'],
  skipped: 0,
};

const job = (over: Partial<DocumentExtraction>): DocumentExtraction => ({
  id: 'job-1',
  importId: 'imp-1',
  companyId: 'co-1',
  state: 'queued',
  phase: null,
  chunks: 3,
  outlineChunksDone: 0,
  sectionChunksDone: 0,
  outlineNodes: 0,
  tokensUsed: 0,
  tokenCeiling: 1_000_000,
  nodeCeiling: 2000,
  draftCount: 0,
  degraded: false,
  failureReason: null,
  cancelRequested: false,
  createdAt: '2026-09-29T12:00:00Z',
  startedAt: null,
  finishedAt: null,
  expiresAt: null,
  submittedAt: null,
  ...over,
});

describe('whole-document reading', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.useRealTimers();
  });

  it('follows the job in the caption and proposes every draft of its result', async () => {
    vi.useFakeTimers();
    vi.spyOn(api, 'listProposals').mockResolvedValue({ items: [], page: 1, pageSize: 1, total: 0 });
    vi.spyOn(api, 'startDocumentExtraction').mockResolvedValue(job({ state: 'running', phase: 'sections', outlineChunksDone: 3, sectionChunksDone: 1 }));
    vi.spyOn(api, 'getDocumentExtraction').mockResolvedValue(job({ state: 'succeeded', draftCount: 2 }));
    vi.spyOn(api, 'getDocumentExtractionResult').mockResolvedValue({
      extractionId: 'job-1',
      outline: [],
      drafts: [
        { type: 'concept', companyId: 'co-1', parentId: 'root-1', label: 'Plant', domainKey: 'production', action: 'has' },
        { type: 'concept', companyId: 'co-1', parentId: '', parentLabel: 'Plant', label: 'Line', domainKey: 'production', action: 'runs' },
      ],
      notes: [],
      unresolved: [],
    });
    const propose = vi.spyOn(api, 'proposeDocumentExtraction').mockResolvedValue([{} as never, {} as never]);
    const done = readWholeDocument(imported, 'co-1');
    await vi.advanceTimersByTimeAsync(0);
    expect(store.ui.caption).toMatchObject({ kicker: 'Reading handbook.docx', text: 'Outline 3 of 3 · sections 1 of 3' });
    await vi.advanceTimersByTimeAsync(POLL_MS);
    expect(await done).toBe('proposed');
    expect(propose).toHaveBeenCalledWith('job-1', [0, 1]);
    expect(store.ui.caption).toMatchObject({ kicker: 'Reading handbook.docx', text: '2 proposals from handbook.docx' });
  });

  it('does not request the result of a previous session’s document or reuse its file', async () => {
    const file = new File(['A report.'], 'report.txt');
    store.ui.lastImport = { file, detection: { kind: 'document', format: null, mediaType: 'text/plain' }, reading: 'whole' };
    vi.spyOn(api, 'startDocumentExtraction').mockResolvedValue(job({ state: 'succeeded', draftCount: 1 }));
    const result = vi.spyOn(api, 'getDocumentExtractionResult').mockResolvedValue({ extractionId: 'job-1', outline: [], drafts: [], notes: [], unresolved: [] });
    store.caption('Reading report.txt', 'Report details');
    store.toast2('Refused', 'report.txt');
    const reading = readWholeDocument(imported, 'co-1');
    store.nextSession();
    await reading;
    expect(result).not.toHaveBeenCalled();
    expect(store.ui.lastImport).toBeNull();
    expect(store.ui.caption).toMatchObject({ kicker: '', text: '' });
    expect(store.ui.history).toEqual([]);
    expect(store.ui.toasts).toEqual([]);
  });

  // proves: FR-CAP-13
  it('keeps the allowance warning in the summary after fallback or a rules-only sentence, with animations off', async () => {
    const before = store.s.activeCompany;
    const skip = store.s.SKIP;
    store.s.activeCompany = { sid: 'co-1' } as typeof before;
    store.s.SKIP = true;
    vi.spyOn(api, 'importSentences').mockResolvedValue(imported);
    vi.spyOn(api, 'startDocumentExtraction').mockResolvedValue(job({ state: 'failed', failureReason: 'budget_exhausted' }));
    vi.spyOn(api, 'createProposalBatch').mockResolvedValue([]);
    vi.spyOn(store, 'refreshProposals').mockResolvedValue();
    const parse = vi.spyOn(api, 'teachParse');
    try {
      for (const mode of ['document', 'sentences'] as const) {
        parse.mockResolvedValue({
          outcome: 'understood', domainKey: null, intents: [], statements: [], origin: 'document',
          originDetail: { ...imported.originDetail, sentenceIndex: 0 }, caption: 'Plant', extractor: 'rules',
          drafts: [{ type: 'concept', companyId: 'co-1', parentId: 'root-1', label: 'Plant', domainKey: 'production', action: 'has' }],
          degraded: mode === 'sentences', llmOutcome: mode === 'sentences' ? 'budget_exhausted' : 'not_triggered',
          draftNotes: [], unresolved: [], segments: [{ index: 0, span: { start: 0, end: 9 } }],
        });
        await importDocument(new File(imported.sentences, imported.fileName), mode);
        expect(store.ui.caption.kicker).toBe('Import finished');
        expect(store.ui.caption.text).toContain(imported.fileName);
        expect.soft(store.ui.caption.text, mode).toContain('The monthly model allowance is used up. Ask an administrator to raise it.');
      }
    } finally {
      store.s.activeCompany = before;
      store.s.SKIP = skip;
    }
  });

  it('keeps a failed extraction diagnostic out of the toast and history', async () => {
    vi.spyOn(api, 'startDocumentExtraction').mockResolvedValue(job({ state: 'succeeded', draftCount: 1 }));
    vi.spyOn(api, 'getDocumentExtractionResult').mockRejectedValue(
      new ApiError(403, { status: 403, code: 'forbidden', title: 'Private title', detail: 'Private result diagnostic' }),
    );
    const toast = vi.spyOn(store, 'toast2');
    await readWholeDocument(imported, 'co-1');
    expect(toast).toHaveBeenCalledWith('Refused', 'you do not have permission to import files');
    expect(store.ui.history.some((entry) => entry.text.includes('Private result'))).toBe(false);
  });

  it('keeps sentence, proposal and retry diagnostics out of the toast and history', async () => {
    const refusal = new ApiError(500, { status: 500, code: 'internal', title: 'Private title', detail: 'Private sentence diagnostic' });
    vi.spyOn(api, 'teachParse').mockRejectedValueOnce(refusal).mockResolvedValue({
      outcome: 'understood', domainKey: null, intents: [], origin: 'document', originDetail: { ...imported.originDetail, sentenceIndex: 0 },
      caption: 'Plant', extractor: 'rules', degraded: false, llmOutcome: 'not_triggered',
      drafts: [{ type: 'concept', companyId: 'co-1', parentId: 'root-1', label: 'Plant', domainKey: 'production', action: 'has' }],
      draftNotes: [], unresolved: [], segments: [{ index: 0, span: { start: 0, end: 9 } }],
    });
    const batch = vi.spyOn(api, 'createProposalBatch')
      .mockRejectedValueOnce(refusal)
      .mockRejectedValueOnce(new ApiError(429, { status: 429, code: 'rate_limited', title: 'Limited' }, 0))
      .mockRejectedValueOnce(refusal)
      .mockRejectedValueOnce(new ApiError(409, { status: 409, code: 'duplicate_label', title: 'Private sentence diagnostic' }));
    vi.spyOn(store, 'refreshProposals').mockResolvedValue();
    const toast = vi.spyOn(store, 'toast2');
    const file = new File(imported.sentences, imported.fileName);
    const skip = store.s.SKIP;
    store.s.SKIP = true;
    try {
      for (let i = 0; i < 4; i++) {
        await readImportedDocument(file, imported, 'sentences', 'co-1');
        expect.soft(toast.mock.calls[i]).toEqual(['Refused', 'try again']);
      }
      expect(batch).toHaveBeenCalledTimes(4);
      expect(store.ui.history.some((entry) => entry.text.includes('Private sentence'))).toBe(false);
      batch.mockRejectedValueOnce(new ApiError(429, { status: 429, code: 'rate_limited', title: 'Limited' }, 0))
        .mockImplementationOnce(async () => {
          store.nextSession();
          throw refusal;
        });
      await readImportedDocument(file, imported, 'sentences', 'co-1');
      expect(toast).toHaveBeenCalledTimes(4);
    } finally {
      store.s.SKIP = skip;
    }
  });

  it('reports a reading that is not available, so the import falls back to sentence by sentence', async () => {
    vi.spyOn(api, 'startDocumentExtraction').mockRejectedValue(new ApiError(403, { title: 'forbidden', status: 403, code: 'forbidden' }));
    expect(await readWholeDocument(imported, 'co-1')).toBe('unavailable');
    expect(store.ui.caption.text).toBe('Whole-document reading is not available');
  });

  it('has nothing to propose when the job found nothing grounded', async () => {
    vi.spyOn(api, 'startDocumentExtraction').mockResolvedValue(job({ state: 'failed', failureReason: 'no_drafts', finishedAt: 'x' }));
    expect(await readWholeDocument(imported, 'co-1')).toBe('nothing');
    expect(store.ui.caption.text).toBe('Nothing to propose from handbook.docx');
  });

  // proves: FR-CAP-13
  it('tells the person the monthly model allowance is used up when the cap stopped the reading', async () => {
    vi.spyOn(api, 'startDocumentExtraction').mockResolvedValue(job({ state: 'failed', failureReason: 'budget_exhausted', finishedAt: 'x' }));
    await readWholeDocument(imported, 'co-1');
    // Not the caption of a reading that is merely not available: the person learns why.
    expect(store.ui.caption.text).not.toBe('Whole-document reading is not available');
    expect(store.ui.caption.text).toMatch(/allowance|budget|cap/i);
  });
});
