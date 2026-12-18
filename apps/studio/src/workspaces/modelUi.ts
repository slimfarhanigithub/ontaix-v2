/**
 * The state of the Model page that outlives a render: the inspector's open tab, the popover of
 * the toolbar that is open, and the sections of the concept panel the person folded. Keys and
 * toasts reach them from outside the components. The folded sections are remembered in the
 * browser, so the panel opens the way the person left it.
 */
import { useSyncExternalStore } from 'react';

export type ModelTab = 'details' | 'changes';
export type ToolbarPopover = 'ontologies' | 'domains' | 'zoom' | 'legend';
/** The sections of the panel of a concept that fold. */
export type ConceptSection = 'properties' | 'relationships' | 'evidence';

/** The localStorage key of the folded sections of the panel of a concept. */
export const FOLDED_KEY = 'ontaix.model.folded';

interface ModelUi {
  tab: ModelTab;
  popover: ToolbarPopover | null;
  folded: ReadonlySet<ConceptSection>;
}

let ui: ModelUi = { tab: 'details', popover: null, folded: readFolded() };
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

/** Folds a section of the panel of a concept, or opens it when it is folded. */
export function toggleSection(section: ConceptSection): void {
  const folded = new Set(ui.folded);
  if (folded.has(section)) folded.delete(section);
  else folded.add(section);
  set({ folded });
  try {
    localStorage.setItem(FOLDED_KEY, JSON.stringify([...folded]));
  } catch {
    // Nothing is remembered; the choice lasts for the session.
  }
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

function readFolded(): ReadonlySet<ConceptSection> {
  try {
    const raw: unknown = JSON.parse(localStorage.getItem(FOLDED_KEY) ?? '[]');
    return new Set(Array.isArray(raw) ? raw.filter((x): x is ConceptSection => x === 'properties' || x === 'relationships' || x === 'evidence') : []);
  } catch {
    return new Set();
  }
}
