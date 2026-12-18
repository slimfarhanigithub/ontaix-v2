/**
 * The panel of a concept (D-188), one component in two places: Details in the inspector, and the
 * card beside a concept the pointer rests on, read only. The title block holds the kind, the name,
 * the status and, in the inspector, the ⋯ menu with every action on the concept. Then its definition,
 * or No definition, with Add or Edit definition; the domain product and its version; and its sections,
 * each from the wave its server side exists in: Properties and Relationships, each with its `+`, and
 * Evidence. A click on the heading of a section folds it, and the panel remembers it. A click on an
 * approved property row or a relationship row opens its form on it, in place. Delete shows its impact in place,
 * then confirms.
 */
import { useEffect, useState, type FormEvent, type ReactNode } from 'react';

import { confirmDialog } from '../admin/actions';
import { failed } from '../admin/adminData';
import { canDeleteFromDrawer, conceptDeletion } from '../admin/conceptDeletion';
import { api } from '../api/client';
import { ApiError, type AttributeType, type ChangeDraft, type ConceptEvidence, type DeletionImpact, type Proposal } from '../api/types';
import { ancestorsOf, descendantsOf } from '../canvas/lineage';
import type { Attr, Link, Node } from '../canvas/types';
import { formatDate, formatNumber, t } from '../i18n/i18n';
import { BusyButton, useDelayed } from '../shell/busy';
import { useStore } from '../shell/dom';
import { MoreMenu } from '../shell/MoreMenu';
import { store } from '../store/store';
import { PropertyList } from '../ui/PropertyList';
import { StatusBadge } from '../ui/StatusBadge';
import { conceptMenuItems } from './conceptMenu';
import { openTab, toggleSection, useModelUi, type ConceptSection } from './modelUi';
import { EvidenceLine, OriginLine, originText } from './provenance';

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
        <span>{t('model.details.concept')}</span>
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
      {n.kind === 'concept' ? <Definition n={n} readOnly={readOnly} /> : null}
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
        <Section
          id="properties"
          title={t('model.concept.properties')}
          count={n.attrs.length}
          folded={isFolded('properties')}
          readOnly={readOnly}
          add={!readOnly && canDeleteFromDrawer(n) ? { label: t('model.concept.addProperty'), form: (close) => <PropertyForm n={n} onClose={close} /> } : undefined}
        >
          {n.attrs.map((a) => (
            <PropertyRow key={a.sid || a.name} n={n} a={a} editable={!readOnly && canDeleteFromDrawer(n) && canEditProperty(a)} />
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
          <RelationshipRow key={`${l.a.id}-${l.label}-${l.b.id}`} n={n} l={l} editable={!readOnly && canDeleteFromDrawer(n) && canEditRelationship(l)} />
        ))}
      </Section>
      {n.kind === 'concept' && n.sid ? (
        <Section id="evidence" title={t('model.concept.evidence')} folded={isFolded('evidence')} readOnly={readOnly}>
          <EvidenceRows conceptId={n.sid} />
        </Section>
      ) : null}
    </div>
  );
}

/**
 * The definition of the concept, or No definition, never a drafted or invented one; in the
 * inspector, Add definition or Edit definition opens a field in place that proposes the change.
 * An emptied field proposes to clear it. The definition changes on approval only.
 */
function Definition({ n, readOnly }: { n: Node; readOnly: boolean }) {
  const [editing, setEditing] = useState(false);
  const definition = n.definition ?? null;
  return (
    <div className="cp-definition-block">
      <p className={definition ? 'cp-definition' : 'cp-definition cp-none'} data-testid="concept-definition">
        {definition ?? t('model.concept.noDefinition')}
      </p>
      {!readOnly && canDeleteFromDrawer(n) ? (
        editing ? (
          <DefinitionForm n={n} onClose={() => setEditing(false)} />
        ) : (
          <button type="button" className="cp-link" onClick={() => setEditing(true)}>
            {t(definition ? 'model.concept.editDefinition' : 'model.concept.addDefinition')}
          </button>
        )
      ) : null}
    </div>
  );
}

