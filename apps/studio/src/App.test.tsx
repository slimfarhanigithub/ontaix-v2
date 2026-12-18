import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';

import { App } from './App';
import { API_V2_BASE } from './api/client';
import { installMockFetch } from './api/mock/install';
import { createMockServer } from './api/mock/server';
import { addLink, addNode, domainOf } from './canvas/state';
import { store } from './store/store';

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

/** Moves the router as a link does, without a reload. */
const go = (path: string) =>
  act(() => {
    history.pushState(null, '', path);
    dispatchEvent(new PopStateEvent('popstate'));
  });
const flush = () => act(() => new Promise((r) => setTimeout(r, 50)));

/** Two approved concepts of the loaded company and a relationship between them, as the canvas holds them. */
function relate(): void {
  const s = store.s;
  const company = s.companies[0];
  const sales = domainOf(s, 'sales', company);
  const customer = addNode(s, { label: 'Customer', kind: 'concept', company, domain: sales, parent: company.root ?? undefined });
  const order = addNode(s, { label: 'Sales order', kind: 'concept', company, domain: sales, parent: customer });
  addLink(s, customer, order, 'rel', 120, 'places');
  store.bump();
}

/** Opens the Model of the home ontology the way a person does: Workspaces, then its name in the table. */
async function openModel(): Promise<void> {
  const link = await screen.findByRole('link', { name: 'First line' }, { timeout: 5000 });
  fireEvent.click(link);
  await screen.findByPlaceholderText('Describe a change to this model');
}

describe('Workspaces, the Model and the pages of the areas', () => {
  afterEach(() => {
    cleanup();
    history.pushState(null, '', '/');
  });

  // proves: US-020/C1 [part]
  it('opens on Workspaces, whose table opens the Model: the canvas, the bar, the toolbar and the inspector with Changes', async () => {
    render(<App />);
    await screen.findByRole('link', { name: 'First line' }, { timeout: 5000 });
    expect(location.pathname).toMatch(/^\/workspaces\/[^/]+$/);
    expect(document.querySelector('[data-page="B-02"]')?.getAttribute('data-state')).toBe('ready');
    await openModel();
    expect(location.pathname).toMatch(/^\/workspaces\/[^/]+\/items\/[^/]+\/model$/);
    expect(document.querySelector('[data-page="B-10"]')?.getAttribute('data-state')).toBe('ready');
    expect(screen.getByLabelText('Living ontology visualisation')).toBeInTheDocument();
    expect(screen.getByTestId('toolbar-arrange')).toBeInTheDocument();
    fireEvent.click(screen.getByTestId('inspector-tab-changes'));
    expect(screen.getByText('Approve all')).toBeInTheDocument();
    expect(document.getElementById('next')).toBeNull();
    expect(document.getElementById('finalise')).toBeNull();
    expect(document.getElementById('sceneNum')).toBeNull();
  });

  it('keeps the caption and the proposals when the person leaves the Model for a page of an area and comes back', async () => {
    render(<App />);
    await openModel();
    const model = location.pathname;
    act(() => store.caption('Understood 1 statement', 'Pump is a product.'));
    expect(document.getElementById('teachMore')?.textContent).toContain('Understood 1 statement');
    await go('/governance/overview');
    await flush();
    expect(document.querySelector('[data-page="G-01"]')).not.toBeNull();
    await go(model);
    await screen.findByPlaceholderText('Describe a change to this model');
    expect(document.getElementById('teachMore')?.textContent).toContain('Understood 1 statement');
    expect(store.ui.caption.text).toBe('Pump is a product.');
  });

  it('Edit on the Relationships page opens the relationship box on the Model with its action field focused', async () => {
    render(<App />);
    await openModel();
    const model = location.pathname;
    relate();
    await go('/catalog/relationships');
    await flush();
    fireEvent.click(document.querySelector('#lstRelations tbody tr td.act button.more') as HTMLButtonElement);
    fireEvent.click(document.querySelector('.dr-menu button[data-fn="edit"]') as HTMLButtonElement);
    await flush();
    await waitFor(() => expect(location.pathname).toBe(model));
    await waitFor(() => expect(document.activeElement?.id).toBe('lbAction'));
  });

  // proves: US-001/C6 [part]
  it('puts the column name on every cell of the tables of the area pages, for the phone layout', async () => {
    render(<App />);
    await openModel();
    relate();
    await go('/catalog/concepts');
    await flush();
    const cells = [...document.querySelectorAll('[data-page="G-08"] table.tbl tbody td')];
    expect(cells.length).toBeGreaterThan(0);
    for (const cell of cells) expect(cell.hasAttribute('data-label')).toBe(true);
  });
});
