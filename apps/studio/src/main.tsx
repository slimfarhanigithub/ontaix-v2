/** Entry of the Studio's product build: the Studio itself, nothing else (`boot.tsx`). */
import { App } from './App';
import { boot } from './boot';

void boot(<App />);
