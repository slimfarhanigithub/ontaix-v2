import { act, fireEvent, render } from '@testing-library/react';

import { api } from '../api/client';
import { ApiError, type ExpansionResult, type Proposal } from '../api/types';
import { addCompany, addNode, domainOf } from '../canvas/state';
import type { Company, Node } from '../canvas/types';
import { store } from '../store/store';
import { Dialog } from './Dialog';
import { Drawer } from './Drawer';
import { canExpandFromDrawer, noSuggestionsText, openExpandDialog } from './ExpandDialog';
import { Panel, branchSize } from './Panel';

const flush = () => act(() => new Promise((r) => setTimeout(r, 0)));
const PAYLOAD = '<img src=x onerror=alert(1)>';

function model(): { c: Company; sales: Node } {
  const s = store.s;
  s.nodes.length = 0;
  s.links.length = 0;
  s.companies.length = 0;
  s.DOMAINS = [];
  const c = addCompany(s, 'First line', '');
  c.sid = 'co-1';
  const sales = addNode(s, { label: 'Sales', kind: 'concept', company: c, domain: domainOf(s, 'sales', c), sid: 'c-sales' });
  return { c, sales };
}

const result: ExpansionResult = {
  expansionId: 'x-1',
  expiresAt: '2026-09-29T13:00:00Z',
  conceptId: 'c-sales',
  llmOutcome: 'used',
  degraded: false,
  drafts: [
    { type: 'concept', companyId: 'co-1', parentId: 'c-sales', label: 'After-sales', domainKey: 'sales', action: 'includes' },
    { type: 'concept', companyId: 'co-1', parentLabel: 'After-sales', label: 'Warranty', domainKey: 'sales', action: 'covers' },
    { type: 'concept', companyId: 'co-1', parentId: 'c-sales', label: PAYLOAD, domainKey: 'sales', action: 'has' },
    { type: 'relation', companyId: 'co-1', aLabel: 'Warranty', bId: 'c-sales', action: 'supports' },
  ],
  notes: [
    { confidence: 0.91, rationale: 'Service after the sale', depth: 1, requires: [] },
    { confidence: 0.8, rationale: 'Repairs under warranty', depth: 2, requires: [0] },
    { confidence: 0.5, rationale: PAYLOAD, depth: 1, requires: [] },
    { confidence: 0.7, rationale: 'Warranty supports sales', depth: null, requires: [1] },
  ],
  skipped: [{ label: 'Orders', reason: 'existing_label' }],
};

describe('Expand', () => {
  afterEach(() => {
    store.ui.dialogs = [];
    store.ui.drawerNode = null;
    store.ui.toasts = [];
    vi.restoreAllMocks();
  });

  it('is offered for approved concepts, never for pending cells', () => {
    const { c, sales } = model();
    const pending = addNode(store.s, { label: 'Maybe', kind: 'concept', company: c, parent: sales, pending: true, sid: 'c-maybe' });
    expect(canExpandFromDrawer(sales)).toBe(true);
    expect(canExpandFromDrawer(pending)).toBe(false);

    store.ui.drawerNode = sales;
    const drawer = render(<Drawer />);
    act(() => drawer.container.querySelector<HTMLButtonElement>('#drMore')?.click());
    const items = () => [...document.querySelectorAll('#drMoreMenu [role^="menuitem"]')].map((b) => b.id);
    expect(items()).toEqual(['drGrow', 'drLineage', 'drExpand', 'drRename', 'drMove', 'drDelete']);
    drawer.unmount();
    store.ui.drawerNode = pending;
    const waiting = render(<Drawer />);
    act(() => waiting.container.querySelector<HTMLButtonElement>('#drMore')?.click());
    expect(items()).toEqual(['drGrow', 'drLineage']);
    waiting.unmount();
  });

  // proves: US-025/C1
  // proves: FR-MOD-08
  it('asks Depth and Focus, then proposes every suggestion, with no list in the dialog', async () => {
    const { sales } = model();
    const expand = vi.spyOn(api, 'expandConcept').mockResolvedValue(result);
    const propose = vi.spyOn(api, 'proposeExpansion').mockResolvedValue([]);
    const { container } = render(<Dialog />);
    act(() => openExpandDialog(sales));
    expect(container.querySelector('.dlg .dh b')?.textContent).toBe('Expand Sales');
    expect([...container.querySelectorAll('#exDepth option')].map((o) => o.textContent)).toEqual(['Any depth', '1', '2', '3', '4', '5']);
    expect(container.querySelector<HTMLInputElement>('#exFocus')?.maxLength).toBe(200);

    fireEvent.change(container.querySelector('#exDepth') as HTMLSelectElement, { target: { value: '2' } });
    fireEvent.change(container.querySelector('#exFocus') as HTMLInputElement, { target: { value: 'after-sales services' } });
    fireEvent.click(container.querySelector('.dlg .df .btn.primary') as HTMLButtonElement);
    await flush();
    expect(expand).toHaveBeenCalledWith('c-sales', expect.objectContaining({ depth: 2, focus: 'after-sales services' }));
    expect(propose).toHaveBeenCalledWith('x-1', [0, 1, 2, 3]);
    expect(container.querySelector('.dlg')).toBeNull();
    expect(container.querySelector('.ex-list, .chk')).toBeNull();
  });

  it('says why when the suggestions cannot be proposed', async () => {
    const { sales } = model();
    vi.spyOn(api, 'expandConcept').mockResolvedValue(result);
    vi.spyOn(api, 'proposeExpansion').mockRejectedValue(new ApiError(410, { title: 'Gone', status: 410, code: 'expansion_expired', detail: 'the suggestions expired' }));
    const { container } = render(<Dialog />);
    act(() => openExpandDialog(sales));
    fireEvent.click(container.querySelector('.dlg .df .btn.primary') as HTMLButtonElement);
    await flush();
    expect(container.querySelector('.dlg')).toBeNull();
    expect(store.ui.toasts.map((t) => [t.strong, t.text])).toEqual([['Refused', 'the suggestions expired']]);
  });

  it('closes with a toast when nothing is suggested', async () => {
    const { sales } = model();
    vi.spyOn(api, 'expandConcept').mockResolvedValue({ ...result, expansionId: null, expiresAt: null, llmOutcome: 'refused', degraded: true, drafts: [], notes: [], skipped: [] });
    const { container } = render(<Dialog />);
    act(() => openExpandDialog(sales));
    fireEvent.click(container.querySelector('.dlg .df .btn.primary') as HTMLButtonElement);
    await flush();
    expect(container.querySelector('.dlg')).toBeNull();
    expect(store.ui.toasts.map((t) => [t.strong, t.text])).toEqual([['No suggestions', 'The model declined this request']]);
    expect(noSuggestionsText('timeout')).toBe('The model is not available');
    expect(noSuggestionsText('invalid_output')).toBe('The model is not available');
    expect(noSuggestionsText('budget_exhausted')).toBe('The model budget is spent');
    expect(noSuggestionsText('rate_limited')).toBe('The model budget is spent');
    expect(noSuggestionsText('used')).toBe('Everything suggested is already in the model');
  });

  // proves: FR-CAP-13 [part]
  it('says the model budget is spent when the monthly cap stopped Expand, and proposes nothing', async () => {
    const { sales } = model();
    vi.spyOn(api, 'expandConcept').mockResolvedValue({ ...result, expansionId: null, expiresAt: null, llmOutcome: 'budget_exhausted', degraded: true, drafts: [], notes: [], skipped: [] });
    const propose = vi.spyOn(api, 'proposeExpansion');
    const { container } = render(<Dialog />);
    act(() => openExpandDialog(sales));
    fireEvent.click(container.querySelector('.dlg .df .btn.primary') as HTMLButtonElement);
    await flush();
    expect(container.querySelector('.dlg')).toBeNull();
    expect(store.ui.toasts.map((t) => [t.strong, t.text])).toEqual([['No suggestions', 'The model budget is spent']]);
    expect(propose).not.toHaveBeenCalled();
  });
});

