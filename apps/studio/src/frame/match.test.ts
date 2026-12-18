import { fold, matchRanges } from './match';

describe('command menu matching', () => {
  it('matches the start of words, case and accents ignored, and names the letters matched', () => {
    expect(matchRanges('Audit log', 'log')).toEqual([[6, 9]]);
    expect(matchRanges('Audit log', 'AU')).toEqual([[0, 2]]);
    expect(matchRanges('Audit log', 'udit')).toBeNull();
    expect(matchRanges('Domain products', 'prod dom')).toEqual([
      [0, 3],
      [7, 11],
    ]);
    expect(matchRanges('Évaluation', 'eval')).toEqual([[0, 4]]);
    expect(matchRanges('Cost', '')).toEqual([]);
    expect(fold('Éa')).toBe('ea');
  });
});
