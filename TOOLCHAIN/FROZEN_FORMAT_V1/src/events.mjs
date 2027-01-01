// FROZEN FORMAT — scene-as-event helpers (motion prototype, b53606a1+).
//
// Pure, deterministic helpers shared by layout.mjs (geometry, validation,
// the no-overlap rule) and templates.tsx (paint). Nothing here runs unless
// a shot carries one of the event props below; a shot without them takes
// none of these code paths, so every pre-existing shot lays out and paints
// exactly as before (backward compatible by construction).
//
// Event props (all optional, all shot-local seconds):
//   props.words        [{text, at}] narration word timestamps for the shot
//                      (the same shape statement.words already uses; derived
//                      from narration-alignment / asr-words by
//                      tools/beats_from_alignment.py). Any `at` below may be a
//                      number OR {word: i} — "on the i-th spoken word".
//   props.icons        DELETED (owner 2026-12-14): floating
//                      icons are decoration, not motion;
//                      layout.mjs rejects the prop. ICONS
//                      below remains only for icons inside
//                      diagram nodes.
//   props.diagram      {nodes:[{text}], at, steps:[at...], out?}   (DocPage legacy)
//                      {layout:'loop'|'chain'|'web', title?,
//                       nodes:[{text, sub?, icon?, value?, valueText?,
//                       claim?}], edges:[{from,to,at?,fray?}],
//                       steps:[at...], out?}  (hero diagram on
//                       PhotoFull/PhotoCard/KineticStatement/QuoteCard;
//                       value nodes are claim-bound only)
//   props.diagram      {nodes:[{text}], at, steps:[at...], out?}   (DocPage)
//   props.compare      {items:[{label, value, text, at}], delta?:{text, at},
//                       mode?:'bars'|'areas', out?}               (NumberCard)
//   props.parallax     {layers:[{file, depth}], move?, amount?}
//   props.camera_path  {keys:[{at, scale, x, y, blur?}]}
//   props.faces        [{x0, y0, x1, y1}] raw-asset face boxes (pool record)
//   shot.transition_in {kind:'dissolve'|'push'|'wipe', dur_s, dir?}
import { springProgress } from './camera.mjs';

export const EVENT_PROP_KEYS = ['diagram', 'compare', 'parallax', 'camera_path', 'faces'];

export function hasEventProps(shot) {
  const p = shot && shot.props;
  if (!p) return false;
  return EVENT_PROP_KEYS.some((k) => p[k] !== undefined && p[k] !== null);
}

// ---------------------------------------------------------------- beats
export function resolveBeat(shot, at, label, Err) {
  let t = at;
  if (at && typeof at === 'object' && Number.isInteger(at.word)) {
    const words = shot.props.words ?? shot.props.statement?.words;
    if (!Array.isArray(words) || !words[at.word]) {
      throw new Err(`${shot.shot_id}: ${label} names word ${at.word} but the shot carries no props.words entry for it`);
    }
    t = words[at.word].at;
  }
  if (!(typeof t === 'number' && Number.isFinite(t) && t >= 0 && t <= shot.duration_s + 1e-6)) {
    throw new Err(`${shot.shot_id}: ${label} beat ${JSON.stringify(at)} is not a time inside the shot [0, ${shot.duration_s}]`);
  }
  return t;
}

