import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';

import { App } from '../App';
import { api, API_V2_BASE } from '../api/client';
import { installMockFetch } from '../api/mock/install';
import { createMockServer } from '../api/mock/server';
import { ApiError, type ImportDetection, type ImportResult } from '../api/types';
import { store } from '../store/store';
import * as importing from '../teach/importFile';
import { CARD_DELAY_MS, pointAt, resetCard } from './ConceptCard';

beforeAll(() => {
  // jsdom has no 2d canvas; the renderer only needs a context object that accepts calls.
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
  store.ui.dialogs = [];
  store.ui.toasts = [];
  store.ui.drawerNode = null;
  localStorage.clear();
  history.pushState(null, '', '/');
});

const HOME = 'First line';
const flush = () => act(() => new Promise((r) => setTimeout(r, 20)));
const page = (id: string) => document.querySelector(`[data-page="${id}"]`) as HTMLElement;
const HINT = 'Describe a change to this model';
/** Waits for the Model of `name`: its bar and its breadcrumb. */
const modelOf = async (name: string) => {
  await screen.findByPlaceholderText(HINT);
  await waitFor(() => expect(page('B-10').querySelector('.ph-crumbs')?.textContent).toContain(name));
};
const go = (path: string) =>
  act(() => {
    history.pushState(null, '', path);
    dispatchEvent(new PopStateEvent('popstate'));
  });

/** Workspaces, from `/`: the first page of a person in wave 0. */
async function workspace(): Promise<string> {
  render(<App />);
  await screen.findByRole('link', { name: HOME }, { timeout: 5000 });
  return location.pathname;
}

/** The Model of the first ontology, opened from its name in the table. */
async function model(): Promise<string> {
  await workspace();
  fireEvent.click(screen.getByRole('link', { name: HOME }));
  await modelOf(HOME);
  return location.pathname;
}

/** Creates an ontology through New ontology and comes back to the workspace. */
async function created(name: string): Promise<void> {
  fireEvent.click(screen.getByTestId('workspace-new'));
  fireEvent.click(within(screen.getByTestId('workspace-new-menu')).getByRole('menuitem', { name: 'Ontology' }));
  await waitFor(() => expect(page('B-09')).not.toBeNull());
  fireEvent.change(screen.getByLabelText(/^Name/), { target: { value: name } });
  fireEvent.change(screen.getByLabelText(/^First domain product/), { target: { value: `${name} products` } });
  fireEvent.click(screen.getByRole('button', { name: 'Create ontology' }));
  await modelOf(name);
  fireEvent.click(within(page('B-10').querySelector('.ph-crumbs') as HTMLElement).getAllByRole('link')[0]);
  await screen.findByRole('link', { name });
}

describe('Workspaces (B-02)', () => {
  // proves: US-025/C4
  it('opens on the workspace of the organization and lists its ontologies with their type, status and date', async () => {
    const path = await workspace();
    expect(path).toMatch(/^\/workspaces\/[^/]+$/);
    expect(page('B-02').getAttribute('data-state')).toBe('ready');
    const table = screen.getByTestId('workspace-items');
    expect([...table.querySelectorAll('th')].map((h) => h.textContent)).toEqual(['Name', 'Type', 'Status', 'Modified', '']);
    const row = table.querySelector('tbody tr') as HTMLElement;
    expect(row.getAttribute('data-row-id')).toBe(store.s.companies[0].sid);
    expect([...row.querySelectorAll('td')].slice(0, 3).map((c) => c.textContent)).toEqual([HOME, 'Ontology', 'Draft']);
    expect(screen.getByTestId('shell-panel').textContent).toContain('Main organization');
  });

  // proves: US-025/C4
  it('offers New with Meaning › Ontology, which opens New ontology in place of Add a company', async () => {
    await workspace();
    fireEvent.click(screen.getByTestId('workspace-new'));
    const menu = screen.getByTestId('workspace-new-menu');
    expect(menu.textContent).toBe('MeaningOntology');
    fireEvent.click(within(menu).getByRole('menuitem', { name: 'Ontology' }));
    await waitFor(() => expect(page('B-09')).not.toBeNull());
    expect(location.pathname).toMatch(/\/new\/ontology$/);
    expect(document.getElementById('addCo')).toBeNull();
  });

  it('shows the workspace in the inspector with nothing selected, and an ontology once its row is selected', async () => {
    await workspace();
    // Regression: under the load of the whole suite the inspector mounts after the table, so every read waits for it.
    const wait = { timeout: 5000 };
    const inspector = await screen.findByTestId('shell-inspector', {}, wait);
    await waitFor(() => expect(inspector.textContent).toContain('Workspace'), wait);
    expect((await within(inspector).findByTestId('property-items', {}, wait)).textContent).toBe('Items1');
    // A workspace serves when it was created, and no date or author of change.
    expect((await within(inspector).findByTestId('property-created', {}, wait)).textContent).toMatch(/^Created\d/);
    expect(within(inspector).queryByTestId('property-modified')).toBeNull();
    fireEvent.click(screen.getByTestId('workspace-items').querySelector('tbody tr td:nth-child(2)') as HTMLElement);
    expect((await within(inspector).findByTestId('property-type', {}, wait)).textContent).toBe('TypeOntology');
    // The first ontology holds its first domain product only; others come through a proposal.
    await waitFor(() => expect(within(inspector).getByTestId('property-domain-products').textContent).toBe('Domain products1'), wait);
    expect(await within(inspector).findByRole('button', { name: 'Open' }, wait)).toBeInTheDocument();
  });

  // proves: US-025/C1 [part]
  it('Delete… of an ontology shows its impact in the inspector, then proposes the deletion; the first ontology offers no Delete', async () => {
    await workspace();
    await created('Second line');
    const remove = vi.spyOn(api, 'proposeRemoveCompany');
    const rows = [...screen.getByTestId('workspace-items').querySelectorAll('tbody tr')] as HTMLElement[];
    const home = rows.find((r) => r.textContent?.includes(HOME)) as HTMLElement;
    fireEvent.click(home.querySelector('button.more') as HTMLElement);
    expect(document.querySelector('.dr-menu [data-action="delete"]')).toBeNull();
    fireEvent.keyDown(document.activeElement as Element, { key: 'Escape' });
    const other = rows.find((r) => r.textContent?.includes('Second line')) as HTMLElement;
    fireEvent.click(other.querySelector('button.more') as HTMLElement);
    fireEvent.click(document.querySelector('.dr-menu [data-action="delete"]') as HTMLElement);
    const impact = await screen.findByTestId('delete-impact');
    await waitFor(() => expect(within(impact).getByTestId('property-impact-concepts')).toBeInTheDocument());
    expect(impact.textContent).toContain('Delete Second line');
    expect(impact.textContent).toContain('Nothing uses Second line.');
    // What leaves the model names properties, and who approves is a row of Approval, not a sentence.
    expect(within(impact).getByTestId('property-impact-properties').textContent).toMatch(/^Properties\d+$/);
    expect(impact.textContent).not.toContain('Attributes');
    // Wave 0 names no approver in the impact: the Changes card names them.
    expect(within(impact).queryByTestId('property-approval-owner')).toBeNull();
    expect(impact.textContent).not.toContain('Approval');
    expect(impact.textContent).not.toContain('Nothing changes until');
    expect(remove).not.toHaveBeenCalled();
    fireEvent.click(within(impact).getByRole('button', { name: 'Propose' }));
    await flush();
    expect(remove).toHaveBeenCalledWith(other.getAttribute('data-row-id'));
    expect(store.ui.toasts.map((t) => t.text)).toContain('The deletion of Second line waits for approval');
    expect(store.ui.proposals.some((p) => p.type === 'change')).toBe(true);
  });

  it('keeps a refused deletion on the page, in the impact, not as Proposed', async () => {
    await workspace();
    await created('Fifth line');
    vi.spyOn(api, 'proposeRemoveCompany').mockRejectedValue(new ApiError(403, { title: 'Forbidden', status: 403, code: 'forbidden', detail: 'only an administrator removes an ontology' }));
    const row = [...screen.getByTestId('workspace-items').querySelectorAll('tbody tr')].find((r) => r.textContent?.includes('Fifth line')) as HTMLElement;
    fireEvent.click(row.querySelector('button.more') as HTMLElement);
    fireEvent.click(document.querySelector('.dr-menu [data-action="delete"]') as HTMLElement);
    const impact = await screen.findByTestId('delete-impact');
    await waitFor(() => expect(within(impact).getByRole('button', { name: 'Propose' })).not.toBeDisabled());
    fireEvent.click(within(impact).getByRole('button', { name: 'Propose' }));
    await flush();
    expect(within(impact).getByRole('alert').textContent).toBe('Refused only an administrator removes an ontology');
    expect(store.ui.toasts.map((t) => t.strong)).not.toContain('Proposed');
  });

  it('says No access when the API refuses the ontologies of the workspace', async () => {
    vi.spyOn(api, 'listOntologies').mockRejectedValue(new ApiError(403, { title: 'Forbidden', status: 403, code: 'forbidden' }));
    render(<App />);
    await waitFor(() => expect(page('B-02')?.getAttribute('data-state')).toBe('no-permission'));
    expect(page('B-02').textContent).toContain('No access');
    // What the page is, by its type and name, and who can grant it: the workspace's administrators.
    expect(page('B-02').textContent).toContain('Workspace: Main organization');
    expect(page('B-02').textContent).toContain('Administrators of Main organization can give you access.');
  });
});

