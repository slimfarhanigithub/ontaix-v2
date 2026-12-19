/**
 * The Model (B-10) around the canvas: the toolbar's Ontologies and Domains menus, the keys, the
 * panel of a concept in the inspector and in its card, the ⋯ menus of the inspector, Add domain
 * product and the Changes tab. Every test runs the App on the in-browser API.
 */
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';

import { App } from '../App';
import { api, API_V2_BASE } from '../api/client';
import { installMockFetch } from '../api/mock/install';
import { createMockServer } from '../api/mock/server';
import { ApiError, type Proposal } from '../api/types';
import type { Node as Cell } from '../canvas/types';
import { formatDate } from '../i18n/i18n';
import { store } from '../store/store';
import { CARD_DELAY_MS, placeCard, pointAt, resetCard } from './ConceptCard';
import { closePopover, FOLDED_KEY, openTab } from './modelUi';

beforeAll(() => {
  const ctx = new Proxy({} as CanvasRenderingContext2D, {
    get: (_t, prop) => (prop === 'canvas' ? {} : () => ({ addColorStop() {} })),
    set: () => true,
  });
  HTMLCanvasElement.prototype.getContext = (() => ctx) as unknown as typeof HTMLCanvasElement.prototype.getContext;
  const server = createMockServer();
  installMockFetch('/api/v1', server);
  installMockFetch(API_V2_BASE, server);
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.useRealTimers();
  act(() => resetCard());
  closePopover();
  openTab('details');
  store.ui.dialogs = [];
  store.ui.toasts = [];
  store.ui.drawerNode = null;
  store.ui.languageModelDown = false;
  localStorage.clear();
  history.pushState(null, '', '/');
});

const HOME = 'First line';
const HINT = 'Describe a change to this model';
const flush = () => act(() => new Promise((r) => setTimeout(r, 20)));
const page = (id: string) => document.querySelector(`[data-page="${id}"]`) as HTMLElement;
const inspector = () => screen.getByTestId('shell-inspector');

async function modelOf(name: string): Promise<void> {
  await screen.findByPlaceholderText(HINT);
  await waitFor(() => expect(page('B-10').querySelector('.ph-crumbs')?.textContent).toContain(name));
}

async function model(): Promise<void> {
  render(<App />);
  fireEvent.click(await screen.findByRole('link', { name: HOME }, { timeout: 5000 }));
  await modelOf(HOME);
}

/** A write schedules a fresh queue. Wait for the same read that enables Approve all in the inspector. */
async function approveLoadedChanges(): Promise<void> {
  await waitFor(() => expect(store.ui.proposalStatus).toBe('ready'));
  await store.approveAll();
}

/** Two approved concepts, Pump and Valve, Pump `feeds` Valve, in the first ontology. */
async function twoConcepts(): Promise<{ pump: Cell; valve: Cell }> {
  const { addNode, addLink, domainOf } = await import('../canvas/state');
  const s = store.s;
  const company = s.companies[0];
  const domain = domainOf(s, 'production', company);
  const pump = addNode(s, { label: 'Pump', kind: 'concept', company, domain, sid: 'c-pump' });
  const valve = addNode(s, { label: 'Valve', kind: 'concept', company, domain, sid: 'c-valve' });
  addLink(s, pump, valve, 'rel', 230, 'feeds');
  return { pump, valve };
}

describe('the keys of the Model', () => {
  // proves: US-007/C3 [part]
  it('S does nothing: animation is one switch of the organization', async () => {
    await model();
    const skip = vi.spyOn(store, 'toggleSkip');
    const before = store.s.SKIP;
    fireEvent.keyDown(window, { key: 's' });
    fireEvent.keyDown(window, { key: 'S' });
    expect(skip).not.toHaveBeenCalled();
    expect(store.s.SKIP).toBe(before);
  });
});

describe('the Ontologies menu of the toolbar', () => {
  it('comes first, counts the ontologies shown, and keeps the open one checked', async () => {
    await model();
    const toolbar = screen.getByRole('toolbar');
    const first = toolbar.querySelector('button') as HTMLElement;
    expect(first.getAttribute('data-testid')).toBe('toolbar-ontologies');
    expect(first.textContent).toBe('Ontologies1 shown');
    fireEvent.click(first);
    const items = within(screen.getByTestId('toolbar-ontologies-popover')).getAllByRole('menuitemcheckbox');
    expect(items.map((i) => i.textContent)).toEqual([HOME]);
    expect(items[0].getAttribute('aria-checked')).toBe('true');
    expect(items[0]).toBeDisabled();
  });

  // proves: US-025/C1
  it('draws only the open ontology, and another one once it is checked', async () => {
    await model();
    const { addCompany } = await import('../canvas/state');
    act(() => {
      const c = addCompany(store.s, 'Second line', '');
      c.sid = 'co-secondLine';
      c.hidden = true;
      store.bump();
    });
    const secondLine = store.s.companies.find((c) => c.name === 'Second line');
    expect(secondLine).toBeDefined();
    fireEvent.click(screen.getByTestId('toolbar-ontologies'));
    const box = within(screen.getByTestId('toolbar-ontologies-popover'));
    const secondItem = box.getByRole('menuitemcheckbox', { name: 'Second line' });
    act(() => {
      fireEvent.click(secondItem);
    });
    expect(secondLine?.hidden).toBe(false);
    expect(screen.getByTestId('toolbar-ontologies').textContent).toBe('Ontologies2 shown');
    fireEvent.click(within(screen.getByTestId('toolbar-ontologies-popover')).getByRole('menuitemcheckbox', { name: 'Second line' }));
    expect(secondLine?.hidden).toBe(true);
    expect(screen.getByTestId('toolbar-ontologies').textContent).toBe('Ontologies1 shown');
    act(() => {
      store.s.companies.splice(store.s.companies.indexOf(secondLine as NonNullable<typeof secondLine>), 1);
      store.s.DOMAINS = store.s.companies.flatMap((c) => c.domains);
      store.bump();
    });
  });
});

describe('the Domains menu of the toolbar', () => {
  // proves: US-025/C1
  it('checks each domain product, offers Show all, and focuses a domain product on its name; no switch, no disable all', async () => {
    await model();
    await twoConcepts();
    fireEvent.keyDown(window, { key: 'd' });
    const pop = screen.getByTestId('toolbar-domains-popover');
    expect(pop.querySelector('[role="switch"]')).toBeNull();
    expect(pop.textContent).not.toMatch(/disable all|enable all/i);
    const check = within(pop).getByRole('menuitemcheckbox', { name: 'Show Production' });
    expect(check.getAttribute('aria-checked')).toBe('true');
    fireEvent.click(check);
    const production = store.s.DOMAINS.find((d) => d.key === 'production' && d.company === store.s.companies[0]);
    expect(production?.hidden).toBe(true);
    expect(within(pop).getByRole('menuitemcheckbox', { name: 'Show Production' }).getAttribute('aria-checked')).toBe('false');
    fireEvent.click(within(pop).getByRole('menuitem', { name: 'Show all' }));
    expect(production?.hidden).toBe(false);
    fireEvent.click(within(pop).getByRole('menuitem', { name: 'Production' }));
    expect(store.s.focusDomain).toBe(production);
    expect(screen.getByTestId('toolbar-domains').textContent).toBe('DomainsProduction');
  });
});

