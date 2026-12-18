/**
 * `Users of <organization>`: the organization's accounts on a page of the operator's portal, with
 * Add user and Add existing account in its header, the row actions Edit, Reset password, Disable
 * or Enable and Remove from organization, and the dialogs behind them. Passwords typed here live
 * in component state only until the call answers, and are cleared after every submit.
 */
import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { useNavigate, useParams } from 'react-router';

import { confirmDialog } from '../admin/actions';
import { attempt, failed, fetchAll } from '../admin/adminData';
import { List, type Column } from '../admin/List';
import { RowActions } from '../admin/RowActions';
import { api } from '../api/client';
import { ApiError, type Group, type Organization, type OrganizationUser } from '../api/types';
import { t, useT } from '../i18n/i18n';
import { BusyButton } from '../shell/busy';
import { store } from '../store/store';
import { Page } from '../ui/Page';
import type { PageState } from '../ui/PageState';
import { addUserPath, OPERATOR_ORGANIZATIONS, usersPath } from './operatorPaths';
import { PlatformDialog } from './PlatformDialog';

const ACT = (w: number) => ({ width: `${w}px`, textAlign: 'center' as const });

export const addUserNote = (): string => t('platform.user.addNote');
export const emailTaken = (): string => t('platform.user.emailTaken');
export const addExistingNote = (): string => t('platform.user.addExistingNote');
export const resetNote = (): string => t('platform.user.resetNote');

export type UserStatus = 'active' | 'disabled' | 'locked' | 'mustChangePassword';

export function userStatus(u: Pick<OrganizationUser, 'status' | 'locked' | 'mustChangePassword'>): UserStatus {
  if (u.status === 'disabled') return 'disabled';
  if (u.locked) return 'locked';
  if (u.mustChangePassword) return 'mustChangePassword';
  return 'active';
}

/** The status as the list shows it: `Active`, `Disabled`, `Locked` or `Must change password`. */
export const userStatusText = (status: UserStatus): string => t(`platform.users.status.${status}`);

interface UserRow extends Record<string, unknown> {
  id: string;
  u: OrganizationUser;
  name: string;
  email: string;
  groups: string;
  statusCode: UserStatus;
  /** The status text in the portal language; the filter pills and the search read it. */
  status: string;
}

type Load = { kind: 'loading' } | { kind: 'failed' } | { kind: 'missing' } | { kind: 'ready'; org: Organization; users: OrganizationUser[] };

/**
 * The organization and its users, read again whenever `rev` changes; what was read before stays
 * shown while the next answer loads. An organization the API does not know is Not found; any
 * other refusal is the error state of the page, with a toast.
 */
function useOrganizationUsers(organizationId: string, rev: number): Load {
  const [load, setLoad] = useState<Load>({ kind: 'loading' });
  useEffect(() => {
    let live = true;
    Promise.all([api.getOrganization(organizationId), fetchAll((p) => api.listOrganizationUsers(organizationId, p))]).then(
      ([org, users]) => {
        if (live) setLoad({ kind: 'ready', org, users });
      },
      (err: unknown) => {
        if (!live) return;
        if (err instanceof ApiError && err.status === 404) {
          setLoad({ kind: 'missing' });
          return;
        }
        failed(err, t('common.lead.unavailable'));
        setLoad({ kind: 'failed' });
      },
    );
    return () => {
      live = false;
    };
  }, [organizationId, rev]);
  return load;
}

/**
 * The users of one organization, a page of the operator's portal at
 * `/operator/organizations/:organizationId/users`: the breadcrumb back to Organizations, the
 * header with Add user and Add existing account, the table and its row actions.
 */
