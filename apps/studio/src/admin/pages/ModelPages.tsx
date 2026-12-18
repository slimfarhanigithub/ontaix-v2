/**
 * The lists of the model: Concepts, Relationships and Domain products of the Catalog (G-08,
 * G-05), and Companies of the admin overlay. Rows come from the scene the canvas shows; every
 * change they offer is a proposal. Open, Lineage and Edit show their concept or relationship on
 * the canvas. Each list searches, filters, sorts and pages as in v1; Concepts and Domain products
 * select rows for a bulk deletion. A concept reads its status as a badge: Proposed while it waits
 * for approval, Approved once approved.
 */
import { useEffect, useState } from 'react';

import { api } from '../../api/client';
import { CANVAS_PATH, navigateTo } from '../../areas/navigation';
import type { Domain, Link, Node } from '../../canvas/types';
import { themedColour } from '../../design/tokens';
import { Inspector } from '../../frame/Inspector';
import { formatNumber, t } from '../../i18n/i18n';
import { openAddCompany } from '../../shell/AddCompany';
import { BusyButton } from '../../shell/busy';
import { useStore } from '../../shell/dom';
import { store } from '../../store/store';
import { PropertyList } from '../../ui/PropertyList';
import { StatusBadge } from '../../ui/StatusBadge';
import {
  bulkDeleteDialog,
  deleteDomainDialog,
  deleteNodeDialog,
  deleteRelationDialog,
  editDomainDialog,
  moveDialog,
  newDomainDialog,
  proposeEmptyModel,
  removeCompanyDialog,
  renameDialog,
} from '../actions';
import { attempt } from '../adminData';
import { openExport } from '../ExportDialog';
import { List, type Column } from '../List';
import { RowActions } from '../RowActions';

const HOST_STYLE = { height: '100%' };

/** A set of picked row keys that empties whenever the lists re-render from scratch. */
function usePicked<K>(rev: number): [Set<K>, (k: K, on: boolean) => void] {
  const [picked, setPicked] = useState<Set<K>>(() => new Set());
  useEffect(() => setPicked(new Set()), [rev]);
  const pick = (k: K, on: boolean) =>
    setPicked((cur) => {
      const next = new Set(cur);
      if (on) next.add(k);
      else next.delete(k);
      return next;
    });
  return [picked, pick];
}

/** Opens the bulk deletion for picked rows of one ontology; a pick across ontologies is explained, not sent. */
function deletePicked(concepts: Node[], products: Domain[]): Promise<void> {
  const companies = [...new Set([...concepts.map((n) => n.company), ...products.map((d) => d.company)])];
  if (!concepts.length && !products.length) return Promise.resolve();
  if (companies.length > 1 || !companies[0]) {
    store.toast2(t('admin.bulk.oneCompanyLead'), t('admin.bulk.oneCompanyText'));
    return Promise.resolve();
  }
  return bulkDeleteDialog(companies[0], concepts, products);
}

/** Shows a concept on the canvas, with its drawer open. The canvas shows first. */
function openOnCanvas(n: Node): void {
  navigateTo(CANVAS_PATH);
  store.goTo(n);
}

interface ConceptRow extends Record<string, unknown> {
  id: number;
  n: Node;
  name: string;
  domain: string;
  home: string;
  status: string;
}

/** The status of a concept or a relationship: Proposed while it waits for approval, Approved once approved. */
const statusOf = (pending: boolean): 'proposed' | 'approved' => (pending ? 'proposed' : 'approved');