describe('New ontology (B-09)', () => {
  // proves: US-025/C4
  it('creates an empty ontology with its name and what it describes, once, and opens its Model', async () => {
    await workspace();
    const create = vi.spyOn(api, 'createOntology');
    await created('Fourth line');
    expect(create).toHaveBeenCalledTimes(1);
    const [workspaceId, body, key] = create.mock.calls[0];
    expect(location.pathname).toBe(`/workspaces/${workspaceId}`);
    expect(body).toEqual({ name: 'Fourth line', description: '', firstDomainProduct: { name: 'Fourth line products' }, start: { kind: 'empty' } });
    expect(key).toMatch(/.{8,}/);
    expect(store.s.companies.map((c) => c.name)).toContain('Fourth line');
  });

  it('asks for a name before it sends anything, and keeps what was typed when the person comes back', async () => {
    const path = await workspace();
    await go(`${path}/new/ontology`);
    const create = vi.spyOn(api, 'createOntology');
    fireEvent.click(await screen.findByRole('button', { name: 'Create ontology' }));
    await flush();
    expect(create).not.toHaveBeenCalled();
    expect(screen.getByText('Enter a name.')).toBeInTheDocument();
    expect(screen.getByText('Enter a name for the first domain product.')).toBeInTheDocument();
    expect(screen.getByText('Every concept belongs to a domain product. More can be added in the Model.')).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(/^Name/), { target: { value: 'Half typed' } });
    await flush();
    fireEvent.click(screen.getByRole('button', { name: 'Create ontology' }));
    await flush();
    expect(create).not.toHaveBeenCalled();
    expect(screen.getByLabelText(/^First domain product/)).toHaveFocus();
    fireEvent.change(screen.getByLabelText(/^First domain product/), { target: { value: 'Valves' } });
    fireEvent.change(screen.getByLabelText('Description'), { target: { value: 'valves' } });
    await go(path);
    await go(`${path}/new/ontology`);
    expect((await screen.findByLabelText(/^Name/) as HTMLInputElement).value).toBe('Half typed');
    expect((screen.getByLabelText('Description') as HTMLTextAreaElement).value).toBe('valves');
    expect((screen.getByLabelText(/^First domain product/) as HTMLInputElement).value).toBe('Valves');
  });

  it('says a name is taken beside the field, and shows any other refusal at the top of the form', async () => {
    const path = await workspace();
    await go(`${path}/new/ontology`);
    fireEvent.change(await screen.findByLabelText(/^Name/), { target: { value: HOME } });
    fireEvent.change(screen.getByLabelText(/^First domain product/), { target: { value: 'Sales' } });
    fireEvent.click(screen.getByRole('button', { name: 'Create ontology' }));
    await screen.findByText(`An ontology named ${HOME} exists in Main organization.`);
    // A first domain product named as a domain of the organization is refused beside its field.
    fireEvent.change(screen.getByLabelText(/^Name/), { target: { value: 'First line three' } });
    fireEvent.change(screen.getByLabelText(/^First domain product/), { target: { value: 'Sales' } });
    fireEvent.click(screen.getByRole('button', { name: 'Create ontology' }));
    await screen.findByText('A domain product named Sales exists in the organization.');
    expect(screen.getByLabelText(/^First domain product/)).toHaveAttribute('aria-invalid', 'true');
    expect(screen.queryByText(/An ontology named First line three/)).toBeNull();
    vi.spyOn(api, 'createOntology').mockRejectedValue(new ApiError(409, { title: 'Conflict', status: 409, code: 'company_creation_disabled', detail: 'adding companies is off in the settings' }));
    fireEvent.change(screen.getByLabelText(/^Name/), { target: { value: 'First line two' } });
    fireEvent.click(screen.getByRole('button', { name: 'Create ontology' }));
    expect((await screen.findByRole('alert')).textContent).toBe('Refused adding companies is off in the settings');
  });

  // proves: US-025/C4
  it('from an ontology file, creates the ontology empty, opens its Model and imports the file there', async () => {
    const path = await workspace();
    await go(`${path}/new/ontology`);
    const imported = vi.spyOn(importing, 'importFile').mockResolvedValue();
    fireEvent.change(await screen.findByLabelText(/^Name/), { target: { value: 'From a file' } });
    fireEvent.change(screen.getByLabelText(/^First domain product/), { target: { value: 'Valve parts' } });
    fireEvent.click(screen.getByLabelText('Ontology file'));
    fireEvent.click(screen.getByRole('button', { name: 'Create ontology' }));
    await flush();
    expect(screen.getByText('Choose a file.')).toBeInTheDocument();
    const file = new File(['@prefix ex: <https://example.org/> .'], 'valves.ttl', { type: 'text/turtle' });
    fireEvent.change(screen.getByLabelText('File'), { target: { files: [file] } });
    fireEvent.click(screen.getByRole('button', { name: 'Create ontology' }));
    await modelOf('From a file');
    expect(imported).toHaveBeenCalledWith(file);
    expect(store.s.activeCompany?.name).toBe('From a file');
  });
});

