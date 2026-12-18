/**
 * What the area Workspaces reads from the API: the workspaces, the ontologies of a workspace and
 * one ontology. Each answer is kept by its key and shared by the panel and the page that show it;
 * a page reads it again when it opens, and a creation or a decision invalidates what it changed.
 */
import { useEffect, useSyncExternalStore } from 'react';

import { api } from '../api/client';
import { ApiError, type Ontology, type Workspace } from '../api/types';

export type Load<T> = { status: 'loading' } | { status: 'ready'; value: T } | { status: 'error'; error: unknown };

interface Entry {
  state: Load<unknown>;
  fetch: () => Promise<unknown>;
  /** Counts the reads, so the answer of an older one is dropped. */
  generation: number;
}

const entries = new Map<string, Entry>();
const listeners = new Set<() => void>();
let version = 0;

function changed(): void {
  version++;
  for (const fn of listeners) fn();
}

function read(key: string): void {
  const entry = entries.get(key);
  if (!entry) return;
  const generation = ++entry.generation;
  entry.fetch().then(
    (value) => {
      if (entry.generation !== generation) return;
      entry.state = { status: 'ready', value };
      changed();
    },
    (error: unknown) => {
      if (entry.generation !== generation) return;
      entry.state = { status: 'error', error };
      changed();
    },
  );
}

/** Reads again every answer whose key starts with `prefix`; an empty prefix reads them all. */
export function invalidate(prefix = ''): void {
  for (const key of entries.keys()) if (key.startsWith(prefix)) read(key);
}

/** Forgets every answer, for a new session or organization. */
export function forgetAll(): void {
  entries.clear();
  changed();
}

/** The answer kept under `key`, read on first use and again each time a component asks with `fresh`. */
function useResource<T>(key: string | null, fetch: () => Promise<T>, fresh: boolean): Load<T> {
  useSyncExternalStore(
    (fn) => {
      listeners.add(fn);
      return () => listeners.delete(fn);
    },
    () => version,
  );
  if (key && !entries.has(key)) {
    entries.set(key, { state: { status: 'loading' }, fetch, generation: 0 });
    read(key);
  }
  useEffect(() => {
    if (key && fresh) read(key);
    // A page reads its data again when it opens, not on every render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  if (!key) return { status: 'loading' };
  return entries.get(key)?.state as Load<T>;
}

export function useWorkspaces(fresh = false): Load<Workspace[]> {
  return useResource('workspaces', () => api.listWorkspaces().then((p) => p.items), fresh);
}

export function useOntologies(workspaceId: string | null, fresh = false): Load<Ontology[]> {
  return useResource(workspaceId ? `ontologies:${workspaceId}` : null, () => api.listOntologies(workspaceId as string).then((p) => p.items), fresh);
}

export function useOntology(id: string | null, fresh = false): Load<Ontology> {
  return useResource(id ? `ontology:${id}` : null, () => api.getOntology(id as string), fresh);
}

/** The HTTP status of a refused read, or null for any other failure. */
export function refusedWith(load: Load<unknown>): number | null {
  return load.status === 'error' && load.error instanceof ApiError ? load.error.status : null;
}
