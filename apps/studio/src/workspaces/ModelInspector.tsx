/**
 * The inspector of the Model: two tabs. Details shows the concept selected on the canvas in the
 * panel of a concept, with its ⋯ menu; with nothing selected, the ontology, its figures and its
 * domain products, each with its ⋯ menu, and Add domain product, a form in place that proposes
 * one. Changes holds the proposals and their decisions. Selecting a concept opens Details.
 */
import { useEffect, useState, type FormEvent } from 'react';

import { deleteDomainDialog, editDomainDialog } from '../admin/actions';
import { attempt } from '../admin/adminData';
import { RowActions } from '../admin/RowActions';
import { api } from '../api/client';
import type { Ontology } from '../api/types';
import { NEUTRAL, PALETTE } from '../canvas/constants';
import type { Company } from '../canvas/types';
import { themedColour } from '../design/tokens';
import { formatDateTime, formatNumber, t } from '../i18n/i18n';
import { BusyButton } from '../shell/busy';
import { useStore } from '../shell/dom';
import { store } from '../store/store';
import { PropertyList } from '../ui/PropertyList';
import { StatusBadge } from '../ui/StatusBadge';
import { ConceptPanel } from './ConceptPanel';
import { ModelChanges } from './ModelChanges';
import { openTab, useModelUi, type ModelTab } from './modelUi';
import { statusOf } from './status';

export function ModelInspector({ ontology, company }: { ontology: Ontology; company: Company | null }) {
  const st = useStore();
  const { tab } = useModelUi();
  const node = st.ui.drawerNode;
  useEffect(() => {
    if (node) openTab('details');
  }, [node, st.ui.drawerSeq]);
  const tabs: [ModelTab, string, number | null][] = [
    ['details', t('model.tab.details'), null],
    ['changes', t('model.tab.changes'), st.ui.proposalStatus === 'error' ? null : st.ui.proposals.length],
  ];
  return (
    <div className="model-inspector">
      <div className="insp-tabs" role="tablist" aria-label={t('model.tabs.label')}>
        {tabs.map(([id, label, count]) => (
          <button
            key={id}
            role="tab"
            id={`inspector-tab-${id}`}
            data-testid={`inspector-tab-${id}`}
            aria-selected={tab === id}
            aria-controls={`inspector-panel-${id}`}
            tabIndex={tab === id ? 0 : -1}
            onClick={() => openTab(id)}
            onKeyDown={(e) => {
              if (e.altKey || e.ctrlKey || e.metaKey) return;
              let next: ModelTab;
              if (e.key === 'Home') next = 'details';
              else if (e.key === 'End') next = 'changes';
              else if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') next = id === 'details' ? 'changes' : 'details';
              else return;
              e.preventDefault();
              openTab(next);
              document.getElementById(`inspector-tab-${next}`)?.focus();
            }}
          >
            {label}
            {count !== null ? <span className="insp-count">{formatNumber(count)}</span> : null}
          </button>
        ))}
      </div>
      <div role="tabpanel" id={`inspector-panel-${tab}`} aria-labelledby={`inspector-tab-${tab}`} className="insp-panel">
        {tab === 'changes' ? <ModelChanges /> : node ? <ConceptPanel key={node.id} n={node} /> : <OntologyDetails ontology={ontology} company={company} />}
      </div>
    </div>
  );
}

