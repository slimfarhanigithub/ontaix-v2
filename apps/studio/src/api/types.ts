/**
 * Shapes of the Ontaix API as contracts/openapi.yaml defines them, limited to what the Studio
 * canvas and the proposal flow read and write.
 */
import type { DomainKey, TemplateKey } from '../canvas/types';

export type { DomainKey, TemplateKey };

export type ActorKind = 'user' | 'agent' | 'system';

export interface Actor {
  kind: ActorKind;
  /** Null exactly when `kind` is `system`. */
  id?: string | null;
  /** Resolved when read, never stored; null for `system` and for an erased account. */
  name?: string | null;
  /** On a `user` actor: the super admin's platform account when the user is him acting inside the organization he entered. */
  platformAccountId?: string | null;
}

export interface Company {
  id: string;
  key: string;
  name: string;
  sub: string;
  position: number;
  isHome: boolean;
  rootId: string;
  domainProducts: DomainProduct[];
  counts: {
    concepts: number;
    sources: number;
    equivalences: number;
    bound: number;
    percentBound: number;
    domainsWithCells: number;
  };
  dyingAt?: string | null;
}

export interface CompanyCreate {
  name: string;
  sub?: string;
  start: 'starter_vocabulary' | 'one_cell';
}

export interface CompanyCreated {
  company: Company;
  root: Concept;
  proposals: Proposal[];
}

export interface DomainProduct {
  id: string;
  companyId: string;
  key: DomainKey;
  name: string;
  owner: string;
  color: string;
  revision: number;
  version: string;
  hidden: boolean;
  counts: { members: number; pending: number; bound: number };
}

export type AttributeType = 'id' | 'text' | 'number' | 'ref' | 'date';

export interface Attribute {
  id: string;
  conceptId: string;
  sourceId?: string | null;
  name: string;
  type: AttributeType;
  /** Source column path; null for a taught attribute. */
  col: string | null;
  /** Fill percentage; null for a taught attribute. */
  fill: number | null;
  /** A taught attribute's value as stated; null for an attribute read from a source. */
  value?: string | null;
  state: 'proposed' | 'approved';
}

export interface Binding {
  id: string;
  sourceId: string;
  sourceLabel: string;
  conceptId: string;
  records: number;
  fresh: string;
  pending: boolean;
}

export interface Concept {
  id: string;
  companyId: string;
  kind: 'root' | 'concept';
  label: string;
  sub: string;
  domainProductId?: string | null;
  domainKey?: DomainKey | null;
  color?: string;
  rule?: string | null;
  /** What the concept means, plain text; null until a proposal gives it. */
  definition?: string | null;
  pending: boolean;
  conflict: boolean;
  parentId?: string | null;
  birthRelationId?: string | null;
  bornAt: string;
  x: number;
  y: number;
  pinned: boolean;
  dyingAt?: string | null;
  bound?: Binding | null;
  attributes: Attribute[];
  relationCount: number;
  state: 'awaiting approval' | 'approved' | 'certified';
  isSpecialisation?: boolean;
}

export type SourceAuth = 'service_principal' | 'oauth2_client_credentials' | 'managed_identity' | 'key_vault_api_key';
export type RefreshInterval = '5 min' | '15 min' | '1 h' | 'daily';

export interface Source {
  id: string;
  companyId: string;
  label: string;
  kindText: string;
  connectorCode?: string | null;
  host?: string | null;
  scope?: string | null;
  auth?: SourceAuth | null;
  refresh: RefreshInterval;
  anchorIndex: number;
  disabled: boolean;
  pending: boolean;
  x: number;
  y: number;
  pinned: boolean;
  dyingAt?: string | null;
  feeds: number;
  records: number | null;
  state: 'awaiting approval' | 'disabled' | 'connected';
}

export type RelationKind = 'rel' | 'isa' | 'same' | 'clash';

export interface Relation {
  id: string;
  aId: string;
  bId: string;
  aLabel: string;
  bLabel: string;
  kind: RelationKind;
  label: string;
  rest: number;
  seed: number;
  pending: boolean;
  dyingAt?: string | null;
  companyIds: string[];
  scope: string;
  state?: 'awaiting approval' | 'approved';
}

/** A scene node is a concept or a source; a scene link is a relation or a binding. */
export type SceneNode = Concept | Source;
export type SceneLink = Relation | Binding;

export const isSource = (n: SceneNode): n is Source => 'kindText' in n;
export const isBinding = (l: SceneLink): l is Binding => 'conceptId' in l;

/**
 * Curve bend of the relation a draft creates, drawn by the client from its random stream in
 * the reference's draw order and stored by the server on the relation. Absent, the server
 * draws it.
 */
export interface DraftSeed {
  seed?: number;
}

/** How a proposal's content entered Ontaix; `document`, `suggestion` and `ontology_import` are set by the server only. */
export type Origin = 'text' | 'speech' | 'document' | 'suggestion' | 'ontology_import';
/** The origin a client declares on a draft or a teach parse. */
export type InputOrigin = 'text' | 'speech';

