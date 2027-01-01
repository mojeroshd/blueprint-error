// STORYTELLING REGISTRY — shared spring and easing presets.
//
// One motion vocabulary for every storytelling component, built on the
// format's baked critically-damped spring (../../camera.mjs: omega 6,
// baked at 240 steps/s, so a frame is a table lookup — deterministic, no
// per-frame integration). Data geometry never overshoots: every preset
// here is monotone and lands exactly on 1.
import { backdropProgress, springProgress } from '../../camera.mjs';
import { FRAME } from './contract';

export type Ease = (u: number) => number;

const clamp01 = (u: number) => Math.min(1, Math.max(0, u));

export const EASE = Object.freeze({
  /** Constant rate. */
  linear: ((u: number) => clamp01(u)) as Ease,
  /** The format spring (ease-in, settles with ~zero end velocity):
   * highlight sweeps, band draw-ons, reveals. */
  spring: ((u: number) => springProgress(u)) as Ease,
  /** Backdrop drift: 50/50 spring + linear, keeps moving to the cut. */
  drift: ((u: number) => backdropProgress(u)) as Ease,
  /** Symmetric ease for cross-fades (smoothstep). */
  smooth: ((u: number) => { const c = clamp01(u); return c * c * (3 - 2 * c); }) as Ease,
});

/** Named durations in frames at FRAME.fps. */
export const SPRING = Object.freeze({
  /** A text-locked highlight sweeping across the quoted words. */
  sweep: Math.round(0.6 * FRAME.fps),
  /** A plate or line fading in. */
  reveal: Math.round(0.2 * FRAME.fps),
  /** A fade out at the element's end. */
  exit: Math.round(0.13 * FRAME.fps),
});

/** Progress 0..1 of an eased move that starts at `from` and runs for
 * `duration` frames, read at `frame`. */
export function progressAt(frame: number, from: number, duration: number, ease: Ease = EASE.spring): number {
  if (duration <= 0) return frame >= from ? 1 : 0;
  return ease((frame - from) / duration);
}