describe('the Model (B-10)', () => {
  // proves: US-025/C2 [part]
  it('holds the canvas under its toolbar, Import and Export in the header, and no tool row, header or panel of v1', async () => {
    await model();
    expect(page('B-10').getAttribute('data-state')).toBe('ready');
    const picture = screen.getByTestId('editor-picture');
    expect(picture.querySelector('canvas#brain')).not.toBeNull();
    expect(picture.querySelector('form.bar #say')).not.toBeNull();
    expect(['toolbar-domains', 'toolbar-arrange', 'toolbar-zoom', 'toolbar-legend'].every((id) => screen.queryByTestId(id))).toBe(true);
    expect(within(page('B-10').querySelector('.ph-actions') as HTMLElement).getAllByRole('button').map((b) => b.textContent)).toEqual(['Import', 'Export']);
    for (const id of ['tools', 'adminOpen', 'panelShow', 'domainsToggle', 'legendToggle']) expect(document.getElementById(id)).toBeNull();
    expect(document.querySelector('aside.panel')).toBeNull();
  });

  // proves: US-025/C2
  it('puts each function of the v1 Studio where section 13.1 of the UX specification places it, never in a floating card', async () => {
    await model();
    const b10 = page('B-10');
    const picture = screen.getByTestId('editor-picture');
    const toolbar = screen.getByRole('toolbar', { name: /./ });
    const inspector = screen.getByTestId('shell-inspector');
    // Proposal bar: on the canvas of the Model. Import and Export: the page header.
    expect(picture.querySelector('form.bar #say')).not.toBeNull();
    expect(within(b10.querySelector('.ph-actions') as HTMLElement).getAllByRole('button').map((b) => b.textContent)).toEqual(['Import', 'Export']);
    // The canvas actions, the Domains filter and the Legend: the canvas toolbar.
    for (const id of ['toolbar-ontologies', 'toolbar-domains', 'toolbar-arrange', 'toolbar-zoom', 'toolbar-legend']) expect(toolbar.contains(screen.getByTestId(id)), id).toBe(true);
    // The drawer, the Changes panel, the domains card, the legend card and the tools row of v1 do not float over the canvas.
    expect(picture.querySelector('.drawer, aside, .panel, .dock-l, .dock-r, .legend, .domains, #tools')).toBeNull();

    // The selection bar: in the toolbar while several concepts are selected.
    const s = store.s;
    const company = s.companies[0];
    const { addNode, domainOf } = await import('../canvas/state');
    const make = (label: string, sid: string) => addNode(s, { label, kind: 'concept', company, domain: domainOf(s, 'production', company), sid });
    const pump = make('Pump', 'c-pump');
    const valve = make('Valve', 'c-valve');
    act(() => {
      store.toggleSelected(pump);
      store.toggleSelected(valve);
    });
    const selection = screen.getByTestId('toolbar-selection');
    expect(toolbar.contains(selection)).toBe(true);
    expect(within(selection).getAllByRole('button').map((b) => b.textContent)).toEqual(['Delete selected', 'Clear selection']);
    act(() => store.clearSelection());

    // The drawer of a cell: Details of the inspector, its actions in the ⋯ of its header.
    act(() => store.openDrawer(pump));
    expect(inspector.querySelector('[data-testid="concept-panel"] h2')?.textContent).toBe('Pump');
    fireEvent.click(within(inspector).getByRole('button', { name: 'More actions' }));
    // Grow concept: the new-concept box of v1, a small box on the canvas, not a dialog.
    fireEvent.click(screen.getByRole('menuitem', { name: 'Grow concept' }));
    expect(picture.querySelector('#newbox')).not.toBeNull();
    expect(store.ui.dialogs).toHaveLength(0);
    act(() => store.closeNewBox());

    // The Changes panel: the Changes tab of the inspector, with Approve all and Reject all.
    await act(async () => {
      await api.createProposal({ type: 'concept', companyId: company.sid as string, parentId: company.sid as string, label: 'Impeller', domainKey: 'sales', action: 'has' });
      await store.refreshProposals();
    });
    await flush();
    fireEvent.click(screen.getByTestId('inspector-tab-changes'));
    const card = within(inspector).getAllByTestId('proposal-card')[0];
    expect(within(card).getByRole('button', { name: 'Approve' })).toBeInTheDocument();
    expect(within(card).getByRole('button', { name: 'Reject' })).toBeInTheDocument();
    expect(inspector.querySelector('#approveAll')).not.toBeNull();
    expect(inspector.querySelector('#rejectAll')).not.toBeNull();

    // The keys keep their letters: P folds the inspector, G opens Governance.
    fireEvent.keyDown(window, { key: 'p' });
    expect(screen.queryByTestId('shell-inspector')).toBeNull();
    fireEvent.keyDown(window, { key: 'p' });
    expect(screen.getByTestId('shell-inspector')).toBeInTheDocument();
    fireEvent.keyDown(window, { key: 'g' });
    await waitFor(() => expect(location.pathname).toMatch(/^\/governance\//));

    // Empty the model: Catalog › Concepts until item Settings exist; Admin of v1: the areas.
    await go('/catalog/concepts');
    expect(await screen.findByRole('button', { name: 'Empty model…' })).toBeInTheDocument();
    for (const area of ['Catalog', 'Monitor', 'Governance', 'Admin portal']) expect(within(screen.getByTestId('shell-rail')).getByRole('link', { name: area })).toBeInTheDocument();
  });

  // proves: US-020/C6
  it('shows the ontology and its domain products with nothing selected, and a selected concept in Details with its ⋯ menu', async () => {
    await model();
    const inspector = screen.getByTestId('shell-inspector');
    expect(screen.getByTestId('inspector-tab-details').getAttribute('aria-selected')).toBe('true');
    expect(inspector.querySelector('.insp-title')?.textContent).toBe(`Ontology${HOME}`);
    const products = within(inspector).getByTestId('inspector-section-domain-products');
    expect(products.querySelectorAll('li').length).toBe(store.s.companies[0].domains.filter((d) => d.sid).length);
    // Wave 0 has no owner of a domain product: a row holds its name, never an owner under it, nor an Owner row of the ontology.
    for (const li of products.querySelectorAll('li')) expect([...(li.querySelector('div')?.children ?? [])].map((e) => e.tagName)).toEqual(['B']);
    expect(within(inspector).queryByText('Owner')).toBeNull();
    fireEvent.click(products.querySelector('li button.more') as HTMLElement);
    expect([...document.querySelectorAll('.dr-menu [data-action]')].map((b) => b.getAttribute('data-action'))).toEqual(['rename', 'colour', 'delete']);
    fireEvent.keyDown(document.activeElement as Element, { key: 'Escape' });

    fireEvent.click(screen.getByTestId('inspector-tab-changes'));
    const { addNode } = await import('../canvas/state');
    const company = store.s.companies[0];
    const concept = addNode(store.s, { label: 'Gearbox', kind: 'concept', company, sid: 'c-gearbox' });
    act(() => store.openDrawer(concept));
    expect(screen.getByTestId('inspector-tab-details').getAttribute('aria-selected')).toBe('true');
    expect(inspector.querySelector('[data-testid="concept-panel"] h2')?.textContent).toBe('Gearbox');
    expect(inspector.querySelector('#drMore')).not.toBeNull();
    expect(screen.getByTestId('editor-picture').querySelector('.drawer')).toBeNull();
  });

  // proves: US-020/C6
  it('adds, renames, recolours and deletes a domain product from the inspector with nothing selected, each sent as a proposal and applied by none', async () => {
    await model();
    const inner = window.fetch;
    const sent: [string, string, unknown][] = [];
    vi.spyOn(window, 'fetch').mockImplementation((input, init) => {
      const url = new URL(typeof input === 'string' ? input : input instanceof URL ? input.href : input.url, location.origin);
      const method = (init?.method ?? 'GET').toUpperCase();
      if (method !== 'GET') sent.push([method, url.pathname, init?.body ? JSON.parse(String(init.body)) : undefined]);
      return inner(input, init);
    });
    const inspector = screen.getByTestId('shell-inspector');
    const section = () => within(inspector).getByTestId('inspector-section-domain-products');
    const names = () => [...section().querySelectorAll('li b')].map((b) => b.textContent);
    const company = store.s.companies[0];
    const first = company.domains.filter((d) => d.sid)[0];
    const before = names();
    expect(before.length).toBeGreaterThan(0);
    const changes = () => Number(screen.getByTestId('inspector-tab-changes').querySelector('.insp-count')?.textContent);
    const open = changes();
    const proposed = () => sent.filter(([method, path]) => !path.endsWith('/deletion-impact') && method !== 'GET');
    const menu = (action: string) => {
      fireEvent.click(section().querySelector(`li[data-row-id="${first.sid}"] button.more`) as HTMLElement);
      fireEvent.click(document.querySelector(`.dr-menu [data-action="${action}"]`) as HTMLElement);
    };
    const dialog = () => document.querySelector('.dlg') as HTMLElement;

    fireEvent.click(within(section()).getByRole('button', { name: 'Add domain product' }));
    const form = within(section()).getByTestId('domain-form');
    fireEvent.change(within(form).getByLabelText('Name'), { target: { value: 'Sustainability' } });
    const colour = (within(form).getByLabelText('Colour') as HTMLInputElement).value;
    expect(form.querySelectorAll('input:not([type=hidden]), select, textarea')).toHaveLength(2);
    expect([...form.querySelectorAll('label, input')].filter((e) => /owner/i.test(`${e.textContent} ${e.id}`))).toEqual([]);
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Propose' }));
    });
    await waitFor(() => expect(proposed()).toHaveLength(1));
    expect(proposed()[0]).toEqual(['POST', '/api/v1/domains', { name: 'Sustainability', color: colour }]);

    // Wave 0 has no owner of a domain product to change: the add form and the dialog hold Name and Colour only.
    const owner = (root: HTMLElement) => [...root.querySelectorAll('label, input')].filter((e) => /owner/i.test(`${e.textContent} ${e.id} ${e.getAttribute('aria-label') ?? ''}`));
    menu('rename');
    expect(dialog().querySelectorAll('input:not([type=hidden]), select, textarea')).toHaveLength(2);
    expect(dialog().querySelector('#dmName')).not.toBeNull();
    expect(dialog().querySelector('#dmColor')).not.toBeNull();
    expect(owner(dialog())).toEqual([]);
    fireEvent.change(dialog().querySelector('#dmName') as HTMLInputElement, { target: { value: 'Manufacturing' } });
    act(() => (dialog().querySelectorAll('.df .btn')[1] as HTMLButtonElement).click());
    await waitFor(() => expect(proposed()).toHaveLength(2));
    expect(proposed()[1]).toEqual(['PATCH', `/api/v1/domains/${first.key}`, { name: 'Manufacturing' }]);

    menu('colour');
    fireEvent.change(dialog().querySelector('#dmColor') as HTMLInputElement, { target: { value: '#abcdef' } });
    act(() => (dialog().querySelectorAll('.df .btn')[1] as HTMLButtonElement).click());
    await waitFor(() => expect(proposed()).toHaveLength(3));
    expect(proposed()[2]).toEqual(['PATCH', `/api/v1/domains/${first.key}`, { color: '#abcdef' }]);

    menu('delete');
    await waitFor(() => expect(dialog()?.querySelector('.df .btn.danger')).not.toBeNull());
    act(() => (dialog().querySelector('.df .btn.danger') as HTMLButtonElement).click());
    await waitFor(() => expect(proposed()).toHaveLength(4));
    expect(proposed()[3]).toEqual(['DELETE', `/api/v1/domain-products/${first.sid}`, undefined]);

    await flush();
    expect(names()).toEqual(before);
    await waitFor(() => expect(changes()).toBe(open + 4));
    expect(store.ui.toasts.map((x) => x.strong).filter((x) => x === 'Proposed').length).toBeGreaterThanOrEqual(3);
  });

  // proves: US-020/C1
  it('fills the inspector at the right with the concept selected on the canvas, and nothing floats over the canvas', async () => {
    await model();
    const s = store.s;
    const company = s.companies[0];
    const { addNode, domainOf } = await import('../canvas/state');
    const pump = addNode(s, { label: 'Pump', kind: 'concept', company, domain: domainOf(s, 'production', company) });
    act(() => store.openDrawer(pump));
    const inspector = screen.getByRole('complementary', { name: 'Inspector' });
    expect(inspector.querySelector('[data-testid="concept-panel"] h2')?.textContent).toBe('Pump');
    const main = screen.getByTestId('shell-main');
    expect(main.contains(inspector)).toBe(false);
    expect(main.nextElementSibling).toBe(inspector);
    const picture = screen.getByTestId('editor-picture');
    expect(picture.querySelector('.drawer, aside, .panel, .dock-l, .dock-r, .legend, .domains')).toBeNull();
  });

  // proves: US-020/C5
  it('holds every action on the concept in one ⋯ menu of the inspector, and no row of buttons', async () => {
    await model();
    const s = store.s;
    const company = s.companies[0];
    const { addNode, domainOf } = await import('../canvas/state');
    const pump = addNode(s, { label: 'Valve', kind: 'concept', company, domain: domainOf(s, 'production', company), sid: 'c-valve' });
    act(() => store.openDrawer(pump));
    const inspector = screen.getByRole('complementary', { name: 'Inspector' });
    const panel = inspector.querySelector('[data-testid="concept-panel"]') as HTMLElement;
    // The headings fold their sections, and + and Add definition open forms in place; every other action is in the ⋯.
    const actions = [...panel.querySelectorAll('button')].filter((b) => !['cp-head', 'cp-add', 'cp-link'].some((c) => b.classList.contains(c)));
    expect(actions.map((b) => b.id)).toEqual(['drMore']);
    fireEvent.click(panel.querySelector('#drMore') as HTMLElement);
    expect([...document.querySelectorAll('#drMoreMenu [role^="menuitem"]')].map((b) => b.textContent)).toEqual([
      'Grow concept',
      'Lineage',
      'Expand…',
      'Rename…',
      'Move to domain product…',
      'Delete',
    ]);
  });

  // proves: US-022/C1 [part]
  it('lists the proposals in Changes, with their count on the tab, and approves them there', async () => {
    await model();
    await act(async () => {
      await store.propose({ type: 'concept', companyId: store.s.companies[0].sid as string, label: 'Pump', parentId: store.s.companies[0].sid as string, domainKey: 'production', predicate: 'makes' } as never);
    });
    await flush();
    const tab = screen.getByTestId('inspector-tab-changes');
    expect(tab.textContent).toBe(`Changes${store.ui.proposals.length}`);
    fireEvent.click(tab);
    expect(document.querySelectorAll('#propList .prop').length).toBe(store.ui.proposals.length);
    expect(document.getElementById('approveAll')).not.toBeNull();
  });

  // proves: US-010/C1, US-010/C2
  it('opens the Import page from the header, from the key I and from a file dropped on the canvas, with the dropped file chosen', async () => {
    const path = await model();
    const importPage = path.replace(/\/model$/, '/import');
    fireEvent.click(within(page('B-10').querySelector('.ph-actions') as HTMLElement).getByRole('button', { name: 'Import' }));
    await waitFor(() => expect(location.pathname).toBe(importPage));
    await go(path);
    await modelOf(HOME);
    fireEvent.keyDown(window, { key: 'i' });
    await waitFor(() => expect(location.pathname).toBe(importPage));
    await go(path);
    await modelOf(HOME);
    const detect = vi.spyOn(api, 'detectImport').mockResolvedValue({ kind: 'document', mediaType: 'text/plain', format: null } as unknown as ImportDetection);
    const file = new File(['A customer places orders.'], 'notes.txt', { type: 'text/plain' });
    fireEvent.drop(screen.getByTestId('editor-picture'), { dataTransfer: { files: [file] } });
    await waitFor(() => expect(location.pathname).toBe(importPage));
    await waitFor(() => expect(detect).toHaveBeenCalledWith(file, expect.any(AbortSignal)));
    expect(screen.getByTestId('import-chosen').textContent).toContain('notes.txt');
  });

  // proves: FR-MOD-08
  it('keeps the keys of the canvas: A arranges, D opens Domains, L the Legend, Escape closes the open menu', async () => {
    await model();
    const arrange = vi.spyOn(store, 'arrange');
    fireEvent.keyDown(window, { key: 'a' });
    expect(arrange).toHaveBeenCalledTimes(1);
    fireEvent.keyDown(window, { key: 'd' });
    expect(screen.getByTestId('toolbar-domains-popover').getAttribute('role')).toBe('menu');
    fireEvent.keyDown(window, { key: 'l' });
    expect(screen.queryByTestId('toolbar-domains-popover')).toBeNull();
    expect(screen.getByTestId('toolbar-legend-popover').querySelector('#legend')).not.toBeNull();
    fireEvent.keyDown(window, { key: 'Escape' });
    expect(screen.queryByTestId('toolbar-legend-popover')).toBeNull();
    const input = document.getElementById('say') as HTMLInputElement;
    fireEvent.keyDown(input, { key: 'a' });
    expect(arrange).toHaveBeenCalledTimes(1);
  });

  // proves: FR-MOD-08
  it('zooms from the menu of the toolbar, which shows the zoom as a percentage', async () => {
    await model();
    fireEvent.click(screen.getByTestId('toolbar-zoom'));
    fireEvent.click(screen.getByRole('menuitem', { name: 'Actual size' }));
    expect(store.s.cam.ts).toBe(1);
    expect(store.s.userZoomed).toBe(true);
    fireEvent.click(screen.getByTestId('toolbar-zoom'));
    fireEvent.click(screen.getByRole('menuitem', { name: 'Zoom in' }));
    expect(store.s.cam.ts).toBeCloseTo(1.25);
    await act(() => new Promise((r) => setTimeout(r, 300)));
    expect(screen.getByTestId('toolbar-zoom').textContent).toBe('125%');
    fireEvent.click(screen.getByTestId('toolbar-zoom'));
    fireEvent.click(screen.getByRole('menuitem', { name: 'Fit' }));
    expect(store.s.userZoomed).toBe(false);
  });
});

