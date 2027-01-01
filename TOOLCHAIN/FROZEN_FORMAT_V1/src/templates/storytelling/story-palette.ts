// STORYTELLING REGISTRY — the palette DossierCastGrid and
// PrimaryArtifactCard paint with (owner order 2027-01-01).
//
// Every colour is an existing WARM UNIFIED token from ../../theme.ts or an
// alpha of one (the `alpha` helper) — no new hue, no grade change. This
// is the ONE per-repository file of the two components: Blueprint Error's
// crimson is its status-ink negative STATUS_NEGATIVE (#C2412D); the
// components themselves are byte-identical across both channels.
import { CHARCOAL, FONT_CSS, GOLD, GRADE_FILTER, INK, MUTED, PLATE_BG, STATUS_NEGATIVE } from '../../theme';

/** `#rrggbb` (or `#rgb`) token -> `rgba(r,g,b,a)`. */
export function alpha(hex: string, a: number): string {
  const h = hex.replace('#', '');
  const full = h.length === 3 ? h.split('').map((c) => c + c).join('') : h;
  const n = parseInt(full, 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
}

/** The crimson status ink (negative polarity) of this channel. */
export const STORY_CRIMSON = STATUS_NEGATIVE;

/** Shared tokens, re-exported so both components import one place. */
export const STORY_TOKENS = Object.freeze({
  GOLD, INK, MUTED, CHARCOAL, PLATE_BG, GRADE_FILTER, CRIMSON: STORY_CRIMSON,
  SERIF_DISPLAY: String(FONT_CSS.playfair700.fontFamily),
  SERIF_TEXT: String(FONT_CSS.garamond400.fontFamily),
});
