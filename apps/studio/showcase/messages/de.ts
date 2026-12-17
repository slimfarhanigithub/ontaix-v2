import type { en as source } from './en';
import type { Translation } from '../../src/i18n/translation';

export const de: Translation<typeof source> = {
  'demo.button.label': 'Ein Demo-Gehirn wachsen lassen',
  'demo.button.start': 'Ein Demo-Gehirn wachsen lassen: eine große Beispielontologie, auf die Leinwand gezeichnet, nie gespeichert',
  'demo.button.stop': 'Das Demo-Gehirn anhalten (Esc)',
  'demo.bar.grown': 'Das Demo-Gehirn ist gewachsen: {n} Konzepte.',
};
