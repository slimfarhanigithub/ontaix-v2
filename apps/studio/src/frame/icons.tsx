/** The line icons of the rail (20 px) and the panel (16 px), drawn in `currentColor`. */
import type { AreaId } from '../areas/routes';

const PATHS: Record<AreaId | 'page' | 'settings' | 'chevron' | 'organizations' | 'auditLog', string> = {
  // The two items of the operator's rail: a building, and a list.
  organizations: 'M4 17V4.5h8V17M12 8.5h4V17M2.5 17h15M6.5 7.5h3M6.5 10.5h3M6.5 13.5h3',
  auditLog: 'M7.5 5.5h9M7.5 10h9M7.5 14.5h9M4 5.5h.5M4 10h.5M4 14.5h.5',
  home: 'M3 9.5 10 4l7 5.5V16a1 1 0 0 1-1 1h-3.5v-4.5h-5V17H4a1 1 0 0 1-1-1z',
  inbox: 'M3 11.5 5.5 4h9l2.5 7.5V16H3zM3 11.5h4l1 2h4l1-2h4',
  workspaces: 'M3.5 3.5h5v5h-5zM11.5 3.5h5v5h-5zM3.5 11.5h5v5h-5zM11.5 11.5h5v5h-5z',
  catalog: 'M4 3.5h9.5a2 2 0 0 1 2 2V17H6a2 2 0 0 1-2-2zM4 15a2 2 0 0 1 2-2h9.5M7.5 7h5',
  apps: 'M3.5 3.5h13v13h-13zM3.5 7.5h13',
  monitor: 'M2.5 10.5h3l2-5 3 9 2-6 1.5 2h3.5',
  governance: 'M10 2.5 16 5v4.5c0 4-2.6 6.6-6 8-3.4-1.4-6-4-6-8V5zM7.5 10l1.8 1.8 3.4-3.6',
  admin: 'M10 7a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM10 2v2.5M10 15.5V18M2 10h2.5M15.5 10H18M4.3 4.3l1.8 1.8M13.9 13.9l1.8 1.8M4.3 15.7l1.8-1.8M13.9 6.1l1.8-1.8',
  page: 'M5 3.5h6.5L15 7v9.5H5zM11.5 3.5V7H15',
  settings: 'M4 6h12M4 10h12M4 14h12M7 4.5v3M13 8.5v3M9 12.5v3',
  chevron: 'M12.5 4.5 7 10l5.5 5.5',
};

export function Icon({ name, size }: { name: keyof typeof PATHS; size: 16 | 20 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth={1.5} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={PATHS[name]} />
    </svg>
  );
}
