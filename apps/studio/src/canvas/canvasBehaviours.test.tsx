/**
 * The canvas behaviours of v1 that no other test proves: growth by division, multi-select, zoom
 * with the wheel, a relationship made by dropping one concept on another, a concept grown from
 * another, and full screen. The renderer runs on a real scene; a context that draws nothing
 * stands in for the canvas, and the clock is the `performance.now` the Studio reads.
 */
import { act, fireEvent, render } from '@testing-library/react';

import type { ProposalDraft } from '../api/types';
import { LinkBox, NewBox } from '../shell/Boxes';
import { store } from '../store/store';
import { toggleFullScreen } from '../workspaces/fullScreen';
import { divide } from './division';
import { step } from './physics';
import { createRenderer, type RendererHooks } from './renderer';
import { addCompany, addNode, createScene, domainOf, type SceneState } from './state';
import { firstLineModel, settleTweens } from './testModels';
import type { Node } from './types';
import { CX, createView } from './view';

/** A pointer event with the fields the canvas reads; jsdom has no PointerEvent constructor. */
function pointer(type: string, x: number, y: number, mods: MouseEventInit = {}): Event {
  return Object.assign(new MouseEvent(type, { clientX: x, clientY: y, bubbles: true, ...mods }), {
    pointerId: 1,
    pointerType: 'mouse',
    isPrimary: true,
  });
}

function stubCanvas(): void {
  const ctx = new Proxy({} as CanvasRenderingContext2D, {
    get: (_t, prop) => (prop === 'canvas' ? {} : () => ({ addColorStop() {} })),
    set: () => true,
  });
  HTMLCanvasElement.prototype.getContext = (() => ctx) as unknown as typeof HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.setPointerCapture = () => {};
  vi.stubGlobal('requestAnimationFrame', () => 0);
  vi.stubGlobal('cancelAnimationFrame', () => {});
}

function setup() {
  stubCanvas();
  const s: SceneState = createScene();
  firstLineModel(s);
  settleTweens(s);
  const hooks: RendererHooks = {
    openDrawer: vi.fn(),
    closeDrawer: vi.fn(),
    toggleSelected: vi.fn(),
    clearSelection: vi.fn(),
    openLinkBox: vi.fn(),
    closeNewBox: vi.fn(),
    closeLinkBox: vi.fn(),
    setActive: vi.fn(),
    caption: vi.fn(),
  };
  const canvas = document.createElement('canvas');
  const r = createRenderer(canvas, s, hooks);
  r.start();
  const concepts = s.nodes.filter((n) => !n.fixed && n.kind === 'concept' && !n.pending);
  const at = (n: Node): [number, number] => [(n.x - s.cam.x) * s.cam.s + CX(r.v), (n.y - s.cam.y) * s.cam.s + r.v.H / 2];
  return { s, hooks, canvas, r, concepts, at };
}

