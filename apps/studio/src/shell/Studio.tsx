/**
 * The v1 Studio: the canvas and the shell around it, in the element order of
 * reference/ontaix-studio-reference.html lines 185-233. It is the page of the address `/`.
 */
import { useEffect, type ReactNode } from 'react';

import { PlatformAccessBanner } from '../auth/PlatformAccessBanner';
import { store } from '../store/store';
import { AdminOverlay } from './AdminOverlay';
import { NewBox, LinkBox } from './Boxes';
import { CanvasView } from './CanvasView';
import { Dialog } from './Dialog';
import { DockRight } from './DockRight';
import { DomainsCard } from './DomainsCard';
import { Drawer } from './Drawer';
import { Header } from './Header';
import { Hint } from './Hint';
import { Legend } from './Legend';
import { Panel } from './Panel';
import { SelectionBar } from './SelectionBar';
import { TeachBar } from './TeachBar';
import { Tools } from './Tools';
import { Toasts } from './Toasts';
import { useTableCellLabels } from './tableCellLabels';
import { useKeyboard } from './useKeyboard';

/** `tool` is placed at the end of the tool row. */
export function Studio({ tool }: { tool?: ReactNode }) {
  useKeyboard();
  useTableCellLabels();
  useEffect(() => {
    void store.load();
  }, []);
  return (
    <>
      <CanvasView />
      <Header />
      <PlatformAccessBanner />
      <Toasts />
      <AdminOverlay />
      <Tools extra={tool} />
      <SelectionBar />
      <TeachBar />
      <Panel />
      <Drawer />
      <NewBox />
      <LinkBox />
      <DomainsCard />
      <DockRight>
        <Legend />
        <Hint />
      </DockRight>
      <Dialog />
    </>
  );
}
