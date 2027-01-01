// FROZEN FORMAT v1 — deterministic layout engine.
//
// This module is the ONLY place where element geometry is decided. The
// Remotion templates (templates.tsx) render exactly what layoutShot()
// returns, and tools/build_manifest.mjs runs the same functions to produce
// the render-log manifest. If the two ever disagree, the manifest check
// fails — by construction they cannot, because there is one code path.
//
// Hard limits live in limits.json (mirrored in limits.mjs). A prop that
// violates a limit THROWS here: the render fails, nothing silently
// overflows, clips or overlaps.

import { LIMITS } from './limits.mjs';
import { FONT_METRICS } from './font-metrics.mjs';
import { CH, MARKER_GEOMETRY, arcPath, cubicPoints, markerReach, monthIndex } from './chart.mjs';
import {
  countDecimals, formatCountValue, formatDeclaredCount, parseDeclaredText,
  valueTextConsistent, anchoredCountValue,
} from './format.mjs';
import { createAnimatedLineChartBuilder } from './animated-line-chart.mjs';
import { createHeroObjectBuilder } from './hero-object.mjs';
import { defaultCamera } from './camera.mjs';
import { textLockSpans } from './templates/storytelling/text-lock.mjs';
import { STORY_FPS, STORY_MIN_HOLD_FRAMES, STORY_STAGGER_MAX, createStoryGeometry, effectiveCues, flowEdgeStartsError, flowTimeline, mapArriveFramesError, mapTimeline } from './templates/storytelling/story-geometry.mjs';
import {
  ICONS, ICON_NAMES, STATUS_MARKS, PARALLAX_GAIN, boxesOverlap, cameraPathAt, hasEventProps, insideSafe,
  mapRawBox, parallaxKeys, parallaxLayer, resolveBeat, unionBox as unionBoxes,
  verifyCompareDelta,
} from './events.mjs';

// Re-exported so existing consumers (tools/v23_negative_tests.py)
// keep importing the formatter from the layout module; the ONE
// authoritative definition lives in ./format.mjs (post-E8 fix
// build, shora synthesis decision 4).
export { countDecimals, formatCountValue, formatDeclaredCount } from './format.mjs';

export class LimitError extends Error {}

const G = LIMITS.global;

export function measureText(text, fontKey, fontSize, letterSpacing = 0) {
  const m = FONT_METRICS[fontKey];
  if (!m) throw new LimitError(`unknown font key ${fontKey}`);
  let w = 0;
  for (const ch of text) {
    const cw = m.widths[ch];
    if (cw === undefined) throw new LimitError(`unmeasured char ${JSON.stringify(ch)} in ${fontKey}`);
    w += (cw / 1000) * fontSize;
  }
  if (text.length > 1) w += letterSpacing * (text.length - 1);
  return w * G.width_safety_factor;
}

// Phrase glue (Blueprint Error E1 render, 2026-12-24): a number and
// the unit or clock suffix that follows it are one reading unit — the
// E1 caption broke as "AT 9:47 A" / "M". wrapText never breaks
// between a token ending in a digit and a unit/suffix token, so a
// time, voltage or temperature always lands on one line.
const UNIT_GLUE_RE = /^(?:a\.?m\.?|p\.?m\.?|v|kv|mv|ma|°c|°f|c|f|psi|psig|bar|ft|m|km|mi|nm|in|cm|mm|kg|lb|lbs|%|hz|khz|s|sec|min|h|hrs?|days?|hours?|minutes?|seconds?|volts?|feet|meters?|percent)[.,;:!?)]*$/i;
export function glueTokens(words) {
  const out = [];
  for (const w of words) {
    const prev = out.length ? out[out.length - 1] : null;
    if (prev && /\d$/.test(prev) && UNIT_GLUE_RE.test(w)) out[out.length - 1] = `${prev} ${w}`;
    else out.push(w);
  }
  return out;
}

// Ink overhang allowance: a text box sized to the advance-width sum
// clips (a) an italic face's last glyph, which leans past its own
// advance (E1: "Deepwater Horizo"), and (b) CSS letter-spacing,
// which the browser also applies AFTER the last glyph. The box and
// its plate carry this allowance so the ink is never cut.
export function inkOverhang(fontKey, fontSize, letterSpacing = 0) {
  const italic = /i$/.test(fontKey) ? 0.22 * fontSize : 0;
  return italic + Math.max(0, letterSpacing);
}

export function wrapText(text, fontKey, fontSize, maxWidth, letterSpacing = 0) {
  const words = glueTokens(text.split(/\s+/).filter(Boolean));
  const lines = [];
  let line = '';
  for (const word of words) {
    const trial = line ? `${line} ${word}` : word;
    if (measureText(trial, fontKey, fontSize, letterSpacing) <= maxWidth || !line) {
      line = trial;
    } else {
      lines.push(line);
      line = word;
    }
  }
  if (line) lines.push(line);
  // A single word wider than maxWidth can never fit.
  for (const l of lines) {
    if (measureText(l, fontKey, fontSize, letterSpacing) > maxWidth) return null;
  }
  // Rebalance (pilot iteration -03): a multi-line wrap may not strand a
  // single word on the last line when a word can be pulled down from
  // the line above — orphan lines read as broken typography, and in
  // word-by-word reveal a stranded word sits alone on screen.
  while (lines.length > 1) {
    const lastWords = glueTokens(lines[lines.length - 1].split(/\s+/).filter(Boolean));
    if (lastWords.length !== 1) break;
    const prevWords = glueTokens(lines[lines.length - 2].split(/\s+/).filter(Boolean));
    if (prevWords.length < 2) break;
    const moved = prevWords[prevWords.length - 1];
    const trialLast = `${moved} ${lines[lines.length - 1]}`;
    if (measureText(trialLast, fontKey, fontSize, letterSpacing) > maxWidth) break;
    lines[lines.length - 2] = prevWords.slice(0, -1).join(' ');
    lines[lines.length - 1] = trialLast;
  }
  return lines;
}

// Shrink from startSize to minSize until the text wraps within maxLines.
// Throws LimitError when it cannot fit — a hard-limit failure, by design.
/* NumberCard count formatting lives in ./format.mjs — the ONE
 * authoritative formatter shared by this layout engine and the
 * renderer (templates.tsx), imported and re-exported above
 * (post-E8 fix build, 2026-11-24; shora synthesis decision 4).
 * The v2.3 history it carries: on v2.2 the renderer formatted a
 * count with Math.round + toLocaleString and layout's anchored
 * check did the same, so a card declaring "$64.5M" HELD "$65M"
 * (E8_09, caught by the E8 cold reviews) and an anchored decimal
 * card could not be laid out at all. The rule: a count's decimals
 * are the decimals DECLARED in props.value.text, and the held
 * final string must reproduce the declared text exactly —
 * layout fails closed when it cannot (see the NumberCard case). */

export function fitText(text, { fontKey, startSize, minSize, maxWidth, maxLines, letterSpacing = 0 }) {
  const lh = FONT_METRICS[fontKey].line_height;
  for (let size = startSize; size >= minSize; size -= 1) {
    const lines = wrapText(text, fontKey, size, maxWidth, letterSpacing);
    if (lines && lines.length <= maxLines) {
      const width = Math.max(...lines.map((l) => measureText(l, fontKey, size, letterSpacing)));
      return { size, lines, width, height: lines.length * size * lh, lineHeight: size * lh };
    }
  }
  throw new LimitError(
    `text does not fit: ${JSON.stringify(text.slice(0, 40))}… font=${fontKey} maxWidth=${Math.round(maxWidth)} maxLines=${maxLines} minSize=${minSize}`,
  );
}

export function wordCount(text) {
  // THE shared D6 word definition (v2.7; harvest-5 F3/F28, harvest-6
  // RT-10/RT-12): identical to validate_shotlist.words() and
  // window_gates.word_count. U+FEFF is a separator; a token with no
  // letter or digit is punctuation, not a word; slash-joined
  // compounds price as their readable parts; each part prices by
  // length — ceil(chars / 12) units, minimum 1 — so long tokens are
  // not "one word" of reading time.
  let total = 0;
  for (const tok of text.replace(/\ufeff/g, " ").split(/\s+/)) {
    for (const part of tok.split("/")) {
      if (/[\p{L}\p{N}]/u.test(part)) {
        total += Math.max(1, Math.ceil(part.length / 12));
      }
    }
  }
  return total;
}

// Backdrop camera (pilot iteration -05): the baked-spring move a photo
// element travels, recorded ON the element so the manifest describes
// the motion the render performs. Default = the seed drift (shot_id
// char-sum parity). LIBRARY v1.9 (E6 full-render gate catch): the
// historical default (1.05<->1.12, travel 0.07) sat BELOW the -05
// photo-motion floor (travel >= 0.10, path >= 0.14) the checker
// enforces — every default-camera shot failed the library's own
// gate at full-episode scope (35 shots in E6; the sampled shots all
// carried overrides, so the contradiction stayed hidden through
// -08). The default now travels 0.16 (path 0.184). props.camera
// overrides it in data: {scaleFrom, scaleTo, txFrom, txTo} with tx
// in % of frame width.
export function cameraFor(shot) {
  const c = shot.props && shot.props.camera;
  if (c) {
    for (const k of ['scaleFrom', 'scaleTo']) {
      if (!(typeof c[k] === 'number' && c[k] >= 1.0 && c[k] <= 1.4)) {
        throw new LimitError(`${shot.shot_id}: camera.${k} must be within [1.0, 1.4]`);
      }
    }
    const txF = c.txFrom ?? 0;
    const txT = c.txTo ?? 0;
    // ty (round 3): vertical pan, % of frame height. A push
    // that would clip a forehead at the top edge pans down
    // as it closes in instead of shrinking the move below
    // the photo-motion floor (E21_23 Simon).
    const tyF = c.tyFrom ?? 0;
    const tyT = c.tyTo ?? 0;
    if (!(Math.abs(txF) <= 10 && Math.abs(txT) <= 10)) {
      throw new LimitError(`${shot.shot_id}: camera tx must stay within +/-10% of frame width`);
    }
    if (!(Math.abs(tyF) <= 10 && Math.abs(tyT) <= 10)) {
      throw new LimitError(`${shot.shot_id}: camera ty must stay within +/-10% of frame height`);
    }
    return { scaleFrom: c.scaleFrom, scaleTo: c.scaleTo, txFrom: txF, txTo: txT, tyFrom: tyF, tyTo: tyT };
  }
  // Default move (2026-12-24): the eight-move cinematic rotation in
  // camera.mjs (pans left/right/up/down, push-in/pull-out with drift,
  // diagonal zoom+pan), edge-safe by construction.
  return defaultCamera(shot.shot_id);
}

export function cameraPath(cam) {
  return Math.abs(cam.scaleTo - cam.scaleFrom) + Math.abs(cam.txTo - cam.txFrom) / 100
    + Math.abs((cam.tyTo ?? 0) - (cam.tyFrom ?? 0)) / 100;
}

// Focal point (root-fix build, 2026-11-23; lesson L382 item 10):
// props.focal {x, y} in [0, 1] image coordinates names the point of
// the backing photo that must stay in frame — the renderer's
// PhotoBg feeds it to object-position, and the element record
// carries it so the appearance audit can verify the crop geometry
// analytically. Before this, PhotoBg was a centre-locked cover
// crop with no data-level control: a portrait whose face sits
// outside the centre band was cropped out at every zoom (the E1
// Fisher shot, B3_C7 — five period portraits surveyed, every one
// unusable, resolved only by swapping the asset).
// Photo framing (Blueprint Error E1 render, 2026-12-24): props.fit
// 'cover' (default — the historical full-bleed crop) or 'contain' —
// a wide or narrow technical diagram is shown WHOLE on a blueprint
// navy matte inside a framed sheet, never cover-cropped at the left/
// right edges (E1: "RTABLE ELECTRONICS…", "CSB Sponsore…") and never
// with raw white page bars touching the frame. Recorded on the photo
// element so the manifest names the framing the render paints.
export function fitFor(shot) {
  const f = shot.props && shot.props.fit;
  if (f === undefined || f === null || f === 'cover') return null;
  if (f !== 'contain') throw new LimitError(`${shot.shot_id}: props.fit must be 'cover' or 'contain'`);
  return 'contain';
}

export function focalFor(shot) {
  const f = shot.props && shot.props.focal;
  if (f === undefined || f === null) return null;
  if (typeof f !== 'object'
      || !(typeof f.x === 'number' && f.x >= 0 && f.x <= 1)
      || !(typeof f.y === 'number' && f.y >= 0 && f.y <= 1)) {
    throw new LimitError(`${shot.shot_id}: props.focal must be {x, y} with both in [0, 1]`);
  }
  return { x: f.x, y: f.y };
}

// QuoteCard backdrop bank (root-fix build, 2026-11-23): a QuoteCard
// with no asset of its own no longer sits on the flat matte — it
// takes a standard backdrop from the owner's banked set (the
// lower-ray family, coordinator's design choice; the files ship
// with the library in assets/quote-backdrops/ and sync_library.py
// copies them into the host project's public/img). The pick is
// deterministic (shot-id seed, the cameraFor convention) and is
// recorded on the element, so the manifest and the render agree.
export const QUOTE_BACKDROPS = [
  'quote-bg-04-low-thinline.jpg',
  'quote-bg-05-low-softglow.jpg',
  'quote-bg-06-low-dust.jpg',
];

export function quoteBackdropFor(shot) {
  const seed = [...shot.shot_id].reduce((a, ch) => a + ch.charCodeAt(0), 0);
  return QUOTE_BACKDROPS[seed % QUOTE_BACKDROPS.length];
}

// Every text prop carries {text, reveal:[startS,endS], out:outS} in
// shot-local seconds. The hold rule (STAGE_RULES D6) is enforced here.
function textWindow(shot, prop, label) {
  if (!prop || typeof prop.text !== 'string' || !prop.text.trim()) {
    throw new LimitError(`${shot.shot_id}: ${label} missing text`);
  }
  const [rs, re] = prop.reveal ?? [];
  const out = prop.out;
  if (!(rs >= 0 && re > rs && out > re && out <= shot.duration_s + 1e-6)) {
    throw new LimitError(`${shot.shot_id}: ${label} bad window reveal=${prop.reveal} out=${out} dur=${shot.duration_s}`);
  }
  const need = Math.max(G.min_hold_s, wordCount(prop.text) / G.hold_words_per_second);
  if (out - re < need - 1e-6) {
    throw new LimitError(`${shot.shot_id}: ${label} hold ${round2(out - re)}s < required ${round2(need)}s (D6)`);
  }
  return { rs, re, out };
}

const round2 = (x) => Math.round(x * 100) / 100;

// The derived band (v2.11, Class I): props.passage names
// the passage (line indices into the asset's whole-page
// measured inventory); props.band_derived is the record
// tools/measure_text_block.py derived from that page's ink
// (full-image fractions). Returns {rect, lines} in VIEW
// coordinates (through the shot's crop), or null when the
// shot names no passage. A banded shot whose record is
// missing or malformed fails the build — the band is
// derived by the tool and verified by the validator's
// re-derivation, never authored, so layout consumes the
// record or refuses.
function derivedBandRects(shot, crop) {
  const p = shot.props;
  if (p.passage === undefined || p.passage === null) return null;
  const rec = p.band_derived;
  if (!rec || !Array.isArray(rec.lines) || rec.lines.length === 0
      || !Array.isArray(rec.rect) || rec.rect.length !== 4) {
    throw new LimitError(`${shot.shot_id}: banded DocPage (props.passage) carries no usable props.band_derived record — the band is derived by tools/measure_text_block.py --passage from the page's measured ink, never authored (v2.11, Class I)`);
  }
  const toView = (r) => {
    if (!Array.isArray(r) || r.length !== 4
        || !r.every((v) => typeof v === 'number' && Number.isFinite(v))) {
      throw new LimitError(`${shot.shot_id}: props.band_derived carries a malformed rect — the record is produced by tools/measure_text_block.py, not written by hand (v2.11, Class I)`);
    }
    const [x0, y0, x1, y1] = r;
    if (!crop) return { x0, y0, x1, y1 };
    return {
      x0: (x0 - crop.x0) / (crop.x1 - crop.x0),
      y0: (y0 - crop.y0) / (crop.y1 - crop.y0),
      x1: (x1 - crop.x0) / (crop.x1 - crop.x0),
      y1: (y1 - crop.y0) / (crop.y1 - crop.y0),
    };
  };
  const rect = toView(rec.rect);
  const lines = rec.lines.map(toView);
  for (const r of [rect, ...lines]) {
    for (const k of ['x0', 'y0', 'x1', 'y1']) {
      if (!(r[k] >= -1e-9 && r[k] <= 1 + 1e-9)) {
        throw new LimitError(`${shot.shot_id}: derived band ${k}=${round2(r[k])} falls outside the presented view — the passage lies outside the shot's crop; re-crop the excerpt or name the passage the view presents (v2.11, Class I)`);
      }
    }
    if (!(r.x1 > r.x0 && r.y1 > r.y0)) {
      throw new LimitError(`${shot.shot_id}: degenerate derived band rect (v2.11, Class I)`);
    }
  }
  return { rect, lines };
}

function frames(fps, rs, out) {
  return { from: Math.round(rs * fps), to: Math.round(out * fps) };
}

function baseEnv(env) {
  const { width: W, height: H } = env;
  const s = H / 1080; // design scale: limits are stated at 1080p
  // Safe margin (owner 2026-12-14): every painted text element
  // sits >= safe_margin_px_at_1080 (64px) from every frame edge
  // at 1080p; the fractions mirror that one value for the
  // Python consumers, the px value governs here.
  const margin = G.safe_margin_px_at_1080 * s;
  const safe = {
    x: Math.max(W * G.safe_margin_x_frac, margin),
    y: Math.max(H * G.safe_margin_top_frac, margin),
    w: W - 2 * Math.max(W * G.safe_margin_x_frac, margin),
    h: H - Math.max(H * G.safe_margin_top_frac, margin)
      - Math.max(H * G.safe_margin_bottom_frac, margin),
  };
  safe.right = safe.x + safe.w;
  safe.bottom = safe.y + safe.h;
  return { W, H, s, safe };
}

// The credit sits bottom-LEFT on its own plate (owner style ruling,
// pilot iteration -02: the earlier channel style — bottom-left with a
// gold rule — beat the pilot's bottom-right strip). Pilot iteration
// -03 (owner ruling on the -02 samples): the gold rule is a VERTICAL
// bar at the LEFT edge of the credit text, inside the plate — not the
// horizontal line above the text that -02 shipped. The rule geometry
// is part of the credit element's box so the manifest and the render
// describe the same pixels.
// The chart templates share one scaffold (see the validator).
// AnimatedLineChart joined additively under the v2.12 template
// expansion (2026-12-02): a new name, its own contract, its own
// builder module — no existing template's code changed.
const CHART_TEMPLATES = new Set(['MoneyFlow', 'BarChart', 'LineChart', 'DualLineChart', 'WaterfallChart', 'SlopeChart', 'AreaCompare', 'ShareDonut', 'TimeBreakdown', 'UnitGrid', 'TimelineChart', 'AnimatedLineChart', 'MoneyFlow2', 'DualLineChart2', 'TimelineChart2', 'ShareDonut2', 'UnitGrid2', 'SlopeChart2', 'TimeBreakdown2', 'WaterfallChart2', 'HeroObject']);

// Lab template-fix successors (fix-design v2, Stage 2): a
// successor name resolves its limits from its ORIGINAL's
// limits entry — limits.json itself is not edited mid-
// programme (A15: promotion to real entries happens at the
// E14 episode boundary, together with the mechanism
// constants). One entry is added here per successor landing,
// in the same commit that admits the name.
export const SUCCESSOR_BASE = { MoneyFlow2: 'MoneyFlow', DualLineChart2: 'DualLineChart', TimelineChart2: 'TimelineChart', ShareDonut2: 'ShareDonut', UnitGrid2: 'UnitGrid', SlopeChart2: 'SlopeChart', TimeBreakdown2: 'TimeBreakdown', WaterfallChart2: 'WaterfallChart', NumberCard2: 'NumberCard' };

function templateLimits(template) {
  return LIMITS.templates[template]
    ?? (SUCCESSOR_BASE[template] ? LIMITS.templates[SUCCESSOR_BASE[template]] : undefined);
}

function creditElement(shot, ctx, elements) {
  // Format v2.0 (flaw F6a): a chart's credit names its DATA SOURCE
  // and renders from props.source — a chart shot's free-text
  // `credit` field is not read at all (the validator rejects it).
  // Before v2.0 the chart scaffold fell back to the pool entry's
  // licence string, so generated chart plates carried the credit
  // "generated in-house", which names no source at all.
  let creditText = shot.credit;
  if (CHART_TEMPLATES.has(shot.template)) {
    creditText = shot.props && shot.props.source;
    if (!creditText) {
      throw new LimitError(`${shot.shot_id}: chart credit renders from props.source (the data source) — declare it`);
    }
  }
  if (!creditText) return null;
  const { W, H, s, safe } = ctx;
  const size = LIMITS.global.credit_font_px_at_1080 * s;
  const padX = 18 * s;
  const padY = 9 * s;
  const barW = 3 * s;
  const barGap = 12 * s;
  const textH = size * FONT_METRICS.garamond400.line_height;
  const textW = measureText(creditText, 'garamond400', size, 0.6 * s);
  const w = padX + barW + barGap + textW + padX;
  const h = textH + 2 * padY;
  const el = {
    id: `${shot.shot_id}:credit`,
    shot_id: shot.shot_id,
    kind: 'credit',
    text: creditText,
    fontKey: 'garamond400',
    fontSize: round2(size),
    // The credit's letterSpacing, at THIS render's scale: the
    // renderer must space the glyphs by exactly the amount this
    // measure priced in (0.6 px at 1080 scale). Recorded on the
    // element (library fix, 2026-11-23) — CreditEl used to render a
    // hardcoded unscaled 0.6 px, so at 960x540 the rendered credit
    // ran ~11 px wider than its plate and the last letter fell off
    // the plate's right edge (owner-found on E7_47).
    letterSpacing: round2(0.6 * s),
    plate: true,
    rule: { w: round2(barW), h: round2(textH), gap: round2(barGap), padX: round2(padX), padY: round2(padY), side: 'left' },
    bbox: { x: round2(safe.x), y: round2(H - H * G.credit_bottom_frac - h), w: round2(w), h: round2(h) },
    frames: frames(ctx.fps, 0.15, shot.duration_s - 0.1),
  };
  elements.push(el);
  return el;
}

// A bottom-centre caption plate (PhotoFull / DocPage). When a credit chip
// exists, the caption width is capped so the two can never touch; when a
// long credit leaves no room beside it, the caption stacks ABOVE the
// credit strip instead (still inside the safe area, never overlapping).
function captionPlate(shot, ctx, elements, prop, label, lim) {
  const { W, H, s } = ctx;
  const credit = elements.find((e) => e.kind === 'credit');
  const win = textWindow(shot, prop, label);
  const fitArgs = (maxWidth) => ({
    fontKey: 'garamond700',
    startSize: lim.caption_font_px_at_1080 * s,
    minSize: lim.caption_min_font_px_at_1080 * s,
    maxWidth: maxWidth - 0.1 * lim.caption_font_px_at_1080 * s,
    maxLines: 1,
    letterSpacing: 0.1 * lim.caption_font_px_at_1080 * s,
  });
  let maxW = ctx.safe.w * 0.8;
  let stacked = false;
  if (credit) {
    // credit is bottom-left: the centred caption's left edge must clear
    // the credit's right edge by 16px@scale
    const allowedLeft = credit.bbox.x + credit.bbox.w + 16 * s;
    maxW = Math.min(maxW, 2 * (W / 2 - allowedLeft));
  }
  let fit = null;
  try {
    fit = fitText(prop.text, fitArgs(maxW));
  } catch {
    fit = null;
  }
  if (!fit) {
    if (!credit) throw new LimitError(`${shot.shot_id}: caption does not fit the safe width`);
    stacked = true;
    fit = fitText(prop.text, fitArgs(ctx.safe.w * 0.8)); // throws if it truly cannot fit
  }
  // Plate padding tightened in format v1.7 (pilot iteration -07,
  // owner-approved plate treatment): the plate hugs the text lines.
  const padX = 16 * s;
  const padY = 9 * s;
  // Ink allowance (E1 "AT 9:47 A" clip): the browser adds the
  // tracking after the last glyph too, so the text box is widened by
  // the rendered letter-spacing and the plate grows with it.
  const textW = fit.width + inkOverhang('garamond700', fit.size, 0.1 * fit.size);
  const plateW = textW + 2 * padX;
  const plateH = fit.height + 2 * padY;
  const plateX = (W - plateW) / 2;
  const plateY = stacked
    ? credit.bbox.y - 10 * s - plateH
    : H - H * G.safe_margin_bottom_frac - plateH;
  const plate = {
    id: `${shot.shot_id}:${label}-plate`, shot_id: shot.shot_id, kind: 'plate', plate: true,
    frosted: true,
    bbox: { x: round2(plateX), y: round2(plateY), w: round2(plateW), h: round2(plateH) },
    frames: frames(ctx.fps, Math.max(0, win.rs - 0.15), win.out),
  };
  const text = {
    id: `${shot.shot_id}:${label}`, shot_id: shot.shot_id, kind: 'text', role: label,
    text: prop.text, fontKey: 'garamond700', fontSize: round2(fit.size), plate: true,
    lines: fit.lines,
    bbox: { x: round2(plateX + padX), y: round2(plateY + padY), w: round2(textW), h: round2(fit.height) },
    frames: frames(ctx.fps, win.rs, win.out),
  };
  elements.push(plate, text);
  return text;
}

function requireAsset(shot, templates) {
  if (!shot.asset || !shot.asset.file) throw new LimitError(`${shot.shot_id}: ${templates} requires an asset`);
}

/* ================= chart templates (format v1.4) =================
 * Ported from the vendored Remocn registry (see src/chart.mjs). Every
 * chart template shares one scaffold: a real photo backing (dimmed in
 * the renderer), one near-opaque chart plate inside the safe area, an
 * optional D6 title, and ONE chart element whose geometry payload is
 * computed HERE — the renderer draws exactly the payload, so the
 * manifest and the render cannot disagree. Chart-internal labels ride
 * on the chart element (the KineticStatement wordTimes precedent:
 * data ink, not focal text elements); the only separate text elements
 * are the title, an optional caption, and the credit, so the
 * complexity budgets hold unchanged.
 */

function reqNum(shot, v, label) {
  if (!(typeof v === 'number' && Number.isFinite(v))) {
    throw new LimitError(`${shot.shot_id}: ${label} must be a finite number`);
  }
  return v;
}

function reqStr(shot, v, max, label) {
  if (typeof v !== 'string' || !v.trim()) throw new LimitError(`${shot.shot_id}: ${label} missing text`);
  if (v.length > max) throw new LimitError(`${shot.shot_id}: ${label} over ${max} chars`);
  return v;
}

// value ↔ valueText binding (R5-#18; post-E8 fix build, shora
// synthesis decision 4): wherever a chart datum declares BOTH a
// numeric value and a valueText, the shared formatter
// (src/format.mjs) must be able to reproduce the text from the
// value — otherwise the string the renderer draws is not the
// string the geometry was measured from, and the chart can say
// a number its own data does not hold. Fail closed.
function assertValueText(shot, value, valueText, label) {
  if (!valueTextConsistent(value, valueText)) {
    throw new LimitError(`${shot.shot_id}: ${label} valueText ${JSON.stringify(valueText)} does not render its value ${value} — the shared formatter (src/format.mjs) cannot reproduce the declared text from the value (value↔valueText binding)`);
  }
}

// A chart's draw window, held to the same discipline as a text window:
// the completed chart must rest fully drawn (static-first) and the
// chart must live at least the D6 floor before it leaves.
function chartWindow(shot, chart, label) {
  if (!chart) throw new LimitError(`${shot.shot_id}: ${shot.template} requires ${label}`);
  const [rs, re] = chart.reveal ?? [];
  const out = chart.out;
  if (!(rs >= 0 && re > rs && out > re && out <= shot.duration_s + 1e-6)) {
    throw new LimitError(`${shot.shot_id}: chart bad window reveal=${chart.reveal} out=${out} dur=${shot.duration_s}`);
  }
  if (out - rs < G.min_hold_s - 1e-6) {
    throw new LimitError(`${shot.shot_id}: chart lives ${round2(out - rs)}s < ${G.min_hold_s}s floor`);
  }
  // AnimatedLineChart carries its own stricter final-state
  // hold (min_final_hold_s, animated-line-chart.mjs); the
  // generic settled floor must not preempt its message.
  if (shot.template !== 'AnimatedLineChart' && shot.template !== 'HeroObject'
      && out - re < G.settled_hold_min_s - 1e-6) {
    throw new LimitError(`${shot.shot_id}: completed chart rests ${round2(out - re)}s < ${G.settled_hold_min_s}s settled hold`);
  }
  return { rs, re, out };
}

// ----------------------------------------------------------------
// Lab template-fix programme (fix-design v2, adopted 2026-12-03;
// owner C35 freeze exception for Route A recorded in
// docs/DECISIONS.md 2026-12-03) — the cue/anchor mechanism's
// layout half. The disease (v2 §0.2): paint stagger is
// index-derived and not bound to cues, and labels ride one
// global fade. A payload element that carries a mechanism
// binding (cue + anchor + anchor_onset_s + reveal, resolved by
// the shotlist builder from the sealed alignment) gets a
// per-element record on the chart element (el.mech), consumed
// by tools/check_render.py (A8/A12 proofs, A1 magnitude probe)
// and by successor-template paint (Stage 2). Payloads carrying
// NO binding emit NO record and are byte-identical to the
// pre-mechanism output — that identity is the Route A proof
// obligation (v2 §0.5), re-proven on the golden set.
//
// A15 sequencing: the mechanism constants shipped as named
// code constants under the Route A exception and were
// PROMOTED into limits.json at the E14 episode boundary
// (2026-12-04, recorded in docs/DECISIONS.md): MECH is now
// references into LIMITS.mech — limits.json is the single
// source, and no value changed in the move. A15's "marker
// threshold" was struck from the promotion list by ruling
// (it never existed as a constant — A5's third band was
// never implemented); the zero-marker stub width, formerly
// an unnamed literal, was promoted with the rest.
export const MECH = {
  CHART_LABEL_PLATE_MARGIN_PX: LIMITS.mech.chart_label_plate_margin_px_at_1080, // lib-2.16 — chart start/end labels reserve their own width plus this margin inside the plate (at-1080 value, × s at use); enforced by tools/chart_plate_margin.py
  EARLY_TOL_S: LIMITS.mech.early_tol_s, // v1 §2.3.3 — element may precede its anchor onset by at most this
  LABEL_LATE_TOL_S: LIMITS.mech.label_late_tol_s, // == deliverable-spec word_sync.late_tolerance_s (A2: label fully present by anchor onset + this)
  DRAW_CAP_S: LIMITS.mech.draw_cap_s, // A2 — no element draw may outrun this
  MIN_REVEAL_S: LIMITS.mech.min_reveal_s, // A12 — minimum draw duration per element (group exception: one cue = one proof group)
  TAIL_MAX_S: LIMITS.mech.tail_max_s, // A12 — narration span after the last element with no visual beat
  FREEZE_MAX_S: LIMITS.mech.freeze_max_s, // A12 — narration span at any point with no element transition
  SHOT_LATENESS_BUDGET_S: LIMITS.mech.shot_lateness_budget_s, // A2 backstop — summed element lateness past cue ends, per shot
  ELEMENTS_PER_CUE_CAP: LIMITS.mech.elements_per_cue_cap, // A12 — bound elements one cue may carry as a group
  MIN_PAINT_PX_540: LIMITS.mech.min_paint_px_540, // A5 — a segment painting narrower than this at 540p is refused (layout owns the floor)
  DISTINGUISH_MIN_PX: LIMITS.mech.distinguish_min_px, // A11 — rendered extent difference (at 1080p scale) that lets an encoding carry a <10% comparison
  PLATE_MIN_OCCUPANCY: LIMITS.mech.plate_min_occupancy, // A13 — successor-scoped plate economy (Stage 2 consumes it)
  WATERFALL_COL_MAX_PX: LIMITS.mech.waterfall_col_max_px, // S4 — WaterfallChart2 column-width cap at 1080p scale (Stage 2)
  ZERO_MARKER_STUB_W_PX: LIMITS.mech.zero_marker_stub_w_px_at_1080, // M16 — TimeBreakdown2 zero-marker stub width at 1080p scale (× s at paint)
};

const MECH_BINDING_FIELDS = ['cue', 'anchor', 'anchor_onset_s', 'reveal'];

// Returns the binding object when an element carries the full
// binding, null when it carries none, and 'partial' when it
// carries some — a partial binding is a build error (the
// validator mirrors this; layout fails closed first).
function mechBindingOf(shot, el, label) {
  const present = MECH_BINDING_FIELDS.filter((k) => el && el[k] !== undefined);
  if (present.length === 0) return null;
  if (present.length !== MECH_BINDING_FIELDS.length) {
    throw new LimitError(`${shot.shot_id}: ${label} carries a partial mechanism binding (${present.join(', ')}) — a payload element declares cue + anchor + anchor_onset_s + reveal together, or none (fix-design v2 A1)`);
  }
  const [rs, re] = el.reveal ?? [];
  if (!(rs >= 0 && re > rs && re <= shot.duration_s + 1e-6)) {
    throw new LimitError(`${shot.shot_id}: ${label} mechanism reveal ${JSON.stringify(el.reveal)} outside the shot`);
  }
  if (re - rs > MECH.DRAW_CAP_S + 1e-6) {
    throw new LimitError(`${shot.shot_id}: ${label} draw ${(re - rs).toFixed(2)}s exceeds the mechanism draw cap ${MECH.DRAW_CAP_S}s (fix-design v2 A2)`);
  }
  return el;
}

function unionBox(a, b) {
  if (!a) return b;
  if (!b) return a;
  const x = Math.min(a.x, b.x);
  const y = Math.min(a.y, b.y);
  return {
    x: round2(x), y: round2(y),
    w: round2(Math.max(a.x + a.w, b.x + b.w) - x),
    h: round2(Math.max(a.y + a.h, b.y + b.h) - y),
  };
}

// The payload-element inventory per chart kind (v2 A1's
// builder-side test: an element is payload iff it consumes a
// payload field — these are the payload arrays; title, caption,
// axes and legend frame are furniture and never appear here).
// Each entry: { el (prop object), role, label (for messages),
// box (geometry-derived final painted bounds or null),
// value, axis }.
function mechCandidates(shot, chartKind, plot, geometry) {
  const c = (chartKind === 'MoneyFlow' || chartKind === 'MoneyFlow2') ? shot.props.flow : shot.props.chart;
  if (!c) return [];
  const out = [];
  const push = (el, role, i, extra) => out.push({ el, role, i, label: `${chartKind} element ${i} (${role})`, ...extra });
  switch (chartKind) {
    case 'MoneyFlow':
    case 'MoneyFlow2': {
      const tgtNode = geometry.nodes[geometry.nodes.length - 1];
      const axis = tgtNode ? {
        min: 0, max: shot.props.flow.target.value,
        px_from: round2(tgtNode.y + tgtNode.h), px_to: round2(tgtNode.y), orientation: 'y',
      } : null;
      shot.props.flow.sources.forEach((el, i) => {
        push(el, 'source', i, {
          box: unionBox(geometry.nodes[i], geometry.bands[i] ? regExtent(geometry.bands[i].pts, REGISTRATION_STROKE_PAD_PX) : null),
          value: el.value, axis,
        });
      });
      push(shot.props.flow.target, 'target', shot.props.flow.sources.length, {
        box: tgtNode ?? null, value: shot.props.flow.target.value, axis,
      });
      break;
    }
    case 'DualLineChart':
    case 'DualLineChart2':
      (c.series ?? []).forEach((el, i) => push(el, 'series', i, {
        box: geometry.series[i] ? regExtent(geometry.series[i].line, REGISTRATION_STROKE_PAD_PX) : null,
        value: null, axis: null,
      }));
      break;
    case 'WaterfallChart':
    case 'WaterfallChart2': {
      const cols = [c.start, ...(c.steps ?? []), ...(c.total ? [c.total] : [])];
      cols.forEach((el, i) => push(el, i === 0 ? 'start' : (c.total && i === cols.length - 1 ? 'total' : 'step'), i, {
        box: geometry.rects[i] ?? null, value: el.value, axis: null,
      }));
      break;
    }
    case 'SlopeChart':
    case 'SlopeChart2':
      (c.lines ?? []).forEach((el, i) => {
        const g = geometry.lines[i];
        push(el, 'line', i, {
          box: g ? { x: round2(Math.min(g.x1, g.x2)), y: round2(Math.min(g.y1, g.y2)), w: round2(Math.abs(g.x2 - g.x1)), h: round2(Math.abs(g.y2 - g.y1)) } : null,
          value: null, axis: null,
        });
      });
      break;
    case 'ShareDonut':
    case 'ShareDonut2':
      // Donut segment bounds are not derivable from the record
      // (the standing registration residual): segments are
      // proven as their minimal separable group — the ring.
      (c.segments ?? []).forEach((el, i) => push(el, 'segment', i, {
        box: null, group: 'donut', value: el.value, axis: null,
      }));
      if (chartKind === 'ShareDonut2') {
        // M9/M10 (successor only): the centre total is a
        // payload element (it carries the chart's headline
        // value), and so is the callout when declared. Their
        // boxes are their label unions.
        const centreBox = unionExtent((geometry.labels ?? [])
          .filter((l) => l.role === 'center-label'));
        push(c.total, 'total', (c.segments ?? []).length, {
          box: centreBox, value: c.total?.value, axis: null,
        });
        if (c.callout) {
          push(c.callout, 'callout', (c.segments ?? []).length + 1, {
            box: geometry.callout ?? null, value: c.callout.value, axis: null,
          });
        }
      }
      break;
    case 'TimeBreakdown':
    case 'TimeBreakdown2':
      (c.segments ?? []).forEach((el, i) => {
        const b0 = geometry.rows[0]?.rects[i];
        const b1 = geometry.rows[1]?.rects[i];
        push(el, 'segment', i, {
          box: unionBox(b0 ?? null, b1 ?? null), value: el.after, axis: null,
        });
      });
      break;
    case 'UnitGrid':
    case 'UnitGrid2':
      // The single-state form is legacy authoring; mechanism
      // elements are the successor's declared states.
      (c.states ?? []).forEach((el, i) => push(el, 'state', i, {
        box: plot, value: el.highlighted ?? null, axis: null,
      }));
      break;
    case 'TimelineChart':
    case 'TimelineChart2': {
      const a0 = monthIndex(c.axis?.from, `${shot.shot_id} axis.from`);
      const a1 = monthIndex(c.axis?.to, `${shot.shot_id} axis.to`);
      const axis = { min: 0, max: a1 - a0, px_from: round2(plot.x), px_to: round2(plot.x + plot.w), orientation: 'x' };
      (c.events ?? []).forEach((el, i) => push(el, 'event', i, {
        box: geometry.bars[i] ?? null,
        value: monthIndex(el.to, `${shot.shot_id} event ${i} to`) - monthIndex(el.from, `${shot.shot_id} event ${i} from`),
        axis,
      }));
      (c.milestones ?? []).forEach((el, i) => {
        const at = monthIndex(el.at, `${shot.shot_id} milestone ${i} at`);
        const gx = plot.x + ((at - a0) / (a1 - a0)) * plot.w;
        const m = geometry.milestones.find((mm) => Math.abs(mm.x - gx) < 1.5);
        push(el, 'milestone', i, {
          box: m ? { x: round2(m.x - (m.r ?? 6) - 2), y: round2(m.y - (m.r ?? 6) - 2), w: round2(((m.r ?? 6) + 2) * 2), h: round2(((m.r ?? 6) + 2) * 2) } : null,
          value: null, axis: null,
        });
      });
      break;
    }
    default:
      return [];
  }
  return out;
}

// Builds the el.mech record for a chart whose payload elements
// carry bindings; returns null when none do (the legacy path —
// output stays byte-identical). Binding is PER ELEMENT: a shot
// binds the elements its narration quantifies and may leave
// the rest unbound — the validator's A1 check refuses a
// quantified element left unbound. All-or-nothing applies
// WITHIN one element (mechBindingOf refuses partial fields).
function mechRecord(shot, ctx, chartKind, plot, geometry) {
  const candidates = mechCandidates(shot, chartKind, plot, geometry);
  if (!candidates.length) return null;
  const bound = candidates.map((cand) => ({ cand, binding: mechBindingOf(shot, cand.el, cand.label) }))
    .filter((b) => b.binding);
  if (!bound.length) return null;
  const claimedLabels = new Set();
  const elements = bound.map(({ cand, binding }) => {
    const drawFrames = frames(ctx.fps, binding.reveal[0], binding.reveal[1]);
    const labelEnd = Math.max(
      Math.min(binding.anchor_onset_s + MECH.LABEL_LATE_TOL_S, binding.reveal[1]),
      binding.reveal[0],
    );
    const labelFrames = frames(ctx.fps, binding.reveal[0], labelEnd);
    let labelBox = null;
    let leader = false;
    for (const lab of geometry.labels ?? []) {
      if (claimedLabels.has(lab)) continue;
      if (lab.text !== cand.el.label && lab.text !== cand.el.valueText && lab.text !== cand.el.countText) continue;
      claimedLabels.add(lab);
      labelBox = { x: lab.x, y: lab.y, w: lab.w, h: lab.h };
      leader = lab.leader === true;
      lab.mechWin = { from: labelFrames.from, to: labelFrames.to };
      break;
    }
    return {
      key: `${chartKind}:${cand.role}:${cand.i}`,
      role: cand.role,
      cue: binding.cue,
      anchor: binding.anchor,
      anchor_onset_s: round2(binding.anchor_onset_s),
      reveal: [round2(binding.reveal[0]), round2(binding.reveal[1])],
      draw_frames: [drawFrames.from, drawFrames.to],
      bbox: cand.box ?? plot,
      ...(cand.group ? { group: cand.group } : {}),
      value: cand.value ?? null,
      axis: cand.axis ?? null,
      label_bbox: labelBox,
      label_frames: labelBox ? [labelFrames.from, labelFrames.to] : null,
      leader,
    };
  });
  // §0.5: the cue-span manifest is pinned into the record —
  // mechanism goldens are reproducible only against the spans
  // they were rendered with.
  const spans = new Map();
  for (const r of elements) {
    if (!spans.has(r.cue)) spans.set(r.cue, { cue: r.cue, span: null, anchor_onset_s: r.anchor_onset_s });
  }
  if (Array.isArray(shot.narration?.cue_spans)) {
    for (const cs of shot.narration.cue_spans) {
      if (spans.has(cs.id)) {
        spans.get(cs.id).span = [round2(cs.start - shot.start), round2(cs.end - shot.start)];
      }
    }
  }
  for (const e of spans.values()) {
    if (!e.span) e.span = [e.anchor_onset_s, e.anchor_onset_s];
  }
  return { elements, cue_span_manifest: [...spans.values()] };
}

// A11 — near-equal distinguishability (fix-design v2): for any
// pair of marks a chart compares, a relative value difference
// under 10% may not be carried by the encoding alone — either
// the rendered extents differ by at least DISTINGUISH_MIN_PX,
// or both marks carry direct value labels. A refusal: it
// changes no legal output. marks: [{label, value, extentPx,
// hasLabel}].
export function assertDistinguishable(shot, kindLabel, marks, s) {
  for (let i = 0; i < marks.length; i++) {
    for (let j = i + 1; j < marks.length; j++) {
      const a = marks[i];
      const b = marks[j];
      const denom = Math.max(Math.abs(a.value), Math.abs(b.value));
      if (!(denom > 0)) continue;
      if (Math.abs(a.value - b.value) / denom >= 0.10) continue;
      if (Math.abs(a.extentPx - b.extentPx) >= MECH.DISTINGUISH_MIN_PX * s) continue;
      if (a.hasLabel && b.hasLabel) continue;
      throw new LimitError(`${shot.shot_id}: ${kindLabel} marks ${JSON.stringify(a.label)} (${a.value}) and ${JSON.stringify(b.label)} (${b.value}) differ by under 10% with no distinguishable extent and no direct value labels — the comparison is not carried; change the encoding or label both values (fix-design v2 A11)`);
    }
  }
}

function chartLabel(text, x, y, w, fontKey, size, color, align = 'left', role = null) {  // v2.11 Batch 5 (M3-b): every label/callout record carries
  // its ROLE, assigned by the builder at the push site (the
  // only place that knows whether a label is an axis label,
  // a value, a series name...). The registration extractor
  // and H's clearance rules key on it — a geometry consumer
  // must never have to guess a label's job from its text or
  // position (item 30's blind spot was exactly that guess,
  // made by omission).
  return {
    text, x: round2(x), y: round2(y), w: round2(w), fontKey,
    size: round2(size), color, align,
    h: round2(size * FONT_METRICS[fontKey].line_height),
    ...(role ? { role } : {}),
  };
}

// AnimatedLineChart's builder (v2.12 template expansion): the
// geometry core lives in its own module (src/animated-line-chart.mjs)
// and receives this module's measureText / LimitError / chartLabel
// by injection — the lab core's zero-layout-import design, so the
// module never imports layout.mjs back (no cycle).
const { buildAnimatedLineChart } = createAnimatedLineChartBuilder({ measureText, LimitError, chartLabel });
// HeroObject (owner 2026-12-30): the reusable hero-object
// template (2.5D cross_section failure progression / Living
// Ledger money flow) lives in src/hero-object.mjs, same factory.
const { buildHeroObject } = createHeroObjectBuilder({ measureText, LimitError, chartLabel });
// Storytelling shot templates (owner 2027-01-01): DossierCastGrid and
// PrimaryArtifactCard. ONE geometry instance, shared with the React
// components (src/templates/storytelling/*.tsx import it from here),
// so the boxes layout registers and judges are the boxes painted.
const STORY_GEOMETRY = createStoryGeometry({ measureText, wrapText, FONT_METRICS, LimitError, G });
export const STORY_TEMPLATES = new Set(['DossierCastGrid', 'PrimaryArtifactCard', 'FlowNetworkDiagram', 'MapLocationZoom', 'CodeSpecTerminal']);
/** Geometry of a DossierCastGrid (props as the component takes them). */
export function dossierGeometry(props, env = { width: 1920, height: 1080 }) {
  return STORY_GEOMETRY.dossierGeometry(props, env, templateLimits('DossierCastGrid') ?? {});
}
/** Geometry of a PrimaryArtifactCard (props as the component takes them). */
export function artifactGeometry(props, env = { width: 1920, height: 1080 }) {
  return STORY_GEOMETRY.artifactGeometry(props, env, templateLimits('PrimaryArtifactCard') ?? {});
}
// Second storytelling set (owner order 2027-01-01): the same shared
// geometry for FlowNetworkDiagram / MapLocationZoom / CodeSpecTerminal.
/** Geometry of a FlowNetworkDiagram (props as the component takes them). */
export function flowGeometry(props, env = { width: 1920, height: 1080 }) {
  return STORY_GEOMETRY.flowGeometry(props, env, templateLimits('FlowNetworkDiagram') ?? {});
}
/** Geometry of a MapLocationZoom (props as the component takes them). */
export function mapGeometry(props, env = { width: 1920, height: 1080 }) {
  return STORY_GEOMETRY.mapGeometry(props, env, templateLimits('MapLocationZoom') ?? {});
}
/** Geometry of a CodeSpecTerminal (props as the component takes them). */
export function codeGeometry(props, env = { width: 1920, height: 1080 }) {
  return STORY_GEOMETRY.codeGeometry(props, env, templateLimits('CodeSpecTerminal') ?? {});
}

// Pushes photo + chart plate + optional title (+ optional bottom
// caption), returns { plot, win } for the caller's geometry builder.
// opts: { chartProp: 'chart'|'flow', caption: bool }
function chartScaffold(shot, ctx, elements, credit, allFrames, opts) {
  const { W, H, s, safe } = ctx;
  const L = templateLimits(shot.template);
  if (shot.asset) elements.push({ id: `${shot.shot_id}:photo`, shot_id: shot.shot_id, kind: 'photo', bbox: { x: 0, y: 0, w: W, h: H }, frames: allFrames, plate: false, camera: cameraFor(shot), ...(focalFor(shot) ? { focal: focalFor(shot) } : {}) });
  const chartProp = shot.props[opts.chartProp];
  const win = chartWindow(shot, chartProp, `props.${opts.chartProp}`);
  // opts.plateBox is the A13 plate-fit override (successor
  // names only, via buildFittedChart): every other caller takes
  // the full safe-area plate exactly as before — the override
  // changes no existing output (golden proof, v2 §0.5).
  const plateBox = opts.plateBox
    ? { x: opts.plateBox.x, y: opts.plateBox.y, w: opts.plateBox.w, h: opts.plateBox.h }
    : { x: safe.x, y: safe.y, w: safe.w, h: safe.h };
  // COMPOSED ENTRANCE (library fix, 2026-11-23; owner-found "background
  // flash" on E7_48): the photo backing used to sit on screen ALONE
  // from frame 0 while the plate and chart entered at the data's
  // reveal start — a brief unexplained image, then the graphic drew
  // over it. A chart shot's only subject is the chart, so the whole
  // composition (backing + plate + chart) now enters together at the
  // shot's first frames; the draw itself still completes at the
  // data's recorded reveal end (see pushChart's drawFrames clamp).
  elements.push({
    id: `${shot.shot_id}:chart-plate`, shot_id: shot.shot_id, kind: 'plate', plate: true,
    bbox: { x: round2(plateBox.x), y: round2(plateBox.y), w: round2(plateBox.w), h: round2(plateBox.h) },
    frames: frames(ctx.fps, 0, win.out),
  });
  let plotTop = plateBox.y + 28 * s;
  if (shot.props.title) {
    const tw = textWindow(shot, shot.props.title, 'chart-title');
    if (shot.props.title.text.length > L.title_max_chars) {
      throw new LimitError(`${shot.shot_id}: chart title over ${L.title_max_chars} chars`);
    }
    const fit = fitText(shot.props.title.text, {
      fontKey: 'playfair700', startSize: L.title_font_px_at_1080 * s, minSize: L.title_min_font_px_at_1080 * s,
      maxWidth: plateBox.w - 56 * s, maxLines: 1,
    });
    elements.push({
      id: `${shot.shot_id}:chart-title`, shot_id: shot.shot_id, kind: 'text', role: 'chart-title',
      text: shot.props.title.text, fontKey: 'playfair700', fontSize: round2(fit.size), plate: true,
      bbox: { x: round2(plateBox.x + (plateBox.w - fit.width) / 2), y: round2(plotTop), w: round2(fit.width), h: round2(fit.height) },
      frames: frames(ctx.fps, tw.rs, tw.out),
    });
    plotTop += fit.height + 16 * s;
  }
  let plotBottom = plateBox.y + plateBox.h - 28 * s;
  if (opts.caption && shot.props.caption) {
    const cw = textWindow(shot, shot.props.caption, 'chart-caption');
    if (shot.props.caption.text.length > L.caption_max_chars) {
      throw new LimitError(`${shot.shot_id}: chart caption over ${L.caption_max_chars} chars`);
    }
    // Credit avoidance (format v2.0): the caption row sits at the
    // plate's bottom, level with the bottom-left credit. The plot
    // already stops above the credit; the caption did not — a
    // long credit (a chart's data-source string, from v2.0) ran
    // into a wide centred caption (check_render's overlap gate
    // caught it on the AreaCompare/UnitGrid goldens). Same
    // construction as captionPlate: cap the caption's width so
    // its left edge clears the credit's right edge.
    let capMaxW = plateBox.w - 80 * s;
    if (credit) {
      const allowedLeft = credit.bbox.x + credit.bbox.w + 16 * s;
      capMaxW = Math.min(capMaxW, 2 * (W / 2 - allowedLeft));
      if (capMaxW < 200 * s) {
        throw new LimitError(`${shot.shot_id}: credit leaves no room for the chart caption — shorten the credit/source string`);
      }
    }
    let fit = null;
    let stacked = false;
    try {
      fit = fitText(shot.props.caption.text, {
        fontKey: 'garamond400', startSize: L.caption_font_px_at_1080 * s, minSize: L.caption_min_font_px_at_1080 * s,
        maxWidth: capMaxW, maxLines: 1,
      });
    } catch {
      if (!credit) throw new LimitError(`${shot.shot_id}: chart caption does not fit the plate at the ${G.essential_text_min_px_at_1080}px phone floor`);
      // Stack above the credit row at full plate width (the
      // captionPlate construction) instead of shrinking
      // under the phone floor.
      stacked = true;
      fit = fitText(shot.props.caption.text, {
        fontKey: 'garamond400', startSize: L.caption_font_px_at_1080 * s, minSize: L.caption_min_font_px_at_1080 * s,
        maxWidth: plateBox.w - 80 * s, maxLines: 1,
      });
    }
    const cy = stacked
      ? credit.bbox.y - 16 * s - fit.height
      : plateBox.y + plateBox.h - 24 * s - fit.height;
    elements.push({
      id: `${shot.shot_id}:chart-caption`, shot_id: shot.shot_id, kind: 'text', role: 'chart-caption',
      text: shot.props.caption.text, fontKey: 'garamond400', fontSize: round2(fit.size), plate: true,
      bbox: { x: round2(plateBox.x + (plateBox.w - fit.width) / 2), y: round2(cy), w: round2(fit.width), h: round2(fit.height) },
      frames: frames(ctx.fps, cw.rs, cw.out),
    });
    plotBottom = Math.min(plotBottom, cy - 16 * s);
  }
  if (credit) plotBottom = Math.min(plotBottom, credit.bbox.y - 14 * s);
  const plot = {
    x: round2(plateBox.x + 36 * s), y: round2(plotTop),
    w: round2(plateBox.w - 72 * s), h: round2(plotBottom - plotTop),
  };
  if (plot.w < 300 * s || plot.h < 180 * s) {
    throw new LimitError(`${shot.shot_id}: chart plot area too small (${Math.round(plot.w)}x${Math.round(plot.h)})`);
  }
  return { plot, win, L };
}

function pushChart(shot, ctx, elements, chartKind, plot, win, geometry) {
  // Composed entrance (see chartScaffold): the chart element is
  // present from the shot's first frame and its draw starts within
  // the 0.3 s allowance; the draw END (win.re) is the data's
  // recorded completion and does not move.
  const drawFrom = Math.min(win.rs, 0.15);
  const el = {
    id: `${shot.shot_id}:chart`, shot_id: shot.shot_id, kind: 'chart', chartKind,
    bbox: plot, frames: frames(ctx.fps, 0, win.out),
    drawFrames: frames(ctx.fps, drawFrom, win.re),
    geometry,
  };
  // Lab template-fix mechanism (fix-design v2 A1/A2): when the
  // chart's payload elements carry cue/anchor bindings, the
  // per-element record rides on the chart element. Unbound
  // payloads take the legacy path untouched — no record, no
  // geometry change (the Route A golden proof, v2 §0.5).
  const mech = mechRecord(shot, ctx, chartKind, plot, geometry);
  if (mech) el.mech = mech;
  elements.push(el);
}

// ----------------------------------------------------------------
// A13 plate fit (fix-design v2) — SUCCESSOR NAMES ONLY. The
// scaffold's plate is the full safe area regardless of payload
// (the S1/S5/M12 slab family: a near-empty plate reads as an
// unfinished frame). A fitted successor builds TWICE: first on
// the full plate, where the payload's painted extent is
// measured from the built geometry; when that extent covers
// less than PLATE_MIN_OCCUPANCY of the plate, the plate is
// refitted to the extent plus the scaffold's own insets,
// centred on the payload inside the safe area, and the shot
// rebuilds on the fitted plate. Payloads that already fill the
// plate keep the full plate — byte-identical to today.
// A sparse payload (<= 2 marks, machine-counted by the caller)
// is exempt from the occupancy REFUSAL but still gets the
// fitted plate (A13). A non-sparse payload that still cannot
// reach the floor on its fitted plate fails the build: the
// padding would dominate the payload, which is the slab defect
// in miniature. Gate precedence (A16): this is the occupancy
// gate — it runs last and yields to face-safety and legibility
// refusals raised inside the builders themselves.
function unionExtent(boxes) {
  let ext = null;
  for (const b of boxes) {
    if (!b) continue;
    ext = unionBox(ext, b);
  }
  return ext;
}

function buildFittedChart(shot, ctx, elements, credit, allFrames, opts, buildFn, extentOf, marks, kindLabel) {
  const base = elements.length;
  const first = chartScaffold(shot, ctx, elements, credit, allFrames, opts);
  let geometry = buildFn(shot, ctx, first.plot, first.L);
  const plate1 = elements.slice(base).find((e) => e.id.endsWith(':chart-plate')).bbox; // asset-free charts have no photo element
  const ext = extentOf(geometry, first.plot);
  if (!ext) return { plot: first.plot, win: first.win, L: first.L, geometry };
  // Occupancy (v1 §2.4's definition): the payload's PAINTED
  // extent against the plate area. The painted extent is the
  // chart geometry unioned with the plate's own text
  // furniture (title, caption — kind 'text' elements the
  // scaffold just pushed). The credit is NOT plate
  // furniture: it sits on its own plate at the safe-area
  // corner (creditElement), so it never counts here. A
  // chart-geometry-only numerator false-fires on the
  // design's own wide-short specimens (LAB_08 measures 57%
  // geometry-only, 78% painted) — the gate's target is the
  // empty panel, not the furniture every plate carries.
  const paintedExtent = (geoExt) => unionExtent([
    geoExt,
    ...elements.slice(base).filter((e) => e.kind === 'text' && e.bbox).map((e) => e.bbox),
  ]);
  const occ = (paintedExtent(ext).w * paintedExtent(ext).h) / (plate1.w * plate1.h);
  if (occ >= MECH.PLATE_MIN_OCCUPANCY) {
    return { plot: first.plot, win: first.win, L: first.L, geometry };
  }
  const insetL = first.plot.x - plate1.x;
  const insetR = (plate1.x + plate1.w) - (first.plot.x + first.plot.w);
  const insetT = first.plot.y - plate1.y;
  const insetB = (plate1.y + plate1.h) - (first.plot.y + first.plot.h);
  const { safe } = ctx;
  const fw = Math.min(ext.w + insetL + insetR, safe.w);
  // Composition (owner 2026-12-14): a fitted chart plate is a
  // full-frame subject, never a small top strip over empty
  // matte — at least 58% of safe height, centred in the safe
  // area; the payload rebuilds on the taller plot.
  const fh = Math.min(Math.max(ext.h + insetT + insetB, safe.h * 0.58), safe.h);
  const fx = round2(Math.min(Math.max(ext.x + ext.w / 2 - fw / 2, safe.x), safe.x + safe.w - fw));
  const fy = round2(safe.y + (safe.h - fh) / 2);
  elements.length = base;
  const second = chartScaffold(shot, ctx, elements, credit, allFrames,
    { ...opts, plateBox: { x: fx, y: fy, w: round2(fw), h: round2(fh) } });
  geometry = buildFn(shot, ctx, second.plot, second.L);
  const plate2 = elements.slice(base).find((e) => e.id.endsWith(':chart-plate')).bbox;
  const ext2 = extentOf(geometry, second.plot);
  const occ2 = ext2 ? (paintedExtent(ext2).w * paintedExtent(ext2).h) / (plate2.w * plate2.h) : 0;
  if (marks > 2 && occ2 < MECH.PLATE_MIN_OCCUPANCY) {
    throw new LimitError(`${shot.shot_id}: ${kindLabel} payload covers ${Math.round(occ2 * 100)}% of its fitted plate, under the ${Math.round(MECH.PLATE_MIN_OCCUPANCY * 100)}% occupancy floor — the payload is too sparse for a plate; change the encoding or the shot (fix-design v2 A13)`);
  }
  return { plot: second.plot, win: second.win, L: second.L, geometry };
}

// ----------------------------------------------------------------
// v2.11 Batch 5 (M3-b) — scoped registration of painted bounds.
//
// Every manifest shot now carries a `registration`: one record
// per drawable the draw path emits, with the bounds it paints,
// in frame coordinates at the manifest's env resolution — plus
// `registration_residuals`, the drawables honestly NOT
// registered, each with its reason. Scoped to the kinds Batch
// 0's inventory fixed (B's occluders/carriers, H's chart
// drawables, bands); the pixel oracle is the general backstop
// for everything else. Before this, the only bounds a checker
// could consume were the elements list (whole-chart granularity)
// and geometry records whose consumers had to guess which
// records were obstacles — the guess that omitted axis labels
// wholesale in the D4 sweep shape (item 30).
//
// Spaces: 'frame' = the bbox is frame-space. 'doc-camera' =
// the bbox lives in the doc element's base frame space and
// reaches the screen only through that element's cam/zoom
// (the band; `via` names the doc element). Basis: 'exact' =
// the record IS the painted box (labels, rects, nodes, cells,
// and the renderer-formula records — legend chips, ticks,
// milestones, whose painted bounds the renderer's own
// placement formulas determine); 'padded-extent' = a stroked
// shape registered as its geometry extent expanded by
// REGISTRATION_STROKE_PAD_PX; 'element' = an element record
// registered from the elements list itself.
const REGISTRATION_STROKE_PAD_PX = 2; // widest chart stroke
// is the line polyline at 3.5 (half 1.75) + anti-alias
// allowance; the renderer's stroke widths are fixed px at
// every resolution, so the pad is not scaled. Overstating an
// obstacle by <= 0.25 px is the safe direction for clearance
// (H's convention is 4 px).
// (The Batch 5 chart-marker residual closed at v2.11 Batch 7:
// marker geometry is now ONE shared definition — chart.mjs
// MARKER_GEOMETRY — consumed by the renderer and by layout,
// so line-chart points register their painted bounds exactly
// below. The E-2 coverage re-run at Batch 7's exit records
// the closure.)
const REGISTRATION_DONUT_RESIDUAL = 'geometry carries donut segments only as SVG path strings plus the centre; sector raster bounds are not derivable from the record without re-deriving the arc — a second geometry implementation, the shape this round exists to delete.';
const ELEMENT_REGISTRATION_ROLES = {
  photo: 'face-carrier', doc: 'face-carrier',
  backdrop: 'face-carrier', plate: 'occluder',
  band: 'occluder', matte: 'occluder', map: 'occluder',
  credit: 'occluder', chart: 'chart-host', path: 'route',
  // QuoteCard source-scan chip (S23 amendment 2026-12-30).
  chip: 'occluder',
  // scene-as-event kinds (motion prototype): present only on shots
  // that declare an event prop.
  icon: 'event-icon', 'diagram-node': 'event-node', 'diagram-edge': 'event-edge',
  'diagram-lift': 'occluder', 'compare-bar': 'event-bar',
  // Storytelling shot templates (owner 2027-01-01): the self-painting
  // host; its text lines and portraits register as internal records.
  story: 'story-host',
};

// Internal registration of a storytelling element: every painted text
// block (role = its label role) and every portrait/avatar box.
function storyRegistration(shot, el) {
  const out = [];
  const g = el.geometry ?? {};
  (g.labels ?? []).forEach((l, i) => {
    out.push({ id: `${el.id}:label-${i}`, shot_id: shot.shot_id, kind: 'story-label', role: `story-${l.role}`,
      space: 'frame', bbox: { x: l.x, y: l.y, w: l.w, h: l.h }, frames: el.frames, basis: 'story-geometry' });
  });
  const boxes = [];
  if (g.grid) g.grid.cards.forEach((c, i) => boxes.push([`portrait-${i}`, c.portrait]));
  if (g.sequential) boxes.push(['portrait', g.sequential.portrait]);
  if (g.card && g.kind === 'PrimaryArtifactCard') boxes.push(['card', g.card]);
  for (const sf of g.surfaces ?? []) boxes.push([sf.key, sf]);
  for (const [k, b] of boxes) {
    out.push({ id: `${el.id}:${k}`, shot_id: shot.shot_id, kind: 'story-surface', role: 'story-surface',
      space: 'frame', bbox: { x: b.x, y: b.y, w: b.w, h: b.h }, frames: el.frames, basis: 'story-geometry' });
  }
  return out;
}

function regBox(o) {
  return { x: o.x, y: o.y, w: o.w, h: o.h };
}

function regExtent(pts, pad) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const [px, py] of pts) {
    if (px < x0) x0 = px;
    if (py < y0) y0 = py;
    if (px > x1) x1 = px;
    if (py > y1) y1 = py;
  }
  return {
    x: round2(x0 - pad), y: round2(y0 - pad),
    w: round2(x1 - x0 + 2 * pad), h: round2(y1 - y0 + 2 * pad),
  };
}

export function chartRegistration(shot, chartEl) {
  const g = chartEl.geometry;
  const records = [];
  const residuals = [];
  const counters = {};
  const pad = REGISTRATION_STROKE_PAD_PX;
  const add = (kind, role, bbox, basis) => {
    const n = (counters[kind] = (counters[kind] ?? 0) + 1);
    records.push({
      id: `${chartEl.id}:${kind}:${n}`, shot_id: shot.shot_id,
      kind, role, space: 'frame', bbox,
      frames: chartEl.frames, basis,
    });
  };
  const labelRecords = (list, kind, fallbackRole) => {
    for (const lab of list ?? []) {
      // Time-multiplexed alternatives (UnitGrid2's non-settled
      // state count labels): never painted simultaneously with
      // the settled label that does register, so they are not
      // simultaneous drawables. No pre-successor geometry
      // carries `alt` — this skip is inert for every existing
      // chart kind.
      if (lab.alt === true) continue;
      add(kind, lab.role ?? fallbackRole, regBox(lab), 'exact');
    }
  };
  labelRecords(g.labels, 'chart-label', 'label');
  labelRecords(g.callouts, 'chart-callout', 'callout');
  const axisH = (x0, x1, y) => add('chart-axis', 'axis', {
    x: round2(x0), y: round2(y - pad),
    w: round2(x1 - x0), h: 2 * pad,
  }, 'padded-extent');
  switch (chartEl.chartKind) {
    case 'MoneyFlow':
    case 'MoneyFlow2': {
      for (const nd of g.nodes) add('chart-node', 'node', regBox(nd), 'exact');
      for (const bd of g.bands) add('chart-flow-band', 'flow', regExtent(bd.pts, pad), 'padded-extent');
      break;
    }
    case 'BarChart': {
      for (const r of g.rects) add('chart-bar', 'bar', regBox(r), 'exact');
      axisH(g.baseline.x0, g.baseline.x1, g.baseline.y);
      break;
    }
    case 'LineChart': {
      add('chart-line', 'series', regExtent(g.line, pad), 'padded-extent');
      // Markers register their PAINTED bounds (v2.11 Batch 7,
      // item 32): centre ± the shared reach — the ringed final
      // point reaches 11 px, plain points 5.5 px, at every
      // resolution, because the renderer paints in frame px.
      g.line.forEach(([cx, cy], i) => {
        const reach = markerReach(i === g.line.length - 1);
        add('chart-marker', 'marker', {
          x: round2(cx - reach), y: round2(cy - reach),
          w: round2(2 * reach), h: round2(2 * reach),
        }, 'exact');
      });
      break;
    }
    case 'DualLineChart':
    case 'DualLineChart2': {
      for (const ser of g.series) {
        add('chart-line', 'series', regExtent(ser.line, pad), 'padded-extent');
        ser.line.forEach(([cx, cy], i) => {
          const reach = markerReach(i === ser.line.length - 1);
          add('chart-marker', 'marker', {
            x: round2(cx - reach), y: round2(cy - reach),
            w: round2(2 * reach), h: round2(2 * reach),
          }, 'exact');
        });
      }
      break;
    }
    case 'AnimatedLineChart': {
      // Segments register per segment (never one extent across a
      // gap — a gap is undrawn space other drawables may use);
      // markers at their painted bounds, as the line family;
      // tick labels and break notes are text and register as
      // labels/callouts so clearance sees them.
      for (const seg of g.segments) {
        add('chart-line', 'series', regExtent([[seg.x1, seg.y1], [seg.x2, seg.y2]], pad), 'padded-extent');
      }
      const solidPts = g.points.filter((p) => !p.gap);
      const lastSolid = solidPts[solidPts.length - 1];
      for (const p of solidPts) {
        const reach = markerReach(p === lastSolid);
        add('chart-marker', 'marker', {
          x: round2(p.cx - reach), y: round2(p.cy - reach),
          w: round2(2 * reach), h: round2(2 * reach),
        }, 'exact');
      }
      axisH(g.plot.x, g.plot.x + g.plot.w, g.axisBaseY);
      for (const t of g.ticks) {
        add('chart-label', 'tick-label', {
          x: round2(g.plot.x - 10 - t.w), y: round2(t.y - g.tickSize * 0.65),
          w: t.w, h: round2(g.tickSize * FONT_METRICS.garamond400.line_height),
        }, 'exact');
      }
      for (const n of g.notes) add('chart-callout', 'chart-note', regBox(n), 'exact');
      break;
    }
    case 'WaterfallChart':
    case 'WaterfallChart2': {
      for (const r of g.rects) add('chart-bar', 'bar', regBox(r), 'exact');
      for (const c of g.connectors) add('chart-connector', 'connector', regExtent([[c.x0, c.y0], [c.x1, c.y1]], pad), 'padded-extent');
      const x0 = Math.min(...g.rects.map((r) => r.x));
      const x1 = Math.max(...g.rects.map((r) => r.x + r.w));
      axisH(x0, x1, g.zeroY);
      break;
    }
    case 'SlopeChart':
    case 'SlopeChart2': {
      for (const ln of g.lines) add('chart-line', 'series', regExtent([[ln.x1, ln.y1], [ln.x2, ln.y2]], pad), 'padded-extent');
      // SlopeChart2's M14 leaders (absent on the original).
      for (const ld of g.leaders ?? []) add('chart-connector', 'leader', regExtent([[ld.x1, ld.y1], [ld.x2, ld.y2]], pad), 'padded-extent');
      for (const ln of g.lines) {
        for (const [cx, cy] of [[ln.x1, ln.y1], [ln.x2, ln.y2]]) {
          const reach = MARKER_GEOMETRY.slopeDotR;
          add('chart-marker', 'marker', {
            x: round2(cx - reach), y: round2(cy - reach),
            w: round2(2 * reach), h: round2(2 * reach),
          }, 'exact');
        }
      }
      for (const xv of [g.axis.x1, g.axis.x2]) {
        add('chart-axis', 'axis', {
          x: round2(xv - pad), y: g.axis.y0, w: 2 * pad,
          h: round2(g.axis.y1 - g.axis.y0),
        }, 'padded-extent');
      }
      break;
    }
    case 'AreaCompare': {
      for (const sq of g.squares) add('chart-square', 'square', regBox(sq), 'exact');
      const x0 = Math.min(...g.squares.map((r) => r.x));
      const x1 = Math.max(...g.squares.map((r) => r.x + r.w));
      axisH(x0, x1, g.baseline);
      break;
    }
    case 'ShareDonut':
    case 'ShareDonut2': {
      for (const r of g.legendRows) {
        add('chart-legend-chip', 'legend', {
          x: r.x, y: round2(r.y - r.chip / 2),
          w: r.chip, h: r.chip,
        }, 'exact');
      }
      residuals.push({ kind: 'chart-donut-segment', reason: REGISTRATION_DONUT_RESIDUAL });
      break;
    }
    case 'TimeBreakdown':
    case 'TimeBreakdown2': {
      for (const row of g.rows) {
        for (const r of row.rects) add('chart-bar', 'bar', regBox(r), 'exact');
        // TimeBreakdown2's M16 zero markers (absent on the
        // original: its rows carry no markers field).
        for (const mk of row.markers ?? []) add('chart-marker', 'zero-marker', regBox(mk), 'exact');
      }
      for (const r of g.legendRows) {
        add('chart-legend-chip', 'legend', {
          x: r.x, y: round2(r.y - r.chip / 2),
          w: r.chip, h: r.chip,
        }, 'exact');
      }
      break;
    }
    case 'UnitGrid':
    case 'UnitGrid2': {
      for (const c of g.cells) add('chart-cell', 'cell', regBox(c), 'exact');
      break;
    }
    case 'TimelineChart':
    case 'TimelineChart2': {
      axisH(g.axis.x0, g.axis.x1, g.axis.y);
      for (const t of g.ticks) {
        add('chart-tick', 'tick', {
          x: round2(t.x - 1), y: round2(g.axis.y - 6),
          w: 2, h: 12,
        }, 'exact');
      }
      for (const m of g.milestones) {
        const mr = m.r ?? 9.9;
        add('chart-milestone', 'milestone', {
          x: round2(m.x - mr), y: round2(m.y - mr),
          w: round2(mr * 2), h: round2(mr * 2),
        }, 'exact');
      }
      for (const b of g.bars) add('chart-bar', 'bar', regBox(b), 'exact');
      for (const ld of g.leaders ?? []) {
        add('chart-leader', 'leader', {
          x: round2(Math.min(ld.x0, ld.x1) - 2),
          y: round2(Math.min(ld.y0, ld.y1) - 2),
          w: round2(Math.abs(ld.x1 - ld.x0) + 4),
          h: round2(Math.abs(ld.y1 - ld.y0) + 4),
        }, 'exact');
      }
      break;
    }
    case 'HeroObject': {
      // The 2.5D body registers once as its full pose envelope
      // (every frame of the failure swing / the open book with
      // its page edges); its load arrows, stage rail and money
      // flows are hairline/extent records; its text registers
      // through g.labels above (clearance judges those).
      add('chart-hero', 'hero-body', regBox(g.body), 'padded-extent');
      if (g.kind === 'cross_section') {
        for (const a of g.arrows) {
          add('chart-hero-arrow', 'load-arrow', {
            x: round2(a.x - a.head / 2), y: round2(a.y0),
            w: round2(a.head), h: round2(a.y1 - a.y0),
          }, 'padded-extent');
        }
        add('chart-axis', 'hero-rail', {
          x: round2(g.rail.x1 - g.dots[0].r), y: round2(g.rail.y - g.dots[0].r),
          w: round2(g.rail.x2 - g.rail.x1 + 2 * g.dots[0].r), h: round2(2 * g.dots[0].r),
        }, 'padded-extent');
      } else {
        for (const f of g.flows) {
          add('chart-flow-band', 'flow', regExtent([f.p0, f.c1, f.c2, f.p1], pad), 'padded-extent');
        }
      }
      break;
    }
    default:
      // Fail closed (v2.11 Batch 7, H-5): a chart kind with
      // no registration case is a drawable the draw path
      // cannot account for — never a silent empty record.
      throw new LimitError(`${shot.shot_id}: chart kind ${chartEl.chartKind} has no registration — every chart kind must register its internal drawables or name a residual`);
  }
  return { records, residuals };
}

export function registrationFor(shot, elements) {
  const records = [];
  const residuals = [];
  const doc = elements.find((e) => e.kind === 'doc');
  for (const el of elements) {
    const role = el.kind === 'text'
      ? (el.role ?? 'text')
      : ELEMENT_REGISTRATION_ROLES[el.kind];
    if (!role) {
      // Fail closed (v2.11 Batch 7, H-5): an element kind
      // with no registered role is a drawable the draw path
      // cannot account for — under the DEFAULT configuration
      // the build refuses it, never registers it role-less.
      throw new LimitError(`${shot.shot_id}: element ${el.id} kind ${el.kind} has no registered role — a drawable without registration fails the build`);
    }
    const rec = {
      id: el.id, shot_id: shot.shot_id, kind: el.kind, role,
      space: 'frame', bbox: el.bbox, frames: el.frames,
      basis: 'element',
    };
    if (el.plate) rec.plate = true;
    if (el.parent) rec.parent = el.parent;
    if (el.kind === 'band' && doc) {
      rec.space = 'doc-camera';
      rec.via = doc.id;
    }
    records.push(rec);
    if (el.kind === 'chart') {
      const cr = chartRegistration(shot, el);
      records.push(...cr.records);
      for (const r of cr.residuals) residuals.push({ ...r, elementId: el.id });
    }
    if (el.kind === 'story') records.push(...storyRegistration(shot, el));
  }
  return { registration: records, registration_residuals: residuals };
}

// Registration completeness (v2.11 Batch 7, H-5): the
// scene graph must account for EVERY drawable the layout
// produced — each element registered exactly once, every
// record carrying a role, every chart element yielding
// internal records or a named residual, no orphan records.
// Asserted by layoutShot on every build, by default.
export function assertRegistrationComplete(shotId, elements, registration, residuals) {
  const byId = new Map();
  for (const r of registration) {
    if (!r.role) {
      throw new LimitError(`${shotId}: registration record ${r.id} carries no role — registration is incomplete`);
    }
    byId.set(r.id, (byId.get(r.id) ?? 0) + 1);
  }
  const elementIds = new Set(elements.map((e) => e.id));
  for (const el of elements) {
    if (byId.get(el.id) !== 1) {
      throw new LimitError(`${shotId}: element ${el.id} is registered ${byId.get(el.id) ?? 0} times — every drawable must be registered exactly once`);
    }
  }
  for (const r of registration) {
    if (!elementIds.has(r.id)
        && ![...elementIds].some((id) => r.id.startsWith(id + ':'))) {
      throw new LimitError(`${shotId}: registration record ${r.id} belongs to no element of the shot — orphan record`);
    }
  }
  for (const el of elements) {
    if (el.kind === 'story' && !registration.some((r) => r.id.startsWith(el.id + ':'))) {
      throw new LimitError(`${shotId}: storytelling element ${el.id} registered no internal drawables — registration is incomplete`);
    }
    if (el.kind !== 'chart') continue;
    const internal = registration.some((r) => r.id.startsWith(el.id + ':'));
    const named = (residuals ?? []).some((r) => r.elementId === el.id);
    if (!internal && !named) {
      throw new LimitError(`${shotId}: chart element ${el.id} registered no internal drawables and named no residual — registration is incomplete`);
    }
  }
}

// Registration clearance (v2.11 Batch 7, H-2): foreground
// drawables must not paint over each other unless a LEGAL
// relation — decided by the registered semantic roles —
// covers the overlap. Surfaces and hosts (photo, doc,
// plate, chart, band...) are the ground other drawables
// legitimately sit on and are not parties; hairline and
// extent records (axis, line, connector, flow band, tick)
// are not shapes and are not parties; marker-on-marker is
// ordinary paint where dense points merge. Everything
// else that overlaps in space AND time fails the build.
const CLEARANCE_PARTIES = new Set([
  'chart-label', 'chart-callout', 'chart-marker', 'chart-bar',
  'chart-node', 'chart-cell', 'chart-square',
  'chart-legend-chip', 'chart-milestone', 'text', 'credit',
  'icon', 'diagram-node', 'compare-bar',
]);
const CLEARANCE_DUST = 0.01;
// A TimelineChart milestone is a diamond whose registered
// box is its bounding square (half-diagonal 9.9 px); a
// label may touch the diamond's corner triangles — box
// overlap whose shallower depth stays within the
// half-diagonal never reaches the painted diamond.
const MILESTONE_CORNER_DEPTH = 9.9;

function clearanceOverlap(a, b) {
  const dx = Math.min(a.bbox.x + a.bbox.w, b.bbox.x + b.bbox.w)
    - Math.max(a.bbox.x, b.bbox.x);
  const dy = Math.min(a.bbox.y + a.bbox.h, b.bbox.y + b.bbox.h)
    - Math.max(a.bbox.y, b.bbox.y);
  return dx > CLEARANCE_DUST && dy > CLEARANCE_DUST ? { dx, dy } : null;
}

function clearanceLegal(a, b, od) {
  const kinds = new Set([a.kind, b.kind]);
  // L1: an event label is printed ON its bar by design.
  if (kinds.has('chart-label') && kinds.has('chart-bar')) {
    const lab = a.kind === 'chart-label' ? a : b;
    if (lab.role === 'event-label') return true;
  }
  // L2: a label fully contained in a host shape is that
  // shape's own caption (bar/cell/node/square values).
  if (kinds.has('chart-label')) {
    const lab = a.kind === 'chart-label' ? a : b;
    const host = lab === a ? b : a;
    if (['chart-node', 'chart-bar', 'chart-cell', 'chart-square'].includes(host.kind)
        && lab.bbox.x >= host.bbox.x - CLEARANCE_DUST
        && lab.bbox.y >= host.bbox.y - CLEARANCE_DUST
        && lab.bbox.x + lab.bbox.w <= host.bbox.x + host.bbox.w + CLEARANCE_DUST
        && lab.bbox.y + lab.bbox.h <= host.bbox.y + host.bbox.h + CLEARANCE_DUST) {
      return true;
    }
  }
  // L3: milestone diamond corner contact (see above).
  if (kinds.has('chart-milestone') && kinds.has('chart-label')
      && Math.min(od.dx, od.dy) <= MILESTONE_CORNER_DEPTH + CLEARANCE_DUST) {
    return true;
  }
  // L4: a TimeBreakdown2 zero marker (M16) is an outline
  // stub centred on its segment's stack boundary: it
  // straddles the neighbouring bars by at most its
  // half-width, with its centre on their shared edge —
  // paint by design, bounded to exactly that straddle.
  if (kinds.has('chart-marker') && kinds.has('chart-bar')) {
    const mk = a.kind === 'chart-marker' ? a : b;
    const bar = mk === a ? b : a;
    if (mk.role === 'zero-marker') {
      const cx = mk.bbox.x + mk.bbox.w / 2;
      const onEdge = Math.abs(cx - bar.bbox.x) <= 0.5 + CLEARANCE_DUST
        || Math.abs(cx - (bar.bbox.x + bar.bbox.w)) <= 0.5 + CLEARANCE_DUST;
      if (onEdge && od.dx <= mk.bbox.w / 2 + 0.5 + CLEARANCE_DUST) return true;
    }
  }
  // L5: a hero-diagram node's own icon/title/sub/value is
  // contained in the glass node that backs it.
  if ((a.kind === 'diagram-node' && b.parent === a.id)
      || (b.kind === 'diagram-node' && a.parent === b.id)) {
    const node = a.kind === 'diagram-node' ? a : b;
    const inner = node === a ? b : a;
    if (inner.bbox.x >= node.bbox.x - CLEARANCE_DUST
        && inner.bbox.y >= node.bbox.y - CLEARANCE_DUST
        && inner.bbox.x + inner.bbox.w <= node.bbox.x + node.bbox.w + CLEARANCE_DUST
        && inner.bbox.y + inner.bbox.h <= node.bbox.y + node.bbox.h + CLEARANCE_DUST) {
      return true;
    }
  }
  return false;
}

export function assertRegistrationClearance(shotId, registration) {
  const parties = registration.filter(
    (r) => r.space === 'frame' && CLEARANCE_PARTIES.has(r.kind));
  for (let i = 0; i < parties.length; i++) {
    for (let j = i + 1; j < parties.length; j++) {
      const a = parties[i];
      const b = parties[j];
      if (a.kind === 'chart-marker' && b.kind === 'chart-marker') continue;
      if (a.frames && b.frames
          && (a.frames.to <= b.frames.from
              || b.frames.to <= a.frames.from)) continue;
      const od = clearanceOverlap(a, b);
      if (!od) continue;
      if (clearanceLegal(a, b, od)) continue;
      throw new LimitError(
        `${shotId}: registration clearance — ${a.kind}/${a.role} (${a.id}) `
        + `overlaps ${b.kind}/${b.role} (${b.id}) by `
        + `${round2(od.dx)}x${round2(od.dy)} px with no legal relation `
        + `(v2.11, H-2)`);
    }
  }
}

function buildMoneyFlow(shot, ctx, plot, L) {
  const { s } = ctx;
  const flow = shot.props.flow;
  const srcs = flow.sources;
  if (!Array.isArray(srcs) || srcs.length < L.min_sources || srcs.length > L.max_sources) {
    throw new LimitError(`${shot.shot_id}: MoneyFlow needs ${L.min_sources}..${L.max_sources} sources`);
  }
  let sum = 0;
  for (const [i, x] of srcs.entries()) {
    reqStr(shot, x.label, L.label_max_chars, `flow source ${i} label`);
    reqStr(shot, x.valueText, L.value_max_chars, `flow source ${i} valueText`);
    if (!(reqNum(shot, x.value, `flow source ${i} value`) > 0)) {
      throw new LimitError(`${shot.shot_id}: flow source ${i} value must be > 0`);
    }
    assertValueText(shot, x.value, x.valueText, `flow source ${i}`);
    sum += x.value;
  }
  const tgt = flow.target ?? {};
  reqStr(shot, tgt.label, L.target_max_chars, 'flow target label');
  reqStr(shot, tgt.valueText, L.value_max_chars, 'flow target valueText');
  reqNum(shot, tgt.value, 'flow target value');
  assertValueText(shot, tgt.value, tgt.valueText, 'flow target');
  // TOTALS INVARIANT (diagram-design Sankey grammar): what flows in
  // is what arrives. A declared target that does not equal the sum of
  // its sources is a false chart — unrepresentable, not a warning.
  const tol = L.totals_tolerance_frac * Math.max(1, Math.abs(tgt.value));
  if (Math.abs(sum - tgt.value) > tol) {
    throw new LimitError(`${shot.shot_id}: MoneyFlow totals invariant — sources sum ${sum} != target ${tgt.value}`);
  }
  const labelSize = L.label_font_px_at_1080 * s;
  const totalSize = L.total_font_px_at_1080 * s;
  let leftW = 0;
  for (const x of srcs) {
    leftW = Math.max(leftW,
      measureText(x.label, 'garamond400', labelSize) + 10 * s + measureText(x.valueText, 'garamond700', labelSize));
  }
  const rightW = Math.max(
    measureText(tgt.valueText, 'playfair900', totalSize),
    measureText(tgt.label, 'garamond700', labelSize),
  );
  const barW = 12 * s;
  const bandX0 = plot.x + leftW + 18 * s + barW;
  const bandX1 = plot.x + plot.w - rightW - 18 * s - barW;
  if (bandX1 - bandX0 < plot.w * 0.26) {
    throw new LimitError(`${shot.shot_id}: MoneyFlow bands squeezed — labels leave no room to flow`);
  }
  const gap = 10 * s;
  const colH = plot.h * 0.88;
  const scale = (colH - gap * (srcs.length - 1)) / sum;
  let sy = plot.y + (plot.h - colH) / 2;
  const tgtH = sum * scale;
  let ty = plot.y + plot.h / 2 - tgtH / 2;
  const nodes = [];
  const bands = [];
  const labels = [];
  const lh = labelSize * FONT_METRICS.garamond400.line_height;
  for (const [bi, x] of srcs.entries()) {
    const h = x.value * scale;
    const midX = (bandX0 + bandX1) / 2;
    const top = cubicPoints([bandX0, sy], [midX, sy], [midX, ty], [bandX1, ty]);
    const bot = cubicPoints([bandX1, ty + h], [midX, ty + h], [midX, sy + h], [bandX0, sy + h]);
    bands.push({ pts: [...top, ...bot], color: CH.flowCycle[bi % CH.flowCycle.length] });
    nodes.push({ x: round2(bandX0 - barW), y: round2(sy), w: round2(barW), h: round2(h), color: CH.muted });
    const midY = sy + h / 2 - lh / 2;
    const vw = measureText(x.valueText, 'garamond700', labelSize);
    labels.push(chartLabel(x.label, plot.x, midY, leftW - vw - 10 * s, 'garamond400', labelSize, CH.ink, 'right', 'node-label'));
    labels.push(chartLabel(x.valueText, plot.x + leftW - vw, midY, vw, 'garamond700', labelSize, CH.gold, 'left', 'value-label'));
    sy += h + gap;
    ty += h;
  }
  nodes.push({ x: round2(bandX1), y: round2(plot.y + plot.h / 2 - tgtH / 2), w: round2(barW), h: round2(tgtH), color: CH.gold });
  // A11 (fix-design v2): near-equal sources must read as
  // near-equal-or-labelled — every source carries a direct
  // value label here, so the gate is the refusal net for any
  // future label-less form.
  assertDistinguishable(shot, 'MoneyFlow source', srcs.map((x, i) => ({
    label: x.label, value: x.value, extentPx: nodes[i].h, hasLabel: true,
  })), s);
  const totalH = totalSize * FONT_METRICS.playfair900.line_height;
  const tgtLabelH = labelSize * FONT_METRICS.garamond700.line_height;
  const blockH = totalH + 8 * s + tgtLabelH;
  const by = plot.y + plot.h / 2 - blockH / 2;
  labels.push(chartLabel(tgt.valueText, bandX1 + barW + 18 * s, by, rightW, 'playfair900', totalSize, CH.gold, 'left', 'value-label'));
  labels.push(chartLabel(tgt.label, bandX1 + barW + 18 * s, by + totalH + 8 * s, rightW, 'garamond700', labelSize, CH.muted, 'left', 'node-label'));
  return { nodes, bands, labels };
}

function buildMoneyFlow2(shot, ctx, plot, L) {
  // MoneyFlow2 (fix-design v2 §3, M1/M2/M4): the successor.
  // Differences from MoneyFlow, and only these:
  //  - M4: a band's painted LENGTH encodes its value on the
  //    scale shared with the target (full span = target
  //    value): band i ends at bandX0 + value_i/target * span
  //    with a visible terminus tick; a hairline connector
  //    carries the eye from the terminus to the band's
  //    segment of the target node. Full-width flat slabs are
  //    gone from this template's paint.
  //  - M1/M2 (mechanism A1/A2): every node, band, connector
  //    and terminus carries its element's OWN binding window
  //    (win, frames) when the element is bound — paint locks
  //    to the anchor, not to the chart's single window or a
  //    stagger. Unbound elements carry win: null and paint on
  //    the chart window, exactly as the original.
  // Thickness still encodes value (as in MoneyFlow), the
  // totals invariant and label grammar are unchanged.
  const { s } = ctx;
  const flow = shot.props.flow;
  const srcs = flow.sources;
  if (!Array.isArray(srcs) || srcs.length < L.min_sources || srcs.length > L.max_sources) {
    throw new LimitError(`${shot.shot_id}: MoneyFlow2 needs ${L.min_sources}..${L.max_sources} sources`);
  }
  let sum = 0;
  for (const [i, x] of srcs.entries()) {
    reqStr(shot, x.label, L.label_max_chars, `flow source ${i} label`);
    reqStr(shot, x.valueText, L.value_max_chars, `flow source ${i} valueText`);
    if (!(reqNum(shot, x.value, `flow source ${i} value`) > 0)) {
      throw new LimitError(`${shot.shot_id}: flow source ${i} value must be > 0`);
    }
    assertValueText(shot, x.value, x.valueText, `flow source ${i}`);
    sum += x.value;
  }
  const tgt = flow.target ?? {};
  reqStr(shot, tgt.label, L.target_max_chars, 'flow target label');
  reqStr(shot, tgt.valueText, L.value_max_chars, 'flow target valueText');
  reqNum(shot, tgt.value, 'flow target value');
  assertValueText(shot, tgt.value, tgt.valueText, 'flow target');
  const tol = L.totals_tolerance_frac * Math.max(1, Math.abs(tgt.value));
  if (Math.abs(sum - tgt.value) > tol) {
    throw new LimitError(`${shot.shot_id}: MoneyFlow2 totals invariant — sources sum ${sum} != target ${tgt.value}`);
  }
  const winOf = (el, label) => {
    const b = mechBindingOf(shot, el, label);
    return b ? frames(ctx.fps, b.reveal[0], b.reveal[1]) : null;
  };
  const labelSize = L.label_font_px_at_1080 * s;
  const totalSize = L.total_font_px_at_1080 * s;
  let leftW = 0;
  for (const x of srcs) {
    leftW = Math.max(leftW,
      measureText(x.label, 'garamond400', labelSize) + 10 * s + measureText(x.valueText, 'garamond700', labelSize));
  }
  const rightW = Math.max(
    measureText(tgt.valueText, 'playfair900', totalSize),
    measureText(tgt.label, 'garamond700', labelSize),
  );
  const barW = 12 * s;
  const bandX0 = plot.x + leftW + 18 * s + barW;
  const bandX1 = plot.x + plot.w - rightW - 18 * s - barW;
  if (bandX1 - bandX0 < plot.w * 0.26) {
    throw new LimitError(`${shot.shot_id}: MoneyFlow2 bands squeezed — labels leave no room to flow`);
  }
  const gap = 10 * s;
  const colH = plot.h * 0.88;
  const scale = (colH - gap * (srcs.length - 1)) / sum;
  let sy = plot.y + (plot.h - colH) / 2;
  const tgtH = sum * scale;
  let ty = plot.y + plot.h / 2 - tgtH / 2;
  const nodes = [];
  const bands = [];
  const termini = [];
  const connectors = [];
  const labels = [];
  const lh = labelSize * FONT_METRICS.garamond400.line_height;
  for (const [bi, x] of srcs.entries()) {
    const h = x.value * scale;
    const win = winOf(x, `MoneyFlow2 element ${bi} (source)`);
    // M4: painted length on the target's scale.
    const termX = bandX0 + (x.value / tgt.value) * (bandX1 - bandX0);
    const midX = (bandX0 + termX) / 2;
    const top = cubicPoints([bandX0, sy], [midX, sy], [midX, ty], [termX, ty]);
    const bot = cubicPoints([termX, ty + h], [midX, ty + h], [midX, sy + h], [bandX0, sy + h]);
    bands.push({ pts: [...top, ...bot], color: CH.flowCycle[bi % CH.flowCycle.length], win, termX: round2(termX) });
    termini.push({ x: round2(termX), y: round2(ty), h: round2(h), win });
    connectors.push({
      x0: round2(termX), y0: round2(ty + h / 2),
      x1: round2(bandX1), y1: round2(ty + h / 2), win,
    });
    nodes.push({ x: round2(bandX0 - barW), y: round2(sy), w: round2(barW), h: round2(h), color: CH.muted, win });
    const midY = sy + h / 2 - lh / 2;
    const vw = measureText(x.valueText, 'garamond700', labelSize);
    labels.push(chartLabel(x.label, plot.x, midY, leftW - vw - 10 * s, 'garamond400', labelSize, CH.ink, 'right', 'node-label'));
    labels.push(chartLabel(x.valueText, plot.x + leftW - vw, midY, vw, 'garamond700', labelSize, CH.gold, 'left', 'value-label'));
    sy += h + gap;
    ty += h;
  }
  const tgtWin = winOf(tgt, `MoneyFlow2 element ${srcs.length} (target)`);
  nodes.push({ x: round2(bandX1), y: round2(plot.y + plot.h / 2 - tgtH / 2), w: round2(barW), h: round2(tgtH), color: CH.gold, win: tgtWin });
  assertDistinguishable(shot, 'MoneyFlow2 source', srcs.map((x, i) => ({
    label: x.label, value: x.value, extentPx: bands[i].termX - bandX0, hasLabel: true,
  })), s);
  const totalH = totalSize * FONT_METRICS.playfair900.line_height;
  const tgtLabelH = labelSize * FONT_METRICS.garamond700.line_height;
  // A4 (fix-design v2): a declared residual is SHOWN on
  // screen under the total — the viewer can check the
  // arithmetic. It joins the total's label block (entering
  // with it); chartLabel's own fit throws when the plate
  // has no room, which is the design's layout failure for
  // a residual that cannot be shown. (Found at the lab-2
  // screen, 2026-12-03: the declaration passed the
  // validator but nothing painted it.)
  const resid = flow.residual;
  let residH = 0;
  if (resid !== undefined && resid !== null) {
    reqStr(shot, resid.valueText, L.value_max_chars, 'flow residual valueText');
    residH = 10 * s + tgtLabelH;
  }
  const blockH = totalH + 8 * s + tgtLabelH + residH;
  const by = plot.y + plot.h / 2 - blockH / 2;
  labels.push(chartLabel(tgt.valueText, bandX1 + barW + 18 * s, by, rightW, 'playfair900', totalSize, CH.gold, 'left', 'value-label'));
  labels.push(chartLabel(tgt.label, bandX1 + barW + 18 * s, by + totalH + 8 * s, rightW, 'garamond700', labelSize, CH.muted, 'left', 'node-label'));
  if (residH) {
    labels.push(chartLabel(`${resid.valueText} RESIDUAL`, bandX1 + barW + 18 * s, by + totalH + 8 * s + tgtLabelH + 10 * s, rightW, 'garamond700', labelSize, CH.gold, 'left', 'value-label'));
  }
  return { nodes, bands, termini, connectors, labels };
}

function buildBarChart(shot, ctx, plot, L) {
  const { s } = ctx;
  const bars = shot.props.chart.bars;
  if (!Array.isArray(bars) || bars.length < L.min_bars || bars.length > L.max_bars) {
    throw new LimitError(`${shot.shot_id}: BarChart needs ${L.min_bars}..${L.max_bars} bars`);
  }
  let maxV = 0;
  for (const [i, b] of bars.entries()) {
    reqStr(shot, b.label, L.label_max_chars, `bar ${i} label`);
    reqStr(shot, b.valueText, L.value_max_chars, `bar ${i} valueText`);
    if (!(reqNum(shot, b.value, `bar ${i} value`) >= 0)) {
      throw new LimitError(`${shot.shot_id}: bar ${i} value must be >= 0 (signed bridges are WaterfallChart)`);
    }
    assertValueText(shot, b.value, b.valueText, `bar ${i}`);
    maxV = Math.max(maxV, b.value);
  }
  if (!(maxV > 0)) throw new LimitError(`${shot.shot_id}: BarChart of all-zero bars says nothing`);
  const hl = shot.props.chart.highlight;
  if (hl !== undefined && !bars.some((b) => b.label === hl)) {
    throw new LimitError(`${shot.shot_id}: BarChart highlight ${JSON.stringify(hl)} is not a bar label`);
  }
  const labelSize = L.label_font_px_at_1080 * s;
  const valueSize = L.value_font_px_at_1080 * s;
  const labelH = labelSize * FONT_METRICS.garamond400.line_height;
  const valueH = valueSize * FONT_METRICS.garamond700.line_height;
  const baseY = plot.y + plot.h - labelH - 8 * s;
  const topY = plot.y + valueH + 10 * s;
  const gap = 18 * s;
  const barW = (plot.w - gap * (bars.length + 1)) / bars.length;
  if (barW < 30 * s) throw new LimitError(`${shot.shot_id}: BarChart bars too narrow`);
  const rects = [];
  const labels = [];
  for (const [i, b] of bars.entries()) {
    const x = plot.x + gap + i * (barW + gap);
    const h = (b.value / maxV) * (baseY - topY);
    rects.push({ x: round2(x), y: round2(baseY - h), w: round2(barW), h: round2(h), color: b.label === hl ? CH.teal : CH.gold });
    const vw = measureText(b.valueText, 'garamond700', valueSize);
    if (vw > barW + gap) throw new LimitError(`${shot.shot_id}: bar ${i} valueText does not fit its slot`);
    labels.push(chartLabel(b.valueText, x + barW / 2 - vw / 2, baseY - h - valueH - 4 * s, vw, 'garamond700', valueSize, CH.ink, 'left', 'value-label'));
    const lf = fitText(b.label, { fontKey: 'garamond400', startSize: labelSize, minSize: G.essential_text_min_px_at_1080 * s, maxWidth: barW + gap, maxLines: 1 });
    labels.push(chartLabel(b.label, x + barW / 2 - lf.width / 2, baseY + 8 * s, lf.width, 'garamond400', lf.size, CH.muted, 'left', 'axis-label'));
  }
  return { rects, labels, baseline: { x0: round2(plot.x), x1: round2(plot.x + plot.w), y: round2(baseY) } };
}

function buildLineChart(shot, ctx, plot, L) {
  const { s } = ctx;
  const ptsIn = shot.props.chart.points;
  if (!Array.isArray(ptsIn) || ptsIn.length < L.min_points || ptsIn.length > L.max_points) {
    throw new LimitError(`${shot.shot_id}: LineChart needs ${L.min_points}..${L.max_points} points`);
  }
  for (const [i, p] of ptsIn.entries()) {
    reqStr(shot, p.label, L.label_max_chars, `point ${i} label`);
    reqNum(shot, p.value, `point ${i} value`);
    if (p.valueText !== undefined) {
      reqStr(shot, p.valueText, L.value_max_chars, `point ${i} valueText`);
      assertValueText(shot, p.value, p.valueText, `point ${i}`);
    }
  }
  const values = ptsIn.map((p) => p.value);
  const minV = Math.min(...values);
  const maxV = Math.max(...values);
  if (maxV === minV) throw new LimitError(`${shot.shot_id}: LineChart of a flat series says nothing — use NumberCard`);
  const peakI = values.indexOf(maxV);
  for (const i of new Set([0, peakI, ptsIn.length - 1])) {
    if (!ptsIn[i].valueText) {
      throw new LimitError(`${shot.shot_id}: LineChart point ${i} (first/peak/last) needs a valueText callout`);
    }
  }
  const labelSize = L.label_font_px_at_1080 * s;
  const valueSize = L.value_font_px_at_1080 * s;
  const labelH = labelSize * FONT_METRICS.garamond400.line_height;
  const valueH = valueSize * FONT_METRICS.garamond700.line_height;
  const axisY = plot.y + plot.h - labelH - 8 * s;
  const topY = plot.y + valueH + 12 * s;
  const padX = 14 * s;
  const stepX = (plot.w - 2 * padX) / (ptsIn.length - 1);
  const lo = minV - (maxV - minV) * 0.08;
  const hi = maxV + (maxV - minV) * 0.08;
  const pts = ptsIn.map((p, i) => [
    round2(plot.x + padX + i * stepX),
    round2(axisY - ((p.value - lo) / (hi - lo)) * (axisY - topY)),
  ]);
  const labels = [];
  for (const [i, p] of ptsIn.entries()) {
    const lw = measureText(p.label, 'garamond400', labelSize);
    if (lw > stepX) throw new LimitError(`${shot.shot_id}: point ${i} label does not fit its slot — thin the series`);
    labels.push(chartLabel(p.label, pts[i][0] - lw / 2, axisY + 8 * s, lw, 'garamond400', labelSize, CH.muted, 'left', 'axis-label'));
  }
  const callouts = [];
  // Callout placement (library v2.3, 2026-11-24): the renderer
  // draws each point's marker as an r=5.5 disc and parks the
  // travelling dot on the FINAL point as an r=10 ring (absolute
  // px, templates.tsx ChartEl). The v2.2 placement put a callout
  // box exactly 10*s above its point — at the final point that
  // is exactly the ring's radius: zero clearance, so E8_35's
  // "95" sat inside the endpoint ring (caught by the E8 cold
  // reviews). Placement is now edge-aware: candidates above,
  // below, then beside the point, each valid only if the box
  // lies fully inside the plot AND clears the point's disc
  // (ring r=10 on the last point, marker r=5.5 elsewhere) by
  // CALLOUT_CLEAR px; no valid candidate fails closed.
  //
  // v2.11 Batch 7 (item 32 + H-2): the disc radii are the
  // SHARED painted radii (chart.mjs MARKER_GEOMETRY — the
  // ring's painted reach is 11 px: r=10 plus half its 2 px
  // stroke; the old 10 understated it, and the radii no
  // longer scale with s because the paint does not), and
  // every candidate is additionally tested against ALL
  // points' discs and the axis labels — the two obstacle
  // classes the v2.3 algebra could not see.
  const CALLOUT_CLEAR = 4;
  const discs = pts.map(([cx, cy], j) => ({
    x: cx, y: cy, r: markerReach(j === pts.length - 1),
  }));
  const hitsDisc = (x, y, w) => discs.some((d) => !(
    x + w + CALLOUT_CLEAR <= d.x - d.r + 0.01 || d.x + d.r + CALLOUT_CLEAR <= x + 0.01
    || y + valueH + CALLOUT_CLEAR <= d.y - d.r + 0.01
    || d.y + d.r + CALLOUT_CLEAR <= y + 0.01));
  const hitsAxis = (x, y, w) => labels.some((lab) => !(
    x + w + CALLOUT_CLEAR <= lab.x + 0.01 || lab.x + lab.w + CALLOUT_CLEAR <= x + 0.01
    || y + valueH + CALLOUT_CLEAR <= lab.y + 0.01
    || lab.y + lab.h + CALLOUT_CLEAR <= y + 0.01));
  for (const i of new Set([0, peakI, ptsIn.length - 1])) {
    const vt = ptsIn[i].valueText;
    const vw = measureText(vt, 'garamond700', valueSize);
    const [px, py] = pts[i];
    const discR = markerReach(i === ptsIn.length - 1);
    const gap = discR + CALLOUT_CLEAR;
    const centeredX = Math.max(plot.x, Math.min(plot.x + plot.w - vw, px - vw / 2));
    const sideX = i === 0 ? px + gap : px - gap - vw;
    const candidates = [
      { x: centeredX, y: py - gap - valueH },   // above
      { x: centeredX, y: py + gap },            // below
      { x: sideX, y: py - valueH / 2 },         // beside (outward)
    ];
    const inside = (b) => b.x >= plot.x - 0.01 && b.y >= plot.y - 0.01
      && b.x + vw <= plot.x + plot.w + 0.01 && b.y + valueH <= plot.y + plot.h + 0.01;
    const pick = candidates.find((b) => inside(b)
      && !hitsDisc(b.x, b.y, vw) && !hitsAxis(b.x, b.y, vw));
    if (!pick) {
      throw new LimitError(`${shot.shot_id}: LineChart callout ${JSON.stringify(vt)} (point ${i}) cannot be placed clear of its marker inside the plot`);
    }
    callouts.push(chartLabel(vt, pick.x, pick.y, vw, 'garamond700', valueSize, CH.gold, 'left', 'callout'));
  }
  let length = 0;
  for (let i = 1; i < pts.length; i++) length += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  return { line: pts, length: round2(length), labels, callouts };
}

function buildDualLineChart(shot, ctx, plot, L) {
  // DualLineChart (v2.7 D2): exactly two series over one shared
  // label axis, on one shared value scale — the comparison IS
  // the chart. For two-series stories that are not endpoint
  // crossings (SlopeChart's job). Each series follows the
  // LineChart callout discipline (first/peak/last valueText,
  // edge-aware placement clear of its marker), and callouts
  // additionally clear every previously placed callout, so the
  // two series' numbers can never print over each other. Each
  // series is named at its final point (direct labelling, the
  // format's legend style).
  const { s } = ctx;
  const series = shot.props.chart.series;
  if (!Array.isArray(series) || series.length !== 2) {
    throw new LimitError(`${shot.shot_id}: DualLineChart needs exactly 2 series`);
  }
  const SERIES_COLORS = [CH.gold, CH.teal];
  for (const [si, ser] of series.entries()) {
    reqStr(shot, ser.name, L.label_max_chars, `series ${si} name`);
    const ptsIn = ser.points;
    if (!Array.isArray(ptsIn) || ptsIn.length < L.min_points || ptsIn.length > L.max_points) {
      throw new LimitError(`${shot.shot_id}: DualLineChart series ${si} needs ${L.min_points}..${L.max_points} points`);
    }
    for (const [i, p] of ptsIn.entries()) {
      reqStr(shot, p.label, L.label_max_chars, `series ${si} point ${i} label`);
      reqNum(shot, p.value, `series ${si} point ${i} value`);
      if (p.valueText !== undefined) {
        reqStr(shot, p.valueText, L.value_max_chars, `series ${si} point ${i} valueText`);
        assertValueText(shot, p.value, p.valueText, `series ${si} point ${i}`);
      }
    }
    const vals = ptsIn.map((p) => p.value);
    const peakI = vals.indexOf(Math.max(...vals));
    for (const i of new Set([0, peakI, ptsIn.length - 1])) {
      if (!ptsIn[i].valueText) {
        throw new LimitError(`${shot.shot_id}: DualLineChart series ${si} point ${i} (first/peak/last) needs a valueText callout`);
      }
    }
  }
  const labels0 = series[0].points.map((p) => p.label);
  if (JSON.stringify(labels0) !== JSON.stringify(series[1].points.map((p) => p.label))) {
    throw new LimitError(`${shot.shot_id}: DualLineChart series must share one label axis`);
  }
  const allVals = series.flatMap((ser) => ser.points.map((p) => p.value));
  const minV = Math.min(...allVals);
  const maxV = Math.max(...allVals);
  if (maxV === minV) throw new LimitError(`${shot.shot_id}: DualLineChart of two flat series says nothing`);
  const labelSize = L.label_font_px_at_1080 * s;
  const valueSize = L.value_font_px_at_1080 * s;
  const labelH = labelSize * FONT_METRICS.garamond400.line_height;
  const valueH = valueSize * FONT_METRICS.garamond700.line_height;
  const axisY = plot.y + plot.h - labelH - 8 * s;
  const topY = plot.y + valueH + 12 * s;
  const padX = 14 * s;
  const n = labels0.length;
  const stepX = (plot.w - 2 * padX) / (n - 1);
  const lo = minV - (maxV - minV) * 0.08;
  const hi = maxV + (maxV - minV) * 0.08;
  const yOf = (v) => axisY - ((v - lo) / (hi - lo)) * (axisY - topY);
  const labels = [];
  for (const [i, lab] of labels0.entries()) {
    const lw = measureText(lab, 'garamond400', labelSize);
    if (lw > stepX) throw new LimitError(`${shot.shot_id}: point ${i} label does not fit its slot — thin the series`);
    labels.push(chartLabel(lab, plot.x + padX + i * stepX - lw / 2, axisY + 8 * s, lw, 'garamond400', labelSize, CH.muted, 'left', 'axis-label'));
  }
  // (Placement state lived here until v2.11 Batch 7: the
  // joint re-search below owns it now — see items/assign.)
  // Every series' points, computed up front (v2.10, D4):
  // placement must see ALL point markers, not only the
  // series being placed — v2.9 tested callouts against
  // previously placed callout boxes only, so a callout could
  // be placed over the OTHER series' marker (the lab's S14:
  // the SPOT start dot painted over the FUTURES start
  // callout "$46.80", hiding its middle digits).
  const allPts = series.map((ser) => ser.points.map((p, i) => [
    round2(plot.x + padX + i * stepX),
    round2(yOf(p.value)),
  ]));
  const discs = allPts.flatMap((pts) => pts.map(([cx, cy], i) => ({
    x: cx, y: cy, r: markerReach(i === n - 1),
  })));
  // Separated = clear by the 4 px convention. Positions are
  // round2-quantized, so the comparison carries a 0.01
  // epsilon — a designed exact-4 clearance (a callout above
  // its own point sits at exactly discR + 4) must not flip
  // on float dust (347.96000000000004 vs 347.96).
  const hitsDisc = (x, y, w) => discs.some((d) => !(
    x + w + 4 <= d.x - d.r + 0.01 || d.x + d.r + 4 <= x + 0.01
    || y + valueH + 4 <= d.y - d.r + 0.01
    || d.y + d.r + 4 <= y + 0.01));
  // JOINT RE-SEARCH (v2.11 Batch 7, singleton 31): names
  // and callouts are placed by ONE search over all items,
  // replacing the sequential name-stagger-then-callouts
  // passes (and the v2.10 name-only stagger) whose verdict
  // depended on declaration order and on resolution: the
  // crash/recover repro threw at 1920x1080 in forward
  // order, built at 960x540, and built in reverse order.
  // Items are assigned in a CANONICAL order derived from
  // the data (anchor x, anchor y, text) — never from
  // series declaration order — and candidates in a
  // canonical preference order (least movement from the
  // item's canonical position, then y, then x), so the
  // same data produces the SAME assignment in any order.
  // Obstacles: every point disc at the SHARED painted
  // radii (chart.mjs MARKER_GEOMETRY — item 32: the
  // endpoint ring reaches 11 px, plain discs 5.5 px,
  // unscaled, because the paint is unscaled), every axis
  // label, and every already-assigned item, all under the
  // 4 px convention (+0.01 dust epsilon). No complete
  // assignment fails closed.
  const CALLOUT_CLEAR = 4;
  const calloutItems = [];
  const nameItems = [];
  series.forEach((ser, si) => {
    const pts = allPts[si];
    const peakI = ser.points.indexOf(ser.points.reduce((a, b) => (b.value > a.value ? b : a)));
    for (const i of new Set([0, peakI, n - 1])) {
      const vt = ser.points[i].valueText;
      const vw = measureText(vt, 'garamond700', valueSize);
      const [px, py] = pts[i];
      const gap = markerReach(i === n - 1) + CALLOUT_CLEAR;
      const centeredX = Math.max(plot.x, Math.min(plot.x + plot.w - vw, px - vw / 2));
      const sideX = i === 0 ? px + gap : px - gap - vw;
      calloutItems.push({
        kind: 'callout', si, i, text: vt, w: vw, h: valueH,
        anchorX: px, anchorY: py, cx: centeredX, sideX, py, gap,
        canonX: centeredX, canonY: py - gap - valueH,
      });
    }
    const nw = measureText(ser.name, 'garamond700', labelSize);
    const nx = pts[n - 1][0] - 18 * s - nw;
    nameItems.push({
      kind: 'name', si, i: n - 1, text: ser.name, w: nw, h: valueH,
      anchorX: pts[n - 1][0], anchorY: pts[n - 1][1],
      fixedX: nx, canonX: nx, canonY: pts[n - 1][1] - valueH / 2,
    });
  });
  const canonicalOrder = (a, b) => a.anchorX - b.anchorX
    || a.anchorY - b.anchorY
    || (a.text < b.text ? -1 : a.text > b.text ? 1 : 0);
  calloutItems.sort(canonicalOrder);
  nameItems.sort(canonicalOrder);
  const separated = (x, y, w, h, q) => (
    x + w + CALLOUT_CLEAR <= q.x + 0.01 || q.x + q.w + CALLOUT_CLEAR <= x + 0.01
    || y + h + CALLOUT_CLEAR <= q.y + 0.01 || q.y + q.h + CALLOUT_CLEAR <= y + 0.01);
  const hitsAxis = (x, y, w, h) => labels.some((lab) => !separated(x, y, w, h, lab));
  const insidePlot = (x, y, w, h) => x >= plot.x - 0.01 && y >= plot.y - 0.01
    && x + w <= plot.x + plot.w + 0.01 && y + h <= plot.y + plot.h + 0.01;
  const xOverlapSpan = (x, w, ox, ow) => x < ox + ow + CALLOUT_CLEAR
    && ox < x + w + CALLOUT_CLEAR;
  // Callout candidates (the brief's set): the three
  // canonical positions, plus flush above/below every
  // x-overlapping disc and axis label at the canonical x.
  // Callouts stay anchored to their point — a callout that
  // could wander the whole column would make genuinely
  // cornered data unrefusable, and a value number belongs
  // next to its point anyway.
  function candidatesFor(item) {
    const set = new Map();
    const add = (x, y) => {
      const rx = round2(x);
      const ry = round2(y);
      set.set(`${rx},${ry}`, { x: rx, y: ry });
    };
    add(item.cx, item.py - item.gap - item.h);       // above
    add(item.cx, item.py + item.gap);                // below
    // Stacked pair: two series ending at the same point
    // (D2 same-value-at-minimum) need one callout above
    // the other at 36px phone-floor heights — below and
    // beside both hit the axis labels there.
    add(item.cx, item.py - item.gap - 2 * item.h - CALLOUT_CLEAR);
    add(item.cx, item.py + item.gap + item.h + CALLOUT_CLEAR);
    add(item.sideX, item.py - item.h / 2);           // beside
    for (const d of discs) {
      if (xOverlapSpan(item.cx, item.w, d.x - d.r, 2 * d.r)) {
        add(item.cx, d.y - d.r - CALLOUT_CLEAR - item.h);
        add(item.cx, d.y + d.r + CALLOUT_CLEAR);
      }
    }
    for (const lab of labels) {
      if (xOverlapSpan(item.cx, item.w, lab.x, lab.w)) {
        add(item.cx, lab.y - CALLOUT_CLEAR - item.h);
        add(item.cx, lab.y + lab.h + CALLOUT_CLEAR);
      }
    }
    return [...set.values()].sort((a, b) =>
      (Math.abs(a.x - item.canonX) + Math.abs(a.y - item.canonY))
        - (Math.abs(b.x - item.canonX) + Math.abs(b.y - item.canonY))
      || a.y - b.y || a.x - b.x);
  }
  const assigned = new Map();
  const placedBoxes = [];
  let searchSteps = 0;
  const SEARCH_BUDGET = 500000;
  function assign(k) {
    if (k === calloutItems.length) return true;
    const item = calloutItems[k];
    for (const c of candidatesFor(item)) {
      if (++searchSteps > SEARCH_BUDGET) return false;
      if (!insidePlot(c.x, c.y, item.w, item.h)) continue;
      if (hitsDisc(c.x, c.y, item.w)) continue;
      if (hitsAxis(c.x, c.y, item.w, item.h)) continue;
      if (placedBoxes.some((q) => !separated(c.x, c.y, item.w, item.h, q))) continue;
      assigned.set(item, c);
      placedBoxes.push({ x: c.x, y: c.y, w: item.w, h: item.h });
      if (assign(k + 1)) return true;
      assigned.delete(item);
      placedBoxes.pop();
    }
    return false;
  }
  if (!assign(0)) {
    throw new LimitError(`${shot.shot_id}: DualLineChart names and callouts cannot be placed jointly clear of the markers, axis labels and each other inside the plot`);
  }
  // Name pair search: each name's x is fixed (the existing
  // rule: right edge 18*s left of the final point), so the
  // pair is a search over STATIC candidate y's per name —
  // the centred y, the plot edges, and flush above/below
  // every x-overlapping disc, axis label and callout
  // CANDIDATE position. (Flush positions around already
  // PLACED names are deliberately NOT candidates: each
  // placed name would mint a new escape slot above itself,
  // and the corner case this search exists to decide —
  // both series ending together at the axis floor — could
  // never refuse. Verified empirically: with dynamic
  // flushes, 14k+ hunted datasets produced no refusal.)
  // Feasibility is tested against the placed callouts,
  // the discs, the axis labels and the sibling's y; the
  // feasible pair with the least total movement wins
  // (canonical tie-break), so the verdict and the
  // geometry are declaration-order free.
  const calloutCandidateBoxes = calloutItems.flatMap((it) =>
    candidatesFor(it).map((c) => ({ x: c.x, y: c.y, w: it.w, h: it.h })));
  function nameCandidates(nm) {
    const set = new Set();
    const add = (y) => set.add(round2(Math.max(plot.y,
      Math.min(plot.y + plot.h - nm.h, y))));
    add(nm.canonY);
    add(plot.y);
    add(plot.y + plot.h - nm.h);
    for (const d of discs) {
      if (xOverlapSpan(nm.fixedX, nm.w, d.x - d.r, 2 * d.r)) {
        add(d.y - d.r - CALLOUT_CLEAR - nm.h);
        add(d.y + d.r + CALLOUT_CLEAR);
      }
    }
    for (const lab of labels) {
      if (xOverlapSpan(nm.fixedX, nm.w, lab.x, lab.w)) {
        add(lab.y - CALLOUT_CLEAR - nm.h);
        add(lab.y + lab.h + CALLOUT_CLEAR);
      }
    }
    for (const cb of calloutCandidateBoxes) {
      if (xOverlapSpan(nm.fixedX, nm.w, cb.x, cb.w)) {
        add(cb.y - CALLOUT_CLEAR - nm.h);
        add(cb.y + cb.h + CALLOUT_CLEAR);
      }
    }
    return [...set].sort((a, b) =>
      Math.abs(a - nm.canonY) - Math.abs(b - nm.canonY) || a - b);
  }
  function nameFeasible(nm, y, other) {
    if (!insidePlot(nm.fixedX, y, nm.w, nm.h)) return false;
    if (hitsDisc(nm.fixedX, y, nm.w)) return false;
    if (hitsAxis(nm.fixedX, y, nm.w, nm.h)) return false;
    if (placedBoxes.some((q) => !separated(nm.fixedX, y, nm.w, nm.h, q))) return false;
    if (other && !separated(nm.fixedX, y, nm.w, nm.h,
        { x: other.nm.fixedX, y: other.y, w: other.nm.w, h: other.nm.h })) return false;
    return true;
  }
  const [nmA, nmB] = nameItems;
  let bestPair = null;
  for (const ya of nameCandidates(nmA)) {
    if (!nameFeasible(nmA, ya, null)) continue;
    for (const yb of nameCandidates(nmB)) {
      if (!nameFeasible(nmB, yb, { nm: nmA, y: ya })) continue;
      const cost = Math.abs(ya - nmA.canonY) + Math.abs(yb - nmB.canonY);
      if (!bestPair || cost < bestPair.cost - 1e-9
          || (Math.abs(cost - bestPair.cost) <= 1e-9
              && (ya < bestPair.ya || (ya === bestPair.ya && yb < bestPair.yb)))) {
        bestPair = { ya, yb, cost };
      }
    }
  }
  if (!bestPair) {
    throw new LimitError(`${shot.shot_id}: DualLineChart series names cannot be placed jointly clear of the callouts, markers and axis labels inside the plot`);
  }
  assigned.set(nmA, { x: nmA.fixedX, y: bestPair.ya });
  assigned.set(nmB, { x: nmB.fixedX, y: bestPair.yb });
  const callouts = [];
  const outSeries = series.map((ser, si) => {
    const pts = allPts[si];
    const mine = [...calloutItems, ...nameItems].filter((it) => it.si === si)
      .sort((a, b) => (a.kind === b.kind ? a.i - b.i : a.kind === 'callout' ? -1 : 1));
    for (const it of mine) {
      const c = assigned.get(it);
      callouts.push(chartLabel(it.text, c.x, c.y, it.w,
        'garamond700', it.kind === 'name' ? labelSize : valueSize,
        SERIES_COLORS[si], 'left',
        it.kind === 'name' ? 'series-name' : 'callout'));
    }
    let length = 0;
    for (let i = 1; i < pts.length; i++) length += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    return { line: pts, length: round2(length), color: SERIES_COLORS[si], name: ser.name };
  });
  // Final clearance assertion (v2.10, D4; extended v2.11
  // Batch 7): every callout and name box must clear every
  // point disc, every other label box, and every axis
  // label under the same 4 px algebra the search uses.
  // The search constructs clearance; this assertion is
  // the fail-closed net behind it — a placement path that
  // ever lets a label onto a marker or an axis label
  // fails the build here instead of shipping the overlap
  // (the lab's S14 shipped exactly that at v2.9).
  // The net uses the placement algebra verbatim — the
  // same separated() predicate with its 0.01 dust epsilon
  // (a designed exact-4 clearance must not flip on float
  // dust: 460.22 + 36.54 + 4 = 500.75999... < 500.76).
  for (const b of callouts) {
    if (hitsDisc(b.x, b.y, b.w)) {
      throw new LimitError(`${shot.shot_id}: DualLineChart label ${JSON.stringify(b.text)} ends on a series marker — placement failed its own clearance rule (v2.10, D4)`);
    }
    for (const q of callouts) {
      if (q !== b && !separated(b.x, b.y, b.w, b.h, q)) {
        throw new LimitError(`${shot.shot_id}: DualLineChart labels ${JSON.stringify(b.text)} and ${JSON.stringify(q.text)} end overlapping — placement failed its own clearance rule (v2.10, D4)`);
      }
    }
    for (const lab of labels) {
      if (!separated(b.x, b.y, b.w, b.h, lab)) {
        throw new LimitError(`${shot.shot_id}: DualLineChart label ${JSON.stringify(b.text)} ends over axis label ${JSON.stringify(lab.text)} — placement failed its own clearance rule (v2.11, H-2)`);
      }
    }
  }
  return { series: outSeries, labels, callouts };
}

// lib-2.16 (owner-found on E14_35): the scaffold insets the
// plot by a FIXED 36·s per side, but DualLineChart2's first/
// last-point callouts and axis labels are CENTRED on their
// points — the label's own half-width was never reserved, so
// a start label sat flush against the plate's left edge
// (E14_35: first axis label crossed the edge by 5.77 px, the
// first callouts sat 36 px from it, the film's ink ~30 px).
// The reserve: the plot starts far enough inside the plate
// that the widest start-side label (first-point callouts,
// first axis label, endpoint marker reach), centred on the
// first point, still clears the plate edge by
// MECH.CHART_LABEL_PLATE_MARGIN_PX; same at the end side.
// Scoped to DualLineChart2 — the original and every other
// chart keep the scaffold's plot untouched (golden proof:
// all 26 golden manifests byte-identical).
function dualLineReservedPlot(shot, ctx, plot, plateBox, L, plateMarginPx = null) {
  const { s } = ctx;
  const chart = shot.props?.chart;
  const series = Array.isArray(chart?.series)
    ? chart.series
    : (Array.isArray(chart?.points)
      ? [{ points: chart.points }] : null);
  if (!series || !plateBox) return plot;
  const labelSize = L.label_font_px_at_1080 * s;
  const valueSize = L.value_font_px_at_1080 * s;
  const M = (plateMarginPx ?? MECH.CHART_LABEL_PLATE_MARGIN_PX) * s;
  const padX = 14 * s; // buildDualLineChart2's point inset
  const halfOf = (texts, fontKey, size) => Math.max(0,
    ...texts.filter((t) => typeof t === 'string' && t)
      .map((t) => measureText(t, fontKey, size) / 2));
  const firstOf = (get) => series.map((ser) => get(ser.points?.[0]));
  const lastOf = (get) => series.map(
    (ser) => get(ser.points?.[ser.points.length - 1]));
  const startHalf = Math.max(
    halfOf(firstOf((p) => p?.valueText), 'garamond700', valueSize),
    halfOf(firstOf((p) => p?.label), 'garamond400', labelSize),
    11); // endpoint marker reach (chart.mjs MARKER_GEOMETRY, unscaled)
  const endHalf = Math.max(
    halfOf(lastOf((p) => p?.valueText), 'garamond700', valueSize),
    halfOf(lastOf((p) => p?.label), 'garamond400', labelSize),
    11);
  // +0.5 px: the round2 quantization guard — plot, point and
  // label boxes are each round2'd, and the accumulated dust
  // (~0.015 px measured on E14_35's 'SEP 1893') must not eat
  // the margin the checker enforces.
  const needL = M + startHalf - padX + 0.5;
  const needR = M + endHalf - padX + 0.5;
  const extraL = Math.max(0, plateBox.x + needL - plot.x);
  const extraR = Math.max(0,
    (plot.x + plot.w) - (plateBox.x + plateBox.w - needR));
  if (extraL === 0 && extraR === 0) return plot;
  const out = {
    x: round2(plot.x + extraL), y: plot.y,
    w: round2(plot.w - extraL - extraR), h: plot.h,
  };
  if (out.w < 300 * s) {
    throw new LimitError(`${shot.shot_id}: DualLineChart2 label reserve leaves the plot too narrow (${Math.round(out.w)} px) — thin the series labels`);
  }
  return out;
}

function buildDualLineChart2(shot, ctx, plot, L) {
  // DualLineChart2 (fix-design v2 §3 successor of DualLineChart;
  // the v2.7 D2 design below is inherited verbatim, with two
  // successor-only changes: M6 — a series whose painted range
  // is flat (within one marker's reach) registers its OWN line
  // as an obstacle for its own name/callouts, so its labels
  // are placed off-line by the same joint solver; M5 — each
  // series carries its binding window and each callout its
  // draw-front fraction, so paint shows a callout when the
  // draw reaches its point (templates.tsx), never on the
  // shared late fade.
  // DualLineChart2 (v2.7 D2): exactly two series over one shared
  // label axis, on one shared value scale — the comparison IS
  // the chart. For two-series stories that are not endpoint
  // crossings (SlopeChart's job). Each series follows the
  // LineChart callout discipline (first/peak/last valueText,
  // edge-aware placement clear of its marker), and callouts
  // additionally clear every previously placed callout, so the
  // two series' numbers can never print over each other. Each
  // series is named at its final point (direct labelling, the
  // format's legend style).
  const { s } = ctx;
  const series = shot.props.chart.series;
  if (!Array.isArray(series) || series.length !== 2) {
    throw new LimitError(`${shot.shot_id}: DualLineChart2 needs exactly 2 series`);
  }
  const SERIES_COLORS = [CH.gold, CH.teal];
  for (const [si, ser] of series.entries()) {
    reqStr(shot, ser.name, L.label_max_chars, `series ${si} name`);
    const ptsIn = ser.points;
    if (!Array.isArray(ptsIn) || ptsIn.length < L.min_points || ptsIn.length > L.max_points) {
      throw new LimitError(`${shot.shot_id}: DualLineChart2 series ${si} needs ${L.min_points}..${L.max_points} points`);
    }
    for (const [i, p] of ptsIn.entries()) {
      reqStr(shot, p.label, L.label_max_chars, `series ${si} point ${i} label`);
      reqNum(shot, p.value, `series ${si} point ${i} value`);
      if (p.valueText !== undefined) {
        reqStr(shot, p.valueText, L.value_max_chars, `series ${si} point ${i} valueText`);
        assertValueText(shot, p.value, p.valueText, `series ${si} point ${i}`);
      }
    }
    const vals = ptsIn.map((p) => p.value);
    const peakI = vals.indexOf(Math.max(...vals));
    for (const i of new Set([0, peakI, ptsIn.length - 1])) {
      if (!ptsIn[i].valueText) {
        throw new LimitError(`${shot.shot_id}: DualLineChart2 series ${si} point ${i} (first/peak/last) needs a valueText callout`);
      }
    }
  }
  const labels0 = series[0].points.map((p) => p.label);
  if (JSON.stringify(labels0) !== JSON.stringify(series[1].points.map((p) => p.label))) {
    throw new LimitError(`${shot.shot_id}: DualLineChart2 series must share one label axis`);
  }
  const allVals = series.flatMap((ser) => ser.points.map((p) => p.value));
  const minV = Math.min(...allVals);
  const maxV = Math.max(...allVals);
  if (maxV === minV) throw new LimitError(`${shot.shot_id}: DualLineChart2 of two flat series says nothing`);
  const labelSize = L.label_font_px_at_1080 * s;
  const valueSize = L.value_font_px_at_1080 * s;
  const labelH = labelSize * FONT_METRICS.garamond400.line_height;
  const valueH = valueSize * FONT_METRICS.garamond700.line_height;
  const axisY = plot.y + plot.h - labelH - 8 * s;
  const topY = plot.y + valueH + 12 * s;
  const padX = 14 * s;
  const n = labels0.length;
  const stepX = (plot.w - 2 * padX) / (n - 1);
  const lo = minV - (maxV - minV) * 0.08;
  const hi = maxV + (maxV - minV) * 0.08;
  const yOf = (v) => axisY - ((v - lo) / (hi - lo)) * (axisY - topY);
  const labels = [];
  for (const [i, lab] of labels0.entries()) {
    const lw = measureText(lab, 'garamond400', labelSize);
    if (lw > stepX) throw new LimitError(`${shot.shot_id}: point ${i} label does not fit its slot — thin the series`);
    labels.push(chartLabel(lab, plot.x + padX + i * stepX - lw / 2, axisY + 8 * s, lw, 'garamond400', labelSize, CH.muted, 'left', 'axis-label'));
  }
  // (Placement state lived here until v2.11 Batch 7: the
  // joint re-search below owns it now — see items/assign.)
  // Every series' points, computed up front (v2.10, D4):
  // placement must see ALL point markers, not only the
  // series being placed — v2.9 tested callouts against
  // previously placed callout boxes only, so a callout could
  // be placed over the OTHER series' marker (the lab's S14:
  // the SPOT start dot painted over the FUTURES start
  // callout "$46.80", hiding its middle digits).
  const allPts = series.map((ser) => ser.points.map((p, i) => [
    round2(plot.x + padX + i * stepX),
    round2(yOf(p.value)),
  ]));
  const discs = allPts.flatMap((pts) => pts.map(([cx, cy], i) => ({
    x: cx, y: cy, r: markerReach(i === n - 1),
  })));
  // Separated = clear by the 4 px convention. Positions are
  // round2-quantized, so the comparison carries a 0.01
  // epsilon — a designed exact-4 clearance (a callout above
  // its own point sits at exactly discR + 4) must not flip
  // on float dust (347.96000000000004 vs 347.96).
  // M6 (successor only): a series whose painted vertical
  // range stays within one marker's reach is FLAT — its own
  // line becomes an obstacle for its own labels, which the
  // joint solver then places off-line (above/below) instead
  // of on the line (the LAB_03 $100M / FULL specimen).
  const FLAT_PAINTED_RANGE_PX = 24;
  const ownLineBoxes = series.map((ser, si) => {
    const vals = ser.points.map((q) => q.value);
    const rangePx = ((Math.max(...vals) - Math.min(...vals)) / (hi - lo)) * (axisY - topY);
    if (!(rangePx < FLAT_PAINTED_RANGE_PX * s)) return [];
    const pts = allPts[si];
    const boxes = [];
    for (let i = 1; i < pts.length; i++) {
      boxes.push({
        x: Math.min(pts[i - 1][0], pts[i][0]),
        y: Math.min(pts[i - 1][1], pts[i][1]) - 2 * s,
        w: Math.abs(pts[i][0] - pts[i - 1][0]),
        h: Math.abs(pts[i][1] - pts[i - 1][1]) + 4 * s,
      });
    }
    return boxes;
  });
  const ownLineHit = (si, x, y, w, h) => (ownLineBoxes[si] || []).some((q) => (
    x + w + CALLOUT_CLEAR <= q.x + 0.01 || q.x + q.w + CALLOUT_CLEAR <= x + 0.01
    || y + h + CALLOUT_CLEAR <= q.y + 0.01 || q.y + q.h + CALLOUT_CLEAR <= y + 0.01) === false);
  const hitsDisc = (x, y, w) => discs.some((d) => !(
    x + w + 4 <= d.x - d.r + 0.01 || d.x + d.r + 4 <= x + 0.01
    || y + valueH + 4 <= d.y - d.r + 0.01
    || d.y + d.r + 4 <= y + 0.01));
  // JOINT RE-SEARCH (v2.11 Batch 7, singleton 31): names
  // and callouts are placed by ONE search over all items,
  // replacing the sequential name-stagger-then-callouts
  // passes (and the v2.10 name-only stagger) whose verdict
  // depended on declaration order and on resolution: the
  // crash/recover repro threw at 1920x1080 in forward
  // order, built at 960x540, and built in reverse order.
  // Items are assigned in a CANONICAL order derived from
  // the data (anchor x, anchor y, text) — never from
  // series declaration order — and candidates in a
  // canonical preference order (least movement from the
  // item's canonical position, then y, then x), so the
  // same data produces the SAME assignment in any order.
  // Obstacles: every point disc at the SHARED painted
  // radii (chart.mjs MARKER_GEOMETRY — item 32: the
  // endpoint ring reaches 11 px, plain discs 5.5 px,
  // unscaled, because the paint is unscaled), every axis
  // label, and every already-assigned item, all under the
  // 4 px convention (+0.01 dust epsilon). No complete
  // assignment fails closed.
  const CALLOUT_CLEAR = 4;
  const calloutItems = [];
  const nameItems = [];
  series.forEach((ser, si) => {
    const pts = allPts[si];
    const peakI = ser.points.indexOf(ser.points.reduce((a, b) => (b.value > a.value ? b : a)));
    for (const i of new Set([0, peakI, n - 1])) {
      const vt = ser.points[i].valueText;
      const vw = measureText(vt, 'garamond700', valueSize);
      const [px, py] = pts[i];
      const gap = markerReach(i === n - 1) + CALLOUT_CLEAR;
      const centeredX = Math.max(plot.x, Math.min(plot.x + plot.w - vw, px - vw / 2));
      const sideX = i === 0 ? px + gap : px - gap - vw;
      calloutItems.push({
        kind: 'callout', si, i, text: vt, w: vw, h: valueH,
        anchorX: px, anchorY: py, cx: centeredX, sideX, py, gap,
        canonX: centeredX, canonY: py - gap - valueH,
      });
    }
    const nw = measureText(ser.name, 'garamond700', labelSize);
    const nx = pts[n - 1][0] - 18 * s - nw;
    nameItems.push({
      kind: 'name', si, i: n - 1, text: ser.name, w: nw, h: valueH,
      anchorX: pts[n - 1][0], anchorY: pts[n - 1][1],
      fixedX: nx, canonX: nx, canonY: pts[n - 1][1] - valueH / 2,
    });
  });
  const canonicalOrder = (a, b) => a.anchorX - b.anchorX
    || a.anchorY - b.anchorY
    || (a.text < b.text ? -1 : a.text > b.text ? 1 : 0);
  calloutItems.sort(canonicalOrder);
  nameItems.sort(canonicalOrder);
  const separated = (x, y, w, h, q) => (
    x + w + CALLOUT_CLEAR <= q.x + 0.01 || q.x + q.w + CALLOUT_CLEAR <= x + 0.01
    || y + h + CALLOUT_CLEAR <= q.y + 0.01 || q.y + q.h + CALLOUT_CLEAR <= y + 0.01);
  const hitsAxis = (x, y, w, h) => labels.some((lab) => !separated(x, y, w, h, lab));
  const insidePlot = (x, y, w, h) => x >= plot.x - 0.01 && y >= plot.y - 0.01
    && x + w <= plot.x + plot.w + 0.01 && y + h <= plot.y + plot.h + 0.01;
  const xOverlapSpan = (x, w, ox, ow) => x < ox + ow + CALLOUT_CLEAR
    && ox < x + w + CALLOUT_CLEAR;
  // Callout candidates (the brief's set): the three
  // canonical positions, plus flush above/below every
  // x-overlapping disc and axis label at the canonical x.
  // Callouts stay anchored to their point — a callout that
  // could wander the whole column would make genuinely
  // cornered data unrefusable, and a value number belongs
  // next to its point anyway.
  function candidatesFor(item) {
    const set = new Map();
    const add = (x, y) => {
      const rx = round2(x);
      const ry = round2(y);
      set.set(`${rx},${ry}`, { x: rx, y: ry });
    };
    add(item.cx, item.py - item.gap - item.h);       // above
    add(item.cx, item.py + item.gap);                // below
    // Stacked pair: two series ending at the same point
    // (D2 same-value-at-minimum) need one callout above
    // the other at 36px phone-floor heights — below and
    // beside both hit the axis labels there.
    add(item.cx, item.py - item.gap - 2 * item.h - CALLOUT_CLEAR);
    add(item.cx, item.py + item.gap + item.h + CALLOUT_CLEAR);
    add(item.sideX, item.py - item.h / 2);           // beside
    for (const d of discs) {
      if (xOverlapSpan(item.cx, item.w, d.x - d.r, 2 * d.r)) {
        add(item.cx, d.y - d.r - CALLOUT_CLEAR - item.h);
        add(item.cx, d.y + d.r + CALLOUT_CLEAR);
      }
    }
    for (const lab of labels) {
      if (xOverlapSpan(item.cx, item.w, lab.x, lab.w)) {
        add(item.cx, lab.y - CALLOUT_CLEAR - item.h);
        add(item.cx, lab.y + lab.h + CALLOUT_CLEAR);
      }
    }
    return [...set.values()].sort((a, b) =>
      (Math.abs(a.x - item.canonX) + Math.abs(a.y - item.canonY))
        - (Math.abs(b.x - item.canonX) + Math.abs(b.y - item.canonY))
      || a.y - b.y || a.x - b.x);
  }
  const assigned = new Map();
  const placedBoxes = [];
  let searchSteps = 0;
  const SEARCH_BUDGET = 500000;
  function assign(k) {
    if (k === calloutItems.length) return true;
    const item = calloutItems[k];
    for (const c of candidatesFor(item)) {
      if (++searchSteps > SEARCH_BUDGET) return false;
      if (!insidePlot(c.x, c.y, item.w, item.h)) continue;
      if (hitsDisc(c.x, c.y, item.w)) continue;
      if (ownLineHit(item.si, c.x, c.y, item.w, item.h)) continue;
      if (hitsAxis(c.x, c.y, item.w, item.h)) continue;
      if (placedBoxes.some((q) => !separated(c.x, c.y, item.w, item.h, q))) continue;
      assigned.set(item, c);
      placedBoxes.push({ x: c.x, y: c.y, w: item.w, h: item.h });
      if (assign(k + 1)) return true;
      assigned.delete(item);
      placedBoxes.pop();
    }
    return false;
  }
  if (!assign(0)) {
    throw new LimitError(`${shot.shot_id}: DualLineChart2 names and callouts cannot be placed jointly clear of the markers, axis labels and each other inside the plot`);
  }
  // Name pair search: each name's x is fixed (the existing
  // rule: right edge 18*s left of the final point), so the
  // pair is a search over STATIC candidate y's per name —
  // the centred y, the plot edges, and flush above/below
  // every x-overlapping disc, axis label and callout
  // CANDIDATE position. (Flush positions around already
  // PLACED names are deliberately NOT candidates: each
  // placed name would mint a new escape slot above itself,
  // and the corner case this search exists to decide —
  // both series ending together at the axis floor — could
  // never refuse. Verified empirically: with dynamic
  // flushes, 14k+ hunted datasets produced no refusal.)
  // Feasibility is tested against the placed callouts,
  // the discs, the axis labels and the sibling's y; the
  // feasible pair with the least total movement wins
  // (canonical tie-break), so the verdict and the
  // geometry are declaration-order free.
  const calloutCandidateBoxes = calloutItems.flatMap((it) =>
    candidatesFor(it).map((c) => ({ x: c.x, y: c.y, w: it.w, h: it.h })));
  function nameCandidates(nm) {
    const set = new Set();
    const add = (y) => set.add(round2(Math.max(plot.y,
      Math.min(plot.y + plot.h - nm.h, y))));
    add(nm.canonY);
    add(plot.y);
    add(plot.y + plot.h - nm.h);
    for (const d of discs) {
      if (xOverlapSpan(nm.fixedX, nm.w, d.x - d.r, 2 * d.r)) {
        add(d.y - d.r - CALLOUT_CLEAR - nm.h);
        add(d.y + d.r + CALLOUT_CLEAR);
      }
    }
    for (const lab of labels) {
      if (xOverlapSpan(nm.fixedX, nm.w, lab.x, lab.w)) {
        add(lab.y - CALLOUT_CLEAR - nm.h);
        add(lab.y + lab.h + CALLOUT_CLEAR);
      }
    }
    for (const cb of calloutCandidateBoxes) {
      if (xOverlapSpan(nm.fixedX, nm.w, cb.x, cb.w)) {
        add(cb.y - CALLOUT_CLEAR - nm.h);
        add(cb.y + cb.h + CALLOUT_CLEAR);
      }
    }
    return [...set].sort((a, b) =>
      Math.abs(a - nm.canonY) - Math.abs(b - nm.canonY) || a - b);
  }
  function nameFeasible(nm, y, other) {
    if (!insidePlot(nm.fixedX, y, nm.w, nm.h)) return false;
    if (hitsDisc(nm.fixedX, y, nm.w)) return false;
    if (ownLineHit(nm.si, nm.fixedX, y, nm.w, nm.h)) return false;
    if (hitsAxis(nm.fixedX, y, nm.w, nm.h)) return false;
    if (placedBoxes.some((q) => !separated(nm.fixedX, y, nm.w, nm.h, q))) return false;
    if (other && !separated(nm.fixedX, y, nm.w, nm.h,
        { x: other.nm.fixedX, y: other.y, w: other.nm.w, h: other.nm.h })) return false;
    return true;
  }
  const [nmA, nmB] = nameItems;
  let bestPair = null;
  for (const ya of nameCandidates(nmA)) {
    if (!nameFeasible(nmA, ya, null)) continue;
    for (const yb of nameCandidates(nmB)) {
      if (!nameFeasible(nmB, yb, { nm: nmA, y: ya })) continue;
      const cost = Math.abs(ya - nmA.canonY) + Math.abs(yb - nmB.canonY);
      if (!bestPair || cost < bestPair.cost - 1e-9
          || (Math.abs(cost - bestPair.cost) <= 1e-9
              && (ya < bestPair.ya || (ya === bestPair.ya && yb < bestPair.yb)))) {
        bestPair = { ya, yb, cost };
      }
    }
  }
  if (!bestPair) {
    throw new LimitError(`${shot.shot_id}: DualLineChart2 series names cannot be placed jointly clear of the callouts, markers and axis labels inside the plot`);
  }
  assigned.set(nmA, { x: nmA.fixedX, y: bestPair.ya });
  assigned.set(nmB, { x: nmB.fixedX, y: bestPair.yb });
  const callouts = [];
  const outSeries = series.map((ser, si) => {
    const pts = allPts[si];
    const mine = [...calloutItems, ...nameItems].filter((it) => it.si === si)
      .sort((a, b) => (a.kind === b.kind ? a.i - b.i : a.kind === 'callout' ? -1 : 1));
    for (const it of mine) {
      const c = assigned.get(it);
      const lab = chartLabel(it.text, c.x, c.y, it.w,
        'garamond700', it.kind === 'name' ? labelSize : valueSize,
        SERIES_COLORS[si], 'left',
        it.kind === 'name' ? 'series-name' : 'callout');
      // M5: the callout is a child of its point — paint shows
      // it when this series' draw front passes the point's
      // fraction of the series' total length.
      let acc = 0;
      const cum = [0];
      for (let i = 1; i < pts.length; i++) {
        acc += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
        cum.push(acc);
      }
      lab.dl2 = { si, i: it.i, kind: it.kind, frontFrac: acc > 0 ? round2(cum[it.i] / acc) : 0 };
      callouts.push(lab);
    }
    let length = 0;
    for (let i = 1; i < pts.length; i++) length += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    const serBinding = mechBindingOf(shot, ser, `DualLineChart2 element ${si} (series)`);
    return { line: pts, length: round2(length), color: SERIES_COLORS[si], name: ser.name, win: serBinding ? frames(ctx.fps, serBinding.reveal[0], serBinding.reveal[1]) : null };
  });
  // Final clearance assertion (v2.10, D4; extended v2.11
  // Batch 7): every callout and name box must clear every
  // point disc, every other label box, and every axis
  // label under the same 4 px algebra the search uses.
  // The search constructs clearance; this assertion is
  // the fail-closed net behind it — a placement path that
  // ever lets a label onto a marker or an axis label
  // fails the build here instead of shipping the overlap
  // (the lab's S14 shipped exactly that at v2.9).
  // The net uses the placement algebra verbatim — the
  // same separated() predicate with its 0.01 dust epsilon
  // (a designed exact-4 clearance must not flip on float
  // dust: 460.22 + 36.54 + 4 = 500.75999... < 500.76).
  for (const b of callouts) {
    if (b.dl2 && ownLineHit(b.dl2.si, b.x, b.y, b.w, b.h)) {
      throw new LimitError(`${shot.shot_id}: DualLineChart2 label ${JSON.stringify(b.text)} ends on its own flat series line — placement failed the M6 obstacle rule (fix-design v2)`);
    }
    if (hitsDisc(b.x, b.y, b.w)) {
      throw new LimitError(`${shot.shot_id}: DualLineChart2 label ${JSON.stringify(b.text)} ends on a series marker — placement failed its own clearance rule (v2.10, D4)`);
    }
    for (const q of callouts) {
      if (q !== b && !separated(b.x, b.y, b.w, b.h, q)) {
        throw new LimitError(`${shot.shot_id}: DualLineChart2 labels ${JSON.stringify(b.text)} and ${JSON.stringify(q.text)} end overlapping — placement failed its own clearance rule (v2.10, D4)`);
      }
    }
    for (const lab of labels) {
      if (!separated(b.x, b.y, b.w, b.h, lab)) {
        throw new LimitError(`${shot.shot_id}: DualLineChart2 label ${JSON.stringify(b.text)} ends over axis label ${JSON.stringify(lab.text)} — placement failed its own clearance rule (v2.11, H-2)`);
      }
    }
  }
  return { series: outSeries, labels, callouts };
}

function buildWaterfall(shot, ctx, plot, L) {
  const { s } = ctx;
  const c = shot.props.chart;
  const start = c.start ?? {};
  reqStr(shot, start.label, L.label_max_chars, 'waterfall start label');
  reqStr(shot, start.valueText, L.value_max_chars, 'waterfall start valueText');
  reqNum(shot, start.value, 'waterfall start value');
  assertValueText(shot, start.value, start.valueText, 'waterfall start');
  const steps = c.steps;
  if (!Array.isArray(steps) || steps.length < 1 || steps.length > L.max_steps) {
    throw new LimitError(`${shot.shot_id}: WaterfallChart needs 1..${L.max_steps} steps`);
  }
  for (const [i, st] of steps.entries()) {
    reqStr(shot, st.label, L.label_max_chars, `waterfall step ${i} label`);
    reqStr(shot, st.valueText, L.value_max_chars, `waterfall step ${i} valueText`);
    reqNum(shot, st.value, `waterfall step ${i} value`);
    assertValueText(shot, st.value, st.valueText, `waterfall step ${i}`);
  }
  let end = start.value + steps.reduce((a, st) => a + st.value, 0);
  let total = null;
  if (c.total) {
    reqStr(shot, c.total.label, L.label_max_chars, 'waterfall total label');
    reqStr(shot, c.total.valueText, L.value_max_chars, 'waterfall total valueText');
    reqNum(shot, c.total.value, 'waterfall total value');
    assertValueText(shot, c.total.value, c.total.valueText, 'waterfall total');
    // BRIDGE INVARIANT: start + steps must land exactly on the
    // declared total — a bridge that does not close is a false chart.
    const tol = L.totals_tolerance_frac * Math.max(1, Math.abs(c.total.value));
    if (Math.abs(end - c.total.value) > tol) {
      throw new LimitError(`${shot.shot_id}: WaterfallChart bridge does not close — start + steps = ${end}, total says ${c.total.value}`);
    }
    total = c.total;
    end = c.total.value;
  }
  const cols = [
    { label: start.label, valueText: start.valueText, from: 0, to: start.value, color: CH.gold },
    ...steps.map((st, i) => {
      const from = start.value + steps.slice(0, i).reduce((a, x) => a + x.value, 0);
      return { label: st.label, valueText: st.valueText, from, to: from + st.value, color: st.value >= 0 ? CH.teal : CH.rust };
    }),
    ...(total ? [{ label: total.label, valueText: total.valueText, from: 0, to: total.value, color: CH.gold }] : []),
  ];
  const labelSize = L.label_font_px_at_1080 * s;
  const valueSize = L.value_font_px_at_1080 * s;
  const labelH = labelSize * FONT_METRICS.garamond400.line_height;
  const valueH = valueSize * FONT_METRICS.garamond700.line_height;
  const baseBottom = plot.y + plot.h - labelH - 8 * s;
  const topY = plot.y + valueH + 12 * s;
  let lo = 0;
  let hi = 0;
  for (const col of cols) { lo = Math.min(lo, col.from, col.to); hi = Math.max(hi, col.from, col.to); }
  const span = (hi - lo) || 1;
  lo -= span * 0.06;
  hi += span * 0.06;
  const y = (v) => baseBottom - ((v - lo) / (hi - lo)) * (baseBottom - topY);
  const gap = 16 * s;
  const colW = (plot.w - gap * (cols.length + 1)) / cols.length;
  if (colW < 30 * s) throw new LimitError(`${shot.shot_id}: WaterfallChart columns too narrow`);
  const rects = [];
  const connectors = [];
  const labels = [];
  for (const [i, col] of cols.entries()) {
    const x = plot.x + gap + i * (colW + gap);
    const yTop = y(Math.max(col.from, col.to));
    const yBot = y(Math.min(col.from, col.to));
    rects.push({ x: round2(x), y: round2(yTop), w: round2(colW), h: round2(Math.max(2 * s, yBot - yTop)), color: col.color });
    if (i > 0) {
      connectors.push({ x0: round2(x - gap), y0: round2(y(cols[i - 1].to)), x1: round2(x), y1: round2(y(cols[i - 1].to)) });
    }
    const vw = measureText(col.valueText, 'garamond700', valueSize);
    if (vw > colW + gap) throw new LimitError(`${shot.shot_id}: waterfall column ${i} valueText does not fit its slot`);
    labels.push(chartLabel(col.valueText, x + colW / 2 - vw / 2, yTop - valueH - 4 * s, vw, 'garamond700', valueSize, CH.ink, 'left', 'value-label'));
    const lf = fitText(col.label, { fontKey: 'garamond400', startSize: labelSize, minSize: G.essential_text_min_px_at_1080 * s, maxWidth: colW + gap, maxLines: 1 });
    labels.push(chartLabel(col.label, x + colW / 2 - lf.width / 2, baseBottom + 8 * s, lf.width, 'garamond400', lf.size, CH.muted, 'left', 'axis-label'));
  }
  // A11 (fix-design v2): near-equal columns — every column
  // carries a direct value label, so the gate is the refusal
  // net for any future label-less form.
  assertDistinguishable(shot, 'WaterfallChart column', cols.map((col, i) => ({
    label: col.label, value: col.to - col.from, extentPx: rects[i].h, hasLabel: true,
  })), s);
  return { rects, connectors, labels, zeroY: round2(y(0)) };
}

function buildWaterfall2(shot, ctx, plot, L) {
  // WaterfallChart2 (fix-design v2 §3): buildWaterfall's
  // geometry and bridge invariant verbatim plus the S4
  // column discipline below; connectors carry the index
  // of the column they lead into (the painter ties each
  // bridge to its own column's growth).
  const { s } = ctx;
  const c = shot.props.chart;
  const start = c.start ?? {};
  reqStr(shot, start.label, L.label_max_chars, 'waterfall start label');
  reqStr(shot, start.valueText, L.value_max_chars, 'waterfall start valueText');
  reqNum(shot, start.value, 'waterfall start value');
  assertValueText(shot, start.value, start.valueText, 'waterfall start');
  const steps = c.steps;
  if (!Array.isArray(steps) || steps.length < 1 || steps.length > L.max_steps) {
    throw new LimitError(`${shot.shot_id}: WaterfallChart2 needs 1..${L.max_steps} steps`);
  }
  for (const [i, st] of steps.entries()) {
    reqStr(shot, st.label, L.label_max_chars, `waterfall step ${i} label`);
    reqStr(shot, st.valueText, L.value_max_chars, `waterfall step ${i} valueText`);
    reqNum(shot, st.value, `waterfall step ${i} value`);
    assertValueText(shot, st.value, st.valueText, `waterfall step ${i}`);
  }
  let end = start.value + steps.reduce((a, st) => a + st.value, 0);
  let total = null;
  if (c.total) {
    reqStr(shot, c.total.label, L.label_max_chars, 'waterfall total label');
    reqStr(shot, c.total.valueText, L.value_max_chars, 'waterfall total valueText');
    reqNum(shot, c.total.value, 'waterfall total value');
    assertValueText(shot, c.total.value, c.total.valueText, 'waterfall total');
    // BRIDGE INVARIANT: start + steps must land exactly on the
    // declared total — a bridge that does not close is a false chart.
    const tol = L.totals_tolerance_frac * Math.max(1, Math.abs(c.total.value));
    if (Math.abs(end - c.total.value) > tol) {
      throw new LimitError(`${shot.shot_id}: WaterfallChart2 bridge does not close — start + steps = ${end}, total says ${c.total.value}`);
    }
    total = c.total;
    end = c.total.value;
  }
  const cols = [
    { label: start.label, valueText: start.valueText, from: 0, to: start.value, color: CH.gold },
    ...steps.map((st, i) => {
      const from = start.value + steps.slice(0, i).reduce((a, x) => a + x.value, 0);
      return { label: st.label, valueText: st.valueText, from, to: from + st.value, color: st.value >= 0 ? CH.teal : CH.rust };
    }),
    ...(total ? [{ label: total.label, valueText: total.valueText, from: 0, to: total.value, color: CH.gold }] : []),
  ];
  const labelSize = L.label_font_px_at_1080 * s;
  const valueSize = L.value_font_px_at_1080 * s;
  const labelH = labelSize * FONT_METRICS.garamond400.line_height;
  const valueH = valueSize * FONT_METRICS.garamond700.line_height;
  const baseBottom = plot.y + plot.h - labelH - 8 * s;
  const topY = plot.y + valueH + 12 * s;
  let lo = 0;
  let hi = 0;
  for (const col of cols) { lo = Math.min(lo, col.from, col.to); hi = Math.max(hi, col.from, col.to); }
  const span = (hi - lo) || 1;
  lo -= span * 0.06;
  hi += span * 0.06;
  const y = (v) => baseBottom - ((v - lo) / (hi - lo)) * (baseBottom - topY);
  const gap = 16 * s;
  // S4 (fix-design v2): a few-column bridge on a wide plot
  // painted slabs (LAB_09). The successor caps the column
  // width and centres the capped group in the plot; the
  // uncapped case is the original's arithmetic exactly.
  const uncappedW = (plot.w - gap * (cols.length + 1)) / cols.length;
  const colW = Math.min(uncappedW, MECH.WATERFALL_COL_MAX_PX * s);
  if (colW < 30 * s) throw new LimitError(`${shot.shot_id}: WaterfallChart2 columns too narrow`);
  const usedW = cols.length * colW + gap * (cols.length + 1);
  const xBase = colW < uncappedW ? plot.x + (plot.w - usedW) / 2 : plot.x;
  const rects = [];
  const connectors = [];
  const labels = [];
  for (const [i, col] of cols.entries()) {
    const x = xBase + gap + i * (colW + gap);
    const yTop = y(Math.max(col.from, col.to));
    const yBot = y(Math.min(col.from, col.to));
    rects.push({ x: round2(x), y: round2(yTop), w: round2(colW), h: round2(Math.max(2 * s, yBot - yTop)), color: col.color });
    if (i > 0) {
      connectors.push({ x0: round2(x - gap), y0: round2(y(cols[i - 1].to)), x1: round2(x), y1: round2(y(cols[i - 1].to)), col: i });
    }
    const vw = measureText(col.valueText, 'garamond700', valueSize);
    if (vw > colW + gap) throw new LimitError(`${shot.shot_id}: waterfall column ${i} valueText does not fit its slot`);
    labels.push(chartLabel(col.valueText, x + colW / 2 - vw / 2, yTop - valueH - 4 * s, vw, 'garamond700', valueSize, CH.ink, 'left', 'value-label'));
    const lf = fitText(col.label, { fontKey: 'garamond400', startSize: labelSize, minSize: G.essential_text_min_px_at_1080 * s, maxWidth: colW + gap, maxLines: 1 });
    labels.push(chartLabel(col.label, x + colW / 2 - lf.width / 2, baseBottom + 8 * s, lf.width, 'garamond400', lf.size, CH.muted, 'left', 'axis-label'));
  }
  // A11 (fix-design v2): near-equal columns — every column
  // carries a direct value label, so the gate is the refusal
  // net for any future label-less form.
  assertDistinguishable(shot, 'WaterfallChart2 column', cols.map((col, i) => ({
    label: col.label, value: col.to - col.from, extentPx: rects[i].h, hasLabel: true,
  })), s);
  return { rects, connectors, labels, zeroY: round2(y(0)) };
}

function buildSlope(shot, ctx, plot, L) {
  const { s } = ctx;
  const c = shot.props.chart;
  reqStr(shot, c.beforeLabel, L.head_max_chars, 'slope beforeLabel');
  reqStr(shot, c.afterLabel, L.head_max_chars, 'slope afterLabel');
  const lines = c.lines;
  if (!Array.isArray(lines) || lines.length < L.min_lines || lines.length > L.max_lines) {
    throw new LimitError(`${shot.shot_id}: SlopeChart needs ${L.min_lines}..${L.max_lines} lines`);
  }
  for (const [i, ln] of lines.entries()) {
    reqStr(shot, ln.label, L.label_max_chars, `slope line ${i} label`);
    reqStr(shot, ln.beforeText, L.value_max_chars, `slope line ${i} beforeText`);
    reqStr(shot, ln.afterText, L.value_max_chars, `slope line ${i} afterText`);
    reqNum(shot, ln.before, `slope line ${i} before`);
    reqNum(shot, ln.after, `slope line ${i} after`);
    assertValueText(shot, ln.before, ln.beforeText, `slope line ${i} before`);
    assertValueText(shot, ln.after, ln.afterText, `slope line ${i} after`);
  }
  const hl = c.highlight;
  if (hl !== undefined && !lines.some((ln) => ln.label === hl)) {
    throw new LimitError(`${shot.shot_id}: SlopeChart highlight ${JSON.stringify(hl)} is not a line label`);
  }
  const labelSize = L.label_font_px_at_1080 * s;
  const lh = labelSize * FONT_METRICS.garamond700.line_height;
  const leftText = (ln) => `${ln.label} ${ln.beforeText}`;
  const rightText = (ln) => `${ln.label} ${ln.afterText}`;
  const leftW = Math.max(...lines.map((ln) => measureText(leftText(ln), 'garamond700', labelSize)));
  const rightW = Math.max(...lines.map((ln) => measureText(rightText(ln), 'garamond700', labelSize)));
  // Head labels (BEFORE / JAN 1974) reserve their own width
  // inside the plot: x1/x2 move in so the head label's box
  // starts/ends inside the plate, never flush to the frame.
  const beforeHeadW = measureText(c.beforeLabel, 'garamond400', labelSize);
  const afterHeadW = measureText(c.afterLabel, 'garamond400', labelSize);
  const x1 = plot.x + Math.max(leftW + 16 * s, beforeHeadW);
  const x2 = plot.x + plot.w - Math.max(rightW + 16 * s, afterHeadW);
  if (x2 - x1 < plot.w * 0.3) throw new LimitError(`${shot.shot_id}: SlopeChart labels leave no room for the slopes`);
  const headH = lh + 12 * s;
  const topY = plot.y + headH + 8 * s;
  const botY = plot.y + plot.h - 6 * s;
  const all = lines.flatMap((ln) => [ln.before, ln.after]);
  let lo = Math.min(...all);
  let hi = Math.max(...all);
  const span = (hi - lo) || 1;
  lo -= span * 0.08;
  hi += span * 0.08;
  const y = (v) => botY - ((v - lo) / (hi - lo)) * (botY - topY);
  // Endpoint labels (v2.7 D1): endpoints closer than a label
  // height used to fail the layout closed, so a crossing chart
  // could not show its true endpoints (E9_12 dropped Dec 1959's
  // near-tie: claims $19.4B vs gold $19.5B). Labels now STAGGER:
  // on each side, labels keep their endpoints' order and are
  // relaxed to a minimum separation of one label height,
  // centred on the cluster's true centroid and clamped to the
  // plot. The LINES keep their true endpoints — only the label
  // boxes move, by the smallest amount that separates them.
  // A side whose labels cannot fit the plot even staggered
  // still fails closed.
  const stagger = (vals) => {
    const order = vals.map((v, i) => [y(v), i]).sort((a, b) => a[0] - b[0]);
    const pos = order.map(([yy]) => yy);
    const minSep = lh * 1.05;
    for (let i = 1; i < pos.length; i++) {
      if (pos[i] - pos[i - 1] < minSep) pos[i] = pos[i - 1] + minSep;
    }
    const over = pos[pos.length - 1] - botY;
    if (over > 0) {
      for (let i = 0; i < pos.length; i++) pos[i] -= over;
      for (let i = pos.length - 2; i >= 0; i--) {
        if (pos[i + 1] - pos[i] < minSep) pos[i] = pos[i + 1] - minSep;
      }
    }
    if (pos[0] < topY) {
      throw new LimitError(`${shot.shot_id}: SlopeChart labels cannot be staggered inside the plot — drop a line`);
    }
    const out = new Array(vals.length);
    order.forEach(([, i], k) => { out[i] = pos[k]; });
    return out;
  };
  const beforeLabelY = stagger(lines.map((ln) => ln.before));
  const afterLabelY = stagger(lines.map((ln) => ln.after));
  const geoLines = lines.map((ln) => ({
    x1: round2(x1), y1: round2(y(ln.before)), x2: round2(x2), y2: round2(y(ln.after)),
    color: ln.label === hl ? CH.gold : ln.after > ln.before ? CH.teal : ln.after < ln.before ? CH.rust : CH.muted,
    w: round2((ln.label === hl ? 4.5 : 2.5) * s),
  }));
  // A11 (fix-design v2): near-equal endpoints on one side —
  // every endpoint carries its value label, so the gate is
  // the refusal net for any future label-less form. Extent
  // here is the endpoint's y position: the pair's separation
  // is the difference of positions.
  for (const side of ['before', 'after']) {
    assertDistinguishable(shot, `SlopeChart ${side} endpoint`, lines.map((ln) => ({
      label: ln.label, value: ln[side], extentPx: y(ln[side]), hasLabel: true,
    })), s);
  }
  const labels = [];
  for (const [i, ln] of lines.entries()) {
    labels.push(chartLabel(leftText(ln), plot.x, beforeLabelY[i] - lh / 2, leftW, 'garamond700', labelSize, CH.ink, 'right', 'value-label'));
    labels.push(chartLabel(rightText(ln), x2 + 16 * s, afterLabelY[i] - lh / 2, rightW, 'garamond700', labelSize, CH.ink, 'left', 'value-label'));
  }
  labels.push(chartLabel(c.beforeLabel, x1 - measureText(c.beforeLabel, 'garamond400', labelSize), plot.y, measureText(c.beforeLabel, 'garamond400', labelSize), 'garamond400', labelSize, CH.muted, 'left', 'axis-label'));
  labels.push(chartLabel(c.afterLabel, x2, plot.y, measureText(c.afterLabel, 'garamond400', labelSize), 'garamond400', labelSize, CH.muted, 'left', 'axis-label'));
  return { lines: geoLines, labels, axis: { x1: round2(x1), x2: round2(x2), y0: round2(topY - 4 * s), y1: round2(botY + 4 * s) } };
}

function buildSlope2(shot, ctx, plot, L) {
  // SlopeChart2 (fix-design v2 §3): buildSlope's geometry
  // verbatim (labels stagger, lines keep true endpoints)
  // plus the M14 coincident-group treatment below.
  const { s } = ctx;
  const c = shot.props.chart;
  reqStr(shot, c.beforeLabel, L.head_max_chars, 'slope beforeLabel');
  reqStr(shot, c.afterLabel, L.head_max_chars, 'slope afterLabel');
  const lines = c.lines;
  if (!Array.isArray(lines) || lines.length < L.min_lines || lines.length > L.max_lines) {
    throw new LimitError(`${shot.shot_id}: SlopeChart2 needs ${L.min_lines}..${L.max_lines} lines`);
  }
  for (const [i, ln] of lines.entries()) {
    reqStr(shot, ln.label, L.label_max_chars, `slope line ${i} label`);
    reqStr(shot, ln.beforeText, L.value_max_chars, `slope line ${i} beforeText`);
    reqStr(shot, ln.afterText, L.value_max_chars, `slope line ${i} afterText`);
    reqNum(shot, ln.before, `slope line ${i} before`);
    reqNum(shot, ln.after, `slope line ${i} after`);
    assertValueText(shot, ln.before, ln.beforeText, `slope line ${i} before`);
    assertValueText(shot, ln.after, ln.afterText, `slope line ${i} after`);
  }
  const hl = c.highlight;
  if (hl !== undefined && !lines.some((ln) => ln.label === hl)) {
    throw new LimitError(`${shot.shot_id}: SlopeChart2 highlight ${JSON.stringify(hl)} is not a line label`);
  }
  const labelSize = L.label_font_px_at_1080 * s;
  const lh = labelSize * FONT_METRICS.garamond700.line_height;
  const leftText = (ln) => `${ln.label} ${ln.beforeText}`;
  const rightText = (ln) => `${ln.label} ${ln.afterText}`;
  const leftW = Math.max(...lines.map((ln) => measureText(leftText(ln), 'garamond700', labelSize)));
  const rightW = Math.max(...lines.map((ln) => measureText(rightText(ln), 'garamond700', labelSize)));
  // Head labels (BEFORE / JAN 1974) reserve their own width
  // inside the plot: x1/x2 move in so the head label's box
  // starts/ends inside the plate, never flush to the frame.
  const beforeHeadW = measureText(c.beforeLabel, 'garamond400', labelSize);
  const afterHeadW = measureText(c.afterLabel, 'garamond400', labelSize);
  const x1 = plot.x + Math.max(leftW + 16 * s, beforeHeadW);
  const x2 = plot.x + plot.w - Math.max(rightW + 16 * s, afterHeadW);
  if (x2 - x1 < plot.w * 0.3) throw new LimitError(`${shot.shot_id}: SlopeChart2 labels leave no room for the slopes`);
  const headH = lh + 12 * s;
  const topY = plot.y + headH + 8 * s;
  const botY = plot.y + plot.h - 6 * s;
  const all = lines.flatMap((ln) => [ln.before, ln.after]);
  let lo = Math.min(...all);
  let hi = Math.max(...all);
  const span = (hi - lo) || 1;
  lo -= span * 0.08;
  hi += span * 0.08;
  const y = (v) => botY - ((v - lo) / (hi - lo)) * (botY - topY);
  // Endpoint labels (v2.7 D1): endpoints closer than a label
  // height used to fail the layout closed, so a crossing chart
  // could not show its true endpoints (E9_12 dropped Dec 1959's
  // near-tie: claims $19.4B vs gold $19.5B). Labels now STAGGER:
  // on each side, labels keep their endpoints' order and are
  // relaxed to a minimum separation of one label height,
  // centred on the cluster's true centroid and clamped to the
  // plot. The LINES keep their true endpoints — only the label
  // boxes move, by the smallest amount that separates them.
  // A side whose labels cannot fit the plot even staggered
  // still fails closed.
  const stagger = (vals) => {
    const order = vals.map((v, i) => [y(v), i]).sort((a, b) => a[0] - b[0]);
    const pos = order.map(([yy]) => yy);
    const minSep = lh * 1.05;
    for (let i = 1; i < pos.length; i++) {
      if (pos[i] - pos[i - 1] < minSep) pos[i] = pos[i - 1] + minSep;
    }
    const over = pos[pos.length - 1] - botY;
    if (over > 0) {
      for (let i = 0; i < pos.length; i++) pos[i] -= over;
      for (let i = pos.length - 2; i >= 0; i--) {
        if (pos[i + 1] - pos[i] < minSep) pos[i] = pos[i + 1] - minSep;
      }
    }
    if (pos[0] < topY) {
      throw new LimitError(`${shot.shot_id}: SlopeChart2 labels cannot be staggered inside the plot — drop a line`);
    }
    const out = new Array(vals.length);
    order.forEach(([, i], k) => { out[i] = pos[k]; });
    return out;
  };
  const beforeLabelY = stagger(lines.map((ln) => ln.before));
  const afterLabelY = stagger(lines.map((ln) => ln.after));
  const geoLines = lines.map((ln) => ({
    x1: round2(x1), y1: round2(y(ln.before)), x2: round2(x2), y2: round2(y(ln.after)),
    color: ln.label === hl ? CH.gold : ln.after > ln.before ? CH.teal : ln.after < ln.before ? CH.rust : CH.muted,
    w: round2((ln.label === hl ? 4.5 : 2.5) * s),
  }));
  // A11 (fix-design v2): near-equal endpoints on one side —
  // every endpoint carries its value label, so the gate is
  // the refusal net for any future label-less form. Extent
  // here is the endpoint's y position: the pair's separation
  // is the difference of positions.
  for (const side of ['before', 'after']) {
    assertDistinguishable(shot, `SlopeChart2 ${side} endpoint`, lines.map((ln) => ({
      label: ln.label, value: ln[side], extentPx: y(ln[side]), hasLabel: true,
    })), s);
  }
  const labels = [];
  for (const [i, ln] of lines.entries()) {
    labels.push(chartLabel(leftText(ln), plot.x, beforeLabelY[i] - lh / 2, leftW, 'garamond700', labelSize, CH.ink, 'right', 'value-label'));
    labels.push(chartLabel(rightText(ln), x2 + 16 * s, afterLabelY[i] - lh / 2, rightW, 'garamond700', labelSize, CH.ink, 'left', 'value-label'));
  }
  labels.push(chartLabel(c.beforeLabel, x1 - measureText(c.beforeLabel, 'garamond400', labelSize), plot.y, measureText(c.beforeLabel, 'garamond400', labelSize), 'garamond400', labelSize, CH.muted, 'left', 'axis-label'));
  labels.push(chartLabel(c.afterLabel, x2, plot.y, measureText(c.afterLabel, 'garamond400', labelSize), 'garamond400', labelSize, CH.muted, 'left', 'axis-label'));

  // M14 (fix-design v2): coincident endpoints. Where two or
  // more endpoints on one side paint within a dot diameter,
  // their dots coincide and the staggered labels no longer
  // say which dot is whose (LAB_07: 6,6 and 40,40). The
  // successor draws a leader from each group member's dot
  // to its label's edge, and proves at build time that the
  // group's labels are pairwise disjoint — an ambiguous
  // coincident group is unrepresentable.
  const dotD = 2 * MARKER_GEOMETRY.slopeDotR;
  const leaders = [];
  const slopeSides = [
    { key: 'before', ex: x1, labelIdx: (i) => 2 * i },
    { key: 'after', ex: x2, labelIdx: (i) => 2 * i + 1 },
  ];
  for (const side of slopeSides) {
    const order = lines.map((ln, i) => ({ i, ey: y(ln[side.key]) }))
      .sort((a, b) => a.ey - b.ey);
    let group = [order[0]];
    const flush = () => {
      if (group.length < 2) return;
      const labs = group.map((g) => labels[side.labelIdx(g.i)]);
      for (let a = 0; a < labs.length; a++) {
        for (let b = a + 1; b < labs.length; b++) {
          const A = labs[a]; const B = labs[b];
          if (A.y < B.y + B.h && B.y < A.y + A.h) {
            throw new LimitError(`${shot.shot_id}: SlopeChart2 coincident ${side.key} labels overlap — the group is ambiguous`);
          }
        }
      }
      for (const g of group) {
        const lab = labels[side.labelIdx(g.i)];
        const edgeX = side.key === 'before' ? lab.x + lab.w : lab.x;
        leaders.push({
          x1: round2(side.ex), y1: round2(g.ey),
          x2: round2(edgeX), y2: round2(lab.y + lab.h / 2),
        });
      }
    };
    for (let k = 1; k < order.length; k++) {
      if (order[k].ey - order[k - 1].ey <= dotD) group.push(order[k]);
      else { flush(); group = [order[k]]; }
    }
    flush();
  }
  return { lines: geoLines, labels, leaders, axis: { x1: round2(x1), x2: round2(x2), y0: round2(topY - 4 * s), y1: round2(botY + 4 * s) } };
}

function buildAreaCompare(shot, ctx, plot, L) {
  const { s } = ctx;
  const c = shot.props.chart;
  for (const key of ['before', 'after']) {
    reqStr(shot, c[key]?.label, L.label_max_chars, `area ${key} label`);
    reqStr(shot, c[key]?.valueText, L.value_max_chars, `area ${key} valueText`);
    if (!(reqNum(shot, c[key]?.value, `area ${key} value`) > 0)) {
      throw new LimitError(`${shot.shot_id}: area ${key} value must be > 0`);
    }
    assertValueText(shot, c[key].value, c[key].valueText, `area ${key}`);
  }
  const ratio = Math.max(c.before.value, c.after.value) / Math.min(c.before.value, c.after.value);
  if (ratio > L.max_ratio) {
    throw new LimitError(`${shot.shot_id}: AreaCompare ratio ${round2(ratio)} > ${L.max_ratio} — the small magnitude vanishes; use BarChart`);
  }
  const labelSize = L.label_font_px_at_1080 * s;
  const valueSize = L.value_font_px_at_1080 * s;
  const nameH = labelSize * FONT_METRICS.garamond700.line_height;
  const valH = valueSize * FONT_METRICS.playfair700.line_height;
  const baseline = plot.y + plot.h - nameH - valH - 16 * s;
  const sideMax = baseline - plot.y - 8 * s;
  const k = sideMax / Math.sqrt(Math.max(c.before.value, c.after.value));
  const sides = [k * Math.sqrt(c.before.value), k * Math.sqrt(c.after.value)];
  if (Math.min(...sides) < 34 * s) throw new LimitError(`${shot.shot_id}: AreaCompare smaller square would be illegible`);
  const gap = 64 * s;
  const totalW = sides[0] + gap + sides[1];
  let x = plot.x + (plot.w - totalW) / 2;
  const squares = [];
  const labels = [];
  const items = [
    { d: c.before, side: sides[0], color: CH.gold },
    { d: c.after, side: sides[1], color: CH.teal },
  ];
  // Name/value labels centre on their square and may extend past its
  // edges — the exact constraints are: each label stays inside the
  // plot, and the two labels' extensions into the gap never meet.
  const nameWs = items.map((it) => measureText(it.d.label, 'garamond700', labelSize));
  const valWs = items.map((it) => measureText(it.d.valueText, 'playfair700', valueSize));
  for (const [i, ws] of [nameWs, valWs].entries()) {
    const ext = (ws[0] - sides[0]) / 2 + (ws[1] - sides[1]) / 2;
    if (ext > gap) {
      throw new LimitError(`${shot.shot_id}: AreaCompare ${i === 0 ? 'name' : 'value'} labels would meet in the gap — shorten them`);
    }
  }
  for (const [i, it] of items.entries()) {
    squares.push({ x: round2(x), y: round2(baseline - it.side), w: round2(it.side), h: round2(it.side), color: it.color });
    for (const [w, size, key, dy] of [
      [nameWs[i], labelSize, 'garamond700', 10 * s],
      [valWs[i], valueSize, 'playfair700', 10 * s + nameH + 4 * s],
    ]) {
      const lx = x + it.side / 2 - w / 2;
      if (lx < plot.x || lx + w > plot.x + plot.w) {
        throw new LimitError(`${shot.shot_id}: AreaCompare label ${JSON.stringify(it.d.label)} escapes the plot`);
      }
      labels.push(chartLabel(key === 'garamond700' ? it.d.label : it.d.valueText,
        lx, baseline + dy, w, key, size, key === 'garamond700' ? CH.ink : CH.gold, 'left', key === 'garamond700' ? 'node-label' : 'value-label'));
    }
    x += it.side + gap;
  }
  return { squares, labels, baseline: round2(baseline) };
}

function donutLegend(shot, plot, items, labelSize, s) {
  // items: [{label, valueText, color}] — shared by ShareDonut and
  // TimeBreakdown. Returns { rows, w } with rows positioned by caller.
  const lh = labelSize * FONT_METRICS.garamond400.line_height;
  let w = 0;
  for (const it of items) {
    w = Math.max(w, 14 * s + 10 * s + measureText(it.label, 'garamond400', labelSize)
      + 12 * s + measureText(it.valueText, 'garamond700', labelSize));
  }
  return { w, lh };
}

function buildShareDonut(shot, ctx, plot, L) {
  const { s } = ctx;
  const c = shot.props.chart;
  const segs = c.segments;
  if (!Array.isArray(segs) || segs.length < L.min_segments || segs.length > L.max_segments) {
    throw new LimitError(`${shot.shot_id}: ShareDonut needs ${L.min_segments}..${L.max_segments} segments`);
  }
  let sum = 0;
  for (const [i, sg] of segs.entries()) {
    reqStr(shot, sg.label, L.label_max_chars, `donut segment ${i} label`);
    reqStr(shot, sg.valueText, L.value_max_chars, `donut segment ${i} valueText`);
    if (!(reqNum(shot, sg.value, `donut segment ${i} value`) > 0)) {
      throw new LimitError(`${shot.shot_id}: donut segment ${i} value must be > 0`);
    }
    assertValueText(shot, sg.value, sg.valueText, `donut segment ${i}`);
    sum += sg.value;
  }
  const total = c.total ?? {};
  reqStr(shot, total.valueText, L.total_max_chars, 'donut total valueText');
  reqStr(shot, total.label, L.label_max_chars, 'donut total label');
  reqNum(shot, total.value, 'donut total value');
  assertValueText(shot, total.value, total.valueText, 'donut total');
  // TOTALS INVARIANT: the shares must BE the whole they claim to
  // divide — a donut whose segments sum to 94% of its declared total
  // is a false chart.
  const tol = L.totals_tolerance_frac * Math.abs(total.value);
  if (Math.abs(sum - total.value) > tol) {
    throw new LimitError(`${shot.shot_id}: ShareDonut totals invariant — segments sum ${sum} != declared total ${total.value}`);
  }
  if (c.highlight !== undefined && !segs.some((sg) => sg.label === c.highlight)) {
    throw new LimitError(`${shot.shot_id}: ShareDonut highlight ${JSON.stringify(c.highlight)} is not a segment label`);
  }
  const labelSize = L.label_font_px_at_1080 * s;
  const legend = donutLegend(shot, plot, segs, labelSize, s);
  const R = Math.min(plot.h * 0.44, (plot.w - legend.w - 44 * s) / 2);
  if (R < 58 * s) throw new LimitError(`${shot.shot_id}: ShareDonut leaves no room for the ring`);
  const cx = plot.x + R + 8 * s;
  const cy = plot.y + plot.h / 2;
  const gapA = 0.014;
  let a = 0;
  const paths = [];
  for (const [i, sg] of segs.entries()) {
    const sweep = (sg.value / total.value) * Math.PI * 2;
    if (sweep <= gapA * 2 && segs.length > 1) {
      throw new LimitError(`${shot.shot_id}: donut segment ${i} too small to draw — merge it`);
    }
    paths.push({
      d: arcPath(cx, cy, R, R * 0.62, a + gapA / 2, a + sweep - gapA / 2),
      color: CH.segCycle[i % CH.segCycle.length],
      opacity: c.highlight && sg.label !== c.highlight ? 0.45 : 1,
    });
    a += sweep;
  }
  // A11 (fix-design v2): near-equal shares — the legend
  // carries every segment's value, so the gate is the refusal
  // net for any future label-less form.
  assertDistinguishable(shot, 'ShareDonut segment', segs.map((sg) => ({
    label: sg.label, value: sg.value, extentPx: (sg.value / total.value) * 2 * Math.PI * R, hasLabel: true,
  })), s);
  const labels = [];
  const totalSize = L.total_font_px_at_1080 * s;
  const totalH = totalSize * FONT_METRICS.playfair900.line_height;
  const capH = labelSize * FONT_METRICS.garamond400.line_height;
  const innerW = R * 0.62 * 2 * 0.92;
  labels.push(chartLabel(total.valueText, cx - innerW / 2, cy - totalH - 2 * s, innerW, 'playfair900', totalSize, CH.gold, 'center', 'center-label'));
  labels.push(chartLabel(total.label, cx - innerW / 2, cy + 4 * s, innerW, 'garamond400', labelSize, CH.muted, 'center', 'center-label'));
  const lx = cx + R + 30 * s;
  const rowH = legend.lh + 10 * s;
  let ly = cy - (rowH * segs.length) / 2;
  const legendRows = [];
  for (const [i, sg] of segs.entries()) {
    legendRows.push({ x: round2(lx), y: round2(ly + legend.lh / 2 - 7 * s), chip: round2(14 * s), color: CH.segCycle[i % CH.segCycle.length] });
    labels.push(chartLabel(sg.label, lx + 24 * s, ly, measureText(sg.label, 'garamond400', labelSize), 'garamond400', labelSize, CH.ink, 'left', 'legend-label'));
    const vw = measureText(sg.valueText, 'garamond700', labelSize);
    labels.push(chartLabel(sg.valueText, lx + 24 * s + measureText(sg.label, 'garamond400', labelSize) + 12 * s, ly, vw, 'garamond700', labelSize, CH.gold, 'left', 'legend-label'));
    ly += rowH;
  }
  return { paths, labels, legendRows, center: { x: round2(cx), y: round2(cy) } };
}

function buildShareDonut2(shot, ctx, plot, L) {
  // ShareDonut2 (fix-design v2 §3): M9 — segments paint on
  // their own binding windows (the mechanism), not on an
  // index stagger in front of the total; the total is a
  // payload element like any other and binds the same way.
  // M10 — the `callout` prop: a grouped/derived figure (a sum
  // of named segments) displayed in the plate's free zone;
  // the validator makes it mandatory when a cue names such a
  // sum (A10), and layout verifies the declared value IS the
  // sum of the named segments — an unverifiable callout is
  // unrepresentable. S5 — plate fit is the dispatch's (A13);
  // the callout's placement consumes the free zone the fit
  // would otherwise expose (v1 §3.5).
  const { s } = ctx;
  const c = shot.props.chart;
  const segs = c.segments;
  if (!Array.isArray(segs) || segs.length < L.min_segments || segs.length > L.max_segments) {
    throw new LimitError(`${shot.shot_id}: ShareDonut2 needs ${L.min_segments}..${L.max_segments} segments`);
  }
  let sum = 0;
  for (const [i, sg] of segs.entries()) {
    reqStr(shot, sg.label, L.label_max_chars, `donut segment ${i} label`);
    reqStr(shot, sg.valueText, L.value_max_chars, `donut segment ${i} valueText`);
    if (!(reqNum(shot, sg.value, `donut segment ${i} value`) > 0)) {
      throw new LimitError(`${shot.shot_id}: donut segment ${i} value must be > 0`);
    }
    assertValueText(shot, sg.value, sg.valueText, `donut segment ${i}`);
    sum += sg.value;
  }
  const total = c.total ?? {};
  reqStr(shot, total.valueText, L.total_max_chars, 'donut total valueText');
  reqStr(shot, total.label, L.label_max_chars, 'donut total label');
  reqNum(shot, total.value, 'donut total value');
  assertValueText(shot, total.value, total.valueText, 'donut total');
  const tol = L.totals_tolerance_frac * Math.abs(total.value);
  if (Math.abs(sum - total.value) > tol) {
    throw new LimitError(`${shot.shot_id}: ShareDonut2 totals invariant — segments sum ${sum} != declared total ${total.value}`);
  }
  if (c.highlight !== undefined && !segs.some((sg) => sg.label === c.highlight)) {
    throw new LimitError(`${shot.shot_id}: ShareDonut2 highlight ${JSON.stringify(c.highlight)} is not a segment label`);
  }
  // M10 callout: value must equal the sum of its named
  // segments, and its strings must render its value.
  let callout = null;
  if (c.callout !== undefined) {
    const co = c.callout;
    reqStr(shot, co.label, L.label_max_chars, 'donut callout label');
    reqStr(shot, co.valueText, L.value_max_chars, 'donut callout valueText');
    reqNum(shot, co.value, 'donut callout value');
    assertValueText(shot, co.value, co.valueText, 'donut callout');
    if (!Array.isArray(co.segments) || co.segments.length < 2) {
      throw new LimitError(`${shot.shot_id}: ShareDonut2 callout must name >= 2 segments — a single segment is not a group`);
    }
    let coSum = 0;
    for (const name of co.segments) {
      const seg = segs.find((sg) => sg.label === name);
      if (!seg) throw new LimitError(`${shot.shot_id}: ShareDonut2 callout names unknown segment ${JSON.stringify(name)}`);
      coSum += seg.value;
    }
    if (Math.abs(coSum - co.value) > tol) {
      throw new LimitError(`${shot.shot_id}: ShareDonut2 callout value ${co.value} != sum of its named segments ${coSum} — a derived figure the chart cannot verify is unrepresentable (fix-design v2, M10)`);
    }
    callout = co;
  }
  const winOf = (el, label) => {
    const b = mechBindingOf(shot, el, label);
    return b ? frames(ctx.fps, b.reveal[0], b.reveal[1]) : null;
  };
  const labelSize = L.label_font_px_at_1080 * s;
  const legend = donutLegend(shot, plot, segs, labelSize, s);
  const R = Math.min(plot.h * 0.44, (plot.w - legend.w - 44 * s) / 2);
  if (R < 58 * s) throw new LimitError(`${shot.shot_id}: ShareDonut2 leaves no room for the ring`);
  const cx = plot.x + R + 8 * s;
  const cy = plot.y + plot.h / 2;
  const gapA = 0.014;
  let a = 0;
  const paths = [];
  for (const [i, sg] of segs.entries()) {
    const sweep = (sg.value / total.value) * Math.PI * 2;
    if (sweep <= gapA * 2 && segs.length > 1) {
      throw new LimitError(`${shot.shot_id}: donut segment ${i} too small to draw — merge it`);
    }
    paths.push({
      d: arcPath(cx, cy, R, R * 0.62, a + gapA / 2, a + sweep - gapA / 2),
      color: CH.segCycle[i % CH.segCycle.length],
      opacity: c.highlight && sg.label !== c.highlight ? 0.45 : 1,
      win: winOf(sg, `ShareDonut2 element ${i} (segment)`),
    });
    a += sweep;
  }
  assertDistinguishable(shot, 'ShareDonut2 segment', segs.map((sg) => ({
    label: sg.label, value: sg.value, extentPx: (sg.value / total.value) * 2 * Math.PI * R, hasLabel: true,
  })), s);
  const labels = [];
  const totalSize = L.total_font_px_at_1080 * s;
  const totalH = totalSize * FONT_METRICS.playfair900.line_height;
  const capH = labelSize * FONT_METRICS.garamond400.line_height;
  const innerW = R * 0.62 * 2 * 0.92;
  labels.push(chartLabel(total.valueText, cx - innerW / 2, cy - totalH - 2 * s, innerW, 'playfair900', totalSize, CH.gold, 'center', 'center-label'));
  labels.push(chartLabel(total.label, cx - innerW / 2, cy + 4 * s, innerW, 'garamond400', labelSize, CH.muted, 'center', 'center-label'));
  const lx = cx + R + 30 * s;
  const rowH = legend.lh + 10 * s;
  let ly = cy - (rowH * segs.length) / 2;
  const legendRows = [];
  for (const [i, sg] of segs.entries()) {
    legendRows.push({ x: round2(lx), y: round2(ly + legend.lh / 2 - 7 * s), chip: round2(14 * s), color: CH.segCycle[i % CH.segCycle.length] });
    labels.push(chartLabel(sg.label, lx + 24 * s, ly, measureText(sg.label, 'garamond400', labelSize), 'garamond400', labelSize, CH.ink, 'left', 'legend-label'));
    const vw = measureText(sg.valueText, 'garamond700', labelSize);
    labels.push(chartLabel(sg.valueText, lx + 24 * s + measureText(sg.label, 'garamond400', labelSize) + 12 * s, ly, vw, 'garamond700', labelSize, CH.gold, 'left', 'legend-label'));
    ly += rowH;
  }
  // M10 callout placement: the free zone right of the legend,
  // else below it; no room in either = the build fails and
  // the shot is redesigned (the figure is mandatory when the
  // narration names it — it may not silently vanish).
  let calloutGeo = null;
  if (callout) {
    const coValH = totalH;
    const coLabH = capH;
    const coW = Math.max(
      measureText(callout.valueText, 'playfair900', totalSize),
      measureText(callout.label, 'garamond400', labelSize));
    const coH = coValH + 6 * s + coLabH;
    const legendRight = lx + legend.w;
    const legendBottom = cy + (rowH * segs.length) / 2;
    let coX = null;
    let coY = null;
    if (legendRight + 36 * s + coW <= plot.x + plot.w) {
      coX = legendRight + 36 * s;
      coY = cy - coH / 2;
    } else if (legendBottom + 18 * s + coH <= plot.y + plot.h) {
      coX = lx;
      coY = legendBottom + 18 * s;
    } else {
      throw new LimitError(`${shot.shot_id}: ShareDonut2 callout has no free zone — neither right of nor below the legend; redesign the shot (fix-design v2, M10)`);
    }
    labels.push(chartLabel(callout.valueText, coX, coY, coW, 'playfair900', totalSize, CH.gold, 'left', 'callout-value'));
    labels.push(chartLabel(callout.label, coX, coY + coValH + 6 * s, coW, 'garamond400', labelSize, CH.muted, 'left', 'callout-label'));
    calloutGeo = { x: round2(coX), y: round2(coY), w: round2(coW), h: round2(coH) };
  }
  return { paths, labels, legendRows, center: { x: round2(cx), y: round2(cy), r: round2(R) }, ...(calloutGeo ? { callout: calloutGeo } : {}) };
}

function buildTimeBreakdown(shot, ctx, plot, L) {
  const { s } = ctx;
  const c = shot.props.chart;
  reqStr(shot, c.beforeLabel, L.head_max_chars, 'breakdown beforeLabel');
  reqStr(shot, c.afterLabel, L.head_max_chars, 'breakdown afterLabel');
  reqNum(shot, c.beforeTotal, 'breakdown beforeTotal');
  reqNum(shot, c.afterTotal, 'breakdown afterTotal');
  const segs = c.segments;
  if (!Array.isArray(segs) || segs.length < L.min_segments || segs.length > L.max_segments) {
    throw new LimitError(`${shot.shot_id}: TimeBreakdown needs ${L.min_segments}..${L.max_segments} segments`);
  }
  let sumB = 0;
  let sumA = 0;
  for (const [i, sg] of segs.entries()) {
    reqStr(shot, sg.label, L.label_max_chars, `breakdown segment ${i} label`);
    reqStr(shot, sg.beforeText, L.value_max_chars, `breakdown segment ${i} beforeText`);
    reqStr(shot, sg.afterText, L.value_max_chars, `breakdown segment ${i} afterText`);
    if (!(reqNum(shot, sg.before, `breakdown segment ${i} before`) >= 0)) throw new LimitError(`${shot.shot_id}: breakdown segment ${i} before must be >= 0`);
    if (!(reqNum(shot, sg.after, `breakdown segment ${i} after`) >= 0)) throw new LimitError(`${shot.shot_id}: breakdown segment ${i} after must be >= 0`);
    assertValueText(shot, sg.before, sg.beforeText, `breakdown segment ${i} before`);
    assertValueText(shot, sg.after, sg.afterText, `breakdown segment ${i} after`);
    sumB += sg.before;
    sumA += sg.after;
  }
  // TOTALS INVARIANT, per side: each stacked bar must BE its declared
  // whole — the same Sankey discipline applied to compositions.
  if (Math.abs(sumB - c.beforeTotal) > L.totals_tolerance_frac * Math.abs(c.beforeTotal)) {
    throw new LimitError(`${shot.shot_id}: TimeBreakdown totals invariant — before segments sum ${sumB} != beforeTotal ${c.beforeTotal}`);
  }
  if (Math.abs(sumA - c.afterTotal) > L.totals_tolerance_frac * Math.abs(c.afterTotal)) {
    throw new LimitError(`${shot.shot_id}: TimeBreakdown totals invariant — after segments sum ${sumA} != afterTotal ${c.afterTotal}`);
  }
  const labelSize = L.label_font_px_at_1080 * s;
  const lh = labelSize * FONT_METRICS.garamond400.line_height;
  const headW = Math.max(
    measureText(c.beforeLabel, 'garamond700', labelSize),
    measureText(c.afterLabel, 'garamond700', labelSize),
  );
  const barX = plot.x + headW + 16 * s;
  const barW = plot.w - headW - 16 * s;
  const barH = Math.min(58 * s, plot.h * 0.17);
  const y1 = plot.y + plot.h * 0.16;
  const y2 = y1 + barH + plot.h * 0.17;
  const rows = [];
  for (const [ri, key] of ['before', 'after'].entries()) {
    const tot = key === 'before' ? c.beforeTotal : c.afterTotal;
    let x = barX;
    let prevRect = null;
    const rects = segs.map((sg, i) => {
      const w = (sg[key] / tot) * barW;
      // A5 pixel floor (fix-design v2): a nonzero segment that
      // paints narrower than MIN_PAINT_PX at 540p reads as
      // absence — refused here, where layout owns the floor
      // (the 0.4-in-1000 specimen painted ~0.56px and carried
      // no marker). A true zero keeps its zero-width rect on
      // this name; the absence MARKER is successor paint.
      if (sg[key] > 0 && (w / s) * 0.5 < MECH.MIN_PAINT_PX_540) {
        throw new LimitError(`${shot.shot_id}: TimeBreakdown segment ${i} (${key}) value ${sg[key]} paints ${((w / s) * 0.5).toFixed(2)}px at 540p, under the ${MECH.MIN_PAINT_PX_540}px floor — too small to draw honestly; merge it or change the encoding (fix-design v2 A5)`);
      }
      // §H (A2 + Hark's dust medium): neighbours share ONE
      // edge exactly — each rect's x derives from the
      // previous rect's ROUNDED x + w, never from rounding
      // the accumulated x and the width independently
      // (the independent rounding left sub-0.01px gaps and
      // overlaps that the dust guard then threw on for
      // valid splits: 24 of 4,851 in Hark's measurement).
      const rx = prevRect ? round2(prevRect.x + prevRect.w) : round2(x);
      const r = { x: rx, y: round2(ri === 0 ? y1 : y2), w: round2(w), h: round2(barH), color: CH.segCycle[i % CH.segCycle.length] };
      prevRect = r;
      x += w;
      return r;
    });
    rows.push({ rects, head: key === 'before' ? c.beforeLabel : c.afterLabel, y: ri === 0 ? y1 : y2 });
    // A11 (fix-design v2): near-equal segments in one row —
    // the legend carries both value texts, so the gate is the
    // refusal net for any future label-less form.
    assertDistinguishable(shot, `TimeBreakdown ${key} segment`, segs.map((sg, i) => ({
      label: sg.label, value: sg[key], extentPx: rects[i].w, hasLabel: true,
    })), s);
  }
  const labels = [];
  for (const row of rows) {
    labels.push(chartLabel(row.head, plot.x, row.y + barH / 2 - lh / 2, headW, 'garamond700', labelSize, CH.ink, 'right', 'axis-label'));
  }
  const legendItems = segs.map((sg) => ({ label: sg.label, valueText: `${sg.beforeText} » ${sg.afterText}`, color: '' }));
  const legend = donutLegend(shot, plot, legendItems, labelSize, s);
  if (legend.w > plot.w) throw new LimitError(`${shot.shot_id}: TimeBreakdown legend does not fit`);
  const legendRows = [];
  let ly = y2 + barH + 22 * s;
  for (const [i, sg] of segs.entries()) {
    if (ly + legend.lh > plot.y + plot.h) throw new LimitError(`${shot.shot_id}: TimeBreakdown legend overflows the plot`);
    legendRows.push({ x: round2(plot.x), y: round2(ly + legend.lh / 2 - 7 * s), chip: round2(14 * s), color: CH.segCycle[i % CH.segCycle.length] });
    labels.push(chartLabel(sg.label, plot.x + 24 * s, ly, measureText(sg.label, 'garamond400', labelSize), 'garamond400', labelSize, CH.ink, 'left', 'legend-label'));
    const vt = `${sg.beforeText} » ${sg.afterText}`;
    labels.push(chartLabel(vt, plot.x + 24 * s + measureText(sg.label, 'garamond400', labelSize) + 12 * s, ly, measureText(vt, 'garamond700', labelSize), 'garamond700', labelSize, CH.gold, 'left', 'legend-label'));
    ly += legend.lh + 10 * s;
  }
  return { rows: rows.map((r) => ({ rects: r.rects })), labels, legendRows };
}

function buildTimeBreakdown2(shot, ctx, plot, L) {
  // TimeBreakdown2 (fix-design v2 §3): buildTimeBreakdown's
  // geometry and invariants verbatim (totals, A5 pixel
  // floor, shared-edge rounding) plus per-segment windows
  // and the M16 zero markers below.
  const { s } = ctx;
  const c = shot.props.chart;
  reqStr(shot, c.beforeLabel, L.head_max_chars, 'breakdown beforeLabel');
  reqStr(shot, c.afterLabel, L.head_max_chars, 'breakdown afterLabel');
  reqNum(shot, c.beforeTotal, 'breakdown beforeTotal');
  reqNum(shot, c.afterTotal, 'breakdown afterTotal');
  const segs = c.segments;
  if (!Array.isArray(segs) || segs.length < L.min_segments || segs.length > L.max_segments) {
    throw new LimitError(`${shot.shot_id}: TimeBreakdown2 needs ${L.min_segments}..${L.max_segments} segments`);
  }
  let sumB = 0;
  let sumA = 0;
  for (const [i, sg] of segs.entries()) {
    reqStr(shot, sg.label, L.label_max_chars, `breakdown segment ${i} label`);
    reqStr(shot, sg.beforeText, L.value_max_chars, `breakdown segment ${i} beforeText`);
    reqStr(shot, sg.afterText, L.value_max_chars, `breakdown segment ${i} afterText`);
    if (!(reqNum(shot, sg.before, `breakdown segment ${i} before`) >= 0)) throw new LimitError(`${shot.shot_id}: breakdown segment ${i} before must be >= 0`);
    if (!(reqNum(shot, sg.after, `breakdown segment ${i} after`) >= 0)) throw new LimitError(`${shot.shot_id}: breakdown segment ${i} after must be >= 0`);
    assertValueText(shot, sg.before, sg.beforeText, `breakdown segment ${i} before`);
    assertValueText(shot, sg.after, sg.afterText, `breakdown segment ${i} after`);
    sumB += sg.before;
    sumA += sg.after;
  }
  // TOTALS INVARIANT, per side: each stacked bar must BE its declared
  // whole — the same Sankey discipline applied to compositions.
  if (Math.abs(sumB - c.beforeTotal) > L.totals_tolerance_frac * Math.abs(c.beforeTotal)) {
    throw new LimitError(`${shot.shot_id}: TimeBreakdown2 totals invariant — before segments sum ${sumB} != beforeTotal ${c.beforeTotal}`);
  }
  if (Math.abs(sumA - c.afterTotal) > L.totals_tolerance_frac * Math.abs(c.afterTotal)) {
    throw new LimitError(`${shot.shot_id}: TimeBreakdown2 totals invariant — after segments sum ${sumA} != afterTotal ${c.afterTotal}`);
  }
  const segWins = segs.map((sg, i) => {
    const b = mechBindingOf(shot, sg, `TimeBreakdown2 element ${i} (segment)`);
    return b ? frames(ctx.fps, b.reveal[0], b.reveal[1]) : null;
  });
  const labelSize = L.label_font_px_at_1080 * s;
  const lh = labelSize * FONT_METRICS.garamond400.line_height;
  const headW = Math.max(
    measureText(c.beforeLabel, 'garamond700', labelSize),
    measureText(c.afterLabel, 'garamond700', labelSize),
  );
  const barX = plot.x + headW + 16 * s;
  const barW = plot.w - headW - 16 * s;
  const barH = Math.min(58 * s, plot.h * 0.17);
  const y1 = plot.y + plot.h * 0.16;
  const y2 = y1 + barH + plot.h * 0.17;
  const rows = [];
  for (const [ri, key] of ['before', 'after'].entries()) {
    const tot = key === 'before' ? c.beforeTotal : c.afterTotal;
    let x = barX;
    let prevRect = null;
    const rects = segs.map((sg, i) => {
      const w = (sg[key] / tot) * barW;
      // A5 pixel floor (fix-design v2): a nonzero segment that
      // paints narrower than MIN_PAINT_PX at 540p reads as
      // absence — refused here, where layout owns the floor
      // (the 0.4-in-1000 specimen painted ~0.56px and carried
      // no marker). A true zero keeps its zero-width rect on
      // this name; the absence MARKER is successor paint.
      if (sg[key] > 0 && (w / s) * 0.5 < MECH.MIN_PAINT_PX_540) {
        throw new LimitError(`${shot.shot_id}: TimeBreakdown2 segment ${i} (${key}) value ${sg[key]} paints ${((w / s) * 0.5).toFixed(2)}px at 540p, under the ${MECH.MIN_PAINT_PX_540}px floor — too small to draw honestly; merge it or change the encoding (fix-design v2 A5)`);
      }
      // §H (A2 + Hark's dust medium): neighbours share ONE
      // edge exactly — each rect's x derives from the
      // previous rect's ROUNDED x + w, never from rounding
      // the accumulated x and the width independently
      // (the independent rounding left sub-0.01px gaps and
      // overlaps that the dust guard then threw on for
      // valid splits: 24 of 4,851 in Hark's measurement).
      const rx = prevRect ? round2(prevRect.x + prevRect.w) : round2(x);
      const r = { x: rx, y: round2(ri === 0 ? y1 : y2), w: round2(w), h: round2(barH), color: CH.segCycle[i % CH.segCycle.length], win: segWins[i] };
      prevRect = r;
      x += w;
      return r;
    });
    rows.push({ rects, head: key === 'before' ? c.beforeLabel : c.afterLabel, y: ri === 0 ? y1 : y2 });
    // A11 (fix-design v2): near-equal segments in one row —
    // the legend carries both value texts, so the gate is the
    // refusal net for any future label-less form.
    assertDistinguishable(shot, `TimeBreakdown2 ${key} segment`, segs.map((sg, i) => ({
      label: sg.label, value: sg[key], extentPx: rects[i].w, hasLabel: true,
    })), s);
  }
  // M16 (fix-design v2): a segment that is zero in a row is
  // a FINDING (a class abolished, a channel closed), not an
  // absence: the successor marks it — an outline stub at the
  // segment's stack position with its value label above it.
  // Marker labels that collide fail the build.
  const markerLabels = [];
  const rowMarkers = rows.map((row, ri) => {
    const key = ri === 0 ? 'before' : 'after';
    const markers = [];
    segs.forEach((sg, i) => {
      if (sg[key] !== 0) return;
      const stubW = MECH.ZERO_MARKER_STUB_W_PX * s;
      const marker = {
        x: round2(row.rects[i].x - stubW / 2), y: round2(row.y),
        w: round2(stubW), h: round2(barH),
        color: CH.segCycle[i % CH.segCycle.length],
      };
      const txt = key === 'before' ? sg.beforeText : sg.afterText;
      const tw = measureText(txt, 'garamond700', labelSize);
      const lab = chartLabel(txt, round2(marker.x + stubW / 2 - tw / 2), round2(row.y - lh - 3 * s), tw, 'garamond700', labelSize, CH.gold, 'left', 'marker-label');
      for (const prev of markerLabels) {
        if (prev.y < lab.y + lab.h && lab.y < prev.y + prev.h && prev.x < lab.x + lab.w && lab.x < prev.x + prev.w) {
          throw new LimitError(`${shot.shot_id}: TimeBreakdown2 zero markers collide in the ${key} row — the zeros cannot be told apart`);
        }
      }
      markerLabels.push(lab);
      markers.push(marker);
    });
    return markers;
  });
  const labels = [];
  for (const row of rows) {
    labels.push(chartLabel(row.head, plot.x, row.y + barH / 2 - lh / 2, headW, 'garamond700', labelSize, CH.ink, 'right', 'axis-label'));
  }
  const legendItems = segs.map((sg) => ({ label: sg.label, valueText: `${sg.beforeText} » ${sg.afterText}`, color: '' }));
  const legend = donutLegend(shot, plot, legendItems, labelSize, s);
  if (legend.w > plot.w) throw new LimitError(`${shot.shot_id}: TimeBreakdown2 legend does not fit`);
  const legendRows = [];
  let ly = y2 + barH + 22 * s;
  for (const [i, sg] of segs.entries()) {
    if (ly + legend.lh > plot.y + plot.h) throw new LimitError(`${shot.shot_id}: TimeBreakdown2 legend overflows the plot`);
    legendRows.push({ x: round2(plot.x), y: round2(ly + legend.lh / 2 - 7 * s), chip: round2(14 * s), color: CH.segCycle[i % CH.segCycle.length] });
    labels.push(chartLabel(sg.label, plot.x + 24 * s, ly, measureText(sg.label, 'garamond400', labelSize), 'garamond400', labelSize, CH.ink, 'left', 'legend-label'));
    const vt = `${sg.beforeText} » ${sg.afterText}`;
    labels.push(chartLabel(vt, plot.x + 24 * s + measureText(sg.label, 'garamond400', labelSize) + 12 * s, ly, measureText(vt, 'garamond700', labelSize), 'garamond700', labelSize, CH.gold, 'left', 'legend-label'));
    ly += legend.lh + 10 * s;
  }
  return { rows: rows.map((r, ri) => ({ rects: r.rects, markers: rowMarkers[ri] })), labels: [...labels, ...markerLabels], legendRows };
}

// SINGLE-CHART CENTRING (owner order 2026-12-31, e10 delta fix 4):
// a unit grid (waffle) was left-pinned to the plot edge with its
// count readout beside it, leaving the right of the 16:9 frame
// empty. With chart.align 'center' (required by the validator from
// Episode 10) the grid + gap + readout is ONE group centred on the
// frame's vertical axis, clamped inside the plot. Absent = the
// legacy left-pinned origin (sealed episodes and goldens unchanged).
function unitGridOriginX(shot, ctx, plot, side, readoutW) {
  const c = shot.props.chart;
  if (c.align === undefined || c.align === null || c.align === 'left') return plot.x;
  if (c.align !== 'center') throw new LimitError(`${shot.shot_id}: ${shot.template} chart.align must be 'center' or 'left'`);
  const groupW = side + 42 * ctx.s + readoutW;
  const x = ctx.W / 2 - groupW / 2;
  return Math.min(Math.max(x, plot.x), plot.x + plot.w - groupW);
}

function buildUnitGrid(shot, ctx, plot, L) {
  const { s } = ctx;
  const c = shot.props.chart;
  reqNum(shot, c.total, 'unit grid total');
  reqNum(shot, c.highlighted, 'unit grid highlighted');
  reqStr(shot, c.countText, L.count_max_chars, 'unit grid countText');
  const n = Math.sqrt(c.total);
  if (!Number.isInteger(n) || c.total < 16 || c.total > 100) {
    throw new LimitError(`${shot.shot_id}: UnitGrid total must be a perfect square 16..100 (got ${c.total})`);
  }
  if (!Number.isInteger(c.highlighted) || c.highlighted < 0 || c.highlighted > c.total) {
    throw new LimitError(`${shot.shot_id}: UnitGrid highlighted must be an integer 0..total`);
  }
  const side = Math.min(plot.h, plot.w * 0.56);
  const cell = side / n;
  const gap = Math.max(2 * s, cell * 0.1);
  const countSize = L.count_font_px_at_1080 * s;
  const countH = countSize * FONT_METRICS.playfair900.line_height;
  const countW = measureText(c.countText, 'playfair900', countSize);
  const gx = unitGridOriginX(shot, ctx, plot, side, countW);
  const gy = plot.y + (plot.h - side) / 2;
  const cells = [];
  for (let i = 0; i < c.total; i++) {
    const cx = gx + (i % n) * cell;
    const cyy = gy + Math.floor(i / n) * cell;
    cells.push({
      x: round2(cx + gap / 2), y: round2(cyy + gap / 2),
      w: round2(cell - gap), h: round2(cell - gap),
      on: i < c.highlighted,
    });
  }
  const rx = gx + side + 42 * s;
  if (rx + countW > plot.x + plot.w) throw new LimitError(`${shot.shot_id}: UnitGrid count readout does not fit beside the grid`);
  const labels = [chartLabel(c.countText, rx, plot.y + plot.h / 2 - countH / 2, countW, 'playfair900', countSize, CH.gold, 'left', 'value-label')];
  return { cells, labels };
}

function buildUnitGrid2(shot, ctx, plot, L) {
  // UnitGrid2 (fix-design v2 §3): M13 — the `states` prop.
  // The original can show exactly ONE highlight count, so a
  // second narration beat ("five of twenty-five… then, after
  // the merger, nine") had no visual counterpart (LAB_06).
  // The successor carries a list of states; each state is a
  // payload element (highlighted + countText) with its own
  // window — a mechanism binding when the narration binds it,
  // an author reveal, or an equal slice of the chart window.
  // The validator makes >= 2 states mandatory when the shot's
  // bound elements span >= 2 cues (A10). Without `states`,
  // the successor is the original's single state exactly.
  // M12 plate fit is the dispatch's (A13).
  const { s } = ctx;
  const c = shot.props.chart;
  reqNum(shot, c.total, 'unit grid total');
  const n = Math.sqrt(c.total);
  if (!Number.isInteger(n) || c.total < 16 || c.total > 100) {
    throw new LimitError(`${shot.shot_id}: UnitGrid2 total must be a perfect square 16..100 (got ${c.total})`);
  }
  let states = c.states;
  if (states === undefined) {
    reqNum(shot, c.highlighted, 'unit grid highlighted');
    reqStr(shot, c.countText, L.count_max_chars, 'unit grid countText');
    states = [{ highlighted: c.highlighted, countText: c.countText }];
  }
  if (!Array.isArray(states) || states.length < 1 || states.length > 6) {
    throw new LimitError(`${shot.shot_id}: UnitGrid2 states must be a list of 1..6`);
  }
  for (const [i, st] of states.entries()) {
    if (!Number.isInteger(st.highlighted) || st.highlighted < 0 || st.highlighted > c.total) {
      throw new LimitError(`${shot.shot_id}: UnitGrid2 state ${i} highlighted must be an integer 0..total`);
    }
    reqStr(shot, st.countText, L.count_max_chars, `unit grid state ${i} countText`);
  }
  // Windows: binding first, then the state's own reveal, then
  // an equal slice of the chart window (the legacy single-
  // state form keeps win null = the chart window itself).
  const chartWin = c.reveal ?? [0, shot.duration_s];
  const stateWins = states.map((st, i) => {
    const b = mechBindingOf(shot, st, `UnitGrid2 element ${i} (state)`);
    if (b) return frames(ctx.fps, b.reveal[0], b.reveal[1]);
    if (Array.isArray(st.reveal)) return frames(ctx.fps, st.reveal[0], st.reveal[1]);
    if (states.length === 1) return null;
    const span = (chartWin[1] - chartWin[0]) / states.length;
    return frames(ctx.fps, chartWin[0] + i * span, chartWin[0] + (i + 1) * span);
  });
  const side = Math.min(plot.h, plot.w * 0.56);
  const cell = side / n;
  const gap = Math.max(2 * s, cell * 0.1);
  const readoutW = Math.max(...states.map((st) => measureText(st.countText, 'playfair900', L.count_font_px_at_1080 * s)));
  const gx = unitGridOriginX(shot, ctx, plot, side, readoutW);
  const gy = plot.y + (plot.h - side) / 2;
  const settled = states[states.length - 1];
  const cells = [];
  for (let i = 0; i < c.total; i++) {
    const cx = gx + (i % n) * cell;
    const cyy = gy + Math.floor(i / n) * cell;
    cells.push({
      x: round2(cx + gap / 2), y: round2(cyy + gap / 2),
      w: round2(cell - gap), h: round2(cell - gap),
      on: i < settled.highlighted,
    });
  }
  const countSize = L.count_font_px_at_1080 * s;
  const countH = countSize * FONT_METRICS.playfair900.line_height;
  const rx = gx + side + 42 * s;
  const labels = [];
  const stateGeos = states.map((st, i) => {
    const countW = measureText(st.countText, 'playfair900', countSize);
    if (rx + countW > plot.x + plot.w) throw new LimitError(`${shot.shot_id}: UnitGrid2 state ${i} count readout does not fit beside the grid`);
    const lab = chartLabel(st.countText, rx, plot.y + plot.h / 2 - countH / 2, countW, 'playfair900', countSize, CH.gold, 'left', 'value-label');
    // The painter shows exactly one state's count at a time
    // (stateIdx); time-multiplexed alternatives are not
    // simultaneous drawables, so only the settled (last)
    // state's label registers (chartRegistration skips `alt`).
    lab.stateIdx = i;
    if (i < states.length - 1) lab.alt = true;
    labels.push(lab);
    return { win: stateWins[i], highlighted: st.highlighted, countText: st.countText };
  });
  return { cells, labels, states: stateGeos };
}

function buildTimeline(shot, ctx, plot, L) {
  const { s } = ctx;
  const c = shot.props.chart;
  const a0 = monthIndex(c.axis?.from, `${shot.shot_id} axis.from`);
  const a1 = monthIndex(c.axis?.to, `${shot.shot_id} axis.to`);
  if (!(a1 > a0)) throw new LimitError(`${shot.shot_id}: TimelineChart axis is empty`);
  const events = c.events;
  if (!Array.isArray(events) || events.length < 1 || events.length > L.max_events) {
    throw new LimitError(`${shot.shot_id}: TimelineChart needs 1..${L.max_events} events`);
  }
  const evT = events.map((ev, i) => {
    reqStr(shot, ev.label, L.label_max_chars, `timeline event ${i} label`);
    const f = monthIndex(ev.from, `${shot.shot_id} event ${i} from`);
    const t = monthIndex(ev.to, `${shot.shot_id} event ${i} to`);
    if (!(t > f)) throw new LimitError(`${shot.shot_id}: timeline event ${i} ends before it starts`);
    if (f < a0 || t > a1 + 1) throw new LimitError(`${shot.shot_id}: timeline event ${i} lies outside the axis`);
    return { f, t };
  });
  const miles = c.milestones ?? [];
  if (miles.length > L.max_milestones) throw new LimitError(`${shot.shot_id}: TimelineChart allows at most ${L.max_milestones} milestones`);
  const miT = miles.map((m, i) => {
    reqStr(shot, m.label, L.milestone_max_chars, `timeline milestone ${i} label`);
    const at = monthIndex(m.at, `${shot.shot_id} milestone ${i} at`);
    if (at < a0 || at > a1) throw new LimitError(`${shot.shot_id}: timeline milestone ${i} lies outside the axis`);
    return at;
  });
  const labelSize = L.label_font_px_at_1080 * s;
  const lh = labelSize * FONT_METRICS.garamond400.line_height;
  const x = (m) => plot.x + ((m - a0) / (a1 - a0)) * plot.w;
  const axisY = plot.y + lh + 16 * s;
  const labels = [];
  // Milestone labels sit above the axis, centred on their point;
  // adjacent labels may not touch.
  const sorted = miles.map((m, i) => ({ m, at: miT[i] })).sort((p, q) => p.at - q.at);
  let prevRight = -Infinity;
  const mileGeo = [];
  for (const { m, at } of sorted) {
    const w = measureText(m.label, 'garamond700', labelSize);
    const cx = x(at);
    if (cx - w / 2 < prevRight + 6 * s) {
      throw new LimitError(`${shot.shot_id}: TimelineChart milestone labels collide — spread them or drop one`);
    }
    prevRight = cx + w / 2;
    mileGeo.push({ x: round2(cx), y: round2(axisY), r: round2(7 * s) });
    labels.push(chartLabel(m.label, cx - w / 2, plot.y, w, 'garamond700', labelSize, CH.gold, 'left', 'milestone-label'));
  }
  // Year ticks under the axis line.
  const ticks = [];
  for (let yr = Math.ceil(a0 / 12) * 12; yr <= a1; yr += ((a1 - a0) > 120 ? 60 : 12)) {
    ticks.push({ x: round2(x(yr)), text: String(yr / 12) });
    labels.push(chartLabel(String(yr / 12), Math.max(plot.x, Math.min(plot.x + plot.w - 80 * s, x(yr) - 40 * s)), axisY + 6 * s, 80 * s, 'garamond400', 36 * s, CH.muted, 'center', 'axis-label'));
  }
  const rowTop = axisY + 54 * s;
  const rowH = (plot.y + plot.h - rowTop) / events.length;
  const barH = Math.min(30 * s, rowH * 0.52);
  const bars = [];
  for (const [i, ev] of events.entries()) {
    const bx = x(evT[i].f);
    const bw = Math.max(4 * s, x(evT[i].t) - bx);
    const by = rowTop + i * rowH + (rowH - barH) / 2;
    bars.push({ x: round2(bx), y: round2(by), w: round2(bw), h: round2(barH), color: CH.goldWash, stroke: CH.gold });
    const lw = measureText(ev.label, 'garamond400', labelSize);
    const inside = lw + 16 * s <= bw;
    const lx = inside ? bx + 10 * s : bx + bw + 10 * s;
    if (!inside && lx + lw > plot.x + plot.w) {
      throw new LimitError(`${shot.shot_id}: timeline event ${i} label fits neither inside nor beside its bar`);
    }
    labels.push(chartLabel(ev.label, lx, by + barH / 2 - lh / 2, lw, 'garamond400', labelSize, CH.ink, 'left', 'event-label'));
  }
  return { axis: { x0: round2(plot.x), x1: round2(plot.x + plot.w), y: round2(axisY) }, ticks, milestones: mileGeo, bars, labels };
}

function buildTimeline2(shot, ctx, plot, L) {
  // TimelineChart2 (fix-design v2 §3): S1 plate fit is the
  // dispatch's (A13, buildFittedChart); the successor's own
  // change is M8 — milestone labels are CLAMPED inside the
  // plot by construction. On the original, a milestone at an
  // axis extreme centres its label on the point and the text
  // runs off the plate ("ESERVE" for "RESERVE: $64.9M" at the
  // axis start in the LAB_04 specimen). Here the label box is
  // clamped into the plot; if clamping would make two labels
  // touch, the build fails — a clipped or colliding label is
  // unrepresentable, never silently shipped.
  const { s } = ctx;
  const c = shot.props.chart;
  const a0 = monthIndex(c.axis?.from, `${shot.shot_id} axis.from`);
  const a1 = monthIndex(c.axis?.to, `${shot.shot_id} axis.to`);
  if (!(a1 > a0)) throw new LimitError(`${shot.shot_id}: TimelineChart2 axis is empty`);
  const events = c.events;
  if (!Array.isArray(events) || events.length < 1 || events.length > L.max_events) {
    throw new LimitError(`${shot.shot_id}: TimelineChart2 needs 1..${L.max_events} events`);
  }
  const evT = events.map((ev, i) => {
    reqStr(shot, ev.label, L.label_max_chars, `timeline event ${i} label`);
    const f = monthIndex(ev.from, `${shot.shot_id} event ${i} from`);
    const t = monthIndex(ev.to, `${shot.shot_id} event ${i} to`);
    if (!(t > f)) throw new LimitError(`${shot.shot_id}: timeline event ${i} ends before it starts`);
    if (f < a0 || t > a1 + 1) throw new LimitError(`${shot.shot_id}: timeline event ${i} lies outside the axis`);
    return { f, t };
  });
  const miles = c.milestones ?? [];
  if (miles.length > L.max_milestones) throw new LimitError(`${shot.shot_id}: TimelineChart2 allows at most ${L.max_milestones} milestones`);
  const miT = miles.map((m, i) => {
    reqStr(shot, m.label, L.milestone_max_chars, `timeline milestone ${i} label`);
    const at = monthIndex(m.at, `${shot.shot_id} milestone ${i} at`);
    if (at < a0 || at > a1) throw new LimitError(`${shot.shot_id}: timeline milestone ${i} lies outside the axis`);
    return at;
  });
  // Round 3 root fix: a bound element paints on its OWN
  // binding window (win, frames), never the whole-chart
  // reveal/stagger — the sync record claimed per-element
  // arrival while paint dumped the whole chart at once
  // (E21 mech region/progression FAIL on all 4 shots).
  // Unbound elements carry win: null and paint on the
  // chart window, exactly as before.
  const winOf = (el, label) => {
    const b = mechBindingOf(shot, el, label);
    return b ? frames(ctx.fps, b.reveal[0], b.reveal[1]) : null;
  };
  const leaders = [];
  const labelSize = L.label_font_px_at_1080 * s;
  const lh = labelSize * FONT_METRICS.garamond400.line_height;
  const x = (m) => plot.x + ((m - a0) / (a1 - a0)) * plot.w;
  const axisY = plot.y + lh + 16 * s;
  const labels = [];
  // Milestone labels above the axis, clamped into the plot
  // (M8); adjacent labels may not touch, before or after the
  // clamp.
  const sorted = miles.map((m, i) => ({ m, at: miT[i] })).sort((p, q) => p.at - q.at);
  let prevRight = -Infinity;
  const mileGeo = [];
  for (const { m, at } of sorted) {
    const w = measureText(m.label, 'garamond700', labelSize);
    const cx = x(at);
    const lx = Math.min(Math.max(cx - w / 2, plot.x), plot.x + plot.w - w);
    if (lx < prevRight + 6 * s) {
      throw new LimitError(`${shot.shot_id}: TimelineChart2 milestone labels collide — spread them or drop one`);
    }
    prevRight = lx + w;
    const win = winOf(m, 'TimelineChart2 milestone');
    mileGeo.push({ x: round2(cx), y: round2(axisY), r: round2(13 * s), win });
    const lab = chartLabel(m.label, lx, plot.y, w, 'garamond700', labelSize, CH.gold, 'left', 'milestone-label');
    // The label sits above the axis, displaced from its
    // point: a leader line carries the association on
    // screen and in the mech record (A2) — never a bare
    // displaced label (E21 label-association FAIL).
    lab.leader = true;
    labels.push(lab);
    leaders.push({ x0: round2(Math.min(Math.max(cx, lx), lx + w)), y0: round2(plot.y + lh), x1: round2(cx), y1: round2(axisY - 14 * s), win });
  }
  // Year ticks under the axis line. Long spans step by
  // 2/5/10/20 years so adjacent 48px tick labels can never
  // overlap (a 40-year axis ticked yearly collided by
  // construction and made the template unusable for the
  // multi-decade spans it exists to show; E21, 2026-12-13).
  const ticks = [];
  const pxPerYear = plot.w / ((a1 - a0) / 12);
  const tickYears = [1, 2, 5, 10, 20].find((y) => y * pxPerYear >= 96 * s) ?? 20;
  for (let yr = Math.ceil(a0 / (12 * tickYears)) * 12 * tickYears; yr <= a1; yr += 12 * tickYears) {
    ticks.push({ x: round2(x(yr)), text: String(yr / 12) });
    labels.push(chartLabel(String(yr / 12), Math.max(plot.x, Math.min(plot.x + plot.w - 80 * s, x(yr) - 40 * s)), axisY + 6 * s, 80 * s, 'garamond400', 36 * s, CH.muted, 'center', 'axis-label'));
  }
  const rowTop = axisY + 54 * s;
  // S1 (successor geometry): rows are PACKED — a row is its
  // bar plus a fixed breathing gap, not an equal share of the
  // whole plot height. On the original, four events spread
  // over the full plot and the plate read near-empty between
  // thin bars; here the payload occupies a compact band and
  // the A13 fit hugs the plate to it. When the events are
  // many, the packed height exceeds the plot and the rows
  // take the available share exactly as the original's do.
  const rowAvail = (plot.y + plot.h - rowTop) / events.length;
  // Full-frame event (owner 2026-12-14): rows distribute over
  // the plot height with tall bars, not a packed top strip.
  const barH = Math.min(110 * s, rowAvail * 0.52);
  const rowH = rowAvail;
  const bars = [];
  for (const [i, ev] of events.entries()) {
    const bx = x(evT[i].f);
    const bw = Math.max(4 * s, x(evT[i].t) - bx);
    const by = rowTop + i * rowH + (rowH - barH) / 2;
    const win = winOf(ev, `TimelineChart2 event ${i}`);
    // Stronger fill than the legacy wash: a bound bar's
    // arrival must be visible to the viewer (and measurable
    // as a region change), not a 0.14-alpha tint.
    bars.push({ x: round2(bx), y: round2(by), w: round2(bw), h: round2(barH), color: 'rgba(201,170,115,0.12)', stroke: CH.gold, win });
    const lw = measureText(ev.label, 'garamond400', labelSize);
    const inside = lw + 16 * s <= bw;
    // Beside the bar on whichever side fits (round 3: a
    // narrow fitted plot refused a December bar whose label
    // fits on the left); neither side fitting still refuses.
    let lx = inside ? bx + 10 * s : bx + bw + 10 * s;
    let labelSide = 'right';
    if (!inside && lx + lw > plot.x + plot.w) {
      lx = bx - 10 * s - lw;
      labelSide = 'left';
      if (lx < plot.x) {
        throw new LimitError(`${shot.shot_id}: timeline event ${i} label fits neither inside nor beside its bar`);
      }
    }
    const lab = chartLabel(ev.label, lx, by + barH / 2 - lh / 2, lw, 'garamond400', labelSize, CH.ink, 'left', 'event-label');
    if (!inside) {
      lab.leader = true;
      leaders.push(labelSide === 'right'
        ? { x0: round2(bx + bw), y0: round2(by + barH / 2), x1: round2(lx - 4 * s), y1: round2(by + barH / 2), win }
        : { x0: round2(bx), y0: round2(by + barH / 2), x1: round2(lx + lw + 4 * s), y1: round2(by + barH / 2), win });
    }
    labels.push(lab);
  }
  // Span wash (owner 2026-12-14): the period between the first
  // and last milestone is shaded across the full row area with
  // its length labelled at centre — the timeline's subject
  // fills the frame instead of a thin top strip over empty
  // plate.
  let span = null;
  const spanPts = mileGeo.length >= 2 ? mileGeo.map((m) => m.x)
    : events.flatMap((ev, i) => [x(evT[i].f), x(evT[i].t)]);
  if (spanPts.length >= 2 && Math.max(...spanPts) - Math.min(...spanPts) > 200 * s) {
    const sx0 = Math.min(...spanPts);
    const sx1 = Math.max(...spanPts);
    span = { x: round2(sx0), y: round2(rowTop), w: round2(sx1 - sx0), h: round2(plot.y + plot.h - rowTop) };
    const years = Math.round(((mileGeo.length >= 2 ? Math.max(...miT) - Math.min(...miT) : Math.max(...evT.map((e) => e.t)) - Math.min(...evT.map((e) => e.f)))) / 12);
    if (years >= 2 && span.w > 300 * s && events.length <= 2) {
      const txt = `${years} YEARS`;
      const tw = measureText(txt, 'playfair700', 54 * s);
      labels.push(chartLabel(txt, sx0 + (sx1 - sx0) / 2 - tw / 2, rowTop + span.h / 2 - 54 * s * 0.65, tw, 'playfair700', 54 * s, CH.gold, 'left', 'span-label'));
    }
  }
  return { axis: { x0: round2(plot.x), x1: round2(plot.x + plot.w), y: round2(axisY) }, ticks, milestones: mileGeo, bars, labels, span, leaders };
}

/* ------------------------------------------------------------------
 * SCENE-AS-EVENT LAYER (motion prototype on b53606a1).
 * Runs ONLY for shots carrying an event prop (events.mjs
 * EVENT_PROP_KEYS) or a NumberCard compare; every other shot skips
 * this whole block, so its elements, registration and paint are
 * unchanged. Geometry is decided here, never in the component, and
 * every event element is checked by assertEventClearance (no overlap
 * with text / plates / credit / other event elements / protected
 * faces, inside the safe area) — a violation throws LimitError and the
 * render fails, the library's standing enforcement mechanism.
 * ------------------------------------------------------------------ */

function eventOut(shot, out, label) {
  const o = out ?? shot.duration_s;
  if (!(o > 0 && o <= shot.duration_s + 1e-6)) {
    throw new LimitError(`${shot.shot_id}: ${label} out=${o} outside the shot`);
  }
  return o;
}

// The camera a photo element rides, as {scale, x, y} at progress p.
function photoCamAt(shot, photoEl, p) {
  if (photoEl.campath) {
    return cameraPathAt(photoEl.campath.keys, p * shot.duration_s);
  }
  if (photoEl.parallax) {
    const c = cameraPathAt(photoEl.parallax.keys, p * shot.duration_s);
    return parallaxLayer(c, 1); // faces ride the subject layer
  }
  const c = photoEl.camera;
  if (!c) return { scale: 1, x: 0, y: 0 };
  return { scale: c.scaleFrom + (c.scaleTo - c.scaleFrom) * p, x: c.txFrom + (c.txTo - c.txFrom) * p, y: (c.tyFrom ?? 0) + ((c.tyTo ?? 0) - (c.tyFrom ?? 0)) * p };
}

export function validateCameraPath(shot, cp) {
  if (!cp || !Array.isArray(cp.keys) || cp.keys.length < 2) {
    throw new LimitError(`${shot.shot_id}: camera_path needs at least 2 keys`);
  }
  let prev = -Infinity;
  const keys = cp.keys.map((k, i) => {
    const at = resolveBeat(shot, k.at, `camera_path key ${i}`, LimitError);
    if (at < prev) throw new LimitError(`${shot.shot_id}: camera_path key times must be non-decreasing`);
    prev = at;
    const scale = k.scale ?? 1;
    if (!(scale >= 1.0 && scale <= 1.4)) throw new LimitError(`${shot.shot_id}: camera_path key ${i} scale ${scale} outside [1.0, 1.4]`);
    const x = k.x ?? 0;
    const y = k.y ?? 0;
    // Edge rule: a pan may never expose the frame edge — |offset| is
    // bounded by the overscan the scale buys (50 * (scale - 1) % of frame).
    const lim = 50 * (scale - 1) + 1e-9;
    if (Math.abs(x) > lim || Math.abs(y) > lim) {
      throw new LimitError(`${shot.shot_id}: camera_path key ${i} pan (${x}, ${y})% exceeds the ${round2(lim)}% overscan of scale ${scale} — the frame edge would show`);
    }
    const blur = k.blur ?? 0;
    if (!(blur >= 0 && blur <= 12)) throw new LimitError(`${shot.shot_id}: camera_path key ${i} blur ${blur} outside [0, 12] px@1080`);
    return { at: round2(at), scale, x, y, blur };
  });
  return { keys };
}

function validateParallax(shot, px) {
  if (!px || !Array.isArray(px.layers) || px.layers.length < 2 || px.layers.length > 3) {
    throw new LimitError(`${shot.shot_id}: parallax needs 2-3 layers (tools/prep_parallax.py output)`);
  }
  const layers = px.layers.map((l, i) => {
    if (typeof l.file !== 'string' || !/\.png$/i.test(l.file)) throw new LimitError(`${shot.shot_id}: parallax layer ${i} must be a PNG layer file`);
    if (!(Number.isInteger(l.depth) && l.depth >= 0 && l.depth <= 2)) throw new LimitError(`${shot.shot_id}: parallax layer ${i} depth must be 0, 1 or 2`);
    return { file: l.file, depth: l.depth };
  });
  for (let i = 1; i < layers.length; i++) {
    if (layers[i].depth <= layers[i - 1].depth) throw new LimitError(`${shot.shot_id}: parallax layers must be ordered far -> near with increasing depth`);
  }
  let keys = null;
  if (shot.props.camera_path) {
    keys = validateCameraPath(shot, shot.props.camera_path).keys;
  } else {
    keys = parallaxKeys(px.move, shot.duration_s, px.amount ?? 1);
    if (!keys) throw new LimitError(`${shot.shot_id}: parallax.move must be push | pull | pan-left | pan-right`);
  }
  // The nearest layer moves most: it must still cover the frame.
  const maxDepth = layers[layers.length - 1].depth;
  for (let i = 0; i <= 12; i++) {
    const c = parallaxLayer(cameraPathAt(keys, (i / 12) * shot.duration_s), maxDepth);
    const lim = 50 * (c.scale - 1) + 1e-6;
    if (Math.abs(c.x) > lim || Math.abs(c.y) > lim) {
      throw new LimitError(`${shot.shot_id}: parallax near layer pans past its overscan — reduce amount`);
    }
  }
  return { layers, keys, gain: PARALLAX_GAIN };
}

// Hero diagram (E21 premium extension): props.diagram with a
// `layout` ('loop' | 'chain' | 'web') paints a glass
// node/edge diagram over a PhotoFull / PhotoCard /
// KineticStatement / QuoteCard host. Without `layout` the legacy
// DocPage diagram below is unchanged. Geometry is decided here:
// panel (host text keeps its own band — Quote/Kinetic host text
// moves to the top band, Photo hosts keep the bottom band),
// node boxes, measured title/sub/value text elements, icon
// slots, and cubic-bezier edges recorded as sampled paths so
// clearance judges the curve itself, never its bounding box.
// No transformed text, no particles, no invented numbers: a
// node value must carry valueText + a claim binding.
const HERO_DIAGRAM_HOSTS = new Set(['PhotoFull', 'PhotoCard', 'KineticStatement', 'QuoteCard']);
const HERO_DIAGRAM_LAYOUTS = new Set(['loop', 'chain', 'web']);

function heroDiagramPanel(shot, ctx, elements) {
  const { H, s, safe } = ctx;
  const host = elements.filter((e) => ['text', 'plate', 'credit'].includes(e.kind));
  let top = safe.y;
  let bottom = safe.bottom;
  const credit = host.find((e) => e.kind === 'credit');
  if (shot.template === 'QuoteCard' || shot.template === 'KineticStatement') {
    // Host typography takes the top band; the diagram owns the
    // rest. Only bbox.y moves — text is never transformed.
    const movable = host.filter((e) => e.kind !== 'credit');
    if (movable.length) {
      const dy = safe.y - Math.min(...movable.map((e) => e.bbox.y));
      for (const e of movable) e.bbox = { ...e.bbox, y: round2(e.bbox.y + dy) };
      top = Math.max(...movable.map((e) => e.bbox.y + e.bbox.h)) + 20 * s;
    }
    if (credit) bottom = Math.min(bottom, credit.bbox.y - 14 * s);
  } else {
    const lower = host.filter((e) => e.bbox.y > H * 0.55);
    const upper = host.filter((e) => e.kind !== 'credit' && e.bbox.y < H * 0.30);
    if (upper.length && lower.every((e) => e.kind === 'credit')) {
      top = Math.max(...upper.map((e) => e.bbox.y + e.bbox.h)) + 20 * s;
      if (credit) bottom = Math.min(bottom, credit.bbox.y - 14 * s);
    } else if (lower.length) {
      bottom = Math.min(...lower.map((e) => e.bbox.y)) - 18 * s;
    }
  }
  const panel = {
    x: round2(safe.x + 8 * s), y: round2(top),
    w: round2(safe.w - 16 * s), h: round2(bottom - top),
  };
  if (panel.h < 340 * s || panel.w < 700 * s) {
    throw new LimitError(`${shot.shot_id}: hero diagram panel ${Math.round(panel.w)}x${Math.round(panel.h)}px is too small beside the ${shot.template} host text — shorten the host text or pick another host`);
  }
  return panel;
}

function heroNodeCenters(layout, n, panel, s) {
  const cx = panel.x + panel.w / 2;
  const cy = panel.y + panel.h / 2;
  const pt = (fx, fy) => [panel.x + panel.w * fx, panel.y + panel.h * fy];
  if (layout === 'chain') {
    // Equal slots: with the node-width cap below, every connector
    // keeps a visible run between boxes (owner-found E21_02 defect:
    // 540px boxes on 577px centres left a 37px gap, so the edge was
    // only a flashing arrowhead).
    return Array.from({ length: n }, (_, i) => pt((i + 0.5) / n, 0.5));
  }
  if (layout === 'web' && n === 5) {
    return [pt(0.16, 0.24), pt(0.84, 0.24), pt(0.5, 0.52), pt(0.16, 0.82), pt(0.84, 0.82)];
  }
  if (layout === 'web' && n === 4) {
    return [pt(0.18, 0.26), pt(0.82, 0.26), pt(0.18, 0.78), pt(0.82, 0.78)];
  }
  // loop (and generic web): a ring, first node at the top.
  return Array.from({ length: n }, (_, i) => {
    const a = -Math.PI / 2 + (2 * Math.PI * i) / n;
    return [cx + Math.cos(a) * panel.w * 0.33, cy + Math.sin(a) * panel.h * 0.34];
  });
}

function rectBorderPoint(box, toward, pad) {
  const cx = box.x + box.w / 2;
  const cy = box.y + box.h / 2;
  const dx = toward[0] - cx;
  const dy = toward[1] - cy;
  if (dx === 0 && dy === 0) return [cx, cy];
  const tx = dx !== 0 ? (box.w / 2 + pad) / Math.abs(dx) : Infinity;
  const ty = dy !== 0 ? (box.h / 2 + pad) / Math.abs(dy) : Infinity;
  const t = Math.min(tx, ty);
  return [cx + dx * t, cy + dy * t];
}

function cubicAt(p0, c1, c2, p1, u) {
  const v = 1 - u;
  return [
    v * v * v * p0[0] + 3 * v * v * u * c1[0] + 3 * v * u * u * c2[0] + u * u * u * p1[0],
    v * v * v * p0[1] + 3 * v * v * u * c1[1] + 3 * v * u * u * c2[1] + u * u * u * p1[1],
  ];
}

function heroDiagramElements(shot, ctx, elements) {
  const { s, fps } = ctx;
  const dg = shot.props.diagram;
  // One visual idea (owner ruling 2026-12-14): the narration
  // statement/quote bar does not paint beside a diagram — the
  // diagram title is the headline, nodes reveal one at a time.
  // The statement prop remains in the shotlist for text fidelity
  // and word-sync; it simply is not a competing painted layer.
  for (let i = elements.length - 1; i >= 0; i--) {
    const e = elements[i];
    if (['statement', 'quote', 'attribution'].includes(e.role)
        || /:(statement|quote|attribution)-plate/.test(e.id)) {
      elements.splice(i, 1);
    }
  }
  if (dg.layout === 'dials') {
    throw new LimitError(`${shot.shot_id}: diagram.layout 'dials' is deleted — qualitative dials are decoration, not a mechanism; use a connected loop/chain/web diagram (>=3 nodes, complete edges), a chart, or the real asset`);
  }
  if (!HERO_DIAGRAM_LAYOUTS.has(dg.layout)) {
    throw new LimitError(`${shot.shot_id}: diagram.layout must be loop | chain | web`);
  }
  if (!HERO_DIAGRAM_HOSTS.has(shot.template)) {
    throw new LimitError(`${shot.shot_id}: hero diagram (layout=${dg.layout}) needs a PhotoFull | PhotoCard | KineticStatement | QuoteCard host — ${shot.template} does not paint the event layer for it`);
  }
  const nodes = dg.nodes;
  if (!Array.isArray(nodes) || nodes.length < 3 || nodes.length > 6) {
    throw new LimitError(`${shot.shot_id}: hero diagram needs 3-6 nodes — a 2-node chain is two boxes with an arrow, not a mechanism (slideshow, not motion)`);
  }
  if (!Array.isArray(dg.steps) || dg.steps.length !== nodes.length) {
    throw new LimitError(`${shot.shot_id}: diagram.steps needs one beat per node`);
  }
  const steps = dg.steps.map((b, i) => resolveBeat(shot, b, `diagram step ${i}`, LimitError));
  for (let i = 1; i < steps.length; i++) {
    // One element at a time: reveals closer than 0.4s read as a
    // single flash, not a sequence the viewer can follow
    // (owner ruling 2026-12-14, E21 DANGER AND OPPORTUNITY).
    if (steps[i] < steps[i - 1] + 0.4 - 1e-6) {
      throw new LimitError(`${shot.shot_id}: diagram steps must be >= 0.4s apart and in node order (one element at a time)`);
    }
  }
  // Reading load: every painted word competes — host statement /
  // quote / caption + diagram title + node text/sub. Over budget
  // refuses: shorten the headline, drop sublabels, or do not
  // build the diagram scene at all (owner ruling 2026-12-14).
  {
    // Statement/quote bars are suppressed beside a diagram (above);
    // only painted words count: caption + title + nodes.
    const hostText = shot.props.caption?.text ?? '';
    const painted = wordCount(hostText) + wordCount(dg.title ?? '')
      + nodes.reduce((a, nd) => a + wordCount(nd.text) + wordCount(nd.sub ?? ''), 0);
    const budget = 6 + 2.6 * shot.duration_s;
    if (painted > budget) {
      throw new LimitError(`${shot.shot_id}: diagram reading load ${painted} words in ${shot.duration_s}s exceeds budget ${budget.toFixed(1)} — fewer words on screen or no diagram scene`);
    }
  }
  const out = eventOut(shot, dg.out, 'diagram');
  const firstPaint = Math.min(steps[0],
    dg.title != null ? resolveBeat(shot, dg.titleAt ?? 0.1, 'diagram.titleAt', LimitError) : Infinity);
  if (firstPaint > G.first_painted_max_s + 1e-6) {
    throw new LimitError(`${shot.shot_id}: diagram first painted element at ${round2(firstPaint)}s > ${G.first_painted_max_s}s — empty opening`);
  }
  // Connector sync (owner 2026-12-15): the old shot-start
  // deadline forced nodes early, off their narration words.
  // A connector draws WITH its target node (<=0.35s after
  // both endpoints are visible), whenever narration lands it.
  for (const e of (Array.isArray(dg.edges) ? dg.edges : [])) {
    const from = Array.isArray(e) ? e[0] : e?.from;
    const to = Array.isArray(e) ? e[1] : e?.to;
    // Explicit-at / fray edges are authored deliberate late
    // draws (borrow-back, fraying web) — exempt.
    if (!Array.isArray(e) && (e?.at !== undefined || e?.fray !== undefined)) continue;
    const draw = steps[to] ?? steps[1];
    const both = Math.max(steps[to] ?? 0, steps[from] ?? 0);
    if (draw - both > 0.35 + 1e-6) {
      throw new LimitError(`${shot.shot_id}: diagram connector draws ${round2(draw - both)}s after both nodes visible — nodes float unconnected`);
    }
  }
  // Animation must COMPLETE with a readable hold before the shot
  // ends (owner-found E21_02/E21_08/E21_10: connector/icon still
  // drawing at the cut, short shots flashing past). Draw speed
  // adapts below so completion lands >=1.2s before out; a step
  // too late even for the fastest draw refuses.
  if (out - steps[steps.length - 1] < 1.55 - 1e-6) {
    throw new LimitError(`${shot.shot_id}: diagram last node animation cannot complete with 1.2s hold (step at ${steps[steps.length - 1]}s, out ${out}s)`);
  }
  nodes.forEach((nd, i) => {
    if (typeof nd.text !== 'string' || !nd.text.trim() || nd.text.length > 24) {
      throw new LimitError(`${shot.shot_id}: diagram node ${i} text must be 1-24 chars`);
    }
    if (nd.sub !== undefined && (typeof nd.sub !== 'string' || !nd.sub.trim() || nd.sub.length > 34)) {
      throw new LimitError(`${shot.shot_id}: diagram node ${i} sub must be 1-34 chars`);
    }
    if (nd.icon !== undefined && !ICONS[nd.icon]) {
      throw new LimitError(`${shot.shot_id}: diagram node ${i} icon ${JSON.stringify(nd.icon)} is not in the built-in set (${ICON_NAMES.join(', ')})`);
    }
    // Status polarity (broadcast standard, owner 2026-12-31): a status
    // mark is always declared with its polarity — positive/verified =
    // check; violation/omission/disqualification/missing = cross or
    // stamp. The bare glyph is never a free icon.
    if (nd.status !== undefined) {
      const st = nd.status;
      if (!st || typeof st !== 'object' || !STATUS_MARKS[st.polarity]
          || !STATUS_MARKS[st.polarity].includes(st.mark)) {
        throw new LimitError(`${shot.shot_id}: diagram node ${i} status must be {polarity: positive, mark: check} or {polarity: negative, mark: cross | stamp}`);
      }
      if (nd.icon !== undefined) {
        throw new LimitError(`${shot.shot_id}: diagram node ${i} carries both icon and status — the status mark is the node's icon`);
      }
    } else if (nd.icon !== undefined && (STATUS_MARKS.positive.includes(nd.icon) || STATUS_MARKS.negative.includes(nd.icon))) {
      throw new LimitError(`${shot.shot_id}: diagram node ${i} icon ${JSON.stringify(nd.icon)} is a status mark — declare it as status {polarity, mark}`);
    }
    const hasValue = nd.value !== undefined || nd.valueText !== undefined;
    if (hasValue) {
      if (!(typeof nd.value === 'number' && Number.isFinite(nd.value)) || typeof nd.valueText !== 'string') {
        throw new LimitError(`${shot.shot_id}: diagram node ${i} value needs both a numeric value and its valueText`);
      }
      if (typeof nd.claim !== 'string' || !nd.claim.trim()) {
        throw new LimitError(`${shot.shot_id}: diagram node ${i} shows ${nd.valueText} with no claim binding — diagram numbers are claim-bound only, never invented`);
      }
      assertValueText(shot, nd.value, nd.valueText, `diagram node ${i}`);
    }
  });
  let edgeSpecs = dg.edges;
  if (edgeSpecs === undefined) {
    edgeSpecs = [];
    for (let i = 1; i < nodes.length; i++) edgeSpecs.push({ from: i - 1, to: i });
    if (dg.layout === 'loop') edgeSpecs.push({ from: nodes.length - 1, to: 0 });
  }
  if (!Array.isArray(edgeSpecs) || edgeSpecs.length > 10) {
    throw new LimitError(`${shot.shot_id}: diagram.edges must be a list of at most 10 edges`);
  }
  // Connector completeness (owner-found E21_02/E21_08 defects): an
  // explicit partial edge list silently suppressed the auto chain,
  // leaving a node unconnected on screen. Chain/loop must connect
  // every consecutive pair; web must touch every node. Dials are
  // gauges, not a flow, and carry no connector requirement.
  {
    const has = (a, b) => edgeSpecs.some((e) => e && e.from === a && e.to === b);
    if (dg.layout === 'chain' || dg.layout === 'loop') {
      const pairs = nodes.map((_, i) => [i, (i + 1) % nodes.length])
        .filter(([a, b]) => dg.layout === 'loop' || b !== 0);
      for (const [a, b] of pairs) {
        if (!has(a, b)) {
          throw new LimitError(`${shot.shot_id}: diagram ${dg.layout} is missing connector ${a}->${b} — every node must be connected on screen`);
        }
      }
    } else if (dg.layout === 'web') {
      for (let i = 0; i < nodes.length; i++) {
        if (!edgeSpecs.some((e) => e && (e.from === i || e.to === i))) {
          throw new LimitError(`${shot.shot_id}: diagram web node ${i} has no connector — every node must be connected on screen`);
        }
      }
    }
  }
  const panel = heroDiagramPanel(shot, ctx, elements);
  const titleAt = dg.title !== undefined
    ? resolveBeat(shot, dg.titleAt ?? 0.1, 'diagram.titleAt', LimitError)  // headline first, immediately
    : null;
  if (dg.title !== undefined && (typeof dg.title !== 'string' || !dg.title.trim() || dg.title.length > 48)) {
    throw new LimitError(`${shot.shot_id}: diagram title must be 1-48 chars`);
  }
  const content = { ...panel };
  if (dg.title) { content.y += 66 * s; content.h -= 66 * s; }
  const n = nodes.length;
  const nodeW = Math.min(
    (dg.layout === 'web' ? 440 : 540) * s,
    content.w / Math.max(2, Math.ceil(n / 2)) - 60 * s,
    content.w * 0.36,
    // Connector run: chain boxes must leave >=100px between
    // neighbours for the edge + arrowhead to read; loop boxes must
    // not overlap the ring neighbours and hide their connectors
    // behind box corners (owner-found E21_02/E21_08).
    dg.layout === 'chain' ? content.w / n - 100 * s
      : dg.layout === 'loop' ? content.w * 0.26
        : Infinity,
  );
  const nodeH = Math.min(250 * s, content.h * 0.42);
  const centers = heroNodeCenters(dg.layout, n, content, s);
  const nodeBoxes = centers.map(([cx, cy]) => ({
    x: round2(Math.min(Math.max(cx - nodeW / 2, panel.x + 10 * s), panel.x + panel.w - nodeW - 10 * s)),
    y: round2(Math.min(Math.max(cy - nodeH / 2, content.y + 8 * s), panel.y + panel.h - nodeH - 10 * s)),
    w: round2(nodeW), h: round2(nodeH),
  }));
  const nodeId = (i) => `${shot.shot_id}:diagram-node-${i}`;
  // Panel plate first (paint order), then edges under the nodes.
  elements.push({
    id: `${shot.shot_id}:diagram-panel`, shot_id: shot.shot_id, kind: 'plate', plate: true,
    heroPanel: true, bbox: panel,
    frames: frames(fps, Math.max(0, (titleAt ?? steps[0]) - 0.2), out),
  });
  if (dg.title) {
    const fit = fitText(dg.title, {
      fontKey: 'garamond700', startSize: 44 * s, minSize: 36 * s,
      maxWidth: panel.w - 64 * s, maxLines: 1, letterSpacing: 4 * s,
    });
    elements.push({
      id: `${shot.shot_id}:diagram-title`, shot_id: shot.shot_id, kind: 'text',
      role: 'diagram-title', text: dg.title, fontKey: 'garamond700',
      fontSize: round2(fit.size), plate: true, letterSpacing: round2(4 * s),
      parent: `${shot.shot_id}:diagram-panel`,
      bbox: { x: round2(panel.x + 32 * s), y: round2(panel.y + 20 * s), w: round2(fit.width), h: round2(fit.height) },
      frames: frames(fps, titleAt, out),
    });
  }
  const panelCx = panel.x + panel.w / 2;
  const panelCy = content.y + content.h / 2;
  edgeSpecs.forEach((es, ei) => {
    const { from, to } = es ?? {};
    if (!Number.isInteger(from) || !Number.isInteger(to)
        || from < 0 || to < 0 || from >= n || to >= n || from === to) {
      throw new LimitError(`${shot.shot_id}: diagram edge ${ei} from/to must be distinct node indices in [0, ${n})`);
    }
    const at = es.at !== undefined
      ? resolveBeat(shot, es.at, `diagram edge ${ei}`, LimitError)
      : Math.max(steps[from], steps[to]);
    if (at < Math.min(steps[from], steps[to]) - 1e-6) {
      throw new LimitError(`${shot.shot_id}: diagram edge ${ei} draws at ${at}s before either endpoint node exists`);
    }
    // Edge draw adapts (0.35-0.75s) so it always completes with
    // >=1.2s settled hold; later than that refuses — the connector
    // must never flash and die at the cut (owner-found E21_02).
    if (out - at < 1.55 - 1e-6) {
      throw new LimitError(`${shot.shot_id}: diagram edge ${ei} animation cannot complete with 1.2s hold (draws at ${at}s, out ${out}s)`);
    }
    const drawDur = Math.min(0.75, out - 1.2 - at);
    let fray = null;
    if (es.fray !== undefined) {
      const frayAt = resolveBeat(shot, es.fray, `diagram edge ${ei} fray`, LimitError);
      if (frayAt < at + 0.5 || out - frayAt < 0.3) {
        throw new LimitError(`${shot.shot_id}: diagram edge ${ei} fray at ${frayAt}s needs 0.5s drawn before it and 0.3s of frayed hold after`);
      }
      fray = { at: round2(frayAt) };
    }
    const a = nodeBoxes[from];
    const b = nodeBoxes[to];
    const ac = [a.x + a.w / 2, a.y + a.h / 2];
    const bc = [b.x + b.w / 2, b.y + b.h / 2];
    // A chain's return (borrow-back) edge leaves and lands on the
    // nodes' bottom borders and sweeps underneath the whole chain,
    // so it can never cross the middle node.
    const chainReturn = dg.layout === 'chain' && to < from;
    const p0 = chainReturn ? [ac[0], a.y + a.h + 8 * s] : rectBorderPoint(a, bc, 8 * s);
    const p1 = chainReturn ? [bc[0], b.y + b.h + 14 * s] : rectBorderPoint(b, ac, 14 * s);
    const dx = p1[0] - p0[0];
    const dy = p1[1] - p0[1];
    const len = Math.max(1, Math.hypot(dx, dy));
    let bow = es.bow !== undefined ? es.bow * s : null;
    if (bow === null) {
      if (dg.layout === 'loop') {
        // Bow away from the ring centre.
        const mx = (p0[0] + p1[0]) / 2 - panelCx;
        const my = (p0[1] + p1[1]) / 2 - panelCy;
        const side = Math.sign((-dy / len) * mx + (dx / len) * my) || 1;
        bow = side * Math.min(120 * s, len * 0.28);
      } else if (dg.layout === 'chain') {
        // Sign: the normal flips with direction; the return
        // edge must bow DOWN under the chain either way.
        bow = to < from ? -Math.min(320 * s, len * 0.42) : -Math.min(56 * s, len * 0.16);
      } else {
        bow = (ei % 2 === 0 ? 1 : -1) * Math.min(64 * s, len * 0.18);
      }
    }
    const nx = -dy / len;
    const ny = dx / len;
    const c1 = [p0[0] + dx * 0.32 + nx * bow, p0[1] + dy * 0.32 + ny * bow];
    const c2 = [p0[0] + dx * 0.68 + nx * bow, p0[1] + dy * 0.68 + ny * bow];
    const pts = [];
    for (let k = 0; k <= 32; k++) {
      const [px, py] = cubicAt(p0, c1, c2, p1, k / 32);
      pts.push([round2(px), round2(py)]);
    }
    const xs = pts.map((p) => p[0]);
    const ys = pts.map((p) => p[1]);
    const pad = 16 * s;
    elements.push({
      id: `${shot.shot_id}:diagram-edge-${ei}`, shot_id: shot.shot_id,
      kind: 'diagram-edge', plate: false, hero: true,
      from, to, fromId: nodeId(from), toId: nodeId(to),
      parent: `${shot.shot_id}:diagram-panel`,
      path: {
        p0: [round2(p0[0]), round2(p0[1])], c1: [round2(c1[0]), round2(c1[1])],
        c2: [round2(c2[0]), round2(c2[1])], p1: [round2(p1[0]), round2(p1[1])],
      },
      pathPts: pts,
      ...(fray ? { fray } : {}),
      bbox: {
        x: round2(Math.min(...xs) - pad), y: round2(Math.min(...ys) - pad),
        w: round2(Math.max(...xs) - Math.min(...xs) + 2 * pad),
        h: round2(Math.max(...ys) - Math.min(...ys) + 2 * pad),
      },
      stroke: round2(Math.max(3, 4.5 * s)),
      frames: frames(fps, at, out),
      draw: { from: round2(at), to: round2(at + drawDur) },
    });
  });
  nodes.forEach((nd, i) => {
    const box = nodeBoxes[i];
    const innerW = box.w - 40 * s;
    const titleFit = fitText(nd.text, {
      fontKey: 'playfair700', startSize: 56 * s, minSize: 36 * s,
      maxWidth: innerW, maxLines: 1, letterSpacing: 1.5 * s,
    });
    const subFit = nd.sub ? fitText(nd.sub, {
      fontKey: 'garamond700', startSize: 40 * s, minSize: G.essential_text_min_px_at_1080 * s,
      maxWidth: innerW, maxLines: 1, letterSpacing: 1 * s,
    }) : null;
    const valueFit = nd.valueText ? fitText(nd.valueText, {
      fontKey: 'playfair900', startSize: 58 * s, minSize: 36 * s,
      maxWidth: innerW, maxLines: 1,
    }) : null;
    elements.push({
      id: nodeId(i), shot_id: shot.shot_id, kind: 'diagram-node', plate: true,
      hero: true, layout: dg.layout, text: nd.text,
      fontKey: 'playfair700', fontSize: round2(titleFit.size),
      parent: `${shot.shot_id}:diagram-panel`,
      bbox: box, frames: frames(fps, steps[i], out),
      textBox: { x: box.x, y: box.y, w: box.w, h: round2(titleFit.height) },
    });
    // Stack: [icon] title value sub, centred in the node.
    const iconName = nd.status ? nd.status.mark : nd.icon;
    const iconSize = iconName ? 72 * s : 0;
    const parts = [];
    if (iconSize) parts.push({ kind: 'icon', h: iconSize + 10 * s });
    parts.push({ kind: 'title', h: titleFit.height });
    if (valueFit) parts.push({ kind: 'value', h: valueFit.height + 4 * s });
    if (subFit) parts.push({ kind: 'sub', h: subFit.height + 6 * s });
    const stackH = parts.reduce((acc, p) => acc + p.h, 0);
    let y = box.y + Math.max(12 * s, (box.h - stackH) / 2);
    const textEl = (role, text, fit, fontKey, ls) => ({
      id: `${nodeId(i)}-${role}`, shot_id: shot.shot_id, kind: 'text',
      role: `diagram-node-${role}`, text, fontKey,
      fontSize: round2(fit.size), plate: true, letterSpacing: round2(ls),
      parent: nodeId(i),
      bbox: {
        x: round2(box.x + (box.w - fit.width) / 2), y: round2(y),
        w: round2(fit.width), h: round2(fit.height),
      },
      frames: frames(fps, steps[i], out),
    });
    for (const part of parts) {
      if (part.kind === 'icon') {
        elements.push({
          id: `${nodeId(i)}-icon`, shot_id: shot.shot_id, kind: 'icon',
          name: iconName, plate: false, parent: nodeId(i),
          ...(nd.status ? { polarity: nd.status.polarity } : {}),
          bbox: {
            x: round2(box.x + (box.w - iconSize) / 2), y: round2(y),
            w: round2(iconSize), h: round2(iconSize),
          },
          frames: frames(fps, steps[i], out),
          // Icon draw adapts like edges: complete >=1.2s before out.
          draw: { from: round2(steps[i]), to: round2(steps[i] + Math.max(0.3, Math.min(0.7, out - 1.2 - steps[i]))) },
          stroke: round2(Math.max(2.5, 4 * s)),
        });
      } else if (part.kind === 'title') {
        const el = textEl('title', nd.text, titleFit, 'playfair700', 1.5 * s);
        elements.push(el);
        const nodeEl = elements.find((e) => e.id === nodeId(i));
        nodeEl.textBox = el.bbox;
      } else if (part.kind === 'value') {
        y += 4 * s;
        elements.push(textEl('value', nd.valueText, valueFit, 'playfair900', 0));
        y -= 4 * s;
      } else if (part.kind === 'sub') {
        y += 6 * s;
        elements.push(textEl('sub', nd.sub, subFit, 'garamond700', 1 * s));
        y -= 6 * s;
      }
      y += part.h;
    }
  });
}

function diagramElements(shot, ctx, elements) {
  const { W, H, s, safe, fps } = ctx;
  const dg = shot.props.diagram;
  if (dg.layout !== undefined) { heroDiagramElements(shot, ctx, elements); return; }
  if (shot.template !== 'DocPage') throw new LimitError(`${shot.shot_id}: props.diagram is a DocPage mode`);
  const doc = elements.find((e) => e.kind === 'doc');
  const band = elements.find((e) => e.kind === 'band');
  if (!band) throw new LimitError(`${shot.shot_id}: diagram lifts the highlighted line — the shot needs a derived band (props.passage)`);
  if (!Array.isArray(dg.nodes) || dg.nodes.length < 2 || dg.nodes.length > 4) throw new LimitError(`${shot.shot_id}: diagram needs 2-4 nodes`);
  const liftAt = resolveBeat(shot, dg.at, 'diagram.at', LimitError);
  const land = (doc.cam?.land_s ?? doc.zoom?.land_s ?? 0);
  if (liftAt < land - 1e-6) throw new LimitError(`${shot.shot_id}: diagram lift at ${liftAt}s precedes the camera landing ${land}s — the line lifts from the landed page`);
  if (!Array.isArray(dg.steps) || dg.steps.length !== dg.nodes.length) throw new LimitError(`${shot.shot_id}: diagram.steps needs one beat per node`);
  const steps = dg.steps.map((b, i) => resolveBeat(shot, b, `diagram step ${i}`, LimitError));
  if (steps[0] < liftAt + 0.5 - 1e-6) throw new LimitError(`${shot.shot_id}: diagram first node at ${steps[0]}s — the lift needs 0.5s before it`);
  for (let i = 1; i < steps.length; i++) if (steps[i] < steps[i - 1] + 0.3 - 1e-6) throw new LimitError(`${shot.shot_id}: diagram steps must be >= 0.3s apart`);
  const out = eventOut(shot, dg.out, 'diagram');
  if (out - steps[steps.length - 1] < G.settled_hold_min_s - 1e-6) throw new LimitError(`${shot.shot_id}: diagram last node holds < ${G.settled_hold_min_s}s settled hold`);
  // Band on screen at the landed camera: screen = c + z * (q - o).
  const to = doc.cam?.to ?? (doc.zoom ? { z: doc.zoom.z, cx: doc.zoom.cx, cy: doc.zoom.cy } : { z: 1, cx: doc.bbox.x + doc.bbox.w / 2, cy: doc.bbox.y + doc.bbox.h / 2 });
  const ox = doc.bbox.x + doc.bbox.w / 2;
  const oy = doc.bbox.y + doc.bbox.h / 2;
  const bandScreen = {
    x: round2(to.cx + to.z * (band.bbox.x - ox)), y: round2(to.cy + to.z * (band.bbox.y - oy)),
    w: round2(to.z * band.bbox.w), h: round2(to.z * band.bbox.h),
  };
  // Node row: fitted together, centred, upper-middle band of the frame.
  const padX = 24 * s;
  const padY = 14 * s;
  const gapMin = 96 * s;
  let size = 54 * s;
  let fits = null;
  for (; size >= G.essential_text_min_px_at_1080 * s; size -= 2 * s) {
    const ws = dg.nodes.map((n) => {
      if (typeof n.text !== 'string' || !n.text.trim() || n.text.length > 22) throw new LimitError(`${shot.shot_id}: diagram node text must be 1-22 chars`);
      return measureText(n.text, 'playfair700', size);
    });
    const total = ws.reduce((a, w) => a + w + 2 * padX, 0) + gapMin * (dg.nodes.length - 1);
    if (total <= safe.w * 0.94) { fits = { ws, total }; break; }
  }
  if (!fits) throw new LimitError(`${shot.shot_id}: diagram nodes do not fit the safe width at the 34px minimum`);
  const lh = FONT_METRICS.playfair700.line_height;
  const nodeH = size * lh + 2 * padY;
  const rowY = H * 0.36 - nodeH / 2;
  let x = (W - fits.total) / 2;
  const nodeBoxes = [];
  dg.nodes.forEach((n, i) => {
    const w = fits.ws[i] + 2 * padX;
    const b = { x: round2(x), y: round2(rowY), w: round2(w), h: round2(nodeH) };
    nodeBoxes.push(b);
    elements.push({
      id: `${shot.shot_id}:diagram-node-${i}`, shot_id: shot.shot_id, kind: 'diagram-node', plate: true,
      text: n.text, fontKey: 'playfair700', fontSize: round2(size),
      textBox: { x: round2(x + padX), y: round2(rowY + padY), w: round2(fits.ws[i]), h: round2(size * lh) },
      bbox: b, frames: frames(fps, steps[i], out),
    });
    x += w + gapMin;
  });
  for (let i = 1; i < nodeBoxes.length; i++) {
    const a = nodeBoxes[i - 1];
    const b = nodeBoxes[i];
    const y = round2(a.y + a.h / 2);
    const x1 = round2(a.x + a.w + 14 * s);
    const x2 = round2(b.x - 14 * s);
    elements.push({
      id: `${shot.shot_id}:diagram-edge-${i}`, shot_id: shot.shot_id, kind: 'diagram-edge', plate: false,
      bbox: { x: x1, y: round2(y - 10 * s), w: round2(x2 - x1), h: round2(20 * s) },
      line: { x1, y1: y, x2, y2: y }, stroke: round2(Math.max(3, 4 * s)),
      frames: frames(fps, steps[i] - 0.25, out),
      draw: { from: round2(steps[i] - 0.25), to: round2(steps[i] + 0.15) },
    });
  }
  // The lifted line: an image clone of the band region that rises to the
  // node row and dissolves into the first node (image layer — text is
  // never transformed; the nodes fade in where they stand).
  const row = unionBoxes(nodeBoxes);
  const k = Math.min(1, (row.w) / bandScreen.w);
  const liftTo = {
    x: round2(W / 2 - (bandScreen.w * k) / 2), y: round2(row.y + row.h / 2 - (bandScreen.h * k) / 2),
    w: round2(bandScreen.w * k), h: round2(bandScreen.h * k),
  };
  if (!insideSafe(liftTo, safe)) throw new LimitError(`${shot.shot_id}: lifted line leaves the safe area`);
  elements.push({
    id: `${shot.shot_id}:diagram-lift`, shot_id: shot.shot_id, kind: 'diagram-lift', plate: false,
    bbox: liftTo, from: bandScreen, view: to,
    frames: frames(fps, liftAt, Math.min(out, steps[0] + 0.45)),
    move: { from: round2(liftAt), to: round2(Math.min(liftAt + 0.7, steps[0])) },
    dim: { from: round2(liftAt), to: round2(liftAt + 0.6), level: 0.74 },
  });
}

function parseCount(text) {
  const m = /^(\D*)([\d,]+(?:\.\d+)?)(.*)$/.exec(text ?? '');
  if (!m) return null;
  return { pre: m[1], num: parseFloat(m[2].replace(/,/g, '')), digits: m[2], post: m[3] };
}

// NumberCard compare mode: two to four values, each counting up on its own
// beat while its bar (or area) grows, then the delta called out.
function compareElements(shot, ctx, elements) {
  const { W, H, s, safe, fps } = ctx;
  const c = shot.props.compare;
  const mode = c.mode ?? 'bars';
  if (mode !== 'bars' && mode !== 'areas') throw new LimitError(`${shot.shot_id}: compare.mode must be bars | areas`);
  if (!Array.isArray(c.items) || c.items.length < 2 || c.items.length > 4) throw new LimitError(`${shot.shot_id}: compare needs 2-4 items`);
  verifyCompareDelta(shot, c, LimitError);
  const out = eventOut(shot, c.out, 'compare');
  const items = c.items.map((it, i) => {
    const pc = parseCount(it.text);
    if (!pc) throw new LimitError(`${shot.shot_id}: compare item ${i} text ${JSON.stringify(it.text)} is not a declared count`);
    if (!(typeof it.value === 'number' && it.value > 0 && Number.isFinite(it.value))) throw new LimitError(`${shot.shot_id}: compare item ${i} value must be a positive number`);
    if (Math.abs(pc.num - it.value) > 1e-9) throw new LimitError(`${shot.shot_id}: compare item ${i} text ${it.text} does not state its value ${it.value}`);
    if (typeof it.label !== 'string' || !it.label.trim() || it.label.length > 24) throw new LimitError(`${shot.shot_id}: compare item ${i} label must be 1-24 chars`);
    const at = resolveBeat(shot, it.at, `compare item ${i}`, LimitError);
    if (out - (at + 0.8) < G.settled_hold_min_s - 1e-6) throw new LimitError(`${shot.shot_id}: compare item ${i} settled hold after its bar grows < ${G.settled_hold_min_s}s`);
    return { ...it, at, pc };
  });
  if (Math.min(...items.map((i) => i.at)) > G.first_painted_max_s + 1e-6) {
    throw new LimitError(`${shot.shot_id}: compare first item lands after ${G.first_painted_max_s}s — empty opening`);
  }
  const vmax = Math.max(...items.map((i) => i.value));
  const n = items.length;
  // Panel: centred, 70% of the safe width, upper 74% of the safe height.
  const panel = { x: safe.x + safe.w * 0.15, y: safe.y + safe.h * 0.06, w: safe.w * 0.70, h: safe.h * 0.74 };
  const pad = 36 * s;
  const valueSize = 64 * s;
  const labelSize = 36 * s;
  const lhV = FONT_METRICS.playfair900.line_height;
  const lhL = FONT_METRICS.garamond700.line_height;
  const valueH = valueSize * lhV;
  const labelH = labelSize * lhL;
  const colGap = 40 * s;
  const colW = (panel.w - 2 * pad - colGap * (n - 1)) / n;
  const baseY = panel.y + panel.h - pad - labelH - 14 * s;
  const topY = panel.y + pad + valueH + 12 * s;
  const maxBarH = baseY - topY;
  const maxBarW = Math.min(colW * 0.62, 240 * s);
  if (c.title) {
    const tf = fitText(c.title, { fontKey: 'garamond700', startSize: 40 * s, minSize: G.essential_text_min_px_at_1080 * s, maxWidth: safe.w * 0.8, maxLines: 1, letterSpacing: 2 * s });
    elements.push({
      id: `${shot.shot_id}:compare-title`, shot_id: shot.shot_id, kind: 'text', role: 'diagram-title',
      text: c.title, fontKey: 'garamond700', fontSize: round2(tf.size), plate: true, letterSpacing: round2(2 * s),
      bbox: { x: round2(W / 2 - tf.width / 2), y: round2(safe.y), w: round2(tf.width), h: round2(tf.height) },
      frames: frames(fps, 0.35, out),
    });
  }
  elements.push({
    id: `${shot.shot_id}:compare-plate`, shot_id: shot.shot_id, kind: 'plate', plate: true, frosted: true,
    bbox: { x: round2(panel.x), y: round2(panel.y), w: round2(panel.w), h: round2(panel.h) },
    frames: frames(fps, Math.max(0, items[0].at - 0.2), out),
  });
  items.forEach((it, i) => {
    const cx = panel.x + pad + i * (colW + colGap) + colW / 2;
    let bw, bh;
    if (mode === 'areas') {
      const side = Math.sqrt(it.value / vmax) * Math.min(maxBarW, maxBarH);
      bw = side; bh = side;
    } else {
      bw = maxBarW; bh = (it.value / vmax) * maxBarH;
    }
    const bar = { x: round2(cx - bw / 2), y: round2(baseY - bh), w: round2(bw), h: round2(Math.max(2, bh)) };
    elements.push({
      id: `${shot.shot_id}:compare-bar-${i}`, shot_id: shot.shot_id, kind: 'compare-bar', mode, plate: false,
      bbox: bar, frames: frames(fps, it.at, out), grow: { from: round2(it.at), to: round2(it.at + 0.8) },
      emphasis: it.value === vmax,
    });
    // Value box sized to the widest string the count passes through.
    const decimals = (it.pc.digits.split('.')[1] ?? '').length;
    let wMax = 0;
    for (let d = 0; d <= 9; d++) {
      const probe = `${it.pc.pre}${it.pc.digits.replace(/\d/g, String(d))}${it.pc.post}`;
      wMax = Math.max(wMax, measureText(probe, 'playfair900', valueSize));
    }
    if (wMax > colW + colGap * 0.5) throw new LimitError(`${shot.shot_id}: compare value ${it.text} is wider than its column`);
    elements.push({
      id: `${shot.shot_id}:compare-value-${i}`, shot_id: shot.shot_id, kind: 'text', role: 'compare-value',
      text: it.text, fontKey: 'playfair900', fontSize: round2(valueSize), plate: true,
      count: { pre: it.pc.pre, post: it.pc.post, value: it.value, decimals, from: round2(it.at), to: round2(it.at + 0.8) },
      // Values share ONE row above the tallest bar (text is never moved,
      // so it cannot ride a growing bar); the bars grow up toward it.
      bbox: { x: round2(cx - wMax / 2), y: round2(topY - 12 * s - valueH), w: round2(wMax), h: round2(valueH) },
      frames: frames(fps, it.at, out),
    });
    const lf = fitText(it.label, { fontKey: 'garamond700', startSize: labelSize, minSize: G.essential_text_min_px_at_1080 * s, maxWidth: colW, maxLines: 1, letterSpacing: 2 * s });
    elements.push({
      id: `${shot.shot_id}:compare-label-${i}`, shot_id: shot.shot_id, kind: 'text', role: 'compare-label',
      text: it.label, fontKey: 'garamond700', fontSize: round2(lf.size), plate: true, letterSpacing: round2(2 * s),
      bbox: { x: round2(cx - lf.width / 2), y: round2(baseY + 14 * s), w: round2(lf.width), h: round2(lf.height) },
      frames: frames(fps, it.at, out),
    });
  });
  if (c.delta) {
    const at = resolveBeat(shot, c.delta.at, 'compare.delta', LimitError);
    if (at < Math.max(...items.map((i) => i.at)) + 0.8 - 1e-6) throw new LimitError(`${shot.shot_id}: compare delta at ${at}s comes before the last bar has grown`);
    if (out - at < 1.2 - 1e-6) throw new LimitError(`${shot.shot_id}: compare delta holds < 1.2s`);
    const df = fitText(c.delta.text, { fontKey: 'playfair900', startSize: 52 * s, minSize: G.essential_text_min_px_at_1080 * s, maxWidth: safe.w * 0.5, maxLines: 1 });
    // Delta pill sits under the panel, centred; a bracket joins the two
    // extreme bars' tops above the panel's value row is avoided — the
    // bracket runs along the panel's lower edge between the extreme
    // columns, so it can never cross a value or a bar.
    const padX = 22 * s, padY = 10 * s;
    const pill = {
      x: round2(W / 2 - df.width / 2 - padX), y: round2(panel.y + panel.h + 16 * s),
      w: round2(df.width + 2 * padX), h: round2(df.height + 2 * padY),
    };
    elements.push({
      id: `${shot.shot_id}:compare-delta-plate`, shot_id: shot.shot_id, kind: 'plate', plate: true, frosted: true,
      bbox: pill, frames: frames(fps, at, out),
    });
    elements.push({
      id: `${shot.shot_id}:compare-delta`, shot_id: shot.shot_id, kind: 'text', role: 'compare-delta',
      text: c.delta.text, fontKey: 'playfair900', fontSize: round2(df.size), plate: true,
      bbox: { x: round2(pill.x + padX), y: round2(pill.y + padY), w: round2(df.width), h: round2(df.height) },
      frames: frames(fps, at, out),
    });
  }
}

const EVENT_KINDS = new Set(['icon', 'diagram-node', 'diagram-edge', 'compare-bar']);
const EVENT_TEXT_ROLES = new Set(['compare-value', 'compare-label', 'compare-delta', 'diagram-title', 'diagram-node-title', 'diagram-node-sub', 'diagram-node-value']);
function isEventEl(e) {
  return EVENT_KINDS.has(e.kind) || (e.kind === 'text' && EVENT_TEXT_ROLES.has(e.role))
    || (e.kind === 'plate' && /:(compare-plate|compare-delta-plate|diagram-panel)$/.test(e.id));
}

// Protected face zones: props.faces {aspect, boxes:[raw-normalized]} mapped
// through the photo element's camera (cover-fit + focal + scale/translate)
// at 13 points of the move; the zone is the union envelope.
function faceZones(shot, ctx, elements) {
  const f = shot.props.faces;
  if (!f) return [];
  const photo = elements.find((e) => e.kind === 'photo');
  if (!photo) throw new LimitError(`${shot.shot_id}: props.faces needs a photo backing`);
  if (!(f.aspect > 0) || !Array.isArray(f.boxes)) throw new LimitError(`${shot.shot_id}: props.faces must be {aspect, boxes}`);
  const iw = 1000 * f.aspect;
  const ih = 1000;
  return f.boxes.map((b, i) => {
    for (const k of ['x0', 'y0', 'x1', 'y1']) if (!(b[k] >= 0 && b[k] <= 1)) throw new LimitError(`${shot.shot_id}: face ${i} ${k} out of [0,1]`);
    const boxes = [];
    for (let j = 0; j <= 12; j++) boxes.push(mapRawBox(b, iw, ih, ctx.W, ctx.H, photo.focal, photoCamAt(shot, photo, j / 12)));
    return { id: `${shot.shot_id}:face-${i}`, bbox: unionBoxes(boxes), frames: photo.frames };
  });
}

export function assertEventClearance(shotId, elements, safe, faces = []) {
  const timeOverlap = (a, b) => !(a.frames.to <= b.frames.from || b.frames.to <= a.frames.from);
  const party = elements.filter((e) => ['text', 'plate', 'credit', ...EVENT_KINDS].includes(e.kind));
  const plateOf = (t) => party.find((p) => p.kind === 'plate'
    && t.bbox.x >= p.bbox.x - 0.5 && t.bbox.y >= p.bbox.y - 0.5
    && t.bbox.x + t.bbox.w <= p.bbox.x + p.bbox.w + 0.5 && t.bbox.y + t.bbox.h <= p.bbox.y + p.bbox.h + 0.5);
  for (const e of party) {
    if (isEventEl(e) && !insideSafe(e.bbox, safe)) {
      throw new LimitError(`${shotId}: event element ${e.id} leaves the safe area (${round2(e.bbox.x)},${round2(e.bbox.y)} ${round2(e.bbox.w)}x${round2(e.bbox.h)}) — EVENT-OVERLAP safe`);
    }
  }
  for (let i = 0; i < party.length; i++) {
    for (let j = i + 1; j < party.length; j++) {
      const a = party[i];
      const b = party[j];
      if (!isEventEl(a) && !isEventEl(b)) continue; // pre-existing pairs keep their own rules
      if (!timeOverlap(a, b)) continue;
      // Legal: a text element contained in the plate that backs it, and a
      // compare bar/label/value inside the compare panel plate.
      if (a.kind === 'plate' || b.kind === 'plate') {
        const pl = a.kind === 'plate' ? a : b;
        const other = pl === a ? b : a;
        const inside = other.bbox.x >= pl.bbox.x - 0.5 && other.bbox.y >= pl.bbox.y - 0.5
          && other.bbox.x + other.bbox.w <= pl.bbox.x + pl.bbox.w + 0.5
          && other.bbox.y + other.bbox.h <= pl.bbox.y + pl.bbox.h + 0.5;
        if (inside && (other.kind === 'text' ? plateOf(other) === pl : (other.kind === 'compare-bar' || other.kind === 'icon'))) continue;
        // Hero diagram: everything the panel hosts is contained in it
        // by construction (nodes, title); edges are judged by their
        // sampled path below, not by containment.
        if (inside && other.parent === pl.id && other.kind !== 'diagram-edge') continue;
      }
      // Legal: a hero node's own icon/title/sub/value contained in it.
      if ((a.kind === 'diagram-node' && b.parent === a.id)
          || (b.kind === 'diagram-node' && a.parent === b.id)) {
        const node = a.kind === 'diagram-node' ? a : b;
        const inner = node === a ? b : a;
        if (inner.bbox.x >= node.bbox.x - 0.5 && inner.bbox.y >= node.bbox.y - 0.5
            && inner.bbox.x + inner.bbox.w <= node.bbox.x + node.bbox.w + 0.5
            && inner.bbox.y + inner.bbox.h <= node.bbox.y + node.bbox.h + 0.5) continue;
      }
      // Hero edges are curves: judge the sampled path against the
      // other box (expanded by the stroke), never rectangle overlap
      // of the curve's bounding box. Endpoint nodes are legal (the
      // curve terminates on their border); edge-vs-edge crossings
      // are the web itself.
      const edge = a.kind === 'diagram-edge' && a.pathPts ? a
        : b.kind === 'diagram-edge' && b.pathPts ? b : null;
      if (edge) {
        const other = edge === a ? b : a;
        if (other.kind === 'diagram-edge') continue;
        if (other.id === edge.fromId || other.id === edge.toId) continue;
        if (other.id === edge.parent) continue;
        const m = (edge.stroke ?? 4) / 2 + 2;
        const hit = edge.pathPts.some(([px, py]) => px >= other.bbox.x - m
          && px <= other.bbox.x + other.bbox.w + m
          && py >= other.bbox.y - m && py <= other.bbox.y + other.bbox.h + m);
        if (hit) {
          throw new LimitError(`${shotId}: EVENT-OVERLAP diagram-edge (${edge.id}) sampled path crosses ${other.kind}${other.role ? '/' + other.role : ''} (${other.id})`);
        }
        continue;
      }
      const od = boxesOverlap(a.bbox, b.bbox);
      if (od) {
        throw new LimitError(`${shotId}: EVENT-OVERLAP ${a.kind}${a.role ? '/' + a.role : ''} (${a.id}) overlaps ${b.kind}${b.role ? '/' + b.role : ''} (${b.id}) by ${round2(od.dx)}x${round2(od.dy)} px`);
      }
    }
  }
  for (const f of faces) {
    for (const e of party) {
      if (e.kind === 'credit') continue;
      if (!timeOverlap(e, f)) continue;
      if (e.kind === 'diagram-edge' && e.pathPts) {
        const m = (e.stroke ?? 4) / 2 + 2;
        if (e.pathPts.some(([px, py]) => px >= f.bbox.x - m && px <= f.bbox.x + f.bbox.w + m
            && py >= f.bbox.y - m && py <= f.bbox.y + f.bbox.h + m)) {
          throw new LimitError(`${shotId}: EVENT-OVERLAP diagram-edge (${e.id}) sampled path crosses protected face ${f.id}`);
        }
        continue;
      }
      const od = boxesOverlap(e.bbox, f.bbox);
      if (od) throw new LimitError(`${shotId}: EVENT-OVERLAP ${e.kind}${e.role ? '/' + e.role : ''} (${e.id}) covers protected face ${f.id} by ${round2(od.dx)}x${round2(od.dy)} px`);
    }
  }
}

const EVENT_PAINTING_TEMPLATES = new Set(['PhotoFull', 'PhotoCard', 'DocPage', 'NumberCard', 'NumberCard2', 'QuoteCard', 'KineticStatement']);

function layoutEventLayer(shot, ctx, elements) {
  const p = shot.props;
  if (p.diagram && !EVENT_PAINTING_TEMPLATES.has(shot.template)) {
    throw new LimitError(`${shot.shot_id}: props.diagram on ${shot.template} — that template does not paint the event layer, so the diagram would never reach the screen; use a painting host (PhotoFull | PhotoCard | DocPage | NumberCard | NumberCard2 | QuoteCard | KineticStatement)`);
  }
  if (p.compare && !['NumberCard', 'NumberCard2'].includes(shot.template)) {
    throw new LimitError(`${shot.shot_id}: props.compare is a NumberCard mode — ${shot.template} does not paint it`);
  }
  const photo = elements.find((e) => e.kind === 'photo');
  if (p.parallax) {
    if (!photo) throw new LimitError(`${shot.shot_id}: parallax needs a photo backing`);
    photo.parallax = validateParallax(shot, p.parallax);
  } else if (p.camera_path) {
    if (!photo) throw new LimitError(`${shot.shot_id}: camera_path drives a photo backing`);
    photo.campath = validateCameraPath(shot, p.camera_path);
  }
  if (p.diagram) diagramElements(shot, ctx, elements);
  assertEventClearance(shot.shot_id, elements, ctx.safe, faceZones(shot, ctx, elements));
}


// Painted-text law (owner 2026-12-14): EVERY painted text
// element — layout text/credit elements and chart-geometry
// labels alike — sits >= safe_margin_px_at_1080 from every
// frame edge and clears the phone floor (essential text
// >= essential_text_min_px_at_1080; credits/attribution
// >= credit_text_min_px_at_1080), all at 1080p scale, all
// values from limits.json global (the one home). A violation
// throws: text flush to the edge or under the floor is
// unrepresentable, not a review finding.
export function assertPaintedText(shotId, elements, ctx) {
  const { W, H, s } = ctx;
  const margin = G.safe_margin_px_at_1080 * s;
  const check = (label, box, sizePx, creditClass) => {
    if (!box) return;
    const floor = (creditClass ? G.credit_text_min_px_at_1080
      : G.essential_text_min_px_at_1080) * s;
    if (sizePx !== undefined && sizePx < floor - 0.01) {
      throw new LimitError(`${shotId}: painted text ${label} at ${round2(sizePx / s)}px@1080 is under the ${creditClass ? 'credit/attribution' : 'essential'} phone floor ${round2(floor / s)}px`);
    }
    if (box.x < margin - 0.5 || box.y < margin - 0.5
        || box.x + box.w > W - margin + 0.5
        || box.y + box.h > H - margin + 0.5) {
      throw new LimitError(`${shotId}: painted text ${label} box (${round2(box.x)},${round2(box.y)} ${round2(box.w)}x${round2(box.h)}) is within ${G.safe_margin_px_at_1080}px@1080 of the frame edge — safe margin violated`);
    }
  };
  for (const e of elements) {
    if (e.kind === 'credit') {
      check(e.id, e.bbox, e.fontSize, true);
    } else if (e.kind === 'text' && e.text !== undefined) {
      check(e.id, e.bbox, e.fontSize, e.role === 'attribution');
    } else if (e.kind === 'story' && e.geometry) {
      // Storytelling templates: every painted line block, the
      // attribution line judged at the credit/attribution floor.
      for (const l of e.geometry.labels ?? []) {
        check(`${e.id}:${l.role} ${JSON.stringify(l.text)}`, l, l.size, l.attribution === true);
      }
    } else if (e.kind === 'chart' && e.geometry) {
      const walk = (node) => {
        if (!node || typeof node !== 'object') return;
        if (typeof node.text === 'string' && typeof node.size === 'number'
            && typeof node.x === 'number' && typeof node.y === 'number') {
          check(`${e.id}:${node.role ?? 'label'} ${JSON.stringify(node.text)}`,
            { x: node.x, y: node.y, w: node.w ?? 0, h: node.h ?? node.size },
            node.size, false);
        }
        for (const v of Object.values(node)) {
          if (Array.isArray(v)) v.forEach(walk);
          else if (v && typeof v === 'object') walk(v);
        }
      };
      walk(e.geometry);
    }
  }
}

// Storytelling shot templates (owner 2027-01-01). The component
// paints its own backdrop, header, cards and attribution from the
// shared geometry; the shot carries no asset and no free-text credit
// (portraits/avatars ride in props, credits in props.source), no event
// props, and every frame cue inside the shot.
function layoutStoryShot(shot, ctx, elements, L, credit) {
  const sid = shot.shot_id;
  const tpl = shot.template;
  const p = shot.props ?? {};
  if (shot.asset) throw new LimitError(`${sid}: ${tpl} takes no shot asset — it paints its own backdrop; portraits/avatars are props (file names under img/)`);
  if (credit || shot.credit) throw new LimitError(`${sid}: ${tpl} carries no free-text credit — its attribution line renders from props.source`);
  if (hasEventProps(shot)) throw new LimitError(`${sid}: ${tpl} does not paint the event layer (diagram/compare/parallax/camera_path)`);
  if (ctx.fps !== STORY_FPS) throw new LimitError(`${sid}: ${tpl} frame cues are authored at ${STORY_FPS} fps (env fps ${ctx.fps})`);
  const dur = Math.round(shot.duration_s * ctx.fps);
  if (L.min_duration_s !== undefined && shot.duration_s < L.min_duration_s - 1e-6) {
    throw new LimitError(`${sid}: ${tpl} holds ${shot.duration_s}s < ${L.min_duration_s}s — the card must be readable`);
  }
  const frameCue = (v, what) => {
    if (v === undefined || v === null) return;
    if (!Number.isInteger(v) || v < 0 || v >= dur) throw new LimitError(`${sid}: ${tpl} ${what}=${v} must be an integer frame inside the shot [0, ${dur})`);
  };
  let geometry;
  const env = { width: ctx.W, height: ctx.H };
  if (tpl === 'DossierCastGrid') {
    if (!p.title) throw new LimitError(`${sid}: DossierCastGrid requires props.title`);
    if (!p.source) throw new LimitError(`${sid}: DossierCastGrid requires props.source (the attribution line; portrait credits go here)`);
    // A blank member name refuses here as it does in the schema and the
    // validator (never a nameless card with a guessed monogram).
    (Array.isArray(p.members) ? p.members : []).forEach((m, i) => {
      if (typeof m?.name !== 'string' || !m.name.trim()) throw new LimitError(`${sid}: DossierCastGrid member ${i} name missing text`);
    });
    geometry = STORY_GEOMETRY.dossierGeometry(p, env, L);
    const n = p.members.length;
    for (const k of ['revealDelay', 'staggerFrames']) frameCue(p[k], k);
    if (p.holdFrames !== undefined && !(Number.isInteger(p.holdFrames) && p.holdFrames > 0)) throw new LimitError(`${sid}: DossierCastGrid holdFrames must be a positive integer`);
    if (p.activeIndex !== undefined && p.activeIndex !== null && !(Number.isInteger(p.activeIndex) && p.activeIndex >= 0 && p.activeIndex < n)) {
      throw new LimitError(`${sid}: DossierCastGrid activeIndex ${p.activeIndex} is not a member index`);
    }
    if (p.spotlight !== undefined) {
      if (!Array.isArray(p.spotlight)) throw new LimitError(`${sid}: DossierCastGrid spotlight must be a list of cues`);
      let prev = -1;
      p.spotlight.forEach((c, i) => {
        frameCue(c.fromFrame, `spotlight[${i}].fromFrame`);
        if (c.fromFrame <= prev) throw new LimitError(`${sid}: DossierCastGrid spotlight cues must run in strictly increasing fromFrame order`);
        prev = c.fromFrame;
        if (c.index !== null && !(Number.isInteger(c.index) && c.index >= 0 && c.index < n)) {
          throw new LimitError(`${sid}: DossierCastGrid spotlight[${i}].index ${c.index} is not a member index (null = nobody)`);
        }
      });
    }
    geometry.cues = effectiveCues(p, n);
  } else if (tpl === 'FlowNetworkDiagram') {
    if (!p.source) throw new LimitError(`${sid}: FlowNetworkDiagram requires props.source (the attribution line — RULES S06: the flow is cited)`);
    geometry = STORY_GEOMETRY.flowGeometry(p, env, L);
    for (const k of ['startFrame']) frameCue(p[k], k);
    for (const k of ['stepFrames', 'drawFrames']) {
      if (p[k] !== undefined && !(Number.isInteger(p[k]) && p[k] > 0)) throw new LimitError(`${sid}: FlowNetworkDiagram ${k} must be a positive integer`);
    }
    const esErr = flowEdgeStartsError(p);
    if (esErr) throw new LimitError(`${sid}: FlowNetworkDiagram ${esErr}`);
    const tl = flowTimeline(p);
    if (tl.end >= dur) throw new LimitError(`${sid}: FlowNetworkDiagram last edge finishes drawing at frame ${tl.end}, not inside the shot (${dur} frames) — lengthen the shot or tighten stepFrames`);
    if (p.spotlight !== undefined) {
      if (!Array.isArray(p.spotlight)) throw new LimitError(`${sid}: FlowNetworkDiagram spotlight must be a list of cues`);
      const ids = new Set((p.nodes ?? []).map((nd) => nd.id));
      let prev = -1;
      p.spotlight.forEach((c, i) => {
        frameCue(c.fromFrame, `spotlight[${i}].fromFrame`);
        if (c.fromFrame <= prev) throw new LimitError(`${sid}: FlowNetworkDiagram spotlight cues must run in strictly increasing fromFrame order`);
        prev = c.fromFrame;
        if (c.nodeId !== null && !ids.has(c.nodeId)) throw new LimitError(`${sid}: FlowNetworkDiagram spotlight[${i}].nodeId ${JSON.stringify(c.nodeId)} is not a node (null = nobody)`);
      });
    }
  } else if (tpl === 'MapLocationZoom') {
    if (!p.source) throw new LimitError(`${sid}: MapLocationZoom requires props.source (the attribution line — RULES S06: the map is cited)`);
    geometry = STORY_GEOMETRY.mapGeometry(p, env, L);
    if (p.introFrames !== undefined && !(Number.isInteger(p.introFrames) && p.introFrames >= 0)) throw new LimitError(`${sid}: MapLocationZoom introFrames must be an integer >= 0`);
    for (const [k, v] of [['travelFrames', p.travelFrames], ['holdFrames', p.holdFrames], ...(p.stops ?? []).map((st, i) => [`stops[${i}].holdFrames`, st.holdFrames])]) {
      if (v !== undefined && !(Number.isInteger(v) && v > 0)) throw new LimitError(`${sid}: MapLocationZoom ${k} must be a positive integer`);
    }
    const afErr = mapArriveFramesError(p, STORY_MIN_HOLD_FRAMES);
    if (afErr) throw new LimitError(`${sid}: MapLocationZoom ${afErr}`);
    const tl = mapTimeline(p);
    if (tl.end > dur) throw new LimitError(`${sid}: MapLocationZoom timeline ends at frame ${tl.end}, after the shot (${dur} frames) — the last stop must hold inside the shot`);
  } else if (tpl === 'CodeSpecTerminal') {
    if (!p.source) throw new LimitError(`${sid}: CodeSpecTerminal requires props.source (RULES S06: a real, cited code / spec excerpt)`);
    geometry = STORY_GEOMETRY.codeGeometry(p, env, L);
    frameCue(p.startFrame, 'startFrame');
    if (p.lineRevealFrames !== undefined && !(Number.isInteger(p.lineRevealFrames) && p.lineRevealFrames > 0)) throw new LimitError(`${sid}: CodeSpecTerminal lineRevealFrames must be a positive integer`);
    if ((p.reveal ?? 'lines') === 'lines') {
      const n = geometry.rows.length;
      // Row i starts at startFrame + min(i * lineRevealFrames, STAGGER.max)
      // (motion.ts STAGGER; story-geometry STORY_STAGGER_MAX).
      const end = (p.startFrame ?? 8) + Math.min((n - 1) * (p.lineRevealFrames ?? 3), STORY_STAGGER_MAX) + 6;
      if (end >= dur) throw new LimitError(`${sid}: CodeSpecTerminal line reveal ends at frame ${end}, not inside the shot (${dur} frames)`);
    }
    (p.highlights ?? []).forEach((h, i) => {
      frameCue(h.fromFrame, `highlights[${i}].fromFrame`);
      if (h.toFrame !== undefined && h.toFrame !== null && !(Number.isInteger(h.toFrame) && h.toFrame <= dur)) throw new LimitError(`${sid}: CodeSpecTerminal highlights[${i}].toFrame=${h.toFrame} must be an integer frame inside the shot (<= ${dur})`);
    });
  } else {
    if (!p.source) throw new LimitError(`${sid}: PrimaryArtifactCard requires props.source (the attribution line)`);
    geometry = STORY_GEOMETRY.artifactGeometry(p, env, L);
    frameCue(p.highlightStartFrame, 'highlightStartFrame');
    if (p.highlightDurationFrames !== undefined && !(Number.isInteger(p.highlightDurationFrames) && p.highlightDurationFrames > 0)) {
      throw new LimitError(`${sid}: PrimaryArtifactCard highlightDurationFrames must be a positive integer`);
    }
    const hs = p.highlightStartFrame ?? 36;
    const hd = p.highlightDurationFrames ?? 30;
    if (p.highlightPhrase && hs + hd > dur) throw new LimitError(`${sid}: PrimaryArtifactCard highlight ends at frame ${hs + hd}, after the shot (${dur} frames)`);
  }
  elements.push({
    id: `${sid}:story`, shot_id: sid, kind: 'story', storyKind: tpl,
    bbox: { x: 0, y: 0, w: ctx.W, h: ctx.H }, frames: frames(ctx.fps, 0, shot.duration_s), plate: false,
    geometry,
  });
}

export function layoutShot(shot, env) {
  if (shot.props && shot.props.icons !== undefined && shot.props.icons !== null) {
    throw new LimitError(`${shot.shot_id}: props.icons is deleted — floating icons are decoration, not motion; rebuild the line as a connected diagram (>=3 nodes, complete edges), a chart/map/number comparison, or the real named asset (diagram node icons inside a node remain legal)`);
  }
  const ctx = { ...baseEnv(env), fps: env.fps };
  const { W, H, s, safe } = ctx;
  const L = templateLimits(shot.template);
  if (!L) throw new LimitError(`${shot.shot_id}: unknown template ${shot.template}`);
  const elements = [];
  const full = { x: 0, y: 0, w: W, h: H };
  const allFrames = frames(env.fps, 0, shot.duration_s);
  // Credit first: caption/card geometry depends on where the credit sits.
  const credit = creditElement(shot, ctx, elements);

  switch (shot.template) {
    case 'PhotoFull': {
      requireAsset(shot, 'PhotoFull');
      elements.push({ id: `${shot.shot_id}:photo`, shot_id: shot.shot_id, kind: 'photo', bbox: full, frames: allFrames, plate: false, camera: cameraFor(shot), ...(focalFor(shot) ? { focal: focalFor(shot) } : {}), ...(fitFor(shot) ? { fit: fitFor(shot) } : {}) });
      if (shot.props.caption) captionPlate(shot, ctx, elements, shot.props.caption, 'caption', L);
      break;
    }
    case 'PhotoCard': {
      requireAsset(shot, 'PhotoCard');
      elements.push({ id: `${shot.shot_id}:photo`, shot_id: shot.shot_id, kind: 'photo', bbox: full, frames: allFrames, plate: false, camera: cameraFor(shot), ...(focalFor(shot) ? { focal: focalFor(shot) } : {}), ...(fitFor(shot) ? { fit: fitFor(shot) } : {}) });
      const card = shot.props.card;
      if (!card) throw new LimitError(`${shot.shot_id}: PhotoCard requires props.card`);
      const side = card.side ?? (credit ? 'right' : 'left');
      // Card anchor (pilot iteration -05): 'bottom' (default, the
      // v1.0–v1.4 geometry) or 'top' — a top-anchored card keeps the
      // card off the lower part of a document-photo (the -04 STOCK
      // NOTES card sat on the banknote's printed obligation text).
      const anchor = card.anchor ?? 'bottom';
      if (anchor !== 'bottom' && anchor !== 'top') {
        throw new LimitError(`${shot.shot_id}: card.anchor must be 'bottom' or 'top'`);
      }
      if (side === 'left' && credit && anchor === 'bottom') {
        throw new LimitError(`${shot.shot_id}: card side=left collides with the bottom-left credit zone; use right`);
      }
      const win = textWindow(shot, { text: card.title, reveal: card.reveal, out: card.out }, 'card');
      // Card padding tightened in format v1.7 (pilot iteration -07,
      // owner-approved plate treatment).
      const pad = 14 * s;
      // PLATE HUGS THE TEXT (format v2.0, flaw F2): the card used
      // to be a fixed card_width_frac slab regardless of its
      // text — on E6 the plate ran to 3.7x the text's area with
      // 500+ px of empty plate right of short titles. The text is
      // fitted against the cap width, then the card shrinks to
      // the widest fitted line plus the padding on both sides.
      const cardCapW = Math.min(W * L.card_width_frac, safe.w);
      const titleFit = fitText(card.title, {
        fontKey: 'playfair700', startSize: L.title_font_px_at_1080 * s, minSize: L.title_min_font_px_at_1080 * s,
        maxWidth: cardCapW - 2 * pad, maxLines: L.title_max_lines,
      });
      let subFit = null;
      if (card.subline) {
        textWindow(shot, { text: card.subline, reveal: card.reveal, out: card.out }, 'card-subline');
        subFit = fitText(card.subline, {
          fontKey: 'garamond400i', startSize: L.subline_font_px_at_1080 * s, minSize: G.essential_text_min_px_at_1080 * s,
          maxWidth: cardCapW - 2 * pad, maxLines: 1,
        });
      }
      // Italic subline ink (E1 "Deepwater Horizo"): the box and the
      // card carry the italic overhang so the last glyph never clips.
      // The fit envelope is unchanged; the card may grow past its cap
      // by exactly that overhang (still inside the safe area).
      const subOver = subFit ? inkOverhang('garamond400i', subFit.size) : 0;
      const subW = subFit ? subFit.width + subOver : 0;
      const cardW = Math.min(Math.min(cardCapW + subOver, safe.w), Math.max(titleFit.width, subW) + 2 * pad);
      const ruleH = 3 * s;
      const gap1 = 10 * s;
      const gap2 = 6 * s;
      const cardH = pad * 2 + ruleH + gap1 + titleFit.height + (subFit ? gap2 + subFit.height : 0);
      const cardX = side === 'left' ? safe.x : W - safe.x - cardW;
      let cardY = anchor === 'top' ? safe.y : H - H * G.safe_margin_bottom_frac - cardH;
      // A long credit can reach under a bottom-anchored card (pilot
      // -02: B6_C4's 84-char credit overlapped the card subline).
      // Construction fix: when the credit's box would intersect the
      // card's, the card stacks above the credit zone. A top-anchored
      // card sits at the safe top and cannot reach the credit; if it
      // somehow does, fail closed.
      if (credit && anchor === 'top') {
        const cb = credit.bbox;
        if (cb.x + cb.w > cardX && cb.x < cardX + cardW && cb.y < cardY + cardH && cb.y + cb.h > cardY) {
          throw new LimitError(`${shot.shot_id}: top-anchored card intersects the credit zone`);
        }
      }
      if (credit && anchor === 'bottom') {
        const cb = credit.bbox;
        const xOverlap = cb.x + cb.w > cardX && cb.x < cardX + cardW;
        const yOverlap = cb.y < cardY + cardH && cb.y + cb.h > cardY;
        if (xOverlap && yOverlap) {
          cardY = cb.y - 16 * s - cardH;
          if (cardY < safe.y) {
            throw new LimitError(`${shot.shot_id}: card cannot clear the credit zone inside the safe area`);
          }
        }
      }
      elements.push({
        id: `${shot.shot_id}:card-plate`, shot_id: shot.shot_id, kind: 'plate', plate: true,
        frosted: true,
        bbox: { x: round2(cardX), y: round2(cardY), w: round2(cardW), h: round2(cardH) },
        frames: frames(env.fps, Math.max(0, win.rs - 0.15), win.out),
      });
      elements.push({
        id: `${shot.shot_id}:card-title`, shot_id: shot.shot_id, kind: 'text', role: 'card-title',
        text: card.title, fontKey: 'playfair700', fontSize: round2(titleFit.size), plate: true,
        lines: titleFit.lines,
        bbox: { x: round2(cardX + pad), y: round2(cardY + pad + ruleH + gap1), w: round2(titleFit.width), h: round2(titleFit.height) },
        frames: frames(env.fps, win.rs, win.out),
      });
      if (subFit) {
        elements.push({
          id: `${shot.shot_id}:card-subline`, shot_id: shot.shot_id, kind: 'text', role: 'card-subline',
          text: card.subline, fontKey: 'garamond400i', fontSize: round2(subFit.size), plate: true,
          lines: subFit.lines,
          bbox: {
            x: round2(cardX + pad),
            y: round2(cardY + pad + ruleH + gap1 + titleFit.height + gap2),
            w: round2(subW), h: round2(subFit.height),
          },
          frames: frames(env.fps, win.rs, win.out),
        });
      }
      break;
    }
    case 'DocPage': {
      requireAsset(shot, 'DocPage');
      const aspect = shot.props.docAspect;
      if (!(aspect > 0)) throw new LimitError(`${shot.shot_id}: DocPage requires props.docAspect (w/h)`);
      const hasCaption = !!shot.props.caption;
      // Optional excerpt crop (pilot iteration -04): a normalized rect
      // of the source page that IS the presented document view. The
      // owner's rule: the push-in zoom lands on the document's CENTER
      // — never re-aimed at an off-center focus rect — so where the
      // spoken lines are not at the page centre, the DATA crops the
      // page to an excerpt whose centre is those lines, and focus /
      // band coordinates are read in the cropped view's coordinates.
      let crop = null;
      if (shot.props.crop) {
        const c = shot.props.crop;
        for (const k of ['x0', 'y0', 'x1', 'y1']) {
          if (!(c[k] >= 0 && c[k] <= 1)) throw new LimitError(`${shot.shot_id}: crop ${k} out of [0,1]`);
        }
        if (!(c.x1 > c.x0 && c.y1 > c.y0)) throw new LimitError(`${shot.shot_id}: degenerate crop`);
        crop = { x0: c.x0, y0: c.y0, x1: c.x1, y1: c.y1 };
      }
      const viewAspect = crop ? aspect * ((crop.x1 - crop.x0) / (crop.y1 - crop.y0)) : aspect;
      // Optional push-in focus (pilot iteration -02): a normalized
      // rect of the VIEW (crop coordinates when a crop is set) naming
      // the lines the shot is about, so they are legible at
      // full-screen (the -01 Senate page rendered too small to read).
      // Since iteration -04 the focus no longer AIMS the zoom — the
      // zoom is centred on the document (below) — it only SIZES it:
      // the push-in is as deep as the focus rect needs, capped by the
      // credit zone.
      let focus = null;
      if (shot.props.focus) {
        const f = shot.props.focus;
        for (const k of ['x0', 'y0', 'x1', 'y1']) {
          if (!(f[k] >= 0 && f[k] <= 1)) throw new LimitError(`${shot.shot_id}: focus ${k} out of [0,1]`);
        }
        if (!(f.x1 > f.x0 && f.y1 > f.y0)) throw new LimitError(`${shot.shot_id}: degenerate focus`);
        focus = { x0: f.x0, y0: f.y0, x1: f.x1, y1: f.y1 };
      }
      // Credit-zone reservation (pilot iterations -03/-04): the
      // credit rect is inviolable. In -02 the B6_C2 push-in scaled
      // the page UNDER the credit plate and the translucent plate
      // washed out over the bright page — the credit read as
      // obscured. Iteration -03 cleared the zone by shifting the
      // zoom centre RIGHT (cx ~1400 on B6_C2/B2_C9/B8_C1); the owner
      // rejected that outright — in the pre-pilot videos the zoom
      // went to the document's centre, and his screenshots showed
      // the page slid right with black at the left and the credit
      // squeezed. Iteration -04: the push-in scales about the VIEW
      // CENTRE and the centre never moves — `zoom` records the view
      // centre itself as (cx, cy). Iteration -05 kept the centre
      // rule and restored the visible zoom: collisions were cleared
      // by scaling the VIEW down — never by stepping the zoom below
      // its floor and never by shifting.
      // Iteration -06 REPLACES the end-state half of that rule (see
      // the placement loop below): barring the END STATE from the
      // credit rect was satisfiable only by shrinking the view —
      // B6_C2's viewScale fell to 0.44 and the page started at
      // 18.6% of frame width (the owner's -05 verdict: documents
      // start zooming from a tiny size and cut away before they can
      // be read). The BASE box still may not enter the credit rect;
      // the end state may pass BENEATH the credit's plate (0.92
      // opaque, rendered above the page), and check_render section
      // F proves the credit still reads on the end-state pixels.
      const creditRect = credit
        ? { x: credit.bbox.x - 8 * s, y: credit.bbox.y - 8 * s, w: credit.bbox.w + 16 * s, h: credit.bbox.h + 16 * s }
        : null;
      const rectsHit = (a, b) => a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
      // Pilot iteration -05 (owner ruling on the -04 samples): the
      // -04 centre rule held, but its zoom died — end zooms of
      // 1.00–1.10 read as static pages ("no zoom on the document").
      // The push-in now ENDS inside [gates.docpage_min_end_zoom,
      // gates.docpage_max_end_zoom] (1.5–2.0) on every DocPage shot.
      // The zoom target is the focus rect, else the highlight band;
      // its size sets the fill zoom and its CENTRE must sit at the
      // view centre within gates.docpage_target_center_tolerance —
      // the data crops the excerpt to centre the spoken lines, so a
      // z≈1.0 or off-centre DocPage is unrepresentable. The pivot
      // stays the view centre (zoom.cx/cy == the doc box centre).
      //
      // Format v2.0 (owner verdict on the finished E6, 2026-11-22):
      // the -05 centre rule and the 1.5 zoom floor TOGETHER pushed
      // the highlight band out of the frame — a band spanning ~86%
      // of the frame width at base covers ~128% of it at z=1.5
      // about the view centre, so on 8 of E6's 9 banded DocPages
      // only 76–98% of the band was visible in the landed state
      // and the highlighted lines ran off the left/right edges.
      // For BANDED shots the landing now follows the BAND, not the
      // page centre: (1) the view may shrink below the credit-only
      // floor (bounded by the -06 start-size floors) until the
      // whole band fits inside the frame's safe margins at the
      // target zoom; (2) zoom.cx/cy record where the doc centre
      // LANDS (the renderer's exact semantics) so the band's
      // centre lands on the frame centre, clamped so the page's
      // end coverage of the frame never regresses; (3) if the band
      // still cannot fit at gates.docpage_band_fit_min_zoom, the
      // shot is unrepresentable — the data must narrow the band
      // or split the shot. The centre rule below now binds only
      // band-less (focus) targets; check_render section A proves
      // the band-in-frame property from this record on pixels.
      const GATE = LIMITS.gates;
      // CAMERA VARIETY (post-E8 fix build, owner amendment
      // 2026-11-24): push-in-only on every document page is
      // monotonous — props.camera_move declares one of push-in |
      // pull-out | pan-h | pan-v | pan-zoom (absent = push-in, and
      // legacy shotlists lay out identically). Every move is
      // motivated by the highlight path and runs the SAME
      // land-and-hold window computed below (landS); the layout
      // emits the legacy `zoom` unchanged AND a `cam` record
      // {move, from, to, land_s} the renderer follows when present.
      // The no-adjacent-repeat rule is validator-enforced (sibling
      // workstream); THIS case enforces that a declared move is
      // representable on this shot's geometry.
      const CAMERA_MOVES = ['push-in', 'pull-out', 'pan-h', 'pan-v', 'pan-zoom'];
      const cameraMove = shot.props.camera_move ?? 'push-in';
      if (!CAMERA_MOVES.includes(cameraMove)) {
        throw new LimitError(`${shot.shot_id}: DocPage camera_move ${JSON.stringify(shot.props.camera_move)} is not one of ${CAMERA_MOVES.join(' | ')}`);
      }
      // v2.11 (Class I): the authorable band rectangle and
      // its authored draw window are DELETED — carrying
      // either key fails the build rather than being
      // silently ignored. The band itself comes from
      // props.band_derived (see derivedBandRects above).
      if (shot.props.band !== undefined) {
        throw new LimitError(`${shot.shot_id}: props.band is deleted (v2.11, Class I) — the band derives from the passage's measured ink: name the passage in props.passage and record the derivation in props.band_derived`);
      }
      if (shot.props.bandWindow !== undefined) {
        throw new LimitError(`${shot.shot_id}: props.bandWindow is deleted (v2.11, Class I) — the band's draw window derives from the camera landing`);
      }
      const derivedBand = derivedBandRects(shot, crop);
      const bandProp = derivedBand ? derivedBand.rect : null;
      const bandLines = derivedBand ? derivedBand.lines : null;
      const target = focus ?? (bandProp
        ? { x0: bandProp.x0, y0: bandProp.y0, x1: bandProp.x1, y1: bandProp.y1 }
        : null);
      if (!target && cameraMove !== 'push-in') {
        throw new LimitError(`${shot.shot_id}: DocPage camera_move '${cameraMove}' has no focus or highlight band to motivate it — a camera move follows the spoken lines, so declare props.focus or props.passage, or use push-in`);
      }
      if (target && !bandProp) {
        const tcx = (target.x0 + target.x1) / 2;
        const tcy = (target.y0 + target.y1) / 2;
        if (Math.abs(tcx - 0.5) > GATE.docpage_target_center_tolerance
          || Math.abs(tcy - 0.5) > GATE.docpage_target_center_tolerance) {
          throw new LimitError(`${shot.shot_id}: DocPage zoom target centre (${round2(tcx)}, ${round2(tcy)}) is not the view centre — crop the excerpt so the spoken lines sit at its centre`);
        }
      }
      // LAND AND HOLD (pilot iteration -06, owner verdict on the
      // -05 samples): the push-in used to run the baked spring over
      // the WHOLE shot, so it reached its final state only at the
      // last frame and the hold at full size was ~0 — the pages cut
      // away before they could be read. The landing time is now
      // computed HERE, mirroring the -05 NumberCard final-value
      // hold: the final state must rest for the D6 reading time of
      // the shot's own text (its caption, floored at
      // global.min_hold_s) before the shot ends, and the zoom
      // window is capped at gates.docpage_max_zoom_window_s — the
      // zoom shortens to fit the hold, never the reverse. The
      // renderer runs the spring over [0, land_s] exactly as the
      // manifest records it (zoom.land_s).
      const holdNeed = Math.max(
        G.min_hold_s,
        hasCaption ? wordCount(shot.props.caption.text) / G.hold_words_per_second : 0,
      );
      const landS = Math.min(GATE.docpage_max_zoom_window_s, shot.duration_s - holdNeed);
      if (target && landS < GATE.docpage_min_zoom_window_s) {
        throw new LimitError(`${shot.shot_id}: DocPage shot too short for a visible push-in + reading hold: ${round2(shot.duration_s)}s shot, hold ${round2(holdNeed)}s leaves a ${round2(landS)}s zoom window < ${GATE.docpage_min_zoom_window_s}s minimum`);
      }
      // Placement (iteration -06): credit protection guards the
      // BASE box only, and may shrink the view only to
      // gates.docpage_min_view_scale — below that the shot is
      // unrepresentable and the DATA must change (re-crop, shorter
      // credit). The push-in end state is no longer barred from
      // the credit rect: at z >= 1.5 over a readable view it covers
      // the bottom-left by geometry, and the credit rides on its
      // own 0.92-opaque plate above the page (legibility proven on
      // pixels by check_render section F). The zoom never steps
      // below its floor and the view never shifts.
      const maxW = W * L.doc_max_width_frac;
      const maxH = H * (hasCaption ? 0.8 : L.doc_max_height_frac);
      let dw = 0, dh = 0, dx = 0, dy = 0, zoom = null, cam = null;
      let viewScale = 1;
      while (true) {
        dw = maxW * viewScale;
        dh = dw / viewAspect;
        if (dh > maxH * viewScale) { dh = maxH * viewScale; dw = dh * viewAspect; }
        dx = (W - dw) / 2;
        dy = (hasCaption ? H * 0.46 : H / 2) - dh / 2;
        let clear = !creditRect || !rectsHit({ x: dx, y: dy, w: dw, h: dh }, creditRect);
        if (!clear && creditRect) {
          // Shift the page up to clear the credit before
          // shrinking it (the 30px credit at the 64px margin
          // reaches higher; shrinking below the view floor
          // for a shiftable page is the wrong trade).
          const shifted = creditRect.y - dh - 8 * s;
          if (shifted >= G.safe_margin_px_at_1080 * s) {
            dy = shifted;
            clear = !rectsHit({ x: dx, y: dy, w: dw, h: dh }, creditRect);
          }
        }
        if (clear) break;
        if (viewScale <= GATE.docpage_min_view_scale) {
          throw new LimitError(`${shot.shot_id}: doc page cannot clear the credit zone at the minimum view scale ${GATE.docpage_min_view_scale} — re-crop the excerpt or shorten the credit`);
        }
        viewScale = Math.max(GATE.docpage_min_view_scale, Math.round(viewScale * 0.95 * 1000) / 1000);
      }
      if (target) {
        const fw = (target.x1 - target.x0) * dw;
        const fh = (target.y1 - target.y0) * dh;
        const zFill = Math.min((W * 0.94) / fw, (H * 0.86) / fh);
        const zWant = Math.min(GATE.docpage_max_end_zoom, Math.max(GATE.docpage_min_end_zoom, zFill));
        let z = zWant;
        let landCx = dx + dw / 2;
        let landCy = dy + dh / 2;
        if (bandProp) {
          // BANDED LANDING (format v2.0, flaw F1): the band must
          // be FULLY inside the frame's safe margins in the landed
          // state. The band's screen size at zoom z is its base
          // size times z; if it cannot fit at the wanted zoom,
          // shrink the view — bounded by the -06 start-size
          // floors — until it can. The zoom itself may step below
          // the 1.5 floor only down to
          // gates.docpage_band_fit_min_zoom; below that the shot
          // is unrepresentable and the data must change.
          const mx = W * G.safe_margin_x_frac;
          const mt = H * G.safe_margin_top_frac;
          const mb = H * G.safe_margin_bottom_frac;
          const bwFrac = bandProp.x1 - bandProp.x0;
          const bhFrac = bandProp.y1 - bandProp.y0;
          const bandFitZ = () => Math.min((W - 2 * mx) / (bwFrac * dw), (H - mt - mb) / (bhFrac * dh));
          while (bandFitZ() < zWant) {
            const nvs = Math.round(viewScale * 0.95 * 1000) / 1000;
            const ndw = Math.min(maxW * nvs, maxH * nvs * viewAspect);
            const ndh = ndw / viewAspect;
            if (ndw < GATE.docpage_min_start_width_frac * W && ndh < GATE.docpage_min_start_height_frac * H) break;
            viewScale = nvs;
            dw = maxW * viewScale;
            dh = dw / viewAspect;
            if (dh > maxH * viewScale) { dh = maxH * viewScale; dw = dh * viewAspect; }
            dx = (W - dw) / 2;
            dy = (hasCaption ? H * 0.46 : H / 2) - dh / 2;
          }
          z = Math.min(zWant, bandFitZ());
          if (z < GATE.docpage_band_fit_min_zoom) {
            throw new LimitError(`${shot.shot_id}: DocPage highlight band (${round2(bwFrac * 100)}% x ${round2(bhFrac * 100)}% of the view) cannot fit inside the frame at the minimum band-fit zoom ${GATE.docpage_band_fit_min_zoom} — narrow the band to the spoken lines or split the shot`);
          }
          // Land the band's centre on the frame centre (zoom.cx/cy
          // record where the doc centre LANDS — the renderer's
          // exact semantics); clamp so the page's end coverage of
          // the frame never regresses on an axis it covered.
          const docCx = dx + dw / 2;
          const docCy = dy + dh / 2;
          const bcx = dx + ((bandProp.x0 + bandProp.x1) / 2) * dw;
          const bcy = dy + ((bandProp.y0 + bandProp.y1) / 2) * dh;
          landCx = W / 2 - z * (bcx - docCx);
          landCy = H / 2 - z * (bcy - docCy);
          const endW = dw * z;
          const endH = dh * z;
          if (endW >= W) landCx = Math.min(endW / 2, Math.max(W - endW / 2, landCx));
          if (endH >= H) landCy = Math.min(endH / 2, Math.max(H - endH / 2, landCy));
          // Prove the band end rect sits inside the safe margins
          // after clamping; if coverage and band-fit conflict,
          // the shot is unrepresentable as cropped.
          const bx0 = landCx + z * ((dx + bandProp.x0 * dw) - docCx);
          const bx1 = landCx + z * ((dx + bandProp.x1 * dw) - docCx);
          const by0 = landCy + z * ((dy + bandProp.y0 * dh) - docCy);
          const by1 = landCy + z * ((dy + bandProp.y1 * dh) - docCy);
          if (bx0 < mx - 1 || bx1 > W - mx + 1 || by0 < mt - 1 || by1 > H - mb + 1) {
            throw new LimitError(`${shot.shot_id}: DocPage band cannot be kept inside the frame while the page covers it — re-crop the excerpt so the spoken lines sit nearer the page centre`);
          }
        }
        zoom = { z: round2(z), cx: round2(landCx), cy: round2(landCy), land_s: round2(landS) };
        // START / END SIZE FLOORS (iteration -06): the document
        // must open readable and land big — either dimension may
        // satisfy a floor, so a portrait page qualifies by height.
        if (dw < GATE.docpage_min_start_width_frac * W && dh < GATE.docpage_min_start_height_frac * H) {
          throw new LimitError(`${shot.shot_id}: DocPage starts too small (${round2(dw / W * 100)}%W / ${round2(dh / H * 100)}%H; floor ${GATE.docpage_min_start_width_frac * 100}%W or ${GATE.docpage_min_start_height_frac * 100}%H)`);
        }
        if (dw * z < GATE.docpage_min_end_width_frac * W && dh * z < GATE.docpage_min_end_height_frac * H) {
          throw new LimitError(`${shot.shot_id}: DocPage end state too small (${round2(dw * z / W * 100)}%W / ${round2(dh * z / H * 100)}%H; floor ${GATE.docpage_min_end_width_frac * 100}%W or ${GATE.docpage_min_end_height_frac * 100}%H)`);
        }
        // CAMERA VARIETY — the `cam` record (post-E8 fix build).
        // Geometry helpers in BASE screen coordinates (the doc box
        // before any camera move): a framing state {z, cx, cy} has
        // the renderer's exact semantics — (cx, cy) is where the
        // doc centre LANDS at zoom z, so a doc-space point q lands
        // at state + z * (q - docCentre). fitZFor is the band-fit
        // test: the largest z at which a rect, centred on the frame
        // centre, still sits inside the safe margins.
        const docCx = dx + dw / 2;
        const docCy = dy + dh / 2;
        const smx = W * G.safe_margin_x_frac;
        const smt = H * G.safe_margin_top_frac;
        const smb = H * G.safe_margin_bottom_frac;
        const baseRect = (r) => ({
          x: dx + r.x0 * dw, y: dy + r.y0 * dh,
          w: (r.x1 - r.x0) * dw, h: (r.y1 - r.y0) * dh,
        });
        const fitZFor = (r) => {
          const b = baseRect(r);
          return Math.min((W - 2 * smx) / b.w, (H - smt - smb) / b.h);
        };
        const frameCentreOn = (r, zz) => {
          const b = baseRect(r);
          let cx = W / 2 - zz * ((b.x + b.w / 2) - docCx);
          let cy = H / 2 - zz * ((b.y + b.h / 2) - docCy);
          const ew = dw * zz, eh = dh * zz;
          if (ew >= W) cx = Math.min(ew / 2, Math.max(W - ew / 2, cx));
          if (eh >= H) cy = Math.min(eh / 2, Math.max(H - eh / 2, cy));
          return { cx, cy };
        };
        const rectAtState = (st, r) => {
          const b = baseRect(r);
          return {
            x0: st.cx + st.z * (b.x - docCx), x1: st.cx + st.z * (b.x + b.w - docCx),
            y0: st.cy + st.z * (b.y - docCy), y1: st.cy + st.z * (b.y + b.h - docCy),
          };
        };
        // MOTIVATION INVARIANT, from state: the first spoken
        // region inside the framing at readable size = the
        // band-fit test (safe margins) at that state.
        const fitsSafeAt = (st, r) => {
          const q = rectAtState(st, r);
          return q.x0 >= smx - 1 && q.x1 <= W - smx + 1 && q.y0 >= smt - 1 && q.y1 <= H - smb + 1;
        };
        // MOTIVATION INVARIANT, to state: the framing CONTAINS
        // the band's last-lines region (frame bounds; the hold
        // itself is guaranteed by landS above).
        const containsAt = (st, r) => {
          const q = rectAtState(st, r);
          return q.x0 >= -1 && q.x1 <= W + 1 && q.y0 >= -1 && q.y1 <= H + 1;
        };
        const halfFirst = (r, axis) => (axis === 'x'
          ? { x0: r.x0, y0: r.y0, x1: (r.x0 + r.x1) / 2, y1: r.y1 }
          : { x0: r.x0, y0: r.y0, x1: r.x1, y1: (r.y0 + r.y1) / 2 });
        const halfLast = (r, axis) => (axis === 'x'
          ? { x0: (r.x0 + r.x1) / 2, y0: r.y0, x1: r.x1, y1: r.y1 }
          : { x0: r.x0, y0: (r.y0 + r.y1) / 2, x1: r.x1, y1: r.y1 });
        const spokenRegion = bandProp
          ? { x0: bandProp.x0, y0: bandProp.y0, x1: bandProp.x1, y1: bandProp.y1 }
          : target;
        const state = (zz, c) => ({ z: round2(zz), cx: round2(c.cx), cy: round2(c.cy) });
        if (cameraMove === 'push-in') {
          // Today's behaviour, byte-for-byte: from the base view
          // (z=1 about the view centre) to the recorded zoom.
          cam = {
            move: cameraMove,
            from: { z: 1, cx: round2(docCx), cy: round2(docCy) },
            to: { z: zoom.z, cx: zoom.cx, cy: zoom.cy },
            land_s: zoom.land_s,
          };
        } else if (cameraMove === 'pull-out') {
          // From a close framing on the FIRST spoken region
          // (props.focus, else the band's first-lines = top half)
          // at z in [min_end, max_end] with the band-fit rules
          // applied to the start framing, out to the full readable
          // view (z=1). The END state is the base box itself, so
          // the base box must satisfy the end floors.
          const firstRegion = focus ?? halfFirst(spokenRegion, 'y');
          const fb = baseRect(firstRegion);
          const zFillFirst = Math.min((W * 0.94) / fb.w, (H * 0.86) / fb.h);
          const zStart = Math.min(
            Math.min(GATE.docpage_max_end_zoom, Math.max(GATE.docpage_min_end_zoom, zFillFirst)),
            fitZFor(firstRegion),
          );
          if (zStart < GATE.docpage_min_end_zoom - 1e-9) {
            throw new LimitError(`${shot.shot_id}: DocPage pull-out start framing cannot hold the first spoken region inside the frame at a zoom in [${GATE.docpage_min_end_zoom}, ${GATE.docpage_max_end_zoom}] (band-fit allows ${round2(fitZFor(firstRegion))}) — narrow the first region or choose another move`);
          }
          if (dw < GATE.docpage_min_end_width_frac * W && dh < GATE.docpage_min_end_height_frac * H) {
            throw new LimitError(`${shot.shot_id}: DocPage pull-out end state too small — the full view is ${round2(dw / W * 100)}%W / ${round2(dh / H * 100)}%H and a pull-out ends on it (floor ${GATE.docpage_min_end_width_frac * 100}%W or ${GATE.docpage_min_end_height_frac * 100}%H); the excerpt cannot satisfy both the start framing's readability and the end floors — re-crop or choose another move`);
          }
          const from = state(zStart, frameCentreOn(firstRegion, zStart));
          const to = { z: 1, cx: round2(docCx), cy: round2(docCy) };
          if (!fitsSafeAt(from, firstRegion)) {
            throw new LimitError(`${shot.shot_id}: DocPage pull-out from-framing does not contain the first spoken region inside the safe frame — re-crop the excerpt so the first lines sit nearer the page centre`);
          }
          if (!containsAt(to, halfLast(spokenRegion, 'y'))) {
            throw new LimitError(`${shot.shot_id}: DocPage pull-out end framing does not contain the band's last lines — the full view must hold the whole spoken path`);
          }
          cam = { move: cameraMove, from, to, land_s: round2(landS) };
        } else if (cameraMove === 'pan-h' || cameraMove === 'pan-v') {
          // Constant z travelling along one axis: from the band's
          // first-lines end to its last-lines end. z is the
          // band-fit zoom for the band computed the same way as
          // the push-in target zoom, applied to the END regions
          // (each end framing must fit its own half of the band —
          // the whole band is what the camera travels across, so
          // it is deliberately NOT required to fit at once).
          const axis = cameraMove === 'pan-h' ? 'x' : 'y';
          const firstRegion = halfFirst(spokenRegion, axis);
          const lastRegion = halfLast(spokenRegion, axis);
          const fb = baseRect(firstRegion);
          const zFill = Math.min((W * 0.94) / fb.w, (H * 0.86) / fb.h);
          const zWantPan = Math.min(GATE.docpage_max_end_zoom, Math.max(GATE.docpage_min_end_zoom, zFill));
          const zPan = Math.min(zWantPan, fitZFor(firstRegion), fitZFor(lastRegion));
          if (zPan < GATE.docpage_band_fit_min_zoom) {
            throw new LimitError(`${shot.shot_id}: DocPage ${cameraMove} end regions cannot fit inside the frame at the minimum band-fit zoom ${GATE.docpage_band_fit_min_zoom} — narrow the band to the spoken lines or split the shot`);
          }
          const rb = baseRect(spokenRegion);
          const bandAxisPx = (axis === 'x' ? rb.w : rb.h) * zPan;
          const frameDim = axis === 'x' ? W : H;
          const midC = frameCentreOn(spokenRegion, zPan);
          const fromC = frameCentreOn(firstRegion, zPan);
          const toC = frameCentreOn(lastRegion, zPan);
          // The perpendicular centre coordinate is fixed at the
          // whole band's framing centre; only the pan axis moves.
          if (axis === 'x') { fromC.cy = midC.cy; toC.cy = midC.cy; } else { fromC.cx = midC.cx; toC.cx = midC.cx; }
          const travel = axis === 'x' ? Math.abs(toC.cx - fromC.cx) : Math.abs(toC.cy - fromC.cy);
          if (travel / frameDim < GATE.docpage_pan_min_travel_frac) {
            throw new LimitError(`${shot.shot_id}: DocPage ${cameraMove} centre travel ${round2(travel / frameDim * 100)}% of the frame is below the ${GATE.docpage_pan_min_travel_frac * 100}% minimum (docpage_pan_min_travel_frac) — a declared pan that cannot travel is unrepresentable: widen the band along the pan axis or choose another move`);
          }
          if (bandAxisPx <= frameDim) {
            throw new LimitError(`${shot.shot_id}: DocPage ${cameraMove} band is not larger than the framed window on the pan axis — there is nothing to pan across; widen the band along the pan axis or choose another move`);
          }
          const from = state(zPan, fromC);
          const to = state(zPan, toC);
          if (!fitsSafeAt(from, firstRegion) || !fitsSafeAt(to, lastRegion)) {
            throw new LimitError(`${shot.shot_id}: DocPage ${cameraMove} end framings do not keep the band's first/last lines inside the safe frame — re-crop the excerpt so the spoken lines sit nearer the page centre`);
          }
          cam = { move: cameraMove, from, to, land_s: round2(landS) };
        } else {
          // pan-zoom: the centre moves first-region -> last-region
          // (halves along the band's longer screen axis) AND the
          // zoom changes by >= 0.25. The to state is the existing
          // push-in landing (the whole spoken region, held); the
          // from state is band-fit on the first region alone.
          const rb = baseRect(spokenRegion);
          const axis = rb.w >= rb.h ? 'x' : 'y';
          const firstRegion = halfFirst(spokenRegion, axis);
          const lastRegion = halfLast(spokenRegion, axis);
          const fb = baseRect(firstRegion);
          const zFillFirst = Math.min((W * 0.94) / fb.w, (H * 0.86) / fb.h);
          const zWantFirst = Math.min(GATE.docpage_max_end_zoom, Math.max(GATE.docpage_min_end_zoom, zFillFirst));
          const zFrom = Math.min(zWantFirst, fitZFor(firstRegion));
          if (zFrom < GATE.docpage_band_fit_min_zoom || z < GATE.docpage_band_fit_min_zoom) {
            throw new LimitError(`${shot.shot_id}: DocPage pan-zoom framing cannot fit inside the frame at the minimum band-fit zoom ${GATE.docpage_band_fit_min_zoom} — narrow the band to the spoken lines or split the shot`);
          }
          if (Math.abs(zFrom - z) < 0.25 - 1e-9) {
            throw new LimitError(`${shot.shot_id}: DocPage pan-zoom zoom change ${round2(Math.abs(zFrom - z))} is below the 0.25 minimum (from z=${round2(zFrom)} to z=${round2(z)}) — a pan-zoom must both travel and visibly close in or pull back: narrow the first region or choose pan-${axis === 'x' ? 'h' : 'v'}`);
          }
          const from = state(zFrom, frameCentreOn(firstRegion, zFrom));
          const to = { z: zoom.z, cx: zoom.cx, cy: zoom.cy };
          if (!fitsSafeAt(from, firstRegion)) {
            throw new LimitError(`${shot.shot_id}: DocPage pan-zoom from-framing does not contain the first spoken region inside the safe frame — re-crop the excerpt so the first lines sit nearer the page centre`);
          }
          if (!containsAt(to, lastRegion)) {
            throw new LimitError(`${shot.shot_id}: DocPage pan-zoom end framing does not contain the band's last lines — the landing must hold the end of the spoken path`);
          }
          cam = { move: cameraMove, from, to, land_s: round2(landS) };
        }
      }
      const docEl = {
        id: `${shot.shot_id}:doc`, shot_id: shot.shot_id, kind: 'doc', plate: false,
        bbox: { x: round2(dx), y: round2(dy), w: round2(dw), h: round2(dh) }, frames: allFrames,
        ...(crop ? { crop } : {}),
        ...(focus ? { focus } : {}),
        ...(zoom ? { zoom } : {}),
        ...(cam ? { cam } : {}),
      };
      elements.push(docEl);
      if (bandProp) {
        // BAND DRAW-ON (pilot iteration -06, kept; timing
        // derivation v2.11 Class I): the band draws on
        // left-to-right over its window, recorded on the
        // element as draw {from, to}; the renderer clips the
        // band by the baked spring's progress over that
        // window. The window itself now DERIVES from the
        // camera: the highlight draws on over the landing
        // [0, landS] — the move is the highlight path — and
        // holds to the shot end; no authored window remains.
        // A landing shorter than gates.docpage_band_min_draw_s
        // is a rectangle appearing all at once by another
        // name — unrepresentable as a banded shot.
        if (!(landS >= GATE.docpage_band_min_draw_s)) {
          throw new LimitError(`${shot.shot_id}: DocPage derived band draw window ${round2(landS)}s (the camera landing) < ${GATE.docpage_band_min_draw_s}s minimum — the highlight must draw on, not appear; lengthen the shot or present the passage another approved way (v2.11, Class I)`);
        }
        elements.push({
          id: `${shot.shot_id}:band`, shot_id: shot.shot_id, kind: 'band', plate: false,
          bbox: {
            x: round2(dx + bandProp.x0 * dw), y: round2(dy + bandProp.y0 * dh),
            w: round2((bandProp.x1 - bandProp.x0) * dw), h: round2((bandProp.y1 - bandProp.y0) * dh),
          },
          lines: bandLines.map((r) => ({
            x: round2(dx + r.x0 * dw), y: round2(dy + r.y0 * dh),
            w: round2((r.x1 - r.x0) * dw), h: round2((r.y1 - r.y0) * dh),
          })),
          frames: frames(env.fps, 0, shot.duration_s),
          draw: { from: 0, to: round2(landS) },
        });
      }
      if (hasCaption) captionPlate(shot, ctx, elements, shot.props.caption, 'caption', L);
      break;
    }
    case 'MapShot': {
      requireAsset(shot, 'MapShot');
      // Format v2.0 (flaw F5): the map element carries its camera
      // like every photo element, and the path element records its
      // points in MAP space. The renderer draws the route INSIDE
      // the same transformed layer as the map image, driven by
      // this one record — before v2.0 the route was a sibling
      // overlay in raw screen coordinates while the map slid and
      // zoomed beneath it (the owner's "the line slides against
      // the map"), and the manifest recorded neither the camera
      // nor the points, so no gate could see the defect.
      // MapShot (round 6, re-attack A N4): the map element carries NO
      // focal. MapLayer renders the map centre-crop (objectFit cover, no
      // objectPosition) — focal is a PhotoBg concept — so the focal this
      // spread used to emit was dead data the zoom gate then judged as
      // if it were the rendered framing. focalFor still validates a
      // MapShot's props.focal shape (the validator range-checks it for
      // every template); it is simply not a map geometry input.
      focalFor(shot);
      elements.push({ id: `${shot.shot_id}:map`, shot_id: shot.shot_id, kind: 'map', bbox: full, frames: allFrames, plate: false, camera: cameraFor(shot) });
      const label = shot.props.label;
      if (label) {
      const win = textWindow(shot, label, 'label');
      const fit = fitText(label.text, {
        fontKey: 'garamond700', startSize: L.label_font_px_at_1080 * s, minSize: L.label_min_font_px_at_1080 * s,
        maxWidth: W * 0.5, maxLines: 1, letterSpacing: 0.08 * L.label_font_px_at_1080 * s,
      });
      const padX = 20 * s;
      const padY = 11 * s;
      elements.push({
        id: `${shot.shot_id}:label-plate`, shot_id: shot.shot_id, kind: 'plate', plate: true,
        bbox: { x: round2(safe.x), y: round2(safe.y), w: round2(fit.width + 2 * padX), h: round2(fit.height + 2 * padY) },
        frames: frames(env.fps, Math.max(0, win.rs - 0.15), win.out),
      });
      elements.push({
        id: `${shot.shot_id}:label`, shot_id: shot.shot_id, kind: 'text', role: 'label',
        text: label.text, fontKey: 'garamond700', fontSize: round2(fit.size), plate: true,
        bbox: { x: round2(safe.x + padX), y: round2(safe.y + padY), w: round2(fit.width), h: round2(fit.height) },
        frames: frames(env.fps, win.rs, win.out),
      });
      }
      if (shot.props.path) {
        const pw = shot.props.pathWindow ?? { reveal: [0, 1], out: shot.duration_s };
        elements.push({
          id: `${shot.shot_id}:path`, shot_id: shot.shot_id, kind: 'path', plate: false,
          bbox: full, frames: frames(env.fps, pw.reveal[0], pw.out),
          points: shot.props.path.points.map((p) => [round2(p[0] * 10000) / 10000, round2(p[1] * 10000) / 10000]),
          space: 'map',
        });
      }
      break;
    }
    case 'NumberCard':
    case 'NumberCard2': {
      // Pilot iteration -02 (owner ruling): a NumberCard carries a REAL
      // photo backing like every other shot — the -01 card floated on a
      // near-black matte and read as a black screen, and its empty 3.4 s
      // lead-in defeated blackdetect. Value + label each sit on their
      // own plate (per-element plates, post-E8 fix build — see the
      // plate block below).
      if (!shot.asset && !shot.props.compare && !shot.props.value) requireAsset(shot, 'NumberCard');
      if (shot.asset) elements.push({ id: `${shot.shot_id}:photo`, shot_id: shot.shot_id, kind: 'photo', bbox: full, frames: allFrames, plate: false, camera: cameraFor(shot), ...(focalFor(shot) ? { focal: focalFor(shot) } : {}) });
      if (shot.props.compare && !shot.props.value) {
        // Compare mode (motion prototype): two to four values instead of
        // one; absent props.compare this branch never runs.
        compareElements(shot, ctx, elements);
        break;
      }
      const v = shot.props.value;
      if (!v) throw new LimitError(`${shot.shot_id}: NumberCard requires props.value`);
      if (v.text.length > L.value_max_chars) throw new LimitError(`${shot.shot_id}: value over ${L.value_max_chars} chars`);
      const GATE = LIMITS.gates;
      let win;
      let anchors = null;
      if (v.steps) {
        // Pilot iteration -03: stepped values are REMOVED. The -02
        // Oakland card swapped $3,587 -> $4,906 -> $5,000 as discrete
        // cards at 0.6 s holds and the owner read it as a broken
        // counter ('the counter doesn't work'). Multi-value cards now
        // count CONTINUOUSLY through value.anchors.
        throw new LimitError(`${shot.shot_id}: value.steps was removed in format v1.2 — use value.anchors (continuous count)`);
      }
      if (v.anchors) {
        // Anchored count: the number rolls continuously and passes
        // each anchor value at its recorded time — the anchors are
        // the narration beats the count is synced to (set from ASR).
        if (!Array.isArray(v.anchors) || v.anchors.length < 2) {
          throw new LimitError(`${shot.shot_id}: value.anchors needs at least 2 anchors`);
        }
        anchors = v.anchors;
        let prevAt = -Infinity;
        for (let i = 0; i < anchors.length; i++) {
          const a = anchors[i];
          if (!(typeof a.value === 'number' && Number.isFinite(a.value))) {
            throw new LimitError(`${shot.shot_id}: anchor ${i} value is not a finite number`);
          }
          if (!(a.at >= 0 && a.at <= shot.duration_s)) {
            throw new LimitError(`${shot.shot_id}: anchor ${i} at=${a.at} outside the shot`);
          }
          if (a.at < prevAt) throw new LimitError(`${shot.shot_id}: anchor times not non-decreasing`);
          prevAt = a.at;
        }
        // Round-3 P12: every anchor must lie within the
        // count's endpoint range. The count runs from the
        // first anchor's value to the last one's; a middle
        // anchor outside that range makes the rolling
        // display assert a figure the card never declares
        // (the attack's middle anchor of 999,999,999,999
        // was accepted, and the count flashed $500B on its
        // way through). Refused at design time.
        const aLo = Math.min(anchors[0].value,
                             anchors[anchors.length - 1].value);
        const aHi = Math.max(anchors[0].value,
                             anchors[anchors.length - 1].value);
        for (let i = 0; i < anchors.length; i++) {
          const av = anchors[i].value;
          if (av < aLo || av > aHi) {
            throw new LimitError(`${shot.shot_id}: anchor ${i} value ${av} lies outside the count's endpoint range [${aLo}, ${aHi}] — anchors stay within the range the count runs between (round-3 P12)`);
          }
        }
        const m = /^(\D*)([\d,]+(?:\.\d+)?)(.*)$/.exec(v.text);
        if (!m) throw new LimitError(`${shot.shot_id}: cannot parse value text ${JSON.stringify(v.text)} for anchors`);
        const lastA = anchors[anchors.length - 1];
        const formatted = formatDeclaredCount(m[1], lastA.value, m[3], m[2]);
        if (formatted !== v.text) {
          throw new LimitError(`${shot.shot_id}: last anchor formats to ${formatted}, not props.value.text ${v.text}`);
        }
        if (!(v.out > lastA.at && v.out <= shot.duration_s + 1e-6)) {
          throw new LimitError(`${shot.shot_id}: value out must follow the last anchor`);
        }
        if (lastA.at - anchors[0].at < GATE.count_min_window_s - 1e-6) {
          throw new LimitError(`${shot.shot_id}: anchored count span ${round2(lastA.at - anchors[0].at)}s < ${GATE.count_min_window_s}s minimum (counter flicker rule)`);
        }
        // D6 for an anchored card: the card is on screen, counting,
        // from the first anchor; the whole span must satisfy the hold
        // and the final value must rest >= the static-first minimum.
        const need = Math.max(G.min_hold_s, wordCount(v.text) / G.hold_words_per_second);
        if (v.out - anchors[0].at < need - 1e-6) {
          throw new LimitError(`${shot.shot_id}: anchored value span ${round2(v.out - anchors[0].at)}s < required ${round2(need)}s (D6)`);
        }
        if (v.out - lastA.at < LIMITS.complexity.static_first_min_complete_s - 1e-6) {
          throw new LimitError(`${shot.shot_id}: final anchored value rests < ${LIMITS.complexity.static_first_min_complete_s}s (static-first)`);
        }
        win = { rs: anchors[0].at, re: anchors[0].at + 0.3, out: v.out };
      } else {
        win = textWindow(shot, v, 'value');
        if (v.count && win.re - win.rs < GATE.count_min_window_s - 1e-6) {
          throw new LimitError(`${shot.shot_id}: count window ${round2(win.re - win.rs)}s < ${GATE.count_min_window_s}s minimum (counter flicker rule)`);
        }
        if (v.count) {
          // v2.3: the held string of a free count is the shared
          // formatter's output at progress 1 — it must reproduce
          // the declared text exactly, or the card would hold a
          // number the narration never said (E8_09's declared
          // "$64.5M" held as "$65M" on v2.2's integer rounding).
          const fm = /^(\D*)([\d,]+(?:\.\d+)?)(.*)$/.exec(v.text);
          if (!fm) {
            throw new LimitError(`${shot.shot_id}: counting value text ${JSON.stringify(v.text)} carries no number to count to`);
          }
          const held = formatDeclaredCount(fm[1], parseFloat(fm[2].replace(/,/g, '')), fm[3], fm[2]);
          if (held !== v.text) {
            throw new LimitError(`${shot.shot_id}: count would hold ${JSON.stringify(held)}, not props.value.text ${JSON.stringify(v.text)} — declare the value in the exact form the counter prints (grouping and decimals as spoken)`);
          }
        }
      }
      // Final-value hold (pilot iteration -05, owner ruling on the
      // -04 samples): the count was right but the final number faded
      // the instant it arrived, with no time to read it. After the
      // count reaches its final value (last anchor, or the reveal
      // end of a plain count), the value must rest FULLY VISIBLE for
      // its D6 reading time — the value's own words and any label's,
      // floored at global.min_hold_s — before any fade (value.out)
      // and before the shot ends.
      if (anchors || v.count) {
        const countEnd = anchors ? anchors[anchors.length - 1].at : win.re;
        const labelText = shot.props.label ? shot.props.label.text : '';
        const holdNeed = Math.max(
          G.min_hold_s,
          wordCount(v.text) / G.hold_words_per_second,
          labelText ? wordCount(labelText) / G.hold_words_per_second : 0,
        );
        if (shot.duration_s - countEnd < holdNeed - 1e-6) {
          throw new LimitError(`${shot.shot_id}: final value holds ${round2(shot.duration_s - countEnd)}s to shot end < required ${round2(holdNeed)}s (final-value hold)`);
        }
        if (v.out - countEnd < holdNeed - 1e-6) {
          throw new LimitError(`${shot.shot_id}: final value holds ${round2(v.out - countEnd)}s to its fade < required ${round2(holdNeed)}s (final-value hold)`);
        }
      }
      // The count's frame strings, enumerated ONCE here and shared
      // by the NumberCard2 fit below and the R8-F4 worst-case fit
      // gate further down — the renderer draws only at frame
      // instants, so this enumeration (through src/format.mjs, the
      // same functions the renderer draws with) is EVERY string
      // the count can ever render.
      const enumerateCountStrings = (parsed) => {
        const strs = [];
        if (anchors) {
          const f0 = Math.floor(anchors[0].at * env.fps);
          const f1 = Math.ceil(anchors[anchors.length - 1].at * env.fps);
          for (let f = f0; f <= f1; f++) {
            strs.push(formatDeclaredCount(parsed.prefix,
              anchoredCountValue(anchors, f / env.fps),
              parsed.suffix, parsed.numericText));
          }
        } else if (v.count) {
          // No fake intermediate values (owner 2026-12-14): a
          // free count reveals its FINAL value only — the only
          // string it can ever paint is the declared text.
          strs.push(v.text);
        }
        return strs;
      };
      const valueFitOpts = {
        fontKey: 'playfair900', startSize: L.value_font_px_at_1080 * s, minSize: L.value_min_font_px_at_1080 * s,
        maxWidth: safe.w * 0.92, maxLines: 1,
      };
      let fit;
      if ((shot.template === 'NumberCard2' || shot.template === 'NumberCard') && (anchors || v.count)) {
        // NumberCard2 (R8-F4 ROOT FIX, DECISIONS 2026-12-04): the
        // frozen NumberCard sizes the value box — and with it the
        // plate — from the DECLARED final string, so a count whose
        // widest intermediate outgrows that box is refused by the
        // R8-F4 gate and the card can only ship static (E14
        // amendment 15: four cards). NumberCard2 fits the box to
        // the count's WIDEST ENUMERATED string instead: the plate
        // (box + the same padding) then holds every frame the
        // count can draw BY CONSTRUCTION, and the gate below
        // verifies the construction. measureText is linear in
        // font size, so the widest string at one size is the
        // widest at every size. If the widest string cannot fit
        // the max width even at the minimum font, fitText throws
        // and the layout fails closed at design time — there is
        // no static fallback in this path.
        const parsed0 = parseDeclaredText(v.text);
        let widestStr = v.text;
        if (parsed0) {
          let widestRef = measureText(v.text, 'playfair900', 1);
          for (const str of enumerateCountStrings(parsed0)) {
            const w = measureText(str, 'playfair900', 1);
            if (w > widestRef) { widestRef = w; widestStr = str; }
          }
        }
        try {
          fit = fitText(widestStr, valueFitOpts);
        } catch (e) {
          throw new LimitError(`${shot.shot_id}: widest count string ${JSON.stringify(widestStr)} cannot fit the value plate at the minimum font — the count is refused at design time (NumberCard2 worst-case fit, R8-F4 root fix): ${e.message}`);
        }
      } else {
        fit = fitText(v.text, valueFitOpts);
      }
      const vx = (W - fit.width) / 2;
      const vy = H * 0.44 - fit.height / 2;
      let labelFit = null;
      let labelWin = null;
      if (shot.props.label) {
        labelWin = textWindow(shot, shot.props.label, 'value-label');
        labelFit = fitText(shot.props.label.text, {
          fontKey: 'garamond400', startSize: L.label_font_px_at_1080 * s, minSize: G.essential_text_min_px_at_1080 * s,
          maxWidth: safe.w * 0.8, maxLines: 1, letterSpacing: 0.06 * L.label_font_px_at_1080 * s,
        });
      }
      // Value plate padding (tightened in format v1.7, pilot
      // iteration -07, owner-approved plate treatment) — declared
      // here because the worst-case fit gate below measures against
      // the plate box built from it; the per-element plate block
      // below uses the same values for the plate bboxes.
      const padX = 24 * s;
      const padY = 14 * s;
      // WORST-CASE FIT (R8-F4; post-E8 fix build, shora synthesis
      // decision 4 — Duck's method): under NumberCard the value
      // element and its plate are sized from the DECLARED final
      // text, but the renderer interpolates the count CONTINUOUSLY through its
      // anchors (smoothstep legs) or its reveal window (bezier
      // easeOut), so a mid-count string can be wider than the
      // final one — the audit PoC re-anchored a real card through
      // 999,999,999,999 and every layer passed while the renderer
      // would have drawn "$999,999,999,999" in a box measured for
      // "$1,000,000". The renderer draws only at frame instants,
      // so enumerating every frame of the count window through
      // the shared formatter (src/format.mjs, the same functions
      // the renderer draws with) enumerates EVERY string the
      // count can ever render: the widest of them must fit the
      // value element's PLATE box (value box + the plate padding
      // this layout assigns it), or layout fails closed.
      // NumberCard2 (R8-F4 root fix, DECISIONS 2026-12-04) sizes
      // the value box from that widest string in the first place,
      // so for the successor this gate verifies a construction
      // that already holds; for the original it remains the
      // refusal it was built as.
      // The fit target is the plate, not the value box (coordinator
      // ruling, post-E8 fix build A1-fix): the R8-F4 defect class
      // is a rendered string overflowing its PLATE onto the page —
      // the owner's rule is that text must never be clipped by its
      // own plate — so spill from the value box into its own plate
      // padding is the padding doing its job, not a defect.
      if (anchors || v.count) {
        const parsed = parseDeclaredText(v.text);
        if (parsed) {
          let widest = v.text;
          let widestW = fit.width;
          const consider = (str) => {
            const w = measureText(str, 'playfair900', fit.size);
            if (w > widestW) { widestW = w; widest = str; }
          };
          // The enumeration is the shared one declared above
          // (enumerateCountStrings) — the same strings the
          // NumberCard2 fit is priced from, so the fit and this
          // gate can never enumerate different counts.
          for (const str of enumerateCountStrings(parsed)) consider(str);
          // The plate this layout assigns the value element: the
          // value box plus its plate padding (padX, declared above —
          // the same padding the value plate's bbox below is built
          // from: fit.width + 2*padX).
          const valuePlateW = fit.width + 2 * padX;
          if (widestW > valuePlateW + 1e-6) {
            throw new LimitError(`${shot.shot_id}: widest count string ${JSON.stringify(widest)} (${round2(widestW)}px at ${round2(fit.size)}px) does not fit the value element's plate (${round2(valuePlateW)}px wide; value box ${round2(fit.width)}px measured for ${JSON.stringify(v.text)} plus its plate padding) — an intermediate count value would overflow its plate (worst-case fit, R8-F4)`);
          }
        }
      }
      // PER-ELEMENT PLATES (plate trilogy part 1; post-E8 fix
      // build): a plate's geometry follows its content in time.
      // This card used to build ONE plate — the union of the value
      // and label boxes, timed to the earliest element — and the
      // renderer drew it as a static box, so a staggered
      // value/label rendered as an empty slab (E8_09: the plate
      // sat 3.77 s before its number). Following the
      // KineticStatement per-line precedent, the value and the
      // label now each get their own plate, hugging that element
      // and timed to that element's onset (0.15 s lead, the
      // plate-lead allowance): a staggered value/label is
      // unrepresentable as one early full-size slab.
      // (padX/padY are declared above, before the worst-case fit
      // gate that measures against the plate box built from them.)
      const labelGap = labelFit ? 2 * padY + 12 * s : 0;
      elements.push({
        id: `${shot.shot_id}:value-plate`, shot_id: shot.shot_id, kind: 'plate', plate: true,
        frosted: true,
        bbox: {
          x: round2(vx - padX), y: round2(vy - padY),
          w: round2(fit.width + 2 * padX), h: round2(fit.height + 2 * padY),
        },
        frames: frames(env.fps, Math.max(0, win.rs - 0.15), win.out),
      });
      elements.push({
        id: `${shot.shot_id}:value`, shot_id: shot.shot_id, kind: 'text', role: 'value',
        text: v.text, fontKey: 'playfair900', fontSize: round2(fit.size), plate: true,
        bbox: { x: round2(vx), y: round2(vy), w: round2(fit.width), h: round2(fit.height) },
        frames: frames(env.fps, win.rs, win.out),
        ...(anchors ? { anchors: anchors.map((a) => ({ value: a.value, at: a.at })) } : {}),
      });
      if (labelFit && labelWin) {
        // The label's own plate (per-element plates, above): it
        // hugs the label and enters with the label — never with
        // the value, however far apart the two are staggered.
        elements.push({
          id: `${shot.shot_id}:value-label-plate`, shot_id: shot.shot_id, kind: 'plate', plate: true,
          frosted: true,
          bbox: {
            x: round2((W - labelFit.width) / 2 - padX), y: round2(vy + fit.height + labelGap - padY),
            w: round2(labelFit.width + 2 * padX), h: round2(labelFit.height + 2 * padY),
          },
          frames: frames(env.fps, Math.max(0, labelWin.rs - 0.15), labelWin.out),
        });
        elements.push({
          id: `${shot.shot_id}:value-label`, shot_id: shot.shot_id, kind: 'text', role: 'value-label',
          text: shot.props.label.text, fontKey: 'garamond400', fontSize: round2(labelFit.size), plate: true,
          bbox: { x: round2((W - labelFit.width) / 2), y: round2(vy + fit.height + labelGap), w: round2(labelFit.width), h: round2(labelFit.height) },
          frames: frames(env.fps, labelWin.rs, labelWin.out),
        });
      }
      break;
    }
    case 'QuoteCard': {
      if (shot.asset) {
        elements.push({ id: `${shot.shot_id}:photo`, shot_id: shot.shot_id, kind: 'photo', bbox: full, frames: allFrames, plate: false, camera: cameraFor(shot), ...(focalFor(shot) ? { focal: focalFor(shot) } : {}) });
      } else {
        // No asset of its own: the standard banked backdrop
        // (root-fix build, 2026-11-23) replaces the flat matte.
        elements.push({ id: `${shot.shot_id}:backdrop`, shot_id: shot.shot_id, kind: 'backdrop', bbox: full, frames: allFrames, plate: false, file: quoteBackdropFor(shot) });
      }
      const q = shot.props.quote;
      if (!q) throw new LimitError(`${shot.shot_id}: QuoteCard requires props.quote`);
      // textWindow first (v2.6, red-team G1): it throws the
      // NAMED "quote missing text" violation; the length read
      // used to run first, so a missing text died here as an
      // unhandled "Cannot read properties of undefined" —
      // a crash, not a violation.
      const win = textWindow(shot, q, 'quote');
      if (q.text.length > L.quote_max_chars) throw new LimitError(`${shot.shot_id}: quote over ${L.quote_max_chars} chars`);
      // PLATE HUGS THE TEXT (format v2.0, flaw F2): the quote
      // block used to be a fixed block_width_frac slab and the
      // plate inherited the slack. Fit against the cap, then
      // shrink the block to the widest fitted line.
      const blockCapW = W * L.block_width_frac;
      // Structured copy (broadcast standard, owner 2026-12-31): a
      // quote whose origin is 'authored' is typeset shotlist copy, set
      // upright; the italic face stays the voice of a verbatim
      // document quote (origin 'document' or undeclared).
      if (q.origin !== undefined && !['authored', 'document'].includes(q.origin)) {
        throw new LimitError(`${shot.shot_id}: quote.origin must be 'authored' or 'document'`);
      }
      const quoteFont = q.origin === 'authored' ? 'garamond700' : 'garamond400i';
      const fit = fitText(q.text, {
        fontKey: quoteFont, startSize: L.quote_font_px_at_1080 * s, minSize: L.quote_min_font_px_at_1080 * s,
        maxWidth: blockCapW, maxLines: 6,
      });
      const blockW = fit.width;
      let attrFit = null;
      let attrH = 0;
      let attrWin = null;
      if (shot.props.attribution) {
        const a = shot.props.attribution;
        if (a.text.length > L.attribution_max_chars) throw new LimitError(`${shot.shot_id}: attribution over limit`);
        attrFit = fitText(a.text, {
          fontKey: 'garamond700', startSize: L.attribution_font_px_at_1080 * s, minSize: G.credit_text_min_px_at_1080 * s,
          maxWidth: blockW, maxLines: 1, letterSpacing: 0.08 * L.attribution_font_px_at_1080 * s,
        });
        attrH = (shot.asset ? 52 : 14) * s + attrFit.height; // asset plates pad 22 each side + 8 gap
        // The attribution carries its OWN window when the data
        // declares one (every E8 QuoteCard does: quote at 0.3 s,
        // attribution at 1.2 s) — layout used to ignore it and
        // land the attribution with the quote. An attribution
        // with no declared window keeps the quote's (the golden
        // fixture's shape).
        attrWin = a.reveal ? textWindow(shot, a, 'attribution') : win;
      }
      const totalH = fit.height + attrH;
      // Zone (owner 2026-12-15): a quote over a portrait must
      // never cover eyes/mouth — 'lower' seats the plates in
      // the lower frame (gold/black treatment unchanged).
      // Default centre keeps closed-episode goldens identical.
      // 'lower' is for photo-backed portraits only: with no
      // shot.asset the banked QUOTE_BACKDROPS draw their glowing
      // horizon line at ~0.68 H, and a lower seat would put the
      // quote on/under that line — so an asset-less card always
      // centres at 0.47 H, above the horizon (owner 2026-12-27).
      // A QuoteCard carrying a source excerpt (e10 delta fix 7)
      // seats its quote higher (0.34 H) so the readable excerpt
      // panel sits beneath it; without one the seat is unchanged.
      const excerpt = shot.props.source_excerpt;
      const hasExcerpt = excerpt !== undefined && excerpt !== null;
      if (hasExcerpt && q.zone === 'lower') {
        throw new LimitError(`${shot.shot_id}: a QuoteCard with source_excerpt seats its quote high — drop quote.zone 'lower'`);
      }
      const by = hasExcerpt
        ? H * 0.34 - totalH / 2
        : (q.zone === 'lower' && shot.asset)
          ? H * 0.68 - totalH / 2
          : H * 0.47 - totalH / 2;
      // PER-ELEMENT PLATES (plate trilogy part 1; post-E8 fix
      // build — the NumberCard/KineticStatement principle): the
      // quote and the attribution each get a plate hugging that
      // element and timed to that element's onset, instead of one
      // union plate timed to the quote. Plates still exist only
      // over a photo asset (a bare QuoteCard rides its banked
      // backdrop plateless, unchanged).
      if (shot.asset) {
        elements.push({
          id: `${shot.shot_id}:quote-plate`, shot_id: shot.shot_id, kind: 'plate', plate: true,
          bbox: { x: round2((W - blockW) / 2 - 26 * s), y: round2(by - 22 * s), w: round2(blockW + 52 * s), h: round2(fit.height + 44 * s) },
          frames: frames(env.fps, Math.max(0, win.rs - 0.15), win.out),
        });
      }
      elements.push({
        id: `${shot.shot_id}:quote`, shot_id: shot.shot_id, kind: 'text', role: 'quote',
        text: q.text, fontKey: quoteFont, fontSize: round2(fit.size), plate: !!shot.asset,
        bbox: { x: round2((W - blockW) / 2), y: round2(by), w: round2(blockW), h: round2(fit.height) },
        frames: frames(env.fps, win.rs, win.out),
      });
      if (attrFit) {
        if (shot.asset) {
          elements.push({
            id: `${shot.shot_id}:attribution-plate`, shot_id: shot.shot_id, kind: 'plate', plate: true,
            bbox: { x: round2((W + blockW) / 2 - attrFit.width - 26 * s), y: round2(by + fit.height + 52 * s - 22 * s), w: round2(attrFit.width + 52 * s), h: round2(attrFit.height + 44 * s) },
            frames: frames(env.fps, Math.max(0, attrWin.rs - 0.15), attrWin.out),
          });
        }
        elements.push({
          id: `${shot.shot_id}:attribution`, shot_id: shot.shot_id, kind: 'text', role: 'attribution',
          text: shot.props.attribution.text, fontKey: 'garamond700', fontSize: round2(attrFit.size), plate: !!shot.asset,
          bbox: { x: round2((W + blockW) / 2 - attrFit.width), y: round2(by + fit.height + (shot.asset ? 52 : 14) * s), w: round2(attrFit.width), h: round2(attrFit.height) },
          frames: frames(env.fps, attrWin.rs, attrWin.out),
        });
      }
      // SOURCE-SCAN CHIP (RULES S23 amendment, owner 2026-12-30):
      // a document quote is the verbatim line typeset large in
      // code (props.quote above) plus the scan shown SMALL as
      // provenance — top-right, with its citation under it. The
      // chip never carries the reading: a full-frame or
      // reading-size scan is refused by the validator from
      // Episode 10. Optional; absent = layout unchanged.
      // SOURCE EXCERPT (owner order 2026-12-31, e10 delta fix 7;
      // amends the RULES S23 source_chip): the tiny corner scan
      // thumbnail read as noise. The provenance is now a clean,
      // readable excerpt of the source typeset in code — 1..3
      // lines of the printed passage with ONE highlighted line
      // (the quoted sentence) at >= excerpt_highlight_min_px_at_1080
      // (36 px, above the owner's 30 px floor), context lines at the
      // essential-text floor, and the citation kept beneath. It is
      // centred under the quote on its own plate with an amber rule
      // marking the highlighted line. A chip and an excerpt never
      // ride together.
      if (hasExcerpt) {
        const chipToo = shot.props.source_chip;
        if (chipToo !== undefined && chipToo !== null) {
          throw new LimitError(`${shot.shot_id}: QuoteCard carries source_excerpt and source_chip — the excerpt replaces the chip`);
        }
        if (typeof excerpt !== 'object' || !Array.isArray(excerpt.lines)
            || excerpt.lines.length < 1 || excerpt.lines.length > L.excerpt_max_lines
            || excerpt.lines.some((t) => typeof t !== 'string' || !t.trim())) {
          throw new LimitError(`${shot.shot_id}: source_excerpt.lines must be 1..${L.excerpt_max_lines} non-empty strings`);
        }
        // TEXT-LOCKED HIGHLIGHT (owner order 2027-01-01, mirror of
        // Time And Ledger E38 Render #3 fix a): highlight may be the
        // exact quoted substring (a string). Its character spans are
        // derived here (text-lock.mjs, one exact occurrence or refuse)
        // and only those characters carry the marker; every line that
        // holds a span is set as a highlighted line. The legacy integer
        // form (a whole line) still renders for sealed episodes; the
        // validator refuses it from RENDER3_FIXES_FROM_EPISODE.
        let hi = excerpt.highlight ?? 0;
        let lockSpans = null;
        if (typeof excerpt.highlight === 'string') {
          try {
            lockSpans = textLockSpans(excerpt.lines, excerpt.highlight);
          } catch (e) {
            throw new LimitError(`${shot.shot_id}: source_excerpt ${e.message}`);
          }
          hi = null;
        } else if (!Number.isInteger(hi) || hi < 0 || hi >= excerpt.lines.length) {
          throw new LimitError(`${shot.shot_id}: source_excerpt.highlight must index one of its lines or be the exact quoted substring`);
        }
        const isHiLine = (i) => (lockSpans ? lockSpans.some((sp) => sp.line === i) : i === hi);
        const spansOf = (i) => (lockSpans ? lockSpans.filter((sp) => sp.line === i).map((sp) => ({ start: sp.start, end: sp.end })) : null);
        if (typeof excerpt.citation !== 'string' || !excerpt.citation.trim()) {
          throw new LimitError(`${shot.shot_id}: source_excerpt.citation must be non-empty — the citation stays`);
        }
        if (excerpt.citation.length > L.chip_citation_max_chars) {
          throw new LimitError(`${shot.shot_id}: source_excerpt citation over ${L.chip_citation_max_chars} chars`);
        }
        const capW = W * L.excerpt_width_frac;
        const padX = 28 * s;
        const padY = 20 * s;
        const rule = 6 * s;
        const lineGap = 8 * s;
        const minCtx = G.essential_text_min_px_at_1080 * s;
        const hiMin = Math.max(L.excerpt_highlight_min_px_at_1080, 30) * s;
        const fits = excerpt.lines.map((t, i) => {
          const isHi = isHiLine(i);
          const f = fitText(t, {
            fontKey: isHi ? 'garamond700' : 'garamond400',
            startSize: isHi ? L.excerpt_highlight_font_px_at_1080 * s : minCtx,
            minSize: isHi ? hiMin : minCtx,
            maxWidth: capW - 2 * padX - rule, maxLines: 1,
          });
          if (f.lines && f.lines.length > 1) {
            throw new LimitError(`${shot.shot_id}: source_excerpt line ${i} does not fit one line at a legible size — shorten it`);
          }
          return { t, isHi, f, fontKey: isHi ? 'garamond700' : 'garamond400', spans: spansOf(i) };
        });
        const citeSize = minCtx;
        const citeFit = fitText(excerpt.citation, {
          fontKey: 'garamond400', startSize: citeSize, minSize: citeSize,
          maxWidth: capW - 2 * padX, maxLines: 1,
        });
        const innerW = Math.max(...fits.map((x) => x.f.width + inkOverhang(x.fontKey, x.f.size)), citeFit.width) + rule;
        const panelW = innerW + 2 * padX;
        const linesH = fits.reduce((a, x) => a + x.f.height, 0) + lineGap * (fits.length - 1);
        const panelH = linesH + lineGap * 2 + citeFit.height + 2 * padY;
        const px = (W - panelW) / 2;
        const quoteBottom = by + totalH + (shot.asset ? 22 * s : 0);
        const py = quoteBottom + 40 * s;
        if (py + panelH > H - safe.y) {
          throw new LimitError(`${shot.shot_id}: source_excerpt panel runs past the bottom safe margin — fewer or shorter lines`);
        }
        const exWin = excerpt.reveal ? frames(env.fps, excerpt.reveal[0], excerpt.out ?? shot.duration_s) : frames(env.fps, win.rs, win.out);
        const exEls = [{
          id: `${shot.shot_id}:excerpt-plate`, shot_id: shot.shot_id, kind: 'plate', plate: true, role: 'excerpt-plate',
          bbox: { x: round2(px), y: round2(py), w: round2(panelW), h: round2(panelH) },
          frames: exWin,
        }];
        let ly = py + padY;
        for (const [i, x] of fits.entries()) {
          const tx = px + padX + rule;
          exEls.push({
            id: `${shot.shot_id}:excerpt-${i}`, shot_id: shot.shot_id, kind: 'text', role: 'excerpt',
            highlight: x.isHi, ...(x.isHi ? { rule: { x: round2(px + padX - 2 * s), w: round2(rule) } } : {}),
            ...(x.spans && x.spans.length ? {
              spans: x.spans,
              // measured extent of each span (registration / overlap
              // evidence only — the renderer paints the characters)
              span_boxes: x.spans.map((sp) => ({
                x: round2(tx + measureText(x.t.slice(0, sp.start), x.fontKey, x.f.size)),
                w: round2(measureText(x.t.slice(sp.start, sp.end), x.fontKey, x.f.size)),
              })),
            } : {}),
            text: x.t, fontKey: x.fontKey, fontSize: round2(x.f.size), plate: true,
            bbox: { x: round2(tx), y: round2(ly), w: round2(x.f.width + inkOverhang(x.fontKey, x.f.size)), h: round2(x.f.height) },
            frames: exWin,
          });
          ly += x.f.height + lineGap;
        }
        exEls.push({
          id: `${shot.shot_id}:excerpt-citation`, shot_id: shot.shot_id, kind: 'text', role: 'excerpt-citation',
          text: excerpt.citation, fontKey: 'garamond400', fontSize: round2(citeFit.size), plate: true, align: 'right',
          bbox: { x: round2(px + panelW - padX - citeFit.width), y: round2(ly + lineGap), w: round2(citeFit.width), h: round2(citeFit.height) },
          frames: exWin,
        });
        const panel = exEls[0].bbox;
        for (const e of elements) {
          if (e.shot_id !== shot.shot_id || !['text', 'plate', 'credit'].includes(e.kind)) continue;
          const dx = Math.min(panel.x + panel.w, e.bbox.x + e.bbox.w) - Math.max(panel.x, e.bbox.x);
          const dy = Math.min(panel.y + panel.h, e.bbox.y + e.bbox.h) - Math.max(panel.y, e.bbox.y);
          if (dx > 0.01 && dy > 0.01) {
            throw new LimitError(`${shot.shot_id}: source_excerpt panel overlaps ${e.id} — shorten the quote or the excerpt`);
          }
        }
        elements.push(...exEls);
      }
      const chip = shot.props.source_chip;
      if (chip !== undefined && chip !== null) {
        if (typeof chip !== 'object' || typeof chip.file !== 'string' || !chip.file.trim()
            || typeof chip.citation !== 'string' || !chip.citation.trim()) {
          throw new LimitError(`${shot.shot_id}: QuoteCard source_chip must be {file, citation} with both non-empty`);
        }
        if (chip.citation.length > L.chip_citation_max_chars) {
          throw new LimitError(`${shot.shot_id}: source_chip citation over ${L.chip_citation_max_chars} chars`);
        }
        const chipW = W * L.chip_width_frac;
        const chipH = chipW * L.chip_aspect;
        const chipX = W - safe.x - chipW;
        const chipY = H * G.safe_margin_top_frac;
        const citeSize = G.essential_text_min_px_at_1080 * s;
        const citeFit = fitText(chip.citation, {
          fontKey: 'garamond400', startSize: citeSize, minSize: citeSize,
          maxWidth: W * L.chip_citation_width_frac, maxLines: 2,
        });
        const citeW = citeFit.width + inkOverhang('garamond400', citeFit.size);
        const chipEl = {
          id: `${shot.shot_id}:source-chip`, shot_id: shot.shot_id, kind: 'chip', plate: false,
          file: chip.file,
          bbox: { x: round2(chipX), y: round2(chipY), w: round2(chipW), h: round2(chipH) },
          frames: frames(env.fps, win.rs, win.out),
        };
        const citeEl = {
          id: `${shot.shot_id}:source-chip-citation`, shot_id: shot.shot_id, kind: 'text', role: 'chip-citation',
          text: chip.citation, fontKey: 'garamond400', fontSize: round2(citeFit.size), plate: false,
          lines: citeFit.lines, align: 'right',
          bbox: { x: round2(chipX - 16 * s - citeW), y: round2(chipY + chipH - citeFit.height), w: round2(citeW), h: round2(citeFit.height) },
          frames: frames(env.fps, win.rs, win.out),
        };
        for (const e of elements) {
          if (e.shot_id !== shot.shot_id || !['text', 'plate'].includes(e.kind)) continue;
          for (const c of [chipEl, citeEl]) {
            const dx = Math.min(c.bbox.x + c.bbox.w, e.bbox.x + e.bbox.w) - Math.max(c.bbox.x, e.bbox.x);
            const dy = Math.min(c.bbox.y + c.bbox.h, e.bbox.y + e.bbox.h) - Math.max(c.bbox.y, e.bbox.y);
            if (dx > 0.01 && dy > 0.01) {
              throw new LimitError(`${shot.shot_id}: source_chip ${c.id} overlaps ${e.id} — shorten the quote or seat it lower (quote.zone)`);
            }
          }
        }
        elements.push(chipEl, citeEl);
      }
      break;
    }
    case 'KineticStatement': {
      // Pilot iteration -02 (owner ruling): a KineticStatement carries a
      // REAL photo backing — text-only shots on the near-black matte
      // read as black screens. The validator additionally rejects
      // generated-matte backings for this template.
      // Asset-free is allowed only as a designed event scene:
      // hero diagram, or claim words + animated icons (owner
      // grammar-variety ruling 2026-12-14). Bare text on matte
      // still refuses.
      if (!shot.asset && !shot.props.diagram) requireAsset(shot, 'KineticStatement');
      if (shot.asset) elements.push({ id: `${shot.shot_id}:photo`, shot_id: shot.shot_id, kind: 'photo', bbox: full, frames: allFrames, plate: false, camera: cameraFor(shot), ...(focalFor(shot) ? { focal: focalFor(shot) } : {}) });
      const st = shot.props.statement;
      if (!st) throw new LimitError(`${shot.shot_id}: KineticStatement requires props.statement`);
      if (wordCount(st.text) > L.statement_max_words) {
        throw new LimitError(`${shot.shot_id}: statement over ${L.statement_max_words} words`);
      }
      if (st.text.length > L.statement_max_chars) {
        throw new LimitError(`${shot.shot_id}: statement over ${L.statement_max_chars} chars`);
      }
      let win;
      let wordTimes = null;
      let groupTimes = null;
      if (st.words) {
        // Word-by-word mode (owner style ruling, iteration -02): the
        // statement is the narration sentence itself, each word
        // revealing at its ASR spoken time. D6's post-reveal hold does
        // not apply — the reading happens WITH the voice, word by word;
        // what is enforced instead: the words concatenate exactly to
        // the statement, times are non-decreasing inside the shot, and
        // the completed statement rests fully visible for at least the
        // static-first minimum before out.
        if (!Array.isArray(st.words) || !st.words.length) {
          throw new LimitError(`${shot.shot_id}: statement.words must be a non-empty array`);
        }
        const joined = st.words.map((w) => w.text).join(' ');
        if (joined !== st.text) {
          throw new LimitError(`${shot.shot_id}: statement words do not concatenate to the statement text`);
        }
        // Token integrity (pilot iteration -03): the renderer maps
        // data words to rendered tokens BY INDEX after splitting the
        // statement on whitespace. A data entry containing a space
        // (B6_C3 in -02: 'certificates" —' as one entry) silently
        // shifted every later word by one slot and left the LAST
        // token with no entry — it fell back to at=0 and was on
        // screen from the first frame ('not.' visible ~6.9 s before
        // it was spoken). Fail closed: exactly one entry per
        // rendered token, identical text, in order.
        const tokens = st.text.split(/\s+/).filter(Boolean);
        if (st.words.length !== tokens.length) {
          throw new LimitError(`${shot.shot_id}: statement.words has ${st.words.length} entries for ${tokens.length} rendered tokens — one entry per token, no multi-token entries`);
        }
        for (let i = 0; i < tokens.length; i++) {
          if (st.words[i].text !== tokens[i]) {
            throw new LimitError(`${shot.shot_id}: statement.words[${i}] ${JSON.stringify(st.words[i].text)} != rendered token ${JSON.stringify(tokens[i])}`);
          }
        }
        let prev = -Infinity;
        for (const w of st.words) {
          if (!(w.at >= 0 && w.at <= shot.duration_s)) {
            throw new LimitError(`${shot.shot_id}: word ${JSON.stringify(w.text)} at=${w.at} outside the shot`);
          }
          if (w.at < prev) throw new LimitError(`${shot.shot_id}: word times not non-decreasing`);
          prev = w.at;
        }
        const lastAt = st.words[st.words.length - 1].at;
        if (!(st.out > lastAt && st.out <= shot.duration_s + 1e-6)) {
          throw new LimitError(`${shot.shot_id}: statement out must follow the last word`);
        }
        if (st.out - (lastAt + 0.25) < LIMITS.complexity.static_first_min_complete_s - 1e-6) {
          throw new LimitError(`${shot.shot_id}: completed statement rests ${round2(st.out - lastAt - 0.25)}s < static-first minimum (word-by-word tail rule)`);
        }
        win = { rs: st.words[0].at, re: lastAt + 0.25, out: st.out };
        wordTimes = st.words.map((w) => ({ text: w.text, at: w.at }));
      } else if (st.groups) {
        // Groups mode (root-fix build, 2026-11-23; lesson L382
        // items 4+6): the statement reveals in narration-anchored
        // groups. The window is DERIVED from the first group's
        // onset — never from a declared reveal window. Before this
        // fix, groups data fell through to textWindow() with the
        // builder's hardcoded reveal [0.05, 0.9], so the plate
        // (started at win.rs - 0.15) sat EMPTY on screen from the
        // shot's first frames until the first group landed —
        // nine instances on E1, eight of which the mid-element
        // checker probe could not see. D6 alignment: groups mode
        // carries the same hold discipline as word-by-word mode —
        // the reading happens WITH the voice as the groups land,
        // so the generic post-reveal D6 hold does not apply; what
        // is enforced instead is the same contract words mode
        // enforces: exact concatenation, group boundaries on token
        // boundaries (the renderer's accumulation mapping), times
        // non-decreasing inside the shot, and the completed
        // statement resting fully visible for at least the
        // static-first minimum before out. An exact-onset window
        // now validates in both modes.
        if (!Array.isArray(st.groups) || !st.groups.length) {
          throw new LimitError(`${shot.shot_id}: statement.groups must be a non-empty array`);
        }
        const joined = st.groups.map((g) => g.text).join(' ');
        if (joined !== st.text) {
          throw new LimitError(`${shot.shot_id}: statement groups do not concatenate to the statement text`);
        }
        const tokens = st.text.split(/\s+/).filter(Boolean);
        let ti = 0;
        for (const g of st.groups) {
          const gt = String(g.text).split(/\s+/).filter(Boolean);
          if (!gt.length || ti + gt.length > tokens.length
              || gt.some((t, k) => tokens[ti + k] !== t)) {
            throw new LimitError(`${shot.shot_id}: statement group ${JSON.stringify(g.text)} does not align with the statement's tokens — group boundaries must fall on token boundaries`);
          }
          ti += gt.length;
        }
        let prev = -Infinity;
        for (const g of st.groups) {
          if (!(g.at >= 0 && g.at <= shot.duration_s)) {
            throw new LimitError(`${shot.shot_id}: group ${JSON.stringify(g.text)} at=${g.at} outside the shot`);
          }
          if (g.at < prev) throw new LimitError(`${shot.shot_id}: group times not non-decreasing`);
          prev = g.at;
        }
        const lastAt = st.groups[st.groups.length - 1].at;
        if (!(st.out > lastAt && st.out <= shot.duration_s + 1e-6)) {
          throw new LimitError(`${shot.shot_id}: statement out must follow the last group`);
        }
        if (st.out - (lastAt + 0.25) < LIMITS.complexity.static_first_min_complete_s - 1e-6) {
          throw new LimitError(`${shot.shot_id}: completed statement rests ${round2(st.out - lastAt - 0.25)}s < static-first minimum (groups tail rule)`);
        }
        win = { rs: st.groups[0].at, re: lastAt + 0.25, out: st.out };
        groupTimes = st.groups.map((g) => ({ text: g.text, at: g.at }));
      } else {
        win = textWindow(shot, st, 'statement');
      }
      // Fit with the orphan rule (pilot iteration -03): no wrapped
      // line of a multi-line statement may hold a single word. Take
      // the largest fitting size whose wrap is clean; fail closed if
      // none is (the statement must be reworded).
      const hasOrphan = (f) => f.lines.length > 1
        && f.lines.some((ln) => ln.split(/\s+/).filter(Boolean).length === 1);
      // Statement zone (pilot iteration -05, Gemini cold review of
      // the -04 samples): the repeated "faded backdrop + big dark
      // CENTRE plate" treatment read as slides. statement.zone picks
      // the plate's placement — 'center' (default; the v1.0–v1.4
      // geometry, pixel-identical), 'left' / 'right' (plate keyed to
      // a side zone, text left-aligned, narrower measure), 'lower'
      // (plate centred low). Word-by-word reveal and the plate
      // behind the text are unchanged; only placement/footprint vary.
      const zone = st.zone ?? 'center';
      if (!['center', 'left', 'right', 'lower'].includes(zone)) {
        throw new LimitError(`${shot.shot_id}: statement.zone must be center, left, right or lower`);
      }
      const fitMaxW = (zone === 'left' || zone === 'right') ? safe.w * 0.54 : safe.w * 0.88;
      let fit = fitText(st.text, {
        fontKey: 'playfair700', startSize: L.font_px_at_1080 * s, minSize: L.min_font_px_at_1080 * s,
        maxWidth: fitMaxW, maxLines: 3,
      });
      while (fit && hasOrphan(fit) && fit.size > L.min_font_px_at_1080 * s) {
        try {
          fit = fitText(st.text, {
            fontKey: 'playfair700', startSize: fit.size - 1, minSize: L.min_font_px_at_1080 * s,
            maxWidth: fitMaxW, maxLines: 3,
          });
        } catch { fit = null; }
      }
      if (!fit || hasOrphan(fit)) {
        throw new LimitError(`${shot.shot_id}: statement cannot be wrapped without an orphan line within the font floor`);
      }
      const align = zone === 'center' || zone === 'lower' ? 'center' : 'left';
      const blockX = zone === 'left' ? safe.x + 28 * s
        : zone === 'right' ? safe.x + safe.w - 28 * s - fit.width
          : (W - fit.width) / 2;
      // PER-LINE PLATES (library fix, 2026-11-23; owner-found defect
      // on the E7 samples): the statement used to carry ONE block
      // plate at its full final size from the first word — while the
      // words revealed line by line, the unrevealed lines' plate area
      // sat empty on screen (the E1 empty-plate class in space: on
      // E7_38 the plate spanned ~82% of frame width and three lines
      // tall while only the first line was on screen). The plate is
      // now one plate PER LINE: each hugs its own line's measured
      // width (18/12 padding at 1080 scale, the v1.7 hug) and enters
      // with its own line's first word (0.15 s lead, inside the
      // plate-lead allowance). Line slots are spread by the plates'
      // combined vertical padding (2 x 12) so a line's plate never
      // touches the neighbouring line's text box — the plate-hug and
      // foreign-text gates keep verifying every line plate against
      // its own line's text element, unchanged.
      const nLines = fit.lines.length;
      const pitch = fit.height / nLines;
      const spread = nLines > 1 ? 24 * s : 0;
      const blockH = fit.height + (nLines - 1) * spread;
      const by = (zone === 'lower' ? H * 0.70 : H * 0.46) - blockH / 2;
      const plateBox = {
        x: round2(blockX - 18 * s), y: round2(by - 12 * s),
        w: round2(fit.width + 36 * s), h: round2(blockH + 24 * s),
      };
      if (credit) {
        const cb = credit.bbox;
        if (plateBox.x < cb.x + cb.w && plateBox.x + plateBox.w > cb.x
          && plateBox.y < cb.y + cb.h && plateBox.y + plateBox.h > cb.y) {
          throw new LimitError(`${shot.shot_id}: statement plate (zone ${zone}) intersects the credit zone — pick another zone`);
        }
      }
      // Per-token reveal times (words mode: the token's own time;
      // groups mode: the containing group's time; static: none).
      let tokenTimes = null;
      if (wordTimes) {
        tokenTimes = wordTimes.map((w) => w.at);
      } else if (groupTimes) {
        tokenTimes = [];
        let gi = 0;
        let acc = '';
        for (const tok of st.text.split(/\s+/).filter(Boolean)) {
          acc = acc ? `${acc} ${tok}` : tok;
          tokenTimes.push(groupTimes[gi].at);
          if (acc === groupTimes[gi].text) { gi = Math.min(gi + 1, groupTimes.length - 1); acc = ''; }
        }
      }
      let tokIdx = 0;
      fit.lines.forEach((lineText, li) => {
        const nTok = lineText.split(/\s+/).filter(Boolean).length;
        const lineToks = tokenTimes ? tokenTimes.slice(tokIdx, tokIdx + nTok) : null;
        const lineStart = lineToks && lineToks.length ? lineToks[0] : win.rs;
        const lineW = measureText(lineText, 'playfair700', fit.size);
        const lineX = align === 'center' ? blockX + (fit.width - lineW) / 2 : blockX;
        const lineY = by + li * (pitch + spread);
        elements.push({
          id: `${shot.shot_id}:statement-plate-${li}`, shot_id: shot.shot_id, kind: 'plate', plate: true,
          frosted: true,
          bbox: {
            x: round2(lineX - 18 * s), y: round2(lineY - 12 * s),
            w: round2(lineW + 36 * s), h: round2(pitch + 24 * s),
          },
          frames: frames(env.fps, Math.max(0, lineStart - 0.15), win.out),
        });
        elements.push({
          id: `${shot.shot_id}:statement-${li}`, shot_id: shot.shot_id, kind: 'text', role: 'statement',
          text: lineText, fontKey: 'playfair700', fontSize: round2(fit.size), plate: true,
          bbox: { x: round2(lineX), y: round2(lineY), w: round2(lineW), h: round2(pitch) },
          frames: frames(env.fps, lineStart, win.out),
          lines: [lineText], align, zone, lineIndex: li,
          // Per-token reveal times for THIS line's tokens (groups
          // mode: each token carries its containing group's time) —
          // the checker's onset logic and probe placement read
          // wordTimes as the token-time record in both modes.
          ...(lineToks ? {
            wordTimes: lineText.split(/\s+/).filter(Boolean)
              .map((t, k) => ({ text: t, at: lineToks[k] })),
          } : {}),
        });
        tokIdx += nTok;
      });
      break;
    }
    case 'EndCard': {
      elements.push({ id: `${shot.shot_id}:matte`, shot_id: shot.shot_id, kind: 'matte', bbox: full, frames: allFrames, plate: false });
      const c = shot.props.card;
      if (!c) throw new LimitError(`${shot.shot_id}: EndCard requires props.card`);
      const win = textWindow(shot, { text: c.title, reveal: c.reveal, out: c.out }, 'endcard');
      const kicker = L.kicker_text;
      const kSize = G.essential_text_min_px_at_1080 * s;
      const kW = measureText(kicker, 'garamond700', kSize, 6 * s);
      const kH = kSize * FONT_METRICS.garamond700.line_height;
      const tFit = fitText(c.title, {
        fontKey: 'playfair700', startSize: L.title_font_px_at_1080 * s, minSize: 40 * s,
        maxWidth: safe.w * 0.9, maxLines: 2,
      });
      let sFit = null;
      if (c.subline) {
        sFit = fitText(c.subline, {
          fontKey: 'garamond400i', startSize: L.subline_font_px_at_1080 * s, minSize: G.essential_text_min_px_at_1080 * s,
          maxWidth: safe.w * 0.85, maxLines: 1,
        });
      }
      const gapK = 16 * s;
      const gapS = 14 * s;
      const totalH = kH + gapK + tFit.height + (sFit ? gapS + sFit.height : 0);
      let y = H * 0.47 - totalH / 2;
      elements.push({
        id: `${shot.shot_id}:kicker`, shot_id: shot.shot_id, kind: 'text', role: 'kicker',
        text: kicker, fontKey: 'garamond700', fontSize: round2(kSize), plate: false,
        // The letterSpacing layout priced (6*s, inside kW above)
        // is RECORDED on the element and the renderer reads it
        // back (library v2.3, 2026-11-24): on v2.2 the renderer
        // applied a hardcoded 6 px, so at any scale below 1080
        // the rendered kicker ran wider than this box and
        // TextEl's overflow:hidden cut the last glyph — E8_66's
        // "NEXT" held as "NEX" + a tick of the T, caught by the
        // E8 cold reviews. Same fix shape as the credit's
        // recorded 0.6*s spacing (2026-11-23, E7_47).
        letterSpacing: round2(6 * s),
        bbox: { x: round2((W - kW) / 2), y: round2(y), w: round2(kW), h: round2(kH) },
        frames: frames(env.fps, win.rs, win.out),
      });
      y += kH + gapK;
      elements.push({
        id: `${shot.shot_id}:endcard-title`, shot_id: shot.shot_id, kind: 'text', role: 'endcard-title',
        text: c.title, fontKey: 'playfair700', fontSize: round2(tFit.size), plate: false,
        lines: tFit.lines,
        bbox: { x: round2((W - tFit.width) / 2), y: round2(y), w: round2(tFit.width), h: round2(tFit.height) },
        frames: frames(env.fps, win.rs, win.out),
      });
      if (sFit) {
        y += tFit.height + gapS;
        elements.push({
          id: `${shot.shot_id}:endcard-subline`, shot_id: shot.shot_id, kind: 'text', role: 'endcard-subline',
          text: c.subline, fontKey: 'garamond400i', fontSize: round2(sFit.size), plate: false,
          lines: sFit.lines,
          bbox: {
            x: round2((W - sFit.width - inkOverhang('garamond400i', sFit.size)) / 2), y: round2(y),
            w: round2(sFit.width + inkOverhang('garamond400i', sFit.size)), h: round2(sFit.height),
          },
          frames: frames(env.fps, win.rs, win.out),
        });
      }
      break;
    }
    case 'MoneyFlow': {
      const { plot, win } = chartScaffold(shot, ctx, elements, credit, allFrames, { chartProp: 'flow' });
      pushChart(shot, ctx, elements, 'MoneyFlow', plot, win, buildMoneyFlow(shot, ctx, plot, L));
      break;
    }
    case 'MoneyFlow2': {
      const { plot, win } = chartScaffold(shot, ctx, elements, credit, allFrames, { chartProp: 'flow' });
      pushChart(shot, ctx, elements, 'MoneyFlow2', plot, win, buildMoneyFlow2(shot, ctx, plot, L));
      break;
    }
    case 'BarChart': {
      const { plot, win } = chartScaffold(shot, ctx, elements, credit, allFrames, { chartProp: 'chart' });
      pushChart(shot, ctx, elements, 'BarChart', plot, win, buildBarChart(shot, ctx, plot, L));
      break;
    }
    case 'LineChart': {
      const { plot, win } = chartScaffold(shot, ctx, elements, credit, allFrames, { chartProp: 'chart' });
      const plateEl = elements.find((e) => e.id === `${shot.shot_id}:chart-plate`);
      const plot2 = dualLineReservedPlot(shot, ctx, plot, plateEl?.bbox, L, 0);
      pushChart(shot, ctx, elements, 'LineChart', plot2, win, buildLineChart(shot, ctx, plot2, L));
      break;
    }
    case 'DualLineChart': {
      const { plot, win } = chartScaffold(shot, ctx, elements, credit, allFrames, { chartProp: 'chart' });
      // Same centred-label reserve as DualLineChart2: the
      // original's first axis label otherwise sits at
      // x=57.6, inside the 64px safe margin (fix3 S14).
      const plateEl = elements.find((e) => e.id === `${shot.shot_id}:chart-plate`);
      const plot2 = dualLineReservedPlot(shot, ctx, plot, plateEl?.bbox, L, 0);
      pushChart(shot, ctx, elements, 'DualLineChart', plot2, win, buildDualLineChart(shot, ctx, plot2, L));
      break;
    }
    case 'DualLineChart2': {
      const { plot, win, L: sL } = chartScaffold(shot, ctx, elements, credit, allFrames, { chartProp: 'chart' });
      const plateEl = elements.find((e) => e.id === `${shot.shot_id}:chart-plate`);
      const plot2 = dualLineReservedPlot(shot, ctx, plot, plateEl?.bbox, sL);
      pushChart(shot, ctx, elements, 'DualLineChart2', plot2, win, buildDualLineChart2(shot, ctx, plot2, sL));
      break;
    }
    case 'AnimatedLineChart': {
      const { plot, win } = chartScaffold(shot, ctx, elements, credit, allFrames, { chartProp: 'chart' });
      pushChart(shot, ctx, elements, 'AnimatedLineChart', plot, win, buildAnimatedLineChart(shot, ctx, plot, L));
      break;
    }
    case 'HeroObject': {
      const { plot, win } = chartScaffold(shot, ctx, elements, credit, allFrames, { chartProp: 'chart' });
      pushChart(shot, ctx, elements, 'HeroObject', plot, win, buildHeroObject(shot, ctx, plot, L));
      break;
    }
    case 'WaterfallChart': {
      const { plot, win } = chartScaffold(shot, ctx, elements, credit, allFrames, { chartProp: 'chart' });
      pushChart(shot, ctx, elements, 'WaterfallChart', plot, win, buildWaterfall(shot, ctx, plot, L));
      break;
    }
    case 'WaterfallChart2': {
      // A13 plate fit (successor-scoped): extent = columns +
      // labels + connectors; marks = the column count.
      const c = shot.props.chart;
      const marks = 1 + (c.steps ?? []).length + (c.total ? 1 : 0);
      const { plot, win, geometry } = buildFittedChart(shot, ctx, elements, credit, allFrames,
        { chartProp: 'chart' }, buildWaterfall2,
        (g) => unionExtent([
          ...g.rects, ...g.labels,
          ...g.connectors.map((cn) => ({
            x: Math.min(cn.x0, cn.x1), y: cn.y0 - 1,
            w: Math.abs(cn.x1 - cn.x0), h: 2,
          })),
        ]), marks, 'WaterfallChart2');
      pushChart(shot, ctx, elements, 'WaterfallChart2', plot, win, geometry);
      break;
    }
    case 'SlopeChart': {
      const { plot, win } = chartScaffold(shot, ctx, elements, credit, allFrames, { chartProp: 'chart' });
      pushChart(shot, ctx, elements, 'SlopeChart', plot, win, buildSlope(shot, ctx, plot, L));
      break;
    }
    case 'SlopeChart2': {
      const { plot, win } = chartScaffold(shot, ctx, elements, credit, allFrames, { chartProp: 'chart' });
      pushChart(shot, ctx, elements, 'SlopeChart2', plot, win, buildSlope2(shot, ctx, plot, L));
      break;
    }
    case 'AreaCompare': {
      const { plot, win } = chartScaffold(shot, ctx, elements, credit, allFrames, { chartProp: 'chart', caption: true });
      pushChart(shot, ctx, elements, 'AreaCompare', plot, win, buildAreaCompare(shot, ctx, plot, L));
      break;
    }
    case 'ShareDonut': {
      const { plot, win } = chartScaffold(shot, ctx, elements, credit, allFrames, { chartProp: 'chart' });
      pushChart(shot, ctx, elements, 'ShareDonut', plot, win, buildShareDonut(shot, ctx, plot, L));
      break;
    }
    case 'ShareDonut2': {
      // A13 plate fit (successor-scoped): extent = the ring,
      // the legend (labels + chips) and the callout when
      // declared; marks = segments.
      const c = shot.props.chart ?? {};
      const marks = c.segments?.length ?? 0;
      const { plot, win, geometry } = buildFittedChart(shot, ctx, elements, credit, allFrames,
        { chartProp: 'chart' }, buildShareDonut2,
        (g) => unionExtent([
          { x: g.center.x - g.center.r, y: g.center.y - g.center.r, w: 2 * g.center.r, h: 2 * g.center.r },
          ...g.labels,
          ...g.legendRows.map((r) => ({ x: r.x, y: r.y - r.chip / 2, w: r.chip, h: r.chip })),
          ...(g.callout ? [g.callout] : []),
        ]), marks, 'ShareDonut2');
      pushChart(shot, ctx, elements, 'ShareDonut2', plot, win, geometry);
      break;
    }
    case 'TimeBreakdown': {
      const { plot, win } = chartScaffold(shot, ctx, elements, credit, allFrames, { chartProp: 'chart' });
      pushChart(shot, ctx, elements, 'TimeBreakdown', plot, win, buildTimeBreakdown(shot, ctx, plot, L));
      break;
    }
    case 'TimeBreakdown2': {
      // A13 plate fit (successor-scoped): extent = both rows'
      // rects + zero markers + every label + legend chips.
      const marks = (shot.props.chart.segments ?? []).length;
      const { plot, win, geometry } = buildFittedChart(shot, ctx, elements, credit, allFrames,
        { chartProp: 'chart' }, buildTimeBreakdown2,
        (g) => unionExtent([
          ...g.rows.flatMap((r) => [...r.rects, ...(r.markers ?? [])]),
          ...g.labels,
          ...g.legendRows.map((r) => ({ x: r.x, y: round2(r.y - r.chip / 2), w: r.chip, h: r.chip })),
        ]), marks, 'TimeBreakdown2');
      pushChart(shot, ctx, elements, 'TimeBreakdown2', plot, win, geometry);
      break;
    }
    case 'UnitGrid': {
      const { plot, win } = chartScaffold(shot, ctx, elements, credit, allFrames, { chartProp: 'chart', caption: true });
      pushChart(shot, ctx, elements, 'UnitGrid', plot, win, buildUnitGrid(shot, ctx, plot, L));
      break;
    }
    case 'UnitGrid2': {
      // A13 plate fit (successor-scoped): extent = the grid +
      // the count readout; marks = grid + readout (sparse by
      // count, so the fit applies without the occupancy
      // refusal — A13's sparse exemption).
      const { plot, win, geometry } = buildFittedChart(shot, ctx, elements, credit, allFrames,
        { chartProp: 'chart', caption: true }, buildUnitGrid2,
        (g) => unionExtent([...g.cells, ...g.labels]), 2, 'UnitGrid2');
      pushChart(shot, ctx, elements, 'UnitGrid2', plot, win, geometry);
      break;
    }
    case 'TimelineChart': {
      const { plot, win } = chartScaffold(shot, ctx, elements, credit, allFrames, { chartProp: 'chart' });
      pushChart(shot, ctx, elements, 'TimelineChart', plot, win, buildTimeline(shot, ctx, plot, L));
      break;
    }
    case 'TimelineChart2': {
      // A13 plate fit (successor-scoped): the payload extent is
      // the bars, milestone diamonds and every label the builder
      // placed; marks = events + milestones.
      const c = shot.props.chart ?? {};
      const marks = (c.events?.length ?? 0) + (c.milestones?.length ?? 0);
      const { plot, win, geometry } = buildFittedChart(shot, ctx, elements, credit, allFrames,
        { chartProp: 'chart' }, buildTimeline2,
        (g) => unionExtent([
          ...g.bars,
          ...g.milestones.map((m) => ({ x: m.x - 10, y: m.y - 10, w: 20, h: 20 })),
          ...g.labels,
        ]), marks, 'TimelineChart2');
      pushChart(shot, ctx, elements, 'TimelineChart2', plot, win, geometry);
      break;
    }
    case 'DossierCastGrid':
    case 'PrimaryArtifactCard':
    case 'FlowNetworkDiagram':
    case 'MapLocationZoom':
    case 'CodeSpecTerminal': {
      layoutStoryShot(shot, ctx, elements, L, credit);
      break;
    }
    default:
      throw new LimitError(`${shot.shot_id}: unhandled template ${shot.template}`);
  }
  if (hasEventProps(shot)) layoutEventLayer(shot, ctx, elements);
  else if (shot.props.faces) {
    // Face clearance is not an event-layer extra (E21 round
    // 2): a plain QuoteCard/PhotoCard/NumberCard carrying
    // props.faces (eye/mouth zones from the pool record)
    // must refuse a plate over those zones at layout time,
    // exactly as a diagram shot does. Before this, only
    // event-prop shots ever ran faceZones, so the Nixon
    // quote plate over the mouth laid out clean.
    assertEventClearance(shot.shot_id, elements, ctx.safe,
      faceZones(shot, ctx, elements));
  }
  const { registration, registration_residuals } = registrationFor(shot, elements);
  // v2.11 Batch 7 (H-2/H-5): the registration is asserted
  // complete and clear on EVERY build, under the default
  // configuration — a drawable without registration, or
  // two foreground drawables painted over each other with
  // no legal role relation, fail the build here.
  assertRegistrationComplete(shot.shot_id, elements, registration, registration_residuals);
  assertRegistrationClearance(shot.shot_id, registration);
  assertPaintedText(shot.shot_id, elements, ctx);
  return { shot_id: shot.shot_id, template: shot.template, elements, registration, registration_residuals };
}

// Shotlist-driven transitions (motion prototype): shot.transition_in
// {kind, dur_s, dir?} runs over the first dur_s of the incoming shot while
// the outgoing shot holds underneath. Refused: an unknown kind, a window
// outside [0.2, 1.2] s or longer than either shot, and — the cross-fade
// collision class (E6 B2_C9) — any incoming text/plate/event element that
// starts inside the window, or any outgoing one still visible after the
// outgoing shot's own end (it never is: frames end at `out` <= duration).
export function validateTransitions(shots, env) {
  for (let i = 0; i < shots.length; i++) {
    const tr = shots[i].transition_in;
    if (tr === undefined || tr === null) continue;
    const sid = shots[i].shot_id;
    if (i === 0) throw new LimitError(`${sid}: transition_in on the first shot of a sequence has nothing to transition from`);
    if (!['dissolve', 'push', 'wipe'].includes(tr.kind)) throw new LimitError(`${sid}: transition_in.kind must be dissolve | push | wipe`);
    if (!(tr.dur_s >= 0.2 && tr.dur_s <= 1.2)) throw new LimitError(`${sid}: transition_in.dur_s ${tr.dur_s} outside [0.2, 1.2]`);
    if (tr.dir !== undefined && tr.dir !== 'left' && tr.dir !== 'right') throw new LimitError(`${sid}: transition_in.dir must be left | right`);
    if (tr.dur_s > shots[i].duration_s / 2 || tr.dur_s > shots[i - 1].duration_s / 2) throw new LimitError(`${sid}: transition longer than half a shot`);
    const win = Math.round(tr.dur_s * env.fps);
    const inc = layoutShot(shots[i], env).elements;
    for (const e of inc) {
      if (['text', 'plate', 'diagram-node', 'diagram-edge', 'compare-bar', 'story'].includes(e.kind) && e.frames.from < win) {
        throw new LimitError(`${sid}: TRANSITION-OVERLAP ${e.kind}${e.role ? '/' + e.role : ''} (${e.id}) appears at frame ${e.frames.from}, inside the ${tr.kind} window (${win} frames) — text would cross-fade over the outgoing shot; reveal it after the transition`);
      }
    }
  }
  return true;
}

export function layoutShotList(shotlist, env) {
  return shotlist.shots.map((shot) => layoutShot(shot, env));
}
