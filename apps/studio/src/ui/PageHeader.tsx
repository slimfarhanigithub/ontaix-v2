/**
 * The page header: on the left the breadcrumb over the title, on the right the page's actions.
 * Every part of the breadcrumb but the last is a link; the parts are separated by `›`.
 */
import type { ReactNode } from 'react';
import { Link } from 'react-router';

import { PageTitle } from '../frame/AreaPanel';
import { t } from '../i18n/i18n';

export interface Crumb {
  label: string;
  /** The address the part opens; absent on the last part. */
  to?: string;
}

interface PageHeaderProps {
  crumbs: Crumb[];
  title: string;
  /** The status badge and the version, after the title. */
  status?: ReactNode;
  /** At most one primary and two secondary actions, then the ⋯ button. */
  actions?: ReactNode;
}

export function PageHeader({ crumbs, title, status, actions }: PageHeaderProps) {
  return (
    <div className="page-header" data-testid="page-header">
      <div className="ph-text">
        {crumbs.length ? (
          <nav className="ph-crumbs" aria-label={t('shell.breadcrumb.label')}>
            {crumbs.map((c, i) => (
              <span key={i}>
                {i ? <span className="ph-sep" aria-hidden="true">›</span> : null}
                {c.to ? <Link to={c.to}>{c.label}</Link> : <span>{c.label}</span>}
              </span>
            ))}
          </nav>
        ) : null}
        <div className="ph-title">
          <PageTitle title={title} />
          {status}
        </div>
      </div>
      {actions ? <div className="ph-actions">{actions}</div> : null}
    </div>
  );
}