describe('the panel of a concept (D-188)', () => {
  // proves: US-020/C2
  it('shows Concept, the name, its status and its ⋯ in the title block, its facts, then Properties and Relationships', async () => {
    await model();
    const { pump } = await twoConcepts();
    act(() => store.openDrawer(pump));
    const panel = within(inspector()).getByTestId('concept-panel');
    const title = panel.querySelector('.insp-title') as HTMLElement;
    expect(title.querySelector('span')?.textContent).toBe('Concept');
    expect(title.querySelector('h2')?.textContent).toBe('Pump');
    expect(title.querySelector('.badge')?.textContent).toBe('Approved');
    const more = title.querySelector('button.more') as HTMLElement;
    expect(more.id).toBe('drMore');
    expect(within(panel).getByTestId('property-domain-product').textContent).toBe('Domain productProduction');
    expect(within(panel).getByTestId('property-version').textContent).toMatch(/^Version\d/);
    const headings = [...panel.querySelectorAll('.cp-section .cp-head')].map((b) => b.textContent);
    expect(headings).toEqual(['Properties 0', 'Relationships 1', 'Evidence']);
    expect(within(panel).getByRole('button', { name: 'Add relationship' })).toBeInTheDocument();
    expect(within(panel).getByTestId('concept-section-relationships').querySelector('li')?.textContent).toBe('Pump feeds Valve');
  });

  // proves: US-020/C2
  it('folds a section on a click on its heading and remembers it for the next concept', async () => {
    await model();
    const { pump, valve } = await twoConcepts();
    act(() => store.openDrawer(pump));
    const heading = within(inspector()).getByRole('button', { name: /^Relationships/ });
    expect(heading.getAttribute('aria-expanded')).toBe('true');
    fireEvent.click(heading);
    expect(within(inspector()).getByTestId('concept-section-relationships').querySelector('li')).toBeNull();
    expect(JSON.parse(localStorage.getItem(FOLDED_KEY) ?? '[]')).toEqual(['relationships']);
    act(() => store.openDrawer(valve));
    expect(within(inspector()).getByRole('button', { name: /^Relationships/ }).getAttribute('aria-expanded')).toBe('false');
    fireEvent.click(within(inspector()).getByRole('button', { name: /^Relationships/ }));
  });

  // proves: US-020/C4 US-020/C7
  it('proposes a relationship from the + of Relationships, with its action and the concept it goes to', async () => {
    await model();
    const { pump } = await twoConcepts();
    act(() => store.openDrawer(pump));
    const propose = vi.spyOn(store, 'propose').mockResolvedValue({ id: 'p-1' } as Proposal);
    fireEvent.click(within(inspector()).getByRole('button', { name: 'Add relationship' }));
    const form = within(inspector()).getByTestId('relationship-form');
    fireEvent.change(within(form).getByLabelText('Action'), { target: { value: 'drives' } });
    fireEvent.change(within(form).getByLabelText('To'), { target: { value: 'c-valve' } });
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Propose' }));
    });
    expect(propose).toHaveBeenCalledWith({ type: 'relation', aId: 'c-pump', bId: 'c-valve', aLabel: 'Pump', bLabel: 'Valve', action: 'drives' });
    await waitFor(() => expect(within(inspector()).queryByTestId('relationship-form')).toBeNull());
  });

  // proves: US-025/C1
  it('holds every action on the concept in its ⋯, with the words of V2, and Delete shows the impact in place first', async () => {
    await model();
    const { pump } = await twoConcepts();
    act(() => store.openDrawer(pump));
    fireEvent.click(within(inspector()).getByRole('button', { name: 'More actions' }));
    const menu = document.getElementById('drMoreMenu') as HTMLElement;
    expect([...menu.querySelectorAll('[role^="menuitem"]')].map((b) => b.textContent)).toEqual([
      'Grow concept',
      'Lineage',
      'Expand…',
      'Rename…',
      'Move to domain product…',
      'Delete',
    ]);
    vi.spyOn(api, 'deletionImpact').mockResolvedValue({
      concepts: 1,
      descendants: 0,
      relations: 1,
      crossCompanyRelations: 0,
      bindings: 0,
      attributes: 0,
      sources: 0,
      cascadedProposals: 0,
      names: ['Pump'],
    });
    await act(async () => {
      fireEvent.click(within(menu).getByRole('menuitem', { name: 'Delete' }));
    });
    const impact = await within(inspector()).findByTestId('concept-delete-impact');
    expect(impact.querySelector('h3')?.textContent).toBe('Delete Pump');
    await waitFor(() => expect(within(impact).getByTestId('property-impact-relationships').textContent).toBe('Relationships1'));
    expect(store.ui.dialogs.length).toBe(0);
    const propose = vi.spyOn(store, 'propose').mockResolvedValue({ id: 'p-2' } as Proposal);
    fireEvent.click(within(impact).getByRole('button', { name: 'Propose' }));
    expect((await screen.findByRole('dialog', { name: 'Delete Pump?' })).textContent).toContain('Its 1 relationship go with it. This is a proposal.');
    expect(propose).not.toHaveBeenCalled();
  });

  // proves: US-020/C3 FR-MOD-07
  it('holds only the sections whose server side wave 0 delivers, in the inspector and on the card: no empty section of a later wave', async () => {
    await model();
    const { pump } = await twoConcepts();
    const later = /^(Data|Rules?|Metrics?|Process(es)?|Agents?|History|States?)\b/;
    const sections = (root: HTMLElement) => [...root.querySelectorAll<HTMLElement>('.cp-section')].map((s) => s.dataset.testid);
    const headings = (root: HTMLElement) => [...root.querySelectorAll('h2, h3, .section-title, .cp-head')].map((h) => (h.textContent ?? '').trim());

    act(() => store.openDrawer(pump));
    const panel = within(inspector()).getByTestId('concept-panel');
    expect(sections(panel)).toEqual(['concept-section-properties', 'concept-section-relationships', 'concept-section-evidence']);
    expect(headings(panel).filter((h) => later.test(h))).toEqual([]);
    expect(panel.textContent).not.toMatch(/No data|not available|coming soon/i);

    act(() => store.closeDrawer());
    vi.useFakeTimers();
    act(() => pointAt(pump, 100, 120));
    act(() => vi.advanceTimersByTime(CARD_DELAY_MS));
    const card = screen.getByTestId('concept-card');
    expect(sections(card)).toEqual(['concept-section-properties', 'concept-section-relationships', 'concept-section-evidence']);
    expect(headings(card).filter((h) => later.test(h))).toEqual([]);
  });

  // proves: FR-MOD-07
  it('reads 1 relationship on the card of a concept, the same panel without ⋯ or +', async () => {
    await model();
    const { pump } = await twoConcepts();
    vi.useFakeTimers();
    act(() => pointAt(pump, 100, 120));
    act(() => vi.advanceTimersByTime(CARD_DELAY_MS));
    const card = screen.getByTestId('concept-card');
    expect(card.textContent).not.toMatch(/relations\b/);
    expect(card.querySelector('.insp-title h2')?.textContent).toBe('Pump');
    expect(within(card).getByTestId('concept-section-relationships').querySelector('li')?.textContent).toBe('Pump feeds Valve');
    expect(card.querySelector('button.more, button.cp-add')).toBeNull();
  });
});

describe('where the card of a concept goes (UI contract 10.1)', () => {
  // proves: US-021/C2 FR-MOD-07
  it('opens on the left of a concept near the right edge, where there is more room, and never over it', () => {
    const space = { W: 1100, H: 740, x: 900, y: 300, floor: 660, height: 300 };
    const p = placeCard(space);
    expect(p.width).toBe(360);
    expect(p.left).toBeGreaterThanOrEqual(12);
    expect(p.left + p.width).toBeLessThan(space.x);
  });

  // proves: US-021/C2 FR-MOD-07
  it('stays beside the concept on the side with more room, above the proposal bar, within 60% of the canvas', () => {
    const space = { W: 1100, H: 740, x: 300, y: 620, floor: 660, height: 600 };
    const p = placeCard(space);
    expect(p.width).toBe(360);
    expect(p.left).toBeGreaterThan(space.x);
    expect(p.maxHeight).toBeLessThanOrEqual(space.H * 0.6);
    expect(p.top + Math.min(space.height, p.maxHeight)).toBeLessThanOrEqual(space.floor - 12);
    expect(p.top).toBeGreaterThanOrEqual(12);
    // A card measured short that grows once its evidence arrives scrolls before it reaches the bar.
    const grown = placeCard({ ...space, height: 120 });
    expect(grown.top + grown.maxHeight).toBeLessThanOrEqual(space.floor - 12);
  });

  it('fits a phone: inside the canvas, above or below the concept, never over it, and above the bar', () => {
    const space = { W: 360, H: 560, x: 190, y: 200, floor: 480, height: 500 };
    const p = placeCard(space);
    expect(p.left).toBeGreaterThanOrEqual(12);
    expect(p.left + p.width).toBeLessThanOrEqual(space.W - 12);
    const h = Math.min(space.height, p.maxHeight);
    expect(p.top >= space.y + 20 || p.top + h <= space.y - 20).toBe(true);
    expect(p.top + h).toBeLessThanOrEqual(space.floor - 12);
    expect(p.top).toBeGreaterThanOrEqual(12);
  });
});

describe('the ⋯ of the inspector and Add domain product', () => {
  it('draws the ⋯ of a domain product as every other ⋯, with the words of V2', async () => {
    await model();
    const row = within(inspector()).getByTestId('inspector-section-domain-products').querySelector('li') as HTMLElement;
    const more = row.querySelector('button.more') as HTMLElement;
    expect(more.closest('.model-inspector')).not.toBeNull();
    fireEvent.click(more);
    expect([...document.querySelectorAll('.dr-menu [role="menuitem"]')].map((b) => b.textContent)).toEqual(['Rename…', 'Change colour…', 'Delete…']);
  });

  // proves: US-025/C1
  it('proposes a domain product from Add domain product, with its name and the first colour no domain product uses', async () => {
    await model();
    const create = vi.spyOn(api, 'proposeCreateDomain').mockResolvedValue({ id: 'p-3' } as Proposal);
    fireEvent.click(within(inspector()).getByRole('button', { name: 'Add domain product' }));
    const form = within(inspector()).getByTestId('domain-form');
    fireEvent.change(within(form).getByLabelText('Name'), { target: { value: 'Sustainability' } });
    const colour = (within(form).getByLabelText('Colour') as HTMLInputElement).value;
    expect(colour).toMatch(/^#[0-9a-f]{6}$/);
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Propose' }));
    });
    expect(create).toHaveBeenCalledWith({ name: 'Sustainability', color: colour });
    await waitFor(() => expect(within(inspector()).queryByTestId('domain-form')).toBeNull());
  });
});

/** A pending proposal as `GET /proposals` answers it to the reader; `over` gives what the test is about. */
function proposal(over: Partial<Proposal>): Proposal {
  return {
    id: `p-${Math.random().toString(36).slice(2)}`,
    type: 'concept',
    changeKind: null,
    state: 'pending',
    title: 'Pump',
    heading: 'New concept · Production',
    color: '#c62c51',
    deps: [],
    ready: true,
    html: '<b>Pump</b> · Northwind makes Pump',
    relationIds: [],
    bindingIds: [],
    proposer: { kind: 'user', id: ME, name: 'Elena Varga' },
    origin: 'text',
    originDetail: null,
    draftedBy: 'person',
    evidence: null,
    decision: { canDecide: true, reason: null, approvers: [{ kind: 'domain_product_owners', domainProductId: 'd-1', domainProductName: 'Production' }] },
    approvals: [],
    createdAt: '2026-12-18T09:00:00Z',
    ...over,
  };
}

/** The Changes tab holding these proposals. */
async function changesOf(proposals: Proposal[]): Promise<HTMLElement[]> {
  await model();
  vi.spyOn(api, 'listProposals').mockResolvedValue({ items: proposals, page: 1, pageSize: 200, total: proposals.length });
  await act(async () => {
    await store.refreshProposals();
  });
  fireEvent.click(screen.getByTestId('inspector-tab-changes'));
  return within(inspector()).queryAllByTestId('proposal-card');
}

const ME = '00000000-0000-4000-8000-0000000000a1';