export function OrganizationUsersPage() {
  const t = useT();
  const { organizationId = '' } = useParams();
  const [rev, setRev] = useState(0);
  const refresh = useCallback(() => setRev((r) => r + 1), []);
  const load = useOrganizationUsers(organizationId, rev);
  const org = load.kind === 'ready' ? load.org : null;
  const users = load.kind === 'ready' ? load.users : [];
  const title = org ? t('platform.users.title', { organization: org.name }) : t('operator.rail.organizations');
  const navigate = useNavigate();
  const addUser = () => void navigate(addUserPath(organizationId));
  let state: PageState;
  if (load.kind === 'loading') state = { kind: 'loading' };
  else if (load.kind === 'missing') state = { kind: 'not-found' };
  else if (load.kind === 'failed') state = { kind: 'error', failed: { key: 'state.failed', params: { page: title } }, reference: null, onRetry: refresh };
  else if (!users.length) state = { kind: 'empty', title: { key: 'operator.users.empty.title' }, action: { label: 'platform.users.addUser', onClick: addUser } };
  else state = { kind: 'ready' };
  const rows: UserRow[] = users.map((u) => ({
    id: u.id,
    u,
    name: u.name,
    email: u.email,
    groups: u.groups.map((g) => g.name).join(', ') || '—',
    statusCode: userStatus(u),
    status: userStatusText(userStatus(u)),
  }));
  const columns: Column[] = [
    { label: t('platform.users.column.name'), key: 'name' },
    { label: t('platform.users.column.email'), key: 'email' },
    { label: t('platform.users.column.groups'), key: 'groups' },
    { label: t('platform.users.column.status'), key: 'status' },
    // Three buttons (40, 96 and 56 wide plus 22 of padding and border each), two 6px gaps and the
    // cell padding: 290px.
    { label: '', w: '290px' },
  ];
  return (
    <Page
      id="O-01"
      crumbs={[{ label: t('operator.rail.organizations'), to: OPERATOR_ORGANIZATIONS }]}
      title={title}
      state={state}
      actions={
        org ? (
          <>
            <button className="btn primary" data-act="addUser" onClick={addUser}>
              {t('platform.users.addUser')}
            </button>
            <button className="btn" data-act="addExisting" onClick={() => addExistingAccountDialog(org, refresh)}>
              {t('platform.users.addExisting')}
            </button>
          </>
        ) : undefined
      }
    >
      <div className="lst-host" id="lstOrganizationUsers" style={{ height: '100%' }}>
        {org ? (
          <List
            key={rev}
            columns={columns}
            rows={rows}
            rowKey={(r) => r.id}
            searchKeys={['name', 'email', 'groups', 'status']}
            filterKey="status"
            pageSize={40}
            renderRow={(r) => (
              <>
                <td>
                  <b>{r.name}</b>
                </td>
                <td className="wrap" style={{ color: 'var(--ink-2)' }}>{r.email}</td>
                <td>{r.groups}</td>
                <td>
                  <span className={`st${r.statusCode === 'disabled' ? ' off' : r.statusCode === 'active' ? '' : ' pend'}`}>
                    <i></i>
                    {r.status}
                  </span>
                </td>
                <td className="act">
                  <RowActions
                    id={`usr-${r.u.id}`}
                    primary={
                      <button data-fn="edit" style={ACT(40)} onClick={() => editUserDialog(org, r.u, refresh)}>
                        {t('common.edit')}
                      </button>
                    }
                    items={[
                      { label: t('platform.users.resetPassword'), icon: 'key', group: 1, attrs: { 'data-fn': 'reset' }, act: () => resetPasswordDialog(org, r.u, refresh) },
                      r.u.status === 'disabled'
                        ? { label: t('common.enable'), icon: 'power', group: 2, attrs: { 'data-fn': 'enable' }, act: () => void enableUser(org, r.u, refresh) }
                        : { label: t('common.disable'), icon: 'power', group: 2, danger: true, attrs: { 'data-fn': 'disable' }, act: () => disableUserDialog(org, r.u, refresh) },
                      { label: t('platform.users.remove'), icon: 'delete', group: 3, danger: true, attrs: { 'data-fn': 'remove' }, act: () => removeUserDialog(org, r.u, refresh) },
                    ]}
                  />
                </td>
              </>
            )}
            footer={(l) => t('platform.users.footer', { n: l.filter((r) => r.statusCode === 'active').length })}
          />
        ) : null}
      </div>
    </Page>
  );
}

/**
 * The organization's groups as checkboxes, in the reference's `.chk` rows, each by its name. The
 * group's stored description is not shown: it carries v1's words ("at tenant scope").
 */
