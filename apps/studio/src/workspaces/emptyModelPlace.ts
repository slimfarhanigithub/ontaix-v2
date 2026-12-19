/**
 * Where the No concepts block of one empty ontology stands in the picture of the Model. The
 * renderer draws the name and the subtitle of an empty ontology at its centre, which is the
 * centre of the picture while it is the only ontology shown, and the block never covers them: it
 * keeps its place 96 px from the top when that leaves the centre clear, else it goes under the
 * name when there is room down to the proposal bar, else above the name.
 */

/** The place of the block from the top of the picture when the name stays clear of it. */
export const EMPTY_TOP = 96;
/** Half the height of the name and its subtitle around the centre, in pixels on screen. */
export const NAME_HALF = 24;
/** Room kept between the block, the name and the bar. */
const GAP = 8;

/**
 * The top of the block, in pixels from the top of a picture `h` high, for a block `b` high and a
 * proposal bar whose top edge is `barTop` from the top of the picture.
 */
export function emptyBlockTop(h: number, b: number, barTop: number): number {
  const centre = h / 2;
  if (EMPTY_TOP + b + GAP <= centre - NAME_HALF) return EMPTY_TOP;
  const under = centre + NAME_HALF + GAP;
  if (under + b <= barTop - GAP) return under;
  return Math.max(GAP, centre - NAME_HALF - GAP - b);
}
