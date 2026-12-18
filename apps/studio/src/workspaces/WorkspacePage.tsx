/**
 * Workspaces (B-02): the area opens on the workspace of the organization, and a workspace lists
 * its items in a table (wave 0: its ontologies). New opens a menu of the types of item that exist
 * in the wave, by family. A row is selected to show it in the inspector and opened by its name;
 * its ⋯ holds Open and Delete…. Delete shows its impact in place in the inspector, then proposes
 * the deletion, which an approval in Changes applies. With nothing selected, the inspector shows
 * the workspace.
 */
import { useEffect, useRef, useState } from 'react';
import { Link, Navigate, useNavigate, useParams } from 'react-router';

import { RowActions } from '../admin/RowActions';
import { api } from '../api/client';
import { ApiError, type DeletionImpact, type Ontology, type Workspace } from '../api/types';
import { NotFound } from '../frame/AccessPages';
import { Inspector, useOpenInspector } from '../frame/Inspector';
import { formatDateTime, formatNumber, t } from '../i18n/i18n';
import { BusyButton } from '../shell/busy';
import { useStore } from '../shell/dom';
import { store } from '../store/store';
import { Page } from '../ui/Page';
import type { PageState } from '../ui/PageState';
import { PropertyList } from '../ui/PropertyList';
import { StatusBadge } from '../ui/StatusBadge';
import { invalidate, refusedWith, useOntologies, useWorkspaces } from './data';
import { itemPath, newOntologyPath, workspacePath, WORKSPACES_PATH } from './paths';
import { statusOf } from './status';

/** `/workspaces`: the organization's workspace, the first the person can enter. */
export function WorkspacesIndex() {
  const workspaces = useWorkspaces(true);
  if (workspaces.status === 'ready' && workspaces.value.length) return <Navigate replace to={workspacePath(workspaces.value[0].id)} />;
  const title = t('workspaces.title');
  const state: PageState =
    workspaces.status === 'loading'
      ? { kind: 'loading' }
      : workspaces.status === 'error'
        ? { kind: 'error', failed: { key: 'state.failed', params: { page: t('workspaces.list.failed') } }, reference: null, onRetry: () => invalidate('workspaces') }
        : { kind: 'empty', title: { key: 'workspaces.none.title' }, sentence: { key: 'workspaces.none.sentence' } };
  return (
    <Page id="B-02" crumbs={[]} title={title} state={state}>
      {null}
    </Page>
  );
}

export function WorkspacePage() {
  const { workspaceId = '' } = useParams();
  const navigate = useNavigate();
  const workspaces = useWorkspaces(true);
  const ontologies = useOntologies(workspaceId, true);
  const [selected, setSelected] = useState<string | null>(null);
  const [deleting, setDeleting] = useState<string | null>(null);
  const openInspector = useOpenInspector();
  useEffect(() => {
    setSelected(null);
    setDeleting(null);
  }, [workspaceId]);

  const workspace = workspaces.status === 'ready' ? (workspaces.value.find((w) => w.id === workspaceId) ?? null) : null;
  if (workspaces.status === 'ready' && !workspace) return <NotFound firstArea={{ name: t('workspaces.title'), path: WORKSPACES_PATH }} />;
  const name = workspace?.name ?? '';
  const rows = ontologies.status === 'ready' ? ontologies.value : [];
  const refused = refusedWith(ontologies) ?? refusedWith(workspaces);
  const create = () => void navigate(newOntologyPath(workspaceId));
  let state: PageState;
  if (refused === 403)
    state = {
      kind: 'no-permission',
      what: { key: 'state.noPermission.item', params: { type: t('workspaces.type.workspace'), name } },
      grantedBy: name ? { key: 'state.noPermission.workspaceAdmins', params: { workspace: name } } : { key: 'state.noPermission.admins' },
    };
  else if (workspaces.status === 'error' || ontologies.status === 'error')
    state = {
      kind: 'error',
      failed: { key: 'state.failed', params: { page: t('workspaces.workspace.failed', { workspace: name || t('workspaces.type.workspace') }) } },
      reference: null,
      onRetry: () => invalidate(),
    };
  else if (workspaces.status === 'loading' || ontologies.status === 'loading') state = { kind: 'loading' };
  else if (!rows.length) state = { kind: 'empty', title: { key: 'workspaces.workspace.empty.title' }, sentence: { key: 'workspaces.workspace.empty.sentence' }, action: { label: 'workspaces.type.ontology', onClick: create } };
  else state = { kind: 'ready' };
  // While nothing is listed, New is the empty state's own action; the header offers it once the table shows.
  const shown = rows.find((o) => o.item.id === selected) ?? null;
  return (
    <Page id="B-02" crumbs={[{ label: t('workspaces.title') }]} title={name} state={state} actions={<NewMenu onOntology={create} />} skeleton={<TableSkeleton />}>
      <ItemsTable
        rows={rows}
        selected={selected}
        onSelect={(id) => {
          setSelected(id);
          setDeleting(null);
          openInspector();
        }}
        onOpen={(o) => void navigate(itemPath(o.item.workspaceId, o.item.id, 'model'))}
        onDelete={(o) => {
          setSelected(o.item.id);
          setDeleting(o.item.id);
          openInspector();
        }}
      />
      {state.kind === 'ready' && workspace ? (
        <Inspector>
          {shown ? (
            <ItemDetails
              ontology={shown}
              deleting={deleting === shown.item.id}
              onCancelDelete={() => setDeleting(null)}
              onDeleted={() => {
                setDeleting(null);
                invalidate(`ontologies:${workspaceId}`);
              }}
            />
          ) : (
            <WorkspaceDetails workspace={workspace} />
          )}
        </Inspector>
      ) : null}
    </Page>
  );
}

