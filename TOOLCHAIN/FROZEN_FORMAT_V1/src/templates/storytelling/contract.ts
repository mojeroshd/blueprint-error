// STORYTELLING REGISTRY — the shared contract (owner order 2027-01-01).
//
// Every storytelling component renders against THIS contract: one frame
// (1920x1080 at 30 fps), one safe area (the format's existing 64 px
// title-safe constant, global.safe_margin_px_at_1080 in limits.json —
// the same value layout.mjs baseEnv enforces), and the channel's theme
// tokens re-exported from ../../theme.ts. Nothing here defines a colour:
// the WARM UNIFIED grade and the Blueprint Error navy/amber palette stay
// exactly as theme.ts has them. A derived token (HIGHLIGHT_FILL) is only
// an alpha of an existing token.
import { LIMITS } from '../../limits.mjs';
import {
  BP_AMBER, BP_INK, BP_MUTED, BP_NAVY, BP_RAISED, BP_SURFACE,
  CHARCOAL, FONT_CSS, GOLD, GRADE_FILTER, INK, LINE_HEIGHT, MUTED,
  PLATE_BG, PLATE_BG_FROSTED, STATUS_NEGATIVE, STATUS_POSITIVE,
} from '../../theme';

export const THEME = Object.freeze({
  GOLD, INK, MUTED, CHARCOAL, PLATE_BG, PLATE_BG_FROSTED, GRADE_FILTER,
  BP_NAVY, BP_SURFACE, BP_RAISED, BP_INK, BP_MUTED, BP_AMBER,
  STATUS_POSITIVE, STATUS_NEGATIVE,
});
export { FONT_CSS, LINE_HEIGHT };

/** The one frame every storytelling component is designed for. */
export const FRAME = Object.freeze({ width: 1920, height: 1080, fps: 30 });

const G = (LIMITS as any).global;
/** Title-safe margin in px at 1080 (the format's existing constant). */
export const TITLE_SAFE_PX_AT_1080: number = G.safe_margin_px_at_1080;

/** The title-safe rectangle for a frame, exactly as layout.mjs baseEnv
 * computes it (max of the fractional margin and the 64 px floor). */
export function titleSafe(width: number = FRAME.width, height: number = FRAME.height) {
  const s = height / 1080;
  const margin = TITLE_SAFE_PX_AT_1080 * s;
  const x = Math.max(width * G.safe_margin_x_frac, margin);
  const y = Math.max(height * G.safe_margin_top_frac, margin);
  const yb = Math.max(height * G.safe_margin_bottom_frac, margin);
  return { x, y, w: width - 2 * x, h: height - y - yb };
}

/** A marker-pen fill for text-locked highlights: BP_AMBER at 34 % alpha,
 * so INK text stays legible on it (a solid amber under ivory text would
 * not). An alpha of an existing token — no new hue. */
export const HIGHLIGHT_FILL = 'rgba(245,158,11,0.34)';

/** A character span of one line of text: [start, end). */
export type TextSpan = { start: number; end: number };

/** One line-level span produced by textLockSpans (text-lock.mjs). */
export type LineSpan = TextSpan & { line: number };

/** Frame window of an element, as layout.mjs records it. */
export type FrameWindow = { from: number; to: number };

/** The props every storytelling component receives. */
export type StoryElementProps = {
  /** Painted text, verbatim. */
  text: string;
  /** Frame window of the element (absolute within the shot). */
  frames: FrameWindow;
};

/** A text-locked highlight: the painted line plus the exact spans of
 * the quoted substring inside it. */
export type TextLockedHighlightProps = StoryElementProps & {
  spans: TextSpan[];
  /** The line's CSS box and type (from the layout element). */
  style: Record<string, unknown>;
  /** Text colour of the line. */
  color?: string;
  /** Highlight sweep progress 0..1 (the caller bakes it from the
   * shared spring preset, so every frame is a table lookup). */
  sweep: number;
};
