/**
 * Import routing: a picked or dropped file is sent to `POST /import/detect`, which says from its
 * bytes whether it is a document or an ontology. A document is read whole; an ontology goes to
 * ontology import in the detected format. The file, its detection and its reading are kept, so
 * `#imAs` can import the same file again read another way.
 */
import { api } from '../api/client';
import type { ImportDetection, ImportResult } from '../api/types';
import { t } from '../i18n/i18n';
import { store } from '../store/store';
import { importFailureReason } from './importFailure';
import { detectedReading, type ImportReading } from './importReading';
import { importOntology } from './ontology';
import { importDocument, readImportedDocument } from './teach';

/** Detects what the file is, then imports it read that way. */
export async function importFile(file: File | null | undefined): Promise<void> {
  const companyId = store.s.activeCompany?.sid;
  if (!file || !companyId || store.ui.importing) return;
  const session = store.sessionVersion;
  store.ui.importing = true;
  store.bump();
  let detection;
  try {
    detection = await api.detectImport(file);
  } catch (err) {
    if (session !== store.sessionVersion) return;
    const reason = importFailureReason(err);
    store.caption(t('teach.import.failed'), t('teach.import.unreadable', { file: file.name, reason }));
    return;
  } finally {
    if (session === store.sessionVersion) {
      store.ui.importing = false;
      store.bump();
    }
  }
  if (session === store.sessionVersion) await importDetected(file, detection, detectedReading(detection), companyId);
}

/**
 * Imports a file whose detection the person has seen, read the way they chose: the Import page
 * detects first and imports on its Import button.
 */
export async function importDetected(file: File, detection: ImportDetection, reading: ImportReading, companyId: string): Promise<void> {
  if (store.ui.importing) return;
  store.ui.lastImport = { file, detection, reading };
  store.bump();
  if (reading === 'whole' || reading === 'sentences')
    return importDocument(file, reading === 'whole' ? 'document' : 'sentences', detection.mediaType, companyId);
  return importOntology(file, reading, companyId);
}

/**
 * Reads a document the Import page has already uploaded, so a refusal of the upload stays on that
 * page: whole or sentence by sentence, as the person chose.
 */
export async function importUploaded(file: File, detection: ImportDetection, reading: 'whole' | 'sentences', imported: ImportResult, companyId: string): Promise<void> {
  if (store.ui.importing) return;
  store.ui.lastImport = { file, detection, reading };
  store.bump();
  await readImportedDocument(file, imported, reading === 'whole' ? 'document' : 'sentences', companyId);
}

/** Imports the last imported file again, read the way the owner chose. */
export async function importAgain(reading: ImportReading): Promise<void> {
  const last = store.ui.lastImport;
  const companyId = store.s.activeCompany?.sid;
  if (!last || !companyId || store.ui.importing) return;
  await importDetected(last.file, last.detection, reading, companyId);
}
