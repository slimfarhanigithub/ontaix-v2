/**
 * Typed client of the Ontaix API. The base URL comes from `VITE_ONTAIX_API_URL`; without one
 * the Studio talks to `/api/v1`, which the in-browser mock answers in dev and test-hook builds.
 * Against a real API, `connectRealApi` (./real) adds the live events the responses carry.
 *
 * Drafts leave in the contract's shape (./drafts). A `503 busy` means nothing was written, so the
 * request is sent once more after its `Retry-After` (at most 3 s), only in the original session.
 *
 * The session is a cookie the browser keeps (./session holds its CSRF token). A `401` from any
 * call other than sign-in and the session read means the session ended, and a
 * `403 password_change_required` that the password must be changed first; both are raised as
 * auth signals for the shell before the error reaches the caller.
 */
import { t } from '../i18n/i18n';
import { contractDraft } from './drafts';
import { authSignals, currentCsrfToken, forgetSession, rememberSession } from './session';
import {
  ApiError,
  type AppearancePatch,
  type Appearance,
  type AuditEntry,
  type CostSummary,
  type CrossCompanyDisabled,
  type Organization,
  type OrganizationChoice,
  type OrganizationCreate,
  type OrganizationUpdate,
  type OrganizationUser,
  type OrganizationUserCreate,
  type OrganizationUserUpdate,
  type PasswordChange,
  type PlatformAuditEntry,
  type Group,
  type Session,
  type SignInRequest,
  type BulkDeleteRequest,
  type BulkDecisionRequest,
  type BulkResult,
  type BranchResult,
  type DeletionImpact,
  type DeletionTarget,
  type DomainInput,
  type DomainPatch,
  type DocumentExtraction,
  type DocumentExtractionResult,
  type ExpansionRequest,
  type ExpansionResult,
  type CompanyCreate,
  type CompanyCreated,
  type ConceptEvidence,
  type DecisionResult,
  type DomainProduct,
  type ImportDetection,
  type ImportMediaType,
  type ImportResult,
  type MembershipCreate,
  type OntologyImportRequest,
  type OntologyImportResult,
  type Page,
  type Problem,
  type Proposal,
  type Me,
  type Ontology,
  type OntologyCreate,
  type OntologyCreated,
  type Workspace,
  type ProposalDraft,
  type ProposalEdit,
  type RelationEdit,
  type Scene,
  type Settings,
  type SettingsPatch,
  type SpeechToken,
  type TeachRequest,
  type TeachResult,
  type TenantDomain,
  type TeachStreamEvent,
  type TeachStreamListener,
} from './types';

export const API_BASE: string = (import.meta.env.VITE_ONTAIX_API_URL as string | undefined) || '/api/v1';

/** The root every version of the API sits under, `/api`; version 2 answers at `<root>/v2`. */
const API_ROOT = API_BASE.replace(/\/v1\/?$/, '');

export const API_V2_BASE = `${API_ROOT}/v2`;

/** A path of version 2 starts with `/v2/`; any other path is one of version 1. */
const urlOf = (path: string): string => (path.startsWith('/v2/') ? API_ROOT + path : API_BASE + path);

/**
 * Dev builds only: the user the API's dev environment resolves from `X-Ontaix-User`, sent only
 * when `?user=<email>` is in the URL or `VITE_ONTAIX_DEV_USER` is set. Without either, a dev
 * build sends no identity header and signs in like a production build, which compiles this away.
 */
const IDENTITY: Record<string, string> = import.meta.env.DEV ? devIdentity() : {};

function devIdentity(): Record<string, string> {
  const user = new URLSearchParams(location.search).get('user') || (import.meta.env.VITE_ONTAIX_DEV_USER as string | undefined) || '';
  return user ? { 'X-Ontaix-User': user } : {};
}

/** True while this build sends the development identity header. */
export function hasDevIdentity(): boolean {
  return 'X-Ontaix-User' in IDENTITY;
}