export function Entities() {
  const st = useStore();
  const { nodes, links } = st.s;
  const [picked, pick] = usePicked<number>(st.ui.adminRev);
  const [emptying, setEmptying] = useState(false);
  const rows: ConceptRow[] = nodes
    .filter((n) => n.kind === 'concept' && !n.dying)
    .map((n) => ({ id: n.id, n, name: n.label, domain: n.domain ? n.domain.name : t('common.none'), home: n.company?.name || '', status: statusOf(n.pending) }));
  const columns: Column[] = [
    { label: t('catalog.column.select'), w: '32px' },
    { label: t('catalog.column.concept'), key: 'name' },
    { label: t('catalog.column.domainProduct'), key: 'domain' },
    { label: t('catalog.column.home'), key: 'home' },
    { label: t('catalog.column.status'), key: 'status' },
    { label: '', w: '48px' },
  ];
  const chosen = rows.filter((r) => picked.has(r.id)).map((r) => r.n);
  const relations = links.filter((l) => l.kind !== 'bind' && !l.dying).length;
  return (
    <>
      {emptying ? (
        <div className="in-place" data-testid="empty-model">
          {/* The reset empties every ontology of the organization, so the field names them all. */}
          <dl className="in-place-field">
            <dt>{t(st.s.companies.length === 1 ? 'catalog.concepts.emptyModelOntology' : 'catalog.concepts.emptyModelOntologies')}</dt>
            <dd>{st.s.companies.map((c) => c.name).join(', ')}</dd>
          </dl>
          <p>
            {t('catalog.concepts.emptyModelCounts', {
              concepts: rows.length,
              relationships: relations,
              proposals: st.ui.proposals.length,
            })}
          </p>
          <div className="in-place-actions">
            <BusyButton className="btn danger" data-act="proposeEmptyModel" onClick={() => proposeEmptyModel().then(() => setEmptying(false))}>
              {t('admin.rename.propose')}
            </BusyButton>
            <button className="btn" onClick={() => setEmptying(false)}>
              {t('common.cancel')}
            </button>
          </div>
        </div>
      ) : null}
      <div className="lst-host" id="lstEntities" style={HOST_STYLE}>
        <List
          key={st.ui.adminRev}
          testId="catalog-concepts"
          columns={columns}
          rows={rows}
          rowKey={(r) => r.id}
          searchKeys={['name', 'domain', 'home']}
          filterKey="home"
          pageSize={50}
          placeholder={t('catalog.concepts.search')}
          toolbar={
            <>
              <BusyButton className="btn danger" id="entDeleteSelected" disabled={!chosen.length} onClick={() => deletePicked(chosen, [])}>
                {t('catalog.deleteSelected', { count: chosen.length })}
              </BusyButton>
              <button className="btn danger" id="entResetModel" aria-expanded={emptying} onClick={() => setEmptying(true)}>
                {t('catalog.concepts.emptyModel')}
              </button>
            </>
          }
          renderRow={(r) => (
            <>
              <td>
                <input
                  type="checkbox"
                  aria-label={t('catalog.selectRow', { name: r.name })}
                  checked={picked.has(r.id)}
                  disabled={r.n.pending}
                  onChange={(e) => pick(r.id, e.target.checked)}
                />
              </td>
              <td>
                <b>{r.name}</b>
              </td>
              <td>{r.domain}</td>
              <td>{r.home}</td>
              <td>
                <StatusBadge status={statusOf(r.n.pending)} />
              </td>
              <td className="act">
                <RowActions
                  id={`ent${r.n.id}`}
                  items={[
                    { label: t('common.open'), icon: 'open', group: 1, attrs: { 'data-fn': 'open' }, act: () => openOnCanvas(r.n) },
                    {
                      label: t('admin.entities.lineage'),
                      icon: 'lineage',
                      group: 1,
                      attrs: { 'data-fn': 'lineage' },
                      act: () => {
                        navigateTo(CANVAS_PATH);
                        st.goTo(r.n);
                        st.showLineage(r.n);
                      },
                    },
                    { label: t('catalog.action.rename'), icon: 'rename', group: 2, attrs: { 'data-fn': 'rename' }, act: () => renameDialog(r.n) },
                    { label: t('admin.entities.move'), icon: 'move', group: 2, attrs: { 'data-fn': 'move' }, disabled: r.n.pending, act: () => moveDialog(r.n) },
                    { label: t('catalog.action.delete'), icon: 'delete', group: 3, danger: true, attrs: { 'data-fn': 'del' }, act: () => deleteNodeDialog(r.n) },
                  ]}
                />
              </td>
            </>
          )}
        />
      </div>
    </>
  );
}

interface RelationRow extends Record<string, unknown> {
  id: number;
  l: Link;
  name: string;
  from: string;
  relationship: string;
  to: string;
  domain: string;
  status: string;
}

