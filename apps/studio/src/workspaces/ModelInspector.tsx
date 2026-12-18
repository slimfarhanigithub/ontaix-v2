/**
 * The inspector of the Model: two tabs. Details shows the concept selected on the canvas, as the
 * drawer of v1 does, with its ⋯ menu; with nothing selected, the ontology, its figures and its
 * domain products, each with its ⋯ menu. Changes holds the proposals and their decisions.
 * Selecting a concept opens Details.
 */
import { useEffect } from 'react';

import { deleteDomainDialog, editDomainDialog } from '../admin/actions';
import { RowActions } from '../admin/RowActions';
import type { Ontology } from '../api/types';
import type { Company } from '../canvas/types';
import { themedColour } from '../design/tokens';
import { formatDateTime, formatNumber, t } from '../i18n/i18n';
import { useStore } from '../shell/dom';
import { Drawer } from '../shell/Drawer';
import { Changes } from '../shell/Panel';
import { PropertyList } from '../ui/PropertyList';
import { StatusBadge } from '../ui/StatusBadge';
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
    ['changes', t('model.tab.changes'), st.ui.proposals.length],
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
          >
            {label}
            {count !== null ? <span className="insp-count">{formatNumber(count)}</span> : null}
          </button>
        ))}
      </div>
      <div role="tabpanel" id={`inspector-panel-${tab}`} aria-labelledby={`inspector-tab-${tab}`} className="insp-panel">
        {tab === 'changes' ? (
          <div className="panel embedded">
            <Changes />
          </div>
        ) : node ? (
          <Drawer />
        ) : (
          <OntologyDetails ontology={ontology} company={company} />
        )}
      </div>
    </div>
  );
}

/** The ontology: its facts, counted on the model as it stands, and its domain products. */
function OntologyDetails({ ontology, company }: { ontology: Ontology; company: Company | null }) {
  const st = useStore();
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
                  <span>{d.owner}</span>
                </div>
                <span className="domain-version">{t('model.domain.version', { version: d.version.toFixed(1) })}</span>
                <StatusBadge status="draft" />
                <RowActions
                  id={`domain-${d.key}`}
                  items={[
                    { label: t('catalog.action.rename'), icon: 'rename', group: 1, disabled: !td, attrs: { 'data-action': 'rename' }, act: () => td && editDomainDialog(td) },
                    { label: t('catalog.action.changeColour'), icon: 'edit', group: 1, disabled: !td, attrs: { 'data-action': 'colour' }, act: () => td && editDomainDialog(td) },
                    { label: t('catalog.action.delete'), icon: 'delete', group: 2, danger: true, attrs: { 'data-action': 'delete' }, act: () => deleteDomainDialog(d) },
                  ]}
                />
              </li>
            );
          })}
        </ul>
      </section>
    </>
  );
}