/** Cites one stored sentence of a document import. */
export interface ImportRef {
  importId: string;
  sentenceIndex: number;
}

export interface DocumentPosition {
  unit: 'page' | 'paragraph' | 'slide' | 'sheet';
  index: number;
  /** Only with `sheet`: the 1-based spreadsheet row. */
  row?: number;
}

export type ImportMediaType =
  | 'text/plain'
  | 'text/markdown'
  | 'text/csv'
  | 'application/json'
  | 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
  | 'application/pdf'
  | 'application/vnd.openxmlformats-officedocument.presentationml.presentation'
  | 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
  | 'text/html';

/** Where a `document` proposal came from, copied by the server from the stored import. */
export interface OriginDetail {
  fileName: string;
  mediaType: ImportMediaType;
  sentenceIndex: number;
  position?: DocumentPosition;
}

/**
 * A draft's record of `POST /teach/parse` and the sentence it came from, returned with each draft
 * of the parse's result and sent back unchanged with it; the server reads who drafted it from the
 * record, never from the client.
 */
export interface DraftSource {
  ref: string;
  sentence: string;
}

/** Provenance fields every draft may carry. */
export interface DraftOrigin {
  origin?: InputOrigin;
  importRef?: ImportRef;
  draftSource?: DraftSource;
}

/** Who drafted a proposal, recorded by the server when it is created. */
export type DraftedBy = 'person' | 'model' | 'file' | 'engine' | 'agent';

/** What a proposal was drafted from: a sentence (with its file and place for a document), or a file. */
export interface ProposalEvidence {
  kind: 'sentence' | 'file' | 'data';
  erased?: boolean;
  sentence?: string;
  fileName?: string;
  position?: DocumentPosition;
}

/** Whether the caller may decide a proposal now, and who may; computed by the server for the caller. */
export interface ProposalDecision {
  canDecide: boolean;
  reason: 'four_eyes' | 'not_approver' | 'governor_needed' | 'decided' | null;
  approvers: { kind: 'domain_product_owners' | 'governors'; domainProductId?: string; domainProductName?: string }[];
}

/** What an `edit_definition` proposal changes: the definition when it was proposed, and the proposed one (null removes it). */
export interface DefinitionChange {
  kind: 'edit_definition';
  conceptId: string;
  conceptLabel: string;
  before: string | null;
  after: string | null;
}

/** A property as a property change saw it or leaves it: its name and its type. */
export interface PropertyState {
  name: string;
  type: AttributeType;
}

/**
 * What an `edit_property` or `remove_property` proposal changes: the property when it was
 * proposed, and the property it leaves (null for a removal).
 */
export interface PropertyChange {
  kind: 'edit_property' | 'remove_property';
  conceptId: string;
  conceptLabel: string;
  attributeId: string;
  before: PropertyState;
  after: PropertyState | null;
}

/** What a `change` proposal changes, typed by its kind. */
export type ProposalChange = DefinitionChange | PropertyChange;

/** `GET /v2/concepts/{conceptId}/evidence`: one proposal that created or changed a concept. */
export interface ConceptEvidence {
  proposalId: string;
  type: 'concept' | 'spec' | 'relation' | 'attr' | 'change';
  changeKind: string | null;
  state: ProposalState;
  draftedBy: DraftedBy | null;
  proposer: Actor;
  createdAt: string;
  decidedAt: string | null;
  evidence: ProposalEvidence | null;
}

/** `POST /import/sentences`: the stored import and its sentences. */
export interface ImportResult {
  importId: string;
  expiresAt: string;
  fileName: string;
  origin: 'document';
  originDetail: { fileName: string; mediaType: ImportMediaType };
  sentences: string[];
  /** Pieces of extracted text left out of `sentences`, such as those under 13 characters. */
  skipped: number;
  positions?: (DocumentPosition | null)[];
}

export type OntologyFormat = 'rdf_xml' | 'turtle' | 'owl_xml' | 'json_ld' | 'n_triples' | 'obo' | 'csv' | 'xlsx';

/** `POST /import/detect`: whether a file is a document or an ontology, decided from its bytes first. */
export interface ImportDetection {
  kind: 'document' | 'ontology';
  /** The ontology format when `kind` is ontology, else null. */
  format: OntologyFormat | null;
  /** The document media type the bytes read as, for reading the file as a document. */
  mediaType: ImportMediaType;
}

export type OntologySkipReason =
  | 'already_known'
  | 'reused_existing'
  | 'invalid_label'
  | 'duplicate_label'
  | 'remote_import_not_fetched'
  | 'unsupported_axiom'
  | 'equivalence_not_imported'
  | 'datatype_property'
  | 'individual_skipped'
  | 'forbidden_action'
  | 'cycle'
  | 'unknown_parent'
  | 'unknown_domain';

export interface OntologyImportNote {
  source: string;
  labelLanguage?: string | null;
  depth: number | null;
  requires: number[];
}

