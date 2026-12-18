/**
 * The tip of a relationship on the canvas: an arrow head where the two concepts stand far enough
 * apart, and no end mark at all otherwise. Section 2.2 of the UX specification forbids a glow, so
 * no tip is ever painted with a radial gradient that fades to nothing.
 */
import { drawLinks } from './links';
import { addCompany, addLink, addNode, createScene, type SceneState } from './state';
import type { Link } from './types';
import type { View } from './view';

interface Paint {
  op: 'fill' | 'stroke';
  radial: boolean;
}

/** A 2D context that records each fill and stroke and whether it was painted with a radial gradient. */
function recordingContext(): { ctx: CanvasRenderingContext2D; paints: Paint[] } {
  const paints: Paint[] = [];
  const radials = new Set<object>();
  const state: Record<string, unknown> = {};
  const ctx = new Proxy({} as CanvasRenderingContext2D, {
    get: (_t, prop) => {
      if (typeof prop === 'string' && prop in state) return state[prop];
      return () => {
        switch (prop) {
          case 'createRadialGradient': {
            const g = { addColorStop() {} };
            radials.add(g);
            return g;
          }
          case 'fill':
          case 'stroke': {
            const style = state[prop === 'fill' ? 'fillStyle' : 'strokeStyle'];
            paints.push({ op: prop, radial: typeof style === 'object' && style !== null && radials.has(style) });
            return undefined;
          }
          case 'measureText':
            return { width: 0 };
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
  return { ctx, paints };
}

const view = (ctx: CanvasRenderingContext2D): View =>
  ({ ctx, W: 1440, H: 900, DPR: 1, world: [-1e4, -1e4, 1e4, 1e4], TH: { INK: '0,0,0', INK2: '0,0,0', CHIP: '0,0,0', shadow: 'rgba(0,0,0,0)' }, panelOff: () => false }) as unknown as View;

/** Two concepts `gap` pixels apart, rim to rim, joined by one relationship at full opacity. */
function pair(gap: number): { s: SceneState; l: Link } {
  const s = createScene();
  const company = addCompany(s, 'Tip', '');
  const a = addNode(s, { kind: 'concept', company, x: 0, y: 0, alpha: 1 });
  const b = addNode(s, { kind: 'concept', company, x: 0, y: 0, alpha: 1 });
  b.x = a.r + gap + b.r;
  const l = addLink(s, a, b, 'rel', 230, '', 0.5);
  l.alpha = 1;
  l.grow = null;
  return { s, l };
}

function paintsOf(s: SceneState, t: number): Paint[] {
  const { ctx, paints } = recordingContext();
  drawLinks(s, view(ctx), t);
  return paints;
}

describe('the tip of a relationship', () => {
  // proves: FR-MOD-08
  it('draws an arrow head, and no radial gradient, when the concepts stand apart', () => {
    const { s } = pair(120);
    const paints = paintsOf(s, 10);
    expect(paints.filter((p) => p.op === 'fill' && !p.radial).length).toBeGreaterThanOrEqual(1);
    expect(paints.filter((p) => p.radial)).toEqual([]);
  });

  // proves: FR-MOD-08
  it('draws no end mark while the relationship grows', () => {
    const { s, l } = pair(120);
    l.grow = { start: 10 };
    const paints = paintsOf(s, 10.1);
    expect(paints.filter((p) => p.op === 'fill')).toEqual([]);
  });

  // proves: FR-MOD-08
  it('draws no end mark when the concepts are too close for an arrow head', () => {
    const { s } = pair(10);
    const paints = paintsOf(s, 10);
    expect(paints.filter((p) => p.op === 'fill')).toEqual([]);
  });
});