/** The ontology: its facts, counted on the model as it stands, and its domain products. */
function OntologyDetails({ ontology, company }: { ontology: Ontology; company: Company | null }) {
  const st = useStore();
  const [adding, setAdding] = useState(false);
  const { item } = ontology;
  const s = st.s;
  const concepts = s.nodes.filter((n) => n.kind === 'concept' && n.company === company && !n.dying && !n.pending);
  const ids = new Set(concepts);
  const relationships = s.links.filter((l) => l.kind !== 'bind' && !l.dying && !l.pending && (ids.has(l.a) || ids.has(l.b))).length;
  const products = company ? company.domains.filter((d) => !!d.sid) : [];
  const tenant = (key: string) => st.ui.domains.find((x) => x.key === key);
  return (
    <>
      <div className="insp-title">
        <span>{t('model.details.ontology')}</span>
        <h2>{item.name}</h2>
      </div>
      <PropertyList
        rows={[
          { id: 'type', label: 'common.column.type', value: t('workspaces.type.ontology') },
          { id: 'status', label: 'common.column.status', value: <StatusBadge status={statusOf(item.status)} /> },
          { id: 'concepts', label: 'model.property.concepts', value: formatNumber(concepts.length) },
          { id: 'relationships', label: 'model.property.relationships', value: formatNumber(relationships) },
          { id: 'modified', label: 'common.column.modified', value: formatDateTime(item.updatedAt) },
        ]}
      />
      <section className="insp-section" data-testid="inspector-section-domain-products">
        <h3 className="section-title">
          {t('model.details.domainProducts')} <span className="insp-count">{formatNumber(products.length)}</span>
        </h3>
        <ul className="domain-rows">
          {products.map((d) => {
            const td = tenant(d.key);
            return (
              <li key={d.key} data-row-id={d.sid ?? d.key}>
                <i style={{ background: themedColour(d.color) }} aria-hidden="true"></i>
                <div>
                  <b>{d.name}</b>
                </div>
                <span className="domain-version">{t('model.domain.version', { version: d.version.toFixed(1) })}</span>
                <StatusBadge status="draft" />
                <RowActions
                  id={`domain-${d.key}`}
                  items={[
                    { label: t('model.domain.rename'), icon: 'rename', group: 1, disabled: !td, attrs: { 'data-action': 'rename' }, act: () => td && editDomainDialog(td) },
                    { label: t('model.domain.colour'), icon: 'edit', group: 1, disabled: !td, attrs: { 'data-action': 'colour' }, act: () => td && editDomainDialog(td) },
                    { label: t('model.domain.delete'), icon: 'delete', group: 2, danger: true, attrs: { 'data-action': 'delete' }, act: () => deleteDomainDialog(d) },
                  ]}
                />
              </li>
            );
          })}
        </ul>
        {adding ? (
          <DomainForm onClose={() => setAdding(false)} />
        ) : (
          <button type="button" className="btn cp-add-domain" onClick={() => setAdding(true)}>
            {t('model.domain.add')}
          </button>
        )}
      </section>
    </>
  );
}

/** The first colour of the palette no domain product uses, else the neutral. */
function freeColour(): string {
  const used = new Set(store.ui.domains.map((d) => d.color.toLowerCase()));
  return (PALETTE.find((c) => !used.has(c.toLowerCase())) || NEUTRAL).toLowerCase();
}

/** Add domain product, in place under the rows: its name and its colour, then Propose (FR-MOD-12). */
function DomainForm({ onClose }: { onClose: () => void }) {
  const [name, setName] = useState('');
  const [colour, setColour] = useState(freeColour);
  const propose = async (e?: FormEvent) => {
    e?.preventDefault();
    const trimmed = name.trim();
    if (!trimmed) return;
    const p = await attempt(() => api.proposeCreateDomain({ name: trimmed, color: colour }));
    if (p) onClose();
  };
  return (
    <form className="in-place cp-form" data-testid="domain-form" onSubmit={(e) => void propose(e)}>
      <div className="field">
        <label htmlFor="dpName">{t('common.field.name')}</label>
        <input id="dpName" value={name} maxLength={60} autoFocus onChange={(e) => setName(e.target.value)} />
      </div>
      <div className="field">
        <label htmlFor="dpColour">{t('model.domain.colourField')}</label>
        <input id="dpColour" type="color" value={colour} onChange={(e) => setColour(e.target.value.toLowerCase())} />
      </div>
      <div className="in-place-actions">
        <BusyButton type="button" className="btn primary" disabled={!name.trim()} onClick={() => propose()}>
          {t('common.propose')}
        </BusyButton>
        <button type="button" className="btn" onClick={onClose}>
          {t('common.cancel')}
        </button>
      </div>
    </form>
  );
}
