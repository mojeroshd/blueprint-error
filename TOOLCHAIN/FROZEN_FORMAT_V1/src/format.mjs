// FROZEN FORMAT — the ONE authoritative number formatter
// (post-E8 fix build, 2026-11-24; shora synthesis decision 4,
// Duck's method: "the rendered string must be the measured
// string"). Before this module, the count formatter lived in
// layout.mjs and templates.tsx imported it from there, while
// chart valueText strings were declared freehand and measured
// as declared — three places where a drawn string could differ
// from the string any layer had checked. Now:
//
//   * the NumberCard renderer (templates.tsx) and the layout /
//     measurement engine (layout.mjs) BOTH import the count
//     formatter from HERE — the drawn string and the measured
//     string come from the same function, by construction;
//   * a chart's declared valueText is accepted only when this
//     module can REPRODUCE it from the declared numeric value
//     (value↔valueText binding, R5-#18): the text's own prefix,
//     suffix, decimals and power-of-1000 scale are taken from
//     the declaration, and the numeric core must be exactly
//     what formatCountValue prints for the value at that scale;
//   * the NumberCard worst-case fit check (layout.mjs) renders
//     its candidate strings through these same functions.

/* Count decimals are the decimals DECLARED in props.value.text,
 * and the held final string must reproduce the declared text
 * exactly (library v2.3, 2026-11-24: on v2.2 the renderer
 * formatted a count with Math.round + toLocaleString, so a card
 * declaring "$64.5M" HELD "$65M" — E8_09). */
export function countDecimals(numericText) {
  const d = /\.(\d+)/.exec(numericText);
  return d ? d[1].length : 0;
}

export function formatCountValue(value, decimals) {
  return value.toLocaleString('en-US', {
    minimumFractionDigits: decimals, maximumFractionDigits: decimals,
  });
}

export function formatDeclaredCount(prefix, value, suffix, numericText) {
  // Sign coherence (round-3 P12): a negative value carries
  // its sign ONCE, ahead of the prefix's currency mark —
  // the old construction (prefix + signed value) printed
  // "-$-50" for a "-$50" card and made every anchored
  // count with a negative final value undeclarable (the
  // layout's last-anchor check could never reproduce the
  // declared text). The sign of a negative value is
  // carried by the string's head, per the binding rule
  // below (prefix OR core, never both); a non-negative
  // value renders exactly as before, so every existing
  // count's strings are unchanged.
  const decimals = countDecimals(numericText);
  if (!(value < 0)) {
    return `${prefix}${formatCountValue(value, decimals)}${suffix}`;
  }
  const barePrefix = prefix.replace(/-/g, '');
  return `-${barePrefix}${formatCountValue(Math.abs(value), decimals)}${suffix}`;
}

// Split a declared display string into prefix / numeric core /
// suffix — the one parse every consumer shares (the NumberCard
// layout checks, the renderer and the valueText binding all use
// the shape the v2.3 code already used: leading non-digits, a
// grouped number with optional decimals, the rest). Returns
// null when the string carries no number at all.
export function parseDeclaredText(text) {
  const m = /^(\D*)([-\d,]+(?:\.\d+)?)(.*)$/.exec(String(text ?? ''));
  if (!m) return null;
  return { prefix: m[1], numericText: m[2], suffix: m[3] };
}

/* ---- value ↔ valueText binding (R5-#18) ----
 * A chart datum declares a numeric `value` (which drives the
 * geometry) and a `valueText` (which is drawn). The binding:
 * the numeric core of valueText must be reproducible from
 * `value` by formatCountValue, at the decimals the text itself
 * declares, allowing the text to express the value at a
 * power-of-1000 scale (706 drawn as "$706,000"; 2.7 drawn as
 * "$2.7M" is scale 1 — the suffix is a unit label, not a
 * scale). The sign of a negative value must be carried by the
 * text's prefix or core ("-$38k" for -38); a positive value's
 * text may still carry a semantic sign in its prefix (E8_36:
 * value 30 drawn "-30%" — the value is the magnitude, the
 * decline sign is the prefix's meaning), because the prefix is
 * reproduced verbatim, never reinterpreted. Returns true when
 * the declared text is exactly the string this formatter
 * renders for the value under the text's own scale/decimals. */
const VALUE_TEXT_SCALES = [0, 3, 6, 9, 12, -3, -6, -9, -12];

