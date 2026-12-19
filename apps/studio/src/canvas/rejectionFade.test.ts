/**
 * The canvas as section 2.1 of the UX specification draws a concept and a decision: a matte sphere
 * in the colour of its domain product with a thin rim of the same colour; an element waiting for
 * approval drawn lighter with "awaiting approval" under its name; a green rim on approval; a red
 * fade on rejection; and, after section 2.2, no glow, halo, ring or particle anywhere in a frame.
 */
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

import type { ProposalEventPayload } from '../api/events';
import type { Proposal } from '../api/types';
import { en } from '../i18n/en';
import { store } from '../store/store';
import { drawCell } from './cells';
import { GREEN, RED } from './constants';
import { focusOnCell } from './focus';
import { step } from './physics';
import { createRenderer, type RendererHooks } from './renderer';
import { addCompany, addNode, createScene, type SceneState } from './state';
import { firstLineModel, settleTweens } from './testModels';
import { canvasTheme } from './themes';
import type { Company, Node } from './types';
import type { View } from './view';

const tokens = JSON.parse(readFileSync(resolve(__dirname, '../../../../contracts/design-tokens.json'), 'utf8')) as {
  css: { light: Record<string, { $value: string }> };
  domain: Record<string, { $value: string }>;
};
const DANGER = tokens.css.light.danger.$value;
const GOOD = tokens.css.light.good.$value;
const DOMAIN = tokens.domain.production.$value;
const AWAITING = en['canvas.cell.awaitingApproval'];

type Rgba = { r: number; g: number; b: number; a: number };

/** `#rrggbb` or `rgba(r,g,b,a)` as numbers. */
function parse(colour: string): Rgba {
  if (colour.startsWith('#')) {
    const n = parseInt(colour.slice(1), 16);
    return { r: (n >> 16) & 255, g: (n >> 8) & 255, b: n & 255, a: 1 };
  }
  const m = /^rgba\((\d+),(\d+),(\d+),([\d.e-]+)\)$/.exec(colour);
  if (!m) throw new Error(`not a colour: ${colour}`);
  return { r: +m[1], g: +m[2], b: +m[3], a: +m[4] };
}

const sameRgb = (a: string, b: string): boolean => {
  const x = parse(a),
    y = parse(b);
  return x.r === y.r && x.g === y.g && x.b === y.b;
};

/** Hue in degrees; mixing a colour with white or black keeps it. */
function hue({ r, g, b }: Rgba): number {
  const max = Math.max(r, g, b),
    min = Math.min(r, g, b),
    d = max - min;
  if (d === 0) return NaN;
  const h = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return (h * 60 + 360) % 360;
}

interface Gradient {
  kind: 'radial' | 'linear';
  stops: [number, string][];
  addColorStop(offset: number, colour: string): void;
}

/** One paint of the context: what it painted with, the arcs of its path, and the state it ran in. */
interface Op {
  op: 'fill' | 'stroke' | 'fillRect' | 'fillText';
  style: unknown;
  lineWidth: number;
  shadowBlur: number;
  shadowColor: unknown;
  composite: unknown;
  arcs: number[];
  text?: string;
}

/** A 2D context that records every paint with its style, its shadow, its composite and the radii of the arcs of its path; jsdom draws nothing. */
function recordingContext(): { ctx: CanvasRenderingContext2D; ops: Op[] } {
  const ops: Op[] = [];
  const state: Record<string, unknown> = { shadowBlur: 0, lineWidth: 1, globalCompositeOperation: 'source-over' };
  let arcs: number[] = [];
  const gradient = (kind: Gradient['kind']): Gradient => {
    const g: Gradient = { kind, stops: [], addColorStop: (o, c) => g.stops.push([o, c]) };
    return g;
  };
  const record = (op: Op['op'], style: unknown, text?: string) =>
    ops.push({
      op,
      style,
      lineWidth: Number(state.lineWidth),
      shadowBlur: Number(state.shadowBlur),
      shadowColor: state.shadowColor,
      composite: state.globalCompositeOperation,
      arcs: op === 'fill' || op === 'stroke' ? [...arcs] : [],
      text,
    });
  const ctx = new Proxy({} as CanvasRenderingContext2D, {
    get: (_t, prop) => {
      if (prop === 'canvas') return { width: 1440, height: 900 };
      if (typeof prop === 'string' && prop in state) return state[prop];
      return (...args: unknown[]) => {
        switch (prop) {
          case 'beginPath':
            arcs = [];
            return undefined;
          case 'arc':
            arcs.push(args[2] as number);
            return undefined;
          case 'fill':
            return record('fill', state.fillStyle);
          case 'stroke':
            return record('stroke', state.strokeStyle);
          case 'fillRect':
            return record('fillRect', state.fillStyle);
          case 'fillText':
            return record('fillText', state.fillStyle, String(args[0]));
          case 'createRadialGradient':
            return gradient('radial');
          case 'createLinearGradient':
            return gradient('linear');
          case 'measureText':
            return { width: 0 };
          case 'getTransform':
            return { a: 1, b: 0, c: 0, d: 1, e: 0, f: 0 };
          default:
            return { addColorStop() {} };
        }
      };
    },
    set: (_t, prop, value) => {
      state[prop as string] = value;
      return true;
    },
  });
  return { ctx, ops };
}

