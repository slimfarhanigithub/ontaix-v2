import type { en as source } from './en';
import type { Translation } from '../../src/i18n/translation';

export const fr: Translation<typeof source> = {
  'demo.button.label': 'Faire pousser un cerveau de démonstration',
  'demo.button.start': 'Faire pousser un cerveau de démonstration : une grande ontologie d’exemple dessinée sur le canevas, jamais enregistrée',
  'demo.button.stop': 'Arrêter le cerveau de démonstration (Échap)',
  'demo.bar.grown': 'Le cerveau de démonstration a poussé : {n} concepts.',
};
