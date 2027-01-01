// STORYTELLING REGISTRY — the palette the storytelling shot templates
// paint with: DossierCastGrid and PrimaryArtifactCard, then
// FlowNetworkDiagram, MapLocationZoom and CodeSpecTerminal (owner orders
// 2027-01-01).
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

/** A named tone of the owner files -> a WARM UNIFIED token (Flow / Map /
 * Code themes). The owner files' teal has no WARM UNIFIED hue: it paints
 * MUTED, the palette's cool-neutral secondary; neutral is an INK alpha. */
export function storyTone(tone: string | null | undefined, fallback: string): string {
  if (tone === 'gold') return GOLD;
  if (tone === 'crimson') return STORY_CRIMSON;
  if (tone === 'teal') return MUTED;
  if (tone === 'neutral') return alpha(INK, 0.55);
  return fallback;
}