/** Whether a paint shows anything: a gradient or a colour with some opacity. */
function visible(o: Op): boolean {
  const style = o.style as Gradient | string;
  if (typeof style === 'object' && style && 'stops' in style) return style.stops.some(([, c]) => parse(c).a > 0);
  return typeof style !== 'string' || !style.startsWith('rgba') || parse(style).a > 0;
}

const view = (ctx: CanvasRenderingContext2D): View =>
  ({ ctx, W: 1440, H: 900, DPR: 1, world: [-1e4, -1e4, 1e4, 1e4], TH: { INK: '0,0,0', INK2: '0,0,0', CHIP: '0,0,0', shadow: 'rgba(0,0,0,0)' }, panelOff: () => false }) as unknown as View;

/** The paints of one cell drawn at time `t`, in scene `s`. */
function paintsOf(s: SceneState, n: Node, t: number): Op[] {
  const { ctx, ops } = recordingContext();
  drawCell(s, view(ctx), n, t);
  return ops;
}

/** The rim of the cell drawn at time `t`: the circle it strokes, its colour, alpha, width and radius. */
function rimAt(n: Node, t: number): { colour: string; alpha: number; width: number; radius: number } {
  const rim = paintsOf(store.s, n, t).filter((o) => o.op === 'stroke' && o.arcs.length === 1);
  expect(rim).toHaveLength(1);
  const c = parse(String(rim[0].style));
  return { colour: String(rim[0].style), alpha: c.a, width: rim[0].lineWidth, radius: rim[0].arcs[0] };
}

const decision = (conceptId: string, state: 'approved' | 'rejected'): ProposalEventPayload =>
  ({
    proposal: { id: `p-${conceptId}`, type: 'concept', state, title: 'Plant', conceptId, relationId: null, relationIds: [], bindingIds: [] } as unknown as Proposal,
    artefacts: {},
    cascaded: [],
  }) as ProposalEventPayload;

describe('a concept on the canvas', () => {
  /** A cell of the production domain product in a scene of its own, its name drawn. */
  function cell(pending: boolean): { s: SceneState; n: Node } {
    const s = createScene();
    s.cam.s = 1;
    const company = addCompany(s, 'Sphere', '');
    const n = addNode(s, { kind: 'concept', company, x: 0, y: 0, color: DOMAIN, alpha: 1, labelAlpha: 1, label: 'Plant', pending });
    return { s, n };
  }

  // proves: US-025/C7 FR-MOD-08
  it('is a matte sphere in the colour of its domain product, with a thin rim of the same colour and nothing around or inside it', () => {
    const { s, n } = cell(false);
    const shapes = paintsOf(s, n, 1).filter((o) => o.op !== 'fillText');

    expect(shapes.map((o) => [o.op, o.arcs])).toEqual([
      ['fill', [n.r]],
      ['stroke', [n.r]],
    ]);
    const [body, rim] = shapes;
    const sphere = body.style as Gradient;
    expect(sphere.kind).toBe('radial');
    const domainHue = hue(parse(DOMAIN));
    expect(sphere.stops.some(([, c]) => sameRgb(c, DOMAIN))).toBe(true);
    for (const [, c] of sphere.stops) {
      expect(Math.abs(hue(parse(c)) - domainHue), c).toBeLessThan(3);
      // Matte: the lit side is the domain colour mixed with white, never a white highlight.
      expect(sameRgb(c, '#ffffff'), c).toBe(false);
    }
    expect(Math.abs(hue(parse(String(rim.style))) - domainHue)).toBeLessThan(3);
    expect(rim.lineWidth).toBeLessThanOrEqual(1.6);
    for (const o of shapes) {
      expect(o.shadowBlur).toBe(0);
      expect(o.composite).toBe('source-over');
    }
  });

  // proves: US-025/C7
  it('is drawn lighter while it waits for approval, with "awaiting approval" under its name, and without it once approved', () => {
    const waiting = cell(true);
    const approved = cell(false);
    const pendingPaints = paintsOf(waiting.s, waiting.n, 1);
    const approvedPaints = paintsOf(approved.s, approved.n, 1);

    const alphas = (ops: Op[]) => ((ops.find((o) => o.op === 'fill')?.style as Gradient).stops.map(([, c]) => parse(c).a));
    const lighter = alphas(pendingPaints),
      full = alphas(approvedPaints);
    expect(lighter).toHaveLength(full.length);
    lighter.forEach((a, i) => expect(a).toBeLessThan(full[i] * 0.8));

    const texts = (ops: Op[]) => ops.filter((o) => o.op === 'fillText').map((o) => o.text);
    expect(texts(pendingPaints)).toEqual(['Plant', AWAITING]);
    expect(texts(approvedPaints)).toEqual(['Plant']);
    expect(AWAITING).toBe('awaiting approval');
  });
});