function GroupChoices({ orgId, selected, onChange }: { orgId: string; selected: string[]; onChange: (ids: string[]) => void }) {
  const t = useT();
  const [groups, setGroups] = useState<Group[]>([]);
  useEffect(() => {
    let live = true;
    api.listOrganizationGroups(orgId).then(
      (gs) => {
        if (live) setGroups(gs);
      },
      (err: unknown) => failed(err, t('common.lead.unavailable')),
    );
    return () => {
      live = false;
    };
  }, [orgId]);
  const toggle = (id: string, on: boolean) => onChange(on ? [...selected, id] : selected.filter((x) => x !== id));
  return (
    <div style={{ display: 'grid', gap: '6px' }}>
      {groups.map((g) => (
        <label className="chk" key={g.id}>
          <input type="checkbox" checked={selected.includes(g.id)} onChange={(e) => toggle(g.id, e.target.checked)} />
          <span>
            <b>{g.name}</b>
          </span>
        </label>
      ))}
    </div>
  );
}

/** The groups field of a dialog form: its label, then the checkboxes. */
function GroupChecks(props: { orgId: string; selected: string[]; onChange: (ids: string[]) => void }) {
  const t = useT();
  return (
    <>
      <label>{t('platform.user.groups')}</label>
      <GroupChoices {...props} />
    </>
  );
}

type AddUserField = 'name' | 'email' | 'password';

/** The identifier of the input of each field that can show an error. */
const FIELD_ID: Record<AddUserField, string> = { name: 'auName', email: 'auEmail', password: 'auPassword' };

/**
 * Add user, a page of the operator's portal at `/operator/organizations/:organizationId/users/new`,
 * as a form of five fields is never a dialog: Name, Email, Department, Initial password and
 * Groups, with Cancel and Add user. What is missing, an email that already has an account and a
 * refused password are said beside their field; any other refusal at the top. The password lives
 * in component state only until the call answers, and is cleared after every submit.
 */
