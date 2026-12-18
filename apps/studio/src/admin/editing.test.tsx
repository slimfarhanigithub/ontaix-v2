import { act, fireEvent, render } from '@testing-library/react';

import { api } from '../api/client';
import type { DeletionImpact, Proposal, TenantDomain } from '../api/types';
import { DOMAIN_TEMPLATES } from '../canvas/constants';
import { addCompany, addNode, domainOf } from '../canvas/state';
import type { Company, Node } from '../canvas/types';
import { Dialog } from '../shell/Dialog';
import { store } from '../store/store';
import { bulkWhat, deleteDomainDialog, editDomainDialog, newDomainDialog, removeCompanyDialog } from './actions';
import { impactText } from './conceptDeletion';
import { openAddCompany } from '../shell/AddCompany';
import { Companies, DomainProducts, Entities, NewDomainProduct } from './pages/ModelPages';

const flush = () => act(() => new Promise((r) => setTimeout(r, 0)));

const settings = {
  voice: true,
  importDocs: true,
  liveTeaching: true,
  everyoneTeaches: false,
  approvalRequired: true as const,
  twoApprovers: false,
  autoAttrs: false,
  notifyOwners: true,
  multiCompany: true,
  companyCreation: true,
  crossCompany: true,
  animations: true,
  coverageDefault: false,
  legend: true,
  readOnlyConnectors: true as const,
  refresh: '15 min' as const,
  agentAccess: true,
  costCap: true,
  llmMonthlyTokenCap: 2_000_000,
  ocrMonthlyPageCap: 1000,
};

const templates = (): TenantDomain[] =>
  DOMAIN_TEMPLATES.map((t, position) => ({ key: t.key, name: t.name, owner: t.owner, color: t.color, defaultColor: t.color, template: true, position, revision: 0 }));

function model(): { a: Company; b: Company; plant: Node; line: Node; valve: Node } {
  const s = store.s;
  s.nodes.length = 0;
  s.links.length = 0;
  s.companies.length = 0;
  s.DOMAINS = [];
  s.selected.clear();
  store.ui.domains = templates();
  store.ui.settings = { ...settings };
  store.ui.appearance = { colors: {}, accent: '#3fb8a9', source: '#d6bd8a', defaults: { colors: {}, accent: '#3fb8a9', source: '#d6bd8a' } };
  const a = addCompany(s, 'Northwind Industries', '');
  a.sid = 'co-1';
  const production = domainOf(s, 'production', a);
  if (production) production.sid = 'dp-1';
  const plant = addNode(s, { label: 'Plant', kind: 'concept', company: a, domain: production, parent: a.root ?? undefined, sid: 'c-plant' });
  const line = addNode(s, { label: 'Line', kind: 'concept', company: a, domain: production, parent: plant, sid: 'c-line' });
  const b = addCompany(s, 'Aurora Valves', 'valves');
  b.sid = 'co-2';
  const bProduction = domainOf(s, 'production', b);
  if (bProduction) bProduction.sid = 'dp-2';
  const valve = addNode(s, { label: 'Valve', kind: 'concept', company: b, domain: bProduction, parent: b.root ?? undefined, sid: 'c-valve' });
  return { a, b, plant, line, valve };
}

const change = (kind: string): Proposal => ({ id: 'p9', type: 'change', changeKind: kind, state: 'pending', title: kind }) as unknown as Proposal;

const impact = (extra: Partial<DeletionImpact> = {}): DeletionImpact => ({
  concepts: 3,
  descendants: 2,
  relations: 5,
  crossCompanyRelations: 1,
  bindings: 2,
  attributes: 4,
  sources: 1,
  cascadedProposals: 2,
  names: ['A', 'B', 'C', 'D', 'E'],
  ...extra,
});