export function Relationships() {
  const st = useStore();
  const rows: RelationRow[] = st.s.links
    .filter((l) => l.kind !== 'bind' && !l.dying)
    .map((l, i) => ({
      id: i,
      l,
      name: `${l.a.label} ${l.label} ${l.b.label}`,
      from: l.a.label,
      relationship: l.label,
      to: l.b.label,
      // A relationship is proposed in the domain product of its From concept.
      domain: l.a.domain ? l.a.domain.name : t('common.none'),
      status: statusOf(l.pending),
    }));
  const columns: Column[] = [
    { label: t('catalog.column.from'), key: 'from' },
    { label: t('catalog.column.relationship'), key: 'relationship' },
    { label: t('catalog.column.to'), key: 'to' },
    { label: t('catalog.column.domainProduct'), key: 'domain' },
    { label: t('catalog.column.status'), key: 'status' },
    { label: '', w: '48px' },
  ];
  return (
    <div className="lst-host" id="lstRelations" style={HOST_STYLE}>
      <List
        key={st.ui.adminRev}
        testId="catalog-relationships"
        columns={columns}
        rows={rows}
        rowKey={(r) => r.id}
        searchKeys={['from', 'relationship', 'to', 'domain']}
        filterKey="domain"
        filterLabel={(v) => (v === t('common.none') ? t('catalog.domain.none') : v)}
        pageSize={50}
        placeholder={t('catalog.relationships.search')}
        renderRow={(r) => {
          // A conflict between two concepts is not edited or deleted as a relationship.
          const conflict = r.l.kind === 'clash';
          return (
            <>
              <td>
                <b>{r.from}</b>
              </td>
              <td>{r.relationship}</td>
              <td>
                <b>{r.to}</b>
              </td>
              <td>{r.domain}</td>
              <td>
                <StatusBadge status={statusOf(r.l.pending)} />
              </td>
              <td className="act">
                <RowActions
                  id={`rel${r.l.a.id}-${r.l.b.id}`}
                  items={[
                    {
                      label: t('catalog.action.edit'),
                      icon: 'edit',
                      group: 1,
                      disabled: conflict,
                      attrs: { 'data-fn': 'edit' },
                      act: () => {
                        st.closeAdmin();
                        // The canvas shows first, so the box opens on it and its field takes the focus.
                        navigateTo(CANVAS_PATH);
                        const v = st.renderer?.v;
                        st.openLinkBox(r.l.a, r.l.b, (v ? v.W : innerWidth) * 0.4, (v ? v.H : innerHeight) * 0.4, r.l);
                      },
                    },
                    { label: t('catalog.action.delete'), icon: 'delete', group: 2, danger: true, disabled: conflict, attrs: { 'data-fn': 'del' }, act: () => deleteRelationDialog(r.l, r.name) },
                  ]}
                />
              </td>
            </>
          );
        }}
      />
    </div>
  );
}

