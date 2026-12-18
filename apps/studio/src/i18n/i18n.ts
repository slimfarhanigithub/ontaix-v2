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

/** `25 Nov 2026, 15:24`, in the person's time zone. */
export function formatDateTime(date: Date | string): string {
  return toDate(date).toLocaleString(LOCALE, { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
}

/** `1–17 Dec 2026`; across months or years, each end is written in full as far as it differs. */
export function formatPeriod(from: Date | string, to: Date | string): string {
  const a = toDate(from),
    b = toDate(to);
  const end = b.toLocaleDateString(LOCALE, { day: 'numeric', month: 'short', year: 'numeric' });
  if (a.getFullYear() !== b.getFullYear()) return `${a.toLocaleDateString(LOCALE, { day: 'numeric', month: 'short', year: 'numeric' })}–${end}`;
  if (a.getMonth() !== b.getMonth()) return `${a.toLocaleDateString(LOCALE, { day: 'numeric', month: 'short' })}–${end}`;
  return `${a.getDate()}–${end}`;
}

/** An amount in euro, `€38.60`. */
export function formatAmount(eur: number): string {
  return eur.toLocaleString(LOCALE, { style: 'currency', currency: 'EUR' });
}
