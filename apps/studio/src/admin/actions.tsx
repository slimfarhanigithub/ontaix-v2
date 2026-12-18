/**
 * What the admin portal's buttons do, and the dialogs they open: settings, the typed `disable`
 * confirmation, rename, concept deletion, relation deletion and company removal. Behaviour and
 * copy from reference/ontaix-studio-reference.html lines 947-1053. Ontology changes are
 * proposals; settings changes are immediate. The ontology-editing dialogs (move to domain,
 * company removal named from the deletion impact, domain creation, edit and deletion, bulk
 * deletion, model reset) are owner additions in the same markup.
 */
import type { ReactNode } from 'react';

import { api } from '../api/client';
import { type DeletionImpact, type DomainInput, type DomainPatch, type ProposalDraft, type TenantDomain } from '../api/types';
import { NEUTRAL, PALETTE } from '../canvas/constants';
import type { Company, Domain, Link, Node } from '../canvas/types';
import { t } from '../i18n/i18n';
import { title } from '../nl/parser';
import { store } from '../store/store';
import { attempt, failed, invalidateDirectory } from './adminData';
import { conceptDeletion, deletionText, impactText } from './conceptDeletion';

/** Most concepts and domain products one bulk deletion may name. */
export const BULK_CONCEPTS = 200;
export const BULK_PRODUCTS = 20;