/** The maximum length of a definition. */
const DEFINITION_MAX = 2000;

function DefinitionForm({ n, onClose }: { n: Node; onClose: () => void }) {
  const [text, setText] = useState(n.definition ?? '');
  const next = text.trim() || null;
  const changed = next !== (n.definition ?? null);
  const propose = async (e?: FormEvent) => {
    e?.preventDefault();
    if (!changed || !n.sid) return;
    const p = await store.propose({ type: 'change', changeKind: 'edit_definition', payload: { conceptId: n.sid, definition: next } });
    if (p) onClose();
  };
  return (
    <form className="in-place cp-form" data-testid="definition-form" onSubmit={(e) => void propose(e)}>
      <div className="field">
        <label htmlFor="cpDefinition">{t('model.form.definition')}</label>
        <textarea id="cpDefinition" value={text} maxLength={DEFINITION_MAX} rows={4} autoFocus onChange={(e) => setText(e.target.value)} />
      </div>
      <div className="in-place-actions">
        <BusyButton type="button" className="btn primary" disabled={!changed} onClick={() => propose()}>
          {t('common.propose')}
        </BusyButton>
        <button type="button" className="btn" onClick={onClose}>
          {t('common.cancel')}
        </button>
      </div>
    </form>
  );
}

/** The types a declared property takes; a reference is a relationship, never a property. */
const PROPERTY_TYPES: Exclude<AttributeType, 'ref'>[] = ['text', 'number', 'date', 'id'];