/** `POST /ontology-imports`: the mapped tree the server stored for 24 hours. */
export interface OntologyImportResult {
  ontologyImportId: string;
  expiresAt: string;
  companyId: string;
  parentConceptId: string | null;
  format: OntologyFormat;
  languages: string[];
  individuals: 'skip' | 'as_concepts';
  drafts: ProposalDraft[];
  notes: OntologyImportNote[];
  skipped: { source: string; label?: string; reason: OntologySkipReason }[];
}

export interface OntologyImportRequest {
  companyId: string;
  parentConceptId?: string;
  /** BCP 47 tags separated by commas, first preferred, at most 10. */
  languages?: string;
  individuals?: 'skip' | 'as_concepts';
  domainKey?: DomainKey;
  /** The format to read the file as, in place of its extension and media type. */
  format?: OntologyFormat;
}

export interface ConceptDraft extends DraftSeed, DraftOrigin {
  type: 'concept';
  companyId: string;
  parentId: string;
  parentLabel?: string;
  label: string;
  definition?: string;
  domainKey: DomainKey;
  action: string;
  reverse?: boolean;
  caption?: string;
}

export interface SpecDraft extends DraftSeed, DraftOrigin {
  type: 'spec';
  companyId: string;
  parentId: string;
  parentLabel?: string;
  label: string;
  definition?: string;
  rule?: string;
  domainKey: DomainKey;
  caption?: string;
}

export interface RelationDraft extends DraftSeed, DraftOrigin {
  type: 'relation';
  aId: string;
  bId: string;
  aLabel?: string;
  bLabel?: string;
  action: string;
  caption?: string;
}

export interface SourceDraft extends DraftOrigin {
  type: 'source';
  companyId: string;
  label: string;
  kindText: string;
  connectorCode?: string;
  host?: string;
  scope?: string;
  auth?: SourceAuth;
  refresh?: RefreshInterval;
  caption?: string;
}

export interface BindingDraft extends DraftOrigin {
  type: 'bind';
  sourceId: string;
  conceptIds: string[];
  caption?: string;
}

/**
 * An attribute read from a bound source (`col` and `fill`), or taught (`value`, type text,
 * number or date). The concept is given by id, or by label and company when an earlier draft of
 * the same batch introduces it.
 */
export interface AttributeDraft extends DraftOrigin {
  type: 'attr';
  conceptId?: string;
  conceptLabel?: string;
  companyId?: string;
  sourceId?: string;
  name: string;
  attributeType: AttributeType;
  col?: string;
  fill?: number;
  value?: string;
}

export type ChangeKind =
  | 'rename'
  | 'delete_concept'
  | 'edit_relation'
  | 'remove_relation'
  | 'unbind'
  | 'remove_source'
  | 'remove_company'
  | 'rename_source'
  | 'resolve_conflict'
  | 'create_domain'
  | 'edit_domain'
  | 'delete_domain'
  | 'move_concept_domain'
  | 'delete_bulk'
  | 'reset_model'
  | 'edit_definition'
  | 'edit_property'
  | 'remove_property';

/** `PATCH /relations/{id}`: a new action, a reversed direction, or both. */
export interface RelationEdit {
  action?: string;
  reverse?: boolean;
}

export interface ChangeDraft extends DraftOrigin {
  type: 'change';
  changeKind: ChangeKind;
  payload: {
    conceptId?: string;
    newLabel?: string;
    relationId?: string;
    action?: string;
    reverse?: boolean;
    bindingId?: string;
    sourceId?: string;
    companyId?: string;
    conflictConceptIds?: [string, string];
    domainKey?: DomainKey;
    domainProductId?: string;
    name?: string;
    color?: string;
    owner?: string;
    conceptIds?: string[];
    domainProductIds?: string[];
    /** For `edit_definition`: the new definition, or null to clear it. */
    definition?: string | null;
    /** For `edit_property` and `remove_property`: the approved property it changes. */
    attributeId?: string;
    /** For `edit_property`: the new name, stored in lower case. */
    propertyName?: string;
    /** For `edit_property` on a declared property only: the new type, never a reference. */
    attributeType?: Exclude<AttributeType, 'ref'>;
  };
  caption?: string;
}

export type ProposalDraft =
  | ConceptDraft
  | SpecDraft
  | RelationDraft
  | SourceDraft
  | BindingDraft
  | AttributeDraft
  | ChangeDraft;

export type ProposalType = ProposalDraft['type'];
export type ProposalState = 'pending' | 'half_approved' | 'approved' | 'rejected';

export interface Artefacts {
  concepts?: Concept[];
  relations?: Relation[];
  sources?: Source[];
  bindings?: Binding[];
  attributes?: Attribute[];
  domainProducts?: DomainProduct[];
  companies?: Company[];
}