/** Sign-in and the session read answer `401` about the credentials, not about a session that ended. */
const SESSION_FREE_PATHS = new Set(['/auth/sign-in', '/auth/session']);

const UNSAFE_METHODS = new Set(['POST', 'PUT', 'PATCH', 'DELETE']);

const BUSY_RETRY_CAP_MS = 3000;
const BUSY_RETRY_DEFAULT_MS = 1000;

/** Leaving an organization invalidates pending resends even before the next session token arrives. */
let retryGeneration = 0;

export function invalidateRetries(): void {
  retryGeneration++;
}

async function call<R>(method: string, path: string, body?: unknown, headers?: Record<string, string>, signal?: AbortSignal): Promise<R> {
  const res = await answered(method, path, body, headers, signal);
  if (res.status === 204) return undefined as R;
  return (await res.json()) as R;
}

/** A late session read or rotation cannot replace the account that came after sign-out. */
async function sessionRequest(method: string, path: string, body?: unknown): Promise<Session> {
  const generation = retryGeneration;
  const csrf = currentCsrfToken();
  const session = await call<Session>(method, path, body);
  if (generation !== retryGeneration || csrf !== currentCsrfToken()) throw new DOMException('Session changed', 'AbortError');
  return rememberSession(session);
}

/** The successful response of a request; a refusal is thrown as an ApiError, after one resend for `busy`. */
async function answered(method: string, path: string, body?: unknown, headers?: Record<string, string>, signal?: AbortSignal): Promise<Response> {
  const generation = retryGeneration;
  const csrf = currentCsrfToken();
  let res = await send(method, path, body, headers, signal);
  let problem = res.ok ? null : await problemOf(res);
  if (problem?.code === 'busy') {
    await new Promise((resolve) => setTimeout(resolve, busyRetryDelayMs(res.headers.get('Retry-After'))));
    signal?.throwIfAborted();
    if (generation === retryGeneration && csrf === currentCsrfToken()) {
      res = await send(method, path, body, headers, signal);
      problem = res.ok ? null : await problemOf(res);
    }
  }
  if (problem) {
    if (generation === retryGeneration && csrf === currentCsrfToken() && !SESSION_FREE_PATHS.has(path)) {
      if (res.status === 401) authSignals.emit('ended');
      else if (res.status === 403 && problem.code === 'password_change_required') authSignals.emit('passwordChangeRequired');
    }
    throw new ApiError(res.status, problem, retryAfterSeconds(res.headers.get('Retry-After')));
  }
  return res;
}

/** A stream that ends without its result line: nothing was lost on the server, so the sentence is taught again. */
const unfinished = (): Problem => ({
  title: t('common.lead.unavailable'),
  status: 503,
  code: 'unavailable',
  detail: t('teach.stream.unfinished'),
});

/**
 * `POST /teach/parse/stream`: hands each draft and retract line to `listen` as it arrives and
 * resolves with the result line, the body `POST /teach/parse` answers. An error line is thrown as
 * an ApiError, like a refusal. A listener that fails never stops the parse.
 */
async function teachParseStream(body: TeachRequest, listen: TeachStreamListener): Promise<TeachResult> {
  const res = await answered('POST', '/teach/parse/stream', body);
  let result: TeachResult | null = null;
  const take = (line: string): void => {
    if (!line.trim()) return;
    const event = JSON.parse(line) as TeachStreamEvent;
    if (event.type === 'result') result = event.result;
    else if (event.type === 'error') throw new ApiError(event.problem.status, event.problem);
    else
      try {
        listen(event);
      } catch (err) {
        console.error('a streamed draft could not be shown', err);
      }
  };
  const reader = res.body?.getReader();
  if (!reader) {
    for (const line of (await res.text()).split('\n')) take(line);
  } else {
    const decoder = new TextDecoder();
    let rest = '';
    for (;;) {
      const { done, value } = await reader.read();
      rest += done ? decoder.decode() : decoder.decode(value, { stream: true });
      const lines = rest.split('\n');
      rest = lines.pop() ?? '';
      for (const line of lines) take(line);
      if (done) break;
    }
    take(rest);
  }
  if (!result) {
    const problem = unfinished();
    throw new ApiError(problem.status, problem);
  }
  return result;
}