const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? '' : 's'}`;

/** Re-reads the audit log and redraws the portal from scratch. */
export function renderAdmin(): void {
  invalidateDirectory();
  store.renderAdmin();
}

/** A small dialog with Cancel and one action button, the reference's `confirmDialog`. */
export function confirmDialog(heading: string, body: ReactNode, label: string, onYes: () => unknown, danger?: boolean): void {
  store.openDialog({
    title: heading,
    body,
    small: true,
    buttons: [
      { label: 'Cancel' },
      {
        label,
        cls: danger ? 'danger' : 'primary',
        onClick: () => {
          const r = onYes();
          if (r instanceof Promise) return r.then(() => undefined);
        },
      },
    ],
  });
}

/**
 * Sends a draft; the success feedback runs only once the server has accepted it. A refusal
 * shows the store's refusal toast instead.
 */
function proposeThen(draft: ProposalDraft, accepted: () => void): Promise<void> {
  return store.propose(draft).then((p) => {
    if (p) accepted();
  }, failed);
}

/** Runs a proposal-creating call; the success feedback runs only when it was accepted. */
function attemptThen<T>(call: () => Promise<T>, accepted: () => void): Promise<void> {
  return attempt(call).then((r) => {
    if (r !== null) accepted();
  });
}

// ------------------------------------------------------------ entities, relations

export function renameDialog(n: Node): void {
  store.openDialog({
    title: `Rename ${n.label}`,
    small: true,
    body: (
      <div className="form" style={{ gridTemplateColumns: '90px 1fr' }}>
        <label>New name</label>
        <input id="rnName" defaultValue={n.label} />
      </div>
    ),
    buttons: [
      { label: 'Cancel' },
      {
        label: 'Propose',
        cls: 'primary',
        onClick: (bk) => {
          const name = title((bk.querySelector<HTMLInputElement>('#rnName')?.value || '').trim());
          if (name && name !== n.label && n.sid)
            return proposeThen({ type: 'change', changeKind: 'rename', payload: { conceptId: n.sid, newLabel: name } }, () => {
              store.toast2('Proposed', `rename to ${name}`);
              renderAdmin();
            });
        },
      },
    ],
  });
}

/** Confirms deleting a concept, naming the descendants and relations that go with it; used by the drawer and Entities. */
export function deleteNodeDialog(n: Node): void {
  const { descendants, relations } = conceptDeletion(store.s, n);
  confirmDialog(
    `Delete ${n.label}?`,
    deletionText(
      descendants.map((d) => d.label),
      relations,
    ),
    'Propose deletion',
    () => {
      if (n.sid)
        return proposeThen({ type: 'change', changeKind: 'delete_concept', payload: { conceptId: n.sid } }, () => {
          store.toast2('Proposed', `deletion of ${n.label}`);
          renderAdmin();
        });
    },
    true,
  );
}

export function deleteRelationDialog(l: Link, name: string): void {
  confirmDialog(
    `Delete “${name}”?`,
    'This proposes a change for approval.',
    'Propose deletion',
    () => {
      if (l.sid)
        return proposeThen({ type: 'change', changeKind: 'remove_relation', payload: { relationId: l.sid } }, () => {
          store.caption('One proposal', `Removing “${l.a.label} ${l.label} ${l.b.label}” is waiting for your approval.`);
          renderAdmin();
        });
    },
    true,
  );
}

// ------------------------------------------------------------ companies

/**
 * Confirms removing a company, naming what goes from `POST /deletion-impact` (concepts, relations
 * with cross-company ones counted, attributes) in the style of concept deletion; the confirmation
 * proposes the removal. The home company is never offered.
 */
export function removeCompanyDialog(c: Company): Promise<void> {
  const sid = c.sid;
  if (!sid) return Promise.resolve();
  return attempt(() => api.deletionImpact({ companyId: sid, wholeCompany: true })).then((impact) => {
    if (!impact) return;
    confirmDialog(
      `Remove ${c.name}?`,
      impactText(impact, true),
      'Propose removal',
      () =>
        attemptThen(
          () => api.proposeRemoveCompany(sid),
          () => {
            store.toast2('Proposed', `removal of ${c.name} · approve it on the canvas`);
            renderAdmin();
          },
        ),
      true,
    );
  });
}

// ------------------------------------------------------------ domains, moves, bulk deletion

/** Proposes moving a concept to another domain product, chosen from the tenant's domains. */
export function moveDialog(n: Node): void {
  const sid = n.sid;
  const current = n.domain?.key ?? null;
  const options = store.ui.domains.filter((d) => d.key !== current);
  if (!sid || !options.length) return;
  store.openDialog({
    title: `Move ${n.label}`,
    sub: `from ${n.domain ? n.domain.name : 'the company'} to another domain product`,
    small: true,
    body: (
      <div className="form" style={{ gridTemplateColumns: '90px 1fr' }}>
        <label>Domain</label>
        <select id="mvDomain">
          {options.map((d) => (
            <option key={d.key} value={d.key}>
              {d.name}
            </option>
          ))}
        </select>
        <label></label>
        <small style={{ color: 'var(--ink-3)' }}>Its children and relations stay as they are. This proposes a change for approval.</small>
      </div>
    ),
    buttons: [
      { label: 'Cancel' },
      {
        label: 'Propose move',
        cls: 'primary',
        onClick: (bk) => {
          const key = bk.querySelector<HTMLSelectElement>('#mvDomain')?.value;
          const target = options.find((d) => d.key === key);
          if (!target) return;
          return attemptThen(
            () => api.proposeMoveConcept(sid, target.key),
            () => {
              store.toast2('Proposed', `move of ${n.label} to ${target.name}`);
              renderAdmin();
            },
          );
        },
      },
    ],
  });
}

/** A colour for a new domain: the first of the reference palette no domain uses, else the neutral. */
function freshColour(): string {
  const used = new Set(store.ui.domains.map((d) => d.color.toLowerCase()));
  return PALETTE.find((c) => !used.has(c.toLowerCase())) || NEUTRAL;
}

/** The name, owner and colour fields shared by the new-domain and edit-domain dialogs, with the Appearance colour input. */
function domainForm(d: { name: string; owner: string; color: string } | null) {
  return (
    <div className="form" style={{ gridTemplateColumns: '90px 1fr' }}>
      <label>Name</label>
      <input id="dmName" defaultValue={d ? d.name : ''} maxLength={60} placeholder="e.g. Sustainability" />
      <label>Owner</label>
      <input id="dmOwner" defaultValue={d ? d.owner : ''} maxLength={60} placeholder="e.g. Facilities" />
      <label>Colour</label>
      <label className="col">
        <input type="color" id="dmColor" defaultValue={d ? d.color : freshColour()} data-col="__domain" />
        <span>
          <b>Domain colour</b>
          <small>the same in every company</small>
        </span>
      </label>
    </div>
  );
}

function readDomainForm(bk: HTMLDivElement): DomainInput {
  return {
    name: (bk.querySelector<HTMLInputElement>('#dmName')?.value || '').trim(),
    owner: (bk.querySelector<HTMLInputElement>('#dmOwner')?.value || '').trim(),
    color: (bk.querySelector<HTMLInputElement>('#dmColor')?.value || '').toLowerCase(),
  };
}

/** Proposes a new tenant domain: name, owner and colour, available to every company once approved. */
export function newDomainDialog(): void {
  store.openDialog({
    title: t('catalog.domain.new'),
    sub: 'a domain product for every company, once approved',
    small: true,
    body: domainForm(null),
    buttons: [
      { label: 'Cancel' },
      {
        label: 'Propose domain',
        cls: 'primary',
        onClick: (bk) => {
          const input = readDomainForm(bk);
          if (!input.name) {
            bk.querySelector<HTMLInputElement>('#dmName')?.focus();
            return false;
          }
          return attemptThen(
            () => api.proposeCreateDomain(input),
            () => {
              store.toast2('Proposed', `new domain ${input.name} · approve it on the canvas`);
              renderAdmin();
            },
          );
        },
      },
    ],
  });
}

/** Proposes renaming, recolouring or re-owning a tenant domain; only what changed is sent. */
export function editDomainDialog(d: TenantDomain): void {
  store.openDialog({
    title: `Edit ${d.name}`,
    sub: 'the change applies in every company once approved',
    small: true,
    body: domainForm(d),
    buttons: [
      { label: 'Cancel' },
      {
        label: 'Propose change',
        cls: 'primary',
        onClick: (bk) => {
          const input = readDomainForm(bk);
          const patch: DomainPatch = {};
          if (input.name && input.name !== d.name) patch.name = input.name;
          if ((input.owner ?? '') !== d.owner) patch.owner = input.owner;
          if (input.color && input.color !== d.color.toLowerCase()) patch.color = input.color;
          if (!Object.keys(patch).length) {
            bk.querySelector<HTMLInputElement>('#dmName')?.focus();
            return false;
          }
          return attemptThen(
            () => api.proposeEditDomain(d.key, patch),
            () => {
              store.toast2('Proposed', `change of ${d.name} · approve it on the canvas`);
              renderAdmin();
            },
          );
        },
      },
    ],
  });
}

/** Confirms deleting one company's domain product with its concepts, naming what goes from the deletion impact. */
export function deleteDomainDialog(d: Domain): Promise<void> {
  const sid = d.sid,
    companyId = d.company.sid;
  if (!sid || !companyId) return Promise.resolve();
  return attempt(() => api.deletionImpact({ companyId, domainProductIds: [sid] })).then((impact) => {
    if (!impact) return;
    confirmDialog(
      `Delete ${d.name} of ${d.company.name}?`,
      impactText(impact, false),
      'Propose deletion',
      () =>
        attemptThen(
          () => api.proposeDeleteDomain(sid),
          () => {
            store.toast2('Proposed', `deletion of ${d.name} · approve it on the canvas`);
            renderAdmin();
          },
        ),
      true,
    );
  });
}

/** `3 concepts and 1 domain product`. */
export function bulkWhat(concepts: number, products: number): string {
  return [concepts ? plural(concepts, 'concept') : '', products ? plural(products, 'domain product') : ''].filter(Boolean).join(' and ');
}

/**
 * Confirms deleting several concepts and/or domain products of one company in one proposal,
 * naming what goes from the deletion impact. Refuses more than the API takes at once.
 */
export function bulkDeleteDialog(company: Company, concepts: Node[], products: Domain[]): Promise<void> {
  const companyId = company.sid;
  const conceptIds = concepts.map((n) => n.sid).filter((x): x is string => !!x);
  const productIds = products.map((d) => d.sid).filter((x): x is string => !!x);
  if (!companyId || (!conceptIds.length && !productIds.length)) return Promise.resolve();
  if (conceptIds.length > BULK_CONCEPTS || productIds.length > BULK_PRODUCTS) {
    store.toast2('Too many', `at most ${BULK_CONCEPTS} concepts and ${BULK_PRODUCTS} domain products at once`);
    return Promise.resolve();
  }
  const what = bulkWhat(conceptIds.length, productIds.length);
  return attempt(() => api.deletionImpact({ companyId, conceptIds, domainProductIds: productIds })).then((impact: DeletionImpact | null) => {
    if (!impact) return;
    confirmDialog(
      `Delete ${what}?`,
      impactText(impact, false),
      'Propose deletion',
      () =>
        attemptThen(
          () => api.proposeBulkDelete({ companyId, conceptIds, domainProductIds: productIds }),
          () => {
            store.toast2('Proposed', `deletion of ${what} · approve it on the canvas`);
            store.clearSelection();
            renderAdmin();
          },
        ),
      true,
    );
  });
}

/** The canvas selection as one bulk deletion; a selection across companies is explained, not sent. */
export function bulkDeleteSelection(): Promise<void> {
  const cells = [...store.s.selected];
  const companies = [...new Set(cells.map((n) => n.company))];
  if (!cells.length) return Promise.resolve();
  if (companies.length > 1 || !companies[0]) {
    store.toast2('One company at a time', 'a bulk deletion covers the cells of one company');
    return Promise.resolve();
  }
  return bulkDeleteDialog(companies[0], cells, []);
}

/**
 * Proposes emptying the whole model in one proposal: every concept except the company roots and
 * every relation leave, every other open proposal is rejected, and the companies stay. The page
 * shows the counts in place before the person proposes. Only a tenant administrator or a super
 * admin may propose it; the server refuses anyone else.
 */
export function proposeEmptyModel(): Promise<void> {
  return proposeThen({ type: 'change', changeKind: 'reset_model', payload: {} }, () => {
    store.toast2('Proposed', 'model reset · approve it on the canvas');
    renderAdmin();
  });
}
