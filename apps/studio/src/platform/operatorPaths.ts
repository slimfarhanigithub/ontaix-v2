/** The addresses of the operator's portal, and the step that leaves them when the session leaves the portal. */

export const OPERATOR_ORGANIZATIONS = '/operator/organizations';
export const OPERATOR_AUDIT_LOG = '/operator/audit-log';
export const OPERATOR_USERS = '/operator/organizations/:organizationId/users';

export const OPERATOR_ADD_USER = '/operator/organizations/:organizationId/users/new';

/** The address of the users of one organization. */
export const usersPath = (organizationId: string): string => `${OPERATOR_ORGANIZATIONS}/${encodeURIComponent(organizationId)}/users`;

/** The address of Add user for one organization. */
export const addUserPath = (organizationId: string): string => `${usersPath(organizationId)}/new`;

/**
 * Puts the address back to `/` when it is one of the operator's portal, before the Studio of an
 * organization reads it: the Studio has no page there and would show Not found. The query stays.
 */
export function leaveOperatorAddress(): void {
  if (!location.pathname.startsWith('/operator/')) return;
  history.replaceState(history.state, '', `/${location.search}${location.hash}`);
}
