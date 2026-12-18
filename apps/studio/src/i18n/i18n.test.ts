import { renderHook } from '@testing-library/react';

import { dictionary } from './dictionary';
import { areas, en } from './en';
import { formatMessage, paramNames } from './format';
import { formatDate, formatNumber, t, useT } from './i18n';

describe('formatMessage', () => {
  it('fills parameters and leaves a missing one visible', () => {
    expect(formatMessage('Teach {name}…', { name: 'First line' }, 'en-GB')).toBe('Teach First line…');
    expect(formatMessage('Teach {name}…', {}, 'en-GB')).toBe('Teach {name}…');
    expect(formatMessage('No braces', undefined, 'en-GB')).toBe('No braces');
  });

  it('picks the plural branch of the locale, an exact branch first', () => {
    const en = 'Reject {n} {n, plural, one {proposal} other {proposals}}?';
    expect(formatMessage(en, { n: 1 }, 'en-GB')).toBe('Reject 1 proposal?');
    expect(formatMessage(en, { n: 3 }, 'en-GB')).toBe('Reject 3 proposals?');
    expect(formatMessage(en, { n: 0 }, 'en-GB')).toBe('Reject 0 proposals?');
    const fr = '{n, plural, one {# proposition} other {# propositions}}';
    expect(formatMessage(fr, { n: 0 }, 'fr-FR')).toBe('0 proposition');
    expect(formatMessage(fr, { n: 2 }, 'fr-FR')).toBe('2 propositions');
    expect(formatMessage('{n, plural, =0 {none} one {# item} other {# items}}', { n: 0 }, 'en-GB')).toBe('none');
    expect(formatMessage('{n, plural, one {{name} once} other {{name} # times}}', { n: 2, name: 'Ana' }, 'en-GB')).toBe('Ana 2 times');
  });

  it('lists the parameters a template uses', () => {
    expect(paramNames('Hello {name}, {n, plural, one {# {thing}} other {# things}}')).toEqual(['n', 'name', 'thing']);
    expect(paramNames('plain')).toEqual([]);
  });
});

describe('dictionaries', () => {
  const keys = Object.keys(en) as (keyof typeof en)[];

  it('have no empty English value and no key shared by two areas', () => {
    expect(keys.filter((k) => en[k].trim() === '')).toEqual([]);
    const counted = Object.values(areas as Record<string, object>).reduce((n, area) => n + Object.keys(area).length, 0);
    expect(counted).toBe(keys.length);
  });

  it('use the section sign nowhere', () => {
    for (const v of Object.values(dictionary)) expect(v).not.toContain('§');
  });
});

describe('t', () => {
  it('reads the English catalogue, in components too', () => {
    expect(t('common.cancel')).toBe('Cancel');
    const { result } = renderHook(() => useT()('common.cancel'));
    expect(result.current).toBe('Cancel');
  });

  it('formats numbers and dates in en-GB', () => {
    expect(formatNumber(1234.5)).toBe('1,234.5');
    expect(formatDate('2026-10-29T10:00:00Z')).toBe('29 Oct 2026');
  });
});

describe('the words of the catalogue', () => {
  it('never says super admin: the person is the platform operator', () => {
    const offending = Object.entries(dictionary).filter(([, text]) => /super[\s_-]*admin/i.test(text));
    expect(offending).toEqual([]);
  });
});
