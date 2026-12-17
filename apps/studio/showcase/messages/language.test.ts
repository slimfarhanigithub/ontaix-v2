import { applyLanguage, LANGUAGE_KEY, languageStore, readStoredLanguage, resolveLanguage, startLanguage, writeStoredLanguage } from './language';

afterEach(() => {
  applyLanguage('en');
  localStorage.clear();
});

describe('showcase language resolution', () => {
  it('takes the given language, then the browser, then English', () => {
    expect(resolveLanguage('de', 'fr-FR')).toBe('de');
    expect(resolveLanguage(null, 'fr-CA')).toBe('fr');
    expect(resolveLanguage(undefined, 'de')).toBe('de');
    expect(resolveLanguage(null, 'es-ES')).toBe('en');
    expect(resolveLanguage(null, null)).toBe('en');
  });

  it('remembers the last language in localStorage and survives a failing storage', () => {
    expect(readStoredLanguage()).toBeNull();
    writeStoredLanguage('fr');
    expect(localStorage.getItem(LANGUAGE_KEY)).toBe('fr');
    expect(readStoredLanguage()).toBe('fr');
    localStorage.setItem(LANGUAGE_KEY, 'xx');
    expect(readStoredLanguage()).toBeNull();
    const spy = vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('blocked');
    });
    expect(() => applyLanguage('de')).not.toThrow();
    expect(languageStore.language).toBe('de');
    spy.mockRestore();
  });

  it('sets html lang at start and on every change', () => {
    startLanguage();
    expect(document.documentElement.lang).toBe('en');
    applyLanguage('fr');
    expect(document.documentElement.lang).toBe('fr');
  });
});