export function Companies() {
  const st = useStore();
  const { companies, nodes, links } = st.s;
  return (
    <>
      <h2>Companies</h2>
      <p className="lead">
        Each company is its own business-as-a-product: its domain products, owners and vocabulary. Nothing is merged between companies;
        alignment is explicit.
      </p>
      <table className="tbl">
        <thead>
          <tr>
            <th>Company</th>
            <th>Context</th>
            <th>Domain products</th>
            <th>Concepts</th>
            <th>Equivalences</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {companies.map((c, i) => (
            <tr key={c.key}>
              <td>
                <b>{c.name}</b>
              </td>
              <td>{c.sub || '—'}</td>
              <td>{c.domains.filter((d) => nodes.some((n) => n.domain === d)).length}</td>
              <td>{nodes.filter((n) => n.company === c && n.kind === 'concept').length}</td>
              <td>{links.filter((l) => l.kind === 'same' && (l.a.company === c || l.b.company === c)).length}</td>
              <td className="act">
                {i > 0 ? (
                  <BusyButton className="danger" data-act="removeCompany" data-id={i} onClick={() => removeCompanyDialog(c)}>
                    Remove
                  </BusyButton>
                ) : null}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <div style={{ marginTop: '12px', display: st.ui.settings?.companyCreation === false ? 'none' : undefined }}>
        <button className="btn primary" data-act="addCompany" onClick={() => openAddCompany()}>
          + Add a company
        </button>
        <button className="btn" data-ox-new="" data-act="export" style={{ marginLeft: '8px' }} onClick={() => openExport()}>
          Export
        </button>
      </div>
    </>
  );
}

interface ProductRow extends Record<string, unknown> {
  id: string;
  d: Domain;
  name: string;
  ontology: string;
  owner: string;
  version: string;
  concepts: number;
}

/** The domain products of the ontologies, each a row the person may select. */
export function DomainProducts() {
  const st = useStore();
  const { DOMAINS, nodes } = st.s;
  const [picked, pick] = usePicked<string>(st.ui.adminRev);
  const [selected, setSelected] = useState<string | null>(null);
  const rows: ProductRow[] = DOMAINS.filter((d) => !!d.sid).map((d) => ({
    id: d.sid as string,
    d,
    name: d.name,
    ontology: d.company.name,
    owner: d.owner,
    version: `v${d.version.toFixed(1)}`,
    concepts: nodes.filter((n) => n.domain === d && !n.dying).length,
  }));
  const chosen = rows.filter((r) => picked.has(r.id)).map((r) => r.d);
  const shownOne = rows.find((r) => r.id === selected) ?? null;
  const tenant = (d: Domain) => st.ui.domains.find((x) => x.key === d.key);
  const columns: Column[] = [
    { label: t('catalog.column.select'), w: '32px' },
    { label: t('catalog.column.domainProduct'), key: 'name' },
    { label: t('catalog.column.ontology'), key: 'ontology' },
    { label: t('catalog.column.owner'), key: 'owner' },
    { label: t('catalog.column.version'), key: 'version' },
    { label: t('catalog.column.concepts'), key: 'concepts', num: true },
    { label: '', w: '48px' },
  ];
  return (
    <>
      <div className="lst-host" id="lstDomains" style={HOST_STYLE}>
        <List
          key={st.ui.adminRev}
          testId="catalog-domain-products"
          columns={columns}
          rows={rows}
          rowKey={(r) => r.id}
          searchKeys={['name', 'ontology', 'owner']}
          filterKey="ontology"
          pageSize={50}
          placeholder={t('catalog.domains.search')}
          toolbar={
            <BusyButton className="btn danger" id="domDeleteSelected" disabled={!chosen.length} onClick={() => deletePicked([], chosen)}>
              {t('catalog.deleteSelected', { count: chosen.length })}
            </BusyButton>
          }
          onRowClick={(r) => setSelected(r.id)}
          renderRow={(r) => {
            const td = tenant(r.d);
            return (
              <>
                <td className="act-free">
                  <input
                    type="checkbox"
                    aria-label={t('catalog.selectProduct', { name: r.name, ontology: r.ontology })}
                    checked={picked.has(r.id)}
                    onClick={(e) => e.stopPropagation()}
                    onChange={(e) => pick(r.id, e.target.checked)}
                  />
                </td>
                <td>
                  <button className="row-open" data-fn="select" aria-pressed={selected === r.id} style={{ color: themedColour(r.d.color) }} onClick={() => setSelected(r.id)}>
                    {r.name}
                  </button>
                </td>
                <td>{r.ontology}</td>
                <td>{r.owner}</td>
                <td>{r.version}</td>
                <td className="num">{formatNumber(r.concepts)}</td>
                <td className="act">
                  <RowActions
                    id={`dom-${r.id}`}
                    items={[
                      { label: t('catalog.action.rename'), icon: 'rename', group: 1, disabled: !td, attrs: { 'data-fn': 'editDomain' }, act: () => td && editDomainDialog(td) },
                      { label: t('catalog.action.changeColour'), icon: 'edit', group: 1, disabled: !td, attrs: { 'data-fn': 'colourDomain' }, act: () => td && editDomainDialog(td) },
                      { label: t('catalog.action.delete'), icon: 'delete', group: 2, danger: true, attrs: { 'data-fn': 'delDomain' }, act: () => deleteDomainDialog(r.d) },
                    ]}
                  />
                </td>
              </>
            );
          }}
        />
      </div>
      {shownOne ? (
        <Inspector>
          <div className="insp-title">
            <span>{t('catalog.domain.kind')}</span>
            <h2>{shownOne.name}</h2>
          </div>
          <PropertyList
            rows={[
              { id: 'type', label: 'catalog.property.type', value: t('catalog.domain.kind') },
              { id: 'owner', label: 'catalog.property.owner', value: shownOne.owner },
              { id: 'ontology', label: 'catalog.property.ontology', value: shownOne.ontology },
              { id: 'version', label: 'catalog.property.version', value: shownOne.version },
              { id: 'concepts', label: 'catalog.property.concepts', value: formatNumber(shownOne.concepts) },
            ]}
          />
        </Inspector>
      ) : null}
    </>
  );
}

/** The primary action of the Domain products page: a new domain product, proposed through its dialog. */
export function NewDomainProduct() {
  return (
    <button className="btn primary" data-act="newDomain" onClick={() => newDomainDialog()}>
      {t('catalog.domain.new')}
    </button>
  );
}

/** Shows or hides a domain product at once; a refusal puts it back and shows the toast. */
export function toggleDomainVisible(d: Domain): void {
  d.hidden = !d.hidden;
  store.renderAdmin();
  const sid = d.sid;
  if (!sid) return;
  const want = d.hidden;
  void attempt(() => api.updateDomainProduct(sid, { hidden: want })).then((r) => {
    if (r !== null) return;
    d.hidden = !want;
    store.renderAdmin();
  });
}
