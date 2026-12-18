/**
 * What the command menu offers in wave 0: the pages of the areas the person opens, matched in the
 * browser, and the actions of the page the person is on, each with its shortcut. On the canvas,
 * the actions of the model: Import, Export ontology, Arrange and Full screen.
 */
import { openExport } from '../admin/ExportDialog';
import type { Area } from '../api/types';
import { CANVAS_PATH } from '../areas/navigation';
import { AREA_ROUTES, RAIL, type AreaId } from '../areas/routes';
import { t, type MessageKey } from '../i18n/i18n';
import { store } from '../store/store';

export interface PageCommand {
  kind: 'page';
  id: string;
  name: string;
  /** The area the page sits in. */
  where: string;
  path: string;
}

export interface ActionCommand {
  kind: 'action';
  id: string;
  name: string;
  /** The key that runs it outside the menu, when it has one. */
  shortcut: string | null;
  run: () => void;
}

const areaIdOf = (a: Area): AreaId => (a === 'admin_portal' ? 'admin' : a);

/** The pages of the areas the person opens, in the rail's order. */
export function pageCommands(areas: Area[]): PageCommand[] {
  const open = new Set(areas.map(areaIdOf));
  const out: PageCommand[] = [];
  for (const area of RAIL) {
    if (!open.has(area.id)) continue;
    if (area.id === 'workspaces') out.push({ kind: 'page', id: 'workspaces', name: t(area.name), where: t(area.name), path: CANVAS_PATH });
    for (const r of AREA_ROUTES.filter((x) => x.area === area.id))
      out.push({ kind: 'page', id: r.path, name: t(r.title), where: t(area.name), path: r.path });
  }
  return out;
}

const action = (id: string, name: MessageKey, shortcut: string | null, run: () => void): ActionCommand => ({ kind: 'action', id, name: t(name), shortcut, run });

/** The actions of the page at `path`. */
export function actionCommands(path: string): ActionCommand[] {
  if (path !== CANVAS_PATH) return [];
  return [
    action('import', 'command.action.import', 'I', () => (document.getElementById('importFile') as HTMLInputElement | null)?.click()),
    action('export', 'command.action.export', null, () => openExport()),
    action('arrange', 'command.action.arrange', 'A', () => store.arrange()),
    action('full-screen', 'command.action.fullScreen', 'F', () => {
      if (document.fullscreenElement) void document.exitFullscreen();
      else void document.documentElement.requestFullscreen?.();
    }),
  ];
}
