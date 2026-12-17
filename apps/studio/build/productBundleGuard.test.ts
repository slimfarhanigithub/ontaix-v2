import { describe, expect, it } from 'vitest';

import { forbiddenModules } from './productBundleGuard';

const root = 'C:\\work\\apps\\studio';
const at = (rel: string): string => `C:/work/apps/studio/${rel}`;

describe('the product bundle guard', () => {
  it('passes a bundle of Studio modules and dependencies', () => {
    const ids = [at('src/main.tsx'), at('src/canvas/overlay.ts'), at('src/api/client.ts'), 'C:/work/node_modules/react/index.js', '\0vite/preload-helper.js'];
    expect(forbiddenModules(ids, { root, allowMock: false })).toEqual([]);
  });

  // proves: US-001/C7 [part]
  it('names every showcase module in a bundle', () => {
    const ids = [at('src/main.tsx'), at('showcase/brain/brainDemo.ts'), at('showcase/messages/en.ts?used')];
    expect(forbiddenModules(ids, { root, allowMock: true })).toEqual(['showcase/brain/brainDemo.ts', 'showcase/messages/en.ts']);
  });

  it('names the mock API unless the build carries the test hooks', () => {
    const ids = [at('src/api/mock/server.ts'), at('src/api/real.ts')];
    expect(forbiddenModules(ids, { root, allowMock: false })).toEqual(['src/api/mock/server.ts']);
    expect(forbiddenModules(ids, { root, allowMock: true })).toEqual([]);
  });

  it('matches the root whatever its slashes and drive-letter case', () => {
    expect(forbiddenModules(['c:/work/apps/studio/showcase/main.tsx'], { root: 'C:/work/apps/studio/', allowMock: false })).toEqual(['showcase/main.tsx']);
  });
});
