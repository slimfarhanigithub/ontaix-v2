/**
 * tokens.css against contracts/design-tokens.json: every custom property of the raw `:root`
 * block is in the contract with the same value, and every css and font token of the contract is
 * defined in tokens.css. The alias block of tokens.css is outside the contract.
 */
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

interface Token {
  $value: string;
}
type Group = Record<string, Token | string | undefined>;

const contract = JSON.parse(readFileSync(resolve(__dirname, '../../../../contracts/design-tokens.json'), 'utf8')) as {
  css: { light: Group; radius: Group };
  font: Group;
};

/** The declarations of the first `:root` block of tokens.css, whitespace collapsed. */
function rawBlock(): Record<string, string> {
  const css = readFileSync(resolve(__dirname, 'tokens.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
  const block = css.match(/:root\s*\{([^}]*)\}/);
  if (!block) throw new Error('tokens.css has no :root block');
  const out: Record<string, string> = {};
  for (const m of block[1].matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)) out[m[1]] = m[2].trim().replace(/\s+/g, ' ');
  return out;
}

/** The contract's css and font tokens as custom properties, a reference `{font.x}` written as `var(--font-x)`. */
function contracted(): Record<string, string> {
  const out: Record<string, string> = {};
  const add = (prefix: string, group: Group) => {
    for (const [name, token] of Object.entries(group))
      if (!name.startsWith('$') && typeof token === 'object') out[`--${prefix}${name}`] = token.$value.replace(/^\{font\.([\w-]+)\}$/, 'var(--font-$1)');
  };
  add('', contract.css.light);
  add('radius-', contract.css.radius);
  add('font-', { sans: contract.font.sans, display: contract.font.display, serif: contract.font.serif, mono: contract.font.mono });
  return out;
}

// proves: US-147/C1 NFR-PRT-03
describe('tokens.css follows contracts/design-tokens.json', () => {
  const css = rawBlock();
  const json = contracted();

  it('defines every token of the contract with its value', () => {
    expect(Object.keys(json).length).toBeGreaterThan(40);
    const differ = Object.entries(json)
      .filter(([name, value]) => css[name] !== value)
      .map(([name, value]) => `${name}: contract ${value}, tokens.css ${css[name] ?? 'absent'}`);
    expect(differ).toEqual([]);
  });

  it('holds no token the contract lacks', () => {
    expect(Object.keys(css).filter((name) => !(name in json))).toEqual([]);
  });
});
