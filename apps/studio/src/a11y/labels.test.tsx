/**
 * Every page of every area that wave 0 ships, opened in the whole Studio over the API of the mock
 * server, names what a screen reader reaches: each control has an accessible name, each image a
 * text alternative, no id is given twice, the page has one main landmark whose header holds one
 * h1, and a field in error is tied to its error text. The accessible name is computed as
 * accname 1.2 and HTML-AAM compute it, for the cases the Studio uses.
 */
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';

import { App } from '../App';
import { API_V2_BASE } from '../api/client';
import { installMockFetch } from '../api/mock/install';
import { createMockServer } from '../api/mock/server';
import { AREA_ROUTES } from '../areas/routes';
import { t } from '../i18n/i18n';
import { store } from '../store/store';
import { WORKSPACES_PATH, workspacePath } from '../workspaces/paths';

const INTERACTIVE = [
  'button',
  'a[href]',
  'input:not([type=hidden])',
  'select',
  'textarea',
  '[role=button]',
  '[role=switch]',
  '[role=checkbox]',
  '[role=tab]',
  '[role=menuitem]',
  '[role=combobox]',
  '[tabindex]:not([tabindex^="-"])',
].join(', ');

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
  history.pushState(null, '', '/');
});

const go = (path: string) =>
  act(() => {
    history.pushState(null, '', path);
    dispatchEvent(new PopStateEvent('popstate'));
  });

/** Whether an element is out of the accessibility tree: hidden, inert, or under aria-hidden. */
function hidden(el: Element): boolean {
  for (let e: Element | null = el; e; e = e.parentElement) {
    if (e.hasAttribute('hidden') || e.hasAttribute('inert') || e.getAttribute('aria-hidden') === 'true') return true;
    const style = (e as HTMLElement).style;
    if (style && (style.display === 'none' || style.visibility === 'hidden')) return true;
  }
  return false;
}

/** The text an element contributes to the name of its ancestor. */
function textOf(node: Node): string {
  if (node.nodeType === Node.TEXT_NODE) return node.textContent ?? '';
  if (!(node instanceof Element) || hidden(node)) return '';
  const label = node.getAttribute('aria-label')?.trim();
  if (label) return label;
  if (node instanceof HTMLImageElement) return node.alt;
  if (node.tagName.toLowerCase() === 'svg') return node.querySelector('title')?.textContent ?? '';
  return [...node.childNodes].map(textOf).join(' ');
}

const byIds = (ids: string) =>
  ids
    .split(/\s+/)
    .map((id) => document.getElementById(id))
    .filter((e): e is HTMLElement => e !== null);

/** The accessible name of a control. */
function accessibleName(el: Element): string {
  const labelledBy = el.getAttribute('aria-labelledby');
  if (labelledBy) {
    const name = byIds(labelledBy).map((e) => [...e.childNodes].map(textOf).join(' ')).join(' ').trim();
    if (name) return name;
  }
  const label = el.getAttribute('aria-label')?.trim();
  if (label) return label;
  if (el instanceof HTMLInputElement || el instanceof HTMLSelectElement || el instanceof HTMLTextAreaElement) {
    if (el instanceof HTMLInputElement && ['button', 'submit', 'reset'].includes(el.type) && el.value) return el.value;
    if (el instanceof HTMLInputElement && el.type === 'image' && el.alt) return el.alt;
    const labels = [...(el.labels ?? [])].map((l) => [...l.childNodes].filter((n) => n !== el).map(textOf).join(' ')).join(' ').trim();
    if (labels) return labels;
  } else if (el instanceof HTMLImageElement) {
    if (el.alt) return el.alt;
  } else {
    const text = [...el.childNodes].map(textOf).join(' ').replace(/\s+/g, ' ').trim();
    if (text) return text;
  }
  const title = el.getAttribute('title')?.trim();
  if (title) return title;
  const placeholder = el.getAttribute('placeholder')?.trim();
  return placeholder ?? '';
}

/** What a page breaks of the rules, one line per finding. */
function findings(): string[] {
  const out: string[] = [];
  const describe = (el: Element) => {
    const id = el.id ? `#${el.id}` : '';
    const test = el.getAttribute('data-testid');
    const cls = typeof el.className === 'string' && el.className ? `.${el.className.trim().split(/\s+/).join('.')}` : '';
    return `<${el.tagName.toLowerCase()}${id}${cls}${test ? ` data-testid=${test}` : ''}>`;
  };
  for (const el of document.querySelectorAll(INTERACTIVE)) {
    if (hidden(el)) continue;
    if (!accessibleName(el)) out.push(`no accessible name: ${describe(el)}`);
  }
  for (const img of document.querySelectorAll('img')) {
    if (!hidden(img) && !img.hasAttribute('alt')) out.push(`image without alt: ${describe(img)}`);
  }
  const ids = new Map<string, number>();
  for (const el of document.querySelectorAll('[id]')) ids.set(el.id, (ids.get(el.id) ?? 0) + 1);
  for (const [id, n] of ids) if (n > 1) out.push(`id given ${n} times: ${id}`);
  for (const attr of ['aria-labelledby', 'aria-describedby', 'aria-controls']) {
    for (const el of document.querySelectorAll(`[${attr}]`)) {
      // A closed control and an unselected tab may name what they open while it is not rendered.
      const closed = el.getAttribute('aria-expanded') === 'false' || (el.getAttribute('role') === 'tab' && el.getAttribute('aria-selected') === 'false');
      if (attr === 'aria-controls' && closed) continue;
      for (const id of (el.getAttribute(attr) ?? '').split(/\s+/).filter(Boolean))
        if (!document.getElementById(id)) out.push(`${attr} names no element: ${id} on ${describe(el)}`);
    }
  }
  const mains = [...document.querySelectorAll('main, [role=main]')].filter((m) => !hidden(m));
  if (mains.length !== 1) out.push(`main landmarks: ${mains.length}`);
  const h1s = mains.flatMap((m) => [...m.querySelectorAll('h1')]).filter((h) => !hidden(h));
  if (h1s.length !== 1) out.push(`h1 in main: ${h1s.length}`);
  else if (!h1s[0].textContent?.trim()) out.push('h1 in main is empty');
  return out;
}