describe('the card of a concept', () => {
  afterEach(() => {
    vi.useRealTimers();
    act(() => resetCard());
  });

  // proves: US-021/C1, US-021/C2 FR-MOD-07
  it('opens after 300 ms of pointing, read only, beside the concept, and never for the concept the inspector shows', async () => {
    await model();
    const s = store.s;
    const company = s.companies[0];
    const { addNode, domainOf } = await import('../canvas/state');
    const pump = addNode(s, { label: 'Pump', kind: 'concept', company, domain: domainOf(s, 'production', company) });
    vi.useFakeTimers();
    act(() => pointAt(pump, 100, 120));
    act(() => vi.advanceTimersByTime(CARD_DELAY_MS - 1));
    expect(screen.queryByTestId('concept-card')).toBeNull();
    act(() => vi.advanceTimersByTime(1));
    const card = screen.getByTestId('concept-card');
    expect(card.textContent).toContain('Pump');
    expect(card.querySelector('button')).toBeNull();
    expect(card.querySelector('[id]')).toBeNull();
    expect(parseFloat(card.style.left)).toBeGreaterThan(100);
    act(() => pointAt(null, 0, 0));
    act(() => vi.advanceTimersByTime(200));
    expect(screen.queryByTestId('concept-card')).toBeNull();
    act(() => store.openDrawer(pump));
    act(() => pointAt(pump, 100, 120));
    act(() => vi.advanceTimersByTime(CARD_DELAY_MS));
    expect(screen.queryByTestId('concept-card')).toBeNull();
  });

  // proves: US-021/C1 FR-MOD-07
  it('stays while the pointer goes from the concept onto the card, and goes when the pointer leaves both', async () => {
    await model();
    const s = store.s;
    const company = s.companies[0];
    const { addNode, domainOf } = await import('../canvas/state');
    const valve = addNode(s, { label: 'Valve', kind: 'concept', company, domain: domainOf(s, 'production', company) });
    vi.useFakeTimers();
    act(() => pointAt(valve, 100, 120));
    act(() => vi.advanceTimersByTime(CARD_DELAY_MS));
    const card = screen.getByTestId('concept-card');
    act(() => pointAt(null, 0, 0));
    fireEvent.pointerEnter(card);
    act(() => vi.advanceTimersByTime(2000));
    expect(screen.getByTestId('concept-card').textContent).toContain('Valve');
    fireEvent.pointerLeave(card);
    expect(screen.queryByTestId('concept-card')).toBeNull();
  });
});

