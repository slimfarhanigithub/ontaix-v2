/**
 * The Model of an ontology (B-10), in the editor pattern: the toolbar, then the canvas of v1 edge
 * to edge with its proposal bar, its two small boxes and the card of a concept; one inspector at
 * the right with Details (the ontology and its domain products, or the concept selected) and
 * Changes (the proposals waiting for a decision). Import in the header, the key I and a file
 * dropped on the canvas open the Import page. The bar proposes changes to the open ontology.
 */
import { useEffect, useLayoutEffect, useRef, type DragEvent } from 'react';
import { useNavigate, useParams } from 'react-router';

import { openExport } from '../admin/ExportDialog';
import type { Company } from '../canvas/types';
import { NotFound } from '../frame/AccessPages';
import { Inspector, useOpenInspector } from '../frame/Inspector';
import { t } from '../i18n/i18n';
import { NewBox, LinkBox } from '../shell/Boxes';
import { CanvasView } from '../shell/CanvasView';
import { useStore } from '../shell/dom';
import { isEditable } from '../shell/useKeyboard';
import { TeachBar } from '../shell/TeachBar';
import { store } from '../store/store';
import { Page } from '../ui/Page';
import type { PageState } from '../ui/PageState';
import { StatusBadge } from '../ui/StatusBadge';
import { ConceptCard } from './ConceptCard';
import { emptyBlockTop } from './emptyModelPlace';
import { invalidate, refusedWith, useOntology } from './data';
import { toggleFullScreen } from './fullScreen';
import { handOver } from './ImportPage';
import { ModelInspector } from './ModelInspector';
import { closePopover, togglePopover } from './modelUi';
import { ModelToolbar } from './ModelToolbar';
import { itemPath, workspacePath, WORKSPACES_PATH } from './paths';
import { statusOf } from './status';
import { showOnly } from './toolbarMenus';

export function ModelPage() {
  const { workspaceId = '', itemId = '' } = useParams();
  const navigate = useNavigate();
  const st = useStore();
  const ontology = useOntology(itemId, true);
  const company = st.s.companies.find((c) => c.sid === itemId) ?? null;
  const importPage = itemPath(workspaceId, itemId, 'import');
  useEffect(() => {
    if (!company) return;
    store.setActive(company);
    showOnly(company);
  }, [company, st.s.companies.length]);
  // A concept selected on the canvas opens the inspector where it is a sheet.
  const openInspector = useOpenInspector();
  useEffect(() => {
    if (st.ui.drawerNode) openInspector();
  }, [st.ui.drawerNode, st.ui.drawerSeq, openInspector]);
  const ready = ontology.status === 'ready' && st.ui.status === 'ready';
  useModelKeys(ready, () => void navigate(importPage));

  const refused = refusedWith(ontology);
  if (refused === 404) return <NotFound firstArea={{ name: t('workspaces.title'), path: WORKSPACES_PATH }} />;
  const item = ontology.status === 'ready' ? ontology.value.item : null;
  let state: PageState;
  if (refused === 403) state = { kind: 'no-permission', what: { key: 'state.noPermission.page', params: { page: t('model.title') } }, grantedBy: { key: 'state.noPermission.admins' } };
  else if (ontology.status === 'error' || st.ui.status === 'error')
    state = {
      kind: 'error',
      failed: { key: 'state.failed', params: { page: t('model.failed') } },
      reference: null,
      onRetry: () => {
        invalidate(`ontology:${itemId}`);
        void store.reloadScene();
      },
    };
  else if (!ready) state = { kind: 'loading' };
  else state = { kind: 'ready' };

  const drop = (e: DragEvent) => {
    e.preventDefault();
    const file = e.dataTransfer?.files?.[0];
    if (!file) return;
    handOver(file, importPage);
    void navigate(importPage);
  };

  const page = (
    <Page
      id="B-10"
      crumbs={item ? [{ label: item.workspaceName, to: workspacePath(workspaceId) }, { label: item.name }] : []}
      title={t('model.title')}
      status={item ? <StatusBadge status={statusOf(item.status)} /> : undefined}
      state={state}
      skeleton={<ModelSkeleton />}
      actions={
        <>
          <button className="btn" aria-keyshortcuts="I" onClick={() => void navigate(importPage)}>
            {t('model.import')}
          </button>
          <button className="btn" onClick={() => openExport()}>
            {t('model.export')}
          </button>
        </>
      }
    >
      <div className="editor" data-testid="editor">
        <ModelToolbar open={company} />
        {st.ui.languageModelDown ? (
          <p className="state-line" role="status" data-testid="model-unavailable">
            {t('state.unavailable.languageModel')}
          </p>
        ) : null}
        <div className="editor-picture" data-testid="editor-picture" onDragOver={(e) => e.preventDefault()} onDrop={drop}>
          <CanvasView />
          {company && !hasConcepts(st.s.nodes, company) ? (
            <EmptyModel docked={st.s.companies.filter((c) => !c.hidden).length > 1} onImport={() => void navigate(importPage)} />
          ) : null}
          <TeachBar />
          <NewBox />
          <LinkBox />
          <ConceptCard />
        </div>
      </div>
      {ontology.status === 'ready' ? (
        <Inspector>
          <ModelInspector ontology={ontology.value} company={company} />
        </Inspector>
      ) : null}
    </Page>
  );
  // The content of a page is drawn once it is ready; its skeleton fills the inspector while it loads.
  return state.kind === 'loading' ? (
    <>
      {page}
      <Inspector>
        <InspectorSkeleton />
      </Inspector>
    </>
  ) : (
    page
  );
}

