import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';

import type { Organization, OrganizationUser, PlatformAuditAction, PlatformAuditDetail, PlatformAuditEntry, Session } from '../api/types';
import { AccountControls } from '../auth/AccountControls';
import { auth } from '../auth/authStore';
import { CSRF, json, noContent, platformSession, problem, stubFetch, type FetchStub } from '../auth/fetchStub';
import { Header } from '../shell/Header';
import { store } from '../store/store';
import { createEventBus } from '../api/events';
import { createMockServer } from '../api/mock/server';
import type { Scene } from '../api/types';
import { actingText, minutesLeft, PlatformAccessBanner } from '../auth/PlatformAccessBanner';
import { AuditLog } from '../admin/pages/GovernancePages';
import { directory } from '../admin/adminData';
import { addExistingNote, addUserNote, emailTaken, removeText, resetNote, userStatus, userStatusText } from './OrganizationUsers';
import { formatDateTime } from '../i18n/i18n';
import { auditRow, platformAuditCsv } from './PlatformAudit';
import { platformDetailText } from './platformAuditText';
import { Gate } from '../auth/Gate';
import { PlatformPortal } from './PlatformPortal';

// The portal renders lists and dialogs, which jsdom lays out slowly under a full run.
vi.setConfig({ testTimeout: 30_000 });

const flush = () => act(() => new Promise((r) => setTimeout(r, 0)));
const input = (id: string) => document.getElementById(id) as HTMLInputElement;
const topDialog = () => {
  const all = document.querySelectorAll('.dlg');
  return all[all.length - 1] as HTMLElement;
};
const dialogTitle = () => topDialog().querySelector('.dh b')?.textContent;
const dialogMsg = () => topDialog().querySelector('.msg') as HTMLElement | null;
const footerButton = (label: string) => within(topDialog().querySelector('.df') as HTMLElement).getByRole('button', { name: label });
/** The list row holding this text; a toast may repeat it outside the table. */
const rowOf = (name: string) => screen.getAllByText(name).map((el) => el.closest('tr')).find((tr) => tr) as HTMLElement;
/** The row's primary button, or the item of its More actions menu, which the call opens. */
const rowAction = (name: string, label: string) => {
  const row = within(rowOf(name));
  const visible = row.queryByRole('button', { name: label });
  if (visible) return visible;
  fireEvent.click(row.getByRole('button', { name: 'More actions' }));
  return screen.getByRole('menuitem', { name: label });
};
/** The labels of a row's actions: the visible buttons, then the items of its More actions menu. */
const rowActionLabels = (name: string) => {
  const row = rowOf(name);
  const visible = [...row.querySelectorAll('.act button:not(.more)')].map((b) => b.textContent);
  const more = row.querySelector('.act button.more') as HTMLButtonElement | null;
  if (!more) return visible;
  fireEvent.click(more);
  const items = [...document.querySelectorAll('.dr-menu [role^="menuitem"]')].map((b) => b.textContent);
  fireEvent.keyDown(document.querySelector('.dr-menu') as HTMLElement, { key: 'Escape' });
  return [...visible, ...items];
};

const fresh = (n: number) => `test-password-${n}-${'x'.repeat(8)}`;

const org = (over: Partial<Organization> = {}): Organization => ({
  id: 'org-1',
  name: 'Acme',
  slug: 'acme',
  companyMode: 'multiple',
  status: 'active',
  companies: 2,
  users: 3,
  createdAt: '2026-09-01T09:00:00Z',
  disabledAt: null,
  ...over,
});

const user = (over: Partial<OrganizationUser> = {}): OrganizationUser => ({
  id: 'u-1',
  accountId: 'acc-1',
  email: 'ana@acme.example',
  name: 'Ana',
  department: 'Sales',
  status: 'active',
  mustChangePassword: false,
  locked: false,
  groups: [{ id: 'g-1', name: 'Administrators' }],
  createdAt: '2026-09-02T09:00:00Z',
  lastSignInAt: null,
  ...over,
});

const paged = <T,>(items: T[]) => json(200, { items, page: 1, pageSize: 200, total: items.length });

/** A platform session acting inside an organization, with 59 and a half minutes of its hour left. */
const actingSession = (id: string, name: string, over: Partial<Session> = {}): Session =>
  platformSession({
    csrfToken: 'acting-csrf-'.padEnd(43, 'z'),
    acting: { organization: { id, name, slug: id }, since: new Date(Date.now() - 30_000).toISOString(), until: new Date(Date.now() + 59.5 * 60_000).toISOString() },
    ...over,
  });

/** The mock server's fresh scene, its home company renamed. */
function sceneOf(company: string): Scene {
  const scene = createMockServer(createEventBus()).handle('GET', '/scene').body as Scene;
  scene.companies[0].name = company;
  return scene;
}

const ORGS = [org(), org({ id: 'org-2', name: 'Beta Ltd', slug: 'beta', companyMode: 'single', status: 'disabled', companies: 1, users: 0, disabledAt: '2026-09-20T09:00:00Z' })];
const USERS = [user(), user({ id: 'u-2', accountId: 'acc-2', email: 'bo@acme.example', name: 'Bo', status: 'disabled', groups: [] }), user({ id: 'u-3', accountId: 'acc-3', email: 'cy@acme.example', name: 'Cy', mustChangePassword: true })];
const GROUPS = [
  { id: 'g-1', name: 'Administrators', description: 'Administrator at tenant scope', memberCount: 1, roles: [] },
  { id: 'g-2', name: 'Builders', description: 'Builder at tenant scope', memberCount: 0, roles: [] },
];
const AUDIT: PlatformAuditEntry[] = [
  {
    id: 2,
    at: '2026-09-30T08:30:00Z',
    actor: { accountId: 'acc-sa', email: 'admin@platform.example', name: 'Platform admin' },
    action: 'organization_created',
    ok: true,
    organization: { id: 'org-1', name: 'Acme', slug: 'acme' },
    what: 'Created the organization Acme',
    detail: { kind: 'organization_created', name: 'Acme', companyMode: 'multiple' },
    clientIp: '10.0.0.1',
  },
  {
    id: 1,
    at: '2026-09-30T08:00:00Z',
    actor: null,
    action: 'sign_in_failed',
    ok: false,
    organization: null,
    what: 'A sign-in with an unknown email failed',
    detail: { kind: 'sign_in_failed', reason: 'invalid_credentials' },
    clientIp: '10.0.0.2',
  },
];

/** The published contract, read once for the tests that check the catalogue against its enums. */
const OPENAPI = readFileSync(resolve(__dirname, '../../../../contracts/openapi.yaml'), 'utf8');

/** The values of the enum of `field` in the schema `schema` of the published contract. */
function contractEnum(schema: string, field: string): string[] {
  const start = OPENAPI.indexOf(`\n    ${schema}:\n`);
  if (start < 0) throw new Error(`${schema} is not a schema of contracts/openapi.yaml`);
  const end = OPENAPI.slice(start + 1).search(/\n {4}[A-Za-z]/);
  const block = OPENAPI.slice(start, end < 0 ? undefined : start + 1 + end);
  const at = block.indexOf(`\n        ${field}:\n`);
  const line = at < 0 ? null : /enum: \[([^\]]+)\]/.exec(block.slice(at));
  if (!line) throw new Error(`${schema}.${field} has no enum in contracts/openapi.yaml`);
  return line[1].split(',').map((s) => s.trim());
}