describe('deletion impact text', () => {
  it('names everything that goes, in the style of concept deletion', () => {
    expect(impactText(impact(), true)).toBe(
      'Its 3 concepts (A, B, C, D, E), 2 descendants, 5 relations (1 across companies), 1 source, 2 bindings and 4 attributes go with it. 2 open proposals are rejected with them. This proposes a change for approval.',
    );
    expect(impactText(impact({ concepts: 1, descendants: 0, relations: 1, crossCompanyRelations: 0, bindings: 0, attributes: 1, cascadedProposals: 1, names: ['Valve'] }), false)).toBe(
      'Its 1 concept (Valve), 0 descendants, 1 relation, 0 bindings and 1 attribute go with it. 1 open proposal is rejected with them. This proposes a change for approval.',
    );
    expect(impactText(impact({ concepts: 8, descendants: 1, names: ['A', 'B', 'C', 'D', 'E', 'F'], cascadedProposals: 0 }), false)).toBe(
      'Its 8 concepts (A, B, C, D, E, F and 3 more), 1 descendant, 5 relations (1 across companies), 2 bindings and 4 attributes go with it. This proposes a change for approval.',
    );
    expect(impactText(impact({ concepts: 0, descendants: 0, names: [], relations: 0, crossCompanyRelations: 0, bindings: 0, attributes: 0, sources: 0, cascadedProposals: 0 }), true)).toBe(
      'Its 0 concepts, 0 descendants, 0 relations, 0 sources, 0 bindings and 0 attributes go with it. This proposes a change for approval.',
    );
    expect(bulkWhat(3, 1)).toBe('3 concepts and 1 domain product');
    expect(bulkWhat(1, 0)).toBe('1 concept');
    expect(bulkWhat(0, 2)).toBe('2 domain products');
  });
});

describe('company removal', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    store.ui.dialogs = [];
    store.ui.toasts = [];
  });

  it('reads the impact of the whole company, confirms with it, then proposes the removal; the home company has no Remove', async () => {
    const { b } = model();
    const read = vi.spyOn(api, 'deletionImpact').mockResolvedValue(impact({ names: ['Valve', '<img src=x onerror=alert(1)>'] }));
    const remove = vi.spyOn(api, 'proposeRemoveCompany').mockResolvedValue(change('remove_company'));
    const dialog = render(<Dialog />);
    const page = render(<Companies />);
    const buttons = page.container.querySelectorAll('[data-act="removeCompany"]');
    expect(buttons).toHaveLength(1);
    expect(page.container.querySelector('[data-act="addCompany"]')).not.toBeNull();
    act(() => (buttons[0] as HTMLButtonElement).click());
    await flush();
    expect(read).toHaveBeenCalledWith({ companyId: 'co-2', wholeCompany: true });
    const dlg = dialog.container.querySelector('.dlg');
    expect(dlg?.querySelector('.dh b')?.textContent).toBe('Remove Aurora Valves?');
    expect(dlg?.querySelector('.db')?.textContent).toBe(
      'Its 3 concepts (Valve, <img src=x onerror=alert(1)> and 3 more), 2 descendants, 5 relations (1 across companies), 1 source, 2 bindings and 4 attributes go with it. 2 open proposals are rejected with them. This proposes a change for approval.',
    );
    expect(dlg?.querySelector('img')).toBeNull();
    const yes = dlg?.querySelector('.df .btn.danger') as HTMLButtonElement;
    expect(yes.textContent).toBe('Propose removal');
    act(() => yes.click());
    await flush();
    expect(remove).toHaveBeenCalledWith('co-2');
    expect(store.ui.toasts.map((t) => t.text)).toEqual(['removal of Aurora Valves · approve it on the canvas']);
    expect(b.sid).toBe('co-2');
  });

  it('a refused impact read shows the toast and opens nothing', async () => {
    const { b } = model();
    const { ApiError } = await import('../api/types');
    vi.spyOn(api, 'deletionImpact').mockRejectedValue(new ApiError(403, { title: 'Forbidden', status: 403, code: 'forbidden', detail: 'not yours' }));
    await removeCompanyDialog(b);
    expect(store.ui.dialogs).toHaveLength(0);
    expect(store.ui.toasts.map((t) => [t.strong, t.text])).toEqual([['Refused', 'not yours']]);
  });
});

