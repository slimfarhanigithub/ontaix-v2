/**
 * The focus is seen on every field (US-001/C8): a rule that marks a focused field outweighs the
 * rule that draws the field, and the proposal bar shows the global ring on the whole pill while
 * its field, which draws none of its own, holds the focus.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

interface Rule {
  selector: string;
  body: string;
}

/** Every rule of a stylesheet, one per selector, comments and at-rule heads left out. */
function rules(file: string): Rule[] {
  const css = readFileSync(join(__dirname, file), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
  const out: Rule[] = [];
  for (const m of css.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    const head = m[1].trim();
    if (head.startsWith('@')) continue;
    for (const selector of head.split(',').map((s) => s.trim())) out.push({ selector, body: m[2] });
  }
  return out;
}

/** Specificity as [ids, classes, elements]; the argument of :not() counts, :not itself does not. */
function specificity(selector: string): [number, number, number] {
  let s = selector.replace(/:not\(([^()]*)\)/g, ' $1 ');
  const ids = (s.match(/#[\w-]+/g) ?? []).length;
  s = s.replace(/#[\w-]+/g, ' ');
  const classes = (s.match(/\.[\w-]+|\[[^\]]*\]|:(?!:)[\w-]+/g) ?? []).length;
  s = s.replace(/\.[\w-]+|\[[^\]]*\]|::?[\w-]+/g, ' ');
  const elements = (s.match(/[a-z][\w-]*/gi) ?? []).length;
  return [ids, classes, elements];
}

const weight = ([a, b, c]: [number, number, number]) => a * 10_000 + b * 100 + c;

describe('the focus of a field', () => {
  it('outweighs the rule that draws the field, so the focused border shows', () => {
    const editor = rules('editor.css');
    const base = editor.filter((r) => r.selector.startsWith('.field input') && !r.selector.includes(':focus') && /border|outline/.test(r.body));
    const focus = editor.filter((r) => r.selector.startsWith('.field input') && r.selector.includes(':focus') && /border-color/.test(r.body));
    expect(base.length).toBeGreaterThan(0);
    expect(focus.length).toBeGreaterThan(0);
    for (const b of base) expect(Math.max(...focus.map((f) => weight(specificity(f.selector)))), b.selector).toBeGreaterThanOrEqual(weight(specificity(b.selector)));
  });
});

describe('an invalid field', () => {
  // Regression: the invalid rule was weaker than the rule that draws the field, so no error border ever showed.
  const editor = rules('editor.css');
  const invalid = editor.filter((r) => r.selector.startsWith('.field ') && r.selector.includes('[aria-invalid="true"]'));
  /** The rules that draw the error border, apart from those that add the focus ring. */
  const border = invalid.filter((r) => !r.selector.includes(':focus'));
  const strongest = (kind: string) => Math.max(...border.filter((r) => new RegExp(`^\\.field ${kind}\\b`).test(r.selector)).map((r) => weight(specificity(r.selector))));

  it('draws its border in the danger colour', () => {
    expect(border.length).toBeGreaterThan(0);
    for (const r of border) expect(r.body.replace(/\s+/g, ''), r.selector).toContain('border-color:var(--danger)');
  });

  for (const kind of ['input', 'textarea', 'select'])
    it(`shows the global focus ring when it holds the focus, a ${kind}, over the rule that takes the outline away`, () => {
      const ring = invalid.filter((r) => new RegExp(`^\\.field ${kind}\\b`).test(r.selector) && r.selector.includes(':focus'));
      expect(ring.length, kind).toBeGreaterThan(0);
      for (const r of ring) {
        const body = r.body.replace(/\s+/g, '');
        expect(body, r.selector).toContain('outline:2.5pxsolidvar(--link)');
        expect(body, r.selector).toContain('outline-offset:2px');
      }
      const noOutline = editor.filter((r) => new RegExp(`^\\.field ${kind}\\b`).test(r.selector) && /outline\s*:\s*(0|none)/.test(r.body));
      for (const n of noOutline) {
        expect(Math.max(...ring.map((r) => weight(specificity(r.selector)))), n.selector).toBeGreaterThanOrEqual(weight(specificity(n.selector)));
        expect(Math.min(...ring.map((r) => editor.indexOf(r))), n.selector).toBeGreaterThan(editor.indexOf(n));
      }
    });

  for (const kind of ['input', 'textarea', 'select'])
    it(`outweighs the rules that draw a ${kind} and mark its focus, so the error border shows, focused or not`, () => {
      const drawing = editor.filter((r) => new RegExp(`^\\.field ${kind}\\b`).test(r.selector) && !r.selector.includes('[aria-invalid') && /border/.test(r.body));
      expect(drawing.length).toBeGreaterThan(0);
      for (const d of drawing) expect(strongest(kind), d.selector).toBeGreaterThanOrEqual(weight(specificity(d.selector)));
      // On equal weight the later rule wins: the invalid rule comes after every rule it must outweigh.
      const last = Math.max(...drawing.map((d) => editor.indexOf(d)));
      expect(Math.min(...border.map((r) => editor.indexOf(r)))).toBeGreaterThan(last);
    });
});

describe('the focus of a checkbox or a radio in a field', () => {
  // Regression: the Groups checkboxes of Add user lost the global ring to the rule that draws text fields.
  it('is never taken away by the rule that draws the text fields', () => {
    const offending = rules('editor.css').filter(
      (r) => /^\.field input/.test(r.selector) && /outline\s*:\s*(0|none)/.test(r.body) && !(r.selector.includes(':not([type="checkbox"])') && r.selector.includes(':not([type="radio"])')),
    );
    expect(offending.map((r) => r.selector)).toEqual([]);
  });

  // The same checkboxes sit in the dialog forms of Edit user and Add existing account (`.form`).
  it('keeps the ring in the dialog forms too', () => {
    const offending = rules('reference.css').filter(
      (r) => /^\.form input/.test(r.selector) && /outline\s*:\s*(0|none)/.test(r.body) && !(r.selector.includes(':not([type="checkbox"])') && r.selector.includes(':not([type="radio"])')),
    );
    expect(offending.map((r) => r.selector)).toEqual([]);
  });
});

describe('Delete relationship in the form of a relationship', () => {
  // Decision 101: secondary, in --danger, at the left of the foot, apart from Propose and Cancel.
  it('reads in the danger colour and pushes Propose and Cancel to the right', () => {
    const rule = rules('editor.css').find((r) => /\.cp-delete$/.test(r.selector));
    const body = (rule?.body ?? '').replace(/\s+/g, '');
    expect(body).toContain('color:var(--danger)');
    expect(body).toContain('margin-right:auto');
  });
});

describe('the focus of the proposal bar', () => {
  it('draws the global ring on the whole pill while its field holds the focus', () => {
    const all = [...rules('reference.css'), ...rules('studio.css'), ...rules('editor.css')];
    const ring = all.filter((r) => /^form\.bar:focus-within$|^form\.bar:has\(/.test(r.selector));
    expect(ring.map((r) => r.body.replace(/\s+/g, ''))).toContainEqual(expect.stringContaining('outline:2.5pxsolidvar(--link)'));
    expect(ring.map((r) => r.body.replace(/\s+/g, ''))).toContainEqual(expect.stringContaining('outline-offset:2px'));
  });
});