function routes(): FetchStub {
  return stubFetch({
    'GET /auth/session': json(200, platformSession()),
    'GET /admin/organizations': paged(ORGS),
    'GET /admin/organizations/org-1': json(200, ORGS[0]),
    'GET /admin/organizations/org-1/users': paged(USERS),
    'GET /admin/organizations/org-1/groups': json(200, GROUPS),
    'GET /admin/audit': paged(AUDIT),
  });
}

/** The Add user button of the Add user page. */
const addUserButton = () => within(document.querySelector('.form-actions') as HTMLElement).getByRole('button', { name: 'Add user' });
/** The error shown beside a field of a form page. */
const fieldError = (id: string) => document.getElementById(`${id}Error`)?.textContent;
/** Fills the required fields of the Add user page. */
const fill = (name: string, email: string, password: string) => {
  fireEvent.change(input('auName'), { target: { value: name } });
  fireEvent.change(input('auEmail'), { target: { value: email } });
  fireEvent.change(input('auPassword'), { target: { value: password } });
};

/** A button of the page header. */
const pageButton = (label: string) => within(screen.getByTestId('page-header')).getByRole('button', { name: label });

async function openPortal(): Promise<FetchStub> {
  const stub = routes();
  await auth.boot();
  render(<PlatformPortal />);
  await flush();
  return stub;
}

async function openUsers(): Promise<FetchStub> {
  const stub = await openPortal();
  fireEvent.click(rowAction('Acme', 'Users'));
  await flush();
  // The users of an organization are a page of the portal, never a dialog holding a table.
  expect(location.pathname).toBe('/operator/organizations/org-1/users');
  expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Users of Acme');
  expect(document.querySelector('.dlg')).toBeNull();
  return stub;
}

afterEach(() => {
  cleanup();
  // The portal keeps its page in the address; each test opens it from the start.
  history.replaceState(null, '', '/');
  vi.unstubAllGlobals();
  store.ui.dialogs = [];
  store.ui.toasts = [];
});

