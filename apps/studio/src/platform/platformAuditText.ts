/**
 * The words of a platform audit entry: who acted (Person), whom it concerned (Account) and what
 * changed (Detail), read from the entry's identifiers, the names the API resolves when the log is
 * read, and its structured `detail`; never from its sentence `what` and never an email. A value the
 * catalogue does not name reads as a dash, never as the raw value. The organization's own audit
 * log reads an entry mirrored from the platform log with the same Detail text.
 */
import type { PlatformAuditDetail, PlatformAuditEntry } from '../api/types';
import { t, type MessageKey } from '../i18n/i18n';

const NONE = '—';

/** Actions the platform performs by itself when nobody acts: their null actor reads System. */
const SYSTEM_ACTIONS = new Set(['session_expired']);

const SIGN_IN_FAILED: Record<string, MessageKey> = {
  invalid_credentials: 'operator.audit.signIn.invalidCredentials',
  no_organization: 'operator.audit.signIn.noOrganization',
};

const SIGN_IN_LOCKED: Record<string, MessageKey> = {
  locked: 'operator.audit.lock.locked',
  refused_while_locked: 'operator.audit.lock.refused',
};

const PASSWORD_CHANGE_FAILED: Record<string, MessageKey> = {
  current_password_incorrect: 'operator.audit.password.currentIncorrect',
  policy: 'operator.audit.password.policy',
};

const ACCOUNT_FIELD: Record<string, MessageKey> = {
  name: 'operator.audit.field.name',
  department: 'operator.audit.field.department',
  groups: 'operator.audit.field.groups',
};

const COMPANY_MODE: Record<string, MessageKey> = {
  single: 'operator.audit.mode.single',
  multiple: 'operator.audit.mode.multiple',
};

const SUPPORT_ENDED: Record<string, MessageKey> = {
  ended_by_operator: 'operator.audit.supportEnded.byOperator',
  expired: 'operator.audit.supportEnded.expired',
  entered_organization: 'operator.audit.supportEnded.enteredOrganization',
};

const EXIT_CAUSE: Record<string, MessageKey> = {
  left: 'operator.audit.exit.left',
  signed_out: 'operator.audit.exit.signedOut',
  session_expired: 'operator.audit.exit.sessionExpired',
  access_expired: 'operator.audit.exit.accessExpired',
  password_changed: 'operator.audit.exit.passwordChanged',
  password_reset: 'operator.audit.exit.passwordReset',
  account_disabled: 'operator.audit.exit.accountDisabled',
  organization_disabled: 'operator.audit.exit.organizationDisabled',
  session_limit: 'operator.audit.exit.sessionLimit',
  role_revoked: 'operator.audit.exit.roleRevoked',
};

/** `Account {id}`: an account the API could not name, by the first eight characters of its identifier. */
export function unresolvedAccount(id: string): string {
  return t('operator.audit.account.unresolved', { id: id.slice(0, 8) });
}

/**
 * Who acted: the name the API resolved; an erased or unknown account by its identifier; with no
 * actor, System for what the platform does by itself and a dash where nobody known acted (a
 * sign-in refused for an email that matches no account).
 */
export function personText(e: Pick<PlatformAuditEntry, 'actor' | 'action' | 'detail'>): string {
  if (e.actor) return e.actor.name || unresolvedAccount(e.actor.accountId);
  const expiredSupport = e.detail?.kind === 'support_session_ended' && e.detail.cause === 'expired';
  return SYSTEM_ACTIONS.has(e.action) || expiredSupport ? t('operator.audit.person.system') : NONE;
}

/** Whom the entry concerned: the name the API resolved, the identifier when it could not, a dash with no target. */
export function accountText(e: Pick<PlatformAuditEntry, 'targetAccountId' | 'targetAccountName'>): string {
  if (e.targetAccountName) return e.targetAccountName;
  return e.targetAccountId ? unresolvedAccount(e.targetAccountId) : NONE;
}

/** What changed, one catalogue text per kind of detail; a dash with no detail or a value the catalogue does not name. */
export function platformDetailText(detail: PlatformAuditDetail | null | undefined): string {
  if (!detail) return NONE;
  switch (detail.kind) {
    case 'sign_in_failed':
      return named(SIGN_IN_FAILED, detail.reason);
    case 'sign_in_locked':
      return named(SIGN_IN_LOCKED, detail.state, { minutes: detail.minutes });
    case 'password_change_failed':
      return named(PASSWORD_CHANGE_FAILED, detail.reason);
    case 'account_updated': {
      const fields = detail.fields.filter((f) => Object.hasOwn(ACCOUNT_FIELD, f)).map((f) => t(ACCOUNT_FIELD[f]));
      return fields.length ? t('operator.audit.detail.fields', { fields: fields.join(', ') }) : NONE;
    }
    case 'organization_created': {
      const mode = named(COMPANY_MODE, detail.companyMode);
      return mode === NONE ? NONE : t('operator.audit.detail.created', { name: detail.name, mode });
    }
    case 'organization_renamed':
      return t('operator.audit.detail.renamed', { before: detail.before, after: detail.after });
    case 'organization_company_mode':
      return named(COMPANY_MODE, detail.companyMode);
    case 'support_session_started':
      // The reason is null once the operator who typed it was erased; the minutes stay.
      if (detail.reason === null) return t('operator.audit.detail.supportErased', { minutes: detail.minutes });
      return t('operator.audit.detail.support', { reason: detail.reason, minutes: detail.minutes });
    case 'support_session_ended':
      return named(SUPPORT_ENDED, detail.cause);
    case 'organization_exited':
      return named(EXIT_CAUSE, detail.cause);
    default:
      return NONE;
  }
}

/** The catalogue text of `value` in `texts`, or a dash for a value it does not name. */
function named(texts: Record<string, MessageKey>, value: string, params?: Record<string, string | number>): string {
  return Object.hasOwn(texts, value) ? t(texts[value], params) : NONE;
}
