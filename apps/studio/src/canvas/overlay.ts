/**
 * A scene overlay takes the canvas over for a while: it draws in place of the company and domain
 * regions, moves the camera itself, and may set real cells aside. It is drawn only: nothing it
 * shows is part of the model, and when it leaves the real cells stand where they stood. The
 * renderer, the physics and the hit tests consult `SceneState.overlay`; the Studio itself sets
 * none.
 */
import type { SceneState } from './state';
import type { Node } from './types';
import type { View } from './view';

export interface SceneOverlay {
  /** When it was told to stop, in clock seconds; null while it shows. */
  readonly ending: number | null;
  /** How far the wheel and a pinch zoom out while it is on the scene. */
  readonly minZoom: number;
  /** Alpha factor of a real cell: 1 for a cell it leaves alone. */
  dimOf(n: Node): number;
  /** True for a real cell it set aside: no drop target while it shows. */
  setsAside(n: Node): boolean;
  /** One frame at `t`: it may move the camera, and takes itself off the scene once gone. */
  step(s: SceneState, v: View, t: number): void;
  /** Draws in place of the company and domain regions. */
  draw(s: SceneState, v: View, t: number): void;
  /** Starts to leave at `t`; the real cells head back where they stood. */
  stop(s: SceneState, t: number): void;
  /** Leaves the scene at once. */
  finish(s: SceneState): void;
}

/** True while an overlay is on the scene and not leaving. */
export const overlayShowing = (s: SceneState): boolean => !!s.overlay && s.overlay.ending === null;