describe('the platform portal', () => {
  // proves: FR-ACC-07 [part]
  // see issue 244, ui-contract section 12.5
  it('sits in the shell: the header with Operator\'s portal beside the product name, a rail of its own and the page header, no v1 window', async () => {
    await openPortal();
    expect(document.querySelector('#platform, .admin, .win, nav .grp')).toBeNull();
    const header = screen.getByTestId('shell-header');
    expect(header.querySelector('.wordmark')?.textContent).toBe('Ontaix');
    expect(header.querySelector('.frame-place')?.textContent).toBe('Operator\'s portal');
    // The organization's areas and its command menu are not part of the operator's portal.
    expect(header.querySelector('.search')).toBeNull();
    const rail = screen.getByTestId('operator-rail');
    expect(rail.classList.contains('rail')).toBe(true);
    expect([...rail.querySelectorAll('a.rail-item')].map((a) => [a.textContent, a.getAttribute('href'), a.getAttribute('aria-current')])).toEqual([
      ['Organizations', '/operator/organizations', 'page'],
      ['Audit log', '/operator/audit-log', null],
    ]);
    expect(location.pathname).toBe('/operator/organizations');
    const page = document.querySelector('[data-page="O-01"]') as HTMLElement;
    expect(page.getAttribute('data-state')).toBe('ready');
    expect(within(page.querySelector('.page-header') as HTMLElement).getByRole('heading', { level: 1 }).textContent).toBe('Organizations');
    const primary = page.querySelector('.ph-actions .btn.primary') as HTMLElement;
    expect(primary.textContent).toBe('New organization');
  });

  it('opens the audit log from its rail item at its own address', async () => {
    await openPortal();
    fireEvent.click(screen.getByRole('link', { name: 'Audit log' }));
    await flush();
    expect(location.pathname).toBe('/operator/audit-log');
    expect(screen.getByRole('link', { name: 'Audit log' }).getAttribute('aria-current')).toBe('page');
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Platform audit log');
  });

  it('offers the operator Change password and Sign out from the person menu, with the operator\'s name', async () => {
    await openPortal();
    const person = screen.getByTestId('shell-person');
    expect(person.textContent).toBe('A');
    fireEvent.click(person);
    expect(document.querySelector('.account-name')?.textContent).toBe('Admin');
    expect([...document.querySelectorAll('.account-menu [role="menuitem"]')].map((b) => b.textContent)).toEqual(['Change password', 'Sign out']);
  });

  it('reads No organizations on a new deployment, with New organization', async () => {
    const stub = routes();
    stub.on('GET /admin/organizations', paged([]));
    await auth.boot();
    render(<PlatformPortal />);
    await flush();
    const page = document.querySelector('[data-page="O-01"]') as HTMLElement;
    expect(page.getAttribute('data-state')).toBe('empty');
    expect(page.querySelector('.ps-title')?.textContent).toBe('No organizations');
    expect(page.querySelector('.ps-sentence')?.textContent).toBe('Create the first organization.');
    // The v1 label is gone from the page header and the empty state alike (US-001/C12).
    expect([...page.querySelectorAll('button')].map((b) => b.textContent)).toEqual(['New organization']);
    expect(document.body.textContent).not.toMatch(/Create an organization|\+ /);
    fireEvent.click(within(page.querySelector('.ps-centre') as HTMLElement).getByRole('button', { name: 'New organization' }));
    expect(dialogTitle()).toBe('New organization');
  });

  it('shows the error state when the organizations do not load, and reads them again on Try again', async () => {
    const stub = routes();
    stub.on('GET /admin/organizations', problem(503, 'unavailable', 'Unavailable'));
    await auth.boot();
    render(<PlatformPortal />);
    await flush();
    expect(document.querySelector('[data-page="O-01"]')?.getAttribute('data-state')).toBe('error');
    stub.on('GET /admin/organizations', paged(ORGS));
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
    await flush();
    expect(document.querySelector('[data-page="O-01"]')?.getAttribute('data-state')).toBe('ready');
  });

  // proves: FR-ACC-07 [part]
  // see issue 244 (Enabled before Disabled)
  it('orders the Access chips Enabled before Disabled', async () => {
    await openPortal();
    expect([...document.querySelectorAll('#lstOrganizations .filters button')].map((b) => b.textContent)).toEqual(['All', 'Enabled', 'Disabled']);
  });

  // proves: FR-ACC-07 [part]
  // see issue 231, ui-contract section 12.5
  it('lists the organizations with Organization, Access, Users and Created, with no lead sentence', async () => {
    await openPortal();
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Organizations');
    expect(document.querySelector('.lead')).toBeNull();
    // Workspaces is absent: `Organization` of the API names no workspace of the organization.
    expect([...document.querySelectorAll('.tbl th')].map((th) => th.textContent)).toEqual(['Organization', 'Access', 'Users', 'Created', '']);
    const acme = [...rowOf('Acme').querySelectorAll('td')].map((td) => td.textContent);
    expect(acme.slice(0, 4)).toEqual(['Acme', 'Enabled', '3', '01 Sept 2026']);
    const beta = [...rowOf('Beta Ltd').querySelectorAll('td')].map((td) => td.textContent);
    expect(beta.slice(0, 3)).toEqual(['Beta Ltd', 'Disabled', '0']);
    expect(document.body.textContent).not.toMatch(/Active|companies/);
    expect(rowActionLabels('Acme')).toEqual(['Enter', 'Users', 'Open', 'Rename', 'Disable']);
    expect(rowActionLabels('Beta Ltd')).toEqual(['Enter', 'Users', 'Open', 'Rename', 'Enable']);
  });

  it('creates an organization from the dialog, several companies by default, and shows a refusal in .msg', async () => {
    const stub = await openPortal();
    fireEvent.click(screen.getByRole('button', { name: 'New organization' }));
    expect(dialogTitle()).toBe('New organization');
    const select = document.getElementById('orgMode') as HTMLSelectElement;
    expect(select.value).toBe('multiple');
    expect([...select.options].map((o) => o.textContent)).toEqual(['Several companies', 'One company']);
    stub.on('POST /admin/organizations', problem(409, 'duplicate_organization', 'An organization named Acme already exists'));
    fireEvent.change(input('orgName'), { target: { value: 'Acme' } });
    fireEvent.click(footerButton('Create organization'));
    await flush();
    expect(dialogMsg()?.textContent).toBe('An organization named Acme already exists');
    expect(dialogTitle()).toBe('New organization');

    stub.on('POST /admin/organizations', json(201, org({ id: 'org-3', name: 'Gamma', slug: 'gamma', companyMode: 'single' })));
    stub.on('GET /admin/organizations', paged([...ORGS, org({ id: 'org-3', name: 'Gamma', slug: 'gamma', companyMode: 'single', users: 0 })]));
    fireEvent.change(input('orgName'), { target: { value: 'Gamma' } });
    fireEvent.change(select, { target: { value: 'single' } });
    fireEvent.click(footerButton('Create organization'));
    await flush();
    const call = stub.to('POST /admin/organizations')[1];
    expect(call.body).toEqual({ name: 'Gamma', companyMode: 'single' });
    expect(call.headers['x-csrf-token']).toBe(CSRF);
    expect(document.querySelector('.dlg')).toBeNull();
    expect(rowOf('Gamma')).not.toBeNull();
  });

  it('renames from its dialog and edits the company mode from the row', async () => {
    const stub = await openPortal();
    stub.on('PATCH /admin/organizations/org-1', json(200, org({ name: 'Acme Group' })));
    fireEvent.click(rowAction('Acme', 'Rename'));
    expect(dialogTitle()).toBe('Rename Acme');
    fireEvent.change(input('orgRename'), { target: { value: 'Acme Group' } });
    fireEvent.click(footerButton('Rename'));
    await flush();
    expect(stub.to('PATCH /admin/organizations/org-1')[0].body).toEqual({ name: 'Acme Group' });

    fireEvent.click(screen.getByText('Acme'));
    expect(dialogTitle()).toBe('Edit Acme');
    const select = document.getElementById('orgEditMode') as HTMLSelectElement;
    expect(select.value).toBe('multiple');
    fireEvent.change(select, { target: { value: 'single' } });
    fireEvent.click(footerButton('Save'));
    await flush();
    expect(stub.to('PATCH /admin/organizations/org-1')[1].body).toEqual({ companyMode: 'single' });
  });

  it('asks before disabling, with the danger button and the exact body', async () => {
    const stub = await openPortal();
    stub.on('POST /admin/organizations/org-1/disable', json(200, org({ status: 'disabled' })));
    fireEvent.click(rowAction('Acme', 'Disable'));
    expect(dialogTitle()).toBe('Disable Acme?');
    expect(topDialog().querySelector('.db')?.textContent).toBe('Every user of Acme is signed out and can no longer sign in. Its data is kept.');
    const disable = footerButton('Disable');
    expect(disable.className).toContain('danger');
    expect(stub.to('POST /admin/organizations/org-1/disable')).toHaveLength(0);
    fireEvent.click(disable);
    await flush();
    expect(stub.to('POST /admin/organizations/org-1/disable')).toHaveLength(1);
  });

  // proves: FR-AUD-04 [part]
  // see decision 87
  it('shows the platform audit log with Date, Person, Event, Organization, Account and Detail, each person by name, never an email', async () => {
    await openPortal();
    fireEvent.click(screen.getByRole('link', { name: 'Audit log' }));
    await flush();
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Platform audit log');
    expect(document.querySelector('.lead')).toBeNull();
    expect([...document.querySelectorAll('.tbl th')].map((th) => th.textContent)).toEqual(['Date', 'Person', 'Event', 'Organization', 'Account', 'Detail']);
    const created = [...rowOf('Organization created').querySelectorAll('td')].map((td) => td.textContent);
    expect(created).toEqual([formatDateTime(AUDIT[0].at), 'Platform admin', 'Organization created', 'Acme', '—', 'Acme · Several ontologies']);
    const failed = [...rowOf('Sign-in failed').querySelectorAll('td')].map((td) => td.textContent);
    expect(failed).toEqual([formatDateTime(AUDIT[1].at), '—', 'Sign-in failed', '—', '—', 'Wrong email or password']);
    // The header's account controls show the signed-in operator's email; the log shows none.
    expect(document.getElementById('lstPlatformAudit')?.textContent).not.toMatch(/organization_created|sign_in_failed|invalid_credentials|@platform\.example/);
    expect(screen.getByRole('button', { name: 'Export CSV' }).getAttribute('data-act')).toBe('exportCsv');
  });

  // proves: FR-AUD-04 [part]
  // see decision 87
  it('names a person and an account the API could not resolve by the first eight characters of their identifier, and the platform itself System', () => {
    const erased = '9f3c2a71-5d1e-4b8a-9c0f-2e6d7a1b3c4d';
    const target = '1b2c3d4e-0000-4000-8000-000000000001';
    const updated = auditRow({ ...AUDIT[0], actor: { accountId: erased, email: 'gone@acme.example', name: null }, action: 'account_updated', targetAccountId: target, targetAccountName: null, detail: { kind: 'account_updated', fields: ['name', 'groups'] } });
    expect([updated.person, updated.account, updated.detail]).toEqual(['Account 9f3c2a71', 'Account 1b2c3d4e', 'Changed: Name, Groups']);
    const named = auditRow({ ...AUDIT[0], action: 'account_disabled', targetAccountId: target, targetAccountName: 'Mia Chen', detail: null });
    expect([named.account, named.detail]).toEqual(['Mia Chen', '—']);
    expect(auditRow({ ...AUDIT[0], actor: null, action: 'session_expired', detail: null }).person).toBe('System');
    expect(auditRow({ ...AUDIT[0], actor: null, action: 'support_session_ended', detail: { kind: 'support_session_ended', cause: 'expired' } }).person).toBe('System');
    expect(auditRow({ ...AUDIT[0], actor: null, action: 'sign_in_locked', detail: { kind: 'sign_in_locked', state: 'locked', minutes: 15 } }).person).toBe('—');
  });

  it('exports the rows it shows as CSV with the headers of its columns, Account and Detail included', () => {
    const rows = [auditRow(AUDIT[0]), auditRow({ ...AUDIT[1], organization: { id: 'org-2', name: 'Beta, "Ltd"', slug: 'beta' } })];
    expect(platformAuditCsv(rows)).toBe(
      'Date,Person,Event,Organization,Account,Detail\r\n' +
        `"${formatDateTime(AUDIT[0].at)}",Platform admin,Organization created,Acme,—,Acme · Several ontologies\r\n` +
        `"${formatDateTime(AUDIT[1].at)}",—,Sign-in failed,"Beta, ""Ltd""",—,Wrong email or password\r\n`,
    );
  });

  // proves: FR-AUD-04 [part]
  // see decision 87
  it('reads each kind of detail in words', () => {
    const detail = (d: PlatformAuditDetail) => platformDetailText(d);
    expect(detail({ kind: 'sign_in_locked', state: 'locked', minutes: 15 })).toBe('Locked for 15 min');
    expect(detail({ kind: 'sign_in_locked', state: 'refused_while_locked', minutes: 15 })).toBe('Refused during a 15 min lock');
    expect(detail({ kind: 'password_change_failed', reason: 'policy' })).toBe('Password policy not met');
    expect(detail({ kind: 'organization_renamed', before: 'Acme', after: 'Acme Group' })).toBe('Acme → Acme Group');
    expect(detail({ kind: 'organization_company_mode', companyMode: 'single' })).toBe('One ontology');
    expect(detail({ kind: 'support_session_started', reason: 'Ticket 12', minutes: 60 })).toBe('Reason: Ticket 12 · 60 min');
    // see decision 93 (the reason is null once the operator who typed it was erased)
    expect(detail({ kind: 'support_session_started', reason: null, minutes: 60 })).toBe('Reason erased · 60 min');
    expect(detail({ kind: 'support_session_ended', cause: 'entered_organization' })).toBe('Ended to enter the organization');
    expect(detail({ kind: 'organization_exited', cause: 'access_expired' })).toBe('Access time ended');
    expect(platformDetailText(null)).toBe('—');
  });

  // proves: FR-AUD-04 [part]
  // see decision 87 (a value the catalogue does not name fails the wording test)
  it('names every reason, state, cause, field and mode the contract allows, and never shows a raw value', () => {
    const values: [string, string, (v: string) => PlatformAuditDetail][] = [
      ['SignInFailedDetail', 'reason', (v) => ({ kind: 'sign_in_failed', reason: v }) as PlatformAuditDetail],
      ['SignInLockedDetail', 'state', (v) => ({ kind: 'sign_in_locked', state: v, minutes: 15 }) as PlatformAuditDetail],
      ['PasswordChangeFailedDetail', 'reason', (v) => ({ kind: 'password_change_failed', reason: v }) as PlatformAuditDetail],
      ['AccountUpdatedDetail', 'fields', (v) => ({ kind: 'account_updated', fields: [v] }) as PlatformAuditDetail],
      ['OrganizationCompanyModeDetail', 'companyMode', (v) => ({ kind: 'organization_company_mode', companyMode: v }) as PlatformAuditDetail],
      ['SupportSessionEndedDetail', 'cause', (v) => ({ kind: 'support_session_ended', cause: v }) as PlatformAuditDetail],
      ['OrganizationExitedDetail', 'cause', (v) => ({ kind: 'organization_exited', cause: v }) as PlatformAuditDetail],
    ];
    for (const [schema, field, make] of values) {
      const allowed = contractEnum(schema, field);
      expect(allowed.length, `${schema}.${field}`).toBeGreaterThan(1);
      const texts = allowed.map((v) => platformDetailText(make(v)));
      for (const [i, text] of texts.entries()) {
        expect(text, `${schema}.${field} ${allowed[i]}`).not.toMatch(/_|^—$/);
        expect(text, `${schema}.${field} ${allowed[i]}`).not.toBe(allowed[i]);
      }
      expect(new Set(texts).size, `${schema}.${field}`).toBe(allowed.length);
    }
    expect(platformDetailText({ kind: 'organization_exited', cause: 'some_new_cause' } as unknown as PlatformAuditDetail)).toBe('—');
    expect(platformDetailText({ kind: 'some_new_kind' } as unknown as PlatformAuditDetail)).toBe('—');
  });

  // proves: FR-AUD-04 [part]
  // see decision 87 (every value is rendered as text)
  it('renders the reason of a support session as plain text, never as HTML or Markdown', async () => {
    const reason = '<img src=x onerror=alert(1)> **bold** [link](http://x.example)';
    const stub = await openPortal();
    stub.on('GET /admin/audit', paged([{ ...AUDIT[0], action: 'support_session_started', detail: { kind: 'support_session_started', reason, minutes: 60 } }]));
    fireEvent.click(screen.getByRole('link', { name: 'Audit log' }));
    await flush();
    const cell = rowOf('Support session started').querySelectorAll('td')[5];
    expect(cell.textContent).toBe(`Reason: ${reason} · 60 min`);
    expect(cell.children).toHaveLength(0);
    expect(document.querySelector('#lstPlatformAudit img, #lstPlatformAudit a, #lstPlatformAudit strong')).toBeNull();
  });

  /** Every action code the API may write to the platform audit log: the enum of
   *  `PlatformAction` in the published contract. */
  const API_ACTIONS = ((): PlatformAuditAction[] => {
    const yaml = readFileSync(resolve(__dirname, '../../../../contracts/openapi.yaml'), 'utf8');
    const schema = yaml.slice(yaml.indexOf('\n    PlatformAction:\n'));
    const line = /\n {6}type: string\n {6}enum: \[([^\]]+)\]/.exec(schema);
    if (!line) throw new Error('PlatformAction has no enum in contracts/openapi.yaml');
    return line[1].split(',').map((s) => s.trim() as PlatformAuditAction);
  })();

  it('names every action the API writes, and never shows a raw code', () => {
    expect(API_ACTIONS.length).toBeGreaterThan(20);
    const rows = API_ACTIONS.map((action, i) => auditRow({ ...AUDIT[0], id: i, action }));
    const texts = rows.map((r) => r.event);
    for (const [i, text] of texts.entries()) {
      expect(text, API_ACTIONS[i]).not.toMatch(/_/);
      expect(text, API_ACTIONS[i]).not.toBe(API_ACTIONS[i]);
      expect(text, API_ACTIONS[i]).not.toBe('—');
    }
    expect(new Set(texts).size).toBe(API_ACTIONS.length);
    expect(texts.join(' ')).not.toMatch(/super admin/i);
  });

  it('shows a dash, not the code, for an action it has no name for', () => {
    expect(auditRow({ ...AUDIT[0], action: 'some_new_event' as PlatformAuditAction }).event).toBe('—');
  });
});

