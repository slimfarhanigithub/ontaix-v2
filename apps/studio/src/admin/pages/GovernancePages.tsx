/**
 * Audit log (Governance, G-17) and Cost (Monitor, G-15). The audit log lists the newest entries
 * the API serves: Date, Actor, Subject, Event and Object, with chips by category (the entry's
 * event), a search and a CSV export of what the search and the chips keep. Cost reads the month's
 * language model and text recognition usage of the organization (`GET /cost`, its `llm` block):
 * four figures against the monthly caps, the estimate and the breakdown by purpose.
 */
import { useEffect, useState } from 'react';

import { api } from '../../api/client';
import type { Actor, AuditEntry, CostSummary, LlmPurpose, SettingChangedDetail } from '../../api/types';
import { formatAmount, formatDateTime, formatNumber, formatPeriod, t, type MessageKey } from '../../i18n/i18n';
import { eventText as platformEventText } from '../../platform/PlatformAudit';
import { platformDetailText } from '../../platform/platformAuditText';
import { useStore } from '../../shell/dom';
import { Page } from '../../ui/Page';
import type { PageState } from '../../ui/PageState';
import { StatusBadge } from '../../ui/StatusBadge';
import { directory, failed, invalidateDirectory, loadDirectory } from '../adminData';
import { csvText, downloadCsv } from '../csv';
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

/** The kinds that change a setting of the organization, and the one kind of group membership. */
const SETTINGS_KINDS = new Set(['setting', 'appearance']);
const ACCESS_KINDS = new Set(['groups']);
/** The actions of a mirrored entry that change the organization's settings; every other is access. */
const SETTINGS_ACTIONS = new Set<string>(['organization_renamed', 'organization_company_mode']);

/**
 * The name of every setting an Administrator can change, by its key in `Settings`: those the
 * settings pages show, and those that no page shows any more, so that their entries stay readable.
 */
const SETTING_LABEL: Record<string, MessageKey> = {
  ...SETTING_NAME,
  everyoneTeaches: 'governance.audit.setting.everyoneTeaches',
  autoAttrs: 'governance.audit.setting.autoAttrs',
  multiCompany: 'governance.audit.setting.multiCompany',
  crossCompany: 'governance.audit.setting.crossCompany',
  companyCreation: 'governance.audit.setting.companyCreation',
  coverageDefault: 'governance.audit.setting.coverageDefault',
  legend: 'governance.audit.setting.legend',
  refresh: 'governance.audit.setting.refresh',
  agentAccess: 'governance.audit.setting.agentAccess',
  costCap: 'governance.audit.setting.costCap',
  llmMonthlyTokenCap: 'governance.audit.setting.llmMonthlyTokenCap',
  ocrMonthlyPageCap: 'governance.audit.setting.ocrMonthlyPageCap',
  egressAllowlist: 'governance.audit.setting.egressAllowlist',
};

/** Each refresh interval of `RefreshInterval` in words. */
const REFRESH_TEXT: Record<string, () => string> = {
  '5 min': () => t('governance.audit.value.minutes', { n: 5 }),
  '15 min': () => t('governance.audit.value.minutes', { n: 15 }),
  '1 h': () => t('governance.audit.value.hours', { n: 1 }),
  daily: () => t('governance.audit.value.daily'),
};

/**
 * The Object of a setting change, `{setting}: {value}`, read from the entry's detail: a switch
 * Enabled or Disabled, a refresh interval in words, a cap as a number (Disabled at 0), a list as
 * the count of its hosts. A dash for a setting or a value the catalogue does not name.
 */
export function settingChangeText(detail: SettingChangedDetail): string {
  const name = Object.hasOwn(SETTING_LABEL, detail.key) ? SETTING_LABEL[detail.key] : undefined;
  const value = settingValueText(detail.value);
  if (!name || value === null) return t('common.none');
  return t('governance.audit.object.setting', { setting: t(name), value });
}

function settingValueText(value: SettingChangedDetail['value']): string | null {
  if (typeof value === 'boolean') return t(value ? 'common.enabled' : 'common.disabled');
  if (typeof value === 'number') return value === 0 ? t('common.disabled') : formatNumber(value);
  if (typeof value === 'string') return Object.hasOwn(REFRESH_TEXT, value) ? REFRESH_TEXT[value]() : null;
  if (value && typeof value.entries === 'number') return t('governance.audit.value.hosts', { count: value.entries });
  return null;
}

/** The kinds that record a decision on a proposal; only these take the Approved or Rejected badge. */
const PROPOSAL_KINDS = new Set(['concept', 'spec', 'relation', 'source', 'bind', 'attr', 'change', 'reference']);

/** The kinds mirrored from the platform log, named by their action. */
const MIRRORED_KINDS = new Set(['auth', 'platform']);

