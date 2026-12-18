import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';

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

describe('App', () => {
  it('renders the reference shell around the canvas', async () => {
    render(<App />);
    expect(screen.getByLabelText('Living ontology visualisation')).toBeInTheDocument();
    expect(screen.getByText('Proposed changes')).toBeInTheDocument();
    expect(screen.getByLabelText('How to read the lines')).toBeInTheDocument();
    expect(await screen.findByPlaceholderText('Teach Northwind Industries…')).toBeInTheDocument();
    expect(document.getElementById('next')).toBeNull();
    expect(document.getElementById('finalise')).toBeNull();
    expect(document.getElementById('sceneNum')).toBeNull();
  });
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

describe('the v1 Studio and the pages of the areas', () => {
  afterEach(() => {
    cleanup();
    history.pushState(null, '', '/');
  });

  it('keeps the v1 Studio, its canvas and its caption mounted while a page of an area is open', async () => {
    render(<App />);
    await screen.findByPlaceholderText('Teach Northwind Industries…');
    const canvas = screen.getByLabelText('Living ontology visualisation');
    const caption = document.getElementById('teachMore');
    await go('/governance/overview');
    await flush();
    expect(document.querySelector('[data-page="G-01"]')).not.toBeNull();
    await go('/');
    await flush();
    expect(screen.getByLabelText('Living ontology visualisation')).toBe(canvas);
    expect(document.getElementById('teachMore')).toBe(caption);
  });

  it('Edit on the Relationships page opens the relationship box on the canvas with its action field focused', async () => {
    render(<App />);
    await screen.findByPlaceholderText('Teach Northwind Industries…');
    relate();
    await go('/catalog/relationships');
    await flush();
    fireEvent.click(document.querySelector('#lstRelations tbody tr td.act button.more') as HTMLButtonElement);
    fireEvent.click(document.querySelector('.dr-menu button[data-fn="edit"]') as HTMLButtonElement);
    await flush();
    expect(location.pathname).toBe('/');
    expect(document.activeElement?.id).toBe('lbAction');
  });

  // proves: US-001/C6 [part]
  it('puts the column name on every cell of the tables of the area pages, for the phone layout', async () => {
    render(<App />);
    await screen.findByPlaceholderText('Teach Northwind Industries…');
    relate();
    await go('/catalog/concepts');
    await flush();
    const cells = [...document.querySelectorAll('[data-page="G-08"] table.tbl tbody td')];
    expect(cells.length).toBeGreaterThan(0);
    for (const cell of cells) expect(cell.hasAttribute('data-label')).toBe(true);
  });
});
