/**
 * The panel of a concept (D-188), one component in two places: Details in the inspector, and the
 * card beside a concept the pointer rests on, read only. The title block holds the kind, the name,
 * the status and, in the inspector, the ⋯ menu with every action on the concept. Then its facts
 * (the definition, the domain product and its version) and its sections, each from the wave its
 * server side exists in: Properties, and Relationships with its `+`. A click on the heading of a
 * section folds it, and the panel remembers it. Delete shows its impact in place, then confirms.
 */
import { useEffect, useState, type FormEvent, type ReactNode } from 'react';

import { confirmDialog } from '../admin/actions';
import { failed } from '../admin/adminData';
import { canDeleteFromDrawer, conceptDeletion } from '../admin/conceptDeletion';
import { api } from '../api/client';
import type { DeletionImpact } from '../api/types';
import { ancestorsOf, descendantsOf } from '../canvas/lineage';
import type { Node } from '../canvas/types';
import { formatNumber, t } from '../i18n/i18n';
import { BusyButton, useDelayed } from '../shell/busy';
import { useStore } from '../shell/dom';
import { MoreMenu } from '../shell/MoreMenu';
import { store } from '../store/store';
import { PropertyList } from '../ui/PropertyList';
import { StatusBadge } from '../ui/StatusBadge';
import { conceptMenuItems } from './conceptMenu';
import { toggleSection, useModelUi, type ConceptSection } from './modelUi';

export function ConceptPanel({ n, readOnly = false }: { n: Node; readOnly?: boolean }) {
  const st = useStore();
  const { folded } = useModelUi();
  const [deleting, setDeleting] = useState(false);
  const expanding = useDelayed(!readOnly && st.ui.expanding === n);
  useLineageCaption(readOnly ? null : n);
  const s = st.s;
  const d = n.domain;
  const relationships = s.links.filter((l) => l.kind !== 'bind' && !l.dying && (l.a === n || l.b === n));
  const isFolded = (section: ConceptSection) => !readOnly && folded.has(section);
  return (
    <div className="concept-panel" data-testid="concept-panel">
      <div className="insp-title cp-title">
        <span>{t(n.kind === 'root' ? 'model.details.ontology' : 'model.details.concept')}</span>
        <div className="cp-name">
          <h2>{n.label}</h2>
          {n.kind === 'concept' ? <StatusBadge status={n.pending ? 'proposed' : 'approved'} /> : null}
          {readOnly ? null : (
            <MoreMenu
              key={n.id}
              id="drMore"
              menuId="drMoreMenu"
              label={t('common.moreActions')}
              items={conceptMenuItems(n, expanding, () => setDeleting(true))}
              waiting={expanding}
              skipAnimation={() => store.s.SKIP}
            />
          )}
        </div>
      </div>
      {n.sub ? <p className="cp-definition">{n.sub}</p> : null}
      {d ? (
        <PropertyList
          rows={[
            { id: 'domain-product', label: 'model.property.domainProduct', value: d.name },
            { id: 'version', label: 'model.property.version', value: d.version.toFixed(1) },
          ]}
        />
      ) : null}
      {deleting && !readOnly ? <DeleteImpact n={n} onClose={() => setDeleting(false)} /> : null}
      {n.kind === 'concept' ? (
        <Section id="properties" title={t('model.concept.properties')} count={n.attrs.length} folded={isFolded('properties')} readOnly={readOnly}>
          {n.attrs.map((a) => (
            <li key={a.sid || a.name}>{a.name}</li>
          ))}
        </Section>
      ) : null}
      <Section
        id="relationships"
        title={t('model.concept.relationships')}
        count={relationships.length}
        folded={isFolded('relationships')}
        readOnly={readOnly}
        add={!readOnly && canDeleteFromDrawer(n) ? { label: t('model.concept.addRelationship'), form: (close) => <RelationshipForm n={n} onClose={close} /> } : undefined}
      >
        {relationships.map((l) => (
          <li key={`${l.a.id}-${l.label}-${l.b.id}`}>{`${l.a.label} ${l.label} ${l.b.label}`}</li>
        ))}
      </Section>
    </div>
  );
}

interface SectionProps {
  id: ConceptSection;
  title: string;
  count: number;
  folded: boolean;
  readOnly: boolean;
  /** The `+` of the section and the form it opens in place. */
  add?: { label: string; form: (close: () => void) => ReactNode };
  children: ReactNode;
}

/** A section of the panel: its heading folds it; its `+` opens its form in place, under the heading. */
function Section({ id, title, count, folded, readOnly, add, children }: SectionProps) {
  const [adding, setAdding] = useState(false);
  const head = (
    <>
      {title} <span className="insp-count">{formatNumber(count)}</span>
    </>
  );
  return (
    <section className="cp-section" data-testid={`concept-section-${id}`}>
      <h3 className="section-title">
        {readOnly ? (
          <span className="cp-head">{head}</span>
        ) : (
          <button type="button" className="cp-head" aria-expanded={!folded} onClick={() => toggleSection(id)}>
            <svg viewBox="0 0 16 16" aria-hidden="true">
              <path d="M4.5 6.5L8 10l3.5-3.5" />
            </svg>
            {head}
          </button>
        )}
        {add ? (
          <button type="button" className="cp-add" aria-label={add.label} title={add.label} aria-expanded={adding} onClick={() => setAdding((a) => !a)}>
            +
          </button>
        ) : null}
      </h3>
      {adding && add ? add.form(() => setAdding(false)) : null}
      {folded ? null : <ul className="cp-rows">{children}</ul>}
    </section>
  );
}