export interface Proposal {
  id: string;
  type: ProposalType;
  changeKind?: ChangeKind | 'remove_cross_company_links' | null;
  state: ProposalState;
  title: string;
  heading?: string;
  color: string;
  companyId?: string | null;
  domainProductId?: string | null;
  parentLabel?: string | null;
  deps: string[];
  ready: boolean;
  waitFor?: string | null;
  html: string;
  why?: string | null;
  caption?: string | null;
  conceptId?: string | null;
  relationId?: string | null;
  relationIds: string[];
  sourceId?: string | null;
  bindingIds: string[];
  attributeId?: string | null;
  proposer: Actor;
  origin: Origin;
  originDetail: OriginDetail | null;
  /** Null for a proposal made before the server recorded who drafted it. */
  draftedBy?: DraftedBy | null;
  evidence?: ProposalEvidence | null;
  /** Built for the reader of an answer; absent from events. */
  decision?: ProposalDecision;
  /** What a `change` proposal changes, typed by kind; null for other proposals. */
  change?: ProposalChange | null;
  approvals: { ordinal: 1 | 2; userId: string; userName?: string; approvedAt: string }[];
  bulk?: boolean;
  /** Incremented by every in-place edit of a pending draft; 0 when never edited. */
  revision?: number;
  createdAt: string;
  decidedAt?: string | null;
  artefacts?: Artefacts;
  /** Open proposals in the branch of a `concept` or `spec` proposal other than itself; 0 or absent otherwise. */
  openBelow?: number;
}

/** `PATCH /proposals/{proposalId}`: a pending draft's new label and/or action, with the revision the editor saw. */
export interface ProposalEdit {
  revision: number;
  label?: string;
  action?: string;
}

export interface AuditEntry {
  id: number;
  at: string;
  actor: Actor;
  kind: string;
  what: string;
  ok: boolean;
  proposalId?: string | null;
  origin: Origin | null;
  companyIds: string[];
  domainKey?: DomainKey | null;
  /** For an `auth` or `platform` entry, the action of the platform entry it mirrors; null for every other kind. */
  action?: PlatformAuditAction | null;
  /** What the entry changed, as fields: a setting change, or the detail of an entry mirrored from the platform log. */
  detail?: SettingChangedDetail | PlatformAuditDetail | null;
}

export interface DecisionResult {
  proposal: Proposal;
  artefacts: Artefacts;
  cascaded: Proposal[];
  audit: AuditEntry;
  caption?: string;
}

/** The visible open proposals as reviewed, including those waiting on a person or a parent. */
export interface BulkDecisionRequest {
  reviewed: {
    id: string;
    revision: number;
    state: 'pending' | 'half_approved';
    canDecide: boolean;
    ready: boolean;
  }[];
}

export interface BulkResult {
  approved: number;
  rejected: number;
  rounds: number;
  remaining: number;
  caption?: string;
}

export interface Settings {
  voice: boolean;
  importDocs: boolean;
  liveTeaching: boolean;
  everyoneTeaches: boolean;
  approvalRequired: true;
  twoApprovers: boolean;
  autoAttrs: boolean;
  notifyOwners: boolean;
  multiCompany: boolean;
  /** When false, `POST /companies` is refused and the Studio hides Add company; distinct from `multiCompany`. */
  companyCreation: boolean;
  crossCompany: boolean;
  animations: boolean;
  coverageDefault: boolean;
  legend: boolean;
  readOnlyConnectors: true;
  refresh: RefreshInterval;
  agentAccess: boolean;
  costCap: boolean;
  /** Tokens Ontaix's own language model calls may use per UTC month; 0 turns the step off. */
  llmMonthlyTokenCap: number;
  /** Scanned PDF pages OCR may read per UTC month, users and agents together; 0 turns OCR off. */
  ocrMonthlyPageCap: number;
}

export type SettingsPatch = Partial<Omit<Settings, 'approvalRequired' | 'readOnlyConnectors'>>;

export interface Appearance {
  colors: Record<string, string>;
  accent: string;
  source: string;
  defaults: { colors: Record<string, string>; accent: string; source: string };
}

export type AppearancePatch = Partial<Pick<Appearance, 'colors' | 'accent' | 'source'>>;

export interface ViewState {
  coverage: boolean;
}

export interface ConnectorType {
  code: string;
  name: string;
  category: string;
  scopeText: string;
}

export interface Scene {
  sequence: number;
  serverTime: string;
  companies: Company[];
  nodes: SceneNode[];
  links: SceneLink[];
  proposals: Proposal[];
  settings: Settings;
  appearance: Appearance;
  viewState: ViewState;
  connectors: ConnectorType[];
}

/** For `attr`, the subject is the concept, the predicate the attribute name and the object the value. */
export interface Intent {
  kind: 'spec' | 'rel' | 'attr';
  subject: string;
  predicate?: string;
  object: string;
  rule?: string;
  subjectResolved: string | null;
  objectResolved: string | null;
}

/** A half-open range [start, end) of Unicode code points of the request's text. */
export interface SourceSpan {
  start: number;
  end: number;
}

export interface SourceSegment {
  index: number;
  span: SourceSpan;
}

/** Advisory notes on one draft for the reviewer; never submitted with the draft. */
export interface DraftNote {
  extractor: 'rules' | 'llm';
  confidence: number;
  explanation?: string;
  segment?: number;
  sourceSpan?: SourceSpan;
}

