/**
 * The toolbar of the canvas, 44 px at the top of the picture, never floating. Left to right:
 * Ontologies, a menu of the ontologies drawn with the open one; Domains (D), a menu of the domain
 * products, each checked when drawn, a click on a name focusing it; while cells are selected, their count with Delete selected and Clear selection; Arrange (A);
 * then at the right the zoom as a percentage, a menu with Zoom in, Zoom out, Actual size, Fit and
 * Full screen (F); and Legend (L), a popover of the lines of the canvas.
 */
import { useEffect, useRef, useState, type ReactNode } from 'react';

import { bulkDeleteSelection } from '../admin/actions';
import { formatNumber, t, type MessageKey } from '../i18n/i18n';
import { BusyButton } from '../shell/busy';
import { FIT_MIN } from '../canvas/physics';
import type { Company } from '../canvas/types';
import { useStore } from '../shell/dom';
import { LegendCard } from '../shell/Legend';
import { store } from '../store/store';
import { toggleFullScreen } from './fullScreen';
import { closePopover, togglePopover, useModelUi, type ToolbarPopover } from './modelUi';
import { DomainsMenu, OntologiesMenu, shownDomains, shownOntologies } from './toolbarMenus';

const ZOOM_MIN = FIT_MIN;
const ZOOM_MAX = 2.4;
const ZOOM_STEP = 1.25;

/** Sets the camera's target zoom; the canvas eases toward it as a wheel turn does. */
function zoomTo(scale: number): void {
  const s = store.s;
  s.userZoomed = true;
  s.cam.ts = Math.max(ZOOM_MIN, Math.min(ZOOM_MAX, scale));
  store.bump();
}

/** Fit: the canvas frames the whole model again, as it does until the person zooms. */
function fit(): void {
  store.s.userZoomed = false;
  store.bump();
}

/** The camera's target zoom, read again a few times a second, since the canvas moves it on its own. */
function useZoom(): number {
  const [zoom, setZoom] = useState(() => store.s.cam.ts);
  useEffect(() => {
    const id = window.setInterval(() => {
      if (Number.isFinite(store.s.cam.ts)) setZoom(store.s.cam.ts);
    }, 250);
    return () => clearInterval(id);
  }, []);
  return zoom;
}

export function ModelToolbar({ open }: { open: Company | null }) {
  const st = useStore();
  const { popover } = useModelUi();
  const zoom = useZoom();
  const s = st.s;
  const domains = shownDomains();
  const hidden = domains.filter((d) => d.hidden).length;
  const total = domains.length;
  const domainsValue = s.focusDomain ? s.focusDomain.name : hidden ? t('model.toolbar.domainsSome', { count: total - hidden, total }) : t('model.toolbar.domainsAll');
  const selected = s.selected.size;
  return (
    <div className="editor-toolbar" role="toolbar" aria-label={t('editor.toolbar.label')}>
      <Popover
        id="ontologies"
        label="model.toolbar.ontologies"
        value={t('model.toolbar.ontologiesShown', { count: shownOntologies(s.companies).length })}
        open={popover === 'ontologies'}
        menu
      >
        <OntologiesMenu open={open} />
      </Popover>
      <Popover id="domains" label="model.toolbar.domains" value={domainsValue} open={popover === 'domains'} shortcut="D" menu>
        <DomainsMenu />
      </Popover>
      {selected ? (
        <div className="tb-group" id="selBar" data-testid="toolbar-selection" role="group" aria-label={t('model.toolbar.selected', { count: selected })}>
          <span className="tb-text">{t('model.toolbar.selected', { count: selected })}</span>
          <BusyButton type="button" className="tb-pill" id="selDelete" onClick={() => bulkDeleteSelection()}>
            {t('model.toolbar.deleteSelected')}
          </BusyButton>
          <button type="button" className="tb-pill" id="selClear" onClick={() => st.clearSelection()}>
            {t('model.toolbar.clearSelection')}
          </button>
        </div>
      ) : null}
      <button type="button" className="tb-pill" id="arrange" data-testid="toolbar-arrange" title={st.arrangeTitle()} aria-keyshortcuts="A" onClick={() => st.arrange()}>
        {t('model.toolbar.arrange')}
      </button>
      <span className="tb-spacer"></span>
      <Popover id="zoom" label="editor.zoom.label" value={`${formatNumber(Math.round(zoom * 100))}%`} open={popover === 'zoom'} labelHidden menu>
        <ZoomItem label="editor.zoom.in" act={() => zoomTo(store.s.cam.ts * ZOOM_STEP)} />
        <ZoomItem label="editor.zoom.out" act={() => zoomTo(store.s.cam.ts / ZOOM_STEP)} />
        <ZoomItem label="editor.zoom.reset" act={() => zoomTo(1)} />
        <ZoomItem label="editor.zoom.fit" act={fit} />
        <ZoomItem label="editor.zoom.fullScreen" shortcut="F" act={toggleFullScreen} />
      </Popover>
      <Popover id="legend" label="model.toolbar.legend" open={popover === 'legend'} shortcut="L" align="end">
        <LegendCard />
      </Popover>
    </div>
  );
}

interface PopoverProps {
  id: ToolbarPopover;
  label: MessageKey;
  value?: string;
  open: boolean;
  shortcut?: string;
  /** The pill shows its value alone; the label stays its accessible name. */
  labelHidden?: boolean;
  /** The popover is a menu of actions rather than a panel. */
  menu?: boolean;
  align?: 'start' | 'end';
  children: ReactNode;
}

/** A pill of the toolbar and the popover it opens under itself; Escape or a click outside closes it. */
function Popover({ id, label, value, open, shortcut, labelHidden, menu, align = 'start', children }: PopoverProps) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const outside = (e: PointerEvent) => {
      if (!box.current?.contains(e.target as Node)) closePopover();
    };
    addEventListener('pointerdown', outside);
    return () => removeEventListener('pointerdown', outside);
  }, [open]);
  return (
    <div className="tb-anchor" ref={box}>
      <button
        type="button"
        className="tb-pill"
        data-testid={`toolbar-${id}`}
        aria-haspopup={menu ? 'menu' : 'dialog'}
        aria-expanded={open}
        aria-label={labelHidden ? `${t(label)} ${value ?? ''}`.trim() : undefined}
        aria-keyshortcuts={shortcut}
        onClick={() => togglePopover(id)}
      >
        {labelHidden ? null : <span>{t(label)}</span>}
        {value !== undefined ? <span className={labelHidden ? undefined : 'tb-value'}>{value}</span> : null}
      </button>
      {open ? (
        <div className={`tb-pop tb-pop-${align}`} role={menu ? 'menu' : 'dialog'} aria-label={t(label)} data-testid={`toolbar-${id}-popover`}>
          {children}
        </div>
      ) : null}
    </div>
  );
}

function ZoomItem({ label, shortcut, act }: { label: MessageKey; shortcut?: string; act: () => void }) {
  return (
    <button
      type="button"
      className="menu-item"
      role="menuitem"
      aria-keyshortcuts={shortcut}
      onClick={() => {
        act();
        closePopover();
      }}
    >
      <span>{t(label)}</span>
      {shortcut ? <kbd>{shortcut}</kbd> : null}
    </button>
  );
}
