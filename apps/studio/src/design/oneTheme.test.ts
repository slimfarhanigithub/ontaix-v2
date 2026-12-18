/**
 * One theme, the warm-stone light theme: the tokens are defined once, on `:root`, with a light
 * colour scheme; no stylesheet, module or page of the Studio or its showcase holds a dark variant
 * or a way to switch to one; the catalogue offers no theme to choose; and the API contract has
 * no theme to store.
 */
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative, resolve, sep } from 'node:path';

import { en } from '../i18n/en';

const STUDIO = resolve(__dirname, '../..');
const REPO = resolve(STUDIO, '../..');

function* walk(dir: string): Generator<string> {
  for (const name of readdirSync(dir)) {
    const full = join(dir, name);
    if (statSync(full).isDirectory()) yield* walk(full);
    else if (/\.(css|html|ts|tsx)$/.test(name) && !/\.test\.tsx?$/.test(name)) yield full;
  }
}

const rel = (f: string) => relative(STUDIO, f).split(sep).join('/');
const files = [...walk(join(STUDIO, 'src')), ...walk(join(STUDIO, 'showcase')), join(STUDIO, 'index.html'), join(STUDIO, 'showcase/index.html')];

/** What a second theme or a switch between themes is written with, in CSS, markup or code. */
const SECOND_THEME = [
  /prefers-color-scheme/i,
  /color-scheme\s*:\s*[^;]*\bdark\b/i,
  /colorScheme/,
  /data-theme/i,
  /\.(dark|theme-[\w-]+)\b\s*[{,]/,
  /\b(setTheme|toggleTheme|themeSwitch|darkMode)\b/,
];

/** The custom properties a stylesheet defines, with the selector it defines them on. */
function definitions(css: string): { selector: string; name: string }[] {
  const out: { selector: string; name: string }[] = [];
  const noComments = css.replace(/\/\*[\s\S]*?\*\//g, '');
  for (const block of noComments.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    for (const decl of block[2].matchAll(/(--[\w-]+)\s*:/g)) out.push({ selector: block[1].trim(), name: decl[1] });
  }
  return out;
}

// proves: US-001/C10
describe('one theme, the warm-stone light theme', () => {
  it('defines the colour tokens once, on :root, with the light colour scheme', () => {
    const css = readFileSync(join(STUDIO, 'src/design/tokens.css'), 'utf8');
    const defs = definitions(css);
    expect(defs.length).toBeGreaterThan(0);
    expect([...new Set(defs.map((d) => d.selector))]).toEqual([':root']);
    const names = defs.map((d) => d.name);
    expect(names.filter((n, i) => names.indexOf(n) !== i), 'a token defined twice').toEqual([]);
    expect(css.replace(/\/\*[\s\S]*?\*\//g, '')).toMatch(/color-scheme\s*:\s*light\s*;/);
  });

  it('holds no dark variant and no theme switch in any file of the Studio or its showcase', () => {
    expect(files.length).toBeGreaterThan(50);
    const hits = files.flatMap((f) => {
      const text = readFileSync(f, 'utf8');
      return SECOND_THEME.filter((re) => re.test(text)).map((re) => `${rel(f)}: ${re}`);
    });
    expect(hits).toEqual([]);
  });

  it('redefines no colour token outside the design folder', () => {
    const tokenNames = new Set(definitions(readFileSync(join(STUDIO, 'src/design/tokens.css'), 'utf8')).map((d) => d.name));
    const redefined = files
      .filter((f) => !rel(f).startsWith('src/design/'))
      .flatMap((f) => definitions(readFileSync(f, 'utf8')).filter((d) => tokenNames.has(d.name)).map((d) => `${rel(f)}: ${d.selector} ${d.name}`));
    expect(redefined).toEqual([]);
  });

  it('offers no theme to choose in the catalogue', () => {
    const offers = Object.entries(en).filter(([k, v]) => /theme|dark mode|light mode/i.test(`${k} ${v}`));
    expect(offers).toEqual([]);
  });

  it('has no theme in the API contract or the database schema', () => {
    for (const contract of ['contracts/openapi.yaml', 'contracts/schema.sql']) {
      expect(readFileSync(join(REPO, contract), 'utf8'), contract).not.toMatch(/\btheme\b/i);
    }
  });
});
