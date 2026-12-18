/**
 * The facts about one object as label and value pairs, in one order everywhere: Type, Status,
 * Owner, then what is specific, then Modified and Modified by. A row whose server side is not
 * delivered is left out by the page, never shown empty; an empty value reads `—`.
 */
import type { ReactNode } from 'react';

import { t, type MessageKey } from '../i18n/i18n';

export interface PropertyRow {
  label: MessageKey;
  value: ReactNode;
  /** Becomes `data-testid="property-<id>"`. */
  id: string;
}

export function PropertyList({ rows }: { rows: PropertyRow[] }) {
  return (
    <dl className="props">
      {rows.map((r) => (
        <div key={r.id} data-testid={`property-${r.id}`}>
          <dt>{t(r.label)}</dt>
          <dd>{r.value === null || r.value === undefined || r.value === '' ? t('common.none') : r.value}</dd>
        </div>
      ))}
    </dl>
  );
}
