/**
 * The English dictionary, the source of every Studio label: one file per area, merged here.
 * Values are the exact strings the Studio shows; placeholders follow `format.ts`.
 */
import { account } from './en/account';
import { admin } from './en/admin';
import { auth } from './en/auth';
import { canvas } from './en/canvas';
import { catalog } from './en/catalog';
import { command } from './en/command';
import { common } from './en/common';
import { governance } from './en/governance';
import { monitor } from './en/monitor';
import { platform } from './en/platform';
import { shell } from './en/shell';
import { state } from './en/state';
import { status } from './en/status';
import { teach } from './en/teach';

export const areas = { common, state, auth, platform, admin, shell, teach, canvas, catalog, monitor, governance, command, account, status };

export const en = { ...common, ...state, ...auth, ...platform, ...admin, ...shell, ...teach, ...canvas, ...catalog, ...monitor, ...governance, ...command, ...account, ...status };
