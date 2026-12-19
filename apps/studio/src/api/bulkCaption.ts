import { t } from '../i18n/i18n';
import type { BulkResult } from './types';

/** Only a completed decision can claim that every proposal was handled. */
export function bulkCaption(action: 'approved' | 'rejected', result: BulkResult) {
  const { approved, rejected, remaining } = result;
  if (action === 'approved' && rejected > 0) {
    return { kicker: t('model.tab.changes'), text: t('teach.caption.mixedCounts', { approved, rejected }) };
  }
  const count = result[action];
  if (count > 0 && remaining === 0) {
    return action === 'approved'
      ? { kicker: t('common.lead.approved'), text: t('teach.caption.approvedAll') }
      : { kicker: t('common.lead.rejected'), text: t('teach.caption.rejectedAll') };
  }
  return {
    kicker: t('model.tab.changes'),
    text: t(action === 'approved' ? 'teach.caption.approvedCount' : 'teach.caption.rejectedCount', { count }),
  };
}
