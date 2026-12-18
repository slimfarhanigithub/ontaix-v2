/**
 * The Studio and its addresses: the v1 Studio with its canvas at `/`, outside the frame and kept mounted, and the
 * pages of the areas at theirs (`areas/routes`), inside it. Any other address shows Not found in
 * the frame.
 */
import type { ReactNode } from 'react';
import { BrowserRouter, Route, Routes, useLocation } from 'react-router';

import { CANVAS_PATH } from './areas/navigation';
import { NavigationBridge } from './areas/NavigationBridge';
import { AREA_ROUTES } from './areas/routes';
import { Frame } from './frame/Frame';
import { ProfilePage } from './frame/ProfilePage';
import { Studio } from './shell/Studio';

/** `tool` is placed at the end of the v1 Studio's tool row. */
export function App({ tool }: { tool?: ReactNode }) {
  return (
    <BrowserRouter>
      <NavigationBridge />
      <Pages tool={tool} />
    </BrowserRouter>
  );
}

/** The v1 Studio, always mounted and shown at `/`, and the frame with the page at any other address. */
function Pages({ tool }: { tool?: ReactNode }) {
  const { pathname } = useLocation();
  return (
    <>
      <Studio tool={tool} active={pathname === CANVAS_PATH} />
      <Routes>
        <Route path={CANVAS_PATH} element={null} />
        <Route element={<Frame />}>
          {AREA_ROUTES.map((r) => (
            <Route key={r.path} path={r.path} element={r.element} />
          ))}
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="*" element={null} />
        </Route>
      </Routes>
    </>
  );
}
