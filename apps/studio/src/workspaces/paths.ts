/**
 * The addresses of the area Workspaces: a workspace, the creation of an ontology, and the sections
 * of an item. They are a published interface (UI contract, section 3.3).
 */

export const WORKSPACES_PATH = '/workspaces';

export const workspacePath = (workspaceId: string): string => `/workspaces/${workspaceId}`;

export const newOntologyPath = (workspaceId: string): string => `/workspaces/${workspaceId}/new/ontology`;

/** A section of an item: `model`, or the Import page of an ontology. */
export const itemPath = (workspaceId: string, itemId: string, section: 'model' | 'import'): string =>
  `/workspaces/${workspaceId}/items/${itemId}/${section}`;

/** The workspace and the item an address of the area names, as far as it names them. */
export function placeOf(path: string): { workspaceId: string | null; itemId: string | null; section: string | null } {
  const m = /^\/workspaces(?:\/([^/]+))?(?:\/items\/([^/]+)(?:\/([^/]+))?)?/.exec(path);
  return { workspaceId: m?.[1] ?? null, itemId: m?.[2] ?? null, section: m?.[3] ?? null };
}
