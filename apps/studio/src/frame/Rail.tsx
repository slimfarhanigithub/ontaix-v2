/**
 * The rail: one item per area the person opens, in the rail's order, each an icon with its name
 * under it; Admin portal stands alone at the bottom. An item opens its area on the last page the
 * person opened in it, or on its first page. The areas come from `GET /v2/me`.
 */
import { Link, useLocation } from 'react-router';

import { firstPage, RAIL, type AreaId } from '../areas/routes';
import { t } from '../i18n/i18n';
import { Icon } from './icons';
import { lastPage } from './lastPage';

interface RailProps {
  /** The areas the person opens, by their selector names. */
  areas: AreaId[];
  active: AreaId | null;
  person: string;
}

export function Rail({ areas, active, person }: RailProps) {
  // The frame remembers the page after render. The active link already knows its destination.
  const { pathname } = useLocation();
  const shown = RAIL.filter((a) => areas.includes(a.id) && firstPage(a.id) !== null);
  const item = (a: (typeof RAIL)[number]) => (
    <Link
      key={a.id}
      to={active === a.id ? pathname : lastPage(person, a.id) ?? (firstPage(a.id) as string)}
      className="rail-item"
      data-testid={`rail-item-${a.id}`}
      aria-current={active === a.id ? 'page' : undefined}
    >
      <Icon name={a.id} size={20} />
      <span>{t(a.name)}</span>
    </Link>
  );
  return (
    <nav className="rail" aria-label={t('shell.rail.label')} data-testid="shell-rail">
      <div className="rail-top">{shown.filter((a) => a.id !== 'admin').map(item)}</div>
      <div className="rail-bottom">{shown.filter((a) => a.id === 'admin').map(item)}</div>
    </nav>
  );
}
