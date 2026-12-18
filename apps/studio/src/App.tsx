/**
 * The Studio and its addresses: every page sits in the frame at its address (`areas/routes`),
 * Profile outside the areas, and `/` opens the first page of the person. Any other address shows
 * Not found in the frame.
 */
import { BrowserRouter, Route, Routes } from 'react-router';

import { NavigationBridge } from './areas/NavigationBridge';
import { AREA_ROUTES } from './areas/routes';
import { Frame } from './frame/Frame';
import { ProfilePage } from './frame/ProfilePage';

export function App() {
  return (
    <BrowserRouter>
      <NavigationBridge />
      <Routes>
        <Route element={<Frame />}>
          {AREA_ROUTES.map((r) => (
            <Route key={r.path} path={r.path} element={r.element} />
          ))}
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="*" element={null} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