/** A property declared by hand: its name and its type; it has no data behind it until a binding fills it. */
function PropertyForm({ n, onClose }: { n: Node; onClose: () => void }) {
  const [name, setName] = useState('');
  const [type, setType] = useState<Exclude<AttributeType, 'ref'>>('text');
  const ready = !!name.trim() && !!n.sid;
  const propose = async (e?: FormEvent) => {
    e?.preventDefault();
    if (!ready || !n.sid) return;
    const p = await store.propose({ type: 'attr', conceptId: n.sid, name: name.trim(), attributeType: type });
    if (p) onClose();
  };
  return (
    <form className="in-place cp-form" data-testid="property-form" onSubmit={(e) => void propose(e)}>
      <div className="field">
        <label htmlFor="cpPropertyName">{t('common.field.name')}</label>
        <input id="cpPropertyName" value={name} maxLength={80} autoFocus onChange={(e) => setName(e.target.value)} />
      </div>
      <div className="field">
        <label htmlFor="cpPropertyType">{t('common.column.type')}</label>
        <select id="cpPropertyType" value={type} onChange={(e) => setType(e.target.value as Exclude<AttributeType, 'ref'>)}>
          {PROPERTY_TYPES.map((x) => (
            <option key={x} value={x}>
              {t(`model.form.type.${x}`)}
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

/** Only an approved property changes: one still proposed is decided as its own proposal. */
const canEditProperty = (a: Attr): boolean => a.state === 'approved' && !!a.sid;

/** A property of the concept: its name, and in the inspector a click that opens its form in place. */
function PropertyRow({ n, a, editable }: { n: Node; a: Attr; editable: boolean }) {
  const [open, setOpen] = useState(false);
  if (!editable) return <li>{a.name}</li>;
  return (
    <li>
      <button type="button" className="cp-row-open" aria-expanded={open} onClick={() => setOpen((o) => !o)}>
        {a.name}
      </button>
      {open ? <PropertyEditForm n={n} a={a} onClose={() => setOpen(false)} /> : null}
    </li>
  );
}

/**
 * The property form on an existing property: its name, and its type, which only a declared
 * property changes; a property read from a source or taught shows its type as text. Propose sends
 * what changed as an `edit_property`, Remove property sends a `remove_property`; nothing changes
 * before an Owner approves. A name the concept holds is said beside Name; a property in use stays
 * in the form with its uses and Open to Changes.
 */
function PropertyEditForm({ n, a, onClose }: { n: Node; a: Attr; onClose: () => void }) {
  const [name, setName] = useState(a.name);
  const [type, setType] = useState(a.type);
  const [nameError, setNameError] = useState<string | null>(null);
  const [uses, setUses] = useState<string[] | null>(null);
  const attributeId = a.sid as string;
  const nextName = name.trim();
  const nameChanged = !!nextName && nextName.toLowerCase() !== a.name.toLowerCase();
  const typeChanged = !!a.declared && type !== a.type;
  const changed = !!nextName && (nameChanged || typeChanged);
  const send = async (draft: ChangeDraft) => {
    try {
      await api.createProposal(draft);
      onClose();
    } catch (err) {
      if (!(err instanceof ApiError)) throw err;
      if (err.status === 409 && err.problem.code === 'property_in_use') setUses(useIds(err.problem.errors ?? []));
      else if (err.status === 409 && err.problem.code === 'duplicate_label') {
        setNameError(t('model.property.nameTaken', { name: nextName.toLowerCase(), concept: n.label }));
        document.getElementById(nameId)?.focus();
      } else store.refused(err);
    }
  };
  const propose = (e?: FormEvent) => {
    e?.preventDefault();
    if (!changed) return Promise.resolve();
    return send({
      type: 'change',
      changeKind: 'edit_property',
      payload: { attributeId, ...(nameChanged ? { propertyName: nextName } : {}), ...(typeChanged ? { attributeType: declaredType(type) } : {}) },
    });
  };
  const nameId = `cpPropertyName-${n.id}-${attributeId}`;
  const typeId = `cpPropertyType-${n.id}-${attributeId}`;
  const errorId = `${nameId}-error`;
  return (
    <form className="in-place cp-form" data-testid="property-edit-form" onSubmit={(e) => void propose(e)}>
      <div className="field">
        <label htmlFor={nameId}>{t('common.field.name')}</label>
        <input
          id={nameId}
          value={name}
          maxLength={80}
          autoFocus
          aria-invalid={nameError ? 'true' : undefined}
          aria-describedby={nameError ? errorId : undefined}
          onChange={(e) => {
            setName(e.target.value);
            setNameError(null);
          }}
        />
        {nameError ? (
          <span className="field-error" id={errorId}>
            {nameError}
          </span>
        ) : null}
      </div>
      {a.declared ? (
        <div className="field">
          <label htmlFor={typeId}>{t('common.column.type')}</label>
          <select id={typeId} value={type} onChange={(e) => setType(e.target.value)}>
            {PROPERTY_TYPES.map((x) => (
              <option key={x} value={x}>
                {t(`model.form.type.${x}`)}
              </option>
            ))}
          </select>
        </div>
      ) : (
        <div className="field" role="group" aria-labelledby={typeId}>
          <span className="cp-label" id={typeId}>
            {t('common.column.type')}
          </span>
          <span className="cp-value" data-testid="property-type">
            {typeName(a.type)}
          </span>
        </div>
      )}
      {uses ? (
        <div className="mc-stale cp-in-use" data-testid="property-in-use">
          <p>{t('model.property.inUse', { property: a.name })}</p>
          <ul>
            {uses.map((id) => (
              <PropertyUse key={id} proposalId={id} />
            ))}
          </ul>
        </div>
      ) : null}
      <div className="in-place-actions">
        <BusyButton type="button" className="btn danger cp-delete" onClick={() => send({ type: 'change', changeKind: 'remove_property', payload: { attributeId } })}>
          {t('model.property.remove')}
        </BusyButton>
        <BusyButton type="button" className="btn primary" disabled={!changed} onClick={() => propose()}>
          {t('common.propose')}
        </BusyButton>
        <button type="button" className="btn" onClick={onClose}>
          {t('common.cancel')}
        </button>
      </div>
    </form>
  );
}

/** The proposals a `property_in_use` refusal names, from the `proposal:{id}` of each entry; its message is never shown. */
function useIds(errors: { field: string }[]): string[] {
  const PREFIX = 'proposal:';
  return errors.filter((e) => e.field.startsWith(PREFIX)).map((e) => e.field.slice(PREFIX.length));
}

/**
 * One use of a property in its form: the open proposal that changes it, named from the proposal
 * and the catalogue (`Property change · {property}`, `Property removal · {property}`), read by its id
 * when the Studio does not hold it, and Open to its card in Changes. A use that cannot be read as a
 * property change shows no line.
 */
function PropertyUse({ proposalId }: { proposalId: string }) {
  const st = useStore();
  const held = st.ui.proposals.find((p) => p.id === proposalId) ?? null;
  const [read, setRead] = useState<Proposal | null>(null);
  useEffect(() => {
    if (held) return;
    let live = true;
    api.getProposal(proposalId).then(
      (p) => {
        if (live) setRead(p);
      },
      () => undefined,
    );
    return () => {
      live = false;
    };
  }, [proposalId, held]);
  const change = (held ?? read)?.change;
  if (!change || (change.kind !== 'edit_property' && change.kind !== 'remove_property')) return null;
  const text = t(change.kind === 'remove_property' ? 'model.property.use.removal' : 'model.property.use.change', { property: change.before.name });
  const open = () => {
    openTab('changes');
    setTimeout(() => document.querySelector(`[data-testid="proposal-card"][data-proposal-id="${proposalId}"]`)?.scrollIntoView?.({ block: 'nearest' }), 0);
  };
  return (
    <li>
      <span className="cp-use">{text}</span>
      <button type="button" className="cp-link" onClick={open}>
        {t('common.open')}
      </button>
    </li>
  );
}

/** The type the select of a declared property holds, one of PROPERTY_TYPES. */
const declaredType = (type: string): Exclude<AttributeType, 'ref'> => PROPERTY_TYPES.find((x) => x === type) ?? 'text';

const TYPE_NAMES: readonly AttributeType[] = ['id', 'text', 'number', 'date', 'ref'];

/** The catalogue's name of a type of property; a type the catalogue does not name reads `—`. */
function typeName(type: string): string {
  const known = TYPE_NAMES.find((x) => x === type);
  return known ? t(`model.form.type.${known}`) : '—';
}

/**
 * The proposals that created or changed the concept, newest first, each with its origin line, what
 * became of it once decided, and its evidence, read again when the proposals change. A list the API
 * refuses shows no rows.
 */
function EvidenceRows({ conceptId }: { conceptId: string }) {
  const st = useStore();
  const [rows, setRows] = useState<ConceptEvidence[]>([]);
  const revision = st.ui.proposals.length;
  useEffect(() => {
    let live = true;
    api.listConceptEvidence(conceptId).then(
      (page) => {
        if (live) setRows(page.items);
      },
      () => {
        if (live) setRows([]);
      },
    );
    return () => {
      live = false;
    };
  }, [conceptId, revision]);
  return (
    <>
      {rows.map((r) => (
        <li key={r.proposalId} className="cp-evidence">
          <EvidenceOrigin row={r} />
          <EvidenceLine evidence={r.evidence} />
        </li>
      ))}
    </>
  );
}

/**
 * The origin line of a proposal, then what became of it: `Approved {date}` or `Rejected {date}`
 * once decided, nothing while it is open. A model's draft reads `Drafted by AI · Approved {date}`.
 */
function EvidenceOrigin({ row }: { row: ConceptEvidence }) {
  const origin = originText(row.draftedBy, row.proposer, row.evidence);
  const outcome = outcomeText(row);
  if (!origin && !outcome) return null;
  return (
    <div className="cp-origin">
      <OriginLine draftedBy={row.draftedBy} proposer={row.proposer} evidence={row.evidence} />
      {outcome ? <span className="mc-outcome">{origin ? ` · ${outcome}` : outcome}</span> : null}
    </div>
  );
}

function outcomeText(row: ConceptEvidence): string | null {
  if (!row.decidedAt) return null;
  if (row.state === 'approved') return t('model.evidence.approvedOn', { date: formatDate(row.decidedAt) });
  if (row.state === 'rejected') return t('model.evidence.rejectedOn', { date: formatDate(row.decidedAt) });
  return null;
}

interface SectionProps {
  id: ConceptSection;
  title: string;
  /** Absent for a section whose heading carries no count. */
  count?: number;
  folded: boolean;
  readOnly: boolean;
  /** The `+` of the section and the form it opens in place. */
  add?: { label: string; form: (close: () => void) => ReactNode };
  children: ReactNode;
}

/** A section of the panel: its heading folds it; its `+` opens its form in place, under the heading. */
function Section({ id, title, count, folded, readOnly, add, children }: SectionProps) {
  const [adding, setAdding] = useState(false);
  const head =
    count === undefined ? (
      title
    ) : (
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

/** A clash leaves through the resolution of its conflict, and a line the server does not know yet cannot be changed. */
const canEditRelationship = (l: Link): boolean => l.kind !== 'clash' && !!l.sid && !l.pending;

/** A relationship of the concept: its words, and in the inspector a click that opens its form in place. */
function RelationshipRow({ n, l, editable }: { n: Node; l: Link; editable: boolean }) {
  const [open, setOpen] = useState(false);
  const words = `${l.a.label} ${l.label} ${l.b.label}`;
  if (!editable) return <li>{words}</li>;
  return (
    <li>
      <button type="button" className="cp-row-open" aria-expanded={open} onClick={() => setOpen((o) => !o)}>
        {words}
      </button>
      {open ? <RelationshipEditForm n={n} l={l} onClose={() => setOpen(false)} /> : null}
    </li>
  );
}

/**
 * The relationship form on an existing relationship: its action changes, the concept it goes to is
 * shown and stays. Propose sends the new action, and Delete relationship its removal, each as a
 * proposal through the relationship's own API.
 */
function RelationshipEditForm({ n, l, onClose }: { n: Node; l: Link; onClose: () => void }) {
  const [action, setAction] = useState(l.label);
  const next = action.trim();
  const changed = !!next && next !== l.label;
  const send = async (call: () => Promise<Proposal>) => {
    try {
      await call();
      onClose();
    } catch (err) {
      if (err instanceof ApiError) store.refused(err);
      else throw err;
    }
  };
  const sid = l.sid as string;
  const propose = (e?: FormEvent) => {
    e?.preventDefault();
    if (!changed) return Promise.resolve();
    return send(() => api.proposeEditRelation(sid, { action: next }));
  };
  const fieldId = `cpAction-${n.id}-${l.sid}`;
  const toId = `cpTo-${n.id}-${l.sid}`;
  return (
    <form className="in-place cp-form" data-testid="relationship-form" onSubmit={(e) => void propose(e)}>
      <div className="field">
        <label htmlFor={fieldId}>{t('model.form.action')}</label>
        <input id={fieldId} value={action} maxLength={60} autoFocus onChange={(e) => setAction(e.target.value)} />
      </div>
      <div className="field">
        <label htmlFor={toId}>{t('model.form.to')}</label>
        <select id={toId} value={l.b.sid ?? ''} disabled>
          <option value={l.b.sid ?? ''}>{l.b.label}</option>
        </select>
      </div>
      <div className="in-place-actions">
        <BusyButton type="button" className="btn danger cp-delete" onClick={() => send(() => api.proposeRemoveRelation(sid))}>
          {t('shell.link.deleteRelation')}
        </BusyButton>
        <BusyButton type="button" className="btn primary" disabled={!changed} onClick={() => propose()}>
          {t('common.propose')}
        </BusyButton>
        <button type="button" className="btn" onClick={onClose}>
          {t('common.cancel')}
        </button>
      </div>
    </form>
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
