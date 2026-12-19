import { mulberry32 } from '../runtime/mulberry32';
import { setSource } from '../runtime/rng';
import { companyHeadPx, companyHeadScale, companySubtitle, domainSubtitle, drawCompanies } from './regions';
import type { View } from './view';
import { addCompany, addNode, createScene, domainOf } from './state';

describe('the subtitle over an ontology on the canvas', () => {
  beforeEach(() => setSource(mulberry32(1)));
  afterEach(() => setSource(null));

  it('states the counts only: no description of the ontology and no data sources', () => {
    const s = createScene();
    const c = addCompany(s, 'First line', 'what the first line makes');
    const production = domainOf(s, 'production', c);
    if (production) production.sid = 'dp-production';
    const plant = addNode(s, { label: 'Plant', kind: 'concept', domain: production, company: c, x: 0, y: 0 });
    addNode(s, { label: 'ERP', kind: 'source', domain: production, company: c, x: 10, y: 0 });
    expect(companySubtitle(s, c, [plant])).toBe('1 domain product · 1 concept');
  });

  // Regression (S1): an empty ontology with its first domain product read "0 domain products".
  it('counts every domain product of the ontology, as the inspector lists them, with concepts or not', () => {
    const s = createScene();
    const c = addCompany(s, 'Second line', '');
    const valves = domainOf(s, 'production', c);
    if (valves) valves.sid = 'dp-valves';
    expect(companySubtitle(s, c, [])).toBe('1 domain product · 0 concepts');
    const sales = domainOf(s, 'sales', c);
    if (sales) sales.sid = 'dp-sales';
    const plant = addNode(s, { label: 'Plant', kind: 'concept', domain: valves, company: c, x: 0, y: 0 });
    expect(companySubtitle(s, c, [plant])).toBe('2 domain products · 1 concept');
  });
});

describe('the subtitle over a domain product on the canvas', () => {
  beforeEach(() => setSource(mulberry32(1)));
  afterEach(() => setSource(null));

  // proves: US-020/C6
  it('names no owner in wave 0: its version and its concepts, then what awaits approval', () => {
    const s = createScene();
    const c = addCompany(s, 'First line', '');
    const production = domainOf(s, 'production', c);
    if (!production) throw new Error('no production domain product');
    production.owner = 'Operations';
    const plant = addNode(s, { label: 'Plant', kind: 'concept', domain: production, company: c, x: 0, y: 0 });
    const line = addNode(s, { label: 'Line', kind: 'concept', domain: production, company: c, x: 10, y: 0, pending: true });
    expect(domainSubtitle(s, production, [plant])).toBe('version 1.0 · 1 concept');
    expect(domainSubtitle(s, production, [plant, line])).toBe('version 1.0 · 1 concept · 1 awaiting approval');
  });
});

/** A text drawn on the canvas: where, in which font, and its width as `measureText` gave it. */
interface Drawn {
  text: string;
  font: string;
  x: number;
  y: number;
  width: number;
}

/** The width `measureText` gives in the recording context: 0.6 of the font size per character. */
const widthOf = (text: string, font: string): number => text.length * Number(/(\d+)px/.exec(font)?.[1] ?? 0) * 0.6;

