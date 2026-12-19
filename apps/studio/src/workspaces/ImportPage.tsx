/**
 * Import (B-08), wave 0: the File step. A file chosen here, or dropped on the canvas of the
 * Model, is detected at once from its bytes: its name and size, then what it was detected as,
 * with Read as to read it another way. Import uploads a document here, then goes back to the Model
 * and reads the file there, so the proposals it makes arrive in Changes while the bar's caption
 * follows the reading. A file the API cannot read, or a document refused at the monthly cap of
 * text recognition, shows why with the file still chosen, and Import stays disabled for it.
 */
import { useCallback, useLayoutEffect, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router';

import { api } from '../api/client';
import { ApiError, type ImportDetection, type ImportResult } from '../api/types';
import { NotFound } from '../frame/AccessPages';
import { formatNumber, t } from '../i18n/i18n';
import { BusyButton } from '../shell/busy';
import { IMPORT_ACCEPT } from '../shell/ImportAs';
import { useStore } from '../shell/dom';
import { store } from '../store/store';
import { importFailureReason } from '../teach/importFailure';
import { importDetected, importUploaded } from '../teach/importFile';
import { detectedReading, READINGS, type ImportReading } from '../teach/importReading';
import { Page } from '../ui/Page';
import type { PageState } from '../ui/PageState';
import { invalidate, refusedWith, useOntology } from './data';
import { itemPath, workspacePath, WORKSPACES_PATH } from './paths';

/** A file dropped on the canvas, waiting for the Import page to take it. */
let handedOver: { file: File; path: string; session: number } | null = null;

/** Hands a file dropped on the canvas to the Import page, which opens on its File step with it. */
export function handOver(file: File, path: string): void {
  handedOver = { file, path, session: store.sessionVersion };
}

type Chosen =
  | { file: File; status: 'detecting' }
  | { file: File; status: 'detected' | 'uploading'; selection: number; detection: ImportDetection; reading: ImportReading }
  | { file: File; status: 'failed'; reason: string }
  | { file: File; status: 'capped' };

/** The API's refusal of a document whose scanned pages would pass the organization's monthly OCR page cap. */
const ocrCapReached = (err: unknown): boolean => err instanceof ApiError && err.problem.code === 'ocr_monthly_cap_reached';

export function ImportPage() {
  const { workspaceId = '', itemId = '' } = useParams();
  const session = useStore().sessionVersion;
  const ontology = useOntology(itemId, true);
  const item = ontology.status === 'ready' ? ontology.value.item : null;
  const refused = refusedWith(ontology);
  const model = itemPath(workspaceId, itemId, 'model');
  if (refused === 404 || (item && (item.id !== itemId || item.workspaceId !== workspaceId)))
    return <NotFound firstArea={{ name: t('workspaces.title'), path: WORKSPACES_PATH }} />;

  let state: PageState;
  if (refused === 403)
    state = { kind: 'no-permission', what: { key: 'state.noPermission.page', params: { page: t('model.import.title') } }, grantedBy: { key: 'state.noPermission.admins' } };
  else if (ontology.status === 'error')
    state = {
      kind: 'error',
      failed: { key: 'state.failed', params: { page: t('model.failed') } },
      reference: null,
      onRetry: () => invalidate(`ontology:${itemId}`),
    };
  else state = item ? { kind: 'ready' } : { kind: 'loading' };

  return (
    <Page
      id="B-08"
      crumbs={item ? [{ label: item.workspaceName, to: workspacePath(workspaceId) }, { label: item.name, to: model }] : []}
      title={t('model.import.title')}
      state={state}
    >
      <ImportStep key={`${session}:${model}`} model={model} itemId={itemId} session={session} path={itemPath(workspaceId, itemId, 'import')} />
    </Page>
  );
}

/** A file and its pending replies belong to this session and this destination only. */
function ImportStep({ model, itemId, session, path }: { model: string; itemId: string; session: number; path: string }) {
  const navigate = useNavigate();
  const st = useStore();
  const [dropped] = useState(() => (handedOver?.path === path && handedOver.session === session ? handedOver.file : null));
  const input = useRef<HTMLInputElement>(null);
  const [chosen, setChosen] = useState<Chosen | null>(null);
  const [over, setOver] = useState(false);
  const seq = useRef(0);
  const pending = useRef<AbortController | null>(null);

  const choose = useCallback((file: File | null | undefined) => {
    if (!file) return;
    pending.current?.abort();
    pending.current = new AbortController();
    const { signal } = pending.current;
    const mine = ++seq.current;
    setChosen({ file, status: 'detecting' });
    api.detectImport(file, signal).then(
      (detection) => {
        if (!signal.aborted) setChosen({ file, status: 'detected', selection: mine, detection, reading: detectedReading(detection) });
      },
      (err: unknown) => {
        if (signal.aborted) return;
        setChosen({ file, status: 'failed', reason: importFailureReason(err) });
      },
    );
  }, []);

  useLayoutEffect(() => {
    handedOver = null;
    if (dropped) choose(dropped);
    return () => {
      pending.current?.abort();
    };
  }, [choose, dropped]);

  const cancel = () => {
    pending.current?.abort();
    void navigate(model);
  };

  const confirm = async () => {
    if (chosen?.status !== 'detected' || session !== st.sessionVersion || st.ui.importing) return;
    const signal = pending.current?.signal;
    if (!signal || signal.aborted || chosen.selection !== seq.current) return;
    const { file, detection, reading } = chosen;
    if (reading !== 'whole' && reading !== 'sentences') {
      void navigate(model);
      void importDetected(file, detection, reading, itemId);
      return;
    }
    // A document is uploaded here, so a refusal of its upload stays on this page with the file chosen.
    setChosen({ ...chosen, status: 'uploading' });
    let imported: ImportResult;
    try {
      imported = await api.importSentences(file, detection.mediaType, signal);
    } catch (err) {
      if (!signal.aborted && session === st.sessionVersion) setChosen(ocrCapReached(err) ? { file, status: 'capped' } : { file, status: 'failed', reason: importFailureReason(err) });
      return;
    }
    if (signal.aborted || session !== st.sessionVersion) return;
    void navigate(model);
    void importUploaded(file, detection, reading, imported, itemId);
  };

  return (
    <div className="step-page">
      <ol className="steps" aria-label={t('model.import.steps')}>
        <li aria-current="step">
          <span className="step-n">1</span>
          {t('model.import.stepFile')}
        </li>
      </ol>
      <div className="step-body">
        <div
          className={`drop-zone${over ? ' over' : ''}`}
          data-testid="import-drop-zone"
          onDragOver={(e) => {
            e.preventDefault();
            setOver(true);
          }}
          onDragLeave={() => setOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setOver(false);
            choose(e.dataTransfer?.files?.[0]);
          }}
        >
          <span>{t('model.import.drop')}</span>
          <button type="button" className="btn" onClick={() => input.current?.click()}>
            {t('model.import.choose')}
          </button>
          <span className="field-help">{t('model.import.formats')}</span>
          <input
            type="file"
            id="importFile"
            hidden
            accept={IMPORT_ACCEPT}
            ref={input}
            onChange={(e) => {
              const f = e.currentTarget.files?.[0];
              e.currentTarget.value = '';
              choose(f);
            }}
          />
        </div>
        {chosen ? (
          <div className="import-chosen" data-testid="import-chosen">
            <dl className="props">
              <div>
                <dt>{chosen.file.name}</dt>
                <dd>{t('model.import.size', { size: formatNumber(Math.max(1, Math.round(chosen.file.size / 1024))) })}</dd>
              </div>
            </dl>
            {chosen.status === 'detecting' ? <p className="field-help">{t('model.import.detecting', { file: chosen.file.name })}</p> : null}
            {chosen.status === 'failed' ? (
              <p className="field-error" role="alert">
                {t('model.import.failed', { file: chosen.file.name, reason: chosen.reason })}
              </p>
            ) : null}
            {chosen.status === 'capped' ? (
              <p className="ps-line" role="alert">
                {t('model.import.ocrCapReached', { file: chosen.file.name })}
              </p>
            ) : null}
            {chosen.status === 'detected' || chosen.status === 'uploading' ? (
              <div className="field">
                <p data-testid="import-detected">{t('model.import.detected', { reading: READINGS.find((r) => r.reading === detectedReading(chosen.detection))?.label ?? '' })}</p>
                <label htmlFor="importReadAs">{t('model.import.readAs')}</label>
                <select
                  id="importReadAs"
                  value={chosen.reading}
                  disabled={chosen.status === 'uploading'}
                  onChange={(e) => setChosen({ ...chosen, reading: e.target.value as ImportReading })}
                >
                  {READINGS.map((r) => (
                    <option key={r.reading} value={r.reading}>
                      {r.label}
                    </option>
                  ))}
                </select>
              </div>
            ) : null}
          </div>
        ) : null}
        <div className="form-actions">
          <button type="button" className="btn" onClick={cancel}>
            {t('common.cancel')}
          </button>
          <BusyButton
            key={chosen && 'selection' in chosen ? chosen.selection : 0}
            type="button"
            className="btn primary"
            id="importConfirm"
            disabled={chosen?.status !== 'detected' || st.ui.importing}
            onClick={confirm}
          >
            {t('model.import.confirm')}
          </BusyButton>
        </div>
      </div>
    </div>
  );
}