describe('Import (B-08)', () => {
  const upload: ImportResult = {
    importId: 'notes-1',
    expiresAt: '2026-09-29T13:00:00Z',
    fileName: 'notes.txt',
    origin: 'document',
    originDetail: { fileName: 'notes.txt', mediaType: 'text/plain' },
    sentences: ['A customer places orders.'],
    skipped: 0,
  };

  async function startUpload(path: string) {
    await go(path);
    await screen.findByTestId('import-drop-zone');
    vi.spyOn(api, 'detectImport').mockResolvedValue({ kind: 'document', mediaType: 'text/plain', format: null });
    let finish!: () => void;
    const pending = new Promise<ImportResult>((resolve) => {
      finish = () => resolve(upload);
    });
    const send = vi.spyOn(api, 'importSentences').mockReturnValue(pending);
    const file = new File(upload.sentences, upload.fileName, { type: 'text/plain' });
    fireEvent.change(document.getElementById('importFile') as HTMLInputElement, { target: { files: [file] } });
    await screen.findByTestId('import-detected');
    fireEvent.click(screen.getByRole('button', { name: 'Import' }));
    expect(send).toHaveBeenCalledOnce();
    return () => act(async () => {
      finish();
      await pending;
    });
  }

  it('discards an upload that finishes after Cancel, even when the Model is already open', async () => {
    const path = await model();
    const read = vi.spyOn(importing, 'importUploaded').mockResolvedValue();
    const finish = await startUpload(path.replace(/\/model$/, '/import'));
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    await modelOf(HOME);
    expect(vi.mocked(api.importSentences).mock.calls[0][2]?.aborted).toBe(true);
    await finish();
    expect(read).not.toHaveBeenCalled();
    expect(location.pathname).toBe(path);
  });

  it('leaves the next ontology’s Import page empty when a previous upload finishes', async () => {
    const path = await workspace();
    await created('Import destination');
    const next = store.s.companies.find((c) => c.name === 'Import destination')!;
    const read = vi.spyOn(importing, 'importUploaded').mockResolvedValue();
    const finish = await startUpload(path + '/items/' + store.s.companies[0].sid + '/import');
    const destination = path + '/items/' + next.sid + '/import';
    await go(destination);
    await screen.findByTestId('import-drop-zone');
    await finish();
    expect(location.pathname).toBe(destination);
    expect(screen.queryByTestId('import-chosen')).toBeNull();
    expect(read).not.toHaveBeenCalled();
  });

  it('shows the progress of a pending upload and stops waiting when the user leaves', async () => {
    const path = await model();
    const read = vi.spyOn(importing, 'importUploaded').mockResolvedValue();
    const finish = await startUpload(path.replace(/\/model$/, '/import'));
    await waitFor(() => expect(document.getElementById('importConfirm')).toHaveAttribute('aria-busy', 'true'));
    await go('/governance/overview');
    await finish();
    expect(location.pathname).toBe('/governance/overview');
    expect(read).not.toHaveBeenCalled();
  });

  it('maps an ontology file to the destination in the Import link, even when a different Model was active', async () => {
    const path = await workspace();
    await created('Before mapping');
    const home = store.s.companies[0].sid;
    expect(store.s.activeCompany?.sid).not.toBe(home);
    await go(path + '/items/' + home + '/import');
    await screen.findByTestId('import-drop-zone');
    vi.spyOn(api, 'detectImport').mockResolvedValue({ kind: 'ontology', format: 'turtle', mediaType: 'text/plain' });
    const map = vi.spyOn(api, 'importOntology').mockRejectedValue(new ApiError(403, { title: 'Forbidden', status: 403, code: 'forbidden' }));
    const file = new File(['@prefix ex: <https://example.org/> .'], 'valves.ttl', { type: 'text/turtle' });
    fireEvent.change(document.getElementById('importFile') as HTMLInputElement, { target: { files: [file] } });
    await screen.findByTestId('import-detected');
    fireEvent.click(screen.getByRole('button', { name: 'Import' }));
    await modelOf(HOME);
    expect(map).toHaveBeenCalledWith(file, expect.objectContaining({ companyId: home, format: 'turtle' }));
  });

  it('lets a replacement file be imported without waiting for the earlier upload', async () => {
    const path = await model();
    const read = vi.spyOn(importing, 'importUploaded').mockResolvedValue();
    const finish = await startUpload(path.replace(/\/model$/, '/import'));
    await waitFor(() => expect(document.getElementById('importConfirm')).toHaveAttribute('aria-busy', 'true'));
    const replacement = new File(['A pump has a valve.'], 'pump.txt', { type: 'text/plain' });
    vi.mocked(api.importSentences).mockResolvedValueOnce({ ...upload, importId: 'pump-1', fileName: replacement.name });
    fireEvent.change(document.getElementById('importFile') as HTMLInputElement, { target: { files: [replacement] } });
    await screen.findByTestId('import-detected');
    expect(screen.getByRole('button', { name: 'Import' })).toBeEnabled();
    fireEvent.click(screen.getByRole('button', { name: 'Import' }));
    await modelOf(HOME);
    await finish();
    expect(read).toHaveBeenCalledOnce();
    expect(read.mock.calls[0][0]).toBe(replacement);
  });

  it('discards an upload and its file when the session changes', async () => {
    const path = await model();
    const read = vi.spyOn(importing, 'importUploaded').mockResolvedValue();
    const finish = await startUpload(path.replace(/\/model$/, '/import'));
    await act(async () => {
      store.nextSession();
      await store.reloadScene();
    });
    await finish();
    expect(read).not.toHaveBeenCalled();
    expect(screen.queryByTestId('import-chosen')).toBeNull();
  });

  it('reads a document for the ontology in the Import link, even when a different Model was active', async () => {
    const path = await workspace();
    await created('Previously open');
    const home = store.s.companies[0].sid;
    expect(store.s.activeCompany?.sid).not.toBe(home);
    const read = vi.spyOn(api, 'startDocumentExtraction').mockRejectedValue(new Error('Unavailable'));
    const parse = vi.spyOn(api, 'teachParse').mockRejectedValue(new ApiError(403, { title: 'Forbidden', status: 403, code: 'forbidden' }));
    const skip = store.s.SKIP;
    store.s.SKIP = true;
    try {
      const finish = await startUpload(path + '/items/' + home + '/import');
      await finish();
      await waitFor(() => expect(store.ui.importing).toBe(false));
      expect(read).toHaveBeenCalledWith(upload.importId, home);
      expect(parse).toHaveBeenCalledWith(expect.objectContaining({ companyId: home, importRef: { importId: upload.importId, sentenceIndex: 0 } }));
    } finally {
      store.s.SKIP = skip;
    }
  });

  it('offers no upload when the ontology cannot be read', async () => {
    const path = await workspace();
    vi.spyOn(api, 'getOntology').mockRejectedValue(new ApiError(403, { title: 'Forbidden', status: 403, code: 'forbidden' }));
    await act(async () => {
      history.pushState(null, '', path + '/items/denied/import');
      dispatchEvent(new PopStateEvent('popstate'));
    });
    await waitFor(() => expect(page('B-08')?.getAttribute('data-state')).toBe('no-permission'));
    expect(screen.queryByTestId('import-drop-zone')).toBeNull();
  });

  // proves: US-010/C4
  it('detects a chosen file, offers Read as, and imports it on the Model read the way chosen', async () => {
    const path = await model();
    await go(path.replace(/\/model$/, '/import'));
    await waitFor(() => expect(page('B-08')?.getAttribute('data-state')).toBe('ready'));
    vi.spyOn(api, 'detectImport').mockResolvedValue({ kind: 'document', mediaType: 'text/plain', format: null } as unknown as ImportDetection);
    const imported = { importId: 'imp-1', fileName: 'notes.txt', sentences: ['A customer places orders.'], skipped: 0 } as unknown as ImportResult;
    const upload = vi.spyOn(api, 'importSentences').mockResolvedValue(imported);
    const read = vi.spyOn(importing, 'importUploaded').mockResolvedValue();
    expect(screen.getByRole('button', { name: 'Import' })).toBeDisabled();
    const file = new File(['A customer places orders.'], 'notes.txt', { type: 'text/plain' });
    fireEvent.change(document.getElementById('importFile') as HTMLInputElement, { target: { files: [file] } });
    expect((await screen.findByTestId('import-detected')).textContent).toBe('Detected as Document (whole)');
    fireEvent.change(screen.getByLabelText('Read as'), { target: { value: 'sentences' } });
    fireEvent.click(screen.getByRole('button', { name: 'Import' }));
    await waitFor(() => expect(location.pathname).toBe(path));
    expect(upload).toHaveBeenCalledWith(file, 'text/plain', expect.any(AbortSignal));
    expect(read).toHaveBeenCalledWith(file, expect.objectContaining({ kind: 'document' }), 'sentences', imported, store.s.companies[0].sid);
  });

  // proves: US-010/C4 FR-CAP-13
  it('keeps a document refused at the monthly cap of text recognition chosen, says why, and disables Import for it', async () => {
    const path = await model();
    const importPath = path.replace(/\/model$/, '/import');
    await go(importPath);
    await waitFor(() => expect(page('B-08')?.getAttribute('data-state')).toBe('ready'));
    vi.spyOn(api, 'detectImport').mockResolvedValue({ kind: 'document', mediaType: 'application/pdf', format: null } as unknown as ImportDetection);
    // The API's refusal of an upload whose scanned pages would pass the organization's monthly OCR page cap.
    vi.spyOn(api, 'importSentences').mockRejectedValue(
      new ApiError(429, { title: 'Too Many Requests', status: 429, code: 'ocr_monthly_cap_reached', detail: 'the monthly OCR page cap is reached' }),
    );
    const read = vi.spyOn(importing, 'importUploaded').mockResolvedValue();
    fireEvent.change(document.getElementById('importFile') as HTMLInputElement, { target: { files: [new File(['%PDF-1.7'], 'scan.pdf', { type: 'application/pdf' })] } });
    await screen.findByTestId('import-detected');
    fireEvent.click(screen.getByRole('button', { name: 'Import' }));
    expect((await screen.findByRole('alert')).textContent).toBe(
      "scan.pdf was not read: this month's pages for text recognition are used up. Ask an administrator to raise the limit.",
    );
    expect(location.pathname).toBe(importPath);
    expect(screen.getByTestId('import-chosen').textContent).toContain('scan.pdf');
    expect(screen.getByRole('button', { name: 'Import' })).toBeDisabled();
    expect(read).not.toHaveBeenCalled();
  });

  // proves: FR-CAP-13
  it('tells a document refused because text recognition is off from one refused at the monthly cap', async () => {
    const path = await model();
    await go(path.replace(/\/model$/, '/import'));
    await waitFor(() => expect(page('B-08')?.getAttribute('data-state')).toBe('ready'));
    vi.spyOn(api, 'detectImport').mockResolvedValue({ kind: 'document', mediaType: 'application/pdf', format: null } as unknown as ImportDetection);
    vi.spyOn(api, 'importSentences').mockRejectedValue(
      new ApiError(503, { title: 'Unavailable', status: 503, code: 'unavailable', detail: 'internal OCR provider diagnostic' }),
    );
    fireEvent.change(document.getElementById('importFile') as HTMLInputElement, { target: { files: [new File(['%PDF-1.7'], 'scan.pdf', { type: 'application/pdf' })] } });
    await screen.findByTestId('import-detected');
    fireEvent.click(screen.getByRole('button', { name: 'Import' }));
    expect((await screen.findByRole('alert')).textContent).toBe('scan.pdf could not be read: text recognition is unavailable');
    expect(screen.getByRole('button', { name: 'Import' })).toBeDisabled();
  });

  it('never displays the server title, detail or exception when detection fails', async () => {
    const path = await model();
    await go(path.replace(/\/model$/, '/import'));
    await waitFor(() => expect(page('B-08')?.getAttribute('data-state')).toBe('ready'));
    const detect = vi.spyOn(api, 'detectImport');
    for (const [index, error] of [
      new ApiError(500, { title: 'Private title', status: 500, code: 'internal', detail: 'Private diagnostic' }),
      new ApiError(500, { title: 'Private title', status: 500, code: 'constructor' }),
      new Error('Private exception'),
    ].entries()) {
      detect.mockRejectedValueOnce(error);
      const file = new File(['x'], 'notes-' + index + '.txt');
      fireEvent.change(document.getElementById('importFile') as HTMLInputElement, { target: { files: [file] } });
      await waitFor(() => expect(screen.getByRole('alert').textContent).toBe(file.name + ' could not be read: try again'));
      expect(screen.queryByText(/Private/)).toBeNull();
      expect(screen.getByRole('button', { name: 'Import' })).toBeDisabled();
    }
  });

  it('shows why a file cannot be read, in place of what it was detected as', async () => {
    const path = await model();
    await go(path.replace(/\/model$/, '/import'));
    await waitFor(() => expect(page('B-08')?.getAttribute('data-state')).toBe('ready'));
    vi.spyOn(api, 'detectImport').mockRejectedValue(new ApiError(415, { title: 'Unsupported', status: 415, code: 'unsupported_media_type', detail: 'private decoder diagnostic' }));
    fireEvent.change(document.getElementById('importFile') as HTMLInputElement, { target: { files: [new File(['x'], 'diagram.png')] } });
    expect((await screen.findByRole('alert')).textContent).toBe('diagram.png could not be read: this file format is not supported');
    expect(screen.queryByTestId('import-detected')).toBeNull();
    expect(screen.getByRole('button', { name: 'Import' })).toBeDisabled();
  });
});

