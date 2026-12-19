import { ApiError } from '../api/types';
import { t, type MessageKey } from '../i18n/i18n';

const reasons = new Map<string, MessageKey>([
  ['unsupported_media_type', 'model.import.reason.unsupported'],
  ['payload_too_large', 'model.import.reason.size'],
  ['validation_failed', 'model.import.reason.invalid'],
  ['forbidden', 'model.import.reason.denied'],
  ['channel_disabled', 'model.import.reason.disabled'],
  ['busy', 'model.import.reason.busy'],
  ['rate_limited', 'model.import.reason.limited'],
  ['import_expired', 'model.import.reason.expired'],
  ['ocr_monthly_cap_reached', 'model.import.reason.ocrCap'],
]);

/** Server diagnostics may contain file contents. Only a known problem code selects a reason. */
export function importFailureReason(err: unknown, stage: 'file' | 'reading' = 'file'): string {
  if (stage === 'file' && err instanceof ApiError && err.problem.code === 'unavailable') return t('model.import.reason.unavailable');
  const key = err instanceof ApiError ? reasons.get(err.problem.code) : undefined;
  return t(key ?? 'model.import.reason.retry');
}
