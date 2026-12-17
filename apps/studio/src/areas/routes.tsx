/**
 * The pages of the areas in wave 0 and their addresses: the lists and settings of the v1 admin
 * portal, each at its place in Catalog, Monitor, Governance or the Admin portal. Each page has its
 * identifier, its area as breadcrumb, its title and its state, read from what it shows.
 */
import type { ReactNode } from 'react';

import { directory } from '../admin/adminData';
import { AuditLog, CostManagement } from '../admin/pages/GovernancePages';
import { DomainProducts, Entities, Relationships } from '../admin/pages/ModelPages';
import { OrganizationSettings, Overview, PolicySettings } from '../admin/pages/PortalPages';
import { t, type MessageKey } from '../i18n/i18n';
import { useStore } from '../shell/dom';
import { Page } from '../ui/Page';
import type { PageState } from '../ui/PageState';

/** The areas of the rail, in its order. */
export type AreaId = 'home' | 'inbox' | 'workspaces' | 'catalog' | 'apps' | 'monitor' | 'governance' | 'admin';

export interface AreaRoute {
  path: string;
  area: AreaId;
  /** The page identifier, `G-08`. */
  page: string;
  title: MessageKey;
  element: ReactNode;
}

type Store = ReturnType<typeof useStore>;

const AREA_NAME: Record<AreaId, MessageKey> = {
  home: 'shell.rail.home',
  inbox: 'shell.rail.inbox',
  workspaces: 'shell.rail.workspaces',
  catalog: 'shell.rail.catalog',
  apps: 'shell.rail.apps',
  monitor: 'shell.rail.monitor',
  governance: 'shell.rail.governance',
  admin: 'shell.rail.admin',
};

/** The state of a page that reads the model of the canvas: loading, failed, or ready. */
function modelState(st: Store, title: string): PageState {
  if (st.ui.status === 'loading') return { kind: 'loading' };
  if (st.ui.status === 'error') return { kind: 'error', failed: { key: 'state.failed', params: { page: title } }, reference: null, onRetry: () => location.reload() };
  return { kind: 'ready' };
}

/** `modelState`, or the page's empty state once the model is loaded and the list holds nothing. */
function listState(st: Store, title: string, rows: number, empty: [MessageKey, MessageKey]): PageState {
  const state = modelState(st, title);
  if (state.kind !== 'ready' || rows) return state;
  return { kind: 'empty', title: { key: empty[0] }, sentence: { key: empty[1] } };
}

function AreaPage({ route, state, children }: { route: Omit<AreaRoute, 'element'>; state: (st: Store, title: string) => PageState; children: ReactNode }) {
  const st = useStore();
  const title = t(route.title);
  return (
    <Page id={route.page} crumbs={[{ label: t(AREA_NAME[route.area]) }]} title={title} state={state(st, title)}>
      {children}
    </Page>
  );
}

const concepts = (st: Store) => st.s.nodes.filter((n) => n.kind === 'concept' && !n.dying).length;
const relationships = (st: Store) => st.s.links.filter((l) => l.kind !== 'bind' && !l.dying).length;
/** The domain products the page lists: those with cells, and the tenant's domains without any. */
const domainRows = (st: Store) => st.s.DOMAINS.filter((d) => st.s.nodes.some((n) => n.domain === d)).length + st.ui.domains.length;

function route(path: string, area: AreaId, page: string, title: MessageKey, state: (st: Store, title: string) => PageState, content: ReactNode): AreaRoute {
  const r = { path, area, page, title };
  return {
    ...r,
    element: (
      <AreaPage route={r} state={state}>
        {content}
      </AreaPage>
    ),
  };
}

const ready = (): PageState => ({ kind: 'ready' });

export const AREA_ROUTES: AreaRoute[] = [
  route('/catalog/concepts', 'catalog', 'G-08', 'catalog.concepts.title', (st, title) => listState(st, title, concepts(st), ['catalog.concepts.empty.title', 'catalog.concepts.empty.sentence']), <Entities />),
  route(
    '/catalog/relationships',
    'catalog',
    'G-08',
    'catalog.relationships.title',
    (st, title) => listState(st, title, relationships(st), ['catalog.relationships.empty.title', 'catalog.relationships.empty.sentence']),
    <Relationships />,
  ),
  route(
    '/catalog/domain-products',
    'catalog',
    'G-05',
    'catalog.domains.title',
    (st, title) => listState(st, title, domainRows(st), ['catalog.domains.empty.title', 'catalog.domains.empty.sentence']),
    <DomainProducts />,
  ),
  route('/monitor/cost', 'monitor', 'G-15', 'monitor.cost.title', ready, <CostManagement />),
  route('/governance/overview', 'governance', 'G-01', 'governance.overview.title', modelState, <Overview />),
  route('/governance/audit-log', 'governance', 'G-17', 'governance.audit.title', () => (directory.loaded ? { kind: 'ready' } : { kind: 'loading' }), <AuditLog />),
  route('/admin/organization', 'admin', 'G-19', 'admin.org.title', modelState, <OrganizationSettings />),
  route('/admin/policies', 'admin', 'G-19', 'admin.policies.title', modelState, <PolicySettings />),
];
