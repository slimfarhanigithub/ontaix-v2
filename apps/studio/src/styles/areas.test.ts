import { readFileSync } from 'node:fs';
import { join } from 'node:path';

/** Every selector of a stylesheet, comments and at-rule heads left out. */
function selectors(css: string): string[] {
  const out: string[] = [];
  for (const m of css.replace(/\/\*[\s\S]*?\*\//g, '').matchAll(/([^{}]+)\{/g)) {
    const head = m[1].trim();
    if (head.startsWith('@')) continue;
    out.push(...head.split(',').map((s) => s.trim()));
  }
  return out;
}

describe('the stylesheet of the area pages', () => {
  // The canvas's Domains card draws its switches with `.sw`; the area pages' switch must not restyle them.
  it('names the class of the canvas switches only inside a switch row', () => {
    const css = readFileSync(join(__dirname, 'areas.css'), 'utf8');
    const leaking = selectors(css).filter((s) => /\.sw(?![\w-])/.test(s) && !s.startsWith('.switch-row'));
    expect(leaking).toEqual([]);
  });

  // A helper under a field of a dialog form sits in the field's column, not in the column of the labels.
  it('puts a field helper of a dialog form in the last column of the form grid', () => {
    const css = readFileSync(join(__dirname, 'areas.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
    expect(css).toMatch(/\.form \.field-help\{[^}]*grid-column:-2 \/ -1;/);
  });
});