/**
 * A form body goes as multipart with the boundary the browser picks; anything else as JSON. The
 * session cookie travels with every call, and every unsafe method carries the session's CSRF token.
 */
function send(method: string, path: string, body: unknown, extra: Record<string, string> = {}, signal?: AbortSignal): Promise<Response> {
  const headers: Record<string, string> = { ...IDENTITY, ...extra };
  const csrf = currentCsrfToken();
  if (csrf && UNSAFE_METHODS.has(method)) headers['X-CSRF-Token'] = csrf;
  if (body instanceof FormData) return fetch(urlOf(path), { method, headers, body, signal, credentials: 'same-origin' });
  if (body !== undefined) headers['content-type'] = 'application/json';
  return fetch(urlOf(path), {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    redirect: path === '/auth/sign-out' ? 'error' : 'follow',
    signal,
    credentials: 'same-origin',
  });
}

async function problemOf(res: Response): Promise<Problem> {
  return res.json().catch(() => ({ title: res.statusText, status: res.status, code: 'unknown' }));
}

function retryAfterSeconds(value: string | null): number | null {
  const seconds = Number(value);
  return value && Number.isFinite(seconds) && seconds >= 0 ? seconds : null;
}

/** `Retry-After` in seconds as a delay, capped at 3 s; a missing or unreadable value waits 1 s. */
export function busyRetryDelayMs(retryAfter: string | null): number {
  const seconds = Number(retryAfter);
  if (!retryAfter || !Number.isFinite(seconds) || seconds < 0) return BUSY_RETRY_DEFAULT_MS;
  return Math.min(seconds * 1000, BUSY_RETRY_CAP_MS);
}

export type ExportFormat = 'owl' | 'owx' | 'turtle' | 'jsonld' | 'skos' | 'docx';

/** `GET /export`: a company, one domain product, or every company the caller may read. */
export type ExportRequest =
  | { scope: 'all'; format: ExportFormat }
  | { scope: 'company'; companyId: string; format: ExportFormat }
  | { scope: 'domain'; domainProductId: string; format: ExportFormat };

export interface ExportedFile {
  blob: Blob;
  fileName: string;
}

/** The file name of a `Content-Disposition: attachment; filename="…"` header. */
export function attachmentName(disposition: string | null): string | null {
  const match = /filename="([^"]+)"/.exec(disposition || '');
  return match ? match[1] : null;
}

async function exportFile(body: ExportRequest): Promise<ExportedFile> {
  const query = new URLSearchParams(Object.entries(body)).toString();
  const res = await send('GET', `/export?${query}`, undefined);
  if (!res.ok) throw new ApiError(res.status, await problemOf(res), retryAfterSeconds(res.headers.get('Retry-After')));
  return { blob: await res.blob(), fileName: attachmentName(res.headers.get('Content-Disposition')) || 'ontaix-export' };
}

/** Query parameters of a list operation: paging, search, `filter[field]`, sort and order. */
export interface ListParams {
  page?: number;
  pageSize?: number;
  q?: string;
  filter?: Record<string, string>;
  sort?: string;
  order?: 'asc' | 'desc';
}

export function listQuery(p: ListParams = {}): string {
  const parts: string[] = [];
  const add = (k: string, v: string | number) => parts.push(`${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`);
  if (p.page !== undefined) add('page', p.page);
  if (p.pageSize !== undefined) add('pageSize', p.pageSize);
  if (p.q) add('q', p.q);
  for (const [k, v] of Object.entries(p.filter || {})) add(`filter[${k}]`, v);
  if (p.sort) add('sort', p.sort);
  if (p.order) add('order', p.order);
  return parts.length ? `?${parts.join('&')}` : '';
}