describe('domains', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    store.ui.dialogs = [];
    store.ui.toasts = [];
  });

  it('New domain proposes name, owner and colour', async () => {
    model();
    const create = vi.spyOn(api, 'proposeCreateDomain').mockResolvedValue(change('create_domain'));
    const dialog = render(<Dialog />);
    const page = render(<NewDomainProduct />);
    expect(page.container.textContent).toBe('New domain product');
    act(() => page.container.querySelector<HTMLButtonElement>('[data-act="newDomain"]')?.click());
    const dlg = dialog.container.querySelector('.dlg');
    expect(dlg?.querySelector('.dh b')?.textContent).toBe('New domain product');
    expect(dlg?.querySelector('.col input[type="color"]')).not.toBeNull();
    fireEvent.change(dlg?.querySelector('#dmName') as HTMLInputElement, { target: { value: 'Sustainability' } });
    fireEvent.change(dlg?.querySelector('#dmOwner') as HTMLInputElement, { target: { value: 'Facilities' } });
    fireEvent.change(dlg?.querySelector('#dmColor') as HTMLInputElement, { target: { value: '#112233' } });
    act(() => (dlg?.querySelectorAll('.df .btn')[1] as HTMLButtonElement).click());
    await flush();
    expect(create).toHaveBeenCalledWith({ name: 'Sustainability', owner: 'Facilities', color: '#112233' });
    expect(store.ui.toasts.map((t) => t.text)).toEqual(['new domain Sustainability · approve it on the canvas']);
  });

  it('Edit sends only what changed; an unchanged form stays open', async () => {
    model();
    const edit = vi.spyOn(api, 'proposeEditDomain').mockResolvedValue(change('edit_domain'));
    const dialog = render(<Dialog />);
    act(() => editDomainDialog(store.ui.domains[0]));
    const dlg = dialog.container.querySelector('.dlg');
    expect(dlg?.querySelector('.dh b')?.textContent).toBe('Edit Production');
    expect((dlg?.querySelector('#dmName') as HTMLInputElement).value).toBe('Production');
    act(() => (dlg?.querySelectorAll('.df .btn')[1] as HTMLButtonElement).click());
    await flush();
    expect(edit).not.toHaveBeenCalled();
    expect(store.ui.dialogs).toHaveLength(1);
    fireEvent.change(dlg?.querySelector('#dmName') as HTMLInputElement, { target: { value: 'Manufacturing' } });
    fireEvent.change(dlg?.querySelector('#dmColor') as HTMLInputElement, { target: { value: '#abcdef' } });
    act(() => (dlg?.querySelectorAll('.df .btn')[1] as HTMLButtonElement).click());
    await flush();
    expect(edit).toHaveBeenCalledWith('production', { name: 'Manufacturing', color: '#abcdef' });
    expect(store.ui.dialogs).toHaveLength(0);
  });

  it('Delete confirms with the impact of one domain product and proposes its deletion', async () => {
    const { a } = model();
    const read = vi.spyOn(api, 'deletionImpact').mockResolvedValue(impact({ concepts: 2, descendants: 0, names: ['Plant', 'Line'], cascadedProposals: 0 }));
    const del = vi.spyOn(api, 'proposeDeleteDomain').mockResolvedValue(change('delete_domain'));
    const dialog = render(<Dialog />);
    await act(() => deleteDomainDialog(a.domains[0]));
    expect(read).toHaveBeenCalledWith({ companyId: 'co-1', domainProductIds: ['dp-1'] });
    const dlg = dialog.container.querySelector('.dlg');
    expect(dlg?.querySelector('.dh b')?.textContent).toBe('Delete Production of Northwind Industries?');
    expect(dlg?.querySelector('.db')?.textContent).toBe(
      'Its 2 concepts (Plant, Line), 0 descendants, 5 relations (1 across companies), 2 bindings and 4 attributes go with it. This proposes a change for approval.',
    );
    act(() => (dlg?.querySelector('.df .btn.danger') as HTMLButtonElement).click());
    await flush();
    expect(del).toHaveBeenCalledWith('dp-1');
  });

  // proves: US-001/C9
  it('the Domain products page lists the domain products of the ontologies, each selectable, and bulk-deletes the picked ones', async () => {
    model();
    const read = vi.spyOn(api, 'deletionImpact').mockResolvedValue(impact({ cascadedProposals: 0 }));
    const bulk = vi.spyOn(api, 'proposeBulkDelete').mockResolvedValue(change('delete_bulk'));
    const dialog = render(<Dialog />);
    const page = render(<DomainProducts />);
    expect(Array.from(page.container.querySelectorAll('thead th')).map((h) => h.textContent)).toEqual(['Select', 'Domain product', 'Ontology', 'Owner', 'Version', 'Concepts', '']);
    expect(Array.from(page.container.querySelectorAll('thead th')).map((h) => h.classList.contains('num'))).toEqual([false, false, false, false, false, true, false]);
    expect((page.container.querySelector('input.search') as HTMLInputElement).placeholder).toBe('Find a domain product');
    expect(page.container.querySelector('.lst-foot .pg')).not.toBeNull();
    const rows = Array.from(page.container.querySelectorAll('tbody tr'));
    expect(rows.map((r) => r.querySelectorAll('td')[2].textContent)).toEqual(['Northwind Industries', 'Aurora Valves']);
    for (const r of rows) expect((r.querySelector('input[type="checkbox"]') as HTMLInputElement).disabled).toBe(false);
    fireEvent.click(rows[0].querySelector('td.act button.more') as HTMLButtonElement);
    expect(Array.from(document.querySelectorAll('.dr-menu [role^="menuitem"]')).map((b) => b.textContent)).toEqual(['Rename…', 'Change colour…', 'Delete…']);
    fireEvent.keyDown(document.querySelector('.dr-menu') as HTMLElement, { key: 'Escape' });
    const deleteSelected = page.container.querySelector<HTMLButtonElement>('#domDeleteSelected') as HTMLButtonElement;
    expect(deleteSelected.textContent).toBe('Delete selected (0)');
    expect(deleteSelected.disabled).toBe(true);
    fireEvent.click(rows[0].querySelector('input[type="checkbox"]') as HTMLInputElement);
    expect(page.container.querySelector('#domDeleteSelected')?.textContent).toBe('Delete selected (1)');
    act(() => page.container.querySelector<HTMLButtonElement>('#domDeleteSelected')?.click());
    await flush();
    expect(read).toHaveBeenCalledWith({ companyId: 'co-1', conceptIds: [], domainProductIds: ['dp-1'] });
    expect(dialog.container.querySelector('.dlg .dh b')?.textContent).toBe('Delete 1 domain product?');
    act(() => (dialog.container.querySelector('.dlg .df .btn.danger') as HTMLButtonElement).click());
    await flush();
    expect(bulk).toHaveBeenCalledWith({ companyId: 'co-1', conceptIds: [], domainProductIds: ['dp-1'] });
  });
});