/** A 2D context that records every text it is asked to draw, with the font it was drawn in. */
function recordingContext(texts: Drawn[]): CanvasRenderingContext2D {
  const state: Record<string | symbol, unknown> = { font: '' };
  return new Proxy(state, {
    get(target, key) {
      if (key === 'fillText') return (text: string, x: number, y: number) => texts.push({ text, font: String(target.font), x, y, width: widthOf(text, String(target.font)) });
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

  /** An ontology holding one concept at its centre: the region its name stands over. */
  const withOneConcept = (s: ReturnType<typeof createScene>, name: string) => {
    const c = addCompany(s, name, '');
    addNode(s, { label: `${name} concept`, kind: 'concept', company: c, domain: domainOf(s, 'production', c), x: c.x, y: c.y, alpha: 1 });
    return c;
  };
  /** An ontology with no concept: no region, its name at its centre. */
  const empty = (s: ReturnType<typeof createScene>, name: string) => addCompany(s, name, '');

  /** A view of the world box `[left, top, right, bottom]` at the zoom of the scene, drawing into `texts`. */
  const viewOf = (texts: Drawn[], world: [number, number, number, number], zoom: number): View =>
    ({
      canvas: { width: (world[2] - world[0]) * zoom, height: 600 },
      off: { width: 0, height: 0 },
      ctx: recordingContext(texts),
      octx: recordingContext([]),
      TH: { hull: '#ccc', hullA: 0.05, INK: '0,0,0', INK2: '0,0,0' },
      world,
    }) as unknown as View;

  for (const [kind, make] of [
    ['with concepts', withOneConcept],
    ['with no concept', empty],
  ] as const) {
    // Fit frames two ontologies far apart at 10% to 24%; at 1024 px, several ontologies at 29%.
    for (const zoom of [0.1, 0.24, 0.29, 0.5])
      it(`is drawn at ${Math.round(zoom * 100)}% at a readable size on screen, its subtitle too, ${kind}`, () => {
        const s = createScene();
        make(s, 'First line');
        make(s, 'Second line');
        s.cam.s = zoom;
        const texts: Drawn[] = [];
        drawCompanies(s, viewOf(texts, [-1e6, -1e6, 1e6, 1e6], zoom), 0);
        expect(texts).toHaveLength(4);
        const onScreen = (d: Drawn) => Number(/(\d+)px/.exec(d.font)?.[1]) * zoom;
        for (const d of texts) {
          const isName = d.text === 'FIRST LINE' || d.text === 'SECOND LINE';
          expect(onScreen(d), `${d.text} on screen`).toBeGreaterThanOrEqual(isName ? 13.5 : 9.9);
        }
      });

    // At 360 px Fit frames the two at its smallest zoom, 10%, each near an edge of the canvas.
    it(`stays inside the canvas, its subtitle too, when its ontology lies at an edge, ${kind}`, () => {
      const s = createScene();
      const first = make(s, 'First line');
      const second = make(s, 'Second line');
      const zoom = 0.1;
      s.cam.s = zoom;
      const left = Math.min(first.x, second.x) - 400;
      const right = Math.max(first.x, second.x) + 400;
      const texts: Drawn[] = [];
      drawCompanies(s, viewOf(texts, [left, -3000, right, 3000], zoom), 0);
      expect(texts).toHaveLength(4);
      for (const d of texts) {
        expect(d.x - d.width / 2, `${d.text}: left edge`).toBeGreaterThanOrEqual(left);
        expect(d.x + d.width / 2, `${d.text}: right edge`).toBeLessThanOrEqual(right);
      }
    });
  }

  it('stands over the region of an ontology with concepts, and at the centre of one with none', () => {
    const s = createScene();
    const full = withOneConcept(s, 'First line');
    const bare = empty(s, 'Second line');
    s.cam.s = 1;
    const texts: Drawn[] = [];
    drawCompanies(s, viewOf(texts, [-1e6, -1e6, 1e6, 1e6], 1), 0);
    const at = (text: string) => texts.find((d) => d.text === text) as Drawn;
    // Over the region: above its 175 px tint, well above the concept at the centre.
    expect(at('FIRST LINE').y).toBeLessThan(full.y - 175);
    expect(at('FIRST LINE').x).toBeCloseTo(s.nodes[0].x);
    // At the centre: the name and its subtitle around the ontology's centre, the subtitle under the name.
    expect(Math.abs(at('SECOND LINE').y - bare.y)).toBeLessThan(30);
    expect(at('SECOND LINE').x).toBeCloseTo(bare.x);
    const sub = texts.filter((d) => d.x === at('SECOND LINE').x && d.text !== 'SECOND LINE');
    expect(sub.map((d) => d.text)).toEqual(['0 domain products · 0 concepts']);
    expect(sub[0].y).toBeGreaterThan(at('SECOND LINE').y);
    expect(Math.abs(sub[0].y - bare.y)).toBeLessThan(30);
  });

  it('draws no name for an ontology that is not shown', () => {
    const s = createScene();
    empty(s, 'First line').hidden = true;
    s.cam.s = 1;
    const texts: Drawn[] = [];
    drawCompanies(s, viewOf(texts, [-1e6, -1e6, 1e6, 1e6], 1), 0);
    expect(texts).toEqual([]);
  });

  it('keeps its size of 15 px on screen from 50% up', () => {
    for (const zoom of [0.5, 1, 2]) expect(15 * companyHeadScale(zoom) * zoom).toBeCloseTo(15);
  });

  it('never draws the name below 13.5 px nor the subtitle below 9.9 px on screen, at any zoom', () => {
    // Every whole percent from 5% to 300%; 1e-9 absorbs the floating-point error of the product.
    for (let percent = 5; percent <= 300; percent++) {
      const zoom = percent / 100;
      expect(companyHeadPx(15, zoom) * zoom, `name at ${percent}%`).toBeGreaterThanOrEqual(13.5 - 1e-9);
      expect(companyHeadPx(11, zoom) * zoom, `subtitle at ${percent}%`).toBeGreaterThanOrEqual(9.9 - 1e-9);
    }
  });

  it('draws the name as v1 where that is readable: 15 px at 100%, 30 px in the world at 45%', () => {
    expect(companyHeadPx(15, 1)).toBe(15);
    expect(companyHeadPx(15, 0.46)).toBe(30);
    expect(companyHeadPx(11, 0.46)).toBe(22);
  });
});