type Paged<T> = Page & { items: T[] };

const revisionQuery = (revision: number | undefined): string =>
  revision === undefined ? '' : `?expectedRevision=${encodeURIComponent(String(revision))}`;

export const api = {
  getScene: () => call<Scene>('GET', '/scene'),
  /** `GET /v2/me`: the signed-in person, their roles and the areas of the rail they open. */
  getMe: () => call<Me>('GET', '/v2/me'),
  /** `GET /v2/concepts/{conceptId}/evidence`: every proposal that created or changed the concept, newest first. */
  listConceptEvidence: (conceptId: string) => call<Paged<ConceptEvidence>>('GET', `/v2/concepts/${conceptId}/evidence?pageSize=200`),
  listWorkspaces: () => call<Paged<Workspace>>('GET', `/v2/workspaces${listQuery({ pageSize: 200, sort: 'name' })}`),
  listOntologies: (workspaceId: string) =>
    call<Paged<Ontology>>('GET', `/v2/ontologies${listQuery({ pageSize: 200, filter: { workspaceId }, sort: 'name' })}`),
  getOntology: (id: string) => call<Ontology>('GET', `/v2/ontologies/${id}`),
  /** A resend of the same creation carries the same `idempotencyKey`, so it creates one ontology. */
  createOntology: (workspaceId: string, body: OntologyCreate, idempotencyKey: string) =>
    call<OntologyCreated>('POST', `/v2/workspaces/${workspaceId}/ontologies`, body, { 'Idempotency-Key': idempotencyKey }),
  listProposals: () => call<Page & { items: Proposal[] }>('GET', '/proposals'),
  getProposal: (id: string) => call<Proposal>('GET', `/proposals/${id}`),
  createProposal: (draft: ProposalDraft) => call<Proposal>('POST', '/proposals', contractDraft(draft)),
  createProposalBatch: (drafts: ProposalDraft[], parseId?: string | null) =>
    call<Proposal[]>('POST', '/proposals/batch', {
      drafts: drafts.map(contractDraft),
      ...(parseId ? { parseId } : {}),
    }),
  /** Approves at the revision the approver reviewed; the API refuses with `409 proposal_changed` when it moved. */
  approve: (id: string, expectedRevision?: number) =>
    call<DecisionResult>('POST', `/proposals/${id}/approve${revisionQuery(expectedRevision)}`),
  secondApprove: (id: string, expectedRevision?: number) =>
    call<DecisionResult>('POST', `/proposals/${id}/second-approve${revisionQuery(expectedRevision)}`),
  editProposal: (id: string, body: ProposalEdit) => call<Proposal>('PATCH', `/proposals/${id}`, body),
  reject: (id: string, reason?: string) =>
    call<DecisionResult>('POST', `/proposals/${id}/reject`, reason ? { reason } : undefined),
  approveAll: (body?: BulkDecisionRequest) => call<BulkResult>('POST', '/proposals/approve-all', body),
  rejectAll: (body?: BulkDecisionRequest) => call<BulkResult>('POST', '/proposals/reject-all', body),
  approveBranch: (id: string) => call<BranchResult>('POST', `/proposals/${id}/approve-branch`),
  expandConcept: (conceptId: string, body: ExpansionRequest) =>
    call<ExpansionResult>('POST', `/concepts/${conceptId}/expand`, body),
  proposeExpansion: (expansionId: string, indexes: number[]) =>
    call<Proposal[]>('POST', `/expansions/${expansionId}/proposals`, { indexes }),
  startDocumentExtraction: (importId: string, companyId: string) =>
    call<DocumentExtraction>('POST', `/import/${importId}/extraction`, { companyId }),
  getDocumentExtraction: (id: string) => call<DocumentExtraction>('GET', `/extractions/${id}`),
  cancelDocumentExtraction: (id: string) => call<DocumentExtraction>('DELETE', `/extractions/${id}`),
  getDocumentExtractionResult: (id: string) => call<DocumentExtractionResult>('GET', `/extractions/${id}/result`),
  proposeDocumentExtraction: (id: string, indexes: number[]) =>
    call<Proposal[]>('POST', `/extractions/${id}/proposals`, { indexes }),
  createCompany: (body: CompanyCreate) => call<CompanyCreated>('POST', '/companies', body),
  updateDomainProduct: (id: string, patch: { hidden?: boolean }) =>
    call<DomainProduct>('PATCH', `/domain-products/${id}`, patch),
  proposeDeleteDomain: (id: string) => call<Proposal>('DELETE', `/domain-products/${id}`),
  listDomains: () => call<TenantDomain[]>('GET', '/domains'),
  proposeCreateDomain: (body: DomainInput) => call<Proposal>('POST', '/domains', body),
  proposeEditDomain: (key: string, patch: DomainPatch) => call<Proposal>('PATCH', `/domains/${encodeURIComponent(key)}`, patch),
  proposeEditRelation: (relationId: string, edit: RelationEdit) => call<Proposal>('PATCH', `/relations/${relationId}`, edit),
  proposeRemoveRelation: (relationId: string) => call<Proposal>('DELETE', `/relations/${relationId}`),
  proposeMoveConcept: (conceptId: string, domainKey: string) => call<Proposal>('POST', `/concepts/${conceptId}/move`, { domainKey }),
  deletionImpact: (target: DeletionTarget) => call<DeletionImpact>('POST', '/deletion-impact', target),
  proposeBulkDelete: (body: BulkDeleteRequest) => call<Proposal>('POST', '/proposals/bulk-delete', body),
  patchSettings: (patch: SettingsPatch) => call<Settings>('PATCH', '/settings', patch),
  patchAppearance: (patch: AppearancePatch) => call<Appearance>('PATCH', '/appearance', patch),
  /** Parses one sentence. With `listen`, the model's answer is streamed (`POST /teach/parse/stream`) and
   * `listen` receives each draft as soon as it is known; the result is the same either way. */
  teachParse: (body: TeachRequest, listen?: TeachStreamListener) =>
    listen ? teachParseStream(body, listen) : call<TeachResult>('POST', '/teach/parse', body),
  speechToken: (companyId: string) => call<SpeechToken>('POST', '/speech/token', { companyId }),
  importSentences: (file: File, mediaType?: ImportMediaType, signal?: AbortSignal) => {
    const form = new FormData();
    form.append('file', file, file.name);
    if (mediaType) form.append('mediaType', mediaType);
    return call<ImportResult>('POST', '/import/sentences', form, undefined, signal);
  },
  detectImport: (file: File, signal?: AbortSignal) => {
    const form = new FormData();
    form.append('file', file, file.name);
    return call<ImportDetection>('POST', '/import/detect', form, undefined, signal);
  },
  importOntology: (file: File, body: OntologyImportRequest) => {
    const form = new FormData();
    form.append('file', file, file.name);
    for (const [key, value] of Object.entries(body)) if (value !== undefined) form.append(key, value);
    return call<OntologyImportResult>('POST', '/ontology-imports', form);
  },
  getOntologyImport: (id: string) => call<OntologyImportResult>('GET', `/ontology-imports/${id}`),
  proposeOntologyImport: (id: string, indexes: number[]) =>
    call<Proposal[]>('POST', `/ontology-imports/${id}/proposals`, { indexes }),

  proposeRemoveCompany: (id: string) => call<Proposal>('DELETE', `/companies/${id}`),
  getCost: () => call<CostSummary>('GET', '/cost'),
  disableCrossCompany: (confirmation: string) =>
    call<CrossCompanyDisabled>('POST', '/settings/cross-company/disable', { confirmation }),
  resetAppearance: () => call<Appearance>('POST', '/appearance/reset'),
  listAudit: (p?: ListParams) => call<Paged<AuditEntry>>('GET', `/audit${listQuery(p)}`),
  exportOntology: (body: ExportRequest) => exportFile(body),

  signIn: (body: SignInRequest) => sessionRequest('POST', '/auth/sign-in', body),
  signOut: async () => {
    invalidateRetries();
    try {
      const response = await answered('POST', '/auth/sign-out');
      if (response.status !== 204) throw new Error('Unexpected sign-out status');
    } finally {
      forgetSession();
    }
  },
  getSession: () => sessionRequest('GET', '/auth/session'),
  changePassword: (body: PasswordChange) => sessionRequest('PUT', '/auth/password', body),
  /** Binds a member session of several organizations to one; the token rotates with the session returned. */
  chooseOrganization: (body: OrganizationChoice) => sessionRequest('PUT', '/auth/session/organization', body),

  listOrganizations: (p?: ListParams) => call<Paged<Organization>>('GET', `/admin/organizations${listQuery(p)}`),
  createOrganization: (body: OrganizationCreate) => call<Organization>('POST', '/admin/organizations', body),
  getOrganization: (id: string) => call<Organization>('GET', `/admin/organizations/${id}`),
  updateOrganization: (id: string, patch: OrganizationUpdate) => call<Organization>('PATCH', `/admin/organizations/${id}`, patch),
  disableOrganization: (id: string) => call<Organization>('POST', `/admin/organizations/${id}/disable`),
  enableOrganization: (id: string) => call<Organization>('POST', `/admin/organizations/${id}/enable`),
  listOrganizationGroups: (id: string) => call<Group[]>('GET', `/admin/organizations/${id}/groups`),
  listOrganizationUsers: (id: string, p?: ListParams) =>
    call<Paged<OrganizationUser>>('GET', `/admin/organizations/${id}/users${listQuery(p)}`),
  createOrganizationUser: (id: string, body: OrganizationUserCreate) =>
    call<OrganizationUser>('POST', `/admin/organizations/${id}/users`, body),
  getOrganizationUser: (id: string, userId: string) => call<OrganizationUser>('GET', `/admin/organizations/${id}/users/${userId}`),
  updateOrganizationUser: (id: string, userId: string, patch: OrganizationUserUpdate) =>
    call<OrganizationUser>('PATCH', `/admin/organizations/${id}/users/${userId}`, patch),
  disableOrganizationUser: (id: string, userId: string) =>
    call<OrganizationUser>('POST', `/admin/organizations/${id}/users/${userId}/disable`),
  enableOrganizationUser: (id: string, userId: string) =>
    call<OrganizationUser>('POST', `/admin/organizations/${id}/users/${userId}/enable`),
  resetOrganizationUserPassword: (id: string, userId: string, newPassword: string) =>
    call<void>('PUT', `/admin/organizations/${id}/users/${userId}/password`, { newPassword }),
  addOrganizationMembership: (id: string, body: MembershipCreate) =>
    call<OrganizationUser>('POST', `/admin/organizations/${id}/memberships`, body),
  removeOrganizationUser: (id: string, userId: string) => call<void>('DELETE', `/admin/organizations/${id}/users/${userId}`),
  startSupportSession: (id: string, reason: string) =>
    sessionRequest('POST', `/admin/organizations/${id}/support-session`, { reason }),
  endSupportSession: () => sessionRequest('DELETE', '/admin/support-session'),
  enterOrganization: (id: string) => sessionRequest('POST', `/admin/organizations/${id}/enter`),
  exitOrganization: () => sessionRequest('POST', '/admin/exit'),
  listPlatformAudit: (p?: ListParams) => call<Paged<PlatformAuditEntry>>('GET', `/admin/audit${listQuery(p)}`),
};

export type Api = typeof api;
