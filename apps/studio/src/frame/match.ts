/**
 * Matching in the command menu: a result matches when every word typed starts one of its words,
 * case and accents ignored. The match also says which letters to draw in weight 600.
 */

/** Lower case, accents taken off; the length of each character is kept, so positions carry over. */
export function fold(text: string): string {
  return [...text].map((c) => c.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase() || c).join('');
}

/** The ranges `[start, end)` of `name` that the words of `query` match, or null when it does not match. */
export function matchRanges(name: string, query: string): [number, number][] | null {
  const typed = fold(query).split(/\s+/).filter(Boolean);
  if (!typed.length) return [];
  const folded = fold(name);
  const starts: number[] = [];
  for (let i = 0; i < folded.length; i++) if (/[\p{L}\p{N}]/u.test(folded[i]) && (i === 0 || !/[\p{L}\p{N}]/u.test(folded[i - 1]))) starts.push(i);
  const used = new Set<number>();
  const ranges: [number, number][] = [];
  for (const word of typed) {
    const at = starts.find((s) => !used.has(s) && folded.startsWith(word, s));
    if (at === undefined) return null;
    used.add(at);
    ranges.push([at, at + word.length]);
  }
  return ranges.sort((a, b) => a[0] - b[0]);
}
