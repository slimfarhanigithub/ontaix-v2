/**
 * Wordmark, listening status and the "Show changes" button that appears while the
 * panel is hidden. Markup from reference/ontaix-studio-reference.html lines 186-190, without the
 * scene counter and scene name. "Show changes" sits at the right of the header row, so it never
 * overlaps the wordmark when the panel's width goes to 0. Under 900 px it
 * always shows and opens the changes panel's full-screen sheet.
 */
import { useAuth } from '../auth/authStore';
import { useT } from '../i18n/i18n';
import { PRODUCT_NAME } from '../product';
import { refStyle, useStore } from './dom';

export function Header() {
  const st = useStore();
  const { session } = useAuth();
  const t = useT();
  const { proposals, listening } = st.ui;
  // A super admin's support session shows the organization read-only; the pill says so for its whole life.
  const support = session?.support ?? null;
  return (
    <>
      <header>
        <div>
          <div className="wordmark">
            <i></i>{PRODUCT_NAME} <small>{t('shell.header.tagline')}</small>
          </div>
          <div className={`status${listening || support ? ' on' : ''}`} id="status">
            <i></i>
            <span>{support ? t('shell.header.supportPill', { organization: support.organization.name }) : t('shell.header.listening')}</span>
          </div>
        </div>
        <div className="scene">
          <div ref={refStyle('margin-top:6px;text-align:right;pointer-events:auto')}>
            <button
              className="admin-open"
              id="panelShow"
              ref={refStyle('display:none')}
              title={t('shell.header.showChangesTitle')}
              onClick={() => st.togglePanel()}
            >
              {proposals.length ? t('shell.header.showChangesCount', { n: proposals.length }) : t('shell.header.showChanges')}
            </button>
          </div>
        </div>
      </header>
    </>
  );
}