export interface UnresolvedPhrase {
  text: string;
  reason:
    | 'not_understood'
    | 'ambiguous_reference'
    | 'low_confidence'
    | 'model_unavailable'
    | 'model_invalid_output'
    | 'too_many_drafts'
    | 'not_a_statement'
    | 'ungrounded_label'
    | 'too_many_segments'
    | 'attribute_exists';
}

export type LlmOutcome =
  | 'not_triggered'
  | 'used'
  | 'not_configured'
  | 'rate_limited'
  | 'budget_exhausted'
  | 'timeout'
  | 'provider_error'
  | 'invalid_output';

export interface TeachResult {
  /** Set when the parse was recorded for usage learning; sent back with the drafts' batch. */
  parseId?: string | null;
  outcome: 'understood' | 'partly_understood' | 'not_understood';
  domainKey: DomainKey | null;
  intents: Intent[];
  drafts: ProposalDraft[];
  statements?: string[];
  caption: string;
  origin: Origin;
  originDetail: OriginDetail | null;
  extractor: 'rules' | 'llm' | 'rules+llm';
  degraded: boolean;
  llmOutcome: LlmOutcome;
  /** One per draft, same order. */
  draftNotes: DraftNote[];
  unresolved: UnresolvedPhrase[];
  /** The sentences the request was split into; one for typed text and documents. */
  segments: SourceSegment[];
}

/** A line of `POST /teach/parse/stream`: a draft known early, the drafts the final result takes back, the result, or a failure. */
export type TeachStreamEvent =
  | TeachDraftEvent
  | TeachRetractEvent
  | { type: 'result'; result: TeachResult }
  | { type: 'error'; problem: Problem };

/** A draft the valid part of the model's answer gives, sent once; `index` counts the stream's drafts from 0. */
export interface TeachDraftEvent {
  type: 'draft';
  index: number;
  draft: ProposalDraft;
  note: DraftNote;
}

/** Streamed drafts the final result does not hold, all of them when the whole answer is refused. */
export interface TeachRetractEvent {
  type: 'retract';
  indexes: number[];
}

/** Receives a streamed parse's draft and retract lines as they arrive. */
export type TeachStreamListener = (event: TeachDraftEvent | TeachRetractEvent) => void;

/** `POST /speech/token`: a short-lived Azure AI Speech token for the microphone. */
export interface SpeechToken {
  /** The Speech resource's STS token for the Speech SDK, valid about 10 minutes; held in memory only. */
  token: string;
  region: string;
  /** ISO date-time the Speech token expires. */
  expiresAt: string;
  language: 'en-GB' | 'en-US';
}

/** `POST /teach/parse`: typed text or a speech transcript, or a cited import sentence. */
export interface TeachRequest {
  companyId: string;
  text?: string;
  origin?: InputOrigin;
  importRef?: ImportRef;
  /** One per teach bar session and company, so the model step can resolve back-references. */
  sessionId?: string;
}

// ------------------------------------------------------------ concept expansion

/** `POST /concepts/{conceptId}/expand`: optional steering from the caller. */
export interface ExpansionRequest {
  depth?: number;
  maxChildren?: number;
  focus?: string;
  sessionId?: string;
}

export type ExpansionOutcome =
  | 'used'
  | 'not_configured'
  | 'rate_limited'
  | 'budget_exhausted'
  | 'timeout'
  | 'provider_error'
  | 'refused'
  | 'invalid_output';

/** One note per expansion draft: confidence, rationale, depth (null for a relation) and the drafts it requires. */
export interface ExpansionNote {
  confidence: number;
  rationale: string;
  depth: number | null;
  requires: number[];
}

export interface ExpansionSkip {
  label: string;
  reason: 'existing_label' | 'duplicate_in_response' | 'low_confidence' | 'over_cap' | 'parent_skipped' | 'duplicate_relation';
}

/** Expansion drafts in the contract's shape: a concept by `parentId` or `parentLabel`, a relation by id or label ends. */
export type ExpansionDraft =
  | (Omit<ConceptDraft, 'parentId'> & { parentId?: string })
  | (Omit<RelationDraft, 'aId' | 'bId'> & { aId?: string; bId?: string; companyId?: string });

export interface ExpansionResult {
  expansionId: string | null;
  expiresAt: string | null;
  conceptId: string;
  llmOutcome: ExpansionOutcome;
  degraded: boolean;
  drafts: ExpansionDraft[];
  notes: ExpansionNote[];
  skipped: ExpansionSkip[];
}

// ------------------------------------------------------------ whole-document extraction

export type ExtractionState = 'queued' | 'running' | 'succeeded' | 'failed' | 'cancelled';
export type ExtractionFailure =
  | 'not_configured'
  | 'budget_exhausted'
  | 'rate_limited'
  | 'job_timeout'
  | 'no_drafts'
  | 'import_expired'
  | 'too_many_attempts'
  | 'internal';

