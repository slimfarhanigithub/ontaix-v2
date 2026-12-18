/**
 * The "Add a company" dialog. Markup and behaviour from
 * reference/ontaix-studio-reference.html lines 614-615 (`openAddCompany`).
 */
import { api } from '../api/client';
import type { Company } from '../canvas/types';
import { t } from '../i18n/i18n';
import { store } from '../store/store';

/** Adds a company to the view, starting from one cell, and makes it the one being taught. */
async function addCompany(name: string, sub: string): Promise<Company | null> {
  const created = await api.createCompany({ name, sub, start: 'one_cell' });
  const c = store.companyBySid(created.company.id);
  if (c) {
    store.s.activeCompany = c;
    store.renderCompanies();
  }
  return c;
}

export function openAddCompany(): void {
  store.openDialog({
    title: t('shell.addCompany.title'),
    sub: t('shell.addCompany.sub'),
    body: (
      <div className="form">
        <label>{t('shell.addCompany.name')}</label>
        <input id="acName" placeholder={t('shell.addCompany.namePlaceholder')} />
        <label>{t('shell.addCompany.context')}</label>
        <input id="acSub" placeholder={t('shell.addCompany.contextPlaceholder')} />
      </div>
    ),
    buttons: [
      { label: t('common.cancel') },
      {
        label: t('shell.addCompany.add'),
        cls: 'primary',
        onClick: (bk) => {
          const nameInput = bk.querySelector<HTMLInputElement>('#acName');
          const name = nameInput?.value.trim() || '';
          if (!name) {
            nameInput?.focus();
            return false;
          }
          const sub = bk.querySelector<HTMLInputElement>('#acSub')?.value.trim() || '';
          return addCompany(name, sub).then((c) => {
            if (!c) return;
            store.caption(
              t('shell.addCompany.joins', { name: c.name }),
              t('shell.addCompany.joinsText', { next: t('shell.addCompany.emptyNext') }),
            );
            store.toast2(t('shell.addCompany.added'), name);
            if (store.ui.adminOpen) store.renderAdmin();
          });
        },
      },
    ],
  });
}