/** The name of each kind of `AuditEntryV1.kind` other than `setting`, `auth` and `platform`. */
const KIND_EVENT: Record<string, MessageKey> = {
  concept: 'governance.audit.event.concept',
  spec: 'governance.audit.event.spec',
  relation: 'governance.audit.event.relation',
  source: 'governance.audit.event.source',
  bind: 'governance.audit.event.bind',
  attr: 'governance.audit.event.attr',
  change: 'governance.audit.event.change',
  reference: 'governance.audit.event.reference',
  appearance: 'governance.audit.event.appearance',
  company: 'governance.audit.event.company',
  edit: 'governance.audit.event.edit',
  export: 'governance.audit.event.export',
  groups: 'governance.audit.event.groups',
  learning: 'governance.audit.event.learning',
  list: 'governance.audit.event.list',
  speech: 'governance.audit.event.speech',
  roles: 'governance.audit.event.roles',
  agents: 'governance.audit.event.agents',
};

/**
 * The Event of an entry, always from the catalogue, never its stored kind: a setting change reads
 * `Setting changed`; an entry mirrored from the platform log the O-01 name of its action, a dash
 * when it has none; any other kind its own name. A kind the catalogue does not name reads a dash.
 */
function eventText(e: AuditEntry): string {
  if (e.kind === 'setting') return t('governance.audit.event.settingChanged');
  if (MIRRORED_KINDS.has(e.kind)) return e.action ? platformEventText(e.action) : t('common.none');
  return Object.hasOwn(KIND_EVENT, e.kind) ? t(KIND_EVENT[e.kind]) : t('common.none');
}

/** True for an entry that records a decision on a proposal. */
const isDecision = (e: AuditEntry): boolean => PROPOSAL_KINDS.has(e.kind);

/**
 * The Object of an entry: a setting change from its detail, an entry mirrored from the platform
 * log with the Detail text of the platform audit log, any other entry with the API's text. A
 * setting entry without a detail reads a dash, never its text.
 */
function objectText(e: AuditEntry): string {
  const detail = e.detail;
  if (detail?.kind === 'setting_changed') return settingChangeText(detail);
  if (e.kind === 'setting') return t('common.none');
  if (detail) return platformDetailText(detail);
  return e.what;
}

/**
 * The category of an entry, by its kind: a decision on a proposal is an approval; a setting
 * change is a setting; a change of group membership is access. An entry mirrored from the platform
 * log (sign-in, account, membership, support session) is access, or a setting when its action
 * renamed the organization or changed its mode.
 */
export function auditCategory(e: AuditEntry): AuditCategory {
  if (isDecision(e) || e.proposalId) return 'approvals';
  if (SETTINGS_KINDS.has(e.kind)) return 'settings';
  if (MIRRORED_KINDS.has(e.kind)) return e.action && SETTINGS_ACTIONS.has(e.action) ? 'settings' : 'access';
  if (ACCESS_KINDS.has(e.kind)) return 'access';
  return 'other';
}

const AUDIT_COLUMNS: [MessageKey, 'date' | 'actor' | 'subject' | 'event' | 'object'][] = [
  ['governance.audit.date', 'date'],
  ['governance.audit.actor', 'actor'],
  ['governance.audit.subject', 'subject'],
  ['governance.audit.event', 'event'],
  ['governance.audit.object', 'object'],
];

/** The rows as CSV, with the headers of the columns. */
export function auditCsv(rows: AuditRow[]): string {
  return csvText(
    AUDIT_COLUMNS.map(([k]) => t(k)),
    rows.map((r) => AUDIT_COLUMNS.map(([, key]) => String(r[key]))),
  );
}

/**
 * Who acted, as the API resolves it when the log is read: a person by name; what the system did
 * as System; an account whose name is gone (erased) by the first eight characters of its
 * identifier, never a name made up; null when the entry names nobody.
 */
export function actorName(actor: Actor): string | null {
  if (actor.name) return actor.name;
  if (actor.kind === 'system') return t('operator.audit.person.system');
  if (actor.id) return t('operator.audit.account.unresolved', { id: actor.id.slice(0, 8) });
  return null;
}

/**
 * Reads the audit log while its page is open: when the page opens and again after an action
 * changed it. It draws nothing and stands beside the page, which shows Loading until the first
 * answer. No other page reads the audit log, so a role that cannot read it never asks for it.
 */
export function AuditLogReader() {
  const st = useStore();
  const rev = st.ui.adminRev;
  useEffect(() => {
    invalidateDirectory();
  }, []);
  useEffect(() => {
    void loadDirectory();
  }, [rev]);
  return null;
}

export function AuditLog() {
  useStore();
  const none = t('common.none');
  const rows: AuditRow[] = directory.audit.map((e) => {
    const name = actorName(e.actor) ?? none;
    return {
      id: e.id,
      e,
      at: e.at,
      date: formatDateTime(e.at),
      actor: e.actor.platformAccountId ? t('governance.audit.actorSupport', { actor: name }) : name,
      // The person whose rights applied, when they are not the actor's: none in this version.
      subject: none,
      event: eventText(e),
      category: auditCategory(e),
      object: objectText(e),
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
          <button className="btn" data-act="exportCsv" onClick={() => downloadCsv('audit-log.csv', auditCsv(matching))}>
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
              {isDecision(r.e) ? (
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
