import { mulberry32 } from '../runtime/mulberry32';
import { random, setSource } from '../runtime/rng';
import { fitScene, fitTarget, repel } from './physics';
import { addCompany, addNode, createScene } from './state';
import type { Node } from './types';

/** The repulsion as a pass over every pair of nodes, in index order. */
function repelEveryPair(nodes: Node[], dt: number): void {
  for (let i = 0; i < nodes.length; i++) {
    const a = nodes[i];
    for (let j = i + 1; j < nodes.length; j++) {
      const b = nodes[j];
      if ((a.split && a.split.from === b) || (b.split && b.split.from === a)) continue;
      let dx = b.x - a.x,
        dy = b.y - a.y,
        d2 = dx * dx + dy * dy;
      if (d2 < 1) {
        dx = random() - 0.5;
        dy = random() - 0.5;
        d2 = 1;
      }
      const d = Math.sqrt(d2);
      const want = (a.rt + b.rt) * 3.6;
      if (d < want) {
        const f = ((want - d) / want) * 950,
          fx = (dx / d) * f,
          fy = (dy / d) * f;
        if (!a.fixed && !a.drag) {
          a.vx -= fx * dt;
          a.vy -= fy * dt;
        }
        if (!b.fixed && !b.drag) {
          b.vx += fx * dt;
          b.vy += fy * dt;
        }
      }
    }
  }
}

/** A crowded model: cells of two sizes, some fixed, dragged, dividing or on top of one another. */
function crowd(seed: number, count: number, spread: number): Node[] {
  setSource(mulberry32(seed));
  const s = createScene();
  for (let i = 0; i < count; i++) {
    const n = addNode(s, {
      x: (random() - 0.5) * spread,
      y: (random() - 0.5) * spread,
      vx: (random() - 0.5) * 40,
      vy: (random() - 0.5) * 40,
      rt: i % 7 === 0 ? 16 : 24,
      fixed: i % 50 === 0,
      drag: i % 61 === 0,
    });
    if (i % 23 === 0 && i > 0) {
      const from = s.nodes[i - 1];
      n.x = from.x;
      n.y = from.y;
      n.split = { from, start: 0, dur: 0.85, ang: 0, broken: false, kicked: false, D: 70 };
    } else if (i % 31 === 0 && i > 0) {
      // Right on top of another cell: the pair takes a random nudge.
      n.x = s.nodes[i - 1].x;
      n.y = s.nodes[i - 1].y;
    }
  }
  return s.nodes;
}