/** A relationship from the concept, written by hand: its action and the concept it goes to. */
function RelationshipForm({ n, onClose }: { n: Node; onClose: () => void }) {
  const st = useStore();
  const targets = st.s.nodes.filter((m) => m !== n && m.kind === 'concept' && m.company === n.company && !m.dying && !!m.sid);
  const [action, setAction] = useState('');
  const [to, setTo] = useState(targets[0]?.sid ?? '');
  const target = targets.find((m) => m.sid === to);
  const ready = !!action.trim() && !!target && !!n.sid;
  const propose = async (e?: FormEvent) => {
    e?.preventDefault();
    if (!ready || !target?.sid || !n.sid) return;
    const p = await store.propose({ type: 'relation', aId: n.sid, bId: target.sid, aLabel: n.label, bLabel: target.label, action: action.trim() });
    if (p) onClose();
  };
  return (
    <form className="in-place cp-form" data-testid="relationship-form" onSubmit={(e) => void propose(e)}>
      <div className="field">
        <label htmlFor="cpAction">{t('model.form.action')}</label>
        <input id="cpAction" value={action} maxLength={60} autoFocus onChange={(e) => setAction(e.target.value)} />
      </div>
      <div className="field">
        <label htmlFor="cpTo">{t('model.form.to')}</label>
        <select id="cpTo" value={to} onChange={(e) => setTo(e.target.value)}>
          {targets.map((m) => (
            <option key={m.id} value={m.sid ?? ''}>
              {m.label}
            </option>
          ))}
        </select>
      </div>
      <div className="in-place-actions">
        <BusyButton type="button" className="btn primary" disabled={!ready} onClick={() => propose()}>
          {t('common.propose')}
        </BusyButton>
        <button type="button" className="btn" onClick={onClose}>
          {t('common.cancel')}
        </button>
      </div>
    </form>
  );
}

/**
 * The impact of deleting a concept, in place in the inspector: what leaves the model with it, as
 * the API counts it. Propose confirms with the names of its descendants, then proposes.
 */
function DeleteImpact({ n, onClose }: { n: Node; onClose: () => void }) {
  const [impact, setImpact] = useState<DeletionImpact | null>(null);
  useEffect(() => {
    let live = true;
    const companyId = n.company?.sid;
    if (!companyId || !n.sid) return;
    api.deletionImpact({ companyId, conceptIds: [n.sid] }).then(
      (i) => {
        if (live) setImpact(i);
      },
      (err: unknown) => {
        if (live) onClose();
        failed(err);
      },
    );
    return () => {
      live = false;
    };
    // The block reads the impact once, for the concept it opened on.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [n]);
  const confirm = () => {
    const { descendants, relations } = conceptDeletion(store.s, n);
    const names = descendants.map((x) => x.label).join(', ');
    const body = !descendants.length
      ? t('model.delete.bodyNoDescendants', { count: relations })
      : descendants.length === 1
        ? t('model.delete.body.one', { names, count: relations })
        : t('model.delete.body.other', { descendants: descendants.length, names, count: relations });
    confirmDialog(
      t('model.delete.title', { name: n.label }),
      body,
      t('common.propose'),
      () => {
        if (!n.sid) return;
        return store.propose({ type: 'change', changeKind: 'delete_concept', payload: { conceptId: n.sid } }).then((p) => {
          if (p) onClose();
        });
      },
      true,
    );
  };
  return (
    <section className="in-place impact" data-testid="concept-delete-impact" aria-label={t('common.impact.deleteTitle', { name: n.label })}>
      <h3 className="section-title">{t('common.impact.deleteTitle', { name: n.label })}</h3>
      {impact ? (
        <>
          <b>{t('model.delete.leaves')}</b>
          <PropertyList
            rows={[
              { id: 'impact-concepts', label: 'model.delete.concepts', value: formatNumber(impact.concepts + impact.descendants) },
              { id: 'impact-relationships', label: 'model.delete.relationships', value: formatNumber(impact.relations) },
              { id: 'impact-properties', label: 'model.delete.properties', value: formatNumber(impact.attributes) },
              { id: 'impact-proposals', label: 'model.delete.proposals', value: formatNumber(impact.cascadedProposals) },
            ]}
          />
        </>
      ) : null}
      <div className="in-place-actions">
        <button type="button" className="btn danger" disabled={!impact} onClick={confirm}>
          {t('common.propose')}
        </button>
        <button type="button" className="btn" onClick={onClose}>
          {t('common.cancel')}
        </button>
      </div>
    </section>
  );
}

/** While the lineage of the concept is on, the bar's caption says where it comes from and what grew from it. */
function useLineageCaption(n: Node | null): void {
  const st = useStore();
  const on = !!n && st.s.lineageNode === n;
  useEffect(() => {
    if (!n || !on) return;
    const anc = ancestorsOf(n);
    const desc = descendantsOf(st.s, n);
    st.caption(
      t('shell.drawer.lineageKicker', { label: n.label }),
      t('shell.drawer.lineageText', {
        chain: `${anc.length ? anc.map((a) => a.label).join(' → ') + ' → ' : ''}${n.label}`,
        descendants: desc.length ? t('shell.drawer.lineageDescendants', { n: desc.length }) : '',
      }),
    );
    // The caption follows the lineage, not every change of the store.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [n, on]);
}
