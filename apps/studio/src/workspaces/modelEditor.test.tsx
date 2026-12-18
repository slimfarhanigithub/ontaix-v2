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
import type { Proposal } from '../api/types';
import type { Node as Cell } from '../canvas/types';
import { store } from '../store/store';
import { CARD_DELAY_MS, pointAt, resetCard } from './ConceptCard';
import { closePopover, FOLDED_KEY } from './modelUi';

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
  fireEvent.click(await screen.findByRole('link', { name: HOME }));
  await modelOf(HOME);
}

/** Two approved concepts, Pump and Valve, Pump `feeds` Valve, in the first ontology. */
async function twoConcepts(): Promise<{ pump: Cell; valve: Cell }> {
  const { addNode, addLink, domainOf } = await import('../canvas/state');
  const s = store.s;
  const company = s.companies[0];
  const domain = domainOf(s, 'production', company);
  const pump = addNode(s, { label: 'Pump', kind: 'concept', company, domain, parent: company.root ?? undefined, sid: 'c-pump' });
  const valve = addNode(s, { label: 'Valve', kind: 'concept', company, domain, parent: company.root ?? undefined, sid: 'c-valve' });
  addLink(s, pump, valve, 'rel', 230, 'feeds');
  return { pump, valve };
}

describe('the keys of the Model', () => {
  // proves: D-172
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
    expect(headings).toEqual(['Properties 0', 'Relationships 1']);
    expect(within(panel).getByRole('button', { name: 'Add relationship' })).toBeInTheDocument();
    expect(within(panel).getByTestId('concept-section-relationships').querySelector('li')?.textContent).toBe('Pump feeds Valve');
  });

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

describe('the ⋯ of the inspector and Add domain product', () => {
  it('draws the ⋯ of a domain product as every other ⋯, with the words of V2', async () => {
    await model();
    const row = within(inspector()).getByTestId('inspector-section-domain-products').querySelector('li') as HTMLElement;
    const more = row.querySelector('button.more') as HTMLElement;
    expect(more.closest('.model-inspector')).not.toBeNull();
    fireEvent.click(more);
    expect([...document.querySelectorAll('.dr-menu [role="menuitem"]')].map((b) => b.textContent)).toEqual(['Rename…', 'Change colour…', 'Delete…']);
  });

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

describe('the Changes tab', () => {
  it('says No changes waiting with nothing to decide, and Approve all stays disabled', async () => {
    await model();
    fireEvent.click(screen.getByTestId('inspector-tab-changes'));
    const empty = within(inspector()).getByTestId('changes-empty');
    expect(empty.querySelector('h3')?.textContent).toBe('No changes waiting');
    expect(empty.querySelector('p')?.textContent).toBe('What the bar, an import or a person proposes waits here for approval.');
    expect(document.getElementById('approveAll')).toBeDisabled();
    expect(document.getElementById('rejectAll')).toBeDisabled();
  });

  it('marks what the bar drafted as Drafted by AI, a change by hand with its author, and keeps Approve and Reject on the card', async () => {
    await model();
    const company = store.s.companies[0];
    await act(async () => {
      await api.createProposalBatch([{ type: 'concept', companyId: company.sid as string, label: 'Pump', parentId: company.root?.sid as string, domainKey: 'production', action: 'makes' }], null);
    });
    await flush();
    fireEvent.click(screen.getByTestId('inspector-tab-changes'));
    const card = (await within(inspector()).findAllByTestId('proposal-card'))[0];
    expect(card.classList.contains('prop')).toBe(true);
    expect(card.querySelector('.mc-type')?.textContent).toBe('Concept');
    expect(card.querySelector('.mc-origin')?.textContent).toBe('Drafted by AI');
    expect(within(card).getByRole('button', { name: 'Approve' }).classList.contains('ok')).toBe(true);
    expect(within(card).getByRole('button', { name: 'Reject' })).toBeInTheDocument();
    expect(document.getElementById('approveAll')).not.toBeDisabled();
    await act(async () => {
      await api.proposeCreateDomain({ name: 'Sustainability', color: '#2a7d5f' });
    });
    await flush();
    const byHand = within(inspector())
      .getAllByTestId('proposal-card')
      .find((c) => c.querySelector('.mc-type')?.textContent === 'Domain product') as HTMLElement;
    expect(byHand.querySelector('.mc-origin')?.textContent).toMatch(/^Proposed by \S/);
    expect(byHand.querySelector('.mc-origin')?.classList.contains('badge')).toBe(false);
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