function TableSkeleton() {
  return (
    <div className="ps-skeleton">
      <div className="ps-block" style={{ height: '36px' }}></div>
      <div className="ps-block" style={{ height: '200px' }}></div>
    </div>
  );
}

/** New, and its menu of the types of item of the wave, by family: Meaning › Ontology in wave 0. */
function NewMenu({ onOntology }: { onOntology: () => void }) {
  const [open, setOpen] = useState(false);
  const button = useRef<HTMLButtonElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    menu.current?.querySelector<HTMLElement>('[role="menuitem"]')?.focus();
    const outside = (e: PointerEvent) => {
      if (!menu.current?.contains(e.target as Node) && !button.current?.contains(e.target as Node)) setOpen(false);
    };
    addEventListener('pointerdown', outside);
    return () => removeEventListener('pointerdown', outside);
  }, [open]);
  const close = () => {
    setOpen(false);
    button.current?.focus();
  };
  return (
    <div className="new-menu">
      <button ref={button} className="btn primary" data-testid="workspace-new" aria-haspopup="menu" aria-expanded={open} onClick={() => setOpen(!open)}>
        {t('workspaces.workspace.new')}
      </button>
      {open ? (
        <div
          ref={menu}
          className="menu"
          role="menu"
          aria-label={t('workspaces.workspace.new')}
          data-testid="workspace-new-menu"
          onKeyDown={(e) => {
            if (e.key === 'Escape') {
              e.stopPropagation();
              close();
            }
          }}
        >
          <div className="menu-heading" role="presentation">
            {t('workspaces.family.meaning')}
          </div>
          <button
            className="menu-item"
            role="menuitem"
            data-action="new-ontology"
            onClick={() => {
              setOpen(false);
              onOntology();
            }}
          >
            {t('workspaces.type.ontology')}
          </button>
        </div>
      ) : null}
    </div>
  );
}

interface ItemsTableProps {
  rows: Ontology[];
  selected: string | null;
  onSelect: (id: string) => void;
  onOpen: (o: Ontology) => void;
  onDelete: (o: Ontology) => void;
}

