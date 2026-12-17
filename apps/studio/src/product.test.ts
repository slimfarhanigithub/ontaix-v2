import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative, resolve, sep } from 'node:path';

import { en } from './i18n/en';
import { PRODUCT_NAME } from './product';

const STUDIO = resolve(__dirname, '..');
/** The names the product carried before it was called Ontaix. */
const FORMER_NAMES = /Ontology Builder/i;

function* walk(dir: string): Generator<string> {
  for (const name of readdirSync(dir)) {
    const full = join(dir, name);
    if (statSync(full).isDirectory()) yield* walk(full);
    else if (/\.(css|html|ts|tsx)$/.test(name)) yield full;
  }
}

describe('the product name', () => {
  // proves: US-001/C4 [part]
  it('is Ontaix, and no file of the Studio or its showcase writes another', () => {
    expect(PRODUCT_NAME).toBe('Ontaix');
    const files = [...walk(join(STUDIO, 'src')), ...walk(join(STUDIO, 'showcase')), join(STUDIO, 'index.html')];
    const named = files.filter((f) => FORMER_NAMES.test(readFileSync(f, 'utf8'))).map((f) => relative(STUDIO, f).split(sep).join('/'));
    expect(named.filter((f) => f !== 'src/product.test.ts')).toEqual([]);
  });

  it('heads the tab title of both entry pages and the catalogue', () => {
    for (const page of ['index.html', 'showcase/index.html'])
      expect(readFileSync(join(STUDIO, page), 'utf8')).toMatch(new RegExp(`<title>${PRODUCT_NAME}\\b`));
    expect(en['common.pageTitle'].startsWith(PRODUCT_NAME)).toBe(true);
  });
});