describe('the Changes tab', () => {
  // proves: US-001/C8 [part]
  it('moves focus and selection between inspector tabs with the keyboard', async () => {
    await model();
    const details = screen.getByTestId('inspector-tab-details');
    const changes = screen.getByTestId('inspector-tab-changes');
    details.focus();
    for (const [key, next] of [['ArrowRight', changes], ['ArrowRight', details], ['ArrowLeft', changes], ['Home', details], ['End', changes]] as const) {
      fireEvent.keyDown(document.activeElement!, { key });
      expect(next).toHaveFocus();
      expect(next).toHaveAttribute('aria-selected', 'true');
      expect(next).toHaveAttribute('tabindex', '0');
      expect(screen.getByRole('tabpanel')).toHaveAttribute('aria-labelledby', next.id);
    }
  });

  // proves: US-022/C1
  it('uses the entire visible queue on a partial page without rebuilding the canvas', async () => {
    const all = Array.from({ length: 205 }, (_, i) => proposal({ id: 'change-' + i }));
    all[204] = proposal({ decision: { canDecide: false, reason: 'not_approver', approvers: [] } });
    await changesOf([]);
    const scene = await api.getScene();
    const company = store.s.companies[0];
    const snapshot = vi.spyOn(api, 'getScene').mockResolvedValueOnce({ ...scene, proposals: all });
    vi.mocked(api.listProposals).mockResolvedValueOnce({ items: all.slice(0, 40), page: 1, pageSize: 40, total: all.length });
    await act(() => store.refreshProposals());
    expect(within(inspector()).getAllByTestId('proposal-card')).toHaveLength(205);
    expect(store.s.companies[0]).toBe(company);
    fireEvent.click(document.getElementById('rejectAll')!);
    const dialog = screen.getByRole('dialog', { name: 'Reject 204 proposals?' });
    expect(dialog).toBeVisible();
    expect(dialog).toHaveTextContent('This rejects the proposals you can decide. This cannot be undone.');
    await act(() => store.refreshProposals());
    expect(snapshot).toHaveBeenCalledTimes(1);
  });

  it('locks bulk decisions during a partial read and ignores its late answer after a newer refresh', async () => {
    const current = [proposal({})];
    await changesOf(current);
    const scene = await api.getScene();
    let settle!: (value: typeof scene) => void;
    const slow = new Promise<typeof scene>((resolve) => { settle = resolve; });
    vi.spyOn(api, 'getScene').mockReturnValueOnce(slow);
    vi.mocked(api.listProposals).mockResolvedValueOnce({ items: [proposal({})], page: 1, pageSize: 1, total: 2 });
    let older!: Promise<void>;
    await act(async () => { older = store.refreshProposals(); });
    expect(document.getElementById('approveAll')).toBeDisabled();
    expect(document.getElementById('rejectAll')).toBeDisabled();
    await act(() => store.refreshProposals());
    await act(async () => {
      settle({ ...scene, proposals: [proposal({}), proposal({})] });
      await older;
    });
    expect(store.ui.proposals).toEqual(current);
    expect(document.getElementById('rejectAll')).toBeEnabled();
  });

  it('offers Retry instead of incomplete or stale decisions when the full queue cannot load', async () => {
    const current = [proposal({})];
    await changesOf(current);
    vi.spyOn(api, 'getScene').mockRejectedValueOnce(new Error('internal detail'));
    vi.mocked(api.listProposals).mockResolvedValueOnce({ items: [proposal({})], page: 1, pageSize: 1, total: 2 });
    const submit = vi.spyOn(api, 'approveAll').mockResolvedValue({ approved: 0, rejected: 0, remaining: 0, rounds: 0 });
    await act(() => store.refreshProposals());
    const changes = within(inspector());
    expect(changes.getByRole('alert')).toHaveTextContent('Changes did not load');
    expect(changes.queryByText('internal detail')).toBeNull();
    expect(changes.queryByTestId('proposal-card')).toBeNull();
    expect(changes.queryByTestId('changes-empty')).toBeNull();
    expect(screen.getByTestId('inspector-tab-changes')).toHaveTextContent(/^Changes$/);
    await act(() => store.approveAll());
    expect(submit).not.toHaveBeenCalled();
    fireEvent.click(changes.getByRole('button', { name: 'Retry' }));
    expect(await changes.findByTestId('proposal-card')).toHaveAttribute('data-proposal-id', current[0].id);
    expect(screen.getByTestId('inspector-tab-changes')).toHaveTextContent(/^Changes1$/);
    expect(document.getElementById('approveAll')).toBeEnabled();
  });

  it('requires a new confirmation after the reviewed queue changes', async () => {
    await changesOf([proposal({})]);
    const submit = vi.spyOn(api, 'rejectAll').mockResolvedValue({ approved: 0, rejected: 1, remaining: 0, rounds: 0 });
    fireEvent.click(document.getElementById('rejectAll')!);
    const dialog = screen.getByRole('dialog', { name: 'Reject 1 proposal?' });
    vi.mocked(api.listProposals).mockResolvedValueOnce({ items: [proposal({})], page: 1, pageSize: 40, total: 1 });
    await act(() => store.refreshProposals());
    await act(async () => { fireEvent.click(within(dialog).getByRole('button', { name: 'Reject all' })); });
    expect(submit).not.toHaveBeenCalled();
    expect(store.ui.toasts.at(-1)?.text).toContain('Review the changes again');
  });

  for (const action of ['approveAll', 'rejectAll'] as const) {
    it(`${action} sends open rows including blocked ones, then refreshes on conflict without resubmitting`, async () => {
      const current = [
        proposal({ id: 'one', revision: 3 }),
        proposal({ id: 'two', state: 'half_approved', ready: false, decision: { canDecide: false, reason: 'not_approver', approvers: [] } }),
        proposal({ id: 'closed', state: 'rejected' }),
      ];
      await changesOf(current);
      const refreshed = [proposal({ id: 'one', revision: 4 })];
      vi.mocked(api.listProposals).mockResolvedValueOnce({ items: refreshed, page: 1, pageSize: 40, total: refreshed.length });
      const submit = vi.spyOn(api, action).mockRejectedValueOnce(
        new ApiError(409, { status: 409, code: 'proposal_queue_changed', title: 'Conflict', detail: 'internal detail' }),
      );
      const announcer = document.getElementById('toasts2')!;
      expect(screen.getByTestId('proposal-bar-history')).not.toBeVisible();
      expect(announcer).toHaveAttribute('aria-live', 'polite');
      expect(announcer).toHaveAttribute('aria-relevant', 'additions');
      await act(() => store[action](current));
      expect(announcer).toHaveTextContent('The list has changed. Review the changes again.');
      expect(submit).toHaveBeenCalledTimes(1);
      expect(submit).toHaveBeenCalledWith({ reviewed: [
        { id: 'one', revision: 3, state: 'pending', canDecide: true, ready: true },
        { id: 'two', revision: 0, state: 'half_approved', canDecide: false, ready: false },
      ] });
      expect(store.ui.toasts.at(-1)?.text).toBe('The list has changed. Review the changes again.');
      expect(store.ui.proposals).toEqual(refreshed);
      expect(store.ui.proposalStatus).toBe('ready');
    });
  }

  it('refuses Approve all when a different list replaced the rendered cards before the click', async () => {
    const rendered = [proposal({})];
    await changesOf(rendered);
    const submit = vi.spyOn(api, 'approveAll').mockResolvedValue({ approved: 0, rejected: 0, remaining: 0, rounds: 0 });
    vi.mocked(api.listProposals).mockResolvedValueOnce({ items: [proposal({})], page: 1, pageSize: 40, total: 1 });
    await act(() => store.refreshProposals());
    await act(() => store.approveAll(rendered));
    expect(submit).not.toHaveBeenCalled();
    expect(store.ui.toasts.at(-1)?.text).toContain('Review the changes again');
  });

  it('says No changes waiting with nothing to decide, and Approve all stays disabled', async () => {
    const cards = await changesOf([]);
    expect(cards).toHaveLength(0);
    const empty = within(inspector()).getByTestId('changes-empty');
    expect(empty.querySelector('h3')?.textContent).toBe('No changes waiting');
    expect(empty.querySelector('p')?.textContent).toBe('What the bar, an import or a person proposes waits here for approval.');
    expect(document.getElementById('approveAll')).toBeDisabled();
    expect(document.getElementById('rejectAll')).toBeDisabled();
  });

  // proves: US-022/C1
  it('reads the origin line from draftedBy: Drafted by AI, Proposed by, From a file, and none when it is null', async () => {
    const cards = await changesOf([
      proposal({ title: 'A', draftedBy: 'model' }),
      proposal({ title: 'B', draftedBy: 'person' }),
      proposal({ title: 'C', draftedBy: 'file', origin: 'ontology_import', evidence: { kind: 'file', fileName: 'plant.owl' } }),
      proposal({ title: 'D', draftedBy: null }),
    ]);
    expect(cards.map((c) => c.querySelector('.mc-origin')?.textContent ?? null)).toEqual(['Drafted by AI', 'Proposed by Elena Varga', 'From plant.owl', null]);
    expect(cards[0].querySelector('.mc-origin')?.classList.contains('badge')).toBe(true);
    expect(cards.every((c) => c.querySelector('.mc-type')?.textContent === 'Concept')).toBe(true);
  });

  // proves: US-022/C1
  it('shows the evidence sentence in quotation marks, with the file and its place for a document, and no row without evidence', async () => {
    const cards = await changesOf([
      proposal({ title: 'A', evidence: { kind: 'sentence', sentence: 'A customer places orders.' } }),
      proposal({ title: 'B', origin: 'document', evidence: { kind: 'sentence', sentence: 'Pumps feed valves.', fileName: 'plant.docx', position: { unit: 'paragraph', index: 2 } } }),
      proposal({ title: 'C', evidence: null }),
    ]);
    expect(cards.map((c) => c.querySelector('.mc-evidence')?.textContent ?? null)).toEqual([
      '“A customer places orders.”',
      '“Pumps feed valves.” plant.docx · paragraph 2',
      null,
    ]);
  });

  // proves: US-022/C2, US-022/C3, US-022/C4
  it('reads the actions from decision: Approve and Reject, four-eyes with its line, and who approves when the person may not', async () => {
    const cards = await changesOf([
      proposal({ title: 'A' }),
      proposal({ title: 'B', decision: { canDecide: false, reason: 'four_eyes', approvers: [] } }),
      proposal({ title: 'C', state: 'half_approved', approvals: [{ ordinal: 1, userId: ME, approvedAt: '2026-12-18T09:05:00Z' }], decision: { canDecide: false, reason: 'four_eyes', approvers: [] } }),
      proposal({ title: 'D', decision: { canDecide: false, reason: 'not_approver', approvers: [{ kind: 'domain_product_owners', domainProductId: 'd-2', domainProductName: 'Sales' }] } }),
      proposal({ title: 'E', type: 'change', changeKind: 'resolve_conflict', decision: { canDecide: false, reason: 'governor_needed', approvers: [{ kind: 'governors' }] } }),
    ]);
    const titles = ['A', 'B', 'C', 'D', 'E'];
    const ids = new Map(store.ui.proposals.map((p) => [p.title, p.id]));
    const byTitle = (i: number) => cards.find((c) => c.getAttribute('data-proposal-id') === ids.get(titles[i])) as HTMLElement;
    expect(within(byTitle(0)).getByRole('button', { name: 'Approve' })).not.toBeDisabled();
    expect(within(byTitle(0)).getByRole('button', { name: 'Reject' })).toBeInTheDocument();
    expect(within(byTitle(1)).getByRole('button', { name: 'Approve' })).toBeDisabled();
    expect(byTitle(1).querySelector('.mc-why')?.textContent).toBe('Another person approves your own proposal.');
    expect(byTitle(2).querySelector('.mc-why')?.textContent).toBe('You gave the first approval. Another person gives the second.');
    for (const i of [3, 4]) {
      expect(byTitle(i).querySelector('.act')).toBeNull();
      expect(byTitle(i).querySelector('button.more')).toBeNull();
    }
    expect(byTitle(3).querySelector('.mc-why')?.textContent).toBe('Owners of Sales approve this.');
    expect(byTitle(4).querySelector('.mc-why')?.textContent).toBe('Governors approve this.');
    expect(document.getElementById('approveAll')).not.toBeNull();
  });

  it('holds no Approve all and no Reject all when no card is the person’s to decide, and drops what is decided', async () => {
    const cards = await changesOf([
      proposal({ title: 'D', decision: { canDecide: false, reason: 'not_approver', approvers: [{ kind: 'domain_product_owners', domainProductId: 'd-2', domainProductName: 'Sales' }] } }),
      proposal({ title: 'X', state: 'approved', decision: { canDecide: false, reason: 'decided', approvers: [] } }),
    ]);
    expect(cards).toHaveLength(1);
    expect(document.getElementById('approveAll')).toBeNull();
    expect(document.getElementById('rejectAll')).toBeNull();
  });

  // proves: US-022/C1
  it('shows a change of definition as Definition, the concept, Before and After in full, and Definition removed', async () => {
    const change = (before: string | null, after: string | null) => ({ kind: 'edit_definition' as const, conceptId: 'c-pump', conceptLabel: 'Pump', before, after });
    const cards = await changesOf([
      proposal({ title: 'A', type: 'change', changeKind: 'edit_definition', html: 'Define <b>Pump</b>', change: change(null, 'A machine that moves fluids.') }),
      proposal({ title: 'B', type: 'change', changeKind: 'edit_definition', html: 'Define <b>Pump</b>', change: change('A machine that moves fluids.', 'A machine that moves fluids by pressure.') }),
      proposal({ title: 'C', type: 'change', changeKind: 'edit_definition', html: 'Clear', change: change('A machine that moves fluids.', null) }),
    ]);
    const read = (c: HTMLElement) => ({
      type: c.querySelector('.mc-type')?.textContent,
      concept: c.querySelector('.mc-definition b')?.textContent,
      rows: [...c.querySelectorAll('.mc-definition .props > div')].map((r) => [r.querySelector('dt')?.textContent, r.querySelector('dd')?.textContent]),
    });
    expect(cards.map(read)).toEqual([
      { type: 'Definition', concept: 'Pump', rows: [['Before', 'No definition'], ['After', 'A machine that moves fluids.']] },
      { type: 'Definition', concept: 'Pump', rows: [['Before', 'A machine that moves fluids.'], ['After', 'A machine that moves fluids by pressure.']] },
      { type: 'Definition', concept: 'Pump', rows: [['Before', 'A machine that moves fluids.'], ['After', 'Definition removed']] },
    ]);
    expect(cards.every((c) => !c.querySelector('.what'))).toBe(true);
  });

  // proves: US-022/C1 [part]
  it('keeps a definition change whose definition moved on open, says so under Before and After, and disables its Approve until the list is read again', async () => {
    const change = { kind: 'edit_definition' as const, conceptId: 'c-pump', conceptLabel: 'Pump', before: null, after: 'A machine that moves fluids.' };
    const p = proposal({ type: 'change', changeKind: 'edit_definition', html: 'Define <b>Pump</b>', change });
    const [card] = await changesOf([p]);
    vi.spyOn(api, 'approve').mockRejectedValue(new ApiError(409, { title: 'Conflict', status: 409, code: 'definition_changed', detail: 'the definition changed' }));
    await act(async () => {
      fireEvent.click(within(card).getByRole('button', { name: 'Approve' }));
      await new Promise((r) => setTimeout(r, 20));
    });
    const now = within(inspector()).getByTestId('proposal-card');
    const line = now.querySelector('.mc-definition .mc-stale') as HTMLElement;
    expect(line.textContent).toBe('The definition changed after this proposal. Reject it, then propose again from the current definition.');
    const rows = now.querySelector('.mc-definition .props') as HTMLElement;
    expect(rows.compareDocumentPosition(line) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(within(now).getByRole('button', { name: 'Approve' })).toBeDisabled();
    expect(within(now).getByRole('button', { name: 'Reject' })).not.toBeDisabled();
    expect(store.ui.toasts).toEqual([]);
    await act(async () => {
      await store.refreshProposals();
    });
    const read = within(inspector()).getByTestId('proposal-card');
    expect(read.querySelector('.mc-stale')).toBeNull();
    expect(within(read).getByRole('button', { name: 'Approve' })).not.toBeDisabled();
  });

  // proves: US-020/C7 [part]
  it('shows a change of property as Property, the concept, Before and After with name and type in full, and Property removed', async () => {
    const change = (kind: 'edit_property' | 'remove_property', after: { name: string; type: 'text' | 'number' | 'date' | 'id' } | null) => ({
      kind,
      conceptId: 'c-pump',
      conceptLabel: 'Pump',
      attributeId: 'a-diameter',
      before: { name: 'diameter', type: 'number' as const },
      after,
    });
    const cards = await changesOf([
      proposal({ title: 'A', type: 'change', changeKind: 'edit_property', html: 'Change', change: change('edit_property', { name: 'bore', type: 'text' }) }),
      proposal({ title: 'B', type: 'change', changeKind: 'remove_property', html: 'Remove', change: change('remove_property', null) }),
    ]);
    const read = (c: HTMLElement) => ({
      type: c.querySelector('.mc-type')?.textContent,
      concept: c.querySelector('.mc-property b')?.textContent,
      rows: [...c.querySelectorAll('.mc-property .props > div')].map((r) => [r.querySelector('dt')?.textContent, r.querySelector('dd')?.textContent]),
    });
    expect(cards.map(read)).toEqual([
      { type: 'Property', concept: 'Pump', rows: [['Before', 'diameter · Number'], ['After', 'bore · Text']] },
      { type: 'Property', concept: 'Pump', rows: [['Before', 'diameter · Number'], ['After', 'Property removed']] },
    ]);
    expect(cards.every((c) => !c.querySelector('.what'))).toBe(true);
  });

  // proves: US-020/C7 [part]
  it('keeps a property change whose property moved on open, says so under Before and After, and disables its Approve until the list is read again', async () => {
    const change = { kind: 'edit_property' as const, conceptId: 'c-pump', conceptLabel: 'Pump', attributeId: 'a-diameter', before: { name: 'diameter', type: 'number' as const }, after: { name: 'bore', type: 'number' as const } };
    const p = proposal({ type: 'change', changeKind: 'edit_property', html: 'Change', change });
    const [card] = await changesOf([p]);
    vi.spyOn(api, 'approve').mockRejectedValue(new ApiError(409, { title: 'Conflict', status: 409, code: 'property_changed', detail: 'the property changed' }));
    await act(async () => {
      fireEvent.click(within(card).getByRole('button', { name: 'Approve' }));
      await new Promise((r) => setTimeout(r, 20));
    });
    const now = within(inspector()).getByTestId('proposal-card');
    const line = now.querySelector('.mc-property .mc-stale') as HTMLElement;
    expect(line.textContent).toBe('The property changed after this proposal. Reject it, then propose again from the current property.');
    const rows = now.querySelector('.mc-property .props') as HTMLElement;
    expect(rows.compareDocumentPosition(line) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(within(now).getByRole('button', { name: 'Approve' })).toBeDisabled();
    expect(within(now).getByRole('button', { name: 'Reject' })).not.toBeDisabled();
    expect(store.ui.toasts).toEqual([]);
    await act(async () => {
      await store.refreshProposals();
    });
    const read = within(inspector()).getByTestId('proposal-card');
    expect(read.querySelector('.mc-stale')).toBeNull();
    expect(within(read).getByRole('button', { name: 'Approve' })).not.toBeDisabled();
  });

  // proves: US-022/C1
  it('keeps the row of erased evidence and says so, never an empty quotation', async () => {
    const cards = await changesOf([proposal({ evidence: { kind: 'sentence', erased: true } })]);
    const row = cards[0].querySelector('.mc-evidence') as HTMLElement;
    expect(row.textContent).toBe('Erased with the personal data of its author');
    expect(row.classList.contains('mc-erased')).toBe(true);
  });
});

describe('the draft source of what the bar proposes', () => {
  // proves: FR-CAP-01 [part]
  it('sends back each draft of the parse result with its draft source unchanged, and the server records the drafter and the sentence', async () => {
    await model();
    const company = store.s.companies[0];
    const sentence = 'Northwind Industries operates plants.';
    const parse = vi.spyOn(api, 'teachParse');
    const batch = vi.spyOn(api, 'createProposalBatch');
    const { teach } = await import('../teach/teach');
    await act(async () => {
      await teach(sentence);
    });
    const result = await (parse.mock.results[0].value as Promise<{ drafts: { draftSource?: { ref: string; sentence: string } }[] }>);
    const sent = batch.mock.calls[0][0];
    expect(result.drafts.length).toBeGreaterThan(0);
    expect(sent.map((d) => d.draftSource)).toEqual(result.drafts.map((d) => d.draftSource));
    expect(sent.every((d) => d.draftSource?.sentence === sentence)).toBe(true);
    const made = (await api.listProposals()).items.find((p) => p.title === 'Plant' && p.companyId === company.sid);
    expect(made?.draftedBy).toBe('person');
    expect(made?.evidence).toEqual({ kind: 'sentence', sentence });
  });

  it('refuses a draft source whose sentence differs or whose record was used, and the bar shows the refusal', async () => {
    await model();
    const company = store.s.companies[0];
    const parsed = await api.teachParse({ companyId: company.sid as string, text: 'Northwind Industries runs warehouses.', origin: 'text' });
    const draft = parsed.drafts[0];
    const other = { ...draft, draftSource: { ref: draft.draftSource?.ref as string, sentence: 'Something else.' } };
    await expect(api.createProposalBatch([other], null)).rejects.toMatchObject({ status: 422, problem: { code: 'draft_sentence_mismatch' } });
    await api.createProposalBatch([draft], null);
    await expect(api.createProposalBatch([draft], null)).rejects.toMatchObject({ status: 409, problem: { code: 'draft_ref_used' } });
    const lost = { ...draft, draftSource: { ref: '00000000-0000-4000-8000-00000000dead', sentence: draft.draftSource?.sentence as string } };
    await expect(api.createProposalBatch([lost], null)).rejects.toMatchObject({ status: 422, problem: { code: 'draft_ref_invalid' } });

  });

  // proves: FR-CAP-01 [part]
  it('answers each refused draft in the bar, the sentence kept for a new draft, and Open to Changes for a draft already proposed', async () => {
    await model();
    const field = () => screen.getByTestId('proposal-bar-input') as HTMLInputElement;
    const kicker = () => document.getElementById('captionKicker')?.textContent;
    const caption = () => store.ui.history.at(-1)?.text;
    const batch = vi.spyOn(api, 'createProposalBatch');
    for (const [status, code, line] of [
      [422, 'draft_ref_expired', 'This draft has expired. Send the sentence again.'],
      [422, 'draft_ref_invalid', 'This draft cannot be proposed. Send the sentence again.'],
      [422, 'draft_sentence_mismatch', 'This draft no longer matches its sentence. Send the sentence again.'],
    ] as const) {
      batch.mockRejectedValueOnce(new ApiError(status, { title: 'Refused', status, code, detail: 'refused by the API' }));
      const sentence = `First line operates ${code.replace(/_/g, ' ')} sites.`;
      fireEvent.change(field(), { target: { value: sentence } });
      await act(async () => {
        fireEvent.submit(screen.getByTestId('proposal-bar'));
        await new Promise((r) => setTimeout(r, 50));
      });
      expect(caption()).toBe(line);
      expect(kicker()).toBe('Refused');
      expect(field().value).toBe(sentence);
      expect(screen.queryByTestId('proposal-bar-open')).toBeNull();
    }
    batch.mockRejectedValueOnce(new ApiError(409, { title: 'Refused', status: 409, code: 'draft_ref_used', detail: 'refused by the API' }));
    fireEvent.change(field(), { target: { value: 'First line operates depots.' } });
    await act(async () => {
      fireEvent.submit(screen.getByTestId('proposal-bar'));
      await new Promise((r) => setTimeout(r, 50));
    });
    expect(caption()).toBe('This draft is already proposed.');
    expect(field().value).toBe('');
    fireEvent.click(screen.getByTestId('proposal-bar-open'));
    expect(screen.getByTestId('inspector-tab-changes').getAttribute('aria-selected')).toBe('true');
  });
});

describe('the definition, the properties and the evidence of a concept', () => {
  /** An approved concept of the first ontology, made through the API, and its cell. */
  async function approvedConcept(label: string, definition?: string): Promise<Cell> {
    const company = store.s.companies[0];
    await act(async () => {
      await api.createProposal({ type: 'concept', companyId: company.sid as string, parentId: company.sid as string, label, domainKey: 'sales', action: 'makes', ...(definition ? { definition } : {}) });
      await approveLoadedChanges();
    });
    await flush();
    const n = store.s.nodes.find((x) => x.label === label && !x.dying);
    if (!n) throw new Error(`no cell ${label}`);
    return n;
  }

  // proves: US-020/C2 US-020/C4
  it('shows the definition, or No definition, and proposes a new one in place', async () => {
    await model();
    const gear = await approvedConcept('Gear', 'A toothed wheel.');
    act(() => store.openDrawer(gear));
    expect(within(inspector()).getByTestId('concept-definition').textContent).toBe('A toothed wheel.');
    expect(within(inspector()).getByRole('button', { name: 'Edit definition' })).toBeInTheDocument();
    const belt = await approvedConcept('Belt');
    act(() => store.openDrawer(belt));
    const none = within(inspector()).getByTestId('concept-definition');
    expect(none.textContent).toBe('No definition');
    expect(none.classList.contains('cp-none')).toBe(true);
    const propose = vi.spyOn(store, 'propose');
    fireEvent.click(within(inspector()).getByRole('button', { name: 'Add definition' }));
    const form = within(inspector()).getByTestId('definition-form');
    fireEvent.change(within(form).getByLabelText('Definition'), { target: { value: 'A loop that carries goods.' } });
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Propose' }));
    });
    expect(propose).toHaveBeenCalledWith({ type: 'change', changeKind: 'edit_definition', payload: { conceptId: belt.sid, definition: 'A loop that carries goods.' } });
    await waitFor(() => expect(within(inspector()).queryByTestId('definition-form')).toBeNull());
    expect(belt.definition ?? null).toBeNull();
  });

  // proves: US-022/C1 [part]
  it('serves a change of definition with the concept, before and after, and refuses it once the definition moved on', async () => {
    await model();
    const gear = await approvedConcept('Sprocket', 'A toothed wheel.');
    const propose = (definition: string | null) =>
      api.createProposal({ type: 'change', changeKind: 'edit_definition', payload: { conceptId: gear.sid as string, definition } });
    const first = await propose('A wheel with teeth that drives a chain.');
    expect(first.change).toEqual({ kind: 'edit_definition', conceptId: gear.sid, conceptLabel: 'Sprocket', before: 'A toothed wheel.', after: 'A wheel with teeth that drives a chain.' });
    expect(first.conceptId).toBe(gear.sid);
    const cleared = await propose(null);
    expect(cleared.change?.after).toBeNull();
    await api.approve(cleared.id, cleared.revision ?? 0);
    await expect(api.approve(first.id, first.revision ?? 0)).rejects.toMatchObject({ status: 409, problem: { code: 'definition_changed' } });
    // Approve all leaves that one open and approves the rest.
    const other = await api.createProposal({ type: 'concept', companyId: store.s.companies[0].sid as string, parentId: store.s.companies[0].sid as string, label: 'Chain', domainKey: 'sales', action: 'has' });
    await api.approveAll();
    const open = (await api.listProposals()).items.map((p) => p.id);
    expect(open).toContain(first.id);
    expect(open).not.toContain(other.id);
  });

  // proves: US-020/C4 US-020/C7
  it('proposes a declared property from the + of Properties, with a name and a type but never a reference', async () => {
    await model();
    const valve = await approvedConcept('Gate valve');
    act(() => store.openDrawer(valve));
    const propose = vi.spyOn(store, 'propose');
    fireEvent.click(within(inspector()).getByRole('button', { name: 'Add property' }));
    const form = within(inspector()).getByTestId('property-form');
    const type = within(form).getByLabelText('Type') as HTMLSelectElement;
    expect([...type.options].map((o) => o.value)).toEqual(['text', 'number', 'date', 'id']);
    fireEvent.change(within(form).getByLabelText('Name'), { target: { value: 'Diameter' } });
    fireEvent.change(type, { target: { value: 'number' } });
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Propose' }));
    });
    expect(propose).toHaveBeenCalledWith({ type: 'attr', conceptId: valve.sid, name: 'Diameter', attributeType: 'number' });
    await waitFor(() => expect(within(inspector()).queryByTestId('property-form')).toBeNull());
    const made = (await api.listProposals()).items.find((p) => p.title === 'Gate valve.diameter');
    expect(made?.draftedBy).toBe('person');
  });

  // proves: US-022/C6
  // proves: NFR-PRV-05 [part]
  it('labels the proposal a model drafted Drafted by AI in Changes until a person approves it, and a proposal a person typed never', async () => {
    await model();
    const flywheel = await approvedConcept('Flywheel');
    const company = store.s.companies[0];
    const expansion = await api.expandConcept(flywheel.sid as string, { depth: 1, maxChildren: 1 });
    expect(expansion.drafts.length).toBeGreaterThan(0);
    const [suggested] = await api.proposeExpansion(expansion.expansionId as string, [0]);
    expect(suggested.draftedBy).toBe('model');
    const typed = await api.createProposal({ type: 'concept', companyId: company.sid as string, parentId: company.sid as string, label: 'Crank', domainKey: 'sales', action: 'has' });
    await act(async () => {
      await store.refreshProposals();
    });
    fireEvent.click(screen.getByTestId('inspector-tab-changes'));
    const card = (id: string) => within(inspector()).queryAllByTestId('proposal-card').find((c) => c.getAttribute('data-proposal-id') === id);
    expect(card(suggested.id)?.querySelector('.mc-origin')?.textContent).toBe('Drafted by AI');
    expect(card(typed.id)?.querySelector('.mc-origin')?.textContent).toBe('Proposed by Elena Varga');

    await act(async () => {
      fireEvent.click(within(card(suggested.id) as HTMLElement).getByRole('button', { name: 'Approve' }));
    });
    await waitFor(() => expect(card(suggested.id)).toBeUndefined());
    expect((await api.listProposals()).items.map((p) => p.id)).not.toContain(suggested.id);
    expect(within(inspector()).queryAllByText('Drafted by AI')).toHaveLength(0);
    expect(card(typed.id)?.querySelector('.mc-origin')?.textContent).toBe('Proposed by Elena Varga');
  });

  // proves: FR-MOD-06 [part]
  // proves: US-020/C2
  it('lists in Evidence each proposal that created or changed the concept, with its origin line and its evidence', async () => {
    await model();
    const company = store.s.companies[0];
    const { teach } = await import('../teach/teach');
    await act(async () => {
      await teach('Northwind Industries employs welders.');
      await approveLoadedChanges();
    });
    await flush();
    const welder = store.s.nodes.find((x) => x.label === 'Welder' && x.company === company && !x.dying) as Cell;
    act(() => store.openDrawer(welder));
    const section = within(inspector()).getByTestId('concept-section-evidence');
    await waitFor(() => expect(section.querySelectorAll('li').length).toBe(1));
    const row = section.querySelector('li') as HTMLElement;
    expect(row.querySelector('.mc-origin')?.textContent).toBe('Proposed by Elena Varga');
    expect(row.querySelector('.mc-evidence')?.textContent).toBe('“Northwind Industries employs welders.”');
  });
});