describe('the first page and the keys of the frame', () => {
  // proves: US-001/C3 [part]
  it('opens Workspaces at / and a deep link to the Model at its address', async () => {
    const path = await model();
    cleanup();
    history.pushState(null, '', path);
    render(<App />);
    await modelOf(HOME);
    expect(location.pathname).toBe(path);
  });

  it('G opens Governance from the Model, where the v1 Studio no longer handles it', async () => {
    await model();
    fireEvent.keyDown(window, { key: 'g' });
    await waitFor(() => expect(location.pathname).toBe('/governance/overview'));
  });
});

describe('the audit log, read only where it is shown', () => {
  // Regression: every page of every area read the audit log, so a Builder opening the Model got
  // the toast "Unavailable · Reading the audit log requires Administrator, Governor or Auditor".
  it('is not read when the Model opens, so no refusal can reach the person', async () => {
    const read = vi.spyOn(api, 'listAudit').mockRejectedValue(
      new ApiError(403, { title: 'Forbidden', status: 403, code: 'forbidden', detail: 'Reading the audit log requires Administrator, Governor or Auditor' }),
    );
    await model();
    await flush();
    expect(read).not.toHaveBeenCalled();
    expect(store.ui.toasts.map((t) => t.strong)).not.toContain('Unavailable');
  });
});

