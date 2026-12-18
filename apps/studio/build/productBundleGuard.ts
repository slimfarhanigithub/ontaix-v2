import type { Plugin } from 'vite';

/**
 * Fails a product build of the Studio that carries the showcase (the demo brain) or, outside a
 * test-hook build, the in-browser mock API. It reads the modules Rollup put into every chunk, so
 * it checks what ships, not what the sources import.
 */

/** Folders, relative to `apps/studio`, whose modules a product build never contains. */
export const SHOWCASE_DIRS: readonly string[] = ['showcase/'];
/** Folders, relative to `apps/studio`, whose modules only a test-hook build contains. */
export const MOCK_DIRS: readonly string[] = ['src/api/mock/'];

export interface GuardOptions {
  /** The `apps/studio` folder, absolute. */
  root: string;
  /** True for a test-hook build, which carries the in-browser mock API. */
  allowMock: boolean;
}

const posix = (p: string): string => p.replace(/\\/g, '/');

/** The bundled module ids, relative to `root`, that the build must not contain. */
export function forbiddenModules(ids: Iterable<string>, { root, allowMock }: GuardOptions): string[] {
  const base = posix(root).replace(/\/?$/, '/').toLowerCase();
  const banned = allowMock ? SHOWCASE_DIRS : [...SHOWCASE_DIRS, ...MOCK_DIRS];
  const out: string[] = [];
  for (const id of ids) {
    const path = posix(id).replace(/^\0/, '').split('?')[0];
    if (!path.toLowerCase().startsWith(base)) continue;
    const rel = path.slice(base.length);
    if (banned.some((dir) => rel.startsWith(dir))) out.push(rel);
  }
  return out.sort();
}

export function productBundleGuard(options: GuardOptions): Plugin {
  return {
    name: 'ontaix-product-bundle-guard',
    apply: 'build',
    generateBundle(_output, bundle) {
      const ids = Object.values(bundle).flatMap((item) => (item.type === 'chunk' ? Object.keys(item.modules) : []));
      const found = forbiddenModules(ids, options);
      if (found.length) this.error(`The product build contains modules it must not ship:\n  ${found.join('\n  ')}`);
    },
  };
}
