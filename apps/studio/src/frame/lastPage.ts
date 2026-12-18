/**
 * The last page a person opened in each area, so that the rail opens an area where they left it.
 * Kept in this browser, per person.
 */
const KEY = 'ontaix.rail.lastPage';

type Pages = Record<string, Record<string, string>>;

function read(): Pages {
  try {
    const v: unknown = JSON.parse(localStorage.getItem(KEY) || '{}');
    return v && typeof v === 'object' ? (v as Pages) : {};
  } catch {
    return {};
  }
}

export function lastPage(person: string, area: string): string | null {
  return read()[person]?.[area] ?? null;
}

export function rememberPage(person: string, area: string, path: string): void {
  const pages = read();
  pages[person] = { ...pages[person], [area]: path };
  try {
    localStorage.setItem(KEY, JSON.stringify(pages));
  } catch {
    // Storage may be unavailable; the rail then opens each area on its first page.
  }
}
