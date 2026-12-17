/**
 * The demo brain as a scene overlay of the canvas (`src/canvas/overlay.ts`): it draws its lobes in
 * place of the company and domain regions, moves the camera through its acts and fades out the
 * real cells it sets aside.
 */
import type { SceneState } from '../../src/canvas/state';
import type { Node } from '../../src/canvas/types';
import type { View } from '../../src/canvas/view';
import { BRAIN_MIN_ZOOM, brainStep, finishBrain, planBrain, stopBrain, type BrainDemo, type BrainDomain, type BrainHolder, type BrainOptions } from './brainDemo';
import { drawBrain, drawBrainTint } from './brainLayer';

export class BrainOverlay implements BrainHolder {
  readonly minZoom = BRAIN_MIN_ZOOM;

  constructor(readonly brain: BrainDemo) {}

  get ending(): number | null {
    return this.brain.ending;
  }

  dimOf(n: Node): number {
    return this.brain.aside.has(n) ? 1 - this.brain.veil : 1;
  }

  setsAside(n: Node): boolean {
    return this.brain.aside.has(n);
  }

  step(s: SceneState, v: View, t: number): void {
    brainStep(s, v, t);
  }

  draw(s: SceneState, v: View, t: number): void {
    drawBrainTint(s, v, t);
    drawBrain(s, v, t);
  }

  stop(s: SceneState, t: number): void {
    stopBrain(s, t);
  }

  finish(s: SceneState): void {
    finishBrain(s);
  }
}

/** Plans the brain around the company (`planBrain`) and sets it on the scene at `t`. */
export function startBrain(s: SceneState, domains: BrainDomain[], t: number, o: BrainOptions = {}): BrainDemo {
  const d = planBrain(s, domains, t, o);
  s.overlay = new BrainOverlay(d);
  return d;
}
