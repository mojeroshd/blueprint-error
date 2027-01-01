// STORYTELLING REGISTRY — shared spring and easing presets.
//
// One motion vocabulary for every storytelling component, built on the
// format's baked critically-damped spring (../../camera.mjs: omega 6,
// baked at 240 steps/s, so a frame is a table lookup — deterministic, no
// per-frame integration). Data geometry never overshoots: every preset
// here is monotone and lands exactly on 1.
//
// Guardrail presets (owner order 2027-01-01 07:36 EST, PR
// storytelling-guardrails): SETTLE / GLIDE / EXIT / PRESS are Remotion
// `Easing` curves only (no CSS transition, no timer — tools/
// lint-remotion.mjs), STAGGER caps how far and how many elements are
// staggered, dwell(words) is the reading time a block of words needs.
// All five storytelling templates take their easing from here.
import { Easing } from 'remotion';
import { backdropProgress, springProgress } from '../../camera.mjs';
import { FRAME } from './contract';
import { STORY_STAGGER_MAX, storyStagger } from './story-geometry.mjs';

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
  /** Ease-out that lands softly: an element arriving and settling
   * (cubic-bezier(0.33, 0, 0.2, 1), the artifact card's drift-in). */
  SETTLE: Easing.bezier(0.33, 0, 0.2, 1) as Ease,
  /** Symmetric in-out for a move between two states: edge draws,
   * map routes, marker sweeps (cubic-bezier(0.65, 0, 0.35, 1), the
   * owner files' curve — STORY_EASE in story-geometry.mjs). */
  GLIDE: Easing.bezier(0.65, 0, 0.35, 1) as Ease,
  /** Ease-in for leaving: accelerates away, no bounce
   * (cubic-bezier(0.55, 0, 1, 0.45)). */
  EXIT: Easing.bezier(0.55, 0, 1, 0.45) as Ease,
  /** A short decisive press for emphasis (marker ink, a spotlight
   * raise): fast start, firm stop (cubic-bezier(0.2, 0, 0, 1)). */
  PRESS: Easing.bezier(0.2, 0, 0, 1) as Ease,
});

/** Stagger vocabulary: `step` frames between consecutive movers by
 * default, the whole spread capped at `max` frames (element i starts
 * min(i * step, max) late — storyStagger), and at most `maxMovers`
 * elements in one staggered group on screen at once (a recipe rule,
 * docs/storytelling-recipes.md; tools/stress-matrix.test.ts asserts the
 * cap constant). */
export const STAGGER = Object.freeze({ step: 4, max: STORY_STAGGER_MAX, maxMovers: 3 });

/** Start offset (frames) of the i-th staggered element. */
export function stagger(i: number, step: number = STAGGER.step): number {
  return storyStagger(i, step);
}

/** Reading dwell in frames for `words` words: 0.5 s to find the block
 * plus 3.3 words/s (~200 wpm, a comfortable on-screen reading pace),
 * never under 18 frames (0.6 s). Used by the VO cue resolver
 * (./schemas/vo-cues.ts) to warn when a beat moves on before its words
 * can be read. */
export function dwell(words: number, fps: number = FRAME.fps): number {
  const n = Math.max(0, Math.floor(words));
  return Math.max(18, Math.ceil(fps * (0.5 + n / 3.3)));
}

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
