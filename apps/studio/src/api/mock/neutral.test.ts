import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';

import { HOME_COMPANY } from './seed';

/** Company names the v1 demo and the first suites used; none may appear where the product or its pictures draw from. */
const COMPANIES = /Northwind|Aurora|Contoso|Fabrikam|Litware|Tailspin|Woodgrove|Adventure Works|Wide World|Proseware|Wingtip|Coho|Trey Research|Alpine Ski/i;
/** The tagline of the v1 demo company. */
const TAGLINE = /industrial pumps|2,300 people|4 plants/i;

const root = join(__dirname, '..', '..', '..');
const files = (dir: string): string[] =>
  readdirSync(dir).flatMap((f) => {
    const p = join(dir, f);
    return statSync(p).isDirectory() ? files(p) : /\.(ts|tsx)$/.test(f) ? [p] : [];
  });

describe('the in-browser API and the screenshot fixtures name no company (D-153)', () => {
  it('seeds its first ontology with a neutral name and no description', () => {
    expect(HOME_COMPANY).toEqual({ name: 'First line', sub: '', firstDomainProduct: 'Sales' });
  });

  it('holds no company name or demo tagline in the mock, the canvas test models or the screenshot suite', () => {
    const sources = [...files(join(root, 'src', 'api', 'mock')), join(root, 'src', 'canvas', 'testModels.ts'), ...files(join(root, '..', '..', 'tests', 'screenshots')).filter((f) => !f.includes('output'))];
    const named = sources.filter((f) => !f.endsWith('neutral.test.ts')).filter((f) => COMPANIES.test(readFileSync(f, 'utf8')) || TAGLINE.test(readFileSync(f, 'utf8')));
    expect(named.map((f) => f.slice(root.length))).toEqual([]);
  });
});
