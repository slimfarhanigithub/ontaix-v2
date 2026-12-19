/**
 * The one inspector, docked at the right of the work area. A page puts what is selected in it
 * by rendering `<Inspector>`; while no page renders one, the inspector is absent. It folds with its button
 * and with the key P, and its width, from 320 to 520 px, moves with its handle or the arrow keys
 * on the handle. Both are kept for the person in this browser. Below 1280 px it opens as a sheet
 * over the work area, closed by its × or Escape: there it starts closed, and a page opens it with
 * what the person selects (`useOpenInspector`).
 */
import { createContext, useContext, useEffect, useRef, useState, useSyncExternalStore, type ReactNode } from 'react';
import { createPortal } from 'react-dom';

import { t } from '../i18n/i18n';
import { trapTab, useFocusReturn } from '../shell/Dialog';
import { isEditable } from '../shell/useKeyboard';
import { store } from '../store/store';
import { commandMenu } from './CommandMenu';
import { usePhoneLayout } from './usePhoneLayout';

export const INSPECTOR_WIDTH_KEY = 'ontaix.inspector.width';
export const INSPECTOR_FOLDED_KEY = 'ontaix.inspector.folded';
export const INSPECTOR_MIN = 320;
export const INSPECTOR_MAX = 520;
const INSPECTOR_DEFAULT = 376;
const STEP = 16;

interface Slot {
  /** The element the inspector's content is drawn into, once the inspector is open. */
  target: HTMLElement | null;
  /** Counts a page's inspector in while it is shown, and out when it leaves. */
  claim: () => () => void;
  /** Unfolds the inspector, for a page that has just shown a selection in it. */
  open: () => void;
}

const InspectorContext = createContext<Slot>({ target: null, claim: () => () => undefined, open: () => undefined });

/** Unfolds the inspector; a page calls it when the person selects something, so a closed sheet opens with it. */
export function useOpenInspector(): () => void {
  return useContext(InspectorContext).open;
}

/** Below 1280 px the inspector is a sheet over the work area, which starts closed. */
const narrow = () => typeof matchMedia === 'function' && matchMedia('(max-width: 1279px)').matches;

/** What the page shows in the inspector, for as long as the page renders it. */
export function Inspector({ children }: { children: ReactNode }) {
  const { target, claim } = useContext(InspectorContext);
  useEffect(() => claim(), [claim]);
  return target ? createPortal(children, target) : null;
}

const clamp = (w: number) => Math.min(INSPECTOR_MAX, Math.max(INSPECTOR_MIN, w));

function storedWidth(): number {
  const n = Number(localStorage.getItem(INSPECTOR_WIDTH_KEY));
  return Number.isFinite(n) && n > 0 ? clamp(n) : INSPECTOR_DEFAULT;
}

function store_(key: string, value: string): void {
  try {
    localStorage.setItem(key, value);
  } catch {
    // Storage may be unavailable; the choice holds for this page.
  }
}

