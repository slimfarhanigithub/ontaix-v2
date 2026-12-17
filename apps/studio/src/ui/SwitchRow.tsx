/**
 * A setting: its label, one helper line, and a switch in a fixed column, its state written beside
 * it. A locked setting shows `Always on` in place of the switch.
 */
import { useId } from 'react';

import { t } from '../i18n/i18n';

interface SwitchRowProps {
  /** Identifies the setting for the suites (`data-set`). */
  id: string;
  label: string;
  help: string;
  on: boolean;
  locked?: boolean;
  onChange?: (on: boolean) => void;
}

export function SwitchRow({ id, label, help, on, locked, onChange }: SwitchRowProps) {
  const labelId = useId();
  const helpId = useId();
  return (
    <div className="switch-row">
      <span className="sw-label" id={labelId}>
        {label}
      </span>
      <span className="sw-help" id={helpId}>
        {help}
      </span>
      {locked ? (
        <span className="sw-state">{t('common.locked')}</span>
      ) : (
        <span className="sw-control">
          <span className="sw-state" aria-hidden="true">
            {on ? t('common.enabled') : t('common.disabled')}
          </span>
          <button
            type="button"
            role="switch"
            className="sw"
            data-set={id}
            aria-checked={on}
            aria-labelledby={labelId}
            aria-describedby={helpId}
            onClick={() => onChange?.(!on)}
          >
            <i></i>
          </button>
        </span>
      )}
    </div>
  );
}
