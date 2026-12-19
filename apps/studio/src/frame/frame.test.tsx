import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';

import { api } from '../api/client';
import type { Area, Me, Settings } from '../api/types';
import { AREA_ROUTES } from '../areas/routes';
import { auth } from '../auth/authStore';
import { json, problem, session, stubFetch } from '../auth/fetchStub';
import { Gate } from '../auth/Gate';
import { addCompany, addNode, domainOf } from '../canvas/state';
import { store } from '../store/store';
import { INSPECTOR_WIDTH_KEY } from './Inspector';
import { PANEL_FOLDED_KEY } from './AreaPanel';
import { Frame } from './Frame';
import { meStore } from './meStore';
import { ProfilePage } from './ProfilePage';

const flush = () => act(() => new Promise((r) => setTimeout(r, 0)));

const person = (areas: Area[]): Me => ({
  user: { id: 'u-1', name: 'Ana Ruiz', email: 'ana@acme.example', groups: [] },
  organization: { id: 'org-1', name: 'Acme' },
  roles: [],
  areas,
});

const ALL: Area[] = ['workspaces', 'catalog', 'monitor', 'governance', 'admin_portal'];

const settings = {
  voice: true,
  importDocs: true,
  liveTeaching: true,
  everyoneTeaches: false,
  approvalRequired: true,
  twoApprovers: false,
  autoAttrs: false,
  notifyOwners: true,
  multiCompany: true,
  companyCreation: true,
  crossCompany: true,
  animations: true,
  coverageDefault: false,
  legend: true,
  readOnlyConnectors: true,
  refresh: '15 min',
  agentAccess: true,
  costCap: true,
  llmMonthlyTokenCap: 0,
  ocrMonthlyPageCap: 0,
} as Settings;

/** A loaded model with one company and one concept in its Sales domain product. */
function model(): void {
  const s = store.s;
  s.nodes.length = 0;
  s.links.length = 0;
  s.companies.length = 0;
  s.DOMAINS = [];
  const a = addCompany(s, 'First line', '');
  const sales = domainOf(s, 'sales', a);
  if (sales) sales.sid = 'dp-sales';
  addNode(s, { label: 'Customer', kind: 'concept', company: a, domain: sales });
  store.ui.settings = settings;
  store.ui.status = 'ready';
}

async function openAt(path: string, areas: Area[] | Error | Me) {
  vi.spyOn(store, 'load').mockResolvedValue(undefined);
  vi.spyOn(api, 'listAudit').mockResolvedValue({ items: [], page: 1, pageSize: 120, total: 0 });
  vi.spyOn(api, 'getMe').mockImplementation(() => (areas instanceof Error ? Promise.reject(areas) : Promise.resolve(Array.isArray(areas) ? person(areas) : areas)));
  const view = render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route element={<Frame />}>
          {AREA_ROUTES.map((r) => (
            <Route key={r.path} path={r.path} element={r.element} />
          ))}
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="*" element={null} />
        </Route>
      </Routes>
    </MemoryRouter>,
  );
  await flush();
  return view;
}

const page = () => document.querySelector('section[data-page]') as HTMLElement;

beforeAll(() => {
  // jsdom has no 2d canvas; the v1 Studio, mounted behind the frame, only needs a context that accepts calls.
  const ctx = new Proxy({} as CanvasRenderingContext2D, {
    get: (_t, prop) => (prop === 'canvas' ? {} : () => ({ addColorStop() {} })),
    set: () => true,
  });
  HTMLCanvasElement.prototype.getContext = (() => ctx) as unknown as typeof HTMLCanvasElement.prototype.getContext;
});

beforeEach(() => {
  model();
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  meStore.reset();
  localStorage.clear();
});