describe('Concepts additions', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    store.ui.dialogs = [];
    store.ui.toasts = [];
  });

  // proves: US-001/C9
  it('lists Concept, Domain product, Home and Status as a badge, every action in the row menu, and deletes picked concepts of one ontology', async () => {
    model();
    const read = vi.spyOn(api, 'deletionImpact').mockResolvedValue(impact({ cascadedProposals: 0 }));
    const bulk = vi.spyOn(api, 'proposeBulkDelete').mockResolvedValue(change('delete_bulk'));
    const dialog = render(<Dialog />);
    const page = render(<Entities />);
    expect(Array.from(page.container.querySelectorAll('thead th')).map((h) => h.textContent)).toEqual(['Select', 'Concept', 'Domain product', 'Home', 'Status', '']);
    expect(page.container.textContent).not.toMatch(/Kind|Relations|State/);
    expect((page.container.querySelector('input.search') as HTMLInputElement).placeholder).toBe('Find a concept');
    const rows = Array.from(page.container.querySelectorAll('tbody tr'));
    expect(rows).toHaveLength(3);
    expect(rows[0].querySelector('input[type="checkbox"]')?.getAttribute('aria-label')).toBe('Select Plant');
    expect(rows[0].querySelector('[role="status"]')?.textContent).toBe('Approved');
    expect(Array.from(rows[0].querySelectorAll('td.act button')).map((b) => b.textContent)).toEqual(['⋯']);
    fireEvent.click(rows[0].querySelector('td.act button.more') as HTMLButtonElement);
    const menu = document.querySelector('.dr-menu') as HTMLElement;
    expect(Array.from(menu.querySelectorAll('[role^="menuitem"]')).map((b) => b.textContent)).toEqual(['Open', 'Lineage', 'Rename…', 'Move to domain product…', 'Delete…']);
    expect(menu.querySelector('button[data-fn="del"]')?.className).toBe('danger');
    fireEvent.keyDown(menu, { key: 'Escape' });
    const button = () => page.container.querySelector<HTMLButtonElement>('#entDeleteSelected') as HTMLButtonElement;
    expect(button().disabled).toBe(true);
    fireEvent.click(rows[0].querySelector('input[type="checkbox"]') as HTMLInputElement);
    fireEvent.click(rows[2].querySelector('input[type="checkbox"]') as HTMLInputElement);
    expect(button().textContent).toBe('Delete selected (2)');
    act(() => button().click());
    await flush();
    expect(read).not.toHaveBeenCalled();
    expect(store.ui.toasts.map((t) => t.strong)).toEqual(['One company at a time']);
    fireEvent.click(rows[2].querySelector('input[type="checkbox"]') as HTMLInputElement);
    fireEvent.click(rows[1].querySelector('input[type="checkbox"]') as HTMLInputElement);
    act(() => button().click());
    await flush();
    expect(read).toHaveBeenCalledWith({ companyId: 'co-1', conceptIds: ['c-plant', 'c-line'], domainProductIds: [] });
    expect(dialog.container.querySelector('.dlg .dh b')?.textContent).toBe('Delete 2 concepts?');
    act(() => (dialog.container.querySelector('.dlg .df .btn.danger') as HTMLButtonElement).click());
    await flush();
    expect(bulk).toHaveBeenCalledWith({ companyId: 'co-1', conceptIds: ['c-plant', 'c-line'], domainProductIds: [] });
    // Move opens the drawer's move dialog (the list re-rendered after the proposal, so the rows are read again).
    fireEvent.click(page.container.querySelector('tbody tr td.act button.more') as HTMLButtonElement);
    act(() => (document.querySelector('.dr-menu button[data-fn="move"]') as HTMLButtonElement).click());
    expect(dialog.container.querySelector('.dlg .dh b')?.textContent).toBe('Move Plant');
  });
});