/** Opens the Studio on Workspaces and reads the addresses of the workspace and of its home ontology. */
async function start(): Promise<{ workspace: string; item: string }> {
  render(<App />);
  const link = await screen.findByRole('link', { name: 'First line' }, { timeout: 5000 });
  const workspace = location.pathname.split('/')[2];
  const item = (link.getAttribute('href') ?? '').split('/items/')[1]?.split('/')[0] ?? '';
  expect(workspace).toBeTruthy();
  expect(item).toBeTruthy();
  return { workspace, item };
}

const address = (path: string, ids: { workspace: string; item: string }) => path.replace(':workspaceId', ids.workspace).replace(':itemId', ids.item);

describe('every page of wave 0 names what a screen reader reaches', () => {
  // proves: NFR-UXA-02 [part]
  it('gives each control a name, each image an alternative, each id one element and each page one main with one h1', async () => {
    const ids = await start();
    const report: Record<string, string[]> = {};
    for (const route of AREA_ROUTES) {
      const path = address(route.path, ids);
      await go(path);
      await waitFor(() => {
        // Workspaces opens its first workspace. Two catalog pages and two admin pages
        // share a page id, so check the address and the rendered title as well.
        expect(location.pathname).toBe(path === WORKSPACES_PATH ? workspacePath(ids.workspace) : path);
        const page = document.querySelector('[data-page]');
        expect(page, path).toHaveAttribute('data-page', route.page);
        expect(page?.getAttribute('data-state'), path).toMatch(/^(ready|empty)$/);
        if (route.page === 'B-02') expect(screen.getByRole('link', { name: 'First line' })).toBeVisible();
        else expect(page?.querySelector('h1')?.textContent, path).toBe(t(route.title));
      });
      const found = findings();
      if (found.length) report[path] = found;
    }
    expect(report).toEqual({});
  }, 30000);

  // proves: NFR-UXA-02 [part]
  it('names the controls of the Model with Changes, the inspector of a selection and the ⋯ menu open', async () => {
    const ids = await start();
    await go(address('/workspaces/:workspaceId/items/:itemId/model', ids));
    const input = await screen.findByPlaceholderText('Describe a change to this model');
    fireEvent.change(input, { target: { value: 'In sales, First line serves customers.' } });
    fireEvent.click(within(screen.getByTestId('proposal-bar')).getByRole('button', { name: 'Propose' }));
    const inspector = within(screen.getByTestId('shell-inspector'));
    fireEvent.click(inspector.getByRole('tab', { name: /^Changes/ }));
    const card = await inspector.findByTestId('proposal-card');
    const report = findings();
    fireEvent.click(within(card).getByRole('button', { name: 'Approve' }));
    await inspector.findByTestId('changes-empty');

    // jsdom has no canvas hit testing. Select the approved cell through the same
    // action a click invokes, then exercise the controls of its Details panel.
    const customer = await waitFor(() => {
      const concept = store.s.nodes.find((n) => n.kind === 'concept' && n.label === 'Customer' && !n.pending && n.company?.sid === ids.item);
      if (!concept) throw new Error('Customer was not approved in the open ontology');
      return concept;
    });
    act(() => store.openDrawer(customer));
    const panel = within(await inspector.findByTestId('concept-panel'));
    expect(panel.getByRole('heading', { name: 'Customer' })).toBeVisible();
    report.push(...findings());
    fireEvent.click(panel.getByRole('button', { name: 'More actions' }));
    expect(await screen.findByRole('menuitem', { name: 'Grow concept' })).toBeVisible();
    report.push(...findings());
    expect([...new Set(report)]).toEqual([]);
  }, 30000);

  // proves: NFR-UXA-02 [part]
  it('ties every field in error of New ontology to its error text', async () => {
    const ids = await start();
    await go(address('/workspaces/:workspaceId/new/ontology', ids));
    fireEvent.click(await screen.findByRole('radio', { name: /file/i }));
    fireEvent.click(screen.getByRole('button', { name: 'Create ontology' }));
    await waitFor(() => expect(document.querySelectorAll('.field-error').length).toBeGreaterThanOrEqual(3));
    const errors = [...document.querySelectorAll('.field-error')];
    const untied: string[] = [];
    for (const error of errors) {
      const field = error.closest('.field')?.querySelector('input, textarea, select');
      const described = byIds(field?.getAttribute('aria-describedby') ?? '');
      if (field?.getAttribute('aria-invalid') !== 'true' || !described.includes(error as HTMLElement)) untied.push(`${field?.id ?? '?'}: ${error.textContent}`);
    }
    expect(untied).toEqual([]);
  }, 30000);
});