describe('the rail', () => {
  // proves: US-001/C1
  // proves: FR-WSP-25 [part]
  it('shows the areas GET /v2/me opens, in the rail order, Admin portal alone at the bottom, and no other', async () => {
    await openAt('/catalog/concepts', ['admin_portal', 'governance', 'catalog']);
    const rail = screen.getByRole('navigation', { name: 'Areas' });
    const items = [...rail.querySelectorAll('a')];
    expect(items.map((a) => a.getAttribute('data-testid'))).toEqual(['rail-item-catalog', 'rail-item-governance', 'rail-item-admin']);
    expect(items.map((a) => a.textContent)).toEqual(['Catalog', 'Governance', 'Admin portal']);
    expect(rail.querySelector('.rail-bottom')?.textContent).toBe('Admin portal');
    expect(screen.getByTestId('rail-item-catalog').getAttribute('aria-current')).toBe('page');
    expect(screen.getByTestId('rail-item-governance').getAttribute('aria-current')).toBeNull();
    expect(screen.queryByTestId('rail-item-monitor')).toBeNull();
  });

  // proves: US-001/C1
  // proves: FR-WSP-25 [part]
  it('shows No area to a person whose roles open none, with the organization and Sign out', async () => {
    await openAt('/catalog/concepts', []);
    expect(page().getAttribute('data-page')).toBe('C-04');
    expect(page().getAttribute('data-state')).toBe('no-permission');
    expect(page().textContent).toContain('No access');
    expect(page().textContent).toContain('Your roles open no area of Ontaix. An administrator of Acme can give you a role.');
    expect(screen.getByRole('button', { name: 'Sign out' })).toBeInTheDocument();
    expect(screen.getByRole('navigation', { name: 'Areas' }).querySelectorAll('a')).toHaveLength(0);
    expect(screen.queryByTestId('shell-panel')).toBeNull();
  });

  // proves: US-001/C2
  it('links the active area to the current page on the first render and after a page change', async () => {
    await openAt('/catalog/concepts', ALL);
    const catalog = screen.getByTestId('rail-item-catalog');
    expect(catalog.getAttribute('href')).toBe('/catalog/concepts');
    fireEvent.click(within(screen.getByTestId('shell-panel')).getByRole('link', { name: 'Relationships' }));
    await flush();
    expect(catalog.getAttribute('href')).toBe('/catalog/relationships');
    fireEvent.click(catalog);
    await flush();
    expect(page().getAttribute('data-page')).toBe('G-08');
    expect(screen.getByRole('heading', { name: 'Relationships' })).toBeInTheDocument();
  });

  // proves: US-001/C2
  it('opens an area on the last page the person opened in it', async () => {
    const view = await openAt('/governance/audit-log', ALL);
    expect(page().getAttribute('data-page')).toBe('G-17');
    view.unmount();
    meStore.reset();
    await openAt('/catalog/concepts', ALL);
    expect(screen.getByTestId('rail-item-governance').getAttribute('href')).toBe('/governance/audit-log');
    expect(screen.getByTestId('rail-item-monitor').getAttribute('href')).toBe('/monitor/cost');
    expect(screen.getByTestId('rail-item-workspaces').getAttribute('href')).toBe('/workspaces');
  });
});

