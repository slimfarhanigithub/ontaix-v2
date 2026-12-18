/**
 * The v1 Studio of the showcase build: the canvas and the shell around it, full screen, in the
 * element order of reference/ontaix-studio-reference.html lines 185-233. The product shows the
 * canvas on the Model of an ontology instead (workspaces/ModelPage). While `active` is false it is
 * hidden and out of reach of the keyboard and the pointer, and draws no dialog, toast or command
 * menu.
 */
import { useEffect, type ReactNode } from 'react';

import { PlatformAccessBanner } from '../auth/PlatformAccessBanner';
import { CommandMenu } from '../frame/CommandMenu';
import { meStore } from '../frame/meStore';
import { store } from '../store/store';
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
export function Studio({ tool, active }: { tool?: ReactNode; active: boolean }) {
  useKeyboard(active);
  useTableCellLabels();
  useEffect(() => {
    void store.load();
    meStore.load();
  }, []);
  return (
    <div className="studio-root" data-active={active} inert={!active}>
      <CanvasView />
      <Header />
      <PlatformAccessBanner />
      {active ? <Toasts /> : null}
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
      {active ? <Dialog /> : null}
      {active ? <CommandMenu /> : null}
    </div>
  );
}
