/**
 * The operator's portal, the platform operator's home when no support session is open: the
 * shell's header with `Operator's portal` beside the product name and the person menu, a rail of
 * its own with Organizations and Audit log, and the page of the address in the work area. No
 * area of an organization, no search.
 */
import { BrowserRouter, Link, Navigate, Route, Routes, useLocation } from 'react-router';

import { auth, useAuth } from '../auth/authStore';
import { openChangePassword } from '../auth/ChangePasswordDialog';
import { initialsOf, PersonMenu, type PersonMenuItem } from '../frame/AccountMenu';
import { Icon } from '../frame/icons';
import { t, type MessageKey } from '../i18n/i18n';
import { Dialog } from '../shell/Dialog';
import { useTableCellLabels } from '../shell/tableCellLabels';
import { Toasts } from '../shell/Toasts';
import { OPERATOR_ADD_USER, OPERATOR_AUDIT_LOG, OPERATOR_ORGANIZATIONS, OPERATOR_USERS } from './operatorPaths';
import { AddUserPage, OrganizationUsersPage } from './OrganizationUsers';
import { Organizations } from './Organizations';
import { PlatformAudit } from './PlatformAudit';

const RAIL: { path: string; label: MessageKey; icon: 'organizations' | 'auditLog' }[] = [
  { path: OPERATOR_ORGANIZATIONS, label: 'operator.rail.organizations', icon: 'organizations' },
  { path: OPERATOR_AUDIT_LOG, label: 'operator.rail.audit', icon: 'auditLog' },
];

export function PlatformPortal() {
  useTableCellLabels();
  return (
    <BrowserRouter>
      <OperatorFrame />
    </BrowserRouter>
  );
}

function OperatorFrame() {
  const { pathname } = useLocation();
  return (
    <div className="frame" data-testid="operator-frame">
      <a className="skip-link" href="#main">
        {t('shell.skipToContent')}
      </a>
      <header className="frame-header" data-testid="shell-header">
        <Link to={OPERATOR_ORGANIZATIONS} className="wordmark">
          <i></i>
          {t('shell.header.product')}
        </Link>
        <span className="frame-place">{t('operator.place')}</span>
        <OperatorPerson />
      </header>
      <div className="frame-body">
        <nav className="rail rail-operator" aria-label={t('operator.place')} data-testid="operator-rail">
          <div className="rail-top">
            {RAIL.map((item) => (
              <Link key={item.path} to={item.path} className="rail-item" aria-current={pathname === item.path || pathname.startsWith(`${item.path}/`) ? 'page' : undefined}>
                <Icon name={item.icon} size={20} />
                <span>{t(item.label)}</span>
              </Link>
            ))}
          </div>
        </nav>
        <main className="work" data-testid="shell-main" id="main" tabIndex={-1}>
          <Routes>
            <Route path={OPERATOR_ORGANIZATIONS} element={<Organizations />} />
            <Route path={OPERATOR_USERS} element={<OrganizationUsersPage />} />
            <Route path={OPERATOR_ADD_USER} element={<AddUserPage />} />
            <Route path={OPERATOR_AUDIT_LOG} element={<PlatformAudit />} />
            <Route path="*" element={<Navigate replace to={OPERATOR_ORGANIZATIONS} />} />
          </Routes>
        </main>
      </div>
      <Toasts />
      <Dialog />
    </div>
  );
}

/** The person menu of the header, for the operator: Change password and Sign out. */
function OperatorPerson() {
  const { session } = useAuth();
  if (!session) return <span className="person-space"></span>;
  const items: PersonMenuItem[] = [
    { id: 'changePassword', label: t('auth.account.changePassword'), act: () => openChangePassword() },
    { id: 'signOut', label: t('shell.account.signOut'), act: () => auth.signOut() },
  ];
  const { name, email } = session.account;
  return <PersonMenu letters={initialsOf(name, email)} name={name || email} roles={[]} items={items} />;
}
