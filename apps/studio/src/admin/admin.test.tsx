import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

import { act, fireEvent, render } from '@testing-library/react';
import { MemoryRouter } from 'react-router';

import { api } from '../api/client';
import { ApiError, type AuditEntry, type CostSummary, type SettingChangedDetail } from '../api/types';
import { addCompany, addLink, addNode, domainOf } from '../canvas/state';
import { t } from '../i18n/i18n';
import { store } from '../store/store';
import { directory } from './adminData';
import { AuditLog, auditCsv, auditState, CostPage, settingChangeText } from './pages/GovernancePages';
import { DomainProducts, Entities, Relationships } from './pages/ModelPages';
import { OrganizationSettings, Overview, PolicySettings } from './pages/PortalPages';

const PAYLOAD = '<img src=x onerror=alert(1)>';

const settings = {
  voice: true,
  importDocs: true,
  liveTeaching: true,
  everyoneTeaches: false,
  approvalRequired: true as const,
  twoApprovers: false,
  autoAttrs: false,
  notifyOwners: true,
  multiCompany: true,
  companyCreation: true,
  crossCompany: true,
  animations: true,
  coverageDefault: false,
  legend: true,
  readOnlyConnectors: true as const,
  refresh: '15 min' as const,
  agentAccess: true,
  costCap: true,
  llmMonthlyTokenCap: 2_000_000,
  ocrMonthlyPageCap: 1000,
};

function hostileModel() {
  const s = store.s;
  s.nodes.length = 0;
  s.links.length = 0;
  s.companies.length = 0;
  s.DOMAINS = [];
  const a = addCompany(s, PAYLOAD, PAYLOAD);
  const b = addCompany(s, `${PAYLOAD} two`, '');
  const n = addNode(s, { label: PAYLOAD, sub: '', kind: 'concept', company: a, domain: domainOf(s, 'production', a) });
  const m = addNode(s, { label: `${PAYLOAD} b`, sub: '', kind: 'concept', company: b, domain: domainOf(s, 'sales', b) });
  addLink(s, n, m, 'rel', 560, PAYLOAD);
  s.DOMAINS.forEach((d, i) => (d.sid = `dp-${i}`));
  store.ui.settings = { ...settings };
  directory.audit = [{ id: 1, at: '2026-09-28T09:00:00Z', actor: { kind: 'user' }, kind: PAYLOAD, what: PAYLOAD, ok: true, origin: null, companyIds: [] }];
  directory.auditTotal = 1;
  directory.loaded = true;
  return { a, b, n, m };
}

const cost: CostSummary = {
  month: '2026-10-01',
  measuredEur: 0,
  allocatedEur: 0,
  agentsRegistered: 0,
  agentsWithAccess: 0,
  reads: 0,
  byPlatform: [],
  llm: {
    calls: 148,
    inputTokens: 412_300,
    outputTokens: 61_750,
    tokensUsed: 474_050,
    tokenCap: 2_000_000,
    ocrPagesUsed: 36,
    ocrPageCap: 1000,
    costEur: 1.87,
    byPurpose: [
      { purpose: 'teach_extraction', calls: 121, costEur: 0.62 },
      { purpose: 'document_ocr', calls: 4, pages: 36, costEur: 0.26 },
    ],
  },
};

describe('admin pages render user text as text', () => {
  afterEach(() => {
    store.ui.dialogs = [];
    store.ui.toasts = [];
  });

  it.each([
    ['Entities', Entities],
    ['Relationships', Relationships],
    ['Domain products', DomainProducts],
    ['Audit log', AuditLog],
  ])('%s', async (_, Page) => {
    hostileModel();
    const { container } = render(<Page />);
    await act(() => new Promise((r) => setTimeout(r, 1)));
    expect(container.querySelector('img')).toBeNull();
    expect(container.textContent).toContain(PAYLOAD);
  });
});

