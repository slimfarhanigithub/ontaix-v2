/**
 * `t(key, params)`: the Studio's English label for `key`, parameters filled in. The Studio is in
 * English only; dates and numbers format through `Intl` in `en-GB`.
 */
import { dictionary, type MessageKey } from './dictionary';
import { formatMessage, type Params } from './format';

export type { MessageKey } from './dictionary';
export type { Params } from './format';

/** The locale every date, time and number of the Studio is formatted in. */
export const LOCALE = 'en-GB';

export function t(key: MessageKey, params?: Params): string {
  return formatMessage(dictionary[key] ?? key, params, LOCALE);
}

/** `t`, for components: the catalogue does not change while the page runs. */
export function useT(): typeof t {
  return t;
}

/** A number with English grouping and decimal marks, `1,234.5`. */
export function formatNumber(n: number, options?: Intl.NumberFormatOptions): string {
  return n.toLocaleString(LOCALE, options);
}

/** `29 Oct 2026`. */
export function formatDate(date: Date | string, options: Intl.DateTimeFormatOptions = { day: '2-digit', month: 'short', year: 'numeric' }): string {
  return toDate(date).toLocaleDateString(LOCALE, options);
}

/** `14:05:09`. */
export function formatTime(date: Date | string, options?: Intl.DateTimeFormatOptions): string {
  return toDate(date).toLocaleTimeString(LOCALE, options);
}

const toDate = (d: Date | string): Date => (d instanceof Date ? d : new Date(d));
