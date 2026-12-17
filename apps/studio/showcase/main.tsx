/**
 * Entry of the showcase build: the Studio with the demo brain's button at the end of the tool row
 * and its screen-reader status. No client environment deploys this build; the product build
 * (`src/main.tsx`) carries none of it.
 */
import { App } from '../src/App';
import { boot } from '../src/boot';
import { BrainButton, BrainStatus } from './brain/BrainControls';
import './showcase.css';

void boot(
  <>
    <App tool={<BrainButton />} />
    <BrainStatus />
  </>,
);