export function valueTextConsistent(value, valueText) {
  if (!(typeof value === 'number' && Number.isFinite(value))) return false;
  const p = parseDeclaredText(valueText);
  if (!p) return false;
  const decimals = countDecimals(p.numericText);
  if (value < 0 && !p.prefix.includes('-') && !p.numericText.startsWith('-')) {
    return false;
  }
  return VALUE_TEXT_SCALES.some(
    (e) => formatCountValue(Math.abs(value) * 10 ** e, decimals) === p.numericText,
  );
}

/* ---- worst-case count strings (R8-F4) ----
 * The renderer's count interpolation, replicated exactly so
 * layout can enumerate every string a count can ever draw.
 * The renderer (templates.tsx NumberCard) draws only at frame
 * instants, so sampling every frame of the count window with
 * these functions enumerates the COMPLETE set of drawn
 * strings — the widest of them is the worst case, not a
 * sample of it. */

// Anchored count value at time t (owner 2026-12-15: numbers
// ANIMATE — a held 0 jumping to the final reads as broken).
// The counter counts smoothly (smoothstep) between the real
// anchored values, landing exactly on each anchor at its
// narration beat and holding the final value after. The
// first anchor is the animation origin, never a held figure:
// at t just past it the value is already moving.
export function anchoredCountValue(anchors, t) {
  const A = anchors;
  if (t <= A[0].at) return A[0].value;
  for (let i = 1; i < A.length; i++) {
    if (t < A[i].at) {
      const span = A[i].at - A[i - 1].at;
      const x = span > 0 ? (t - A[i - 1].at) / span : 1;
      const e = x * x * (3 - 2 * x);
      return A[i - 1].value + (A[i].value - A[i - 1].value) * e;
    }
  }
  return A[A.length - 1].value;
}

// CSS cubic-bezier easing evaluation (the free count's easeOut
// is Easing.bezier(0.22, 0.61, 0.36, 1) in templates.tsx):
// given x (the time fraction), solve the bezier's x(t) = x by
// bisection and return y(t). The curve is monotonic in x for
// these control points, so the solve is exact to bisection
// tolerance.
export function cubicBezierEase(x, x1, y1, x2, y2) {
  if (x <= 0) return 0;
  if (x >= 1) return 1;
  const bx = (t) => 3 * (1 - t) * (1 - t) * t * x1 + 3 * (1 - t) * t * t * x2 + t * t * t;
  const by = (t) => 3 * (1 - t) * (1 - t) * t * y1 + 3 * (1 - t) * t * t * y2 + t * t * t;
  let lo = 0;
  let hi = 1;
  for (let i = 0; i < 40; i++) {
    const mid = (lo + hi) / 2;
    if (bx(mid) < x) lo = mid; else hi = mid;
  }
  return by((lo + hi) / 2);
}

export const FREE_COUNT_EASE = [0.22, 0.61, 0.36, 1];

// AXIS TICK FORMATTER (owner order 2026-12-31, e10 delta fix 1):
// the ONE y-axis tick formatter, broadcast style — the currency
// mark leads, the number follows, the scale letter and the percent
// sign trail: $2B, $1.5B, 200%, 150%, -$2B. Never "$B2" or "%200"
// (the old AnimatedLineChart tickText pasted the whole unit string
// ahead of the number). A unit is parsed into a currency prefix
// ($ £ € ¥), a scale letter (K M B T) and a trailing suffix (%,
// x, or a word such as FT, set after a thin space).
const AXIS_CURRENCY = new Set(['$', '£', '€', '¥']);
const AXIS_SCALE = new Set(['K', 'M', 'B', 'T']);

export function parseAxisUnit(unit) {
  let u = String(unit ?? '').trim();
  let currency = '';
  let scale = '';
  let suffix = '';
  if (u && AXIS_CURRENCY.has(u[0])) { currency = u[0]; u = u.slice(1).trim(); }
  if (u && AXIS_SCALE.has(u[0].toUpperCase()) && (u.length === 1 || !/[A-Za-z]/.test(u[1]))) {
    scale = u[0].toUpperCase(); u = u.slice(1).trim();
  }
  if (u) suffix = u;
  return { currency, scale, suffix };
}

export function formatAxisNumber(v) {
  const a = Math.abs(v);
  if (Number.isInteger(a)) return a >= 1000 ? a.toLocaleString('en-US') : String(a);
  return String(Math.round(a * 100) / 100);
}

export function formatAxisTick(v, unit) {
  const { currency, scale, suffix } = parseAxisUnit(unit);
  const sign = v < 0 ? '-' : '';
  const core = formatAxisNumber(v);
  let tail = scale;
  if (suffix) tail += (suffix === '%' || suffix.toLowerCase() === 'x') ? suffix : ` ${suffix}`;
  return `${sign}${currency}${core}${tail}`;
}