// ---------------------------------------------------------------- icons
// Licence-clean: drawn for this library (no third-party glyphs). Each icon
// is a set of stroke paths in a 100x100 box; paint uses pathLength=1 so the
// stroke-dashoffset draw-on needs no measured path length.
export const ICONS = {
  dollar: [
    'M50 8 L50 92',
    'M70 26 C66 18 58 15 50 15 C38 15 30 21 30 30 C30 40 39 44 50 47 C62 50 71 55 71 66 C71 76 62 83 50 83 C40 83 32 79 28 70',
  ],
  bank: [
    'M10 34 L50 12 L90 34 Z',
    'M14 38 L86 38',
    'M22 44 L22 76', 'M38 44 L38 76', 'M62 44 L62 76', 'M78 44 L78 76',
    'M12 82 L88 82', 'M8 90 L92 90',
  ],
  barrel: [
    'M28 12 C22 30 22 70 28 88 L72 88 C78 70 78 30 72 12 Z',
    'M24 30 L76 30', 'M23 50 L77 50', 'M24 70 L76 70',
    'M44 50 C44 44 50 38 50 38 C50 38 56 44 56 50 C56 54 53 57 50 57 C47 57 44 54 44 50 Z',
  ],
  chartUp: [
    'M12 12 L12 88 L90 88',
    'M20 74 L40 54 L54 64 L84 28',
    'M70 28 L84 28 L84 42',
  ],
  chartDown: [
    'M12 12 L12 88 L90 88',
    'M20 28 L40 48 L54 38 L84 74',
    'M70 74 L84 74 L84 60',
  ],
  gavel: [
    'M30 22 L54 46', 'M44 12 L64 32', 'M24 28 L44 48',
    'M34 18 L58 42 L48 52 L24 28 Z',
    'M52 44 L84 76',
    'M14 88 L54 88', 'M20 80 L48 80',
  ],
  factory: [
    'M10 88 L10 46 L32 58 L32 46 L54 58 L54 46 L76 58 L76 20 L88 20 L88 88 Z',
    'M20 70 L28 70', 'M40 70 L48 70', 'M60 70 L68 70',
    'M80 14 C80 8 86 6 90 4',
  ],
};
// Status marks (broadcast standard, owner 2026-12-31): the polarity
// glyphs a diagram node's `status` draws. `check` marks a positive or
// verified item; `cross` and `stamp` mark a violation, omission,
// disqualification or missing document. layout.mjs binds each mark to
// its polarity and the painter inks it in the status colour.
ICONS.check = ['M18 54 L40 76 L84 26'];
ICONS.cross = ['M22 22 L78 78', 'M78 22 L22 78'];
ICONS.stamp = [
  'M10 30 L90 30 L90 70 L10 70 Z',
  'M16 36 L84 36 L84 64 L16 64 Z',
  'M24 50 L76 50',
];
export const STATUS_MARKS = { positive: ['check'], negative: ['cross', 'stamp'] };
export const ICON_NAMES = Object.keys(ICONS);

// ------------------------------------------------------- camera path
// A shared keyframed camera: push (scale), pan (x/y, % of frame), rack
// (background blur px at 1080). Between keys the move follows the library's
// baked critically-damped spring step response (camera.mjs), so every move
// eases in and settles exactly like the existing camera.
export function cameraPathAt(keys, t) {
  if (!keys || keys.length === 0) return { scale: 1, x: 0, y: 0, blur: 0 };
  if (t <= keys[0].at) return pickKey(keys[0]);
  for (let i = 1; i < keys.length; i++) {
    const a = keys[i - 1];
    const b = keys[i];
    if (t <= b.at) {
      const span = b.at - a.at;
      const p = span <= 0 ? 1 : springProgress((t - a.at) / span);
      return {
        scale: a.scale + (b.scale - a.scale) * p,
        x: (a.x ?? 0) + ((b.x ?? 0) - (a.x ?? 0)) * p,
        y: (a.y ?? 0) + ((b.y ?? 0) - (a.y ?? 0)) * p,
        blur: (a.blur ?? 0) + ((b.blur ?? 0) - (a.blur ?? 0)) * p,
      };
    }
  }
  return pickKey(keys[keys.length - 1]);
}
function pickKey(k) {
  return { scale: k.scale, x: k.x ?? 0, y: k.y ?? 0, blur: k.blur ?? 0 };
}

// ------------------------------------------------------------ parallax
// Differential layer motion: a layer at depth d moves (1 + gain*d) times
// the base camera's displacement from rest. depth 0 = far background,
// 1 = subject, 2 = near foreground.
export const PARALLAX_GAIN = 0.6;
export function parallaxLayer(cam, depth) {
  const g = 1 + PARALLAX_GAIN * depth;
  return { scale: 1 + (cam.scale - 1) * g, x: cam.x * g, y: cam.y * g };
}
export function parallaxKeys(move, duration, amount = 1) {
  const a = Math.max(0.25, Math.min(1.5, amount));
  switch (move ?? 'push') {
    case 'push': return [{ at: 0, scale: 1.02, x: 0, y: 0 }, { at: duration, scale: 1.02 + 0.10 * a, x: 0, y: 0 }];
    case 'pull': return [{ at: 0, scale: 1.02 + 0.10 * a, x: 0, y: 0 }, { at: duration, scale: 1.02, x: 0, y: 0 }];
    case 'pan-left': return [{ at: 0, scale: 1.08, x: 2.4 * a, y: 0 }, { at: duration, scale: 1.08, x: -2.4 * a, y: 0 }];
    case 'pan-right': return [{ at: 0, scale: 1.08, x: -2.4 * a, y: 0 }, { at: duration, scale: 1.08, x: 2.4 * a, y: 0 }];
    default: return null;
  }
}

