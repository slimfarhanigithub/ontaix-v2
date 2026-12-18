/**
 * The key G opens Governance, for a person who may open it, on the last page they opened there or
 * on its first page. For anyone else it does nothing.
 */
import { navigateTo } from '../areas/navigation';
import { firstPage } from '../areas/routes';
import { lastPage } from './lastPage';
import { meStore } from './meStore';

/** Opens Governance and answers true, or answers false when the person may not open it. */
export function openGovernance(): boolean {
  const state = meStore.state;
  if (state.status !== 'ready' || !state.me.areas.includes('governance')) return false;
  navigateTo(lastPage(state.me.user.id, 'governance') ?? (firstPage('governance') as string));
  return true;
}