describe('the pages of the other areas, reached from the Model', () => {
  // Regression: the frame stays mounted from the first page on, so the audit log read at sign-in
  // went stale; it is read again when the person enters an area, as the admin portal of v1 did.
  it('reads the audit log again when the person goes from the Model to Governance', async () => {
    await model();
    const read = vi.spyOn(api, 'listAudit');
    await go('/governance/audit-log');
    await flush();
    expect(read).toHaveBeenCalledTimes(1);
  });
});

describe('the proposal bar of the Model (B-10)', () => {
  /** Every word the bar shows or says: its text, its placeholder, its titles and its labels. */
  const words = (form: HTMLElement) =>
    [form.textContent, ...[form, ...form.querySelectorAll('*')].flatMap((el) => ['placeholder', 'title', 'aria-label'].map((a) => el.getAttribute(a) ?? ''))].join(' ');

  it('proposes with the hint of the contract, and never says Teach', async () => {
    await model();
    const form = screen.getByTestId('proposal-bar');
    expect(form.id).toBe('bar-form');
    expect(screen.getByTestId('proposal-bar-input').getAttribute('placeholder')).toBe(HINT);
    const submit = screen.getByTestId('proposal-bar-submit');
    expect(submit.textContent).toBe('Propose');
    expect(submit.id).toBe('teach');
    expect(words(form)).not.toMatch(/teach/i);
  });

  it('belongs to the open ontology: no picker of ontologies, the field shown with several ontologies', async () => {
    await workspace();
    await created('Sixth line');
    fireEvent.click(screen.getByRole('link', { name: 'Sixth line' }));
    await modelOf('Sixth line');
    const form = screen.getByTestId('proposal-bar');
    expect(form.querySelector('select')).toBeNull();
    expect(document.getElementById('companySel')).toBeNull();
    expect(screen.getByTestId('proposal-bar-input')).toBeVisible();
    expect(store.s.activeCompany?.name).toBe('Sixth line');
  });
});

