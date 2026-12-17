/**
 * Moves to another address of the Studio from code that is not a component: a row action that
 * shows a concept on the canvas, a dialog that ends on another page. The router registers its
 * own navigation when it mounts; until then the address changes in the browser's history only.
 */
type Navigate = (to: string) => void;

let navigateImpl: Navigate = (to) => history.pushState(null, '', to);

/** Called by the router: `fn` moves the router to an address. */
export function registerNavigate(fn: Navigate): void {
  navigateImpl = fn;
}

export function navigateTo(to: string): void {
  navigateImpl(to);
}

/** The address of the v1 Studio, which holds the canvas until the model page replaces it. */
export const CANVAS_PATH = '/';