describe('the pages of the frame', () => {
  // proves: US-001/C3
  it('shows No access in place of a page of an area the person may not open', async () => {
    await openAt('/admin/organization', ['catalog']);
    expect(page().getAttribute('data-page')).toBe('C-04');
    expect(page().getAttribute('data-state')).toBe('no-permission');
    expect(page().textContent).toContain('No access');
    expect(page().textContent).toContain('Page: Organization');
    expect(page().textContent).toContain('Administrators of the organization can give you access.');
    expect(screen.getByRole('button', { name: 'Back' })).toBeInTheDocument();
    expect(screen.queryByTestId('shell-panel')).toBeNull();
  });

  // proves: US-001/C3
  it('shows Not found for an address that names nothing, with the first area of the rail', async () => {
    await openAt('/catalog/nothing-here', ['catalog', 'governance']);
    expect(page().getAttribute('data-state')).toBe('not-found');
    expect(page().textContent).toContain('Page not found');
    expect(page().textContent).toContain('This page does not exist, or what it showed was deleted.');
    fireEvent.click(screen.getByRole('button', { name: 'Go to Catalog' }));
    await flush();
    expect(page().getAttribute('data-page')).toBe('G-05');
  });

  it('shows the error page when the person could not be read, and Try again reads it again', async () => {
    await openAt('/catalog/concepts', new Error('down'));
    expect(page().getAttribute('data-state')).toBe('error');
    expect(screen.getByTestId('shell-header')).toBeInTheDocument();
    expect(screen.queryAllByTestId(/^rail-item-/)).toHaveLength(0);
    vi.mocked(api.getMe).mockResolvedValue(person(ALL));
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
    await flush();
    expect(page().getAttribute('data-page')).toBe('G-08');
  });

  // proves: US-001/C11
  // proves: US-001/C4
  // proves: FR-WSP-25 [part]
  it('has the header with the product name linking to the first page, the search, the person and nothing else, and a skip link', async () => {
    await openAt('/governance/overview', ['governance']);
    const header = screen.getByTestId('shell-header');
    expect(header.tagName).toBe('HEADER');
    expect(screen.getByRole('link', { name: 'Ontaix' }).getAttribute('href')).toBe('/governance/overview');
    expect([...header.querySelectorAll('a, button')].map((e) => e.getAttribute('aria-label') ?? e.textContent)).toEqual(['Ontaix', 'Search', 'Account menu']);
    expect(screen.getByTestId('shell-person').textContent).toBe('AR');
    expect(header.textContent).not.toMatch(/Acme|Administrator|Governor|version/i);
    expect(screen.getByRole('link', { name: 'Skip to content' }).getAttribute('href')).toBe('#main');
    expect(screen.getByRole('main').id).toBe('main');
  });
});

describe('the panel', () => {
  // proves: US-001/C2 US-001/C9
  it('lists the pages of the area, the active one current, and keeps its folded state in the browser', async () => {
    await openAt('/admin/policies', ALL);
    const panel = screen.getByTestId('shell-panel');
    expect(panel.getAttribute('aria-label')).toBe('Admin portal');
    expect(panel.querySelector('.panel-heading')?.textContent).toBe('Settings');
    expect([...panel.querySelectorAll('.panel-item')].map((a) => a.getAttribute('data-testid'))).toEqual(['panel-item-organization', 'panel-item-policies']);
    expect(screen.getByTestId('panel-item-policies').getAttribute('aria-current')).toBe('page');
    fireEvent.click(screen.getByRole('button', { name: 'Fold panel' }));
    expect(screen.queryByTestId('shell-panel')).toBeNull();
    expect(localStorage.getItem(PANEL_FOLDED_KEY)).toBe('1');
    fireEvent.click(screen.getByRole('button', { name: 'Unfold panel' }));
    expect(screen.getByTestId('shell-panel')).toBeInTheDocument();
    expect(localStorage.getItem(PANEL_FOLDED_KEY)).toBe('0');
  });

  // proves: US-001/C9
  it('moves between the pages of the area', async () => {
    await openAt('/catalog/domain-products', ALL);
    fireEvent.click(screen.getByTestId('panel-item-concepts'));
    await flush();
    expect(page().getAttribute('data-page')).toBe('G-08');
    expect(page().querySelector('h1')?.textContent).toBe('Concepts');
  });
});