describe('Concepts on the canvas', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    history.pushState(null, '', '/');
  });

  it('Open shows the concept on the canvas: its drawer opens and the address goes back to the canvas', () => {
    const { plant } = model();
    history.pushState(null, '', '/catalog/concepts');
    const goTo = vi.spyOn(store, 'goTo').mockImplementation(() => undefined);
    const page = render(<Entities />);
    const row = Array.from(page.container.querySelectorAll('tbody tr')).find((r) => r.textContent?.includes('Plant')) as HTMLElement;
    fireEvent.click(row.querySelector('td.act button.more') as HTMLButtonElement);
    act(() => (document.querySelector('.dr-menu button[data-fn="open"]') as HTMLButtonElement).click());
    expect(goTo).toHaveBeenCalledWith(plant);
    expect(location.pathname).toBe('/');
  });
});

describe('company creation', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  // The setting row of company creation is not carried (D-105); the organization's setting still hides Add a company.
  it('Add a company leaves the Companies page while the organization turns company creation off', () => {
    model();
    const on = render(<Companies />);
    expect((on.container.querySelector('[data-act="addCompany"]')?.parentElement as HTMLElement).style.display).toBe('');
    on.unmount();
    store.ui.settings = { ...settings, companyCreation: false };
    const off = render(<Companies />);
    expect((off.container.querySelector('[data-act="addCompany"]')?.parentElement as HTMLElement).style.display).toBe('none');
  });

  it('Add a company offers no starter vocabulary: the company starts from one cell', async () => {
    model();
    const create = vi.spyOn(api, 'createCompany').mockResolvedValue({ company: { id: 'co-3' } } as Awaited<ReturnType<typeof api.createCompany>>);
    const dialog = render(<Dialog />);
    act(() => openAddCompany());
    const dlg = dialog.container.querySelector('.dlg') as HTMLElement;
    expect(dlg.querySelector('input[type="radio"]')).toBeNull();
    expect(dlg.textContent).not.toMatch(/starter/i);
    fireEvent.change(dlg.querySelector('#acName') as HTMLInputElement, { target: { value: 'Contoso' } });
    act(() => (dlg.querySelector('.df .btn.primary') as HTMLButtonElement).click());
    await flush();
    expect(create).toHaveBeenCalledWith({ name: 'Contoso', sub: '', start: 'one_cell' });
    store.ui.dialogs = [];
  });

  it('newDomainDialog focuses the name when it is empty and sends nothing', async () => {
    model();
    const create = vi.spyOn(api, 'proposeCreateDomain').mockResolvedValue(change('create_domain'));
    const dialog = render(<Dialog />);
    act(() => newDomainDialog());
    act(() => (dialog.container.querySelectorAll('.dlg .df .btn')[1] as HTMLButtonElement).click());
    await flush();
    expect(create).not.toHaveBeenCalled();
    expect(store.ui.dialogs).toHaveLength(1);
    store.ui.dialogs = [];
  });
});

