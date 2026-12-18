/**
 * The ⋯ menu of a concept in the inspector, in the order of v1 and with the words of V2: Grow
 * concept, Lineage (a check while it is on), Expand…; Rename…, Move to domain product…; Delete.
 * Each item keeps its v1 rule of visibility and its v1 dialog, except Delete, which opens its
 * impact in place in the inspector.
 */
import { moveDialog, renameDialog } from '../admin/actions';
import { canDeleteFromDrawer } from '../admin/conceptDeletion';
import type { Node } from '../canvas/types';
import { t } from '../i18n/i18n';
import { canExpandFromDrawer, openExpandDialog } from '../shell/ExpandDialog';
import type { MoreMenuItem } from '../shell/MoreMenu';
import { store } from '../store/store';

export function conceptMenuItems(n: Node, expanding: boolean, onDelete: () => void): MoreMenuItem[] {
  const items: MoreMenuItem[] = [];
  if (n.kind !== 'source')
    items.push({
      id: 'drGrow',
      label: t('model.concept.grow'),
      icon: 'grow',
      group: 1,
      act: () => {
        const v = store.renderer?.v;
        store.openNewBox(n, (v ? v.W : innerWidth) * 0.35, (v ? v.H : innerHeight) * 0.4);
      },
    });
  if (n.kind === 'concept')
    items.push({ id: 'drLineage', label: t('model.concept.lineage'), icon: 'lineage', group: 1, checked: store.s.lineageNode === n, act: () => store.toggleLineage() });
  if (canExpandFromDrawer(n)) items.push({ id: 'drExpand', label: t('model.concept.expand'), icon: 'expand', group: 1, waiting: expanding, act: () => openExpandDialog(n) });
  if (canDeleteFromDrawer(n)) {
    items.push({ id: 'drRename', label: t('model.concept.rename'), icon: 'rename', group: 2, act: () => renameDialog(n) });
    items.push({ id: 'drMove', label: t('model.concept.move'), icon: 'move', group: 2, act: () => moveDialog(n) });
    items.push({ id: 'drDelete', label: t('model.concept.delete'), icon: 'delete', group: 3, danger: true, act: onDelete });
  }
  return items;
}