/** Two approved concepts of one ontology on the store's scene. */
function storeModel(): { plant: Node; line: Node } {
  const s = store.s;
  s.nodes.length = 0;
  s.links.length = 0;
  s.companies.length = 0;
  s.selected.clear();
  store.ui.newBox = null;
  store.ui.linkBox = null;
  const c = addCompany(s, 'First line', '');
  c.sid = 'co-1';
  const plant = addNode(s, { label: 'Plant', kind: 'concept', company: c, domain: domainOf(s, 'production', c), sid: 'c-plant' });
  const line = addNode(s, { label: 'Line', kind: 'concept', company: c, domain: domainOf(s, 'production', c), sid: 'c-line' });
  return { plant, line };
}

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe('the canvas behaviours of v1', () => {
  // proves: US-025/C1 FR-MOD-08
  it('grows a concept by division: born on its parent, it moves away over the split, pushes the parent and takes its own colour', () => {
    stubCanvas();
    let t = 1000;
    vi.spyOn(performance, 'now').mockImplementation(() => t);
    const s = createScene();
    const c = addCompany(s, 'First line', '');
    const parent = addNode(s, { label: 'Plant', kind: 'concept', company: c, domain: domainOf(s, 'production', c), x: 0, y: 0 });
    const child = divide(s, parent, 'Line', '#336699', { angle: 0 });
    const v = createView(document.createElement('canvas'));

    expect([child.x, child.y]).toEqual([parent.x, parent.y]);
    expect(child.parent).toBe(parent);
    expect(child.birthLink && [child.birthLink.a, child.birthLink.b]).toEqual([parent, child]);
    expect(child.labelAlpha).toBe(0);
    const split = child.split!;
    const distances: number[] = [];
    for (let k = 1; k <= 10; k++) {
      t = 1000 + ((split.dur * 1000) / 10) * k;
      step(s, v, 0);
      distances.push(Math.hypot(child.x - split.from.x, child.y - split.from.y));
    }
    for (let k = 1; k < distances.length; k++) expect(distances[k]).toBeGreaterThanOrEqual(distances[k - 1]);
    expect(distances.at(-1)).toBeGreaterThan(child.r + parent.r);
    expect(split.kicked).toBe(true);
    expect(child.split).toBeNull();
    t += 300;
    step(s, v, 0);
    expect(child.color).toBe('#336699');
    expect(child.labelAlpha).toBe(1);
  });

  // proves: US-025/C1 FR-MOD-08
  it('selects several concepts with Shift+click and Ctrl+click, opening no drawer, and a click on the background clears the selection', () => {
    const { hooks, canvas, r, concepts, at } = setup();
    const [a, b] = concepts;
    canvas.dispatchEvent(pointer('pointerdown', ...at(a), { shiftKey: true }));
    canvas.dispatchEvent(pointer('pointerup', ...at(a), { shiftKey: true }));
    canvas.dispatchEvent(pointer('pointerdown', ...at(b), { ctrlKey: true }));
    canvas.dispatchEvent(pointer('pointerup', ...at(b), { ctrlKey: true }));
    expect((hooks.toggleSelected as ReturnType<typeof vi.fn>).mock.calls.map(([n]) => n)).toEqual([a, b]);
    expect(hooks.openDrawer).not.toHaveBeenCalled();

    canvas.dispatchEvent(pointer('pointerdown', 2, 2));
    canvas.dispatchEvent(pointer('pointerup', 2, 2));
    expect(hooks.clearSelection).toHaveBeenCalled();
    r.stop();

    const { plant, line } = storeModel();
    store.toggleSelected(plant);
    store.toggleSelected(line);
    expect([...store.s.selected]).toEqual([plant, line]);
    store.clearSelection();
    expect(store.s.selected.size).toBe(0);
  });

  // proves: US-025/C1 FR-MOD-08
  it('zooms in and out with the wheel, within its bounds', () => {
    const { s, canvas, r } = setup();
    const start = s.cam.ts;
    canvas.dispatchEvent(new WheelEvent('wheel', { deltaY: -100, bubbles: true, cancelable: true }));
    expect(s.cam.ts).toBeGreaterThan(start);
    const zoomedIn = s.cam.ts;
    canvas.dispatchEvent(new WheelEvent('wheel', { deltaY: 200, bubbles: true, cancelable: true }));
    expect(s.cam.ts).toBeLessThan(zoomedIn);
    for (let i = 0; i < 50; i++) canvas.dispatchEvent(new WheelEvent('wheel', { deltaY: -500, bubbles: true, cancelable: true }));
    expect(s.cam.ts).toBe(2.4);
    expect(s.userZoomed).toBe(true);
    r.stop();
  });

  // proves: US-025/C1 FR-MOD-08
  it('makes a relationship by dropping one concept on another: the box opens for the pair, the concept goes back, and the box proposes the relationship', async () => {
    const { s, hooks, canvas, r, concepts, at } = setup();
    const [a, b] = concepts.filter((n) => n.company === concepts[0].company);
    const from = { x: a.x, y: a.y };
    const [ax, ay] = at(a);
    const [bx, by] = at(b);
    canvas.dispatchEvent(pointer('pointerdown', ax, ay));
    for (let k = 1; k <= 6; k++) canvas.dispatchEvent(pointer('pointermove', ax + ((bx - ax) * k) / 6, ay + ((by - ay) * k) / 6));
    expect(s.dropTarget).toBe(b);
    canvas.dispatchEvent(pointer('pointerup', bx, by));
    expect(hooks.openLinkBox).toHaveBeenCalledTimes(1);
    expect((hooks.openLinkBox as ReturnType<typeof vi.fn>).mock.calls[0].slice(0, 2)).toEqual([a, b]);
    expect(a.tween && [a.tween.tx, a.tween.ty]).toEqual([from.x, from.y]);
    expect(hooks.openDrawer).not.toHaveBeenCalled();
    r.stop();

    const { plant, line } = storeModel();
    const sent: ProposalDraft[] = [];
    vi.spyOn(store, 'propose').mockImplementation(async (d) => {
      sent.push(d);
      return null;
    });
    act(() => store.openLinkBox(plant, line, 200, 200));
    render(<LinkBox />);
    const action = document.getElementById('lbAction') as HTMLInputElement;
    fireEvent.change(action, { target: { value: 'Feeds' } });
    fireEvent.keyDown(action, { key: 'Enter' });
    expect(sent).toHaveLength(1);
    expect(sent[0]).toMatchObject({ type: 'relation', aId: 'c-plant', bId: 'c-line', action: 'feeds' });
    expect(store.s.links.some((l) => l.label === 'feeds')).toBe(false);
  });

  // proves: US-025/C1 FR-MOD-08
  it('grows a concept from another: the box names the parent and proposes the new concept born from it', () => {
    const { plant } = storeModel();
    const sent: ProposalDraft[] = [];
    vi.spyOn(store, 'propose').mockImplementation(async (d) => {
      sent.push(d);
      return null;
    });
    act(() => store.openNewBox(plant, 200, 200));
    render(<NewBox />);
    expect(document.getElementById('nbFrom')?.textContent).toBe('Plant');
    fireEvent.change(document.getElementById('nbName') as HTMLInputElement, { target: { value: 'kiln' } });
    fireEvent.change(document.getElementById('nbAction') as HTMLInputElement, { target: { value: 'Runs' } });
    fireEvent.keyDown(document.getElementById('nbAction') as HTMLInputElement, { key: 'Enter' });
    expect(sent).toHaveLength(1);
    expect(sent[0]).toMatchObject({ type: 'concept', companyId: 'co-1', parentId: 'c-plant', label: 'Kiln', action: 'runs', domainKey: 'production' });
    expect(store.s.nodes.some((n) => n.label === 'Kiln')).toBe(false);
  });

  // proves: US-025/C1 FR-MOD-08
  it('puts the picture of the editor in full screen, and leaves it again', () => {
    const picture = document.createElement('div');
    picture.setAttribute('data-testid', 'editor-picture');
    document.body.append(picture);
    const enter = vi.fn(async () => {});
    picture.requestFullscreen = enter;
    let current: Element | null = null;
    Object.defineProperty(document, 'fullscreenElement', { configurable: true, get: () => current });
    const exit = vi.fn(async () => {});
    document.exitFullscreen = exit;
    try {
      toggleFullScreen();
      expect(enter).toHaveBeenCalledTimes(1);
      expect(exit).not.toHaveBeenCalled();
      current = picture;
      toggleFullScreen();
      expect(exit).toHaveBeenCalledTimes(1);
      expect(enter).toHaveBeenCalledTimes(1);
    } finally {
      picture.remove();
      delete (document as unknown as { fullscreenElement?: unknown }).fullscreenElement;
    }
  });
});
