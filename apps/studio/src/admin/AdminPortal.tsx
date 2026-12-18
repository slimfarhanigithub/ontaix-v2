/**
 * The admin portal's navigation and the page it shows (`renderAdmin`, reference line 957). It
 * holds the Companies page only; every other page of v1 lives at its address in its area.
 */
import { useEffect } from 'react';

import { useT } from '../i18n/i18n';
import { useStore } from '../shell/dom';
import { invalidateDirectory, loadDirectory } from './adminData';
import { Companies } from './pages/ModelPages';

export function AdminNav() {
  const st = useStore();
  const t = useT();
  return (
    <>
      <div className="grp">{t('admin.nav.model')}</div>
      <button data-page="companies" className="on">
        {t('admin.nav.companies')}
        <span>{st.s.companies.length}</span>
      </button>
    </>
  );
}

export function AdminMain() {
  const st = useStore();
  const { adminOpen, adminRev } = st.ui;
  useEffect(() => {
    if (adminOpen) invalidateDirectory();
  }, [adminOpen]);
  useEffect(() => {
    if (adminOpen) void loadDirectory();
  }, [adminOpen, adminRev]);
  return <Companies />;
}
