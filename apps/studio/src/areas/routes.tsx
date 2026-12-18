/**
 * The areas of the rail and the pages of wave 0 at their addresses: Workspaces with a workspace,
 * New ontology, the Model of an ontology and its Import page; the lists and settings of the v1
 * admin portal, each at its place in Catalog, Monitor, Governance or the Admin portal. Each page
 * has its identifier, its area as breadcrumb, its title and its state, read from what it shows.
 * The order of the pages of an area is the order of the entries of its panel; the pages of
 * Workspaces are reached through its panel of workspaces, not through entries of their own.
 */
import type { ReactNode } from 'react';
import { matchPath } from 'react-router';

import { AuditLog, AuditLogReader, auditState, CostPage } from '../admin/pages/GovernancePages';
import { DomainProducts, Entities, NewDomainProduct, Relationships } from '../admin/pages/ModelPages';
import { OrganizationSettings, Overview, PolicySettings } from '../admin/pages/PortalPages';
import type { Area } from '../api/types';
import { t, type MessageKey } from '../i18n/i18n';
import { useStore } from '../shell/dom';
import { Page } from '../ui/Page';
import type { PageState } from '../ui/PageState';
import { ImportPage } from '../workspaces/ImportPage';
import { ModelPage } from '../workspaces/ModelPage';
import { NewOntologyPage } from '../workspaces/NewOntologyPage';
import { WORKSPACES_PATH } from '../workspaces/paths';
import { WorkspacePage, WorkspacesIndex } from '../workspaces/WorkspacePage';

/** An area by the name its selectors use (`rail-item-admin`). */
export type AreaId = 'home' | 'inbox' | 'workspaces' | 'catalog' | 'apps' | 'monitor' | 'governance' | 'admin';

export interface AreaSpec {
  id: AreaId;
  /** The area as `GET /v2/me` names it. */
  api: Area;
  name: MessageKey;
}

/** The rail, top to bottom; Admin portal stands alone at the bottom. */
export const RAIL: AreaSpec[] = [
  { id: 'home', api: 'home', name: 'shell.rail.home' },
  { id: 'inbox', api: 'inbox', name: 'shell.rail.inbox' },
  { id: 'workspaces', api: 'workspaces', name: 'shell.rail.workspaces' },
  { id: 'catalog', api: 'catalog', name: 'shell.rail.catalog' },
  { id: 'apps', api: 'apps', name: 'shell.rail.apps' },
  { id: 'monitor', api: 'monitor', name: 'shell.rail.monitor' },
  { id: 'governance', api: 'governance', name: 'shell.rail.governance' },
  { id: 'admin', api: 'admin_portal', name: 'shell.rail.admin' },
];

export interface AreaRoute {
  path: string;
  area: AreaId;
  /** The page identifier, `G-08`. */
  page: string;
  title: MessageKey;
  /** The heading the page's panel entry sits under, where its area groups its entries. */
  group?: MessageKey;
  /** False for a page the panel lists no entry for. */
  entry?: false;
  element: ReactNode;
}

type Store = ReturnType<typeof useStore>;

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

function AreaPage({ route, state, actions, children }: { route: Omit<AreaRoute, 'element'>; state: (st: Store, title: string) => PageState; actions?: ReactNode; children: ReactNode }) {
  const st = useStore();
  const title = t(route.title);
  const area = RAIL.find((a) => a.id === route.area);
  return (
    <Page id={route.page} crumbs={area ? [{ label: t(area.name) }] : []} title={title} state={state(st, title)} actions={actions}>
      {children}
    </Page>
  );
}

const concepts = (st: Store) => st.s.nodes.filter((n) => n.kind === 'concept' && !n.dying).length;
const relationships = (st: Store) => st.s.links.filter((l) => l.kind !== 'bind' && !l.dying).length;
/** The domain products the page lists: those with cells, and the tenant's domains without any. */
const domainRows = (st: Store) => st.s.DOMAINS.filter((d) => st.s.nodes.some((n) => n.domain === d)).length + st.ui.domains.length;

function route(
  path: string,
  area: AreaId,
  page: string,
  title: MessageKey,
  state: (st: Store, title: string) => PageState,
  content: ReactNode,
  extra: { group?: MessageKey; actions?: ReactNode } = {},
): AreaRoute {
  const r = { path, area, page, title, group: extra.group };
  return {
    ...r,
    element: (
      <AreaPage route={r} state={state} actions={extra.actions}>
        {content}
      </AreaPage>
    ),
  };
}

export const AREA_ROUTES: AreaRoute[] = [
  { path: WORKSPACES_PATH, area: 'workspaces', page: 'B-02', title: 'workspaces.title', entry: false, element: <WorkspacesIndex /> },
  { path: '/workspaces/:workspaceId', area: 'workspaces', page: 'B-02', title: 'workspaces.title', entry: false, element: <WorkspacePage /> },
  { path: '/workspaces/:workspaceId/new/ontology', area: 'workspaces', page: 'B-09', title: 'workspaces.newOntology.title', entry: false, element: <NewOntologyPage /> },
  { path: '/workspaces/:workspaceId/items/:itemId/model', area: 'workspaces', page: 'B-10', title: 'model.title', entry: false, element: <ModelPage /> },
  { path: '/workspaces/:workspaceId/items/:itemId/import', area: 'workspaces', page: 'B-08', title: 'model.import.title', entry: false, element: <ImportPage /> },
  route(
    '/catalog/domain-products',
    'catalog',
    'G-05',
    'catalog.domains.title',
    (st, title) => listState(st, title, domainRows(st), ['catalog.domains.empty.title', 'catalog.domains.empty.sentence']),
    <DomainProducts />,
    { actions: <NewDomainProduct /> },
  ),
  route('/catalog/concepts', 'catalog', 'G-08', 'catalog.concepts.title', (st, title) => listState(st, title, concepts(st), ['catalog.concepts.empty.title', 'catalog.concepts.empty.sentence']), <Entities />),
  route(
    '/catalog/relationships',
    'catalog',
    'G-08',
    'catalog.relationships.title',
    (st, title) => listState(st, title, relationships(st), ['catalog.relationships.empty.title', 'catalog.relationships.empty.sentence']),
    <Relationships />,
  ),
  { path: '/monitor/cost', area: 'monitor', page: 'G-15', title: 'monitor.cost.title', element: <CostPage /> },
  route('/governance/overview', 'governance', 'G-01', 'governance.overview.title', modelState, <Overview />),
  withReader(route('/governance/audit-log', 'governance', 'G-17', 'governance.audit.title', auditState, <AuditLog />), <AuditLogReader />),
  route('/admin/organization', 'admin', 'G-19', 'admin.org.title', modelState, <OrganizationSettings />, { group: 'admin.panel.settings' }),
  route('/admin/policies', 'admin', 'G-19', 'admin.policies.title', modelState, <PolicySettings />, { group: 'admin.panel.settings' }),
];

/** A page whose data is read beside it, so the read runs while the page still shows Loading. */
function withReader(r: AreaRoute, reader: ReactNode): AreaRoute {
  return {
    ...r,
    element: (
      <>
        {reader}
        {r.element}
      </>
    ),
  };
}

/** The first page of an area: its first page; null for an area with no page. */
export function firstPage(area: AreaId): string | null {
  return AREA_ROUTES.find((r) => r.area === area)?.path ?? null;
}

/** The page at an address, when it is a page of an area. */
export function routeAt(path: string): AreaRoute | null {
  return AREA_ROUTES.find((r) => matchPath(r.path, path)) ?? null;
}
