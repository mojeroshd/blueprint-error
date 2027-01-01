// FROZEN FORMAT v1 — channel visual constants (from the approved E5/E6
// samples: dark graphite, muted gold, warm ivory; one grade for everything).
export const GOLD = '#c9aa73';
export const INK = '#f2ece1';
export const MUTED = '#b8b0a0';
export const CHARCOAL = '#14161a';
export const PLATE_BG = 'rgba(12,13,16,0.88)';
// Frosted text-backing plate (format v1.7, pilot iteration -07; owner
// approved the treatment 2026-11-22): translucent warm-dark tint with
// the background blurred beneath it (PlateEl applies backdrop-filter),
// so the document/photo ghosts through instead of a solid black slab.
// Text-backing plates only (statement / caption / card / value);
// chart plates and the credit plate keep PLATE_BG / their own fill.
export const PLATE_BG_FROSTED = 'rgba(12,13,16,0.80)';
// Image-layer grade (format v1.8, pilot iteration -08; owner decision
// 2026-11-22 — the grade test's V3 WARM UNIFIED, picked unanimously by
// the owner, Duck, ChatGPT and Gemini): the grade itself is BAKED into
// the image assets at prep time by tools/bake_grade.py (per-class
// saturation retention + brown-black/cream split-tone endpoints +
// grain; the recipe lives in limits.json "grade"). This CSS filter is
// therefore NEUTRALIZED to the grade test's exact form — it must not
// add a second grade on top of the bake. The literal brightness(0.97)
// is load-bearing: PhotoBg dimming string-matches it out of this
// filter. Graphics, charts and typography never pass through this
// filter — image layer only.
export const GRADE_FILTER = 'contrast(1.02) brightness(0.97)';

export const FONT_CSS: Record<string, React.CSSProperties> = {
  playfair700: { fontFamily: 'Playfair Display', fontWeight: 700 },
  playfair900: { fontFamily: 'Playfair Display', fontWeight: 900 },
  garamond400: { fontFamily: 'EB Garamond', fontWeight: 400 },
  garamond400i: { fontFamily: 'EB Garamond', fontWeight: 400, fontStyle: 'italic' },
  garamond700: { fontFamily: 'EB Garamond', fontWeight: 700 },
  // CodeSpecTerminal's code rows and line numbers ONLY (owner order
  // 2027-01-01 07:36 EST): the bundled IBM Plex Mono 400 (SIL OFL 1.1),
  // loaded by templates/storytelling/font-loader.ts as a local FontFace
  // held by delayRender. Every editorial text stays Playfair / EB Garamond.
  plexmono400: { fontFamily: 'IBM Plex Mono', fontWeight: 400 },
};

export const LINE_HEIGHT: Record<string, number> = {
  playfair700: 1.333,
  playfair900: 1.333,
  garamond400: 1.305,
  garamond400i: 1.305,
  garamond700: 1.305,
  plexmono400: 1.3,
};

// Blueprint Error palette (channel identity reset 2026-12-23;
// TOOLCHAIN/SYSTEM/config/shared/BRAND_DIRECTION.json is the one
// home of these values): deep blueprint navy, crisp ivory, a single
// signal amber. Used by the end card, the diagram (fit: 'contain')
// matte and the DocPage surround.
export const BP_NAVY = '#0B192C';
export const BP_SURFACE = '#10243C';
export const BP_RAISED = '#18324F';
export const BP_INK = '#F8FAFC';
export const BP_MUTED = '#CBD5E1';
export const BP_AMBER = '#F59E0B';

// Status ink (broadcast standard, owner order 2026-12-31): the only two
// semantic colours a polarity mark may carry. Positive / verified =
// the channel GOLD (no new positive hue); negative (violation,
// omission, disqualification, missing document) = a warm signal red
// chosen to sit inside the WARM UNIFIED grade. Marks only — the image
// grade, the navy/amber palette and every existing element are
// unchanged.
export const STATUS_POSITIVE = GOLD;
export const STATUS_NEGATIVE = '#C2412D';