describe('Empty model', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    store.ui.dialogs = [];
    store.ui.toasts = [];
    store.ui.proposals = [];
  });

  it('labels the field Ontologies when the reset empties several', () => {
    model();
    addCompany(store.s, 'Second ontology', '');
    const page = render(<Entities />);
    act(() => (page.container.querySelector('#entResetModel') as HTMLButtonElement).click());
    const field = page.container.querySelector('[data-testid="empty-model"] dl') as HTMLElement;
    expect(field.querySelector('dt')?.textContent).toBe('Ontologies');
    expect(field.querySelector('dd')?.textContent).toBe(store.s.companies.map((c) => c.name).join(', '));
  });

  it('shows in place what leaves the model, then proposes one reset_model change', async () => {
    model();
    store.ui.proposals = [change('rename')];
    const created = vi.spyOn(api, 'createProposal').mockResolvedValue(change('reset_model'));
    const dialog = render(<Dialog />);
    const page = render(<Entities />);
    const button = page.container.querySelector<HTMLButtonElement>('#entResetModel') as HTMLButtonElement;
    expect(button.textContent).toBe('Empty model…');
    expect(page.container.querySelector('[data-testid="empty-model"]')).toBeNull();
    const relations = store.s.links.filter((l) => l.kind !== 'bind' && !l.dying).length;
    act(() => button.click());
    const block = page.container.querySelector('[data-testid="empty-model"]') as HTMLElement;
    // The field Ontology comes first; the reset empties every ontology, so it names them all.
    const field = block.firstElementChild as HTMLElement;
    expect(field.querySelector('dt')?.textContent).toBe(store.s.companies.length === 1 ? 'Ontology' : 'Ontologies');
    expect(field.querySelector('dd')?.textContent).toBe(store.s.companies.map((c) => c.name).join(', '));
    expect(block.textContent).toContain(`3 concepts and ${relations} relationship${relations === 1 ? '' : 's'} leave the model, and 1 open proposal is rejected.`);
    expect(dialog.container.querySelector('.dlg')).toBeNull();
    act(() => (block.querySelector('[data-act="proposeEmptyModel"]') as HTMLButtonElement).click());
    await flush();
    expect(created).toHaveBeenCalledWith({ type: 'change', changeKind: 'reset_model', payload: {} });
    expect(store.ui.toasts.map((t) => t.text)).toEqual(['model reset · approve it on the canvas']);
    expect(page.container.querySelector('[data-testid="empty-model"]')).toBeNull();
  });
});
