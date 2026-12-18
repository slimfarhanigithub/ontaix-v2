/**
 * The card of a concept (US-021): after 300 ms of pointing at a concept on the canvas, what the
 * inspector would say about it, read only, in a card beside it on the side with more room. It
 * stays while the pointer is on the concept or on the card, and it never opens for the concept
 * the inspector shows.
 */
import { useEffect, useRef, useSyncExternalStore } from 'react';

import type { Node } from '../canvas/types';
import { ConceptCardBody } from '../shell/Drawer';
import { useStore } from '../shell/dom';

/** How long the pointer rests on a concept before its card opens. */
export const CARD_DELAY_MS = 300;
/** How long the card waits, once the pointer left the concept, for it to reach the card. */
const LEAVE_GRACE_MS = 150;
const CARD_WIDTH = 360;
const GAP = 28;

interface Pointed {
  node: Node;
  x: number;
  y: number;
}

let shown: Pointed | null = null;
let onCard = false;
let openTimer = 0;
let closeTimer = 0;
let candidate: Node | null = null;
const listeners = new Set<() => void>();

const notify = () => {
  for (const fn of listeners) fn();
};

function close(): void {
  if (!shown) return;
  shown = null;
  notify();
}

/** The canvas reports where the pointer rests: on a concept, or on nothing (null). */
export function pointAt(n: Node | null, x: number, y: number): void {
  const concept = n && n.kind === 'concept' ? n : null;
  if (concept === candidate && concept) return;
  candidate = concept;
  clearTimeout(openTimer);
  if (!concept) {
    clearTimeout(closeTimer);
    closeTimer = window.setTimeout(() => {
      if (!onCard) close();
    }, LEAVE_GRACE_MS);
    return;
  }
  clearTimeout(closeTimer);
  if (shown && shown.node !== concept) close();
  openTimer = window.setTimeout(() => {
    shown = { node: concept, x, y };
    notify();
  }, CARD_DELAY_MS);
}

/** Closes the card at once, when the canvas leaves the page. */
export function resetCard(): void {
  clearTimeout(openTimer);
  clearTimeout(closeTimer);
  candidate = null;
  onCard = false;
  close();
}

function useShown(): Pointed | null {
  return useSyncExternalStore(
    (fn) => {
      listeners.add(fn);
      return () => listeners.delete(fn);
    },
    () => shown,
  );
}

export function ConceptCard() {
  const st = useStore();
  const pointed = useShown();
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => resetCard, []);
  if (!pointed || pointed.node === st.ui.drawerNode || pointed.node.dying) return null;
  const v = st.renderer?.v;
  const W = v ? v.W : innerWidth;
  const H = v ? v.H : innerHeight;
  // The side with more room, never over the concept; the card keeps 12 px from the edges.
  const right = pointed.x < W / 2;
  const left = right ? Math.min(pointed.x + GAP, W - CARD_WIDTH - 12) : Math.max(12, pointed.x - GAP - CARD_WIDTH);
  const top = Math.max(12, Math.min(pointed.y - 40, H * 0.4 - 12));
  return (
    <div
      ref={ref}
      className="drawer on concept-card"
      data-testid="concept-card"
      role="tooltip"
      aria-label={pointed.node.label}
      style={{ left: `${left}px`, top: `${top}px`, width: `${CARD_WIDTH}px`, maxHeight: `${Math.round(H * 0.6)}px` }}
      onPointerEnter={() => {
        onCard = true;
        clearTimeout(closeTimer);
      }}
      onPointerLeave={() => {
        onCard = false;
        if (!candidate) close();
      }}
    >
      <ConceptCardBody n={pointed.node} />
    </div>
  );
}