describe('the portal without data sources, connectors, bindings, groups, users, roles and agents', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    store.ui.toasts = [];
  });

  it('Overview counts ontologies, concepts, relationships and proposals, each a link to its list, nothing bound and no source', () => {
    hostileModel();
    store.ui.proposals = [];
    const { container } = render(<Overview />, { wrapper: MemoryRouter });
    const kpis = [...container.querySelectorAll('.kpis a')].map((d) => [`${d.querySelector('b')?.textContent} ${d.querySelector('span')?.textContent}`, d.getAttribute('href')]);
    expect(kpis).toEqual([
      ['2 Ontologies', '/workspaces'],
      ['2 Concepts', '/catalog/concepts'],
      ['1 Relationships', '/catalog/relationships'],
      ['0 Proposals waiting', '/workspaces'],
    ]);
    expect(container.textContent).not.toMatch(/bound|data source|agent/i);
  });

  it('Organization and Policies have no row for connectors, refresh, coverage or discovered attributes', () => {
    hostileModel();
    const keys = (Page: () => React.ReactNode) => {
      const { container, unmount } = render(<Page />);
      const found = [...container.querySelectorAll('[role="switch"][data-set]')].map((t) => t.getAttribute('data-set'));
      expect(container.querySelector('#refreshSel')).toBeNull();
      unmount();
      return found;
    };
    expect(keys(OrganizationSettings)).toEqual(['liveTeaching', 'voice', 'importDocs', 'notifyOwners', 'animations']);
    expect(keys(PolicySettings)).toEqual(['twoApprovers']);
  });

  it('a settings form changes nothing until Save changes, which sends what changed in one call; Discard puts the saved values back', async () => {
    hostileModel();
    const patch = vi.spyOn(api, 'patchSettings').mockImplementation((p) => Promise.resolve({ ...settings, ...p }));
    const { container } = render(<OrganizationSettings />);
    const sw = (k: string) => container.querySelector(`[role="switch"][data-set="${k}"]`) as HTMLButtonElement;
    const button = (act: string) => container.querySelector(`[data-act="${act}"]`) as HTMLButtonElement;
    expect(button('saveChanges').disabled).toBe(true);
    fireEvent.click(sw('voice'));
    fireEvent.click(sw('animations'));
    expect(sw('voice').getAttribute('aria-checked')).toBe('false');
    expect(patch).not.toHaveBeenCalled();
    fireEvent.click(button('discard'));
    expect(sw('voice').getAttribute('aria-checked')).toBe('true');
    expect(button('saveChanges').disabled).toBe(true);
    fireEvent.click(sw('voice'));
    fireEvent.click(sw('animations'));
    await act(async () => button('saveChanges').click());
    await act(() => new Promise((r) => setTimeout(r, 1)));
    expect(patch).toHaveBeenCalledTimes(1);
    expect(patch).toHaveBeenCalledWith({ voice: false, animations: false });
    expect(store.ui.settings?.voice).toBe(false);
    expect(sw('voice').getAttribute('aria-checked')).toBe('false');
    expect(button('saveChanges').disabled).toBe(true);
  });

  it('Relationships reads one plain domain product per row, the one of its From concept, never a pair with an arrow', () => {
    const { n, m } = hostileModel();
    n.label = 'Order';
    m.label = 'Customer';
    const { container } = render(<Relationships />);
    const cells = [...container.querySelectorAll('tbody tr td')].map((td) => td.textContent);
    expect(cells.slice(0, 4)).toEqual(['Order', PAYLOAD, 'Customer', n.domain?.name]);
    expect(container.querySelector('tbody')?.textContent).not.toContain('→');
  });

  it('Relationships name the chip of a relationship without a domain product, while its cell reads a dash', () => {
    const { n, m, a } = hostileModel();
    const o = addNode(store.s, { label: 'Note', sub: '', kind: 'concept', company: a, domain: null });
    addLink(store.s, o, m, 'rel', 560, 'mentions');
    const { container } = render(<Relationships />);
    const chips = [...container.querySelectorAll('.filters button')].map((b) => b.textContent);
    expect(chips).toContain('No domain product');
    expect(chips).not.toContain('—');
    expect(chips).toContain(n.domain?.name);
    const row = [...container.querySelectorAll('tbody tr')].find((tr) => tr.textContent?.includes('mentions')) as HTMLElement;
    expect(row.querySelectorAll('td')[3].textContent).toBe('—');
  });

  // proves: US-001/C9
  it('Audit log lists Date, Actor, Subject, Event and Object, with full dates, chips by category, a search and a CSV export of what they keep', () => {
    hostileModel();
    directory.audit = [
      { id: 2, at: '2026-11-25T15:24:00Z', actor: { kind: 'user', name: 'Ana Ruiz' }, kind: 'concept', what: 'Approved Customer', ok: true, origin: null, companyIds: [] },
      { id: 1, at: '2026-11-24T09:05:00Z', actor: { kind: 'user', name: 'Ben Ode' }, kind: 'setting', what: 'Voice input, "off"', ok: false, origin: null, companyIds: [] },
    ];
    directory.auditTotal = 2;
    directory.audit[0].proposalId = 'p-1';
    directory.audit.push(
      { id: 0, at: '2026-11-23T08:00:00Z', actor: { kind: 'user', id: 'u-77' }, kind: 'membership_added', what: 'Added to Builders', ok: true, origin: null, companyIds: [] },
    );
    directory.auditTotal = 3;
    const { container } = render(<AuditLog />);
    expect([...container.querySelectorAll('thead th')].map((th) => th.textContent)).toEqual(['Date', 'Actor', 'Subject', 'Event', 'Object']);
    const first = [...container.querySelectorAll('tbody tr')][0];
    expect([...first.querySelectorAll('td')].map((td) => td.textContent)).toEqual([expect.stringMatching(/^25 Nov 2026, \d{2}:\d{2}$/), 'Ana Ruiz', '—', 'Concept Approved', 'Approved Customer']);
    expect(first.querySelector('[role="status"]')?.textContent).toBe('Approved');
    // A person with no name reads as Account and their identifier, never as a role (decision 87).
    expect([...container.querySelectorAll('tbody tr')][2].querySelectorAll('td')[1].textContent).toBe('Account u-77');
    expect((container.querySelector('input.search') as HTMLInputElement).placeholder).toBe('Find an entry');
    expect([...container.querySelectorAll('.filters button')].map((b) => b.textContent)).toEqual(['All', 'Approvals', 'Access', 'Settings']);
    fireEvent.click(container.querySelector('.filters button[data-f="settings"]') as HTMLButtonElement);
    expect(container.querySelectorAll('tbody tr')).toHaveLength(1);
    const rows = [{ id: 1, e: directory.audit[1], at: '', date: '24 Nov 2026, 10:05', actor: 'Ben Ode', subject: '—', event: 'Setting changed', category: 'settings' as const, object: 'Voice input, "off"' }];
    expect(auditCsv(rows)).toBe('Date,Actor,Subject,Event,Object\r\n"24 Nov 2026, 10:05",Ben Ode,—,Setting changed,"Voice input, ""off"""\r\n');
  });

  // proves: decision 88
  it('Audit log names a changed setting and its new value in words from the entry\'s detail, and states the change with no approval badge', () => {
    hostileModel();
    const setting = (id: number, key: string, value: SettingChangedDetail['value'], what = `${key} changed`): AuditEntry => ({
      id,
      at: '2026-11-25T15:24:00Z',
      actor: { kind: 'user', name: 'Ana Ruiz' },
      kind: 'setting',
      what,
      ok: true,
      origin: null,
      companyIds: [],
      detail: { kind: 'setting_changed', key, value },
    });
    directory.audit = [
      setting(9, 'twoApprovers', true),
      setting(8, 'voice', false),
      setting(7, 'refresh', 'daily'),
      setting(6, 'refresh', '15 min'),
      setting(5, 'llmMonthlyTokenCap', 2_500_000),
      setting(4, 'ocrMonthlyPageCap', 0),
      setting(3, 'egressAllowlist', { entries: 1 }),
      setting(2, 'egressAllowlist', { entries: 3 }),
      // An entry written before details were recorded: its text is never shown in Object.
      { ...setting(1, 'voice', true, 'voice enabled'), detail: null },
    ];
    directory.auditTotal = directory.audit.length;
    const { container } = render(<AuditLog />);
    const cells = [...container.querySelectorAll('tbody tr')].map((tr) => [...tr.querySelectorAll('td')].slice(3).map((td) => td.textContent));
    expect(cells).toEqual([
      ['Setting changed', 'Four-eyes approval: Enabled'],
      ['Setting changed', 'Voice input: Disabled'],
      ['Setting changed', 'Refresh interval: Daily'],
      ['Setting changed', 'Refresh interval: 15 min'],
      ['Setting changed', 'Monthly token cap: 2,500,000'],
      ['Setting changed', 'Monthly text recognition pages: Disabled'],
      ['Setting changed', 'Allowed hosts: 1 host'],
      ['Setting changed', 'Allowed hosts: 3 hosts'],
      ['Setting changed', '—'],
    ]);
    expect(container.querySelector('tbody [role="status"]')).toBeNull();
    expect(container.querySelector('tbody')?.textContent).not.toMatch(/twoApprovers|voice|changed:|daily|egress|true|false/);
  });

  // proves: decision 88 (a test fails on a key of Settings without a name)
  it('Audit log has a name for every setting key of Settings that an Administrator can change', () => {
    const yaml = readFileSync(resolve(__dirname, '../../../../contracts/openapi.yaml'), 'utf8');
    const propertiesOf = (schema: string): string[] => {
      const start = yaml.indexOf(`\n    ${schema}:\n`);
      const end = yaml.slice(start + 1).search(/\n {4}[A-Za-z]/);
      const block = yaml.slice(start, start + 1 + end);
      return [...block.matchAll(/\n {8}([A-Za-z]+):\n/g)].map((m) => m[1]);
    };
    const keys = propertiesOf('Settings');
    const changeable = new Set(propertiesOf('SettingsPatch'));
    // Locked on (`approvalRequired`, `readOnlyConnectors`) or set by the platform operator (`companyMode`): never in a setting entry.
    const unchangeable = keys.filter((k) => !changeable.has(k));
    expect(unchangeable.sort()).toEqual(['approvalRequired', 'companyMode', 'readOnlyConnectors']);
    const changeableKeys = keys.filter((k) => changeable.has(k));
    expect(changeableKeys.length).toBeGreaterThan(15);
    for (const key of changeableKeys) {
      const text = settingChangeText({ kind: 'setting_changed', key, value: true });
      expect(text, key).not.toBe('—');
      expect(text.split(': ')[0], key).not.toBe(key);
    }
    expect(settingChangeText({ kind: 'setting_changed', key: 'someNewSetting', value: true })).toBe('—');
  });

  // proves: decision 88 (a mirrored platform entry reads the Detail text of O-01)
  it('Audit log reads an entry mirrored from the platform log with the Detail text of the platform audit log, its reason as text', () => {
    hostileModel();
    directory.audit = [
      {
        id: 2,
        at: '2026-11-25T15:24:00Z',
        actor: { kind: 'user', name: 'Platform admin' },
        kind: 'platform',
        what: `Opened a read-only support session: ${PAYLOAD}`,
        ok: true,
        origin: null,
        companyIds: [],
        detail: { kind: 'support_session_started', reason: PAYLOAD, minutes: 60 },
      },
      { id: 1, at: '2026-11-25T15:20:00Z', actor: { kind: 'user', name: 'Ana Ruiz' }, kind: 'auth', what: 'Sign-in failed', ok: false, origin: null, companyIds: [], detail: { kind: 'sign_in_failed', reason: 'no_organization' } },
      // proves: decision 93 (an erased operator's reason)
      {
        id: 0,
        at: '2026-11-25T15:10:00Z',
        actor: { kind: 'user', id: '5e0c41d2-7a3b-4c19-9d2e-1f6a8b3c4d50', name: null },
        kind: 'platform',
        what: 'Opened a read-only support session for 60 minutes',
        ok: true,
        origin: null,
        companyIds: [],
        detail: { kind: 'support_session_started', reason: null, minutes: 60 },
      },
    ];
    directory.auditTotal = 3;
    const { container } = render(<AuditLog />);
    const objects = [...container.querySelectorAll('tbody tr')].map((tr) => tr.querySelectorAll('td')[4].textContent);
    expect(objects).toEqual([`Reason: ${PAYLOAD} · 60 min`, 'No active organization', 'Reason erased · 60 min']);
    expect(container.querySelector('tbody img')).toBeNull();
  });

  // proves: US-001/C9
  it('Audit log names a system actor System and an erased one Account with the first eight characters of its id, inventing no name', () => {
    hostileModel();
    directory.audit = [
      { id: 3, at: '2026-11-25T15:24:00Z', actor: { kind: 'system', id: null, name: null }, kind: 'expire', what: 'session expired', ok: true, origin: null, companyIds: [] },
      { id: 2, at: '2026-11-25T15:20:00Z', actor: { kind: 'user', id: '9f3c2a71-5d1e-4b8a-9c0f-2e6d7a1b3c4d', name: null }, kind: 'approve', what: 'Pump approved', ok: true, origin: null, companyIds: [] },
      { id: 1, at: '2026-11-25T15:10:00Z', actor: { kind: 'user', id: '1b2c3d4e-0000-4000-8000-000000000001', name: 'Ana Ruiz' }, kind: 'approve', what: 'Valve approved', ok: true, origin: null, companyIds: [] },
    ];
    directory.auditTotal = 3;
    const { container } = render(<AuditLog />);
    const actors = [...container.querySelectorAll('tbody tr')].map((tr) => tr.querySelectorAll('td')[1]?.textContent);
    expect(actors).toEqual(['System', 'Account 9f3c2a71', 'Ana Ruiz']);
  });

  // proves: decision 87 (System is the platform itself, never the person behind an approval)
  it('Audit log reads System only for what the platform itself does: an approval without a name reads Account {id}, or — without an account', () => {
    hostileModel();
    directory.audit = [
      {
        id: 3,
        at: '2026-11-25T15:30:00Z',
        actor: { kind: 'system', id: null, name: null },
        kind: 'platform',
        what: 'Support session ended',
        ok: true,
        origin: null,
        companyIds: [],
        detail: { kind: 'support_session_ended', cause: 'expired' },
      },
      { id: 2, at: '2026-11-25T15:20:00Z', actor: { kind: 'user', id: '9f3c2a71-5d1e-4b8a-9c0f-2e6d7a1b3c4d', name: null }, kind: 'concept', what: 'Pump approved', ok: true, proposalId: 'p-2', origin: null, companyIds: [] },
      { id: 1, at: '2026-11-25T15:10:00Z', actor: { kind: 'user', id: null, name: null }, kind: 'concept', what: 'Valve approved', ok: true, proposalId: 'p-1', origin: null, companyIds: [] },
    ];
    directory.auditTotal = 3;
    const { container } = render(<AuditLog />);
    const rows = [...container.querySelectorAll('tbody tr')].map((tr) => [...tr.querySelectorAll('td')].map((td) => td.textContent));
    expect(rows.map((r) => r[1])).toEqual(['System', 'Account 9f3c2a71', '—']);
    expect(rows[0][4]).toBe('Expired');
    for (const approval of rows.slice(1)) expect(approval[1]).not.toBe('System');
  });

  // proves: decision 98 (an event is named from the catalogue, never by its stored kind)
  it('Audit log names every event from the catalogue and never shows a stored kind', () => {
    hostileModel();
    const entry = (id: number, kind: string, over: Partial<AuditEntry> = {}): AuditEntry => ({
      id,
      at: '2026-11-25T15:24:00Z',
      actor: { kind: 'user', name: 'Ana Ruiz' },
      kind,
      what: 'text the Studio does not show in Event',
      ok: true,
      origin: null,
      companyIds: [],
      ...over,
    });
    // Every kind `AuditEntryV1.kind` names, the proposal types of a decision, and kinds the API writes that the contract does not list.
    const kinds = ['concept', 'spec', 'relation', 'attr', 'bind', 'source', 'change', 'setting', 'groups', 'roles', 'company', 'agents', 'list', 'appearance', 'speech', 'learning', 'auth', 'platform', 'edit', 'export', 'ontology', 'governors'];
    directory.audit = [
      entry(30, 'concept', { proposalId: 'p-1' }),
      entry(29, 'relation', { proposalId: 'p-2', ok: false }),
      entry(28, 'attr', { proposalId: 'p-3' }),
      entry(27, 'bind', { proposalId: 'p-4' }),
      entry(26, 'change', { proposalId: 'p-5' }),
      entry(25, 'setting', { detail: { kind: 'setting_changed', key: 'voice', value: true } }),
      entry(24, 'platform', { detail: { kind: 'support_session_started', reason: 'Ticket 12', minutes: 60 } }),
      entry(23, 'auth', { detail: { kind: 'sign_in_failed', reason: 'invalid_credentials' } }),
      // A mirrored entry without a detail: the API says no action, so the Studio names none.
      entry(22, 'auth', { detail: null }),
      ...kinds.map((k, i) => entry(i + 1, k)),
    ];
    directory.auditTotal = directory.audit.length;
    const { container } = render(<AuditLog />);
    const events = [...container.querySelectorAll('tbody tr')].map((tr) => tr.querySelectorAll('td')[3].textContent ?? '');
    expect(events.slice(0, 9)).toEqual([
      'Concept Approved',
      'Relationship Rejected',
      'Property Approved',
      'Binding Approved',
      'Proposal Approved',
      'Setting changed',
      'Support session started',
      'Sign-in failed',
      '—',
    ]);
    for (const [i, text] of events.entries()) {
      for (const k of kinds) expect(text.split(/\s+/), `row ${i}`).not.toContain(k);
      expect(text, `row ${i}`).not.toMatch(/_/);
    }
  });

  // proves: US-001/C9
  // proves: FR-ADM-04
  it('Cost shows the month\'s calls, tokens and text recognition pages against their caps, the estimate, the period and the purposes', async () => {
    hostileModel();
    vi.spyOn(api, 'getCost').mockResolvedValue(cost);
    const { container } = render(<CostPage />);
    await act(() => new Promise((r) => setTimeout(r, 1)));
    expect(container.querySelector('[data-page="G-15"]')?.getAttribute('data-state')).toBe('ready');
    const figures = [...container.querySelectorAll('.figures > div')].map((d) => [d.querySelector('dt')?.textContent, d.querySelector('dd')?.textContent]);
    expect(figures).toEqual([
      ['Language model calls', '148'],
      ['Tokens', '474,050 of 2,000,000'],
      ['Pages read by text recognition', '36 of 1,000'],
      ['Estimated cost', '€1.87'],
    ]);
    expect([...container.querySelectorAll('.tbl thead th')].map((th) => th.textContent)).toEqual(['Purpose', 'Calls', 'Pages', 'Cost']);
    // A header of numbers aligns right with them.
    expect([...container.querySelectorAll('.tbl thead th')].map((th) => th.classList.contains('num'))).toEqual([false, true, true, true]);
    const rows = [...container.querySelectorAll('.tbl tbody tr')].map((tr) => [...tr.querySelectorAll('td')].map((td) => td.textContent));
    expect(rows).toEqual([
      ['Proposal bar', '121', '—', '€0.62'],
      ['Text recognition', '4', '36', '€0.26'],
    ]);
    expect(container.querySelector('.page-header')?.textContent).toBe('MonitorCost1–31 Oct 2026');
    expect(container.textContent).not.toMatch(/agent|registry|platform|allocated/i);
  });

  it('Cost reads a cap of 0 as Disabled, and a month with no call as its empty state, never as zeros', async () => {
    hostileModel();
    vi.spyOn(api, 'getCost').mockResolvedValue({ ...cost, llm: { ...cost.llm, tokenCap: 0, ocrPageCap: 0 } });
    const off = render(<CostPage />);
    await act(() => new Promise((r) => setTimeout(r, 1)));
    expect([...off.container.querySelectorAll('.figures dd')].map((d) => d.textContent).slice(1, 3)).toEqual(['Disabled', 'Disabled']);
    off.unmount();
    vi.spyOn(api, 'getCost').mockResolvedValue({ ...cost, llm: { ...cost.llm, calls: 0, tokensUsed: 0, ocrPagesUsed: 0, costEur: 0, byPurpose: [] } });
    const { container } = render(<CostPage />);
    await act(() => new Promise((r) => setTimeout(r, 1)));
    expect(container.querySelector('[data-page="G-15"]')?.getAttribute('data-state')).toBe('empty');
    // A title has no full stop.
    expect(container.querySelector('.page-content')?.textContent).toBe('No language model call this month');
    expect(container.querySelector('.figures')).toBeNull();
  });

  it('an unavailable cost endpoint shows the error state and the toast, and no figure', async () => {
    hostileModel();
    vi.spyOn(api, 'getCost').mockRejectedValue(new ApiError(404, { title: 'Not Found', status: 404, code: 'not_found' }));
    const { container } = render(<CostPage />);
    await act(() => new Promise((r) => setTimeout(r, 1)));
    expect(container.querySelector('[data-page="G-15"]')?.getAttribute('data-state')).toBe('error');
    expect(container.querySelector('.figures')).toBeNull();
    expect(store.ui.toasts.map((t) => [t.strong, t.text])).toEqual([['Unavailable', 'Not Found']]);
  });

});


describe('the audit log with no entry', () => {
  it('reads No entries and what is written there, with no action', () => {
    directory.audit = [];
    directory.loaded = true;
    const state = auditState();
    expect(state.kind).toBe('empty');
    if (state.kind !== 'empty') return;
    expect(t(state.title.key)).toBe('No entries');
    expect(state.sentence && t(state.sentence.key)).toBe('Every proposal, approval, sign-in and setting change is written here.');
    expect(state.action).toBeUndefined();
  });
});
