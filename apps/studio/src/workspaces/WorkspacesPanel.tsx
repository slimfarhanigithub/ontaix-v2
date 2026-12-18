/**
 * The panel of the area Workspaces: the workspaces the person can enter, each with its number of
 * items, also inside a workspace (its folders and items are in its table). Inside an item, the
 * way back to its workspace, the item's head (its name and its type) and its sections: Model in
 * wave 0. The Import page keeps Model active.
 */
import { Link } from 'react-router';

import { Icon } from '../frame/icons';
import { formatNumber, t } from '../i18n/i18n';
import { useOntology, useWorkspaces } from './data';
import { itemPath, placeOf, workspacePath } from './paths';

export function WorkspacesPanel({ path, onPick }: { path: string; onPick?: () => void }) {
  const { workspaceId, itemId } = placeOf(path);
  if (workspaceId && itemId) return <ItemSections workspaceId={workspaceId} itemId={itemId} onPick={onPick} />;
  return <WorkspaceEntries current={workspaceId} onPick={onPick} />;
}

function WorkspaceEntries({ current, onPick }: { current: string | null; onPick?: () => void }) {
  const workspaces = useWorkspaces();
  if (workspaces.status !== 'ready') return null;
  return (
    <>
      {workspaces.value.map((w) => (
        <Link
          key={w.id}
          to={workspacePath(w.id)}
          className="panel-item"
          data-testid={`panel-item-${w.id}`}
          aria-current={w.id === current ? 'page' : undefined}
          onClick={onPick}
        >
          <Icon name="workspaces" size={16} />
          <span className="panel-label">{w.name}</span>
          <span className="panel-count">{formatNumber(w.counts.items)}</span>
        </Link>
      ))}
    </>
  );
}

function ItemSections({ workspaceId, itemId, onPick }: { workspaceId: string; itemId: string; onPick?: () => void }) {
  const ontology = useOntology(itemId);
  const workspaces = useWorkspaces();
  const item = ontology.status === 'ready' ? ontology.value.item : null;
  const workspaceName = item?.workspaceName ?? (workspaces.status === 'ready' ? workspaces.value.find((w) => w.id === workspaceId)?.name : undefined) ?? '';
  return (
    <>
      <Link to={workspacePath(workspaceId)} className="panel-back" aria-label={t('workspaces.panel.back', { name: workspaceName })} onClick={onPick}>
        <Icon name="chevron" size={16} />
        <span>{workspaceName}</span>
      </Link>
      {item ? (
        <div className="panel-item-head">
          <b>{item.name}</b>
          <span>{t('workspaces.type.ontology')}</span>
        </div>
      ) : null}
      <Link to={itemPath(workspaceId, itemId, 'model')} className="panel-item" data-testid="panel-item-model" aria-current="page" onClick={onPick}>
        <Icon name="page" size={16} />
        <span>{t('model.section.model')}</span>
      </Link>
    </>
  );
}
