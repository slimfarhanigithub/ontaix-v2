/**
 * The showcase's own labels, in the portal language with English as the fallback, formatted as
 * the Studio's `t` formats its own. They live outside the Studio's message catalogue so the
 * product build carries none of them.
 */
import { formatMessage, type Params } from '../../src/i18n/format';
import { languageStore, useLanguage, type Language } from '../../src/i18n/language';
import { de } from './de';
import { en } from './en';
import { fr } from './fr';

export type ShowcaseKey = keyof typeof en;

const dictionaries: Record<Language, Record<ShowcaseKey, string>> = { en, fr, de };

export function showcaseT(key: ShowcaseKey, params?: Params): string {
  return formatMessage(dictionaries[languageStore.language][key] ?? en[key], params, languageStore.locale);
}

/** `showcaseT`, with the calling component re-rendered whenever the portal language changes. */
export function useShowcaseT(): typeof showcaseT {
  useLanguage();
  return showcaseT;
}