describe('Approve branch', () => {
  const proposal = (over: Partial<Proposal>): Proposal => ({
    id: 'p-1',
    type: 'concept',
    state: 'pending',
    title: 'After-sales',
    heading: 'New concept · Sales · suggested',
    color: '#fff',
    deps: [],
    ready: true,
    html: '<b>After-sales</b>',
    why: 'Suggested by the model · 91% · Service after the sale',
    relationIds: [],
    bindingIds: [],
    proposer: { kind: 'user' },
    origin: 'suggestion',
    originDetail: null,
    approvals: [],
    createdAt: '2026-09-29T12:00:00Z',
    ...over,
  });

  afterEach(() => {
    store.ui.proposals = [];
    vi.restoreAllMocks();
  });

  it('shows on ready concept and spec proposals with open proposals below, counting the root', () => {
    expect(branchSize(proposal({ openBelow: 3 }))).toBe(4);
    expect(branchSize(proposal({ openBelow: 0 }))).toBe(0);
    expect(branchSize(proposal({ openBelow: 2, ready: false }))).toBe(0);
    expect(branchSize(proposal({ openBelow: 2, type: 'relation' }))).toBe(0);
    expect(branchSize(proposal({ openBelow: 2, type: 'spec' }))).toBe(3);

    store.ui.proposals = [proposal({ openBelow: 2 }), proposal({ id: 'p-2', openBelow: 0 })];
    const { container } = render(<Panel />);
    const rows = [...container.querySelectorAll('.prop')];
    // `Edit` is the in-place draft edit, offered on every pending concept draft.
    expect([...rows[0].querySelectorAll('.act button')].map((b) => b.textContent)).toEqual(['Approve', 'Reject', 'Approve branch (3)', 'Edit']);
    expect(rows[1].querySelectorAll('.act button')).toHaveLength(3);
    expect(rows[0].querySelector('.top')?.textContent).toBe('New concept · Sales · suggested');
    expect(rows[0].querySelector('.why')?.textContent).toBe('Suggested by the model · 91% · Service after the sale');
  });

  it('calls again on the same root while the branch is incomplete and progressing', async () => {
    vi.spyOn(api, 'listProposals').mockResolvedValue({ items: [], page: 1, pageSize: 1, total: 0 });
    const branch = vi
      .spyOn(api, 'approveBranch')
      .mockResolvedValueOnce({ rootId: 'p-1', approved: 200, skipped: 0, remaining: 5, batches: 50, complete: false })
      .mockResolvedValueOnce({ rootId: 'p-1', approved: 5, skipped: 0, remaining: 0, batches: 1, complete: true });
    await store.approveBranch(proposal({ openBelow: 204 }));
    expect(branch).toHaveBeenCalledTimes(2);
    expect(branch).toHaveBeenLastCalledWith('p-1');
  });
});
