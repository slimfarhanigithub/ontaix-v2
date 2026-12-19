/**
 * Expand: the dialog asks Depth and Focus, the model suggests concepts to grow from a concept, and
 * every suggestion becomes an open proposal, drafted by AI, in Changes, which opens. The dialog
 * holds no list of suggestions: what a model drafts is approved where it is seen, in Changes.
 */
import { useState } from 'react';

import { api } from '../api/client';
import { ApiError, type ExpansionOutcome } from '../api/types';
import type { Node } from '../canvas/types';
import { t, useT } from '../i18n/i18n';
import { store } from '../store/store';
import { teachSessionId } from '../teach/teach';
import { openTab } from '../workspaces/modelUi';
import { useBusyAction } from './busy';
import { DialogFrame } from './Dialog';

/** The dialog's sub line before the model answers. */
export const expandSub = (): string => t('shell.expand.sub');
const DEPTHS = ['1', '2', '3', '4', '5'];
const FOCUS_MAX = 200;

/** True when the drawer offers Expand: an approved, live concept the server knows. */
export const canExpandFromDrawer = (n: Node): boolean =>
  n.kind === 'concept' && !n.pending && !n.dying && !!n.sid;

/** The toast body shown when an expansion returns no draft. */
export function noSuggestionsText(outcome: ExpansionOutcome): string {
  switch (outcome) {
    case 'rate_limited':
    case 'budget_exhausted':
      return t('shell.expand.budgetSpent');
    case 'refused':
      return t('shell.expand.declined');
    case 'used':
      return t('shell.expand.allUsed');
    default:
      return t('shell.expand.notAvailable');
  }
}

export function openExpandDialog(n: Node): void {
  store.openDialog({ render: (close) => <ExpandDialog node={n} close={close} /> });
}

function ExpandDialog({ node, close }: { node: Node; close: () => void }) {
  const t = useT();
  const [depth, setDepth] = useState('');
  const [focus, setFocus] = useState('');
  const suggesting = useBusyAction();

  /** Asks the model, then proposes every suggestion; the Expand item waits with this dialog while it answers. */
  const suggest = async () => {
    if (!node.sid) return;
    store.ui.expanding = node;
    store.bump();
    const companyId = node.company?.sid;
    const text = focus.trim();
    try {
      const res = await api.expandConcept(node.sid, {
        ...(depth ? { depth: Number(depth) } : {}),
        ...(text ? { focus: text } : {}),
        ...(companyId ? { sessionId: teachSessionId(companyId) } : {}),
      });
      if (!res.drafts.length || !res.expansionId) {
        close();
        store.toast2(t('shell.expand.noSuggestions'), noSuggestionsText(res.llmOutcome));
        return;
      }
      await api.proposeExpansion(res.expansionId, res.drafts.map((_, i) => i));
      close();
      openTab('changes');
    } catch (err) {
      close();
      if (err instanceof ApiError) store.refused(err);
      else throw err;
    } finally {
      store.ui.expanding = null;
      store.bump();
    }
  };

  return (
    <DialogFrame
      title={t('shell.expand.title', { label: node.label })}
      sub={expandSub()}
      onClose={close}
      footer={
        <>
          <button className="btn" onClick={close}>
            {t('common.cancel')}
          </button>
          <button
            className="btn primary"
            disabled={suggesting.shown}
            aria-busy={suggesting.shown ? 'true' : undefined}
            onClick={() => suggesting.run(suggest)}
          >
            {suggesting.shown ? <span className="spin"></span> : null}
            {t('shell.expand.suggest')}
          </button>
        </>
      }
    >
      {suggesting.shown ? (
        <div id="exWait">
          <span className="spin"></span>
          {t('shell.expand.expandingBefore')}
          <b>{node.label}</b>
          {t('shell.expand.expandingAfter')}
        </div>
      ) : (
        <div className="form">
          <label>{t('shell.expand.depth')}</label>
          <select id="exDepth" value={depth} onChange={(e) => setDepth(e.currentTarget.value)}>
            <option value="">{t('shell.expand.anyDepth')}</option>
            {DEPTHS.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
          <label>{t('shell.expand.focus')}</label>
          <input
            id="exFocus"
            maxLength={FOCUS_MAX}
            placeholder={t('shell.expand.focusPlaceholder')}
            value={focus}
            onChange={(e) => setFocus(e.currentTarget.value)}
          />
        </div>
      )}
    </DialogFrame>
  );
}