export interface DocumentExtraction {
  id: string;
  importId: string | null;
  companyId: string;
  state: ExtractionState;
  phase: 'outline' | 'sections' | 'mapping' | null;
  chunks: number;
  outlineChunksDone: number;
  sectionChunksDone: number;
  outlineNodes: number;
  tokensUsed: number;
  tokenCeiling: number;
  nodeCeiling: number;
  draftCount: number;
  degraded: boolean;
  failureReason: ExtractionFailure | null;
  cancelRequested: boolean;
  createdAt: string;
  startedAt: string | null;
  finishedAt: string | null;
  expiresAt: string | null;
  submittedAt: string | null;
}

export type OutlineRole = 'domain_area' | 'process' | 'subprocess' | 'step' | 'entity' | 'group';

export interface OutlineNode {
  index: number;
  parentIndex: number | null;
  parentConceptId?: string | null;
  conceptId: string | null;
  label: string;
  role: OutlineRole;
  depth: number;
  sentenceIndex: number;
}

export interface DocumentDraftNote {
  pass: 'outline' | 'section';
  confidence: number;
  explanation?: string;
  role?: OutlineRole;
  depth: number | null;
  requires: number[];
  sentenceIndex: number;
  sourceSpan?: { start: number; end: number };
}

export interface ExtractionUnresolved {
  chunk?: number;
  sentenceIndex?: number;
  label?: string;
  reason: string;
}

export interface DocumentExtractionResult {
  extractionId: string;
  outline: OutlineNode[];
  drafts: ProposalDraft[];
  notes: DocumentDraftNote[];
  unresolved: ExtractionUnresolved[];
}

/** `POST /proposals/{proposalId}/approve-branch`: what one call approved; `complete` false asks for another call. */
export interface BranchResult {
  rootId: string;
  approved: number;
  skipped: number;
  remaining: number;
  batches: number;
  complete: boolean;
}

export interface Page {
  page: number;
  pageSize: number;
  total: number;
}

export interface Problem {
  type?: string;
  title: string;
  status: number;
  detail?: string;
  code: string;
  /** The fields a refusal is about, when it is about fields of the request. */
  errors?: { field: string; message: string }[];
}

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly problem: Problem,
    /** Seconds from the `Retry-After` header, when the API sent one. */
    public readonly retryAfter: number | null = null,
  ) {
    super(problem.detail || problem.title);
    this.name = 'ApiError';
  }
}

// ------------------------------------------------------------ administration

export type RoleName = 'owner' | 'builder' | 'governor' | 'member' | 'administrator' | 'auditor' | 'agent';

export interface Scope {
  kind: 'tenant' | 'company' | 'domain';
  companyId?: string | null;
  domainKey?: DomainKey | null;
  label: string;
}

export interface RoleAssignment {
  id: string;
  groupId?: string;
  role: RoleName;
  scope: Scope;
}

export interface User {
  id: string;
  name: string;
  email: string;
  department?: string | null;
  companyId?: string | null;
  companyName?: string | null;
  groups: { id: string; name: string }[];
  effectiveRoles: RoleAssignment[];
  lastLoginAt?: string | null;
}

export interface Group {
  id: string;
  name: string;
  description: string;
  validUntil?: string | null;
  memberCount: number;
  members?: User[];
  roles: RoleAssignment[];
}

export interface CostSummary {
  month: string;
  measuredEur: number;
  allocatedEur: number;
  agentsRegistered: number;
  agentsWithAccess: number;
  reads: number;
  byPlatform: { platform: string; agentsWithAccess: number; costEur: number; sharePercent: number }[];
  /** Ontaix's own language model and OCR calls this month; separate from the agent figures. */
  llm: LlmUsage;
}

export type LlmPurpose = 'teach_extraction' | 'concept_expansion' | 'document_extraction' | 'document_ocr';

export interface LlmPurposeUsage {
  purpose: LlmPurpose;
  calls: number;
  /** `document_ocr` only: the pages recognised in the month. */
  pages?: number | null;
  costEur: number;
}

export interface LlmUsage {
  calls: number;
  inputTokens: number;
  outputTokens: number;
  /** Tokens counted against the monthly cap, reservations included. */
  tokensUsed: number;
  tokenCap: number;
  ocrPagesUsed: number;
  ocrPageCap: number;
  costEur: number;
  byPurpose: LlmPurposeUsage[];
}

// ------------------------------------------------------------ domains, deletion impact, bulk deletion

/** A tenant domain: one of the nine templates (possibly renamed) or a custom domain, the same in every company. */
export interface TenantDomain {
  key: DomainKey;
  name: string;
  owner: string;
  /** The effective colour, the value Appearance edits. */
  color: string;
  defaultColor: string;
  template: boolean;
  /** Ring position, 0 to 63; the templates take 0 to 8. */
  position: number;
  revision: number;
}

/** `POST /domains`: a new domain; its key is derived from the name by the server. */
export interface DomainInput {
  name: string;
  color: string;
  owner?: string;
}

