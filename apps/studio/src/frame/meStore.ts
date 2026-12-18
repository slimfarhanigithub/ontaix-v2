/**
 * The signed-in person as `GET /v2/me` answers: who they are, their roles and the areas of the
 * rail they open. Read once per session, when the first page of the frame opens; a new session
 * reads it again. The Studio never computes an area from a role name.
 */
import { useSyncExternalStore } from 'react';

import { api } from '../api/client';
import type { Me } from '../api/types';

export type MeState = { status: 'idle' } | { status: 'loading' } | { status: 'ready'; me: Me } | { status: 'error' };

type Listener = () => void;

class MeStore {
  state: MeState = { status: 'idle' };
  private listeners = new Set<Listener>();
  private generation = 0;

  subscribe = (fn: Listener): (() => void) => {
    this.listeners.add(fn);
    return () => {
      this.listeners.delete(fn);
    };
  };

  getState = (): MeState => this.state;

  /** Reads the person unless it is read or being read; `again` reads it after a failure too. */
  load(again = false): void {
    if (this.state.status === 'loading' || this.state.status === 'ready') return;
    if (this.state.status === 'error' && !again) return;
    const generation = this.generation;
    this.set({ status: 'loading' });
    api.getMe().then(
      (me) => {
        if (generation === this.generation) this.set({ status: 'ready', me });
      },
      (err: unknown) => {
        if (generation !== this.generation) return;
        console.error('the person could not be read', err);
        this.set({ status: 'error' });
      },
    );
  }

  /** A new session: what was read belongs to the previous one, and an answer still in flight lands nowhere. */
  reset(): void {
    this.generation++;
    this.set({ status: 'idle' });
  }

  private set(state: MeState): void {
    this.state = state;
    for (const fn of this.listeners) fn();
  }
}

export const meStore = new MeStore();

export function useMe(): MeState {
  return useSyncExternalStore(meStore.subscribe, meStore.getState, meStore.getState);
}