describe('Fit', () => {
  // proves: US-025/C1 [part]
  it('frames every ontology shown, side by side, in the canvas of the Model at 1440 px', () => {
    const s = createScene();
    const west = addNode(s, { x: -1500, y: 0 });
    const east = addNode(s, { x: 1500, y: 120 });
    const width = 700,
      height = 560;
    const fit = fitTarget(s.nodes, width, height);
    expect(fit).not.toBeNull();
    const { ts, tx } = fit as { ts: number; tx: number };
    // Both cells and the room of their hulls fit across the canvas.
    expect((east.x - west.x + 2 * 255) * ts).toBeLessThanOrEqual(width);
    expect(tx).toBe(0);
  });

  it('frames nothing when no cell is drawn', () => {
    expect(fitTarget([], 700, 560)).toBeNull();
  });

  // proves: decision 102
  // The canvas of the Model at 360, 1024 and 1440 px, as the physics step hands it to Fit: its
  // width less 60 px and its height less 250 px, the room of the bar and the docked No concepts block.
  for (const [label, width, height] of [
    ['360', 330, 530],
    ['1024', 900, 612],
    ['1440', 772, 745],
  ] as const)
    it(`frames two ontologies with no concept at ${label} px: both centres, where their names stand, inside the canvas and above the docked block`, () => {
      const s = createScene();
      const first = addCompany(s, 'First line', '');
      const second = addCompany(s, 'Second line', '');
      const fit = fitScene(s, width - 60, height - 250);
      expect(fit).not.toBeNull();
      const { ts, tx, ty } = fit as { ts: number; tx: number; ty: number };
      const at = (c: typeof first) => [width / 2 + (c.x - tx) * ts, height / 2 + (c.y - ty) * ts];
      for (const c of [first, second]) {
        const [x, y] = at(c);
        // Each ontology's centre is on the canvas; the renderer keeps its name inside the canvas.
        expect(x, `${c.name}: left`).toBeGreaterThanOrEqual(0);
        expect(x, `${c.name}: right`).toBeLessThanOrEqual(width);
        // The docked block and the bar take the lowest 220 px of the canvas; the subtitle hangs 16 px under the centre.
        expect(y + 16, `${c.name}: above the docked block`).toBeLessThanOrEqual(height - 220);
      }
      // The names, about 120 px wide on screen with their subtitles, never run into each other.
      expect(at(second)[0] - at(first)[0], 'room between the two names').toBeGreaterThanOrEqual(130);
    });

  // proves: decision 102
  it('lifts the frame of empty ontologies, so their names stand above the middle, clear of the block docked at the bottom', () => {
    const s = createScene();
    const first = addCompany(s, 'First line', '');
    addCompany(s, 'Second line', '');
    const height = 533;
    const { ts, ty } = fitScene(s, 300, height - 250) as { ts: number; ty: number };
    expect((first.y - ty) * ts).toBeLessThanOrEqual(-40);
  });

  // proves: decision 102
  it('frames one ontology with no concept and nothing else at its centre, at full size, where its name stands', () => {
    const s = createScene();
    const c = addCompany(s, 'First line', '');
    expect(fitScene(s, 700, 560)).toEqual({ ts: 1, tx: c.x, ty: c.y });
  });

  // Regression: cells of a refused draft lived for a frame, Fit framed them, and once they faded
  // the camera stayed on the empty place where they stood, the name of the ontology out of view.
  it('frames the empty ontology again once the cells of a refused draft are fading', () => {
    const s = createScene();
    const c = addCompany(s, 'First line', '');
    addNode(s, { kind: 'concept', company: c, x: -48, y: -702, dying: { start: 0 } });
    addNode(s, { kind: 'concept', company: c, x: -48, y: -702, dying: { start: 0 } });
    expect(fitScene(s, 700, 560)).toEqual({ ts: 1, tx: c.x, ty: c.y });
  });

  it('leaves the camera where it is for one cell, as v1 did', () => {
    const s = createScene();
    const c = addCompany(s, 'First line', '');
    addNode(s, { kind: 'concept', company: c, x: 40, y: 0 });
    expect(fitScene(s, 700, 560)).toBeNull();
  });

  it('frames the cells of an ontology and the centre of one with no concept together', () => {
    const s = createScene();
    const full = addCompany(s, 'First line', '');
    const bare = addCompany(s, 'Second line', '');
    addNode(s, { kind: 'concept', company: full, x: full.x, y: full.y });
    const fit = fitScene(s, 700, 560) as { tx: number };
    expect(fit.tx).toBeCloseTo((full.x + bare.x) / 2);
  });
});

describe('repulsion', () => {
  afterEach(() => setSource(null));

  it('adds the same forces, in the same order, as a pass over every pair', () => {
    for (const [seed, count, spread] of [
      [1, 400, 2400],
      [2, 700, 1200],
      [3, 60, 300],
    ]) {
      const a = crowd(seed, count, spread);
      const b = crowd(seed, count, spread);
      setSource(mulberry32(99));
      repelEveryPair(a, 1 / 60);
      const nextA = random();
      setSource(mulberry32(99));
      repel(b, 1 / 60);
      const nextB = random();
      for (let i = 0; i < count; i++) {
        expect(b[i].vx).toBe(a[i].vx);
        expect(b[i].vy).toBe(a[i].vy);
      }
      // The coincident pairs drew the same random nudges, so the stream stands at the same place.
      expect(nextB).toBe(nextA);
    }
  });

  it('measures the distance to the cells near a cell only, not to every cell', () => {
    const nodes = crowd(5, 2000, 40000);
    const sqrt = vi.spyOn(Math, 'sqrt');
    repel(nodes, 1 / 60);
    const pairs = sqrt.mock.calls.length;
    sqrt.mockRestore();
    expect(pairs).toBeLessThan(2000 * 40);
    expect(pairs).toBeLessThan((2000 * 1999) / 2 / 20);
  });
});