// ---------------------------------------------------------- transitions
export const TRANSITION_KINDS = ['dissolve', 'push', 'wipe'];
// u in [0,1] across the transition window; returns CSS for the incoming
// (in) and outgoing (out) shot layers.
export function transitionStyles(kind, u, dir, W) {
  const e = springProgress(u);
  const sgn = dir === 'right' ? -1 : 1; // 'left' (default): new shot enters from the right
  switch (kind) {
    case 'dissolve':
      return { in: { opacity: e }, out: {} };
    case 'push':
      return {
        in: { transform: `translate(${sgn * (1 - e) * W}px, 0px)` },
        out: { transform: `translate(${-sgn * e * W}px, 0px)` },
      };
    case 'wipe': {
      const pct = (1 - e) * 100;
      return {
        in: { clipPath: sgn > 0 ? `inset(0 0 0 ${pct}%)` : `inset(0 ${pct}% 0 0)` },
        out: {},
        edge: sgn > 0 ? (pct / 100) * W : (1 - pct / 100) * W,
      };
    }
    default:
      return { in: {}, out: {} };
  }
}

// ------------------------------------------------------------ geometry
export function boxesOverlap(a, b, pad = 0) {
  const dx = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x) + pad;
  const dy = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y) + pad;
  return dx > 0.01 && dy > 0.01 ? { dx, dy } : null;
}
export function insideSafe(b, safe) {
  return b.x >= safe.x - 0.5 && b.y >= safe.y - 0.5
    && b.x + b.w <= safe.x + safe.w + 0.5 && b.y + b.h <= safe.y + safe.h + 0.5;
}
// Cover-fit + focal + uniform scale about the frame centre + translate (in
// % of frame): maps a raw-asset-normalized box to frame pixels. The
// renderer's PhotoBg is object-fit:cover with object-position = focal and
// transform translate(x%, y%) scale(s); this is that chain.
export function mapRawBox(box, iw, ih, W, H, focal, cam) {
  const k = Math.max(W / iw, H / ih);
  const dw = iw * k;
  const dh = ih * k;
  const fx = focal ? focal.x : 0.5;
  const fy = focal ? focal.y : 0.5;
  const ox = (W - dw) * fx;
  const oy = (H - dh) * fy;
  const s = cam ? cam.scale : 1;
  const tx = cam ? (cam.x / 100) * W : 0;
  const ty = cam ? (cam.y / 100) * H : 0;
  const map = (u, v) => [
    W / 2 + (ox + u * dw - W / 2) * s + tx,
    H / 2 + (oy + v * dh - H / 2) * s + ty,
  ];
  const [x0, y0] = map(box.x0, box.y0);
  const [x1, y1] = map(box.x1, box.y1);
  return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
}
export function unionBox(boxes) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const b of boxes) {
    x0 = Math.min(x0, b.x); y0 = Math.min(y0, b.y);
    x1 = Math.max(x1, b.x + b.w); y1 = Math.max(y1, b.y + b.h);
  }
  return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
}

// ------------------------------------------------------- compare delta
// A compare delta is computed, never hand-typed: a stated percent,
// multiplier or absolute difference must match first->last item
// arithmetic, or layout refuses (audit 2026-12-13: live layer
// accepted a fabricated +999% for $2.90 -> $11.65).
export function verifyCompareDelta(shot, compare, Err) {
  if (!compare || !compare.delta || !Array.isArray(compare.items)
      || compare.items.length < 2) return;
  const a = Number(compare.items[0].value);
  const b = Number(compare.items[compare.items.length - 1].value);
  if (!Number.isFinite(a) || !Number.isFinite(b) || a === 0) return;
  const text = String(compare.delta.text || '');
  const pct = text.match(/([+-]?\d+(?:\.\d+)?)\s*%/);
  if (pct) {
    const expected = ((b - a) / Math.abs(a)) * 100;
    if (Math.abs(parseFloat(pct[1]) - expected) > 0.6) {
      throw new Err(`${shot.shot_id}: compare.delta percentage ${pct[1]}% contradicts computed ${expected.toFixed(1)}% (${a} -> ${b})`);
    }
    return;
  }
  const mult = text.match(/(\d+(?:\.\d+)?)\s*x\b/i);
  if (mult) {
    const expected = b / a;
    if (Math.abs(parseFloat(mult[1]) - expected) > Math.max(0.15, expected * 0.05)) {
      throw new Err(`${shot.shot_id}: compare.delta multiplier ${mult[1]}x contradicts computed ${expected.toFixed(2)}x (${a} -> ${b})`);
    }
    return;
  }
  const abs = text.match(/([+-])\s*\$?\s*(\d+(?:\.\d+)?)/);
  if (abs) {
    const stated = (abs[1] === '-' ? -1 : 1) * parseFloat(abs[2]);
    if (Math.abs(stated - (b - a)) > Math.max(0.01, Math.abs(b - a) * 0.01)) {
      throw new Err(`${shot.shot_id}: compare.delta ${abs[0]} contradicts computed ${b - a} (${a} -> ${b})`);
    }
  }
}
