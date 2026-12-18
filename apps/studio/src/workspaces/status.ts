/** The badge of an item's status: an ontology is Draft, Live or At risk. */
import type { ItemStatus } from '../api/types';
import type { StatusKey } from '../ui/StatusBadge';

export function statusOf(status: ItemStatus): StatusKey {
  if (status === 'live') return 'live';
  if (status === 'at_risk') return 'atRisk';
  return 'draft';
}