/** `PATCH /domains/{domainKey}`: at least one of a new name, colour or owner. */
export interface DomainPatch {
  name?: string;
  color?: string;
  owner?: string;
}

/** `POST /deletion-impact`: a whole company, or concepts and domain products of one company. */
export interface DeletionTarget {
  companyId: string;
  wholeCompany?: boolean;
  conceptIds?: string[];
  domainProductIds?: string[];
}

/** What approving a deletion would remove; `names` holds at most six labels, named concepts first. */
export interface DeletionImpact {
  concepts: number;
  descendants: number;
  relations: number;
  crossCompanyRelations: number;
  bindings: number;
  attributes: number;
  sources: number;
  cascadedProposals: number;
  names: string[];
}

/** `POST /proposals/bulk-delete`: up to 200 concepts and 20 domain products of one company. */
export interface BulkDeleteRequest {
  companyId: string;
  conceptIds?: string[];
  domainProductIds?: string[];
}

export interface CrossCompanyDisabled {
  removedRelations: number;
  rejectedProposals: number;
  proposal: Proposal;
  audit: AuditEntry;
  settings: Settings;
}

// ------------------------------------------------------------ sign-in, sessions and the platform

export interface OrganizationRef {
  id: string;
  name: string;
  slug: string;
}

/**
 * `GET /auth/session`: the browser's live session. A member names the organization it acts in,
 * null until one of several is chosen; a platform account names none.
 */
/** The portal languages an account may choose. */
export type PortalLanguage = 'en' | 'fr' | 'de';

/** The signed-in account; `language` is its portal language, null until it chooses one. */
export interface SessionAccount {
  id: string;
  email: string;
  name: string;
  language?: PortalLanguage | null;
}

export interface Session {
  kind: 'member' | 'platform';
  account: SessionAccount;
  organization?: OrganizationRef | null;
  /** The account's active memberships in enabled organizations; null or absent for a platform account. */
  organizations?: OrganizationRef[] | null;
  userId?: string | null;
  platformRoles?: 'super_admin'[];
  /** The open read-only support session of a super admin, else null. */
  support?: { organization: OrganizationRef; until: string; reason: string } | null;
  /** The organization a super admin entered and acts inside with every role, else null. */
  acting?: { organization: OrganizationRef; since: string; until: string } | null;
  /** Sent back as `X-CSRF-Token` on every POST, PUT, PATCH and DELETE while the session lives. */
  csrfToken: string;
  mustChangePassword: boolean;
  idleExpiresAt: string;
  absoluteExpiresAt: string;
}

export interface SignInRequest {
  email: string;
  password: string;
}

/** `PUT /auth/session/organization`: the organization a member session of several enters. */
export interface OrganizationChoice {
  organizationId: string;
}

export interface PasswordChange {
  currentPassword: string;
  newPassword: string;
}

export interface PasswordReset {
  newPassword: string;
}

/** `single` caps the organization at one company; `multiple` leaves it to the organization's own setting. */
export type CompanyMode = 'single' | 'multiple';

export interface Organization {
  id: string;
  name: string;
  slug: string;
  companyMode: CompanyMode;
  status: 'active' | 'disabled';
  companies: number;
  /** Accounts of the organization, disabled included. */
  users: number;
  createdAt: string;
  disabledAt?: string | null;
}

export interface OrganizationCreate {
  name: string;
  companyMode: CompanyMode;
}

export interface OrganizationUpdate {
  name?: string;
  companyMode?: CompanyMode;
}

export interface OrganizationUser {
  id: string;
  accountId: string;
  email: string;
  name: string;
  department?: string | null;
  status: 'active' | 'disabled';
  mustChangePassword: boolean;
  /** The email is inside a 15-minute sign-in lock. */
  locked: boolean;
  groups: { id: string; name: string }[];
  createdAt: string;
  lastSignInAt?: string | null;
}

export interface OrganizationUserCreate {
  email: string;
  name: string;
  department?: string | null;
  password: string;
  groupIds: string[];
}

export interface OrganizationUserUpdate {
  name?: string;
  department?: string | null;
  groupIds?: string[];
}

/** `POST /admin/organizations/{organizationId}/memberships`: an existing account joins the organization. */
export interface MembershipCreate {
  email: string;
  groupIds: string[];
}

export interface SupportSessionStart {
  reason: string;
}

export type PlatformAuditAction =
  | 'sign_in'
  | 'sign_in_failed'
  | 'sign_in_locked'
  | 'sign_out'
  | 'session_expired'
  | 'password_changed'
  | 'password_change_failed'
  | 'password_reset'
  | 'account_created'
  | 'account_updated'
  | 'account_disabled'
  | 'account_enabled'
  | 'membership_added'
  | 'membership_removed'
  | 'organization_chosen'
  | 'organization_created'
  | 'organization_renamed'
  | 'organization_company_mode'
  | 'organization_disabled'
  | 'organization_enabled'
  | 'support_session_started'
  | 'support_session_ended'
  | 'organization_entered'
  | 'organization_exited'
  | 'super_admin_created'
  | 'super_admin_password_set';

