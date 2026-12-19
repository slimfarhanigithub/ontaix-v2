/**
 * New ontology (B-09), a full page: where it goes, its name and description, its first domain
 * product, and how it starts, empty or from an ontology file. An empty start opens its Model; a
 * file start creates the ontology empty, opens its Model and imports the file there, so its
 * proposals arrive in Changes. What the person typed stays if they leave and come back, per
 * workspace, in this browser; a chosen file does not. A resend after a lost answer carries the same idempotency key, so it
 * creates one ontology.
 */
import { useRef, useState, type FormEvent } from 'react';
import { useNavigate, useParams } from 'react-router';

import { api } from '../api/client';
import { ApiError } from '../api/types';
import { t } from '../i18n/i18n';
import { BusyButton } from '../shell/busy';
import { IMPORT_ACCEPT } from '../shell/ImportAs';
import { store } from '../store/store';
import { importFile } from '../teach/importFile';
import { Page } from '../ui/Page';
import type { PageState } from '../ui/PageState';
import { invalidate, useWorkspaces } from './data';
import { itemPath, workspacePath } from './paths';

type Start = 'empty' | 'file';

/** The longest name of a domain product, as the API takes it. */
const FIRST_DOMAIN_MAX = 60;
/** The field of the request a refusal of the first domain product names. */
const FIRST_DOMAIN_FIELD = 'firstDomainProduct.name';

interface Draft {
  name: string;
  description: string;
  firstDomainProduct: string;
  start: Start;
}

const DRAFT_KEY = 'ontaix.newOntology.';

function storedDraft(workspaceId: string): Draft {
  try {
    const v = JSON.parse(localStorage.getItem(DRAFT_KEY + workspaceId) || 'null') as Partial<Draft> | null;
    return { name: v?.name ?? '', description: v?.description ?? '', firstDomainProduct: v?.firstDomainProduct ?? '', start: v?.start === 'file' ? 'file' : 'empty' };
  } catch {
    return { name: '', description: '', firstDomainProduct: '', start: 'empty' };
  }
}

function keepDraft(workspaceId: string, draft: Draft | null): void {
  try {
    if (draft) localStorage.setItem(DRAFT_KEY + workspaceId, JSON.stringify(draft));
    else localStorage.removeItem(DRAFT_KEY + workspaceId);
  } catch {
    // Storage may be unavailable; the values hold while the page is open.
  }
}

