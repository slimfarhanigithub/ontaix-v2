/**
 * Audit log (Governance, G-17) and Cost (Monitor, G-15). The audit log lists the newest entries
 * the API serves: Date, Actor, Subject, Event and Object, with chips by category (the entry's
 * event), a search and a CSV export of what the search and the chips keep. Cost reads the month's
 * language model and text recognition usage of the organization (`GET /cost`, its `llm` block):
 * four figures against the monthly caps, the estimate and the breakdown by purpose.
 */
import { useEffect, useState } from 'react';

import { api } from '../../api/client';
import type { AuditEntry, CostSummary, LlmPurpose } from '../../api/types';
import { formatAmount, formatDateTime, formatNumber, formatPeriod, t, type MessageKey } from '../../i18n/i18n';
import { useStore } from '../../shell/dom';
import { Page } from '../../ui/Page';
import type { PageState } from '../../ui/PageState';
import { StatusBadge } from '../../ui/StatusBadge';
import { directory, failed } from '../adminData';
import { List, type Column } from '../List';
import { SETTING_NAME } from './PortalPages';

/** The name of each purpose. */
export const PURPOSE_LABEL: Record<LlmPurpose, MessageKey> = {
  teach_extraction: 'monitor.purpose.bar',
  concept_expansion: 'monitor.purpose.expand',
  document_extraction: 'monitor.purpose.documents',
  document_ocr: 'monitor.purpose.ocr',
};

interface AuditRow extends Record<string, unknown> {
  id: number;
  e: AuditEntry;
  at: string;
  date: string;
  actor: string;
  subject: string;
  event: string;
  category: AuditCategory;
  object: string;
}

/** The categories of the chips, in their order. */
const AUDIT_CATEGORIES = ['approvals', 'access', 'settings', 'other'] as const;
export type AuditCategory = (typeof AUDIT_CATEGORIES)[number];

const CATEGORY_LABEL: Record<AuditCategory, MessageKey> = {
  approvals: 'governance.audit.category.approvals',
  access: 'governance.audit.category.access',
  settings: 'governance.audit.category.settings',
  other: 'governance.audit.category.other',
};

const ACCESS_KINDS = new Set(['auth', 'platform', 'groups', 'password_reset']);
const ACCESS_PREFIXES = ['account_', 'membership_', 'super_admin_', 'support_session_', 'organization_'];
const SETTINGS_KINDS = new Set(['setting', 'appearance', 'organization_renamed', 'organization_company_mode']);

/** The text the API writes for a switch that changed: `<settingKey> enabled` or `<settingKey> disabled`. */
const SWITCH_CHANGE = /^([a-z][A-Za-z]*) (enabled|disabled)$/;

/** The Object of a setting change: the setting's name and its new value in words; the API's text when it names a setting no page shows. */
function settingObject(what: string): string {
  const m = SWITCH_CHANGE.exec(what);
  const name = m ? SETTING_NAME[m[1]] : undefined;
  if (!m || !name) return what;
  return t('governance.audit.object.setting', { setting: t(name), value: t(m[2] === 'enabled' ? 'common.enabled' : 'common.disabled') });
}

/** The category of an entry: a decision on a proposal is an approval; sign-in, accounts and memberships are access; a setting change is a setting. */
export function auditCategory(e: AuditEntry): AuditCategory {
  if (e.proposalId) return 'approvals';
  if (SETTINGS_KINDS.has(e.kind)) return 'settings';
  if (ACCESS_KINDS.has(e.kind) || ACCESS_PREFIXES.some((p) => e.kind.startsWith(p))) return 'access';
  return 'other';
}

const AUDIT_COLUMNS: [MessageKey, 'date' | 'actor' | 'subject' | 'event' | 'object'][] = [
  ['governance.audit.date', 'date'],
  ['governance.audit.actor', 'actor'],
  ['governance.audit.subject', 'subject'],
  ['governance.audit.event', 'event'],
  ['governance.audit.object', 'object'],
];

