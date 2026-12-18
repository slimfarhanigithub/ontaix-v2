/**
 * Export CSV of a list, built in the browser from the rows the list holds: the headers of its
 * columns, then one line per row, lines ended by CRLF.
 */

/** One CSV field: quoted when it holds a comma, a quote or a line break. */
export const csvField = (v: string): string => (/[",\n\r]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v);

/** The CSV text of these headers and these rows of values. */
export function csvText(headers: string[], rows: string[][]): string {
  return [headers, ...rows].map((line) => line.map(csvField).join(',')).join('\r\n') + '\r\n';
}

/** Hands the text to the browser as a CSV file of this name. */
export function downloadCsv(name: string, text: string): void {
  const url = URL.createObjectURL(new Blob([text], { type: 'text/csv;charset=utf-8' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  a.click();
  URL.revokeObjectURL(url);
}
