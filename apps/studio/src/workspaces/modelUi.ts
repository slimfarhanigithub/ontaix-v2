/**
 * The state of the Model page that outlives a render: the inspector's open tab, and the popover of
 * the toolbar that is open. Keys and toasts reach them from outside the components.
 */
import { useSyncExternalStore } from 'react';

export type ModelTab = 'details' | 'changes';
export type ToolbarPopover = 'domains' | 'zoom' | 'legend';

interface ModelUi {
  tab: ModelTab;
  popover: ToolbarPopover | null;
}

let ui: ModelUi = { tab: 'details', popover: null };
const listeners = new Set<() => void>();

function set(patch: Partial<ModelUi>): void {
  ui = { ...ui, ...patch };
  for (const fn of listeners) fn();
}

export function openTab(tab: ModelTab): void {
  if (ui.tab !== tab) set({ tab });
}

/** Opens a popover of the toolbar, or closes it when it is the one open. */
export function togglePopover(p: ToolbarPopover): void {
  set({ popover: ui.popover === p ? null : p });
}

/** Closes the open popover; true when one was open. */
export function closePopover(): boolean {
  if (!ui.popover) return false;
  set({ popover: null });
  return true;
}

export function useModelUi(): ModelUi {
  return useSyncExternalStore(
    (fn) => {
      listeners.add(fn);
      return () => listeners.delete(fn);
    },
    () => ui,
  );
}