describe('the focus in the proposal bar', () => {
  // proves: US-001/C8
  it('leaves the ring of the field to the pill', async () => {
    await model();
    expect(screen.getByTestId('proposal-bar-input').getAttribute('data-focus-ring')).toBe('none');
  });
});

describe('the canvas of the Model without a cell for the ontology', () => {
  // proves: US-025/C3
  it('draws the concepts of the ontology and no cell that stands for the ontology', async () => {
    await model();
    expect(store.s.companies[0].name).toBe(HOME);
    expect(store.s.nodes.filter((n) => !n.dying && n.kind !== 'concept').map((n) => `${n.kind} ${n.label}`)).toEqual([]);
    expect(store.s.nodes.some((n) => n.label === HOME)).toBe(false);
  });

  // proves: US-025/C6
  it('draws a proposed concept with no parent at once, lighter, in its domain product and from no cell', async () => {
    await model();
    const company = store.s.companies[0];
    await act(async () => {
      await api.createProposal({ type: 'concept', companyId: company.sid as string, parentId: company.sid as string, label: 'Gasket', domainKey: 'sales', action: 'has' });
    });
    await flush();
    const gasket = store.s.nodes.find((n) => n.label === 'Gasket' && !n.dying);
    expect(gasket).toBeDefined();
    expect(gasket?.kind).toBe('concept');
    expect(gasket?.pending).toBe(true);
    expect(gasket?.parent ?? null).toBeNull();
    expect(gasket?.split ?? null).toBeNull();
    expect(gasket?.domain?.key).toBe('sales');
    expect(gasket?.company).toBe(company);
    expect(store.s.links.filter((l) => l.a === gasket || l.b === gasket)).toEqual([]);
  });
});

