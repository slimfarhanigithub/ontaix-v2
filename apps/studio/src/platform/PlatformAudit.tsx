/**
 * The platform audit log of the operator's portal, newest first: Date, Person, Event,
 * Organization, Account and Detail, with Export CSV of the rows the list holds. An event shows the
 * name of its action code from the message catalogue, never the code the API stores; Person and
 * Account read the names the API resolves, never an email; Detail reads the entry's structured
 * detail as text. The page shows the newest entries the API hands back in one page.
 */
import { useEffect, useState } from 'react';

import { AUDIT_SHOWN, failed } from '../admin/adminData';
import { csvText, downloadCsv } from '../admin/csv';
import { List, type Column } from '../admin/List';
import { api } from '../api/client';
import type { PlatformAuditAction, PlatformAuditEntry } from '../api/types';
import { formatDateTime, t, useT, type MessageKey } from '../i18n/i18n';
import { Page } from '../ui/Page';
import type { PageState } from '../ui/PageState';
import { accountText, personText, platformDetailText } from './platformAuditText';

interface AuditRow extends Record<string, unknown> {
  id: number;
  at: string;
  date: string;
  person: string;
  event: string;
  organization: string;
  account: string;
  detail: string;
}

/** The columns in their order: header key and row field. */
const COLUMNS: [MessageKey, 'date' | 'person' | 'event' | 'organization' | 'account' | 'detail'][] = [
  ['governance.audit.date', 'date'],
  ['operator.audit.person', 'person'],
  ['governance.audit.event', 'event'],
  ['operator.column.organization', 'organization'],
  ['operator.audit.account', 'account'],
  ['operator.audit.detail', 'detail'],
];

/** The catalogue key of each action code the contract allows; the compiler fails on a missing one. */
const EVENT_KEY: { [A in PlatformAuditAction]: MessageKey & `operator.audit.event.${A}` } = {
  sign_in: 'operator.audit.event.sign_in',
  sign_in_failed: 'operator.audit.event.sign_in_failed',
  sign_in_locked: 'operator.audit.event.sign_in_locked',
  sign_out: 'operator.audit.event.sign_out',
  session_expired: 'operator.audit.event.session_expired',
  organization_chosen: 'operator.audit.event.organization_chosen',
  organization_entered: 'operator.audit.event.organization_entered',
  organization_exited: 'operator.audit.event.organization_exited',
  password_changed: 'operator.audit.event.password_changed',
  password_change_failed: 'operator.audit.event.password_change_failed',
  password_reset: 'operator.audit.event.password_reset',
  support_session_started: 'operator.audit.event.support_session_started',
  support_session_ended: 'operator.audit.event.support_session_ended',
  organization_created: 'operator.audit.event.organization_created',
  organization_renamed: 'operator.audit.event.organization_renamed',
  organization_disabled: 'operator.audit.event.organization_disabled',
  organization_enabled: 'operator.audit.event.organization_enabled',
  organization_company_mode: 'operator.audit.event.organization_company_mode',
  account_created: 'operator.audit.event.account_created',
  account_updated: 'operator.audit.event.account_updated',
  account_disabled: 'operator.audit.event.account_disabled',
  account_enabled: 'operator.audit.event.account_enabled',
  membership_added: 'operator.audit.event.membership_added',
  membership_removed: 'operator.audit.event.membership_removed',
  super_admin_created: 'operator.audit.event.super_admin_created',
  super_admin_password_set: 'operator.audit.event.super_admin_password_set',
};

/** The catalogue name of an action code; a dash for a code the catalogue does not name. */
export function eventText(action: PlatformAuditAction): string {
  const key = Object.hasOwn(EVENT_KEY, action) ? EVENT_KEY[action] : undefined;
  return key ? t(key) : '—';
}

export function auditRow(e: PlatformAuditEntry): AuditRow {
  return {
    id: e.id,
    at: e.at,
    date: formatDateTime(e.at),
    person: personText(e),
    event: eventText(e.action),
    organization: e.organization?.name || '—',
    account: accountText(e),
    detail: platformDetailText(e.detail),
  };
}

/** The rows as CSV, with the headers of the columns. */
export function platformAuditCsv(rows: AuditRow[]): string {
  return csvText(
    COLUMNS.map(([k]) => t(k)),
    rows.map((r) => COLUMNS.map(([, key]) => r[key])),
  );
}

export function PlatformAudit() {
  const t = useT();
  const [entries, setEntries] = useState<PlatformAuditEntry[] | 'failed' | null>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let live = true;
    api.listPlatformAudit({ page: 1, pageSize: AUDIT_SHOWN }).then(
      (page) => {
        if (live) setEntries(page.items);
      },
      (err: unknown) => {
        failed(err, t('common.lead.unavailable'));
        if (live) setEntries('failed');
      },
    );
    return () => {
      live = false;
    };
  }, [attempt]);
  const title = t('operator.audit.title');
  let state: PageState;
  if (entries === null) state = { kind: 'loading' };
  else if (entries === 'failed') state = { kind: 'error', failed: { key: 'state.failed', params: { page: title } }, reference: null, onRetry: () => setAttempt((n) => n + 1) };
  else state = { kind: 'ready' };
  const rows = Array.isArray(entries) ? entries.map(auditRow) : [];
  const columns: Column[] = COLUMNS.map(([label, key]) => ({ label: t(label), key: key === 'date' ? 'at' : key }));
  return (
    <Page id="O-01" crumbs={[]} title={title} state={state}>
      <div className="lst-host" id="lstPlatformAudit" style={{ height: '100%' }}>
        <List
          columns={columns}
          rows={rows}
          rowKey={(r) => r.id}
          searchKeys={['person', 'event', 'organization', 'account', 'detail']}
          pageSize={40}
          toolbar={(matching) => (
            <button className="btn" data-act="exportCsv" onClick={() => downloadCsv('platform-audit-log.csv', platformAuditCsv(matching))}>
              {t('common.table.export')}
            </button>
          )}
          renderRow={(r) => (
            <>
              <td className="mono">{r.date}</td>
              <td>{r.person}</td>
              <td>{r.event}</td>
              <td>{r.organization}</td>
              <td>{r.account}</td>
              {/* The detail, a support session's reason included, is a text node: never HTML or Markdown. */}
              <td className="wrap">{r.detail}</td>
            </>
          )}
        />
    </div>
  </Page>
);
}