describe('the inspector', () => {
  // proves: US-001/C8 [part]
  it('keeps focus in the full-screen inspector and returns it to the selected product or unfold button', async () => {
    vi.stubGlobal('matchMedia', (q: string) => ({
      matches: q.includes('max-width: 899px') || q.includes('max-width: 1279px'),
      media: q, addEventListener() {}, removeEventListener() {},
    }));
    await openAt('/catalog/domain-products', ALL);
    const product = screen.getByRole('button', { name: 'Sales' });
    product.focus();
    fireEvent.click(product);
    await flush();
    const close = screen.getByRole('button', { name: 'Close inspector' });
    expect(close).toHaveFocus();
    expect(fireEvent.keyDown(close, { key: 'Tab' })).toBe(false);
    expect(fireEvent.keyDown(close, { key: 'Tab', shiftKey: true })).toBe(false);
    expect(close).toHaveFocus();
    fireEvent.keyDown(close, { key: 'Escape' });
    await flush();
    expect(product).toHaveFocus();
    expect(product).toHaveAttribute('aria-pressed', 'true');
    const unfold = screen.getByRole('button', { name: 'Unfold inspector' });
    unfold.focus();
    fireEvent.click(unfold);
    await flush();
    fireEvent.click(screen.getByRole('button', { name: 'Close inspector' }));
    await flush();
    expect(screen.getByRole('button', { name: 'Unfold inspector' })).toHaveFocus();
  });

  it('is absent with nothing selected, opens with a domain product, folds with P and resizes from 320 to 520 px', async () => {
    await openAt('/catalog/domain-products', ALL);
    expect(screen.queryByTestId('shell-inspector')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Sales' }));
    await flush();
    const inspector = screen.getByTestId('shell-inspector');
    expect(inspector.getAttribute('aria-label')).toBe('Inspector');
    expect(screen.getByTestId('property-type').textContent).toBe('TypeDomain product');
    expect(screen.getByTestId('property-ontology').textContent).toBe('OntologyFirst line');
    expect(screen.getByTestId('property-concepts').textContent).toBe('Concepts1');

    const handle = screen.getByRole('separator', { name: 'Resize inspector' });
    expect(handle.getAttribute('aria-valuemin')).toBe('320');
    expect(handle.getAttribute('aria-valuemax')).toBe('520');
    expect(handle.getAttribute('aria-valuenow')).toBe('376');
    fireEvent.keyDown(handle, { key: 'ArrowLeft' });
    expect(handle.getAttribute('aria-valuenow')).toBe('392');
    expect(localStorage.getItem(INSPECTOR_WIDTH_KEY)).toBe('392');
    for (let i = 0; i < 20; i++) fireEvent.keyDown(handle, { key: 'ArrowLeft' });
    expect(handle.getAttribute('aria-valuenow')).toBe('520');
    for (let i = 0; i < 20; i++) fireEvent.keyDown(handle, { key: 'ArrowRight' });
    expect(handle.getAttribute('aria-valuenow')).toBe('320');

    fireEvent.keyDown(window, { key: 'p' });
    expect(screen.queryByTestId('shell-inspector')).toBeNull();
    expect(screen.getByRole('button', { name: 'Unfold inspector' })).toBeInTheDocument();
    fireEvent.keyDown(window, { key: 'P' });
    expect(screen.getByTestId('shell-inspector')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Fold inspector' }));
    expect(screen.queryByTestId('shell-inspector')).toBeNull();
  });
});

describe('a deep link', () => {
  // proves: US-001/C3
  it('opens the page it names once the person has signed in', async () => {
    history.pushState(null, '', '/governance/audit-log');
    (auth as unknown as { state: { mode: string } }).state.mode = 'loading';
    vi.spyOn(store, 'load').mockResolvedValue(undefined);
    stubFetch({
      'GET /auth/session': problem(401, 'unauthorized', 'no session'),
      'POST /auth/sign-in': json(200, session()),
      'GET /api/v2/me': json(200, person(['governance'])),
      'GET /audit': json(200, { items: [], page: 1, pageSize: 120, total: 0 }),
    });
    render(<Gate />);
    await flush();
    fireEvent.change(document.getElementById('siEmail') as HTMLInputElement, { target: { value: 'ana@acme.example' } });
    fireEvent.change(document.getElementById('siPassword') as HTMLInputElement, { target: { value: 'a-long-enough-pass' } });
    fireEvent.submit((document.getElementById('siPassword') as HTMLInputElement).closest('form') as HTMLFormElement);
    await flush();
    await flush();
    expect(location.pathname).toBe('/governance/audit-log');
    expect(page().getAttribute('data-page')).toBe('G-17');
    expect(screen.getByTestId('rail-item-governance').getAttribute('aria-current')).toBe('page');
    history.pushState(null, '', '/');
  });
});

describe('the account menu', () => {
  for (const path of ['/', '/profile']) {
    // proves: US-007/C3, US-001/C11
    it(`keeps Profile available to a member with no area starting at ${path}`, async () => {
      vi.spyOn(store, 'reloadScene').mockResolvedValue(undefined);
      auth.replaceSession(session());
      await openAt(path, []);
      if (path === '/') {
        expect(page()).toHaveAttribute('data-page', 'C-04');
        fireEvent.click(screen.getByRole('button', { name: 'Account menu' }));
        fireEvent.click(screen.getByRole('menuitem', { name: 'Profile' }));
        await flush();
      }
      expect(page()).toHaveAttribute('data-page', 'C-05');
      expect(screen.getByRole('button', { name: 'Change password' })).toBeEnabled();
      expect(screen.queryByTestId('shell-panel')).toBeNull();
      expect(screen.getByRole('navigation', { name: 'Areas' }).querySelectorAll('a')).toHaveLength(0);
    });
  }

  // proves: US-001/C11
  it('shows the name and the roles in their order, Profile and Sign out, moves with the keys and closes back to the button', async () => {
    auth.replaceSession(session());
    await openAt('/catalog/concepts', {
      ...person(['catalog']),
      roles: (['builder', 'administrator', 'builder'] as const).map((role, i) => ({
        id: `r${i}`,
        group: { id: 'g', name: 'G' },
        role,
        scope: { kind: 'organization', id: null, name: 'Acme' },
        grantedBy: null,
        grantedAt: '2026-12-01T00:00:00Z',
      })),
    });
    const button = screen.getByRole('button', { name: 'Account menu' });
    fireEvent.click(button);
    const menu = screen.getByRole('menu', { name: 'Account' });
    expect(menu.querySelector('.account-name')?.textContent).toBe('Ana Ruiz');
    expect(menu.querySelector('.account-roles')?.textContent).toBe('Administrator, Builder');
    const items = [...menu.querySelectorAll('[role="menuitem"]')] as HTMLElement[];
    expect(items.map((i) => i.textContent)).toEqual(['Profile', 'Sign out']);
    expect(document.activeElement).toBe(items[0]);
    fireEvent.keyDown(menu, { key: 'ArrowDown' });
    expect(document.activeElement).toBe(items[1]);
    fireEvent.keyDown(menu, { key: 'Home' });
    expect(document.activeElement).toBe(items[0]);
    fireEvent.keyDown(menu, { key: 'Escape' });
    expect(screen.queryByRole('menu')).toBeNull();
    expect(document.activeElement).toBe(button);

    fireEvent.click(button);
    fireEvent.click(screen.getByRole('menuitem', { name: 'Profile' }));
    await flush();
    expect(page().getAttribute('data-page')).toBe('C-05');
    expect(screen.getByRole('button', { name: 'Change password' })).toBeInTheDocument();
    expect(screen.queryByTestId('shell-panel')).toBeNull();
    expect(screen.getByRole('navigation', { name: 'Areas' }).querySelector('[aria-current]')).toBeNull();
  });

  it('offers Switch organization, with the current one, only to an account in several', async () => {
    auth.replaceSession(session({ organizations: [{ id: 'org-1', name: 'Acme', slug: 'acme' }, { id: 'org-2', name: 'Beta', slug: 'beta' }] }));
    await openAt('/catalog/concepts', ['catalog']);
    fireEvent.click(screen.getByRole('button', { name: 'Account menu' }));
    const item = screen.getByRole('menuitem', { name: /Switch organization/ });
    expect(item.textContent).toBe('Switch organizationAcme');
  });
});

describe('the command menu', () => {
  // proves: US-001/C11
  it('opens with Ctrl K and with the search, finds the pages of the person\'s areas by the start of their words, and opens one with Enter', async () => {
    await openAt('/catalog/concepts', ['catalog', 'governance']);
    screen.getByRole('button', { name: 'Search' }).focus();
    fireEvent.click(screen.getByRole('button', { name: 'Search' }));
    const dialog = screen.getByRole('dialog', { name: 'Command menu' });
    const input = screen.getByRole('combobox');
    expect(document.activeElement).toBe(input);
    expect(input.getAttribute('placeholder')).toBe('Search pages and actions');
    fireEvent.keyDown(dialog, { key: 'Escape' });
    expect(screen.queryByRole('dialog')).toBeNull();
    expect(document.activeElement).toBe(screen.getByRole('button', { name: 'Search' }));

    fireEvent.keyDown(window, { key: 'k', ctrlKey: true });
    fireEvent.change(screen.getByRole('combobox'), { target: { value: 'log' } });
    let rows = screen.getAllByTestId('command-result');
    expect(rows.map((r) => r.getAttribute('data-row-id'))).toEqual(['/governance/audit-log']);
    expect(rows[0].textContent).toBe('Audit logPageGovernance');
    expect(rows[0].querySelector('b')?.textContent).toBe('log');
    expect(rows[0].getAttribute('aria-selected')).toBe('true');

    fireEvent.change(screen.getByRole('combobox'), { target: { value: 'pol' } });
    expect(screen.queryAllByTestId('command-result')).toHaveLength(0);
    expect(screen.getByRole('dialog').textContent).toContain('Nothing matches "pol"');

    fireEvent.change(screen.getByRole('combobox'), { target: { value: 'c' } });
    rows = screen.getAllByTestId('command-result');
    expect(rows.map((r) => r.getAttribute('data-row-id'))).toEqual(['/catalog/concepts']);
    fireEvent.change(screen.getByRole('combobox'), { target: { value: 'o' } });
    rows = screen.getAllByTestId('command-result');
    expect(rows.map((r) => r.getAttribute('data-row-id'))).toEqual(['/governance/overview']);
    fireEvent.keyDown(screen.getByRole('dialog'), { key: 'ArrowDown' });
    expect(screen.getAllByTestId('command-result')[0].getAttribute('aria-selected')).toBe('true');
    fireEvent.keyDown(screen.getByRole('dialog'), { key: 'Enter' });
    await flush();
    expect(screen.queryByRole('dialog')).toBeNull();
    expect(page().getAttribute('data-page')).toBe('G-01');
  });
});

describe('the person button', () => {
  it('shows the initials of the name, else of the email, else a neutral glyph, always named Account menu', async () => {
    await openAt('/catalog/concepts', person(['catalog']));
    expect(screen.getByRole('button', { name: 'Account menu' }).textContent).toBe('AR');
    cleanup();
    meStore.reset();
    await openAt('/catalog/concepts', { ...person(['catalog']), user: { id: 'u-1', name: null, email: 'ben.okafor@acme.example', groups: [] } });
    expect(screen.getByRole('button', { name: 'Account menu' }).textContent).toBe('BO');
    cleanup();
    meStore.reset();
    await openAt('/catalog/concepts', { ...person(['catalog']), user: { id: 'u-1', name: null, email: null, groups: [] } });
    const glyph = screen.getByRole('button', { name: 'Account menu' });
    expect(glyph.textContent).toBe('');
    expect(glyph.querySelector('svg[aria-hidden="true"]')).not.toBeNull();
  });
});

describe('the sections below 900 px', () => {
  it('open from the title of the page, with no separate strip, and list the pages of the area', async () => {
    vi.stubGlobal('matchMedia', (q: string) => ({ matches: q.includes('max-width: 899px') || q.includes('max-width: 1279px'), media: q, addEventListener() {}, removeEventListener() {} }));
    await openAt('/catalog/concepts', ALL);
    expect(document.querySelector('.sections-bar')).toBeNull();
    const heading = screen.getByRole('heading', { level: 1, name: 'Concepts' });
    const opener = heading.querySelector('button') as HTMLButtonElement;
    expect(opener.getAttribute('aria-haspopup')).toBe('menu');
    expect(opener.getAttribute('aria-expanded')).toBe('false');
    expect(opener.getAttribute('aria-description') ?? document.getElementById(opener.getAttribute('aria-describedby') ?? '')?.textContent).toBe('Sections');
    fireEvent.click(opener);
    expect(opener.getAttribute('aria-expanded')).toBe('true');
    fireEvent.click(screen.getByTestId('panel-item-relationships'));
    await flush();
    expect(page().getAttribute('data-page')).toBe('G-08');
    expect(screen.getByRole('heading', { level: 1, name: 'Relationships' })).toBeInTheDocument();
  });

  it('leave the title a plain heading at 900 px and above', async () => {
    await openAt('/catalog/concepts', ALL);
    expect(screen.getByRole('heading', { level: 1, name: 'Concepts' }).querySelector('button')).toBeNull();
  });
});
