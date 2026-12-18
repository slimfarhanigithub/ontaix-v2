/**
 * The person button of the header, with the person's initials, and the account menu it opens:
 * the person's name and roles, Profile, Switch organization for an account in several, and Sign
 * out, with End support while a super admin's support session is open. The items that act on the
 * session are offered only with a live session. Down and Up, Home and End move; Enter and Space
 * choose; Escape and a click outside close it and give the focus back to the person button.
 */
import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router';

import { failed } from '../admin/adminData';
import type { ContractRole, Me } from '../api/types';
import { auth, useAuth } from '../auth/authStore';
import { t, type MessageKey } from '../i18n/i18n';

/** The order roles are listed in. */
const ROLE_ORDER: ContractRole[] = ['administrator', 'governor', 'owner', 'builder', 'auditor'];
const ROLE_NAME: Record<ContractRole, MessageKey> = {
  administrator: 'account.role.administrator',
  governor: 'account.role.governor',
  owner: 'account.role.owner',
  builder: 'account.role.builder',
  auditor: 'account.role.auditor',
};

/** The first letter of the first and of the last word. */
const firstAndLast = (words: string[]): string => (words.length ? (words[0][0] + (words.length > 1 ? words[words.length - 1][0] : '')).toUpperCase() : '');

/**
 * Two letters: the first of the first and of the last word of the name; with no name, the same
 * from the part of the email before `@`, split on dots, dashes and underscores; with neither, none.
 */
export function initials(me: Me): string {
  return initialsOf(me.user.name, me.user.email);
}

/** The initials of a name, or of an email when there is no name. */
export function initialsOf(name: string | null | undefined, email: string | null | undefined): string {
  const fromName = firstAndLast((name || '').trim().split(/\s+/).filter(Boolean));
  if (fromName) return fromName;
  return firstAndLast((email || '').split('@')[0].split(/[._-]+/).filter(Boolean));
}

/** A head and shoulders, for a person with neither a name nor an email. */
const PERSON_GLYPH = (
  <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
    <circle cx="8" cy="5.5" r="2.75" />
    <path d="M2.75 14c.6-2.6 2.7-4.25 5.25-4.25s4.65 1.65 5.25 4.25" strokeLinecap="round" />
  </svg>
);

/** The person's roles in the organization, each once, in the listing order. */
export function roleNames(me: Me): string[] {
  const held = new Set(me.roles.map((r) => r.role));
  return ROLE_ORDER.filter((r) => held.has(r)).map((r) => t(ROLE_NAME[r]));
}

export interface PersonMenuItem {
  id: string;
  label: string;
  aside?: string;
  act: () => unknown;
}

export function AccountMenu({ me }: { me: Me }) {
  const { session } = useAuth();
  const navigate = useNavigate();
  const items: PersonMenuItem[] = [];
  if (session) {
    items.push({ id: 'profile', label: t('shell.account.profile'), act: () => navigate('/profile') });
    const several = session.kind === 'member' && (session.organizations ?? []).length > 1;
    if (several) items.push({ id: 'switchOrganization', label: t('shell.account.switchOrganization'), aside: me.organization.name, act: () => auth.switchOrganization() });
    if (session.support) items.push({ id: 'endSupport', label: t('shell.account.endSupport'), act: () => auth.endSupport().catch(failed) });
    items.push({ id: 'signOut', label: t('shell.account.signOut'), act: () => auth.signOut() });
  }
  return <PersonMenu letters={initials(me)} name={me.user.name || me.user.email || ''} roles={roleNames(me)} items={items} />;
}

interface PersonMenuProps {
  /** The initials on the person button; the person glyph when empty. */
  letters: string;
  /** The name at the top of the menu. */
  name: string;
  roles: string[];
  items: PersonMenuItem[];
}

/** The person button of the header and the menu it opens, Sign out last after a divider. */
export function PersonMenu({ letters, name, roles, items }: PersonMenuProps) {
  const [open, setOpen] = useState(false);
  const button = useRef<HTMLButtonElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  const close = (focusButton: boolean) => {
    setOpen(false);
    if (focusButton) button.current?.focus();
  };
  const entries = () => [...(menu.current?.querySelectorAll<HTMLElement>('[role="menuitem"]') ?? [])];
  useEffect(() => {
    if (!open) return;
    entries()[0]?.focus();
    const outside = (e: MouseEvent) => {
      if (!menu.current?.contains(e.target as Node) && !button.current?.contains(e.target as Node)) close(false);
    };
    addEventListener('mousedown', outside);
    return () => removeEventListener('mousedown', outside);
  }, [open]);
  return (
    <div className="account">
      <button
        ref={button}
        className="person"
        data-testid="shell-person"
        aria-label={t('shell.header.person')}
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        {letters || PERSON_GLYPH}
      </button>
      {open ? (
        <div
          ref={menu}
          className="account-menu"
          role="menu"
          aria-label={t('shell.account.label')}
          onKeyDown={(e) => {
            const list = entries();
            const at = list.indexOf(document.activeElement as HTMLElement);
            let next = -1;
            if (e.key === 'ArrowDown') next = (at + 1) % list.length;
            else if (e.key === 'ArrowUp') next = (at - 1 + list.length) % list.length;
            else if (e.key === 'Home') next = 0;
            else if (e.key === 'End') next = list.length - 1;
            else if (e.key === 'Escape') {
              e.preventDefault();
              e.stopPropagation();
              close(true);
              return;
            } else if (e.key === 'Tab') {
              close(false);
              return;
            } else return;
            e.preventDefault();
            list[next]?.focus();
          }}
        >
          <div className="account-who" role="none">
            <div className="account-name">{name}</div>
            {roles.length ? <div className="account-roles">{roles.join(', ')}</div> : null}
          </div>
          {items.length ? <div className="account-divider" role="separator"></div> : null}
          {items.map((item, i) => (
            <div key={item.id}>
              {item.id === 'signOut' && i > 0 ? <div className="account-divider" role="separator"></div> : null}
              <button
                role="menuitem"
                tabIndex={-1}
                className="account-item"
                data-action={item.id}
                onClick={() => {
                  close(true);
                  void item.act();
                }}
              >
                <span>{item.label}</span>
                {item.aside ? <span className="account-aside">{item.aside}</span> : null}
              </button>
            </div>
          ))}
        </div>
      ) : null}
    </div>
  );
}
