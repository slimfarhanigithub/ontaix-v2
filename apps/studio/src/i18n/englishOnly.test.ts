/**
 * The Studio is in English only: one English catalogue, both entry pages declared English, dates
 * and numbers in an English locale, and no language for a person to choose. The showcase keeps its
 * own messages, and no module of the Studio reads them.
 */
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative, resolve, sep } from 'node:path';

import { dictionary } from './dictionary';
import { en } from './en';
import { LOCALE } from './i18n';

const STUDIO = resolve(__dirname, '../..');

function* walk(dir: string): Generator<string> {
  for (const name of readdirSync(dir)) {
    const full = join(dir, name);
    if (statSync(full).isDirectory()) yield* walk(full);
    else if (/\.(ts|tsx)$/.test(name) && !/\.test\.tsx?$/.test(name)) yield full;
  }
}

// proves: US-001/C5
// proves: NFR-UXA-03 [part]
// proves: FR-CAP-11 [part]
describe('the Studio is in English only', () => {
  it('has one catalogue, the English one', () => {
    const entries = readdirSync(join(STUDIO, 'src/i18n'));
    expect(entries.filter((e) => statSync(join(STUDIO, 'src/i18n', e)).isDirectory())).toEqual(['en']);
    expect(dictionary).toBe(en);
  });

  it('declares both entry pages English and formats in an English locale', () => {
    for (const page of ['index.html', 'showcase/index.html']) expect(readFileSync(join(STUDIO, page), 'utf8')).toMatch(/<html lang="en">/);
    expect(LOCALE).toMatch(/^en-/);
  });

  it('reads no message of the showcase and offers no language to choose', () => {
    const readers = [...walk(join(STUDIO, 'src'))]
      .filter((f) => /from ['"][./]*showcase\/messages/.test(readFileSync(f, 'utf8')))
      .map((f) => relative(STUDIO, f).split(sep).join('/'));
    expect(readers).toEqual([]);
    const choices = Object.entries(en).filter(([k, v]) => /\blanguage\b(?! model)/i.test(v) || /\.(language|locale)\b/i.test(k));
    expect(choices).toEqual([]);
  });
});
