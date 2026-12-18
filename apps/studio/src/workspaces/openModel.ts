/**
 * Opens the Model of the ontology a concept or a relationship belongs to, from a page that is not
 * the Model (a row of the Catalog). The ontology's item names its workspace. The answer comes once
 * the canvas of the Model is on the page, so a box opened then is placed on that canvas.
 */
import { api } from '../api/client';
import { navigateTo } from '../areas/navigation';
import type { Company } from '../canvas/types';
import { store } from '../store/store';
import { itemPath } from './paths';

/** How many short waits the canvas of the Model is given to appear. */
const CANVAS_WAITS = 50;

/** Opens the Model of `company`; a refusal is the usual toast. */
export async function openModelOf(company: Company | null): Promise<void> {
  const id = company?.sid;
  if (!id) return;
  try {
    const ontology = await api.getOntology(id);
    navigateTo(itemPath(ontology.item.workspaceId, id, 'model'));
  } catch (err) {
    store.refused(err);
    return;
  }
  for (let i = 0; i < CANVAS_WAITS && !store.renderer?.v.canvas.isConnected; i++) await new Promise((r) => setTimeout(r, 10));
}
