/**
 * What surrounds the page of an area: the work area, the dialogs and the toasts the pages open,
 * and the access banner. The pages read the model of the canvas and the audit log, so both load
 * when an area page opens, and the audit log again after an action changed it.
 */
import { useEffect } from 'react';
import { Outlet } from 'react-router';

import { invalidateDirectory, loadDirectory } from '../admin/adminData';
import { PlatformAccessBanner } from '../auth/PlatformAccessBanner';
import { Dialog } from '../shell/Dialog';
import { useStore } from '../shell/dom';
import { Toasts } from '../shell/Toasts';
import { store } from '../store/store';

export function AreaLayout() {
  const st = useStore();
  const rev = st.ui.adminRev;
  useEffect(() => {
    void store.load();
    invalidateDirectory();
  }, []);
  useEffect(() => {
    void loadDirectory();
  }, [rev]);
  return (
    <div className="area-shell">
      <PlatformAccessBanner />
      <main className="work" data-testid="shell-main" id="main" tabIndex={-1}>
        <Outlet />
      </main>
      <Toasts />
      <Dialog />
    </div>
  );
}