describe('a decision on the canvas', () => {
  let n: Node;
  let company: Company;
  let clock: number;

  beforeEach(() => {
    clock = 100;
    vi.spyOn(performance, 'now').mockImplementation(() => clock * 1000);
    company = addCompany(store.s, 'Fade', '');
    n = addNode(store.s, { kind: 'concept', company, x: 40, y: 40, color: DOMAIN, alpha: 1, label: 'Plant', pending: true });
    n.sid = 'c-fade';
  });

  afterEach(() => {
    store.s.nodes = store.s.nodes.filter((x) => x !== n);
    store.s.companies = store.s.companies.filter((c) => c !== company);
    vi.restoreAllMocks();
  });

  // proves: US-025/C7
  it('fades a rejected concept in the red of the design tokens, shrinking, and removes it when the fade ends', () => {
    const before = rimAt(n, clock);
    expect(sameRgb(before.colour, DANGER)).toBe(false);

    store.applyRejected(decision('c-fade', 'rejected'));
    const start = clock;

    const frames = [0.05, 0.25, 0.45, 0.65].map((d) => rimAt(n, start + d));
    for (const f of frames) expect(sameRgb(f.colour, DANGER), f.colour).toBe(true);
    for (let i = 1; i < frames.length; i++) {
      expect(frames[i].alpha).toBeLessThan(frames[i - 1].alpha);
      expect(frames[i].radius).toBeLessThan(frames[i - 1].radius);
    }
    expect(frames[0].alpha).toBeGreaterThan(0.5);
    expect(rimAt(n, start + 0.7).alpha).toBe(0);

    clock = start + 0.5;
    step(store.s, view(recordingContext().ctx), 1 / 60);
    expect(store.s.nodes).toContain(n);
    clock = start + 0.75;
    step(store.s, view(recordingContext().ctx), 1 / 60);
    expect(store.s.nodes).not.toContain(n);
  });

  // proves: US-025/C7
  it('flashes a green rim on an approved concept, never red, and keeps it on the canvas', () => {
    store.applyApproved(decision('c-fade', 'approved'), false);
    const start = clock;

    const mid = rimAt(n, start + 0.45);
    expect(sameRgb(mid.colour, GOOD), mid.colour).toBe(true);
    expect(mid.alpha).toBeGreaterThan(0.5);
    expect(n.pending).toBe(false);
    expect(n.dying).toBeNull();

    clock = start + 2;
    step(store.s, view(recordingContext().ctx), 1 / 60);
    expect(store.s.nodes).toContain(n);
    expect(sameRgb(rimAt(n, start + 2).colour, DANGER)).toBe(false);
    expect(sameRgb(rimAt(n, start + 2).colour, GOOD)).toBe(false);
  });
});