const hasConcepts = (nodes: { kind: string; company: Company | null; dying?: unknown }[], c: Company): boolean =>
  nodes.some((n) => n.kind === 'concept' && n.company === c && !n.dying);

/** The toolbar with grey pills and the canvas in grey while the model loads. */
function ModelSkeleton() {
  return (
    <div className="editor">
      <div className="editor-toolbar">
        <span className="ps-pill"></span>
        <span className="ps-pill"></span>
        <span className="tb-spacer"></span>
        <span className="ps-pill"></span>
        <span className="ps-pill"></span>
      </div>
      <div className="editor-picture ps-block ps-canvas"></div>
    </div>
  );
}

/** The tabs, the title and the property rows of the inspector in grey while the model loads. */
function InspectorSkeleton() {
  return (
    <div className="inspector-skeleton" data-testid="inspector-skeleton" aria-hidden="true">
      <div className="ps-block"></div>
      <div className="ps-block tall"></div>
      <div className="ps-block"></div>
      <div className="ps-block"></div>
      <div className="ps-block"></div>
    </div>
  );
}

/**
 * No concepts yet: what to do, 96 px from the top of the canvas, or under or above the name of the
 * empty ontology at the centre when 96 px would cover it (`emptyBlockTop`); the bar stays. With
 * several ontologies shown it docks at the bottom centre of the canvas instead, 16 px above the
 * proposal bar and as wide as it, so it covers none of the names over the ontologies.
 */
function EmptyModel({ docked, onImport }: { docked: boolean; onImport: () => void }) {
  const own = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const el = own.current;
    const picture = el?.parentElement;
    const bar = picture?.querySelector<HTMLElement>('[data-testid="proposal-bar"]');
    if (!el || !picture || !bar) return;
    // The bar grows when its history opens: the block follows its top edge, or keeps clear of the name.
    const place = () => {
      const p = picture.getBoundingClientRect();
      if (docked) {
        el.style.removeProperty('top');
        el.style.bottom = `${p.bottom - bar.getBoundingClientRect().top + DOCK_GAP}px`;
      } else {
        el.style.removeProperty('bottom');
        el.style.top = `${emptyBlockTop(p.height, el.getBoundingClientRect().height, bar.getBoundingClientRect().top - p.top)}px`;
      }
    };
    place();
    if (typeof ResizeObserver === 'undefined') return;
    const watch = new ResizeObserver(place);
    watch.observe(bar);
    watch.observe(picture);
    return () => watch.disconnect();
  }, [docked]);
  return (
    <div ref={own} className={docked ? 'ps-centre model-empty docked' : 'ps-centre model-empty'} data-testid="model-empty">
      <h2 className="ps-title">{t('model.empty.title')}</h2>
      <p className="ps-sentence">{t('model.empty.sentence')}</p>
      <button className="btn primary" onClick={onImport}>
        {t('model.import')}
      </button>
    </div>
  );
}

/** The room between the docked No concepts and the proposal bar, in pixels. */
const DOCK_GAP = 16;

/**
 * The keys of the Model: A arranges, I opens Import, D the Domains menu, L the Legend, F the full
 * screen of the picture. S does nothing: animation is one switch of the organization, in the Admin
 * portal. A letter does nothing while the focus is in a field, while Ctrl, Alt or Meta is held, or
 * while a dialog is open. Escape closes an open menu of the toolbar, else the canvas's own surfaces.
 */
function useModelKeys(active: boolean, openImport: () => void): void {
  useEffect(() => {
    if (!active) return;
    const onKey = (e: KeyboardEvent) => {
      if (store.ui.dialogs.length) return;
      if (e.key === 'Escape') {
        if (!closePopover()) store.escape();
        return;
      }
      if (e.ctrlKey || e.altKey || e.metaKey || isEditable(e.target)) return;
      const key = e.key.toLowerCase();
      if (key === 'a') store.arrange();
      else if (key === 'i') openImport();
      else if (key === 'd') togglePopover('domains');
      else if (key === 'l') togglePopover('legend');
      else if (key === 'f') toggleFullScreen();
    };
    addEventListener('keydown', onKey);
    return () => removeEventListener('keydown', onKey);
    // The import address changes with the page, and the listener is set again with it.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active]);
}
