/**
 * C-04, shown in place of a page inside the frame, with the header and the rail but no panel
 * and no inspector: No access to a page of an area the person may not open; No area for a
 * person whose roles open none; Not found for an address that names nothing; Error when the
 * person could not be read.
 */
import type { ReactNode } from 'react';
import { useNavigate } from 'react-router';

import { auth } from '../auth/authStore';
import { t } from '../i18n/i18n';
import { BusyButton } from '../shell/busy';
import { PageStateView, type PageState } from '../ui/PageState';
import { meStore } from './meStore';

function C04({ state, children }: { state: PageState; children?: ReactNode }) {
  return (
    <section className="page c04" data-page="C-04" data-state={state.kind}>
      <div className="page-content">
        <PageStateView state={state} skeleton={null}>
          {null}
        </PageStateView>
        {children}
      </div>
    </section>
  );
}

/** No access: the page and who can give access to it. */
export function NoAccess({ title }: { title: string }) {
  return <C04 state={{ kind: 'no-permission', what: { key: 'state.noPermission.page', params: { page: title } }, grantedBy: { key: 'state.noPermission.admins' } }} />;
}

/** No area: the person's roles open no area of the wave. */
export function NoArea({ organization }: { organization: string }) {
  return (
    <section className="page c04" data-page="C-04" data-state="no-permission">
      <div className="page-content">
        <div className="ps-centre">
          <h2 className="ps-title">{t('state.noPermission.title')}</h2>
          <p className="ps-sentence">{t('state.noArea', { organization })}</p>
          <BusyButton className="btn" onClick={() => auth.signOut()}>
            {t('common.signOut')}
          </BusyButton>
        </div>
      </div>
    </section>
  );
}

/** Not found: the address names nothing; the way on is the first area of the rail, or back. */
export function NotFound({ firstArea }: { firstArea: { name: string; path: string } | null }) {
  const navigate = useNavigate();
  return (
    <section className="page c04" data-page="C-04" data-state="not-found">
      <div className="page-content">
        <div className="ps-centre">
          <h2 className="ps-title">{t('state.notFound.title')}</h2>
          <p className="ps-sentence">{t('state.notFound.sentence')}</p>
          <div className="ps-actions">
            {firstArea ? (
              <button className="btn primary" onClick={() => void navigate(firstArea.path)}>
                {t('state.notFound.firstArea', { area: firstArea.name })}
              </button>
            ) : null}
            <button className="btn" onClick={() => history.back()}>
              {t('state.back')}
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}

/** Error: the person could not be read, so the frame cannot say which areas they open. */
export function FrameError() {
  return <C04 state={{ kind: 'error', failed: { key: 'state.failed.person' }, reference: null, onRetry: () => meStore.load(true) }} />;
}