export function AddUserPage() {
  const t = useT();
  const navigate = useNavigate();
  const { organizationId = '' } = useParams();
  const [load, setLoad] = useState<{ kind: 'loading' } | { kind: 'failed' } | { kind: 'missing' } | { kind: 'ready'; org: Organization }>({ kind: 'loading' });
  const [attempt, setAttempt] = useState(0);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [department, setDepartment] = useState('');
  const [password, setPassword] = useState('');
  const [groupIds, setGroupIds] = useState<string[]>([]);
  const [errors, setErrors] = useState<Partial<Record<AddUserField, string>>>({});
  const [refusal, setRefusal] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api.getOrganization(organizationId).then(
      (org) => {
        if (live) setLoad({ kind: 'ready', org });
      },
      (err: unknown) => {
        if (!live) return;
        if (err instanceof ApiError && err.status === 404) return setLoad({ kind: 'missing' });
        failed(err, t('common.lead.unavailable'));
        setLoad({ kind: 'failed' });
      },
    );
    return () => {
      live = false;
    };
  }, [organizationId, attempt]);
  const org = load.kind === 'ready' ? load.org : null;
  const back = usersPath(organizationId);
  const title = t('platform.users.addUser');
  const showErrors = (found: Partial<Record<AddUserField, string>>) => {
    setErrors(found);
    const first = (['name', 'email', 'password'] as AddUserField[]).find((f) => found[f]);
    if (first) document.getElementById(FIELD_ID[first])?.focus();
  };
  const add = async () => {
    setRefusal(null);
    const missing: Partial<Record<AddUserField, string>> = {
      name: name.trim() ? undefined : t('platform.user.nameMissing'),
      email: email.trim() ? undefined : t('platform.user.emailMissing'),
      password: password ? undefined : t('platform.user.passwordMissing'),
    };
    showErrors(missing);
    if (missing.name || missing.email || missing.password) return;
    try {
      const u = await api.createOrganizationUser(organizationId, { name: name.trim(), email: email.trim(), department: department.trim() || null, password, groupIds });
      setPassword('');
      store.toast2(t('platform.user.added'), u.name);
      void navigate(back);
    } catch (err) {
      setPassword('');
      // An email that already has an account is added through Add existing account instead.
      if (err instanceof ApiError && err.problem.code === 'email_taken') showErrors({ email: emailTaken() });
      else if (err instanceof ApiError && err.problem.code === 'password_rejected') showErrors({ password: err.problem.detail || err.problem.title });
      else setRefusal(err instanceof ApiError ? err.problem.detail || err.problem.title : (err as Error).message);
    }
  };
  let state: PageState;
  if (load.kind === 'loading') state = { kind: 'loading' };
  else if (load.kind === 'missing') state = { kind: 'not-found' };
  else if (load.kind === 'failed') state = { kind: 'error', failed: { key: 'state.failed', params: { page: title } }, reference: null, onRetry: () => setAttempt((n) => n + 1) };
  else state = { kind: 'ready' };
  const field = (f: AddUserField, label: string, input: (described: string | undefined) => ReactNode, help?: { id: string; text: string }) => (
    <div className="field">
      <label htmlFor={FIELD_ID[f]}>
        {label} <span className="req">{t('common.form.required')}</span>
      </label>
      {input([help?.id, errors[f] ? `${FIELD_ID[f]}Error` : undefined].filter(Boolean).join(' ') || undefined)}
      {help ? (
        <span className="field-help" id={help.id}>
          {help.text}
        </span>
      ) : null}
      {errors[f] ? (
        <span className="field-error" id={`${FIELD_ID[f]}Error`}>
          {errors[f]}
        </span>
      ) : null}
    </div>
  );
  return (
    <Page
      id="O-01"
      crumbs={[
        { label: t('operator.rail.organizations'), to: OPERATOR_ORGANIZATIONS },
        { label: org ? t('platform.users.title', { organization: org.name }) : t('operator.rail.organizations'), to: back },
      ]}
      title={title}
      state={state}
    >
      <form
        className="create-form"
        noValidate
        onSubmit={(e: FormEvent) => {
          e.preventDefault();
          void add();
        }}
      >
        {refusal ? (
          <p className="ps-line" role="alert">
            <b>{t('common.lead.refused')}</b> {refusal}
          </p>
        ) : null}
        {field('name', t('platform.user.name'), (d) => (
          <input id="auName" value={name} maxLength={120} aria-invalid={errors.name ? 'true' : undefined} aria-describedby={d} onChange={(e) => setName(e.target.value)} />
        ))}
        {field('email', t('platform.user.email'), (d) => (
          <input id="auEmail" type="email" autoComplete="off" value={email} maxLength={254} aria-invalid={errors.email ? 'true' : undefined} aria-describedby={d} onChange={(e) => setEmail(e.target.value)} />
        ))}
        <div className="field">
          <label htmlFor="auDept">{t('platform.user.department')}</label>
          <input id="auDept" value={department} maxLength={120} onChange={(e) => setDepartment(e.target.value)} />
        </div>
        {field(
          'password',
          t('platform.user.initialPassword'),
          (d) => (
            <input id="auPassword" type="password" autoComplete="new-password" value={password} aria-invalid={errors.password ? 'true' : undefined} aria-describedby={d} onChange={(e) => setPassword(e.target.value)} />
          ),
          { id: 'auPasswordHelp', text: addUserNote() },
        )}
        <fieldset className="field">
          <legend>{t('platform.user.groups')}</legend>
          <GroupChoices orgId={organizationId} selected={groupIds} onChange={setGroupIds} />
        </fieldset>
        <div className="form-actions">
          <button type="button" className="btn" onClick={() => void navigate(back)}>
            {t('common.cancel')}
          </button>
          <BusyButton type="button" className="btn primary" onClick={add}>
            {t('platform.user.add')}
          </BusyButton>
        </div>
      </form>
    </Page>
  );
}

export function addExistingAccountDialog(org: Organization, done: () => void): void {
  store.openDialog({ render: (close) => <AddExistingAccount org={org} close={close} done={done} /> });
}

/** An account of another organization joins this one: its email and the groups it takes here. */
function AddExistingAccount({ org, close, done }: { org: Organization; close: () => void; done: () => void }) {
  const t = useT();
  const [email, setEmail] = useState('');
  const [groupIds, setGroupIds] = useState<string[]>([]);
  return (
    <PlatformDialog
      title={t('platform.user.addExistingTitle')}
      sub={t('platform.user.addExistingSub', { organization: org.name })}
      close={close}
      label={t('platform.user.addAccount')}
      note={addExistingNote()}
      onSave={() =>
        api.addOrganizationMembership(org.id, { email: email.trim(), groupIds }).then((u) => {
          store.toast2(t('platform.user.added'), u.name);
          done();
        })
      }
    >
      <label htmlFor="aeEmail">{t('platform.user.email')}</label>
      <input id="aeEmail" type="email" autoComplete="off" value={email} maxLength={254} onChange={(e) => setEmail(e.target.value)} />
      <GroupChecks orgId={org.id} selected={groupIds} onChange={setGroupIds} />
    </PlatformDialog>
  );
}