/** The mode of an organization as a platform audit detail records it. */
type DetailCompanyMode = 'single' | 'multiple';

/** The structured detail of a platform audit entry, one shape per action that has one; `kind` equals the action. */
export type PlatformAuditDetail =
  | { kind: 'sign_in_failed'; reason: 'invalid_credentials' | 'no_organization' }
  | { kind: 'sign_in_locked'; state: 'locked' | 'refused_while_locked'; minutes: number }
  | { kind: 'password_change_failed'; reason: 'current_password_incorrect' | 'policy' }
  | { kind: 'account_updated'; fields: ('name' | 'department' | 'groups')[] }
  | { kind: 'organization_created'; name: string; companyMode: DetailCompanyMode }
  | { kind: 'organization_renamed'; before: string; after: string }
  | { kind: 'organization_company_mode'; companyMode: DetailCompanyMode }
  /** `reason` is what the operator typed; it is shown as text only. */
  | { kind: 'support_session_started'; reason: string | null; minutes: number }
  | { kind: 'support_session_ended'; cause: 'ended_by_operator' | 'expired' | 'entered_organization' }
  | {
      kind: 'organization_exited';
      cause:
        | 'left'
        | 'signed_out'
        | 'session_expired'
        | 'access_expired'
        | 'password_changed'
        | 'password_reset'
        | 'account_disabled'
        | 'organization_disabled'
        | 'session_limit'
        | 'role_revoked';
    };

/** One setting an Administrator changed: its key in `Settings` and its new value; a list setting gives its count. */
export interface SettingChangedDetail {
  kind: 'setting_changed';
  key: string;
  value: boolean | string | number | { entries: number };
}

export interface PlatformAuditEntry {
  id: number;
  at: string;
  /** The account that acted; null for a failed sign-in with an unknown email and for the system. */
  actor?: {
    accountId: string;
    email: string;
    /** The display name, resolved by the API when the log is read; null for an erased or unknown account. */
    name?: string | null;
  } | null;
  action: PlatformAuditAction;
  ok: boolean;
  organization?: OrganizationRef | null;
  targetAccountId?: string | null;
  /** The display name of `targetAccountId`, resolved by the API when the log is read; null for no target or an erased account. */
  targetAccountName?: string | null;
  what: string;
  detail?: PlatformAuditDetail | null;
  clientIp?: string | null;
}

// ------------------------------------------------------------ the signed-in person (API v2)

/** An area of the rail (FR-WSP-25). */
export type Area = 'home' | 'inbox' | 'workspaces' | 'catalog' | 'apps' | 'monitor' | 'governance' | 'admin_portal';

/** A role of the contract; a Member holds none. */
export type ContractRole = 'administrator' | 'builder' | 'owner' | 'governor' | 'auditor';

export interface MeRoleAssignment {
  id: string;
  group: { id: string; name: string };
  role: ContractRole;
  scope: { kind: 'organization' | 'workspace' | 'ontology' | 'domain_product'; id: string | null; name: string };
  grantedBy: { id: string; name: string | null } | null;
  grantedAt: string;
}

/** `GET /v2/me`: the signed-in person, their roles with their scopes, and the areas they open. */
export interface Me {
  user: { id: string; name: string | null; email: string | null; groups: { id: string; name: string }[] };
  organization: { id: string; name: string };
  roles: MeRoleAssignment[];
  areas: Area[];
}

// ------------------------------------------------------------ workspaces and ontologies (version 2)

/** `GET /v2/workspaces`: the wave 0 part of the contract's `Workspace`. */
export interface Workspace {
  id: string;
  name: string;
  description: string;
  status: 'active' | 'archived';
  createdAt: string;
  counts: { items: number; folders: number };
}

/** The status of an item; wave 0 gives an ontology `draft`, `live` or `at_risk`. */
export type ItemStatus = 'draft' | 'live' | 'at_risk' | 'not_connected' | 'connected' | 'paused' | 'unreachable' | 'ready';

/** The record common to every type of item, as wave 0 answers it. */
export interface Item {
  id: string;
  type: 'ontology';
  family: string;
  workspaceId: string;
  workspaceName: string;
  folderId: string | null;
  folderPath: { id: string; name: string }[];
  name: string;
  description: string;
  status: ItemStatus;
  createdAt: string;
  updatedAt: string;
}

/** `GET /v2/ontologies`: an ontology item, its domain products and its counts. */
export interface Ontology {
  item: Item;
  domainProducts: { id: string; key: string; name: string; draftVersion: number }[];
  counts: { concepts: number; relationships: number };
}

/** `POST /v2/workspaces/{workspaceId}/ontologies`: wave 0 offers the empty start only. */
export interface OntologyCreate {
  name: string;
  description?: string;
  /** The first domain product, which every concept of an empty ontology starts in. */
  firstDomainProduct: { name: string };
  start: { kind: 'empty' };
}

export interface OntologyCreated {
  ontology: Ontology;
  discoveryRunId: string | null;
}