/** One CSV field: quoted when it holds a comma, a quote or a line break. */
const csvField = (v: string): string => (/[",\n\r]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v);

/** The rows as CSV, with the headers of the columns. */
export function auditCsv(rows: AuditRow[]): string {
  const lines = [AUDIT_COLUMNS.map(([k]) => csvField(t(k))).join(',')];
  for (const r of rows) lines.push(AUDIT_COLUMNS.map(([, key]) => csvField(String(r[key]))).join(','));
  return lines.join('\r\n') + '\r\n';
}

function download(name: string, text: string): void {
  const url = URL.createObjectURL(new Blob([text], { type: 'text/csv;charset=utf-8' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  a.click();
  URL.revokeObjectURL(url);
}

export function AuditLog() {
  useStore();
  const none = t('common.none');
  const rows: AuditRow[] = directory.audit.map((e) => {
    // A person by name; with no name, by identifier, never by a role.
    const name = e.actor.name || e.actor.id || none;
    const setting = e.kind === 'setting';
    return {
      id: e.id,
      e,
      at: e.at,
      date: formatDateTime(e.at),
      actor: e.actor.platformAccountId ? t('governance.audit.actorSupport', { actor: name }) : name,
      // The person whose rights applied, when they are not the actor's: none in this version.
      subject: none,
      event: setting ? t('governance.audit.event.settingChanged') : e.kind,
      category: auditCategory(e),
      object: setting ? settingObject(e.what) : e.what,
    };
  });
  const columns: Column[] = AUDIT_COLUMNS.map(([label, key]) => ({ label: t(label), key: key === 'date' ? 'at' : key }));
  return (
    <div className="lst-host" id="lstAudit" style={{ height: '100%' }}>
      <List
        testId="governance-audit"
        columns={columns}
        rows={rows}
        rowKey={(r) => r.id}
        searchKeys={['actor', 'event', 'object']}
        filterKey="category"
        filterOrder={AUDIT_CATEGORIES}
        filterLabel={(c) => t(CATEGORY_LABEL[c as AuditCategory])}
        pageSize={50}
        placeholder={t('governance.audit.search')}
        toolbar={(matching) => (
          <button className="btn" data-act="exportCsv" onClick={() => download('audit-log.csv', auditCsv(matching))}>
            {t('common.table.export')}
          </button>
        )}
        renderRow={(r) => (
          <>
            <td className="mono">{r.date}</td>
            <td>{r.actor}</td>
            <td>{r.subject}</td>
            <td>
              {/* Only a decision on a proposal was approved or rejected; other entries state what happened. */}
              {r.e.proposalId ? (
                <span className="event">
                  {r.event} <StatusBadge status={r.e.ok ? 'approved' : 'rejected'} />
                </span>
              ) : (
                r.event
              )}
            </td>
            <td className="wrap">{r.object}</td>
          </>
        )}
      />
    </div>
  );
}

/** The state of the audit log: loading until the first answer, empty when the API serves no entry. */
export function auditState(): PageState {
  if (!directory.loaded) return { kind: 'loading' };
  if (!directory.audit.length) return { kind: 'empty', title: { key: 'governance.audit.empty.title' }, sentence: { key: 'governance.audit.empty.sentence' } };
  return { kind: 'ready' };
}

/** The last day of the month that starts on `month`, or today while the month runs. */
function monthEnd(month: string): Date {
  const start = new Date(month);
  const last = new Date(start.getFullYear(), start.getMonth() + 1, 0);
  const today = new Date();
  return today < last ? today : last;
}

/** `{used} of {cap}`, or Disabled when a cap of 0 turns the step off. */
const ofCap = (used: number, cap: number): string => (cap ? t('monitor.cost.ofCap', { used: formatNumber(used), cap: formatNumber(cap) }) : t('common.disabled'));

type CostLoad = { kind: 'loading' } | { kind: 'ready'; cost: CostSummary } | { kind: 'failed' };

/** Cost (G-15): the month's language model usage, read each time the page opens. */
export function CostPage() {
  const st = useStore();
  const [load, setLoad] = useState<CostLoad>({ kind: 'loading' });
  const [attempt, setAttempt] = useState(0);
  const rev = st.ui.adminRev;
  useEffect(() => {
    let live = true;
    api.getCost().then(
      (cost) => live && setLoad({ kind: 'ready', cost }),
      (err: unknown) => {
        if (!live) return;
        failed(err, t('common.lead.unavailable'));
        setLoad({ kind: 'failed' });
      },
    );
    return () => {
      live = false;
    };
  }, [rev, attempt]);
  const title = t('monitor.cost.title');
  const llm = load.kind === 'ready' ? load.cost.llm : null;
  let state: PageState;
  if (load.kind === 'loading') state = { kind: 'loading' };
  else if (load.kind === 'failed') state = { kind: 'error', failed: { key: 'state.failed', params: { page: title } }, reference: null, onRetry: () => setAttempt((n) => n + 1) };
  else if (llm && !llm.calls) state = { kind: 'empty', title: { key: 'monitor.cost.none' } };
  else state = { kind: 'ready' };
  const period = load.kind === 'ready' ? <span className="ph-value">{formatPeriod(load.cost.month, monthEnd(load.cost.month))}</span> : null;
  return (
    <Page id="G-15" crumbs={[{ label: t('shell.rail.monitor') }]} title={title} status={period} state={state}>
      {llm ? (
        <>
          <dl className="figures">
            {(
              [
                ['calls', 'monitor.cost.calls', formatNumber(llm.calls)],
                ['tokens', 'monitor.cost.tokens', ofCap(llm.tokensUsed, llm.tokenCap)],
                ['ocr', 'monitor.cost.ocr', ofCap(llm.ocrPagesUsed, llm.ocrPageCap)],
                ['estimate', 'monitor.cost.estimate', formatAmount(llm.costEur)],
              ] as [string, MessageKey, string][]
            ).map(([id, label, value]) => (
              <div key={id} data-testid={`figure-${id}`}>
                <dt>{t(label)}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
          <h2 className="section-title">{t('monitor.cost.byPurpose')}</h2>
          <table className="tbl" data-testid="cost-by-purpose">
            <thead>
              <tr>
                <th>{t('monitor.cost.purpose')}</th>
                <th className="num">{t('monitor.cost.callsColumn')}</th>
                <th className="num">{t('monitor.cost.pages')}</th>
                <th className="num">{t('monitor.cost.cost')}</th>
              </tr>
            </thead>
            <tbody>
              {llm.byPurpose.map((p) => (
                <tr key={p.purpose}>
                  <td>{PURPOSE_LABEL[p.purpose] ? t(PURPOSE_LABEL[p.purpose]) : p.purpose}</td>
                  <td className="num">{formatNumber(p.calls)}</td>
                  <td className="num">{p.pages === undefined || p.pages === null ? t('common.none') : formatNumber(p.pages)}</td>
                  <td className="num">{formatAmount(p.costEur)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      ) : null}
    </Page>
  );
}