describe('the legend of the Model (B-10)', () => {
  it('reads the five lines with the words of V2', async () => {
    await model();
    fireEvent.keyDown(window, { key: 'l' });
    const legend = screen.getByTestId('toolbar-legend-popover');
    expect([...legend.querySelectorAll('li b')].map((b) => b.textContent)).toEqual(['Relationship', 'Is a', 'Equivalent to', 'Conflict', 'Waiting for approval']);
    expect(legend.textContent).not.toMatch(/compan/i);
  });
});

describe('the Export of the Model (B-10)', () => {
  it('opens with its title only, the scopes of the contract and a Cancel', async () => {
    await model();
    fireEvent.click(within(page('B-10').querySelector('.ph-actions') as HTMLElement).getByRole('button', { name: 'Export' }));
    const dlg = await waitFor(() => document.querySelector('.dlg') as HTMLElement);
    expect(dlg.querySelector('.dh b')?.textContent).toBe('Export ontology');
    expect(dlg.querySelector('.dh span')).toBeNull();
    const scope = dlg.querySelector('#exScope') as HTMLSelectElement;
    expect([...scope.options].map((o) => o.textContent)).toEqual(['Everything you can read', 'This ontology', 'One domain product']);
    expect([...dlg.querySelectorAll('.df .btn')].map((b) => b.textContent)).toEqual(['Cancel', 'Export']);
  });
});

describe('the Model while it loads (B-10)', () => {
  it('shows the skeleton of the toolbar and of the inspector, a grey canvas and no empty breadcrumb', async () => {
    const path = await model();
    cleanup();
    vi.spyOn(api, 'getOntology').mockReturnValue(new Promise(() => undefined));
    const { forgetAll } = await import('./data');
    forgetAll();
    history.pushState(null, '', path);
    render(<App />);
    await waitFor(() => expect(page('B-10')?.getAttribute('data-state')).toBe('loading'));
    const root = page('B-10');
    expect(root.querySelector('.ph-crumbs')).toBeNull();
    expect(root.querySelectorAll('.editor-toolbar .ps-pill').length).toBeGreaterThan(0);
    expect(root.querySelector('.editor-picture.ps-canvas')).not.toBeNull();
    expect(within(screen.getByTestId('shell-inspector')).getByTestId('inspector-skeleton')).toBeInTheDocument();
  });
});