describe('Expand from the ⋯ of a concept', () => {
  // proves: US-025/C1
  it('puts every suggestion in Changes as a proposal Drafted by AI and opens Changes', async () => {
    await model();
    const company = store.s.companies[0];
    await act(async () => {
      await api.createProposal({ type: 'concept', companyId: company.sid as string, parentId: company.sid as string, label: 'Turbine', domainKey: 'sales', action: 'has' });
      await approveLoadedChanges();
    });
    await flush();
    const turbine = store.s.nodes.find((n) => n.label === 'Turbine' && !n.dying) as Cell;
    const propose = vi.spyOn(api, 'proposeExpansion');
    act(() => store.openDrawer(turbine));
    fireEvent.click(within(inspector()).getByRole('button', { name: 'More actions' }));
    fireEvent.click(screen.getByRole('menuitem', { name: 'Expand…' }));
    const dialog = await screen.findByRole('dialog');
    await act(async () => {
      fireEvent.click(within(dialog).getByRole('button', { name: 'Suggest' }));
      await new Promise((r) => setTimeout(r, 50));
    });
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull());
    expect(propose).toHaveBeenCalledTimes(1);
    const [, indexes] = propose.mock.calls[0];
    expect(indexes.length).toBeGreaterThan(0);
    expect(indexes).toEqual(indexes.map((_, i) => i));
    await waitFor(() => expect(screen.getByTestId('inspector-tab-changes').getAttribute('aria-selected')).toBe('true'));
    const cards = within(inspector()).getAllByTestId('proposal-card');
    expect(cards.filter((c) => c.querySelector('.mc-origin')?.textContent === 'Drafted by AI')).toHaveLength(indexes.length);
  });
});