describe('the users of an organization', () => {
  it('maps the status texts', () => {
    expect(userStatusText(userStatus(user()))).toBe('Active');
    expect(userStatusText(userStatus(user({ status: 'disabled', locked: true })))).toBe('Disabled');
    expect(userStatusText(userStatus(user({ locked: true, mustChangePassword: true })))).toBe('Locked');
    expect(userStatusText(userStatus(user({ mustChangePassword: true })))).toBe('Must change password');
  });

  // proves: FR-ACC-07 [part]
  // see decision 95 (a dialog never holds a table)
  it('lists them on a page with groups and status and the row actions, Add user and Add existing account in its header', async () => {
    await openUsers();
    const page = document.querySelector('[data-page="O-01"]') as HTMLElement;
    expect(page.getAttribute('data-state')).toBe('ready');
    expect([...page.querySelectorAll('.tbl th')].map((th) => th.textContent)).toEqual(['Name', 'Email', 'Groups', 'Status', '']);
    expect([...rowOf('Ana').querySelectorAll('td')].slice(0, 4).map((td) => td.textContent)).toEqual(['Ana', 'ana@acme.example', 'Administrators', 'Active']);
    expect([...rowOf('Bo').querySelectorAll('td')].slice(2, 4).map((td) => td.textContent)).toEqual(['—', 'Disabled']);
    expect([...rowOf('Cy').querySelectorAll('td')][3].textContent).toBe('Must change password');
    expect(rowActionLabels('Ana')).toEqual(['Edit', 'Reset password', 'Disable', 'Remove from organization']);
    expect(rowActionLabels('Bo')).toEqual(['Edit', 'Reset password', 'Enable', 'Remove from organization']);
    expect([...(page.querySelector('.ph-actions') as HTMLElement).querySelectorAll('.btn')].map((b) => b.textContent)).toEqual(['Add user', 'Add existing account']);
    expect(pageButton('Add user').className).toContain('primary');
    expect(pageButton('Add existing account').className).not.toContain('primary');
    // No action of the portal carries a sign (decision 94).
    expect(document.body.textContent).not.toMatch(/\+ /);
    // While its users show, Organizations stays the current item of the rail.
    expect(within(screen.getByTestId('operator-rail')).getByRole('link', { name: 'Organizations' }).getAttribute('aria-current')).toBe('page');
  });

  // proves: FR-ACC-07 [part]
  // see decision 95
  it('goes back to the organizations from the breadcrumb', async () => {
    await openUsers();
    const back = within(screen.getByTestId('page-header')).getByRole('link', { name: 'Organizations' });
    expect(back.getAttribute('href')).toBe('/operator/organizations');
    fireEvent.click(back);
    await flush();
    expect(location.pathname).toBe('/operator/organizations');
    expect(rowOf('Acme')).not.toBeNull();
  });

  it('opens at its own address, naming the organization it reads', async () => {
    history.replaceState(null, '', '/operator/organizations/org-1/users');
    const stub = await openPortal();
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Users of Acme');
    expect(stub.to('GET /admin/organizations/org-1')).toHaveLength(1);
    expect(rowOf('Ana')).not.toBeNull();
  });

  // proves: FR-ACC-07 [part]
  // see decision 95
  it('reads No users for an organization without members, with Add user', async () => {
    history.replaceState(null, '', '/operator/organizations/org-1/users');
    const stub = routes();
    stub.on('GET /admin/organizations/org-1/users', paged([]));
    await auth.boot();
    render(<PlatformPortal />);
    await flush();
    const page = document.querySelector('[data-page="O-01"]') as HTMLElement;
    expect(page.getAttribute('data-state')).toBe('empty');
    expect(page.querySelector('.ps-title')?.textContent).toBe('No users');
    expect([...page.querySelectorAll('.ps-centre button')].map((b) => b.textContent)).toEqual(['Add user']);
  });

  it('shows Not found for an organization that does not exist, and the error state when the users do not load', async () => {
    history.replaceState(null, '', '/operator/organizations/org-9/users');
    const stub = routes();
    stub.on('GET /admin/organizations/org-9', problem(404, 'not_found', 'No organization has this id'));
    stub.on('GET /admin/organizations/org-9/users', problem(404, 'not_found', 'No organization has this id'));
    await auth.boot();
    render(<PlatformPortal />);
    await flush();
    expect(document.querySelector('[data-page="O-01"]')?.getAttribute('data-state')).toBe('not-found');
    cleanup();

    history.replaceState(null, '', '/operator/organizations/org-1/users');
    stub.on('GET /admin/organizations/org-1/users', problem(503, 'unavailable', 'Unavailable'));
    render(<PlatformPortal />);
    await flush();
    expect(document.querySelector('[data-page="O-01"]')?.getAttribute('data-state')).toBe('error');
    stub.on('GET /admin/organizations/org-1/users', paged(USERS));
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
    await flush();
    expect(document.querySelector('[data-page="O-01"]')?.getAttribute('data-state')).toBe('ready');
  });

  // proves: FR-ACC-07 [part]
  // see decision 96 (a form of more than three fields is a page, never a dialog)
  it('opens Add user as a page with the way back, its five fields, Cancel and Add user', async () => {
    await openUsers();
    fireEvent.click(pageButton('Add user'));
    await flush();
    expect(location.pathname).toBe('/operator/organizations/org-1/users/new');
    expect(document.querySelector('.dlg')).toBeNull();
    const page = document.querySelector('[data-page="O-01"]') as HTMLElement;
    expect(page.querySelector('h1')?.textContent).toBe('Add user');
    const crumbs = [...page.querySelectorAll('.ph-crumbs a')].map((a) => [a.textContent, a.getAttribute('href')]);
    expect(crumbs).toEqual([
      ['Organizations', '/operator/organizations'],
      ['Users of Acme', '/operator/organizations/org-1/users'],
    ]);
    const labels = [...page.querySelectorAll('.field > label, .field > legend')].map((l) => l.textContent);
    expect(labels).toEqual(['Name Required', 'Email Required', 'Department', 'Initial password Required', 'Groups']);
    expect(input('auPassword').type).toBe('password');
    expect(input('auPassword').autocomplete).toBe('new-password');
    expect(document.getElementById('auPasswordHelp')?.textContent).toBe(addUserNote());
    expect([...page.querySelectorAll('.chk b')].map((b) => b.textContent)).toEqual(['Administrators', 'Builders']);
    // A group reads by its name only; its stored description carries v1's words (R4).
    expect(page.querySelector('.chk small')).toBeNull();
    expect(page.textContent).not.toMatch(/tenant/i);
    expect([...page.querySelectorAll('.form-actions button')].map((b) => b.textContent)).toEqual(['Cancel', 'Add user']);
    expect(document.body.textContent).not.toMatch(/\+ |Add a user/);
    // Organizations stays the current item of the rail.
    expect(within(screen.getByTestId('operator-rail')).getByRole('link', { name: 'Organizations' }).getAttribute('aria-current')).toBe('page');
    fireEvent.click(within(page.querySelector('.form-actions') as HTMLElement).getByRole('button', { name: 'Cancel' }));
    await flush();
    expect(location.pathname).toBe('/operator/organizations/org-1/users');
  });

  // proves: FR-ACC-07 [part]
  // see decision 96
  it('says beside each field what is missing, and sends nothing', async () => {
    const stub = await openUsers();
    fireEvent.click(pageButton('Add user'));
    await flush();
    fireEvent.click(addUserButton());
    await flush();
    expect(fieldError('auName')).toBe('Enter a name.');
    expect(fieldError('auEmail')).toBe('Enter an email.');
    expect(fieldError('auPassword')).toBe('Enter an initial password.');
    expect(input('auName').getAttribute('aria-invalid')).toBe('true');
    expect(document.activeElement).toBe(input('auName'));
    expect(stub.to('POST /admin/organizations/org-1/users')).toHaveLength(0);
  });

  // proves: FR-ACC-07 [part]
  // see decision 96
  it('points an email that already has an account to Add existing account, beside the Email field', async () => {
    const stub = await openUsers();
    fireEvent.click(pageButton('Add user'));
    await flush();
    fill('Ana', 'ana@beta.example', fresh(7));
    stub.on('POST /admin/organizations/org-1/users', problem(409, 'email_taken', 'An account with this email exists'));
    fireEvent.click(addUserButton());
    await flush();
    expect(fieldError('auEmail')).toBe(emailTaken());
    expect(document.activeElement).toBe(input('auEmail'));
    expect(input('auPassword').value).toBe('');
    expect(location.pathname).toBe('/operator/organizations/org-1/users/new');
  });

  // proves: FR-ACC-07 [part]
  // see decision 96
  it('adds a user with an initial password and the groups ticked; a refused password reads beside its field, another refusal at the top', async () => {
    const stub = await openUsers();
    fireEvent.click(pageButton('Add user'));
    await flush();
    fireEvent.click(document.querySelectorAll<HTMLInputElement>('.chk input[type=checkbox]')[1]);
    fill('Dee', 'dee@acme.example', fresh(4));

    stub.on('POST /admin/organizations/org-1/users', problem(422, 'password_rejected', 'This password is too common. Choose another.'));
    fireEvent.click(addUserButton());
    await flush();
    expect(fieldError('auPassword')).toBe('This password is too common. Choose another.');
    expect(input('auPassword').value).toBe('');
    expect(input('auName').value).toBe('Dee');

    fireEvent.change(input('auPassword'), { target: { value: fresh(8) } });
    stub.on('POST /admin/organizations/org-1/users', problem(503, 'unavailable', 'The directory is unavailable'));
    fireEvent.click(addUserButton());
    await flush();
    expect(document.querySelector('[data-page="O-01"] [role="alert"]')?.textContent).toBe('Refused The directory is unavailable');
    expect(input('auPassword').value).toBe('');

    fireEvent.change(input('auPassword'), { target: { value: fresh(5) } });
    const dee = user({ id: 'u-4', name: 'Dee', email: 'dee@acme.example', groups: [{ id: 'g-2', name: 'Builders' }] });
    stub.on('POST /admin/organizations/org-1/users', json(201, dee));
    stub.on('GET /admin/organizations/org-1/users', paged([...USERS, dee]));
    fireEvent.click(addUserButton());
    await flush();
    const calls = stub.to('POST /admin/organizations/org-1/users');
    expect(calls[2].body).toEqual({ name: 'Dee', email: 'dee@acme.example', department: null, password: fresh(5), groupIds: ['g-2'] });
    expect(calls[2].headers['x-csrf-token']).toBe(CSRF);
    expect(location.pathname).toBe('/operator/organizations/org-1/users');
    expect(rowOf('Dee')).not.toBeNull();
    expect(store.ui.toasts.map((t) => t.text)).toContain('Dee');
  });

  it('adds an existing account by email with the groups ticked, showing a refusal in .msg', async () => {
    const stub = await openUsers();
    fireEvent.click(pageButton('Add existing account'));
    await flush();
    expect(dialogTitle()).toBe('Add an existing account');
    expect(topDialog().querySelector('.dh span')?.textContent).toBe('to Acme');
    const dlg = topDialog();
    expect([...dlg.querySelectorAll('.form > label')].map((l) => l.textContent)).toEqual(['Email', 'Groups']);
    expect(screen.getByLabelText('Email')).toBe(input('aeEmail'));
    expect(input('aeEmail').type).toBe('email');
    expect(dlg.querySelector('input[type=password]')).toBeNull();
    expect(dialogMsg()?.textContent).toBe(addExistingNote());
    expect([...dlg.querySelectorAll('.chk b')].map((b) => b.textContent)).toEqual(['Administrators', 'Builders']);
    expect(dlg.querySelector('.chk small')).toBeNull();
    expect(dlg.textContent).not.toMatch(/tenant/i);
    // A dialog closes by ×, Escape or Cancel (ui-contract section 2.7).
    expect([...(dlg.querySelector('.df') as HTMLElement).querySelectorAll('button')].map((b) => b.textContent)).toEqual(['Cancel', 'Add account']);
    fireEvent.click(dlg.querySelectorAll<HTMLInputElement>('.chk input[type=checkbox]')[1]);
    fireEvent.change(input('aeEmail'), { target: { value: ' dee@beta.example ' } });

    stub.on('POST /admin/organizations/org-1/memberships', problem(404, 'account_not_found', 'No account has this email'));
    fireEvent.click(footerButton('Add account'));
    await flush();
    expect(dialogTitle()).toBe('Add an existing account');
    expect(dialogMsg()?.textContent).toBe('No account has this email');
    stub.on('POST /admin/organizations/org-1/memberships', problem(409, 'already_member', 'Already a member of Acme'));
    fireEvent.click(footerButton('Add account'));
    await flush();
    expect(dialogMsg()?.textContent).toBe('Already a member of Acme');

    const dee = user({ id: 'u-4', accountId: 'acc-4', name: 'Dee', email: 'dee@beta.example', groups: [{ id: 'g-2', name: 'Builders' }] });
    stub.on('POST /admin/organizations/org-1/memberships', json(201, dee));
    stub.on('GET /admin/organizations/org-1/users', paged([...USERS, dee]));
    fireEvent.click(footerButton('Add account'));
    await flush();
    const calls = stub.to('POST /admin/organizations/org-1/memberships');
    expect(calls).toHaveLength(3);
    expect(calls[2].body).toEqual({ email: 'dee@beta.example', groupIds: ['g-2'] });
    expect(calls[2].headers['x-csrf-token']).toBe(CSRF);
    expect(document.querySelector('.dlg')).toBeNull();
    expect(rowOf('Dee')).not.toBeNull();
    expect(store.ui.toasts.map((t) => t.text)).toContain('Dee');
  });

  it('asks before removing a user from the organization, with the danger button and the exact body', async () => {
    const stub = await openUsers();
    stub.on('DELETE /admin/organizations/org-1/users/u-1', noContent());
    fireEvent.click(rowAction('Ana', 'Remove from organization'));
    expect(dialogTitle()).toBe('Remove Ana from Acme?');
    expect(topDialog().querySelector('.db')?.textContent).toBe(removeText('Acme'));
    expect(removeText('Acme')).toBe(
      'They lose access to Acme at once: their groups here are dropped and their sessions in it end. Their account and their other organizations stay, and their history here is kept.',
    );
    const remove = footerButton('Remove');
    expect(remove.className).toContain('danger');
    expect(footerButton('Cancel')).toBeInTheDocument();
    expect(stub.to('DELETE /admin/organizations/org-1/users/u-1')).toHaveLength(0);
    stub.on('GET /admin/organizations/org-1/users', paged(USERS.filter((u) => u.id !== 'u-1')));
    fireEvent.click(remove);
    await flush();
    const [call] = stub.to('DELETE /admin/organizations/org-1/users/u-1');
    expect(call.headers['x-csrf-token']).toBe(CSRF);
    expect(document.querySelector('.dlg')).toBeNull();
    expect(screen.queryByText('ana@acme.example')).toBeNull();
    expect(store.ui.toasts.map((t) => t.text)).toContain('Ana');
  });

  it('shows a refused removal as a toast and keeps the user', async () => {
    const stub = await openUsers();
    stub.on('DELETE /admin/organizations/org-1/users/u-1', problem(403, 'forbidden', 'Not allowed'));
    fireEvent.click(rowAction('Ana', 'Remove from organization'));
    fireEvent.click(footerButton('Remove'));
    await flush();
    expect(store.ui.toasts.map((t) => t.text)).toContain('Not allowed');
    expect(rowOf('Ana')).not.toBeNull();
  });

  it('resets a password from its dialog with the note', async () => {
    const stub = await openUsers();
    stub.on('PUT /admin/organizations/org-1/users/u-1/password', noContent());
    fireEvent.click(rowAction('Ana', 'Reset password'));
    expect(dialogTitle()).toBe('Reset password for Ana');
    expect(screen.getByLabelText('New password')).toBe(input('rpPassword'));
    expect(input('rpPassword').autocomplete).toBe('new-password');
    expect(dialogMsg()?.textContent).toBe(resetNote());
    expect(resetNote()).toContain('The password applies to every organization of the account.');
    fireEvent.change(input('rpPassword'), { target: { value: fresh(6) } });
    fireEvent.click(footerButton('Reset password'));
    await flush();
    const [call] = stub.to('PUT /admin/organizations/org-1/users/u-1/password');
    expect(call.body).toEqual({ newPassword: fresh(6) });
    expect(call.headers['x-csrf-token']).toBe(CSRF);
    expect(document.querySelector('.dlg')).toBeNull();
  });

  // see ui-contract section 2.7 (a dialog closes by ×, Escape or Cancel)
  it('closes a dialog of the portal with Cancel, sending nothing', async () => {
    const stub = await openPortal();
    fireEvent.click(rowAction('Acme', 'Open'));
    fireEvent.change(input('supportReason'), { target: { value: 'Ticket 12' } });
    fireEvent.click(footerButton('Cancel'));
    await flush();
    expect(document.querySelector('.dlg')).toBeNull();
    expect(stub.to('POST /admin/organizations/org-1/support-session')).toHaveLength(0);
  });

  // proves: FR-ACC-07 [part]
  // see decision 96 (Edit holds three fields, so it stays a dialog)
  it('edits a user in a dialog of three fields: Name, Department and Groups', async () => {
    await openUsers();
    fireEvent.click(rowAction('Ana', 'Edit'));
    await flush();
    const dlg = topDialog();
    expect([...dlg.querySelectorAll('.form > label')].map((l) => l.textContent)).toEqual(['Name', 'Department', 'Groups']);
    expect([...(dlg.querySelector('.df') as HTMLElement).querySelectorAll('button')].map((b) => b.textContent)).toEqual(['Cancel', 'Save']);
  });

  it('edits the name, department and groups', async () => {
    const stub = await openUsers();
    stub.on('PATCH /admin/organizations/org-1/users/u-1', json(200, user({ name: 'Ana B' })));
    fireEvent.click(rowAction('Ana', 'Edit'));
    await flush();
    expect(dialogTitle()).toBe('Edit Ana');
    const checks = topDialog().querySelectorAll<HTMLInputElement>('.chk input[type=checkbox]');
    expect([...checks].map((c) => c.checked)).toEqual([true, false]);
    fireEvent.click(checks[0]);
    fireEvent.click(checks[1]);
    fireEvent.change(input('euName'), { target: { value: 'Ana B' } });
    fireEvent.click(footerButton('Save'));
    await flush();
    expect(stub.to('PATCH /admin/organizations/org-1/users/u-1')[0].body).toEqual({ name: 'Ana B', department: 'Sales', groupIds: ['g-2'] });
  });

  it('asks before disabling a user', async () => {
    const stub = await openUsers();
    stub.on('POST /admin/organizations/org-1/users/u-1/disable', json(200, user({ status: 'disabled' })));
    fireEvent.click(rowAction('Ana', 'Disable'));
    expect(dialogTitle()).toBe('Disable Ana?');
    expect(topDialog().querySelector('.db')?.textContent).toBe('They are signed out and can no longer sign in.');
    expect(footerButton('Disable').className).toContain('danger');
    fireEvent.click(footerButton('Disable'));
    await flush();
    expect(stub.to('POST /admin/organizations/org-1/users/u-1/disable')).toHaveLength(1);
  });
});

