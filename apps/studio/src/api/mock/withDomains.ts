/**
 * For the tests of the in-browser API: the domains of v1's templates, added to a fresh server the
 * way a person adds them, each proposed with `POST /domains` and approved. The server starts with
 * the first domain product of its first ontology only (Sales); the other templates are created
 * here, in ring order, with their names and colours.
 */
import { DOMAIN_TEMPLATES } from '../../canvas/constants';
import type { Proposal } from '../types';
import type { MockServer } from './server';

export function withDomains<S extends MockServer>(server: S): S {
  for (const t of DOMAIN_TEMPLATES) {
    if (t.key === 'sales') continue;
    const made = server.handle('POST', '/domains', { name: t.key === 'supply' ? 'Supply' : t.name, color: t.color, owner: t.owner });
    if (made.status >= 300) throw new Error(`the domain ${t.name} was refused: ${JSON.stringify(made.body)}`);
    const approved = server.handle('POST', `/proposals/${(made.body as Proposal).id}/approve`);
    if (approved.status >= 300) throw new Error(`the domain ${t.name} was not approved: ${JSON.stringify(approved.body)}`);
  }
  return server;
}