export function editUserDialog(org: Organization, u: OrganizationUser, done: () => void): void {
  store.openDialog({ render: (close) => <EditUser org={org} u={u} close={close} done={done} /> });
}

function EditUser({ org, u, close, done }: { org: Organization; u: OrganizationUser; close: () => void; done: () => void }) {
  const t = useT();
  const [name, setName] = useState(u.name);
  const [department, setDepartment] = useState(u.department || '');
  const [groupIds, setGroupIds] = useState<string[]>(u.groups.map((g) => g.id));
  return (
    <PlatformDialog
      title={t('platform.user.editTitle', { name: u.name })}
      sub={u.email}
      close={close}
      label={t('common.save')}
      onSave={() =>
        api.updateOrganizationUser(org.id, u.id, { name: name.trim(), department: department.trim() || null, groupIds }).then((next) => {
          store.toast2(t('platform.user.saved'), next.name);
          done();
        })
      }
    >
      <label htmlFor="euName">{t('platform.user.name')}</label>
      <input id="euName" value={name} maxLength={120} onChange={(e) => setName(e.target.value)} />
      <label htmlFor="euDept">{t('platform.user.department')}</label>
      <input id="euDept" value={department} maxLength={120} onChange={(e) => setDepartment(e.target.value)} />
      <GroupChecks orgId={org.id} selected={groupIds} onChange={setGroupIds} />
    </PlatformDialog>
  );
}

export function resetPasswordDialog(org: Organization, u: OrganizationUser, done: () => void): void {
  store.openDialog({ render: (close) => <ResetPassword org={org} u={u} close={close} done={done} /> });
}

function ResetPassword({ org, u, close, done }: { org: Organization; u: OrganizationUser; close: () => void; done: () => void }) {
  const t = useT();
  const [password, setPassword] = useState('');
  return (
    <PlatformDialog
      title={t('platform.user.resetTitle', { name: u.name })}
      close={close}
      label={t('platform.user.reset')}
      note={resetNote()}
      onRefused={() => setPassword('')}
      onSave={() =>
        api.resetOrganizationUserPassword(org.id, u.id, password).then(() => {
          setPassword('');
          store.toast2(t('platform.user.passwordReset'), u.name);
          done();
        })
      }
    >
      <label htmlFor="rpPassword">{t('platform.user.newPassword')}</label>
      <input id="rpPassword" type="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} />
    </PlatformDialog>
  );
}

/** `Disable <name>?` in the reference's `confirmDialog` with a `danger` button. */
export function disableUserDialog(org: Organization, u: OrganizationUser, done: () => void): void {
  confirmDialog(
    t('platform.user.disableTitle', { name: u.name }),
    t('platform.user.disableBody'),
    t('common.disable'),
    () =>
      attempt(() => api.disableOrganizationUser(org.id, u.id)).then((res) => {
        if (!res) return;
        store.toast2(t('platform.user.disabled'), u.name);
        done();
      }),
    true,
  );
}

/** `Remove <name> from <organization>?` in the reference's `confirmDialog` with a `danger` button. */
export function removeUserDialog(org: Organization, u: OrganizationUser, done: () => void): void {
  confirmDialog(
    t('platform.user.removeTitle', { name: u.name, organization: org.name }),
    removeText(org.name),
    t('platform.user.remove'),
    () =>
      attempt(() => api.removeOrganizationUser(org.id, u.id)).then((res) => {
        if (res === null) return;
        store.toast2(t('platform.user.removed'), u.name);
        done();
      }),
    true,
  );
}

/** The body of the removal confirmation. */
export const removeText = (organization: string): string => t('platform.user.removeBody', { organization });

export function enableUser(org: Organization, u: OrganizationUser, done: () => void): Promise<void> {
  return attempt(() => api.enableOrganizationUser(org.id, u.id)).then((res) => {
    if (!res) return;
    store.toast2(t('platform.user.enabled'), u.name);
    done();
  });
}
