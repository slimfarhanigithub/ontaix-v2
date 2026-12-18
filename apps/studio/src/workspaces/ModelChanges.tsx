/**
 * Changes (US-022): the proposals of the open ontology waiting for a decision, oldest first, the
 * conflicts first. The tab header holds Approve all (gold) and Reject all, both disabled while
 * nothing waits. A card says what kind of change it is and where it came from — Drafted by AI for
 * what a model drafted, Proposed by a person for a change made by hand, From a file for an
 * ontology file — what changes, the file it was read from, and Needs a Governor when a Governor
 * must decide. Approve and Reject stand on the card; Approve branch and Edit sit in its ⋯ menu.
 */
import { useState } from 'react';

import { confirmDialog } from '../admin/actions';
import type { Proposal } from '../api/types';
import { NEUTRAL } from '../canvas/constants';
import { themedColour } from '../design/tokens';
import { t, type MessageKey } from '../i18n/i18n';
import { BusyButton } from '../shell/busy';
import { useStore } from '../shell/dom';
import { MoreMenu, type MoreMenuItem } from '../shell/MoreMenu';
import { branchSize, rejectWithBranch } from '../shell/Panel';
import { editableFields, PendingEdit } from '../shell/PendingEdit';
import { sanitizeHtml } from '../shell/sanitize';
import { store } from '../store/store';

export function ModelChanges() {
  const st = useStore();
  const proposals = orderOf(st.ui.proposals);
  const [editing, setEditing] = useState<string | null>(null);
  return (
    <div className="model-changes">
      <div className="mc-bulk">
        <BusyButton id="approveAll" className="btn gold" disabled={!proposals.some((p) => p.ready)} onClick={() => st.approveAll()}>
          {t('model.changes.approveAll')}
        </BusyButton>
        <BusyButton
          id="rejectAll"
          className="btn"
          disabled={!proposals.length}
          onClick={() => confirmDialog(t('model.changes.rejectAll.title', { count: proposals.length }), t('model.changes.rejectAll.body'), t('model.changes.rejectAll'), () => st.rejectAll(), true)}
        >
          {t('model.changes.rejectAll')}
        </BusyButton>
      </div>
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
  const origin = originOf(p);
  const governor = p.state === 'half_approved' || p.changeKind === 'resolve_conflict';
  const evidence = p.origin === 'document' && p.originDetail ? p.originDetail.fileName : null;
  const more: MoreMenuItem[] = [];
  const branch = branchSize(p);
  if (branch) more.push({ id: `branch-${p.id}`, label: t('model.proposal.approveBranch', { count: branch }), group: 1, attrs: { 'data-action': 'approve-branch' }, act: () => void store.approveBranch(p) });
  if (editableFields(p)) more.push({ id: `edit-${p.id}`, label: t('model.proposal.edit'), icon: 'edit', group: 1, attrs: { 'data-action': 'edit' }, act: () => onEdit(true) });
  return (
    <li className={'prop mc-card' + (p.ready ? '' : ' blocked')} data-testid="proposal-card" data-proposal-id={p.id}>
      <div className="mc-top">
        <i className="mc-dot" style={{ background: themedColour(p.color || NEUTRAL) }} aria-hidden="true"></i>
        <span className="mc-type">{t(typeKey(p))}</span>
        <span className={origin.ai ? 'mc-origin badge badge-machine' : 'mc-origin'}>{origin.text}</span>
      </div>
      {p.heading ? <div className="mc-heading">{p.heading}</div> : null}
      {editing && editableFields(p) ? (
        <PendingEdit p={p} onDone={() => onEdit(false)} />
      ) : (
        <div className="what" dangerouslySetInnerHTML={{ __html: sanitizeHtml(p.html) }} />
      )}
      {evidence ? <div className="mc-evidence">{evidence}</div> : null}
      {governor ? <div className="mc-governor">{t('model.proposal.needsGovernor')}</div> : null}
      <div className="act">
        <BusyButton className="ok btn gold" disabled={!p.ready} onClick={() => store.approve(p)}>
          {t('shell.panel.approve')}
        </BusyButton>
        <BusyButton className="no btn" onClick={() => rejectWithBranch(p, (q) => store.reject(q))}>
          {t('shell.panel.reject')}
        </BusyButton>
        {more.length ? <MoreMenu id={`propMore-${p.id}`} menuId={`propMenu-${p.id}`} label={t('common.moreActions')} items={more} /> : null}
        {p.ready ? null : <span className="wait">{t('model.proposal.after', { what: p.waitFor || t('shell.panel.previousItem') })}</span>}
      </div>
    </li>
  );
}

/** Oldest first, the conflicts first. */
function orderOf(proposals: Proposal[]): Proposal[] {
  const conflict = (p: Proposal) => (p.changeKind === 'resolve_conflict' ? 0 : 1);
  return [...proposals].sort((a, b) => conflict(a) - conflict(b) || a.createdAt.localeCompare(b.createdAt));
}

/**
 * Where a proposal came from. What the bar, a document or Expand produced was drafted by a model;
 * a change to what exists (a rename, a move, a deletion) is made by a person through a form; an
 * ontology file is read without a model.
 */
function originOf(p: Proposal): { ai: boolean; text: string } {
  if (p.origin === 'ontology_import') {
    const file = p.originDetail?.fileName;
    return { ai: false, text: file ? t('model.proposal.fromFile', { file }) : byPerson(p) };
  }
  if (p.origin === 'document' || p.origin === 'suggestion') return { ai: true, text: t('editor.draft.label') };
  if (p.type === 'change' || p.proposer.kind !== 'user') return { ai: false, text: byPerson(p) };
  return { ai: true, text: t('editor.draft.label') };
}

const byPerson = (p: Proposal): string => t('model.proposal.by', { name: p.proposer.name || t('common.none') });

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
    case 'edit_relation':
      return 'model.proposal.type.relationship';
    case 'unbind':
      return 'model.proposal.type.binding';
    default:
      return 'model.proposal.type.deletion';
  }
}
