/**
 * The root of a page: its identifier and its state for the suites (`data-page`, `data-state`),
 * its page header, and its content drawn through the page state. While it loads, the root is
 * busy and a live region names the page being loaded.
 */
import type { ReactNode } from 'react';

import { t } from '../i18n/i18n';
import { PageHeader, type Crumb } from './PageHeader';
import { PageStateView, type PageState } from './PageState';

interface PageProps {
  /** The page identifier, `G-08`. */
  id: string;
  crumbs: Crumb[];
  title: string;
  state: PageState;
  /** The status badge, the version or the period after the title. */
  status?: ReactNode;
  actions?: ReactNode;
  /** Grey blocks in the shape of the content; a single block when absent. */
  skeleton?: ReactNode;
  children: ReactNode;
}

const BLOCK = <div className="ps-block"></div>;

export function Page({ id, crumbs, title, state, status, actions, skeleton = BLOCK, children }: PageProps) {
  const loading = state.kind === 'loading';
  return (
    <section className="page" data-page={id} data-state={state.kind} aria-busy={loading ? 'true' : undefined}>
      <PageHeader crumbs={crumbs} title={title} status={status} actions={state.kind === 'ready' ? actions : undefined} />
      <div className="page-content">
        <PageStateView state={state} skeleton={skeleton}>
          {children}
        </PageStateView>
      </div>
      <span className="sr" role="status">
        {loading ? t('state.loading', { page: title }) : ''}
      </span>
    </section>
  );
}
