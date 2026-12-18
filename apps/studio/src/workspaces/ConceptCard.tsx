/**
 * The card of a concept (US-021): after 300 ms of pointing at a concept on the canvas, the panel
 * the inspector shows for it, read only, in a card beside it on the side with more room. It
 * stays while the pointer is on the concept or on the card, and it never opens for the concept
 * the inspector shows.
 */
import { useEffect, useLayoutEffect, useRef, useState, useSyncExternalStore } from 'react';

import type { Node } from '../canvas/types';
import { useStore } from '../shell/dom';
import { ConceptPanel } from './ConceptPanel';

/** How long the pointer rests on a concept before its card opens. */
export const CARD_DELAY_MS = 300;
/** How long the card waits, once the pointer left the concept, for it to reach the card. */
const LEAVE_GRACE_MS = 150;
const CARD_WIDTH = 360;
const GAP = 28;
/** The space the card keeps from the edges of the canvas and from the proposal bar. */
const EDGE = 12;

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

export interface CardSpace {
  /** The canvas: its width and height. */
  W: number;
  H: number;
  /** The concept on the canvas. */
  x: number;
  y: number;
  /** Where the room for the card ends at the bottom: the top of the proposal bar, or the canvas's height. */
  floor: number;
  /** The card's natural height, as drawn. */
  height: number;
}

export interface CardPlace {
  left: number;
  top: number;
  width: number;
  maxHeight: number;
}

/**
 * Where the card goes: 360 px wide, or the canvas's width less its edges; at most 60% of the
 * canvas's height, above the proposal bar, and scrolling past that. Beside the concept on the side
 * with more room when the card fits there; else above or below it, whichever has more room. It
 * never covers its concept and keeps 12 px from every edge.
 */
export function placeCard({ W, H, x, y, floor, height }: CardSpace): CardPlace {
  const width = Math.min(CARD_WIDTH, W - 2 * EDGE);
  const bottom = Math.min(floor, H) - EDGE;
  let maxHeight = Math.max(0, Math.min(H * 0.6, bottom - EDGE));
  const roomRight = W - EDGE - (x + GAP);
  const roomLeft = x - GAP - EDGE;
  if (Math.max(roomRight, roomLeft) >= width) {
    const h = Math.min(height, maxHeight);
    const left = roomRight >= roomLeft ? x + GAP : x - GAP - width;
    const top = Math.max(EDGE, Math.min(y - 40, bottom - h));
    // A card that grows once drawn (its evidence arrives later) scrolls rather than reach the bar.
    return { left, top, width, maxHeight: Math.max(0, Math.min(maxHeight, bottom - top)) };
  }
  const left = Math.max(EDGE, Math.min(x - width / 2, W - EDGE - width));
  const roomBelow = bottom - (y + GAP);
  const roomAbove = y - GAP - EDGE;
  if (roomBelow >= roomAbove) {
    maxHeight = Math.max(0, Math.min(maxHeight, roomBelow));
    return { left, top: y + GAP, width, maxHeight };
  }
  maxHeight = Math.max(0, Math.min(maxHeight, roomAbove));
  const top = y - GAP - Math.min(height, maxHeight);
  return { left, top, width, maxHeight: Math.max(0, y - GAP - top) };
}

/** The top of the proposal bar in the picture, or null when the picture holds none. */
function barTop(card: HTMLElement | null): number | null {
  const picture = card?.closest('.editor-picture');
  const bar = picture?.querySelector('form.bar');
  if (!picture || !bar) return null;
  return bar.getBoundingClientRect().top - picture.getBoundingClientRect().top;
}

export function ConceptCard() {
  const st = useStore();
  const pointed = useShown();
  const ref = useRef<HTMLDivElement>(null);
  const [measured, setMeasured] = useState<{ height: number; floor: number | null } | null>(null);
  useEffect(() => resetCard, []);
  // Once drawn, the card is measured with the bar under it and placed again.
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return setMeasured(null);
    const next = { height: el.scrollHeight, floor: barTop(el) };
    setMeasured((m) => (m && m.height === next.height && m.floor === next.floor ? m : next));
  }, [pointed]);
  if (!pointed || pointed.node === st.ui.drawerNode || pointed.node.dying) return null;
  const v = st.renderer?.v;
  const W = v ? v.W : innerWidth;
  const H = v ? v.H : innerHeight;
  const place = placeCard({ W, H, x: pointed.x, y: pointed.y, floor: measured?.floor ?? H, height: measured?.height ?? H * 0.6 });
  return (
    <div
      ref={ref}
      className="concept-card"
      data-testid="concept-card"
      role="tooltip"
      aria-label={pointed.node.label}
      style={{ left: `${place.left}px`, top: `${place.top}px`, width: `${place.width}px`, maxHeight: `${Math.round(place.maxHeight)}px` }}
      onPointerEnter={() => {
        onCard = true;
        clearTimeout(closeTimer);
      }}
      onPointerLeave={() => {
        onCard = false;
        if (!candidate) close();
      }}
    >
      <ConceptPanel n={pointed.node} readOnly />
    </div>
  );
}
