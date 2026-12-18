/**
 * A status as a round badge from the one list of statuses. Its colour follows its tone: gold for
 * what waits for a person, blue for what a machine is doing, green for a pass, red for a failure,
 * neutral for the rest. The word is always written, so colour never carries the meaning alone.
 */
import { t, type MessageKey } from '../i18n/i18n';

export type StatusKey =
  | 'draft'
  | 'proposed'
  | 'approved'
  | 'inTest'
  | 'live'
  | 'published'
  | 'deprecated'
  | 'atRisk'
  | 'blocked'
  | 'rejected'
  | 'retired'
  | 'paused'
  | 'passed'
  | 'failed'
  | 'running'
  | 'waiting'
  | 'expired'
  | 'open'
  | 'resolved';

type Tone = 'neutral' | 'person' | 'pass' | 'machine' | 'failure';

const TONE: Record<StatusKey, Tone> = {
  draft: 'neutral',
  proposed: 'person',
  approved: 'pass',
  inTest: 'machine',
  live: 'pass',
  published: 'pass',
  deprecated: 'neutral',
  atRisk: 'failure',
  blocked: 'failure',
  rejected: 'failure',
  retired: 'neutral',
  paused: 'neutral',
  passed: 'pass',
  failed: 'failure',
  running: 'machine',
  waiting: 'person',
  expired: 'neutral',
  open: 'person',
  resolved: 'pass',
};

export function StatusBadge({ status }: { status: StatusKey }) {
  return (
    <span className={`badge badge-${TONE[status]}`} role="status">
      {TONE[status] === 'pass' ? <i aria-hidden="true"></i> : null}
      {t(`status.${status}` as MessageKey)}
    </span>
  );
}