/** The items of the workspace: Name, Type, Status, Modified, and the ⋯ of each row. */
function ItemsTable({ rows, selected, onSelect, onOpen, onDelete }: ItemsTableProps) {
  const st = useStore();
  // The first ontology of the organization holds its root and cannot be deleted.
  const home = st.s.companies[0]?.sid ?? null;
  return (
    <div className="lst-wrap">
      <table className="tbl" data-testid="workspace-items">
        <thead>
          <tr>
            <th>{t('common.column.name')}</th>
            <th>{t('common.column.type')}</th>
            <th>{t('common.column.status')}</th>
            <th>{t('common.column.modified')}</th>
            <th aria-label={t('common.moreActions')}></th>
          </tr>
        </thead>
        <tbody>
          {rows.map((o) => (
            <tr
              key={o.item.id}
              data-row-id={o.item.id}
              aria-selected={selected === o.item.id}
              className={selected === o.item.id ? 'sel' : undefined}
              tabIndex={0}
              onClick={() => onSelect(o.item.id)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && e.target === e.currentTarget) onOpen(o);
              }}
            >
              <td data-label={t('common.column.name')}>
                <Link className="row-open" to={itemPath(o.item.workspaceId, o.item.id, 'model')} onClick={(e) => e.stopPropagation()}>
                  {o.item.name}
                </Link>
              </td>
              <td data-label={t('common.column.type')}>{t('workspaces.type.ontology')}</td>
              <td data-label={t('common.column.status')}>
                <StatusBadge status={statusOf(o.item.status)} />
              </td>
              <td data-label={t('common.column.modified')}>{formatDateTime(o.item.updatedAt)}</td>
              <td className="act" onClick={(e) => e.stopPropagation()}>
                <RowActions
                  id={`item-${o.item.id}`}
                  items={[
                    { label: t('common.open'), icon: 'open', group: 1, attrs: { 'data-action': 'open' }, act: () => onOpen(o) },
                    ...(o.item.id === home
                      ? []
                      : [{ label: t('workspaces.item.delete'), icon: 'delete' as const, group: 2, danger: true, attrs: { 'data-action': 'delete' }, act: () => onDelete(o) }]),
                  ]}
                />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function WorkspaceDetails({ workspace }: { workspace: Workspace }) {
  return (
    <>
      <div className="insp-title">
        <span>{t('workspaces.type.workspace')}</span>
        <h2>{workspace.name}</h2>
      </div>
      <PropertyList
        rows={[
          { id: 'type', label: 'common.column.type', value: t('workspaces.type.workspace') },
          { id: 'description', label: 'common.field.description', value: workspace.description },
          { id: 'items', label: 'workspaces.property.items', value: formatNumber(workspace.counts.items) },
          { id: 'created', label: 'common.field.created', value: formatDateTime(workspace.createdAt) },
        ]}
      />
    </>
  );
}

interface ItemDetailsProps {
  ontology: Ontology;
  deleting: boolean;
  onCancelDelete: () => void;
  onDeleted: () => void;
}

function ItemDetails({ ontology, deleting, onCancelDelete, onDeleted }: ItemDetailsProps) {
  const navigate = useNavigate();
  const { item } = ontology;
  return (
    <>
      <div className="insp-title">
        <span>{t('workspaces.type.ontology')}</span>
        <h2>{item.name}</h2>
        <StatusBadge status={statusOf(item.status)} />
      </div>
      <PropertyList
        rows={[
          { id: 'type', label: 'common.column.type', value: t('workspaces.type.ontology') },
          { id: 'status', label: 'common.column.status', value: <StatusBadge status={statusOf(item.status)} /> },
          { id: 'domain-products', label: 'workspaces.property.domainProducts', value: formatNumber(ontology.domainProducts.length) },
          { id: 'concepts', label: 'workspaces.property.concepts', value: formatNumber(ontology.counts.concepts) },
          { id: 'modified', label: 'common.column.modified', value: formatDateTime(item.updatedAt) },
        ]}
      />
      <div className="insp-actions">
        <button className="btn" onClick={() => void navigate(itemPath(item.workspaceId, item.id, 'model'))}>
          {t('common.open')}
        </button>
      </div>
      {deleting ? <DeleteImpact ontology={ontology} onCancel={onCancelDelete} onDone={onDeleted} /> : null}
    </>
  );
}

/**
 * The impact of deleting an ontology, in place: nothing uses an ontology in wave 0, so the block
 * names what leaves the model with it and who approves, then proposes its deletion.
 */
function DeleteImpact({ ontology, onCancel, onDone }: { ontology: Ontology; onCancel: () => void; onDone: () => void }) {
  const { item } = ontology;
  const [impact, setImpact] = useState<DeletionImpact | null>(null);
  const [refusal, setRefusal] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api.deletionImpact({ companyId: item.id, wholeCompany: true }).then(
      (i) => live && setImpact(i),
      (err: unknown) => live && setRefusal(refusalText(err)),
    );
    return () => {
      live = false;
    };
  }, [item.id]);
  const propose = async () => {
    try {
      await api.proposeRemoveCompany(item.id);
      store.toast2(t('common.lead.proposed'), t('workspaces.delete.proposed', { name: item.name }));
      onDone();
    } catch (err) {
      setRefusal(refusalText(err));
    }
  };
  return (
    <section className="in-place impact" data-testid="delete-impact" aria-label={t('common.impact.deleteTitle', { name: item.name })}>
      <h3 className="section-title">{t('common.impact.deleteTitle', { name: item.name })}</h3>
      <div>
        <b>{t('common.impact.title')}</b>
        <p>{t('common.impact.none', { name: item.name })}</p>
      </div>
      {impact ? (
        <>
          <b>{t('workspaces.delete.leaves')}</b>
          <PropertyList
            rows={[
              { id: 'impact-concepts', label: 'workspaces.delete.concepts', value: formatNumber(impact.concepts + impact.descendants) },
              { id: 'impact-relationships', label: 'workspaces.delete.relationships', value: formatNumber(impact.relations) },
              { id: 'impact-properties', label: 'workspaces.delete.properties', value: formatNumber(impact.attributes) },
              { id: 'impact-proposals', label: 'workspaces.delete.proposals', value: formatNumber(impact.cascadedProposals) },
            ]}
          />
          <b>{t('common.impact.approval')}</b>
          <PropertyList rows={[{ id: 'approval-owner', label: 'common.impact.owner', value: t('common.impact.owners', { name: item.name }) }]} />
        </>
      ) : refusal ? null : (
        <div className="ps-block" style={{ height: '120px' }}></div>
      )}
      {refusal ? (
        <p className="ps-line" role="alert">
          <b>{t('common.lead.refused')}</b> {refusal}
        </p>
      ) : null}
      <div className="in-place-actions">
        <BusyButton className="btn primary" disabled={!impact} onClick={propose}>
          {t('common.propose')}
        </BusyButton>
        <button className="btn" onClick={onCancel}>
          {t('common.cancel')}
        </button>
      </div>
    </section>
  );
}

const refusalText = (err: unknown): string => (err instanceof ApiError ? err.problem.detail || err.problem.title : (err as Error).message);