describe('a frame of the canvas', () => {
  const hooks = (): RendererHooks => ({
    openDrawer: vi.fn(),
    closeDrawer: vi.fn(),
    toggleSelected: vi.fn(),
    clearSelection: vi.fn(),
    openLinkBox: vi.fn(),
    closeNewBox: vi.fn(),
    closeLinkBox: vi.fn(),
    setActive: vi.fn(),
    caption: vi.fn(),
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  // proves: US-025/C7 FR-MOD-08
  it('draws no glow, halo, ring or particle with cells approved, waiting, approved a moment ago, rejected and selected', () => {
    let t = 0;
    vi.spyOn(performance, 'now').mockImplementation(() => t * 1000);
    const { ctx, ops } = recordingContext();
    HTMLCanvasElement.prototype.getContext = (() => ctx) as unknown as typeof HTMLCanvasElement.prototype.getContext;
    vi.stubGlobal('requestAnimationFrame', () => 0);
    vi.stubGlobal('cancelAnimationFrame', () => {});
    const s = createScene();
    firstLineModel(s);
    settleTweens(s);
    // Twenty seconds of the physics, so the cells stand apart as on a settled canvas.
    for (let i = 0; i < 1200; i++, t += 1 / 60) step(s, view(recordingContext().ctx), 1 / 60);
    t = 100;
    // Every cell and relationship at full opacity, as once they have appeared.
    for (const x of s.nodes) x.alpha = x.labelAlpha = 1;
    for (const l of s.links) l.alpha = 1;
    // The camera on the middle of the model, close enough for the names to be drawn.
    s.userZoomed = true;
    s.cam.x = s.cam.tx = s.nodes.reduce((a, x) => a + x.x, 0) / s.nodes.length;
    s.cam.y = s.cam.ty = s.nodes.reduce((a, x) => a + x.y, 0) / s.nodes.length;
    s.cam.s = s.cam.ts = 0.5;
    const concepts = s.nodes.filter((x) => x.kind === 'concept');
    expect(concepts.length).toBeGreaterThan(6);
    concepts[1].pending = true;
    concepts[2].pending = true;
    concepts[3].flash = { color: GREEN, start: t - 0.4 };
    concepts[4].dying = { start: t - 0.3, color: RED };
    s.selected.add(concepts[5]);
    focusOnCell(s, concepts[5]);
    s.hover = concepts[6];
    const radii = concepts.map((x) => x.r);

    const r = createRenderer(document.createElement('canvas'), s, hooks());
    ops.length = 0;
    r.start();
    r.stop();

    const shapes = ops.filter((o) => o.op !== 'fillText');
    expect(shapes.filter((o) => o.op === 'stroke' && !o.arcs.length && visible(o)).length).toBeGreaterThanOrEqual(s.links.length / 2);
    expect(ops.filter((o) => o.op === 'fillText' && o.text === AWAITING)).toHaveLength(2);
    // No glow: no shape carries a shadow or adds light, and no element is painted with a radial
    // gradient fading to nothing. The ground of the canvas is the faint wash of v1, one rectangle
    // over the whole canvas, and is not an element. A paint whose every stop is transparent shows nothing.
    for (const o of shapes) {
      expect(o.shadowBlur, o.op).toBe(0);
      expect(o.composite, o.op).toBe('source-over');
      const g = o.style as Gradient | undefined;
      if (o.op === 'fill' && visible(o) && g && typeof g === 'object' && g.kind === 'radial') expect(parse(g.stops[g.stops.length - 1][1]).a).toBeGreaterThan(0);
    }
    // The only shadow is the label shadow of v1, in the colour of the background: it keeps a name readable and lights nothing.
    for (const o of ops.filter((x) => x.op === 'fillText' && x.shadowBlur > 0)) {
      expect(o.shadowBlur).toBeLessThanOrEqual(4);
      expect(o.shadowColor).toBe(canvasTheme().shadow);
    }
    // No halo and no ring: every circle stroked is the rim of a cell, at its radius, never beyond it;
    // the selected and the pointed cell get no circle of their own.
    const maxR = Math.max(...radii);
    const stroked = shapes.filter((o) => o.op === 'stroke' && o.arcs.length);
    for (const o of stroked) for (const a of o.arcs) expect(a).toBeLessThanOrEqual(maxR);
    expect(stroked.length).toBeLessThanOrEqual(concepts.length);
    // No particle: every filled circle is the body of a cell, no smaller than a rejected cell at the end of its fade.
    const minR = Math.min(...radii) * 0.7;
    for (const o of shapes.filter((x) => x.op === 'fill' && visible(x))) for (const a of o.arcs) expect(a).toBeGreaterThanOrEqual(minR);
  });
});
