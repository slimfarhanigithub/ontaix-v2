import { EMPTY_TOP, NAME_HALF, emptyBlockTop } from './emptyModelPlace';

/** The box the name and subtitle of an empty ontology take at the centre of a picture `h` high. */
const nameBox = (h: number): [number, number] => [h / 2 - NAME_HALF, h / 2 + NAME_HALF];
const clear = (top: number, b: number, [n0, n1]: [number, number]) => top + b <= n0 || top >= n1;

describe('the No concepts block of one empty ontology', () => {
  // proves: decision 102
  it('keeps its place 96 px from the top when the name at the centre stays clear', () => {
    expect(emptyBlockTop(745, 150, 650)).toBe(EMPTY_TOP);
    expect(clear(EMPTY_TOP, 150, nameBox(745))).toBe(true);
  });

  // The picture of the Model on a phone, 390 and 360 px wide: the block is about 200 px high.
  for (const [h, barTop] of [
    [597, 487],
    [533, 423],
  ])
    it(`never covers the name at the centre of a picture ${h} px high`, () => {
      const b = 200;
      const top = emptyBlockTop(h, b, barTop);
      expect(clear(top, b, nameBox(h))).toBe(true);
      expect(top).toBeGreaterThanOrEqual(0);
      expect(top + b).toBeLessThanOrEqual(barTop);
    });

  it('goes under the name when there is room down to the bar, else above it', () => {
    const below = emptyBlockTop(900, 340, 860);
    expect(below).toBeGreaterThanOrEqual(450 + NAME_HALF);
    const above = emptyBlockTop(533, 200, 423);
    expect(above + 200).toBeLessThanOrEqual(533 / 2 - NAME_HALF);
  });
});