describe('a relationship row of the panel of a concept', () => {
  // proves: US-020/C4 US-020/C7
  it('opens the relationship form on the row, and proposes its new action or its removal through the API of the relationship', async () => {
    await model();
    const { pump } = await twoConcepts();
    const link = store.s.links.find((l) => l.a === pump && l.label === 'feeds');
    if (!link) throw new Error('no link');
    link.sid = 'r-feeds';
    const edit = vi.spyOn(api, 'proposeEditRelation').mockResolvedValue({ id: 'p-edit' } as Proposal);
    const remove = vi.spyOn(api, 'proposeRemoveRelation').mockResolvedValue({ id: 'p-remove' } as Proposal);
    act(() => store.openDrawer(pump));
    const section = within(inspector()).getByTestId('concept-section-relationships');
    fireEvent.click(within(section).getByRole('button', { name: 'Pump feeds Valve' }));
    const form = within(section).getByTestId('relationship-form');
    // Decision 101: Delete relationship first in the foot, secondary in --danger, set apart from Propose and Cancel.
    const foot = [...(form.querySelector('.in-place-actions') as HTMLElement).querySelectorAll('button')];
    expect(foot.map((b) => b.textContent)).toEqual(['Delete relationship', 'Propose', 'Cancel']);
    expect(foot[0].classList.contains('cp-delete')).toBe(true);
    expect(foot[0].classList.contains('primary')).toBe(false);
    const action = within(form).getByLabelText('Action') as HTMLInputElement;
    const to = within(form).getByLabelText('To') as HTMLSelectElement;
    expect(action.value).toBe('feeds');
    expect([...to.options].map((o) => o.textContent)).toEqual(['Valve']);
    expect(to.disabled).toBe(true);
    expect(within(form).getByRole('button', { name: 'Propose' })).toBeDisabled();

    fireEvent.change(action, { target: { value: 'supplies' } });
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Propose' }));
    });
    expect(edit).toHaveBeenCalledWith('r-feeds', { action: 'supplies' });
    await waitFor(() => expect(within(section).queryByTestId('relationship-form')).toBeNull());

    fireEvent.click(within(section).getByRole('button', { name: 'Pump feeds Valve' }));
    await act(async () => {
      fireEvent.click(within(within(section).getByTestId('relationship-form')).getByRole('button', { name: 'Delete relationship' }));
    });
    expect(remove).toHaveBeenCalledWith('r-feeds');
    await waitFor(() => expect(within(section).queryByTestId('relationship-form')).toBeNull());
  });

  it('keeps the rows of the card read only', async () => {
    await model();
    const { pump } = await twoConcepts();
    vi.useFakeTimers();
    act(() => pointAt(pump, 100, 120));
    act(() => vi.advanceTimersByTime(CARD_DELAY_MS));
    const card = screen.getByTestId('concept-card');
    expect(within(card).getByTestId('concept-section-relationships').querySelector('button')).toBeNull();
  });
});

