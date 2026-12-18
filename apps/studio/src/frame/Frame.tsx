/**
 * The frame of every page of an area: the header (the product name, the search that opens the
 * command menu, the person's menu), the rail of the areas the person opens, the panel of the
 * area, the work area and the inspector. Profile sits in the frame outside every area. It reads the person (`GET /v2/me`) and,
 * for the pages, the model of the canvas and the audit log. A page of an area the person may not
 * open shows No access in its place; a person whose roles open no area sees No area; an address
 * that names nothing shows Not found.
 */
import { useEffect, useState } from 'react';
import { Link, Outlet, useLocation } from 'react-router';

import { invalidateDirectory, loadDirectory } from '../admin/adminData';
import type { Area } from '../api/types';
import { firstPage, RAIL, routeAt, type AreaId } from '../areas/routes';
import { PlatformAccessBanner } from '../auth/PlatformAccessBanner';
import { t } from '../i18n/i18n';
import { Dialog } from '../shell/Dialog';
import { useStore } from '../shell/dom';
import { Toasts } from '../shell/Toasts';
import { store } from '../store/store';
import { FrameError, NoAccess, NoArea, NotFound } from './AccessPages';
import { AccountMenu } from './AccountMenu';
import { AreaPanel, initiallyFolded, keepFolded, SectionsMenu } from './AreaPanel';
import { CommandMenu, commandMenu } from './CommandMenu';
import { InspectorHost } from './Inspector';
import { rememberPage } from './lastPage';
import { meStore, useMe } from './meStore';
import { Rail } from './Rail';

const areaIdOf = (a: Area): AreaId => (a === 'admin_portal' ? 'admin' : a);

/** The pages of the frame that belong to no area. */
export const OUTSIDE_AREAS = new Set(['/profile']);

const MAC = typeof navigator !== 'undefined' && /Mac|iPhone|iPad/.test(navigator.platform || '');

export function Frame() {
  const st = useStore();
  const me = useMe();
  const { pathname } = useLocation();
  const [folded, setFolded] = useState(initiallyFolded);
  const rev = st.ui.adminRev;
  useEffect(() => {
    meStore.load();
    void store.load();
    invalidateDirectory();
  }, []);
  useEffect(() => {
    void loadDirectory();
  }, [rev]);

  const route = routeAt(pathname);
  const areas = me.status === 'ready' ? me.me.areas.map(areaIdOf) : [];
  const person = me.status === 'ready' ? me.me.user.id : '';
  const allowed = !!route && areas.includes(route.area);
  useEffect(() => {
    if (route && allowed && person) rememberPage(person, route.area, pathname);
  }, [route, allowed, person, pathname]);

  const first = RAIL.find((a) => areas.includes(a.id) && firstPage(a.id) !== null) ?? null;
  const home = first ? (firstPage(first.id) as string) : '/';
  let content;
  if (me.status === 'error') content = <FrameError />;
  else if (me.status !== 'ready') content = null;
  else if (!first) content = <NoArea organization={me.me.organization.name} />;
  else if (OUTSIDE_AREAS.has(pathname)) content = <Outlet />;
  else if (!route) content = <NotFound firstArea={{ name: t(first.name), path: home }} />;
  else if (!allowed) content = <NoAccess title={t(route.title)} />;
  else content = <Outlet />;
  const panelArea = me.status === 'ready' && route && allowed ? route.area : null;

  return (
    <div className="frame" data-testid="shell-frame">
      <a className="skip-link" href="#main">
        {t('shell.skipToContent')}
      </a>
      <header className="frame-header" data-testid="shell-header">
        <Link to={home} className="wordmark">
          <i></i>
          {t('shell.header.product')}
        </Link>
        <button className="search" data-testid="shell-search" aria-label={t('shell.header.search')} onClick={() => commandMenu.set(true)}>
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" aria-hidden="true">
            <circle cx="7" cy="7" r="4.5" />
            <path d="m10.5 10.5 3 3" />
          </svg>
          <span className="search-text">{t('shell.header.search')}</span>
          <kbd className="search-key">{MAC ? t('shell.header.searchKeyMac') : t('shell.header.searchKey')}</kbd>
        </button>
        {me.status === 'ready' ? <AccountMenu me={me.me} /> : <span className="person-space"></span>}
      </header>
      <PlatformAccessBanner />
      <div className="frame-body">
        <Rail areas={areas} active={route?.area ?? null} person={person} />
        {panelArea ? (
          <AreaPanel
            area={panelArea}
            path={pathname}
            folded={folded}
            onFold={(f) => {
              setFolded(f);
              keepFolded(f);
            }}
          />
        ) : null}
        <InspectorHost>
          <main className="work" data-testid="shell-main" id="main" tabIndex={-1}>
            {panelArea ? (
              <div className="sections-bar">
                <SectionsMenu area={panelArea} path={pathname} />
              </div>
            ) : null}
            {content}
          </main>
        </InspectorHost>
      </div>
      <Toasts />
      <Dialog />
      <CommandMenu />
    </div>
  );
}
