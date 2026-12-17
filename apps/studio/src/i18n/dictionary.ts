/** The English catalogue and the key type every `t` call is checked against. */
import { en } from './en';
import type { Translation } from './translation';

export type Dictionary = Translation<typeof en>;

export type MessageKey = keyof Dictionary;

export const dictionary: Dictionary = en;
