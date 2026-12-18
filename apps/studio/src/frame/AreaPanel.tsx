/**
 * The panel: the pages of the area, each a link, grouped under a heading where the area groups
 * them; for Workspaces, the workspaces, or inside an item its sections. It is folded and unfolded with its button, and the choice is kept for the person in this
 * browser. Below 900 px it is a menu opened from the page header instead (`SectionsMenu`).
 */
import { useState } from 'react';
import { Link } from 'react-router';

import { AREA_ROUTES, RAIL, type AreaId, type AreaRoute } from '../areas/routes';
import { t } from '../i18n/i18n';
import { WorkspacesPanel } from '../workspaces/WorkspacesPanel';
import { placeOf } from '../workspaces/paths';
import { Icon } from './icons';

export const PANEL_FOLDED_KEY = 'ontaix.panel.folded';

/** True when the person folded the panel; below 1280 px it starts folded until they unfold it. */
export function initiallyFolded(): boolean {
  const kept = localStorage.getItem(PANEL_FOLDED_KEY);
  if (kept !== null) return kept === '1';
  return typeof matchMedia === 'function' && matchMedia('(max-width: 1279px)').matches;
}

export function keepFolded(folded: boolean): void {
  try {
    localStorage.setItem(PANEL_FOLDED_KEY, folded ? '1' : '0');
  } catch {
    // Storage may be unavailable; the choice holds for this page.
  }
}

/** The panel entries of an area, with the heading each sits under. */
export function entriesOf(area: AreaId): AreaRoute[] {
  return AREA_ROUTES.filter((r) => r.area === area && r.entry !== false);
}

const segment = (path: string) => path.split('/').pop() as string;

function Entries({ area, path, onPick }: { area: AreaId; path: string; onPick?: () => void }) {
  if (area === 'workspaces') return <WorkspacesPanel path={path} onPick={onPick} />;
  let heading: string | undefined;
  return (
    <>
      {entriesOf(area).map((r) => {
        const head = r.group && r.group !== heading ? t(r.group) : null;
        heading = r.group;
        return (
          <div key={r.path}>
            {head ? <div className="panel-heading">{head}</div> : null}
            <Link
              to={r.path}
              className="panel-item"
              data-testid={`panel-item-${segment(r.path)}`}
              aria-current={r.path === path ? 'page' : undefined}
              onClick={onPick}
            >
              <Icon name={r.group ? 'settings' : 'page'} size={16} />
              <span>{t(r.title)}</span>
            </Link>
          </div>
        );
      })}
    </>
  );
}

export function AreaPanel({ area, path, folded, onFold }: { area: AreaId; path: string; folded: boolean; onFold: (folded: boolean) => void }) {
  const name = t(RAIL.find((a) => a.id === area)?.name ?? 'shell.rail.catalog');
  if (folded)
    return (
      <div className="panel-folded">
        <button className="fold-btn" aria-label={t('shell.panel.unfold')} title={t('shell.panel.unfold')} onClick={() => onFold(false)}>
          ›
        </button>
      </div>
    );
  return (
    <nav className="area-panel" aria-label={name} data-testid="shell-panel">
      {area === 'workspaces' && placeOf(path).itemId ? null : <div className="panel-title">{name}</div>}
      <div className="panel-entries">
        <Entries area={area} path={path} />
      </div>
      <button className="fold-btn" aria-label={t('shell.panel.fold')} title={t('shell.panel.fold')} onClick={() => onFold(true)}>
        ‹
      </button>
    </nav>
  );
}

/** Below 900 px: the panel as a menu, opened by a button in the page header. */
export function SectionsMenu({ area, path }: { area: AreaId; path: string }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="sections-menu">
      <button className="btn" aria-haspopup="menu" aria-expanded={open} onClick={() => setOpen(!open)}>
        {t('shell.panel.open')}
      </button>
      {open ? (
        <div className="sections-list" onKeyDown={(e) => e.key === 'Escape' && setOpen(false)}>
          <Entries area={area} path={path} onPick={() => setOpen(false)} />
        </div>
      ) : null}
    </div>
  );
}