/** Holds what the pages put in the inspector, and draws the inspector beside `children`. */
export function InspectorHost({ children }: { children: ReactNode }) {
  const [claims, setClaims] = useState(0);
  const [target, setTarget] = useState<HTMLElement | null>(null);
  const [claim] = useState(() => () => {
    setClaims((n) => n + 1);
    return () => setClaims((n) => n - 1);
  });
  const [folded, setFolded] = useState(() => narrow() || localStorage.getItem(INSPECTOR_FOLDED_KEY) === '1');
  const [width, setWidth] = useState(storedWidth);
  const drag = useRef<number | null>(null);
  const fold = (next: boolean) => {
    setFolded(next);
    // The sheet of a narrow screen opens and closes with the selection; only the docked inspector keeps the choice.
    if (!narrow()) store_(INSPECTOR_FOLDED_KEY, next ? '1' : '0');
  };
  const [open] = useState(() => () => setFolded(false));
  const resize = (next: number) => {
    const w = clamp(next);
    setWidth(w);
    store_(INSPECTOR_WIDTH_KEY, String(w));
  };
  const present = claims > 0;
  const phone = usePhoneLayout();
  const fullScreen = present && !folded && phone;
  const inspector = useRef<HTMLElement>(null);
  const close = useRef<HTMLButtonElement>(null);
  const unfold = useRef<HTMLButtonElement>(null);
  const commandOpen = useSyncExternalStore(commandMenu.subscribe, commandMenu.get, commandMenu.get);
  const covered = commandOpen || store.ui.dialogs.length > 0;
  useFocusReturn(fullScreen, inspector, unfold);
  useEffect(() => {
    if (!fullScreen || covered) return;
    if (!inspector.current?.contains(document.activeElement)) close.current?.focus({ preventScroll: true });
    // The inspector body is a portal. Handle its keys after nested controls and before the
    // window shortcuts, so Escape closes just the sheet and keeps the model selection.
    const onSheetKey = (e: KeyboardEvent) => {
      const root = inspector.current;
      if (!root || e.defaultPrevented || store.ui.dialogs.length || commandMenu.get()) return;
      // Removing an in-place form can leave focus on the document until the next keystroke.
      if (e.target !== document.body && !root.contains(e.target as Node)) return;
      if (e.key === 'Escape') {
        e.preventDefault();
        e.stopPropagation();
        setFolded(true);
      } else if (trapTab(e, root)) e.stopPropagation();
    };
    document.addEventListener('keydown', onSheetKey);
    return () => document.removeEventListener('keydown', onSheetKey);
  }, [fullScreen, covered]);
  useEffect(() => {
    if (!present) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.altKey || e.metaKey || isEditable(e.target) || store.ui.dialogs.length || commandMenu.get()) return;
      if (e.key === 'p' || e.key === 'P') fold(!folded);
      else if (e.key === 'Escape' && !folded && narrow()) fold(true);
    };
    addEventListener('keydown', onKey);
    return () => removeEventListener('keydown', onKey);
  }, [present, folded]);
  return (
    <InspectorContext.Provider value={{ target: present && !folded ? target : null, claim, open }}>
      {children}
      {present ? (
        folded ? (
          <div className="inspector-folded">
            <button ref={unfold} className="fold-btn" aria-label={t('shell.inspector.unfold')} title={t('shell.inspector.unfold')} onClick={() => fold(false)}>
              ‹
            </button>
          </div>
        ) : (
          <aside ref={inspector} className="inspector" aria-label={t('shell.inspector.label')} data-testid="shell-inspector" style={{ width: `${width}px` }}>
            <div
              className="inspector-resize"
              role="separator"
              tabIndex={phone ? -1 : 0}
              aria-orientation="vertical"
              aria-label={t('shell.inspector.resize')}
              aria-valuemin={INSPECTOR_MIN}
              aria-valuemax={INSPECTOR_MAX}
              aria-valuenow={width}
              onKeyDown={(e) => {
                if (e.key === 'ArrowLeft') resize(width + STEP);
                else if (e.key === 'ArrowRight') resize(width - STEP);
                else return;
                e.preventDefault();
              }}
              onPointerDown={(e) => {
                drag.current = e.clientX + width;
                e.currentTarget.setPointerCapture?.(e.pointerId);
              }}
              onPointerMove={(e) => {
                if (drag.current !== null) resize(drag.current - e.clientX);
              }}
              onPointerUp={() => {
                drag.current = null;
              }}
            ></div>
            <button hidden={phone} className="fold-btn" aria-label={t('shell.inspector.fold')} title={t('shell.inspector.fold')} onClick={() => fold(true)}>
              ›
            </button>
            <button ref={close} className="inspector-close" aria-label={t('shell.inspector.close')} onClick={() => fold(true)}>
              ×
            </button>
            <div className="inspector-body" ref={setTarget}></div>
          </aside>
        )
      ) : null}
    </InspectorContext.Provider>
  );
}
