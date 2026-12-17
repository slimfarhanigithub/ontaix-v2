/**
 * The Studio and its addresses: the v1 Studio with its canvas at `/`, and the pages of the areas
 * at theirs (`areas/routes`). Any other address shows the v1 Studio.
 */
import type { ReactNode } from 'react';
import { BrowserRouter, Route, Routes } from 'react-router';

import { AreaLayout } from './areas/AreaLayout';
import { NavigationBridge } from './areas/NavigationBridge';
import { AREA_ROUTES } from './areas/routes';
import { Studio } from './shell/Studio';

/** `tool` is placed at the end of the v1 Studio's tool row. */
export function App({ tool }: { tool?: ReactNode }) {
  return (
    <BrowserRouter>
      <NavigationBridge />
      <Routes>
        <Route path="/" element={<Studio tool={tool} />} />
        <Route element={<AreaLayout />}>
          {AREA_ROUTES.map((r) => (
            <Route key={r.path} path={r.path} element={r.element} />
          ))}
        </Route>
        <Route path="*" element={<Studio tool={tool} />} />
      </Routes>
    </BrowserRouter>
  );
}