describe('entering an organization', () => {
  it('leaves the address of the operator\'s portal, so the Studio opens on its first page and not on Not found', async () => {
    const stub = routes();
    await auth.boot();
    render(<Gate studio={<div data-testid="studio" />} />);
    await flush();
    expect(location.pathname).toBe('/operator/organizations');
    stub.on('POST /admin/organizations/org-1/enter', json(200, actingSession('org-1', 'Acme')));
    fireEvent.click(rowAction('Acme', 'Enter'));
    fireEvent.click(footerButton('Enter'));
    await flush();
    expect(screen.getByTestId('studio')).toBeInTheDocument();
    expect(location.pathname).toBe('/');
  });

  it('asks first, then opens the Studio with the banner and Exit, which returns to the portal', async () => {
    const stub = await openPortal();
    const acting = actingSession('org-1', 'Acme');
    stub.on('POST /admin/organizations/org-1/enter', json(200, acting));
    fireEvent.click(rowAction('Acme', 'Enter'));
    expect(dialogTitle()).toBe('Enter Acme?');
    expect(topDialog().textContent).toContain('You act inside Acme with every role, as platform operator. Everything you do there is recorded in its audit log.');
    fireEvent.click(footerButton('Enter'));
    await flush();
    expect(stub.to('POST /admin/organizations/org-1/enter')[0].headers['x-csrf-token']).toBe(CSRF);
    expect(auth.state.mode).toBe('studio');
    expect(auth.state.session?.acting?.organization.name).toBe('Acme');

    cleanup();
    render(
      <>
        <Header />
        <PlatformAccessBanner />
      </>,
    );
    const banner = document.getElementById('platformAccess') as HTMLElement;
    expect(banner.querySelector('span')?.textContent).toBe(actingText('Acme', 60));
    expect(banner.textContent).toBe('Acting in Acme as platform operator · 60 min leftExit');
    expect((document.getElementById('status') as HTMLElement).classList.contains('on')).toBe(false);
    stub.on('POST /admin/exit', json(200, platformSession()));
    fireEvent.click(screen.getByRole('button', { name: 'Exit' }));
    await flush();
    expect(stub.to('POST /admin/exit')[0].headers['x-csrf-token']).toBe(acting.csrfToken);
    expect(auth.state.mode).toBe('platform');
    expect(document.getElementById('platformAccess')).toBeNull();
  });

  it('shows a refusal as a toast and stays in the portal', async () => {
    const stub = await openPortal();
    stub.on('POST /admin/organizations/org-2/enter', problem(409, 'organization_disabled', 'The organization is disabled; enable it first'));
    fireEvent.click(rowAction('Beta Ltd', 'Enter'));
    fireEvent.click(footerButton('Enter'));
    await flush();
    expect(auth.state.mode).toBe('platform');
    expect(store.ui.toasts.map((t) => t.text)).toContain('The organization is disabled; enable it first');
  });

  it('counts the minutes left and reads the session again once the hour has ended', async () => {
    expect(minutesLeft(new Date(1_000_000 + 61_000).toISOString(), 1_000_000)).toBe(2);
    expect(minutesLeft(new Date(1_000_000 - 5).toISOString(), 1_000_000)).toBe(0);
    const stub = await openPortal();
    stub.on('GET /auth/session', json(200, platformSession()));
    store.ui.status = 'ready';
    stub.on('GET /scene', json(200, sceneOf('Acme Co')));
    auth.replaceSession(actingSession('org-1', 'Acme', { acting: { organization: { id: 'org-1', name: 'Acme', slug: 'acme' }, since: new Date(Date.now() - 3_600_000).toISOString(), until: new Date(Date.now() - 1_000).toISOString() } }));
    await flush();
    cleanup();
    render(<PlatformAccessBanner />);
    await flush();
    expect(stub.to('GET /auth/session').length).toBe(2);
    expect(auth.state.mode).toBe('platform');
    expect(document.getElementById('platformAccess')).toBeNull();
    store.ui.status = 'loading';
  });

  it('drops the scene of the organization left when its answer lands after the next one', async () => {
    const stub = await openPortal();
    let releaseAlpha: (res: Response) => void = () => undefined;
    const slowAlpha = new Promise<Response>((resolve) => {
      releaseAlpha = resolve;
    });
    stub.on('GET /scene', () => slowAlpha);
    stub.on('POST /admin/exit', json(200, platformSession()));
    store.ui.status = 'ready';
    auth.replaceSession(actingSession('org-1', 'Acme'));
    await flush();
    expect(auth.state.mode).toBe('studio');
    await auth.exitOrganization();
    expect(auth.state.mode).toBe('platform');
    expect(store.s.companies).toEqual([]);
    stub.on('GET /scene', json(200, sceneOf('Beta Co')));
    auth.replaceSession(actingSession('org-2', 'Beta Ltd'));
    await flush();
    expect(store.s.companies.map((c) => c.name)).toEqual(['Beta Co']);
    releaseAlpha(json(200, sceneOf('Alpha Co')));
    await flush();
    await flush();
    expect(store.s.companies.map((c) => c.name)).toEqual(['Beta Co']);
    await auth.exitOrganization();
    store.ui.status = 'loading';
  });

  it('marks the audit log entries written through platform access', () => {
    directory.audit = [
      { id: 2, at: '2026-09-30T09:05:00Z', actor: { kind: 'user', id: 'u-9', name: 'Admin', platformAccountId: 'acc-sa' }, kind: 'concept', what: 'Approved Boiler', ok: true, origin: null, companyIds: [] },
      { id: 1, at: '2026-09-30T09:00:00Z', actor: { kind: 'user', id: 'u-1', name: 'Ana' }, kind: 'concept', what: 'Approved Pump', ok: true, origin: null, companyIds: [] },
    ];
    render(<AuditLog />);
    // The Actor column marks an entry written by a super admin acting inside the organization.
    const rows = Array.from(document.querySelectorAll('tbody tr')).map((row) => [row.children[1].textContent, row.children[4].textContent]);
    expect(rows).toEqual([
      ['Admin · support session', 'Approved Boiler'],
      ['Ana', 'Approved Pump'],
    ]);
    directory.audit = [];
  });
});

