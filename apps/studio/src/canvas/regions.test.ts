import { mulberry32 } from '../runtime/mulberry32';
import { setSource } from '../runtime/rng';
import { companyHeadScale, companySubtitle, drawCompanies } from './regions';
import type { View } from './view';
import { addCompany, addNode, createScene, domainOf } from './state';

describe('the subtitle over an ontology on the canvas', () => {
  beforeEach(() => setSource(mulberry32(1)));
  afterEach(() => setSource(null));

  it('states the counts only: no description of the ontology and no data sources', () => {
    const s = createScene();
    const c = addCompany(s, 'First line', 'what the first line makes');
    const production = domainOf(s, 'production', c);
    const plant = addNode(s, { label: 'Plant', kind: 'concept', domain: production, company: c, x: 0, y: 0 });
    addNode(s, { label: 'ERP', kind: 'source', domain: production, company: c, x: 10, y: 0 });
    expect(companySubtitle(s, c, [plant])).toBe('1 domain product · 1 concept');
  });
});

/** A text drawn on the canvas: where, in which font, and its width as `measureText` gave it. */
interface Drawn {
  text: string;
  font: string;
  x: number;
  width: number;
}

/** The width `measureText` gives in the recording context: 0.6 of the font size per character. */
const widthOf = (text: string, font: string): number => text.length * Number(/(\d+)px/.exec(font)?.[1] ?? 0) * 0.6;

/** A 2D context that records every text it is asked to draw, with the font it was drawn in. */
function recordingContext(texts: Drawn[]): CanvasRenderingContext2D {
  const state: Record<string | symbol, unknown> = { font: '' };
  return new Proxy(state, {
    get(target, key) {
      if (key === 'fillText') return (text: string, x: number) => texts.push({ text, font: String(target.font), x, width: widthOf(text, String(target.font)) });
      if (key === 'measureText') return (text: string) => ({ width: widthOf(text, String(target.font)) });
      if (key === 'getTransform') return () => ({ a: 1, b: 0, c: 0, d: 1, e: 0, f: 0 });
      if (key in target) return target[key];
      return () => undefined;
    },
    set(target, key, value) {
      target[key] = value;
      return true;
    },
  }) as unknown as CanvasRenderingContext2D;
}

describe('the name over an ontology at low zoom', () => {
  beforeEach(() => setSource(mulberry32(1)));
  afterEach(() => setSource(null));

  // Fit frames two empty ontologies far apart at 10% to 24%: each is one root cell and its hull.
  for (const zoom of [0.1, 0.24])
    it(`is drawn at ${zoom * 100}% at a readable size on screen`, () => {
      const s = createScene();
      addCompany(s, 'First line', '');
      addCompany(s, 'Second line', '');
      s.cam.s = zoom;
      const texts: Drawn[] = [];
      const v = {
        canvas: { width: 1000, height: 600 },
        off: { width: 0, height: 0 },
        ctx: recordingContext(texts),
        octx: recordingContext([]),
        TH: { hull: '#ccc', hullA: 0.05, INK: '0,0,0', INK2: '0,0,0' },
        world: [-1e6, -1e6, 1e6, 1e6],
      } as unknown as View;
      drawCompanies(s, v, 0);
      for (const name of ['FIRST LINE', 'SECOND LINE']) {
        const drawn = texts.find((x) => x.text === name);
        expect(drawn, name).toBeDefined();
        const px = Number(/(\d+)px/.exec(drawn?.font ?? '')?.[1]);
        expect(px * zoom, `${name} on screen`).toBeGreaterThanOrEqual(13);
      }
    });

  // At 360 px Fit frames the two at its smallest zoom, 10%, each root near an edge of the canvas.
  it('stays inside the canvas, its subtitle too, when its ontology lies at an edge', () => {
    const s = createScene();
    const first = addCompany(s, 'First line', '');
    const second = addCompany(s, 'Second line', '');
    const zoom = 0.1;
    s.cam.s = zoom;
    const roots = [first.root?.x ?? 0, second.root?.x ?? 0];
    const left = Math.min(...roots) - 400;
    const right = Math.max(...roots) + 400;
    const texts: Drawn[] = [];
    const v = {
      canvas: { width: (right - left) * zoom, height: 600 },
      off: { width: 0, height: 0 },
      ctx: recordingContext(texts),
      octx: recordingContext([]),
      TH: { hull: '#ccc', hullA: 0.05, INK: '0,0,0', INK2: '0,0,0' },
      world: [left, -3000, right, 3000],
    } as unknown as View;
    drawCompanies(s, v, 0);
    expect(texts).toHaveLength(4);
    for (const d of texts) {
      expect(d.x - d.width / 2, `${d.text}: left edge`).toBeGreaterThanOrEqual(left);
      expect(d.x + d.width / 2, `${d.text}: right edge`).toBeLessThanOrEqual(right);
    }
  });

  it('keeps its size of 15 px on screen from 50% up', () => {
    for (const zoom of [0.5, 1, 2]) expect(15 * companyHeadScale(zoom) * zoom).toBeCloseTo(15);
  });
});
