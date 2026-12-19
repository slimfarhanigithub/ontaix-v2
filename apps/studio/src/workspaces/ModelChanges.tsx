/**
 * Changes (US-022): the proposals of the open ontology waiting for a decision, oldest first, the
 * conflicts first. A card says what kind of change it is, where it came from and what it was
 * drafted from, as the server recorded them (`draftedBy`, `evidence`), what changes, and what the
 * person may do on it, as the server computed it for them (`decision`): Approve and Reject with
 * Approve branch and Edit in its ⋯; Approve disabled under four-eyes, with the line that says why;
 * or, for a person who may not decide it, the line that names who approves. Approve all (gold) and
 * Reject all act on the cards the person may decide, and are absent when there is none; a decided
 * proposal leaves the list.
 */
import { useState } from 'react';

import { confirmDialog } from '../admin/actions';
import type { AttributeType, DefinitionChange, Proposal, PropertyChange, PropertyState, ProposalDecision } from '../api/types';
import { NEUTRAL } from '../canvas/constants';
import { themedColour } from '../design/tokens';
import { useMe } from '../frame/meStore';
import { t, type MessageKey } from '../i18n/i18n';
import { BusyButton } from '../shell/busy';
import { useStore } from '../shell/dom';
import { MoreMenu, type MoreMenuItem } from '../shell/MoreMenu';
import { branchSize, rejectWithBranch } from '../shell/Panel';
import { editableFields, PendingEdit } from '../shell/PendingEdit';
import { sanitizeHtml } from '../shell/sanitize';
import { store } from '../store/store';
import { PropertyList } from '../ui/PropertyList';
import { EvidenceLine, OriginLine } from './provenance';

function canApprove(p: Proposal): boolean {
  return p.ready && !!p.decision?.canDecide && !store.ui.definitionChanged.has(p.id) && !store.ui.propertyChanged.has(p.id);
}

export function ModelChanges() {
  const st = useStore();
  const reviewed = st.ui.proposals;
  const ready = st.ui.proposalStatus === 'ready';
  const proposals = orderOf(reviewed.filter((p) => p.decision?.reason !== 'decided' && p.state !== 'approved' && p.state !== 'rejected'));
  const decidable = proposals.filter((p) => p.decision?.canDecide);
  const [editing, setEditing] = useState<string | null>(null);
  if (st.ui.proposalStatus === 'error') {
    return (
      <div className="model-changes">
        <div className="mc-empty" role="alert">
          <h3>{t('model.changes.loadFailed')}</h3>
          <BusyButton className="btn" onClick={() => st.refreshProposals()}>{t('state.retry')}</BusyButton>
        </div>
      </div>
    );
  }
  return (
    <div className="model-changes">
      {decidable.length || !proposals.length ? (
        <div className="mc-bulk">
          <BusyButton id="approveAll" className="btn gold" disabled={!ready || !decidable.some((p) => p.changeKind !== 'reset_model' && canApprove(p))} onClick={() => st.approveAll(reviewed)}>
            {t('model.changes.approveAll')}
          </BusyButton>
          <BusyButton
            id="rejectAll"
            className="btn"
            disabled={!ready || !decidable.length}
            onClick={() => confirmDialog(t('model.changes.rejectAll.title', { count: decidable.length }), t('model.changes.rejectAll.body'), t('model.changes.rejectAll'), () => st.rejectAll(reviewed), true)}
          >
            {t('model.changes.rejectAll')}
          </BusyButton>
        </div>
      ) : null}
      {proposals.length ? (
        <ul className="mc-list" id="propList" aria-label={t('model.changes.list')}>
          {proposals.map((p) => (
            <ProposalCard key={p.id} p={p} editing={editing === p.id} onEdit={(on) => setEditing(on ? p.id : null)} />
          ))}
        </ul>
      ) : (
        <div className="mc-empty" data-testid="changes-empty">
          <h3>{t('model.changes.empty.title')}</h3>
          <p>{t('model.changes.empty.sentence')}</p>
        </div>
      )}
    </div>
  );
}

function ProposalCard({ p, editing, onEdit }: { p: Proposal; editing: boolean; onEdit: (on: boolean) => void }) {
  const st = useStore();
  const me = useMe();
  const myId = me.status === 'ready' ? me.me.user.id : null;
  const decision = p.decision;
  const acts = !!decision && (decision.canDecide || decision.reason === 'four_eyes');
  const why = decision ? whyLine(decision, p, myId) : null;
  const governor = !!decision && decision.reason !== 'governor_needed' && decision.approvers.some((a) => a.kind === 'governors');
  const more: MoreMenuItem[] = [];
  const branch = decision?.canDecide ? branchSize(p) : 0;
  if (branch) more.push({ id: `branch-${p.id}`, label: t('model.proposal.approveBranch', { count: branch }), group: 1, attrs: { 'data-action': 'approve-branch' }, act: () => void store.approveBranch(p) });
  if (editableFields(p)) more.push({ id: `edit-${p.id}`, label: t('model.proposal.edit'), icon: 'edit', group: 1, attrs: { 'data-action': 'edit' }, act: () => onEdit(true) });
  return (
    <li className={'prop mc-card' + (p.ready ? '' : ' blocked')} data-testid="proposal-card" data-proposal-id={p.id}>
      <div className="mc-top">
        <i className="mc-dot" style={{ background: themedColour(p.color || NEUTRAL) }} aria-hidden="true"></i>
        <span className="mc-type">{t(typeKey(p))}</span>
        <OriginLine draftedBy={p.draftedBy} proposer={p.proposer} evidence={p.evidence} />
      </div>
      {p.heading ? <div className="mc-heading">{p.heading}</div> : null}
      {p.change?.kind === 'edit_definition' ? (
        <DefinitionChangeView change={p.change} stale={st.ui.definitionChanged.has(p.id)} />
      ) : p.change?.kind === 'edit_property' || p.change?.kind === 'remove_property' ? (
        <PropertyChangeView change={p.change} stale={st.ui.propertyChanged.has(p.id)} />
      ) : editing && editableFields(p) ? (
        <PendingEdit p={p} onDone={() => onEdit(false)} />
      ) : (
        <div className="what" dangerouslySetInnerHTML={{ __html: sanitizeHtml(p.html) }} />
      )}
      <EvidenceLine evidence={p.evidence} />
      {governor ? <div className="mc-governor">{t('model.proposal.needsGovernor')}</div> : null}
      {acts ? (
        <div className="act">
          <BusyButton className="ok btn gold" disabled={!canApprove(p)} onClick={() => store.approve(p)}>
            {t('shell.panel.approve')}
          </BusyButton>
          <BusyButton className="no btn" onClick={() => rejectWithBranch(p, (q) => store.reject(q))}>
            {t('shell.panel.reject')}
          </BusyButton>
          {more.length ? <MoreMenu id={`propMore-${p.id}`} menuId={`propMenu-${p.id}`} label={t('common.moreActions')} items={more} /> : null}
          {p.ready ? null : <span className="wait">{t('model.proposal.after', { what: p.waitFor || t('shell.panel.previousItem') })}</span>}
        </div>
      ) : null}
      {why ? <div className="mc-why">{why}</div> : null}
    </li>
  );
}