describe('a property row of the panel of a concept (decision 103)', () => {
  type Kind = 'declared' | 'read' | 'taught';
  /** An approved concept with one approved property of each kind asked for, made through the API. */
  async function withProperties(label: string, kinds: Kind[]): Promise<Cell> {
    const company = store.s.companies[0];
    await act(async () => {
      await api.createProposal({ type: 'concept', companyId: company.sid as string, parentId: company.sid as string, label, domainKey: 'sales', action: 'makes' });
      await approveLoadedChanges();
    });
    await flush();
    const n = store.s.nodes.find((x) => x.label === label && !x.dying);
    if (!n?.sid) throw new Error(`no cell ${label}`);
    await act(async () => {
      for (const kind of kinds) {
        if (kind === 'declared') await api.createProposal({ type: 'attr', conceptId: n.sid as string, name: 'diameter', attributeType: 'number' });
        if (kind === 'read') await api.createProposal({ type: 'attr', conceptId: n.sid as string, name: 'weight', attributeType: 'number', col: 'items.weight', fill: 90 });
        if (kind === 'taught') await api.createProposal({ type: 'attr', conceptId: n.sid as string, name: 'colour', attributeType: 'text', value: 'grey' });
      }
      await approveLoadedChanges();
    });
    await flush();
    return n;
  }

  const section = () => within(inspector()).getByTestId('concept-section-properties');
  const openRow = (name: string) => {
    fireEvent.click(within(section()).getByRole('button', { name }));
    return within(section()).getByTestId('property-edit-form');
  };

  // proves: US-020/C2 US-020/C7
  it('opens the form of a declared property on its row, with Name, Type editable, and Remove property first in the foot', async () => {
    await model();
    const n = await withProperties('Impeller', ['declared']);
    act(() => store.openDrawer(n));
    const form = openRow('diameter');
    expect((within(form).getByLabelText('Name') as HTMLInputElement).value).toBe('diameter');
    const type = within(form).getByLabelText('Type') as HTMLSelectElement;
    expect(type.value).toBe('number');
    expect([...type.options].map((o) => o.value)).toEqual(['text', 'number', 'date', 'id']);
    const foot = [...(form.querySelector('.in-place-actions') as HTMLElement).querySelectorAll('button')];
    expect(foot.map((b) => b.textContent)).toEqual(['Remove property', 'Propose', 'Cancel']);
    expect(foot[0].classList.contains('cp-delete')).toBe(true);
    expect(foot[0].classList.contains('primary')).toBe(false);
    expect(within(form).getByRole('button', { name: 'Propose' })).toBeDisabled();
    fireEvent.click(within(form).getByRole('button', { name: 'Cancel' }));
    expect(within(section()).queryByTestId('property-edit-form')).toBeNull();
  });

  // proves: US-020/C4 US-020/C7
  it('proposes a new name and type as edit_property, and the property stays as it is until approval', async () => {
    await model();
    const n = await withProperties('Rotor', ['declared']);
    const attributeId = n.attrs[0].sid;
    act(() => store.openDrawer(n));
    const create = vi.spyOn(api, 'createProposal');
    const form = openRow('diameter');
    fireEvent.change(within(form).getByLabelText('Name'), { target: { value: 'Bore' } });
    fireEvent.change(within(form).getByLabelText('Type'), { target: { value: 'text' } });
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Propose' }));
    });
    expect(create).toHaveBeenCalledWith({ type: 'change', changeKind: 'edit_property', payload: { attributeId, propertyName: 'Bore', attributeType: 'text' } });
    await waitFor(() => expect(within(section()).queryByTestId('property-edit-form')).toBeNull());
    expect(n.attrs.map((a) => [a.name, a.type])).toEqual([['diameter', 'number']]);
    const made = (await api.listProposals()).items.find((p) => p.changeKind === 'edit_property');
    expect(made?.change).toEqual({ kind: 'edit_property', conceptId: n.sid, conceptLabel: 'Rotor', attributeId, before: { name: 'diameter', type: 'number' }, after: { name: 'bore', type: 'text' } });
    await act(async () => {
      await approveLoadedChanges();
    });
    await flush();
    expect(n.attrs.map((a) => [a.name, a.type])).toEqual([['bore', 'text']]);
  });

  // proves: US-020/C7 [part]
  it('sends only what changed: a new type alone, or a new name alone', async () => {
    await model();
    const n = await withProperties('Stator', ['declared']);
    const attributeId = n.attrs[0].sid;
    act(() => store.openDrawer(n));
    const create = vi.spyOn(api, 'createProposal').mockResolvedValue({ id: 'p-x' } as Proposal);
    let form = openRow('diameter');
    fireEvent.change(within(form).getByLabelText('Type'), { target: { value: 'id' } });
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Propose' }));
    });
    expect(create).toHaveBeenLastCalledWith({ type: 'change', changeKind: 'edit_property', payload: { attributeId, attributeType: 'id' } });
    form = openRow('diameter');
    fireEvent.change(within(form).getByLabelText('Name'), { target: { value: 'Bore' } });
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Propose' }));
    });
    expect(create).toHaveBeenLastCalledWith({ type: 'change', changeKind: 'edit_property', payload: { attributeId, propertyName: 'Bore' } });
  });

  // proves: US-020/C7
  it('shows the type of a property read from a source or taught as text, and proposes its name only', async () => {
    await model();
    const n = await withProperties('Casing', ['read', 'taught']);
    act(() => store.openDrawer(n));
    for (const [name, type] of [
      ['weight', 'Number'],
      ['colour', 'Text'],
    ]) {
      const form = openRow(name);
      expect(within(form).queryByRole('combobox')).toBeNull();
      expect(within(form).getByTestId('property-type').textContent).toBe(type);
      fireEvent.click(within(form).getByRole('button', { name: 'Cancel' }));
    }
    const create = vi.spyOn(api, 'createProposal');
    const form = openRow('weight');
    fireEvent.change(within(form).getByLabelText('Name'), { target: { value: 'mass' } });
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Propose' }));
    });
    expect(create).toHaveBeenCalledWith({ type: 'change', changeKind: 'edit_property', payload: { attributeId: n.attrs[0].sid, propertyName: 'mass' } });
  });

  // proves: US-020/C4 US-020/C7
  it('proposes the removal as remove_property, and the property stays until approval', async () => {
    await model();
    const n = await withProperties('Spindle', ['declared']);
    const attributeId = n.attrs[0].sid;
    act(() => store.openDrawer(n));
    const create = vi.spyOn(api, 'createProposal');
    const removeForm = openRow('diameter');
    await act(async () => {
      fireEvent.click(within(removeForm).getByRole('button', { name: 'Remove property' }));
    });
    expect(create).toHaveBeenCalledWith({ type: 'change', changeKind: 'remove_property', payload: { attributeId } });
    await waitFor(() => expect(within(section()).queryByTestId('property-edit-form')).toBeNull());
    expect(n.attrs.map((a) => a.name)).toEqual(['diameter']);
    const made = (await api.listProposals()).items.find((p) => p.changeKind === 'remove_property');
    expect(made?.change).toEqual({ kind: 'remove_property', conceptId: n.sid, conceptLabel: 'Spindle', attributeId, before: { name: 'diameter', type: 'number' }, after: null });
    await act(async () => {
      await approveLoadedChanges();
    });
    await flush();
    expect(n.attrs).toEqual([]);
  });

  // proves: US-020/C7 [part]
  it('keeps a property in use in the form, on --danger-soft, with its uses as text and Open to Changes', async () => {
    await model();
    const n = await withProperties('Nozzle', ['declared']);
    act(() => store.openDrawer(n));
    const removeForm = openRow('diameter');
    await act(async () => {
      fireEvent.click(within(removeForm).getByRole('button', { name: 'Remove property' }));
    });
    await waitFor(() => expect(within(section()).queryByTestId('property-edit-form')).toBeNull());
    const form = openRow('diameter');
    fireEvent.change(within(form).getByLabelText('Name'), { target: { value: 'bore' } });
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Propose' }));
    });
    const refusal = within(section()).getByTestId('property-in-use');
    expect(refusal.classList.contains('mc-stale')).toBe(true);
    expect(refusal.querySelector('p')?.textContent).toBe('diameter is in use and cannot change yet.');
    // Each use is named from its proposal and the catalogue, never from the problem's message.
    await waitFor(() => expect([...refusal.querySelectorAll('li .cp-use')].map((x) => x.textContent)).toEqual(['Property removal · diameter']));
    expect(refusal.textContent).not.toContain('Nozzle.diameter');
    expect(within(section()).getByTestId('property-edit-form')).toBeInTheDocument();
    expect(store.ui.toasts).toEqual([]);
    const removal = (await api.listProposals()).items.find((p) => p.changeKind === 'remove_property') as Proposal;
    fireEvent.click(within(refusal.querySelector('li') as HTMLElement).getByRole('button', { name: 'Open' }));
    expect(screen.getByTestId('inspector-tab-changes').getAttribute('aria-selected')).toBe('true');
    await waitFor(() => expect(document.querySelector(`[data-testid="proposal-card"][data-proposal-id="${removal.id}"]`)).not.toBeNull());
  });

  // proves: US-020/C7 [part]
  it('reads a use that is not among the proposals it holds, and never shows the message of the refusal', async () => {
    await model();
    const n = await withProperties('Flange', ['declared']);
    act(() => store.openDrawer(n));
    const attributeId = n.attrs[0].sid as string;
    const open = await api.createProposal({ type: 'change', changeKind: 'edit_property', payload: { attributeId, propertyName: 'bore' } });
    await flush();
    // The Studio has not read the list since: the use is read by its id.
    store.ui.proposals = store.ui.proposals.filter((p) => p.id !== open.id);
    const read = vi.spyOn(api, 'getProposal');
    const canary = 'SERVER SENTENCE Flange.diameter';
    vi.spyOn(api, 'createProposal').mockRejectedValue(
      new ApiError(409, { title: 'Conflict', status: 409, code: 'property_in_use', detail: canary, errors: [{ field: `proposal:${open.id}`, message: canary }] }),
    );
    const removeForm = openRow('diameter');
    await act(async () => {
      fireEvent.click(within(removeForm).getByRole('button', { name: 'Remove property' }));
    });
    const refusal = within(section()).getByTestId('property-in-use');
    await waitFor(() => expect([...refusal.querySelectorAll('li .cp-use')].map((x) => x.textContent)).toEqual(['Property change · diameter']));
    expect(read).toHaveBeenCalledWith(open.id);
    expect(section().textContent).not.toContain(canary);
  });

  // proves: US-020/C7 [part]
  it('says beside Name that the concept has a property of that name', async () => {
    await model();
    const n = await withProperties('Valve body', ['declared', 'taught']);
    act(() => store.openDrawer(n));
    const form = openRow('diameter');
    fireEvent.change(within(form).getByLabelText('Name'), { target: { value: 'Colour' } });
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Propose' }));
    });
    const name = within(form).getByLabelText('Name');
    expect(name.getAttribute('aria-invalid')).toBe('true');
    const error = form.querySelector('.field-error') as HTMLElement;
    expect(error.textContent).toBe('A property named colour exists on Valve body.');
    expect(name.getAttribute('aria-describedby')).toBe(error.id);
    expect(store.ui.toasts).toEqual([]);
  });

  it('keeps a proposed property and the rows of the card read only', async () => {
    await model();
    const n = await withProperties('Seal', []);
    await act(async () => {
      await api.createProposal({ type: 'attr', conceptId: n.sid as string, name: 'width', attributeType: 'number' });
    });
    await flush();
    act(() => store.openDrawer(n));
    expect(within(section()).queryByRole('button', { name: 'width' })).toBeNull();
    const { pump } = await twoConcepts();
    pump.attrs = [{ sid: 'a-1', name: 'flow', type: 'number', col: '', fill: 0, state: 'approved', declared: true }];
    vi.useFakeTimers();
    act(() => pointAt(pump, 100, 120));
    act(() => vi.advanceTimersByTime(CARD_DELAY_MS));
    const card = screen.getByTestId('concept-card');
    expect(within(card).getByTestId('concept-section-properties').querySelector('button')).toBeNull();
  });
});

