/**
 * Entry of the showcase build: the v1 Studio, full screen, with the demo brain's button at the end of the tool row
 * and its screen-reader status. No client environment deploys this build; the product build
 * (`src/main.tsx`) carries none of it.
 */
import { BrowserRouter } from 'react-router';

import { NavigationBridge } from '../src/areas/NavigationBridge';
import { boot } from '../src/boot';
import { Studio } from '../src/shell/Studio';
import { BrainButton, BrainStatus } from './brain/BrainControls';
import './showcase.css';

void boot(
  <>
    <BrowserRouter>
      <NavigationBridge />
      <Studio tool={<BrainButton />} active />
    </BrowserRouter>
    <BrainStatus />
  </>,
);