const newKey = (): string => (typeof crypto !== 'undefined' && 'randomUUID' in crypto ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(36).slice(2)}`);

export function NewOntologyPage() {
  const { workspaceId = '' } = useParams();
  const navigate = useNavigate();
  const workspaces = useWorkspaces();
  const [draft, setDraft] = useState<Draft>(() => storedDraft(workspaceId));
  const [file, setFile] = useState<File | null>(null);
  const [errors, setErrors] = useState<{ name?: string; firstDomainProduct?: string; file?: string }>({});
  const [refusal, setRefusal] = useState<string | null>(null);
  const idempotencyKey = useRef(newKey());
  const workspace = workspaces.status === 'ready' ? workspaces.value.find((w) => w.id === workspaceId) : undefined;
  const workspaceName = workspace?.name ?? '';

  const change = (patch: Partial<Draft>) => {
    const next = { ...draft, ...patch };
    setDraft(next);
    keepDraft(workspaceId, next);
    // Another name or start is another creation.
    idempotencyKey.current = newKey();
  };

  const create = async () => {
    const name = draft.name.trim();
    const firstDomainProduct = draft.firstDomainProduct.trim();
    const found = {
      name: name ? undefined : t('workspaces.newOntology.nameMissing'),
      firstDomainProduct: firstDomainProduct ? undefined : t('workspaces.newOntology.firstDomainProductMissing'),
      file: draft.start === 'file' && !file ? t('workspaces.newOntology.fileMissing') : undefined,
    };
    setErrors(found);
    setRefusal(null);
    const first = found.name ? 'noName' : found.firstDomainProduct ? 'noFirstDomain' : found.file ? 'noFile' : null;
    if (first) {
      document.getElementById(first)?.focus();
      return;
    }
    try {
      const created = await api.createOntology(workspaceId, { name, description: draft.description.trim(), firstDomainProduct: { name: firstDomainProduct }, start: { kind: 'empty' } }, idempotencyKey.current);
      const id = created.ontology.item.id;
      keepDraft(workspaceId, null);
      invalidate('workspaces');
      invalidate(`ontologies:${workspaceId}`);
      await store.reloadScene();
      const company = store.companyBySid(id);
      if (company) store.setActive(company);
      void navigate(itemPath(workspaceId, id, 'model'));
      if (draft.start === 'file' && file) void importFile(file);
    } catch (err) {
      if (err instanceof ApiError && err.status === 409 && err.problem.code === 'duplicate_label' && err.problem.errors?.some((e) => e.field === FIRST_DOMAIN_FIELD)) {
        setErrors({ firstDomainProduct: t('workspaces.newOntology.firstDomainProductTaken', { name: firstDomainProduct }) });
        document.getElementById('noFirstDomain')?.focus();
      } else if (err instanceof ApiError && err.status === 409 && err.problem.code === 'duplicate_label') {
        setErrors({ name: t('workspaces.newOntology.nameTaken', { name, workspace: workspaceName }) });
        document.getElementById('noName')?.focus();
      } else setRefusal(err instanceof ApiError ? err.problem.detail || err.problem.title : (err as Error).message);
    }
  };

  const state: PageState = workspaces.status === 'loading' ? { kind: 'loading' } : { kind: 'ready' };
  return (
    <Page id="B-09" crumbs={[{ label: workspaceName, to: workspacePath(workspaceId) }, { label: t('workspaces.workspace.new') }]} title={t('workspaces.newOntology.title')} state={state}>
      <form
        className="create-form"
        noValidate
        onSubmit={(e: FormEvent) => {
          e.preventDefault();
          void create();
        }}
      >
        {refusal ? (
          <p className="ps-line" role="alert">
            <b>{t('common.lead.refused')}</b> {refusal}
          </p>
        ) : null}
        <dl className="props">
          <div data-testid="property-location">
            <dt>{t('workspaces.create.location')}</dt>
            <dd>{workspaceName}</dd>
          </div>
        </dl>
        <div className="field">
          <label htmlFor="noName">
            {t('common.field.name')} <span className="req">{t('common.form.required')}</span>
          </label>
          <input id="noName" value={draft.name} aria-invalid={errors.name ? 'true' : undefined} aria-describedby={errors.name ? 'noNameError' : undefined} onChange={(e) => change({ name: e.target.value })} />
          {errors.name ? (
            <span className="field-error" id="noNameError">
              {errors.name}
            </span>
          ) : null}
        </div>
        <div className="field">
          <label htmlFor="noDescription">{t('common.field.description')}</label>
          <textarea id="noDescription" rows={3} value={draft.description} onChange={(e) => change({ description: e.target.value })} />
        </div>
        <div className="field">
          <label htmlFor="noFirstDomain">
            {t('workspaces.newOntology.firstDomainProduct')} <span className="req">{t('common.form.required')}</span>
          </label>
          <input
            id="noFirstDomain"
            maxLength={FIRST_DOMAIN_MAX}
            value={draft.firstDomainProduct}
            aria-invalid={errors.firstDomainProduct ? 'true' : undefined}
            aria-describedby={errors.firstDomainProduct ? 'noFirstDomainHelp noFirstDomainError' : 'noFirstDomainHelp'}
            onChange={(e) => change({ firstDomainProduct: e.target.value })}
          />
          <span className="field-help" id="noFirstDomainHelp">
            {t('workspaces.newOntology.firstDomainProductHelp')}
          </span>
          {errors.firstDomainProduct ? (
            <span className="field-error" id="noFirstDomainError">
              {errors.firstDomainProduct}
            </span>
          ) : null}
        </div>
        <fieldset className="field">
          <legend>{t('workspaces.newOntology.startFrom')}</legend>
          <div className="choice-cards" role="radiogroup" aria-label={t('workspaces.newOntology.startFrom')}>
            {(['empty', 'file'] as Start[]).map((s) => (
              <label key={s} className={`choice-card${draft.start === s ? ' on' : ''}`}>
                <input type="radio" name="noStart" value={s} checked={draft.start === s} onChange={() => change({ start: s })} />
                {t(s === 'empty' ? 'workspaces.start.empty' : 'workspaces.start.file')}
              </label>
            ))}
          </div>
        </fieldset>
        {draft.start === 'file' ? (
          <div className="field">
            <label htmlFor="noFile">{t('workspaces.newOntology.file')}</label>
            <input
              id="noFile"
              type="file"
              accept={IMPORT_ACCEPT}
              aria-invalid={errors.file ? 'true' : undefined}
              aria-describedby={errors.file ? 'noFileHelp noFileError' : 'noFileHelp'}
              onChange={(e) => setFile(e.currentTarget.files?.[0] ?? null)}
            />
            <span className="field-help" id="noFileHelp">
              {t('workspaces.newOntology.fileHelp')}
            </span>
            {errors.file ? (
              <span className="field-error" id="noFileError">
                {errors.file}
              </span>
            ) : null}
          </div>
        ) : null}
        <div className="form-actions">
          <button type="button" className="btn" onClick={() => void navigate(workspacePath(workspaceId))}>
            {t('common.cancel')}
          </button>
          <BusyButton type="button" className="btn primary" onClick={create}>
            {t('workspaces.newOntology.create')}
          </BusyButton>
        </div>
      </form>
    </Page>
  );
}
