import { act } from '@testing-library/react';

import { paramNames } from '../../src/i18n/format';
import { applyLanguage } from '../../src/i18n/language';
import { en as studioEn } from '../../src/i18n/en';
import { de } from './de';
import { en } from './en';
import { fr } from './fr';
import { showcaseT } from './messages';

afterEach(() => {
  act(() => applyLanguage('en'));
});

describe('the showcase messages', () => {
  const keys = Object.keys(en) as (keyof typeof en)[];

  it('hold a non-empty string for every English key, with its parameters, in every language', () => {
    for (const dict of [en, fr, de]) {
      expect(keys.filter((k) => dict[k].trim() === '')).toEqual([]);
      expect(keys.filter((k) => paramNames(dict[k]).join() !== paramNames(en[k]).join())).toEqual([]);
      for (const v of Object.values(dict)) expect(v).not.toContain('§');
    }
  });

  it('share no key with the Studio catalogue, which carries none of them', () => {
    expect(keys.filter((k) => k in studioEn)).toEqual([]);
  });

  it('follow the portal language', () => {
    expect(showcaseT('demo.button.label')).toBe('Grow a demo brain');
    act(() => applyLanguage('fr'));
    expect(showcaseT('demo.bar.grown', { n: 3 })).toBe('Le cerveau de démonstration a poussé : 3 concepts.');
  });
});
