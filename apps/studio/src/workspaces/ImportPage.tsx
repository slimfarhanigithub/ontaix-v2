/**
 * Import (B-08), wave 0: the File step. A file chosen here, or dropped on the canvas of the
 * Model, is detected at once from its bytes: its name and size, then what it was detected as,
 * with Read as to read it another way. Import goes back to the Model and reads the file there, so
 * the proposals it makes arrive in Changes while the bar's caption follows the reading. A file the
 * API cannot read shows why, in place of the detected line.
 */
import { useEffect, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router';

import { api } from '../api/client';
import { ApiError, type ImportDetection } from '../api/types';
import { formatNumber, t } from '../i18n/i18n';
import { IMPORT_ACCEPT } from '../shell/ImportAs';
import { useStore } from '../shell/dom';
import { importDetected } from '../teach/importFile';
import { detectedReading, READINGS, type ImportReading } from '../teach/importReading';
import { Page } from '../ui/Page';
import type { PageState } from '../ui/PageState';
import { useOntology, useWorkspaces } from './data';
import { itemPath, workspacePath } from './paths';

/** A file dropped on the canvas, waiting for the Import page to take it. */
let handedOver: File | null = null;

/** Hands a file dropped on the canvas to the Import page, which opens on its File step with it. */
export function handOver(file: File): void {
  handedOver = file;
}

type Chosen =
  | { file: File; status: 'detecting' }
  | { file: File; status: 'detected'; detection: ImportDetection; reading: ImportReading }
  | { file: File; status: 'failed'; reason: string };

export function ImportPage() {
  const { workspaceId = '', itemId = '' } = useParams();
  const navigate = useNavigate();
  const st = useStore();
  const ontology = useOntology(itemId);
  const workspaces = useWorkspaces();
  const input = useRef<HTMLInputElement>(null);
  const [chosen, setChosen] = useState<Chosen | null>(null);
  const [over, setOver] = useState(false);
  const seq = useRef(0);

  const choose = (file: File | null | undefined) => {
    if (!file) return;
    const mine = ++seq.current;
    setChosen({ file, status: 'detecting' });
    api.detectImport(file).then(
      (detection) => {
        if (seq.current === mine) setChosen({ file, status: 'detected', detection, reading: detectedReading(detection) });
      },
      (err: unknown) => {
        if (seq.current !== mine) return;
        const reason = err instanceof ApiError ? err.problem.detail || err.problem.title : (err as Error).message;
        setChosen({ file, status: 'failed', reason });
      },
    );
  };

  useEffect(() => {
    const dropped = handedOver;
    handedOver = null;
    if (dropped) choose(dropped);
    // The dropped file is taken once, when the page opens.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const name = ontology.status === 'ready' ? ontology.value.item.name : '';
  const workspaceName =
    ontology.status === 'ready' ? ontology.value.item.workspaceName : workspaces.status === 'ready' ? (workspaces.value.find((w) => w.id === workspaceId)?.name ?? '') : '';
  const model = itemPath(workspaceId, itemId, 'model');
  const state: PageState = ontology.status === 'loading' ? { kind: 'loading' } : { kind: 'ready' };

  const confirm = () => {
    if (chosen?.status !== 'detected') return;
    void navigate(model);
    void importDetected(chosen.file, chosen.detection, chosen.reading);
  };

  return (
    <Page id="B-08" crumbs={[{ label: workspaceName, to: workspacePath(workspaceId) }, { label: name, to: model }]} title={t('model.import.title')} state={state}>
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
              {chosen.status === 'detected' ? (
                <div className="field">
                  <p data-testid="import-detected">{t('model.import.detected', { reading: READINGS.find((r) => r.reading === detectedReading(chosen.detection))?.label ?? '' })}</p>
                  <label htmlFor="importReadAs">{t('model.import.readAs')}</label>
                  <select id="importReadAs" value={chosen.reading} onChange={(e) => setChosen({ ...chosen, reading: e.target.value as ImportReading })}>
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
            <button type="button" className="btn" onClick={() => void navigate(model)}>
              {t('common.cancel')}
            </button>
            <button type="button" className="btn primary" id="importConfirm" disabled={chosen?.status !== 'detected' || st.ui.importing} onClick={confirm}>
              {t('model.import.confirm')}
            </button>
          </div>
        </div>
      </div>
    </Page>
  );
}
