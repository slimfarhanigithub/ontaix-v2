/**
 * The right-hand dock (`.dock-r`): the legend toggle, the legend and the shortcuts. Like the
 * left-hand dock it steps aside while a scene overlay shows, so the canvas is the overlay's alone,
 * and comes back once it stops.
 */
import type { ReactNode } from 'react';

import { overlayShowing } from '../canvas/overlay';
import { useStore } from './dom';

export function DockRight({ children }: { children: ReactNode }) {
  const st = useStore();
  return <div className={`dock-r${overlayShowing(st.s) ? ' away' : ''}`}>{children}</div>;
}