describe('the in-browser API on property changes (decision 103)', () => {
  async function conceptWith(label: string, attr: { name: string; attributeType: 'number' | 'text'; col?: string; fill?: number }): Promise<{ conceptId: string; attributeId: string }> {
    const company = store.s.companies[0];
    const c = await api.createProposal({ type: 'concept', companyId: company.sid as string, parentId: company.sid as string, label, domainKey: 'sales', action: 'makes' });
    await api.approveAll();
    const conceptId = c.conceptId as string;
    const a = await api.createProposal({ type: 'attr', conceptId, ...attr });
    await api.approveAll();
    return { conceptId, attributeId: a.attributeId as string };
  }

  // proves: US-020/C7 [part]
  it('refuses a second change of one property with its use, a change to the same values, a type for a read property and a taken name', async () => {
    await model();
    const { attributeId } = await conceptWith('Hopper', { name: 'volume', attributeType: 'number' });
    const edit = (payload: Record<string, unknown>) => api.createProposal({ type: 'change', changeKind: 'edit_property', payload: { attributeId, ...payload } });
    const first = await edit({ propertyName: 'capacity' });
    expect(first.attributeId).toBe(attributeId);
    await expect(api.createProposal({ type: 'change', changeKind: 'remove_property', payload: { attributeId } })).rejects.toMatchObject({
      status: 409,
      problem: { code: 'property_in_use', errors: [{ field: `proposal:${first.id}`, message: first.title }] },
    });
    await api.reject(first.id);
    await expect(edit({ propertyName: 'Volume', attributeType: 'number' })).rejects.toMatchObject({ status: 422, problem: { code: 'validation_failed' } });

    const read = await conceptWith('Silo', { name: 'level', attributeType: 'number', col: 'silo.level', fill: 80 });
    await expect(api.createProposal({ type: 'change', changeKind: 'edit_property', payload: { attributeId: read.attributeId, attributeType: 'text' } })).rejects.toMatchObject({
      status: 422,
      problem: { code: 'validation_failed' },
    });
    const other = await api.createProposal({ type: 'attr', conceptId: read.conceptId, name: 'height', attributeType: 'number' });
    await api.approve(other.id, 0);
    await expect(api.createProposal({ type: 'change', changeKind: 'edit_property', payload: { attributeId: read.attributeId, propertyName: 'Height' } })).rejects.toMatchObject({
      status: 409,
      problem: { code: 'duplicate_label' },
    });
  });

  // proves: US-020/C4 [part]
  it('stores the name of a declared property in lower case, as the API does', async () => {
    await model();
    const { conceptId, attributeId } = await conceptWith('Pallet', { name: 'Unit Price', attributeType: 'number' });
    const scene = await api.getScene();
    const node = scene.nodes.find((x) => x.id === conceptId);
    expect(node && 'attributes' in node ? node.attributes.map((a) => [a.id, a.name]) : null).toEqual([[attributeId, 'unit price']]);
  });

  // proves: US-020/C7 [part]
  it('applies a rename and a removal on approval, and refuses at approval a change whose property is gone', async () => {
    await model();
    const { conceptId, attributeId } = await conceptWith('Tank', { name: 'depth', attributeType: 'number' });
    const rename = await api.createProposal({ type: 'change', changeKind: 'edit_property', payload: { attributeId, propertyName: 'Height', attributeType: 'text' } });
    expect(rename.change).toMatchObject({ before: { name: 'depth', type: 'number' }, after: { name: 'height', type: 'text' } });
    await api.approve(rename.id, 0);
    const scene = async () => {
      const node = (await api.getScene()).nodes.find((x) => x.id === conceptId);
      return node && 'attributes' in node ? node.attributes.map((a) => [a.name, a.type]) : null;
    };
    expect(await scene()).toEqual([['height', 'text']]);
    const removal = await api.createProposal({ type: 'change', changeKind: 'remove_property', payload: { attributeId } });
    await api.approve(removal.id, 0);
    expect(await scene()).toEqual([]);

    const sump = await conceptWith('Sump', { name: 'depth', attributeType: 'number' });
    const late = await api.createProposal({ type: 'change', changeKind: 'remove_property', payload: { attributeId: sump.attributeId } });
    const gone = await api.createProposal({ type: 'change', changeKind: 'delete_concept', payload: { conceptId: sump.conceptId } });
    await api.approve(gone.id, 0);
    await expect(api.approve(late.id, 0)).rejects.toMatchObject({ status: 409, problem: { code: 'property_changed' } });
    expect((await api.listProposals()).items.map((p) => p.id)).toContain(late.id);
  });
});

describe('the outcome of a proposal in Evidence', () => {
  // proves: US-022/C6
  it('adds Approved and its date after the origin line once a person approved, and Rejected and its date once rejected', async () => {
    await model();
    const company = store.s.companies[0];
    const made = await api.createProposal({ type: 'concept', companyId: company.sid as string, parentId: company.sid as string, label: 'Bearing', domainKey: 'sales', action: 'has' });
    await act(async () => {
      await approveLoadedChanges();
    });
    await flush();
    const bearing = store.s.nodes.find((n) => n.label === 'Bearing' && !n.dying) as Cell;
    const change = await api.createProposal({ type: 'change', changeKind: 'edit_definition', payload: { conceptId: bearing.sid as string, definition: 'A part that carries a shaft.' } });
    await api.reject(change.id);
    const evidence = (await api.listConceptEvidence(bearing.sid as string)).items;
    const decided = (id: string) => formatDate(evidence.find((e) => e.proposalId === id)?.decidedAt as string);
    act(() => store.openDrawer(bearing));
    const section = within(inspector()).getByTestId('concept-section-evidence');
    await waitFor(() => expect(section.querySelectorAll('li').length).toBe(2));
    const lines = [...section.querySelectorAll('li .cp-origin')].map((l) => l.textContent);
    expect(lines).toEqual([`Proposed by Elena Varga · Rejected ${decided(change.id)}`, `Proposed by Elena Varga · Approved ${decided(made.id)}`]);
  });

  it('says nothing of the outcome while the proposal is open', async () => {
    await model();
    const company = store.s.companies[0];
    await api.createProposal({ type: 'concept', companyId: company.sid as string, parentId: company.sid as string, label: 'Shaft', domainKey: 'sales', action: 'has' });
    await flush();
    const shaft = store.s.nodes.find((n) => n.label === 'Shaft' && !n.dying) as Cell;
    act(() => store.openDrawer(shaft));
    const section = within(inspector()).getByTestId('concept-section-evidence');
    await waitFor(() => expect(section.querySelectorAll('li').length).toBe(1));
    expect(section.querySelector('li .cp-origin')?.textContent).toBe('Proposed by Elena Varga');
  });
});

describe('the language model unavailable', () => {
  it('puts the line of the state under the toolbar while the language model does not answer', async () => {
    await model();
    expect(screen.queryByTestId('model-unavailable')).toBeNull();
    act(() => {
      store.ui.languageModelDown = true;
      store.bump();
    });
    expect(screen.getByTestId('model-unavailable').textContent).toBe('The language model is unavailable. Proposals by hand still work.');
    const picture = screen.getByTestId('editor-picture');
    expect(screen.getByTestId('model-unavailable').compareDocumentPosition(picture) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });
});

describe('bulk decisions in Changes', () => {
  it('clears proposals and decision flags when the organization changes', () => {
    const stale = proposal({ type: 'change', changeKind: 'edit_definition' });
    store.ui.proposals = [stale];
    store.ui.definitionChanged = new Set([stale.id]);
    store.ui.propertyChanged = new Set([stale.id]);
    store.nextSession();
    expect(store.ui.proposals).toEqual([]);
    expect(store.ui.definitionChanged.size).toBe(0);
    expect(store.ui.propertyChanged.size).toBe(0);
  });

  for (const result of ['success', 'failure']) {
    it(`discards a late full proposal read after switching organizations on ${result}`, async () => {
      const scene = await api.getScene();
      const items = [proposal({})];
      vi.spyOn(api, 'listProposals').mockResolvedValueOnce({ items, page: 1, pageSize: 1, total: 2 });
      let resolve!: (value: typeof scene) => void;
      let reject!: (reason: Error) => void;
      const snapshot = vi.spyOn(api, 'getScene').mockReturnValueOnce(new Promise((done, fail) => {
        resolve = done;
        reject = fail;
      }));
      const pending = store.refreshProposals();
      await waitFor(() => expect(snapshot).toHaveBeenCalledTimes(1));
      store.nextSession();
      if (result === 'failure') reject(new Error('previous organization'));
      else resolve({ ...scene, proposals: items });
      await pending;
      expect(store.ui.proposals).toEqual([]);
      expect(store.ui.proposalStatus).toBe('ready');
      expect(store.ui.toasts).toEqual([]);
    });
  }

  it('reports the rejection caused by an approval even when nothing remains open', async () => {
    vi.spyOn(api, 'approveAll').mockResolvedValueOnce({ approved: 1, rejected: 1, remaining: 0, rounds: 1 });
    await store.approveAll();
    expect(store.ui.caption).toMatchObject({ kicker: 'Changes', text: 'Approved: 1 · Rejected: 1' });
  });

  for (const [kind, field] of [['edit_definition', 'definitionChanged'], ['edit_property', 'propertyChanged']] as const) {
    it(`excludes a stale ${kind} from approval and still allows rejection or a different ready proposal`, async () => {
      const stale = proposal({ type: 'change', changeKind: kind });
      const cards = await changesOf([stale]);
      const previous = store.ui[field];
      try {
        act(() => {
          store.ui[field] = new Set([stale.id]);
          store.bump();
        });
        expect(within(cards[0]).getByRole('button', { name: 'Approve' })).toBeDisabled();
        expect(document.getElementById('rejectAll')).toBeEnabled();
        expect(document.getElementById('approveAll')).toBeDisabled();
        act(() => {
          store.ui.proposals = [stale, proposal({ title: 'Valve' })];
          store.bump();
        });
        expect(document.getElementById('approveAll')).toBeEnabled();
      } finally {
        store.ui[field] = previous;
      }
    });
  }

  it('keeps a reset available for an individual decision only', async () => {
    const [reset] = await changesOf([proposal({ type: 'change', changeKind: 'reset_model' })]);
    expect(within(reset).getByRole('button', { name: 'Approve' })).toBeEnabled();
    expect(document.getElementById('approveAll')).toBeDisabled();
    expect(document.getElementById('rejectAll')).toBeEnabled();
  });

  for (const [action, label] of [['approveAll', 'Approved'], ['rejectAll', 'Rejected']] as const) {
    for (const outcome of ['success', 'refusal']) {
      it(`discards a late ${action} ${outcome} after switching organizations`, async () => {
        const call = vi.spyOn(api, action);
        if (outcome === 'success') call.mockResolvedValueOnce({ approved: 1, rejected: 2, remaining: 0, rounds: 1 });
        else call.mockRejectedValueOnce(new ApiError(403, { title: 'Denied', status: 403, code: 'forbidden', detail: 'previous organization' }));
        const pending = store[action]();
        store.nextSession();
        await pending;
        expect(store.ui.caption.text).toBe('');
        expect(store.ui.history).toEqual([]);
        expect(store.ui.toasts).toEqual([]);
      });
    }

    it(`reports only the confirmed count for ${action}, even with an older server caption`, async () => {
      const call = vi.spyOn(api, action);
      for (const [count, remaining] of [[0, 0], [0, 1], [1, 2]]) {
        call.mockResolvedValueOnce({
          approved: action === 'approveAll' ? count : 0,
          rejected: action === 'rejectAll' ? count : 0,
          remaining, rounds: 1, caption: 'All done',
        });
        await store[action]();
        expect(store.ui.caption).toMatchObject({ kicker: 'Changes', text: `${label}: ${count}` });
      }
    });
  }
});