describe('a support session', () => {
  it('opens from the Open dialog into the Studio with the pill and End support, then returns to the portal', async () => {
    const stub = await openPortal();
    const support = platformSession({
      csrfToken: 'support-csrf-'.padEnd(43, 'z'),
      support: { organization: { id: 'org-1', name: 'Acme', slug: 'acme' }, until: '2026-09-30T10:00:00Z', reason: 'Ticket 12' },
    });
    stub.on('POST /admin/organizations/org-1/support-session', json(200, support));
    fireEvent.click(rowAction('Acme', 'Open'));
    expect(dialogTitle()).toBe('Open Acme');
    expect(topDialog().querySelector('.dh span')?.textContent).toBe('A read-only support session for 60 minutes, recorded in its audit log');
    // The operator is told who reads the reason before typing it (security review of decision 87).
    const help = document.getElementById('supportReasonHelp') as HTMLElement;
    expect(help.textContent).toBe('The Administrators of Acme read this reason in their audit log.');
    expect(input('supportReason').getAttribute('aria-describedby')).toBe('supportReasonHelp');
    fireEvent.change(input('supportReason'), { target: { value: 'Ticket 12' } });
    expect([...(topDialog().querySelector('.df') as HTMLElement).querySelectorAll('button')].map((b) => b.textContent)).toEqual(['Cancel', 'Open']);
    fireEvent.click(footerButton('Open'));
    await flush();
    expect(stub.to('POST /admin/organizations/org-1/support-session')[0].body).toEqual({ reason: 'Ticket 12' });
    expect(auth.state.mode).toBe('studio');
    expect(auth.state.session?.support?.organization.name).toBe('Acme');

    cleanup();
    render(
      <>
        <Header />
        <AccountControls />
      </>,
    );
    const pill = document.getElementById('status') as HTMLElement;
    expect(pill.classList.contains('on')).toBe(true);
    expect(pill.querySelector('span')?.textContent).toBe('Support · Acme · read-only');
    stub.on('DELETE /admin/support-session', json(200, platformSession()));
    fireEvent.click(screen.getByRole('button', { name: 'End support' }));
    await flush();
    expect(stub.to('DELETE /admin/support-session')[0].headers['x-csrf-token']).toBe(support.csrfToken);
    expect(auth.state.mode).toBe('platform');
  });
});
