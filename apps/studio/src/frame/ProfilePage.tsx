/**
 * Profile (C-05), opened from the account menu: in wave 0, the password, changed with the dialog
 * of v1. No panel, no inspector, no rail item active.
 */
import { openChangePassword } from '../auth/ChangePasswordDialog';
import { t } from '../i18n/i18n';
import { Page } from '../ui/Page';

export function ProfilePage() {
  return (
    <Page id="C-05" crumbs={[]} title={t('account.profile.title')} state={{ kind: 'ready' }}>
      <section className="form-section profile">
        <h2>{t('account.profile.password')}</h2>
        <button className="btn" data-act="changePassword" onClick={() => openChangePassword()}>
          {t('account.profile.changePassword')}
        </button>
      </section>
    </Page>
  );
}