/** A change of definition: the concept, then Before and After in full, or Definition removed. */
function DefinitionChangeView({ change, stale }: { change: DefinitionChange; stale: boolean }) {
  return (
    <div className="mc-definition">
      <b>{change.conceptLabel}</b>
      <PropertyList
        rows={[
          { id: 'definition-before', label: 'model.proposal.definitionBefore', value: change.before ?? t('model.concept.noDefinition') },
          { id: 'definition-after', label: 'model.proposal.definitionAfter', value: change.after ?? t('model.proposal.definitionCleared') },
        ]}
      />
      {stale ? <p className="mc-stale">{t('model.proposal.definitionChanged')}</p> : null}
    </div>
  );
}

/** A change of property: the concept, then Before and After with name and type in full, or Property removed. */
function PropertyChangeView({ change, stale }: { change: PropertyChange; stale: boolean }) {
  return (
    <div className="mc-property">
      <b>{change.conceptLabel}</b>
      <PropertyList
        rows={[
          { id: 'property-before', label: 'model.proposal.definitionBefore', value: propertyText(change.before) },
          { id: 'property-after', label: 'model.proposal.definitionAfter', value: change.after ? propertyText(change.after) : t('model.proposal.propertyRemoved') },
        ]}
      />
      {stale ? <p className="mc-stale">{t('model.proposal.propertyChanged')}</p> : null}
    </div>
  );
}

const TYPE_KEYS: Record<AttributeType, MessageKey> = {
  id: 'model.form.type.id',
  text: 'model.form.type.text',
  number: 'model.form.type.number',
  date: 'model.form.type.date',
  ref: 'model.form.type.ref',
};

/** A property as its name and the catalogue's name of its type. */
const propertyText = (p: PropertyState): string => `${p.name} · ${t(TYPE_KEYS[p.type])}`;

/** The line that says why the person may not approve, or who approves in their place; none when they may. */
function whyLine(d: ProposalDecision, p: Proposal, myId: string | null): string | null {
  if (d.reason === 'four_eyes') {
    const given = p.state === 'half_approved' && !!myId && p.approvals.some((a) => a.userId === myId);
    return t(given ? 'model.proposal.fourEyesGiven' : 'model.proposal.fourEyes');
  }
  if (d.reason === 'not_approver' || d.reason === 'governor_needed') {
    const names = d.approvers.map((a) =>
      a.kind === 'governors' ? t('model.proposal.approver.governors') : t('model.proposal.approver.owners', { domainProduct: a.domainProductName ?? '' }),
    );
    if (!names.length) return null;
    const who = names.reduce((first, second) => t('model.proposal.approver.or', { first, second }));
    return t('model.proposal.approvedBy', { who });
  }
  return null;
}

/** Oldest first, the conflicts first. */
function orderOf(proposals: Proposal[]): Proposal[] {
  const conflict = (p: Proposal) => (p.changeKind === 'resolve_conflict' ? 0 : 1);
  return [...proposals].sort((a, b) => conflict(a) - conflict(b) || a.createdAt.localeCompare(b.createdAt));
}


/** The kind of change, in the words of the contract. */
function typeKey(p: Proposal): MessageKey {
  switch (p.type) {
    case 'concept':
    case 'spec':
      return 'model.proposal.type.concept';
    case 'relation':
      return 'model.proposal.type.relationship';
    case 'attr':
      return 'model.proposal.type.property';
    case 'bind':
    case 'source':
      return 'model.proposal.type.binding';
    default:
      break;
  }
  switch (p.changeKind) {
    case 'rename':
    case 'rename_source':
      return 'model.proposal.type.rename';
    case 'move_concept_domain':
      return 'model.proposal.type.move';
    case 'create_domain':
    case 'edit_domain':
      return 'model.proposal.type.domainProduct';
    case 'resolve_conflict':
      return 'model.proposal.type.conflict';
    case 'edit_definition':
      return 'model.proposal.type.definition';
    case 'edit_property':
    case 'remove_property':
      return 'model.proposal.type.property';
    case 'edit_relation':
      return 'model.proposal.type.relationship';
    case 'unbind':
      return 'model.proposal.type.binding';
    default:
      return 'model.proposal.type.deletion';
  }
}
