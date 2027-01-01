// STORYTELLING REGISTRY — geometry for the storytelling shot
// templates DossierCastGrid and PrimaryArtifactCard (owner order
// 2027-01-01) and FlowNetworkDiagram, MapLocationZoom and
// CodeSpecTerminal (second owner order 2027-01-01).
//
// One pure, deterministic module computes EVERY box and EVERY wrapped
// line these templates paint: layout.mjs calls it to lay the shot out
// (painted-text law, registration, fit refusal) and the React
// components call the SAME instance (through layout.mjs) and paint
// exactly those boxes. Text is wrapped here with the format's own
// measurer (font-metrics.json: Playfair Display / EB Garamond) and every
// line is painted on its own line box, so the browser never re-wraps.
//
// Typography follows the format's rules: only the theme fonts (FONT_CSS
// Playfair Display / EB Garamond), essential text >= the phone floor
// (limits.json global.essential_text_min_px_at_1080), the attribution
// line >= the credit floor, and every painted box inside the safe area.
// A prop set that cannot meet them throws LimitError (fail closed), the
// same enforcement every other template uses.
//
// No randomness and no clock: the monogram shade is a stable FNV-1a
// hash of the name, and spotlight cues resolve from the frame alone.

/** The frame rate the storytelling templates are authored in. */
export const STORY_FPS = 30;

// ------------------------------------------------------------------
// Pure helpers (exported for the components and the unit tests)
// ------------------------------------------------------------------

/** Normalise artifact text the way it is wrapped and painted: each
 * paragraph (split on newlines) has its whitespace runs collapsed to
 * one space; empty paragraphs (blank lines) are kept. */
export function normalizeArtifactText(text) {
  return String(text ?? '').split(/\r?\n/)
    .map((p) => p.split(/\s+/).filter(Boolean).join(' '))
    .join('\n');
}

/** [start, end) of the requested occurrence (0-based) of `phrase` in
 * `text`, or null. Exact substring first; when the exact phrase is not
 * there, a case-insensitive match (only when lower-casing keeps the
 * string length, true for Latin text). The highlight always paints the
 * artifact's own characters. */
export function findPhraseRange(text, phrase, occurrence = 0) {
  if (!phrase) return null;
  const occ = Number.isInteger(occurrence) && occurrence >= 0 ? occurrence : 0;
  const search = (hay, needle) => {
    let from = 0;
    let idx = -1;
    for (let k = 0; k <= occ; k++) {
      idx = hay.indexOf(needle, from);
      if (idx < 0) return -1;
      from = idx + needle.length;
    }
    return idx;
  };
  let idx = search(text, phrase);
  if (idx < 0) {
    const lower = text.toLowerCase();
    const plower = phrase.toLowerCase();
    if (lower.length === text.length && plower.length === phrase.length) idx = search(lower, plower);
  }
  return idx < 0 ? null : [idx, idx + phrase.length];
}

/** Deterministic initials: first letter of the first and last word,
 * upper-cased ('?' for an empty name). */
export function initialsOf(name) {
  const parts = String(name ?? '').trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return '?';
  const first = [...parts[0]][0] ?? '';
  const last = parts.length > 1 ? ([...parts[parts.length - 1]][0] ?? '') : '';
  return (first + last).toUpperCase();
}

export function lastNameOf(name) {
  const parts = String(name ?? '').trim().split(/\s+/).filter(Boolean);
  return parts.length ? parts[parts.length - 1] : String(name ?? '');
}

/** FNV-1a 32-bit over UTF-16 code units: a stable string hash. */
export function stableHash(str) {
  let h = 0x811c9dc5;
  const s = String(str ?? '');
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h >>> 0;
}

/** Which of `count` monogram shades a name takes (stable per name). */
export function monogramShadeIndex(name, count) {
  if (!(count > 0)) return 0;
  return stableHash(String(name ?? '').trim().toLowerCase()) % count;
}

/** Spotlight cues sorted by fromFrame (stable for ties), with an index
 * outside the cast mapped to null (nobody spotlit). */
export function normalizeCues(cues, memberCount) {
  return (cues ?? [])
    .map((c, k) => ({ fromFrame: c.fromFrame, index: c.index !== null && c.index !== undefined && c.index < memberCount ? c.index : null, k }))
    .sort((a, b) => a.fromFrame - b.fromFrame || a.k - b.k)
    .map(({ fromFrame, index }) => ({ fromFrame, index }));
}

/** The cue state at `frame`: the spotlit index now, the one before the
 * latest cue, and the frame that cue started. Before the first cue
 * nothing is spotlit (hasCue false). `cues` must be normalised. */
export function resolveCue(frame, cues) {
  let cur = -1;
  for (let i = 0; i < cues.length; i++) {
    if (cues[i].fromFrame <= frame) cur = i;
  }
  if (cur === -1) return { current: null, previous: null, since: 0, hasCue: false };
  return {
    current: cues[cur].index,
    previous: cur > 0 ? cues[cur - 1].index : null,
    since: cues[cur].fromFrame,
    hasCue: true,
  };
}

/** -1 dimmed, 0 neutral, 1 spotlit. */
export function targetEmphasis(active, i) {
  return active === null || active === undefined ? 0 : active === i ? 1 : -1;
}

/** Emphasis of member `i` for a cue state, `t` in [0, 1] being the
 * transition progress since the latest cue (0 = still the previous
 * state, 1 = settled on the current one). */
export function cueEmphasis(state, i, t) {
  const a = targetEmphasis(state.previous, i);
  const b = targetEmphasis(state.current, i);
  const u = Math.min(1, Math.max(0, t));
  return a + (b - a) * u;
}

/** The cues a DossierCastGrid actually plays: the timed `spotlight`
 * list, else a static `activeIndex` as one cue at frame 0, else none. */
export function effectiveCues(props, memberCount) {
  const raw = props.spotlight
    ?? (props.activeIndex !== null && props.activeIndex !== undefined
      ? [{ fromFrame: 0, index: props.activeIndex }] : []);
  return normalizeCues(raw, memberCount);
}

/** Split [0, text.length) line ranges into the highlighted and plain
 * segments of one line: returns [{text, start, end, hl}]. */
export function lineSegments(lineText, lineStart, range) {
  const end = lineStart + lineText.length;
  if (!range || range[1] <= lineStart || range[0] >= end) {
    return [{ text: lineText, start: lineStart, end, hl: false }];
  }
  const a = Math.max(range[0], lineStart);
  const b = Math.min(range[1], end);
  const out = [];
  if (a > lineStart) out.push({ text: lineText.slice(0, a - lineStart), start: lineStart, end: a, hl: false });
  out.push({ text: lineText.slice(a - lineStart, b - lineStart), start: a, end: b, hl: true });
  if (b < end) out.push({ text: lineText.slice(b - lineStart), start: b, end, hl: false });
  return out;
}

// ------------------------------------------------------------------
// Pure helpers of the second storytelling set (owner order 2027-01-01):
// FlowNetworkDiagram, MapLocationZoom, CodeSpecTerminal. No clock, no
// randomness: every value is a function of the props and the frame.
// ------------------------------------------------------------------

/** CSS cubic-bezier(x1, y1, x2, y2) easing as a pure function of x. */
export function cubicBezier(x1, y1, x2, y2) {
  const cx = 3 * x1;
  const bx = 3 * (x2 - x1) - cx;
  const ax = 1 - cx - bx;
  const cy = 3 * y1;
  const by = 3 * (y2 - y1) - cy;
  const ay = 1 - cy - by;
  const sx = (t) => ((ax * t + bx) * t + cx) * t;
  const sy = (t) => ((ay * t + by) * t + cy) * t;
  return (x) => {
    if (!(x > 0)) return 0;
    if (x >= 1) return 1;
    let lo = 0;
    let hi = 1;
    let t = x;
    for (let i = 0; i < 48; i++) {
      const v = sx(t);
      if (Math.abs(v - x) < 1e-9) break;
      if (v < x) lo = t; else hi = t;
      t = (lo + hi) / 2;
    }
    return sy(t);
  };
}

/** The owner files' in-out ease, cubic-bezier(0.65, 0, 0.35, 1). */
export const STORY_EASE = cubicBezier(0.65, 0, 0.35, 1);

/** Point on a quadratic Bezier at t. */
export function qAt(p0, c, p2, t) {
  const u = 1 - t;
  return { x: u * u * p0.x + 2 * u * t * c.x + t * t * p2.x, y: u * u * p0.y + 2 * u * t * c.y + t * t * p2.y };
}

/** Unit tangent of a quadratic Bezier at t. */
export function qTangent(p0, c, p2, t) {
  const x = 2 * (1 - t) * (c.x - p0.x) + 2 * t * (p2.x - c.x);
  const y = 2 * (1 - t) * (c.y - p0.y) + 2 * t * (p2.y - c.y);
  const l = Math.hypot(x, y) || 1;
  return { x: x / l, y: y / l };
}

// --- FlowNetworkDiagram -------------------------------------------

/** Edge start frames and node appear frames (the owner file's timing).
 * `edgeStarts` (optional, one integer frame per edge, strictly
 * increasing — e.g. beat-timed from word-level VO cues by
 * ./schemas/vo-cues.ts) overrides the even startFrame + k * stepFrames
 * cadence; without it the timing is unchanged. */
export function flowTimeline(props) {
  const nodes = props.nodes ?? [];
  const edges = props.edges ?? [];
  const startFrame = props.startFrame ?? 18;
  const stepFrames = props.stepFrames ?? 40;
  const drawFrames = props.drawFrames ?? 26;
  const reveal = props.revealNodes ?? 'progressive';
  const custom = Array.isArray(props.edgeStarts) && props.edgeStarts.length === edges.length && edges.length > 0;
  const edgeStart = edges.map((_, k) => (custom ? props.edgeStarts[k] : startFrame + k * stepFrames));
  const appear = {};
  for (const nd of nodes) appear[nd.id] = reveal === 'all' ? startFrame - 10 : Number.POSITIVE_INFINITY;
  if (reveal !== 'all') {
    edges.forEach((e, k) => {
      if (appear[e.from] !== undefined) appear[e.from] = Math.min(appear[e.from], edgeStart[k] - 12);
      if (appear[e.to] !== undefined) appear[e.to] = Math.min(appear[e.to], e.broken ? edgeStart[k] : edgeStart[k] + drawFrames * 0.75);
    });
    for (const nd of nodes) if (!Number.isFinite(appear[nd.id])) appear[nd.id] = startFrame - 10;
  }
  const end = edges.length ? edgeStart[edges.length - 1] + drawFrames : startFrame;
  return { startFrame, stepFrames, drawFrames, reveal, edgeStart, appear, end };
}

/** The spotlit node id at `frame`: the timed cues when given, else the
 * node the latest drawn edge landed on (the source of a broken edge). */
export function flowActiveNode(props, tl, frame) {
  const edges = props.edges ?? [];
  if (props.spotlight && props.spotlight.length) {
    let id = null;
    [...props.spotlight].sort((a, b) => a.fromFrame - b.fromFrame).forEach((c) => {
      if (c.fromFrame <= frame) id = c.nodeId;
    });
    return id;
  }
  let id = edges.length ? edges[0].from : null;
  edges.forEach((e, k) => {
    if (frame >= tl.edgeStart[k] + tl.drawFrames * 0.75) id = e.broken ? e.from : e.to;
  });
  return id;
}

// --- MapLocationZoom ----------------------------------------------

/** Web Mercator into a 1000x1000 world square (lat clamped to +-84). */
export function mercator(lon, lat) {
  const la = Math.max(-84, Math.min(84, lat));
  return {
    x: ((lon + 180) / 360) * 1000,
    y: ((1 - Math.log(Math.tan(Math.PI / 4 + (la * Math.PI) / 360)) / Math.PI) / 2) * 1000,
  };
}

/** Inverse of mercator's y. */
export function unprojectLat(y) {
  return ((2 * Math.atan(Math.exp(Math.PI * (1 - (2 * y) / 1000))) - Math.PI / 2) * 180) / Math.PI;
}

/** `25.04°N 77.35°W` — the card's coordinate line. */
export function formatLatLon(lat, lon) {
  return `${Math.abs(lat).toFixed(2)}°${lat >= 0 ? 'N' : 'S'} ${Math.abs(lon).toFixed(2)}°${lon >= 0 ? 'E' : 'W'}`;
}

/** Travel / arrive / hold frames per stop. `arriveFrames` (optional,
 * one integer frame per stop, strictly increasing — e.g. beat-timed from
 * word-level VO cues by ./schemas/vo-cues.ts) pins the frame the camera
 * lands on each stop: its flight starts travelFrames earlier and the
 * previous stop holds until that flight starts (the last stop keeps its
 * own hold). Without it the timing is unchanged. Each seg carries its
 * own `travel`. */
export function mapTimeline(props) {
  const stops = props.stops ?? [];
  const intro = props.introFrames ?? 24;
  const travel = props.travelFrames ?? 60;
  const hold = props.holdFrames ?? 75;
  const pinned = Array.isArray(props.arriveFrames) && props.arriveFrames.length === stops.length && stops.length > 0;
  let t = intro;
  const segs = stops.map((s, i) => {
    const travelStart = pinned ? props.arriveFrames[i] - travel : t;
    const arrive = travelStart + travel;
    const holdEnd = pinned && i < stops.length - 1 ? props.arriveFrames[i + 1] - travel : arrive + (s.holdFrames ?? hold);
    t = holdEnd;
    return { travelStart, arrive, holdEnd, travel };
  });
  return { intro, travel, hold, segs, end: t, pinned };
}

/** Why a pinned `arriveFrames` cannot drive this map, or null when it
 * can (or is absent): one integer per stop, the first flight starting at
 * or after frame 0, and every stop held at least `minHold` frames before
 * the next flight starts. */
export function mapArriveFramesError(props, minHold = 18) {
  const a = props.arriveFrames;
  if (a === undefined || a === null) return null;
  const stops = props.stops ?? [];
  const travel = props.travelFrames ?? 60;
  if (!Array.isArray(a) || a.length !== stops.length) return `arriveFrames needs one frame per stop (${stops.length})`;
  for (let i = 0; i < a.length; i++) {
    if (!Number.isInteger(a[i])) return `arriveFrames[${i}] must be an integer frame`;
    if (i === 0 && a[0] - travel < 0) return `arriveFrames[0]=${a[0]} leaves the first ${travel}-frame flight starting before frame 0`;
    if (i > 0 && a[i] - travel - a[i - 1] < minHold) return `arriveFrames[${i}]=${a[i]} leaves stop ${i - 1} held ${a[i] - travel - a[i - 1]} frames (< ${minHold}) before the next ${travel}-frame flight`;
  }
  return null;
}

/** Why a given `edgeStarts` cannot drive this flow, or null when it can
 * (or is absent): one integer frame >= 0 per edge, strictly increasing. */
export function flowEdgeStartsError(props) {
  const a = props.edgeStarts;
  if (a === undefined || a === null) return null;
  const edges = props.edges ?? [];
  if (!Array.isArray(a) || a.length !== edges.length) return `edgeStarts needs one frame per edge (${edges.length})`;
  for (let i = 0; i < a.length; i++) {
    if (!Number.isInteger(a[i]) || a[i] < 0) return `edgeStarts[${i}] must be an integer frame >= 0`;
    if (i > 0 && a[i] <= a[i - 1]) return 'edgeStarts must be strictly increasing';
  }
  return null;
}

const mapBase = (env) => env.width / 1000;

/** The framing before the first flight. */
export function mapOverviewCamera(stops, env) {
  const W = env.width;
  const H = env.height;
  const pts = stops.map((s) => mercator(s.lon, s.lat));
  const xs = pts.map((p) => p.x);
  const ys = pts.map((p) => p.y);
  const c = { x: (Math.min(...xs) + Math.max(...xs)) / 2, y: (Math.min(...ys) + Math.max(...ys)) / 2 };
  const spanX = Math.max(Math.max(...xs) - Math.min(...xs), 1);
  const spanY = Math.max(Math.max(...ys) - Math.min(...ys), 1);
  const fitZ = Math.min((W * 0.55) / (spanX * mapBase(env)), (H * 0.5) / (spanY * mapBase(env)));
  if (stops.length === 1) return { c, zoom: Math.max(1.5, (stops[0].zoom ?? 6) / 30) };
  return { c, zoom: Math.max(1.1, Math.min(fitZ, 12)) };
}

/** Camera between two framings: eased pan, log-zoom with a mid-flight
 * pull-back proportional to the distance flown. */
export function mapFlyCamera(a, b, t, env) {
  const e = STORY_EASE(t);
  const c = { x: a.c.x + (b.c.x - a.c.x) * e, y: a.c.y + (b.c.y - a.c.y) * e };
  const la = Math.log(a.zoom);
  const lb = Math.log(b.zoom);
  const distPx = Math.hypot(b.c.x - a.c.x, b.c.y - a.c.y) * mapBase(env) * Math.min(a.zoom, b.zoom);
  const dip = distPx > 1400 ? Math.min(3.2, Math.log(distPx / 1400)) : 0;
  return { c, zoom: Math.exp(la + (lb - la) * e - dip * Math.sin(Math.PI * e)) };
}

/** Camera at `frame` ({c, zoom, current}); current is the held stop
 * (-1 during the intro and every flight). A held stop sits at the frame
 * centre; the hold drifts the zoom up slowly (at most +14.4 %). */
export function mapCameraAt(props, frame, env) {
  const stops = props.stops ?? [];
  const tl = mapTimeline(props);
  const overview = mapOverviewCamera(stops, env);
  const stopCams = stops.map((s) => ({ c: mercator(s.lon, s.lat), zoom: s.zoom ?? 6 }));
  let cam = overview;
  let current = -1;
  for (let i = 0; i < stops.length; i++) {
    const sg = tl.segs[i];
    if (frame >= sg.travelStart) {
      const from = i === 0 ? overview : stopCams[i - 1];
      cam = mapFlyCamera(from, stopCams[i], Math.min(1, (frame - sg.travelStart) / sg.travel), env);
      current = frame >= sg.arrive ? i : -1;
    }
  }
  if (current >= 0) {
    const held = frame - tl.segs[current].arrive;
    cam = { c: cam.c, zoom: cam.zoom * (1 + Math.min(held, 240) * 0.0006) };
  }
  return { c: cam.c, zoom: cam.zoom, current };
}

/** World point -> screen point under a camera. */
export function mapToScreen(p, cam, env) {
  const k = mapBase(env) * cam.zoom;
  return { x: env.width / 2 + (p.x - cam.c.x) * k, y: env.height / 2 + (p.y - cam.c.y) * k };
}

// --- CodeSpecTerminal ---------------------------------------------

/** The stagger spread cap in frames (motion.ts STAGGER.max): the i-th
 * staggered element starts min(i * step, STORY_STAGGER_MAX) frames late. */
export const STORY_STAGGER_MAX = 24;

/** Minimum hold between beat-pinned map arrivals, and the minimum gap
 * between spotlight cues (18 frames = 0.6 s at 30 fps). */
export const STORY_MIN_HOLD_FRAMES = 18;

/** Stagger offset of the i-th element: min(i * step, STORY_STAGGER_MAX). */
export function storyStagger(i, step) {
  return Math.min(Math.max(0, i) * Math.max(0, step), STORY_STAGGER_MAX);
}

/** The font key of CodeSpecTerminal's code rows and line numbers: the
 * bundled IBM Plex Mono 400 (src/fonts.json face plexmono400). */
export const CODE_FONT = 'plexmono400';

export const CODE_LANGUAGES = ['rust', 'python', 'typescript', 'c', 'json', 'sql', 'yaml', 'spec', 'shell', 'plain'];
const CODE_KEYWORDS = {
  rust: ['fn', 'let', 'mut', 'pub', 'struct', 'enum', 'impl', 'if', 'else', 'match', 'return', 'use', 'mod', 'const', 'static', 'self', 'Self', 'for', 'in', 'while', 'loop', 'as', 'where', 'trait', 'crate'],
  python: ['def', 'class', 'if', 'elif', 'else', 'return', 'import', 'from', 'as', 'for', 'in', 'while', 'with', 'try', 'except', 'raise', 'lambda', 'and', 'or', 'not', 'is', 'pass', 'self'],
  typescript: ['const', 'let', 'var', 'function', 'return', 'if', 'else', 'export', 'import', 'from', 'interface', 'type', 'class', 'new', 'await', 'async', 'for', 'of', 'in', 'extends'],
  c: ['if', 'else', 'return', 'for', 'while', 'do', 'goto', 'int', 'char', 'void', 'static', 'struct', 'unsigned', 'signed', 'long', 'short', 'const', 'sizeof', 'switch', 'case', 'break', 'typedef'],
  json: [],
  sql: ['SELECT', 'FROM', 'WHERE', 'AND', 'OR', 'UPDATE', 'SET', 'INSERT', 'INTO', 'VALUES', 'JOIN', 'ON', 'AS', 'ORDER', 'BY', 'LIMIT', 'GROUP', 'NOT', 'IS', 'CREATE', 'TABLE'],
  yaml: [],
  spec: [],
  shell: ['sudo', 'cd', 'export', 'echo', 'grep', 'cat'],
  plain: [],
};
const CODE_LITERALS = new Set(['true', 'false', 'null', 'None', 'True', 'False', 'NULL', 'undefined', 'nil']);
const CODE_COMMENT = {
  rust: ['//'], typescript: ['//'], c: ['//', '/*'], python: ['#'], yaml: ['#'], shell: ['#'], spec: ['#'], sql: ['--'], json: [], plain: [],
};
const CODE_TOKEN_RE = /("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')|(\b\d[\d_,]*(?:\.\d+)?(?:[eE][+-]?\d+)?\b)|([A-Za-z_][A-Za-z0-9_]*)|(\s+)|([^\sA-Za-z0-9_"'])/g;

/** The owner file's small deterministic tokenizer: [{text, kind}] whose
 * texts concatenate back to `src` exactly. */
export function tokenizeCode(src, lang) {
  if (lang === 'plain' || !src) return src ? [{ text: src, kind: 'plain' }] : [];
  const out = [];
  const cps = CODE_COMMENT[lang] ?? [];
  let body = src;
  let comment = '';
  if (cps.length) {
    let inStr = null;
    for (let i = 0; i < src.length; i++) {
      const ch = src[i];
      if (inStr) {
        if (ch === '\\') i++;
        else if (ch === inStr) inStr = null;
      } else if (ch === '"' || ch === "'") inStr = ch;
      else if (cps.some((cp) => src.startsWith(cp, i))) {
        body = src.slice(0, i);
        comment = src.slice(i);
        break;
      }
    }
  }
  const kw = new Set(CODE_KEYWORDS[lang] ?? []);
  const upper = lang === 'sql';
  const re = new RegExp(CODE_TOKEN_RE.source, 'g');
  let m;
  while ((m = re.exec(body)) !== null) {
    const [t, str, num, ident, ws] = m;
    const rest = body.slice(re.lastIndex);
    if (str) out.push({ text: t, kind: lang === 'json' && /^\s*:/.test(rest) ? 'key' : 'string' });
    else if (num) out.push({ text: t, kind: 'number' });
    else if (ident) {
      if (CODE_LITERALS.has(ident)) out.push({ text: t, kind: 'literal' });
      else if (kw.has(upper ? ident.toUpperCase() : ident)) out.push({ text: t, kind: 'keyword' });
      else if (/^\s*\(/.test(rest)) out.push({ text: t, kind: 'fn' });
      else if (/^\s*(:(?!:)|=(?!=))/.test(rest)) out.push({ text: t, kind: 'key' });
      else out.push({ text: t, kind: 'plain' });
    } else if (ws) out.push({ text: t, kind: 'plain' });
    else out.push({ text: t, kind: 'punct' });
  }
  if (comment) out.push({ text: comment, kind: 'comment' });
  return out;
}

/** One row: the terminal prompt, a `key: value` spec line, or code. */
export function tokenizeCodeLine(line, lang, variant) {
  if (variant === 'terminal' && /^\s*[$>] /.test(line)) {
    const idx = line.search(/[$>] /);
    return [{ text: line.slice(0, idx + 2), kind: 'prompt' }, ...tokenizeCode(line.slice(idx + 2), 'shell')];
  }
  if (lang === 'spec') {
    const m = /^(\s*)([^:#]+?)(\s*:\s*)(.*)$/.exec(line);
    if (m) {
      return [
        ...(m[1] ? [{ text: m[1], kind: 'plain' }] : []),
        { text: m[2], kind: 'specKey' },
        { text: m[3], kind: 'punct' },
        ...tokenizeCode(m[4], 'spec'),
      ];
    }
  }
  return tokenizeCode(line, lang);
}

/** Tokens cut at [start, end) so the match wraps exactly those chars. */
export function splitCodeTokens(toks, start, end) {
  const out = [];
  let pos = 0;
  for (const t of toks) {
    const a = pos;
    const b = pos + t.text.length;
    const cuts = [a, Math.min(Math.max(start, a), b), Math.min(Math.max(end, a), b), b];
    for (let i = 0; i < 3; i++) {
      if (cuts[i + 1] > cuts[i]) out.push({ text: t.text.slice(cuts[i] - a, cuts[i + 1] - a), kind: t.kind, inMatch: i === 1 });
    }
    pos = b;
  }
  return out;
}

/** Rows of an excerpt: CRLF normalised, one trailing newline dropped,
 * tabs = 4 columns; `indent` counts the leading columns, `text` is the
 * rest (painted in the mono CODE_FONT, the indent as a column stop). */
export function codeRows(code) {
  return String(code ?? '').replace(/\r\n/g, '\n').replace(/\n$/, '').split('\n').map((raw) => {
    const expanded = raw.replace(/\t/g, '    ');
    const text = expanded.replace(/^ +/, '');
    return { raw, indent: expanded.length - text.length, text: text.replace(/\s+$/, '') };
  });
}

/** [start, end) of the exact `match` in a row's text, or null (never
 * guessed: no case folding, no fuzzy match). */
export function findCodeMatch(text, match) {
  if (!match) return null;
  const i = String(text).indexOf(match);
  return i < 0 ? null : [i, i + match.length];
}

/** Highlight state at `frame` for highlights sorted by fromFrame: the
 * active one (from <= frame < to) and the latest started one. */
export function codeHighlightState(highlights, frame) {
  let active = -1;
  let last = -1;
  highlights.forEach((h, i) => {
    if (h.fromFrame <= frame) {
      last = i;
      if (h.toFrame === undefined || h.toFrame === null || frame < h.toFrame) active = i;
    }
  });
  return { active, last };
}

/** First visible row that centres `row` in a `visible`-row window. */
export function codeScrollFor(row, n, visible) {
  return Math.max(0, Math.min(n - visible, row - Math.floor(visible / 2)));
}

/** Scroll (in rows) at a state, `t` in [0, 1] the spring progress since
 * the latest started highlight. */
export function codeScrollAt(rowsOf, n, visible, state, t) {
  const prev = state.last > 0 ? codeScrollFor(rowsOf[state.last - 1], n, visible) : 0;
  const cur = state.last >= 0 ? codeScrollFor(rowsOf[state.last], n, visible) : 0;
  const u = Math.min(1, Math.max(0, t));
  return prev + (cur - prev) * u;
}

/** Axis-aligned boxes intersect (touching edges do not). */
export function boxesIntersect(a, b, tol = 0) {
  return a.x < b.x + b.w - tol && b.x < a.x + a.w - tol && a.y < b.y + b.h - tol && b.y < a.y + a.h - tol;
}

// ------------------------------------------------------------------
// Geometry (factory: layout.mjs injects its measurer, so this module
// never imports layout.mjs back — the hero-object.mjs pattern)
// ------------------------------------------------------------------

const r2 = (v) => Math.round(v * 100) / 100;

export function createStoryGeometry({ measureText, wrapText, FONT_METRICS, LimitError, G }) {
  const LH = (k) => FONT_METRICS[k].line_height;
  const ITALIC = (k) => /i$/.test(k);

  // Wrap paragraph by paragraph; `offs` is each painted line's
  // character offset into `text` (lines of one paragraph join with one
  // space, paragraphs with '\n' — the normalised text's own shape).
  function wrapParas(text, fontKey, size, maxW, ls) {
    const out = [];
    const offs = [];
    let p = 0;
    for (const para of text.split('\n')) {
      if (!para) { out.push(''); offs.push(p); p += 1; continue; }
      const l = wrapText(para, fontKey, size, maxW, ls);
      if (!l) return null;
      let q = p;
      for (const ln of l) { out.push(ln); offs.push(q); q += ln.length + 1; }
      if (l.join(' ') !== para) throw new LimitError(`story wrap lost characters in ${JSON.stringify(para.slice(0, 32))}`);
      p += para.length + 1;
    }
    out.offs = offs;
    return out;
  }

  // Fit `text` into maxW x maxLines, shrinking from start to min.
  // Returns the painted block (box at 0,0; caller places it).
  function fit(what, text, o) {
    const { font, start, min = start, maxW, maxLines = 1, lsEm = 0, upper = false, lineHeight } = o;
    const t = upper ? text.toUpperCase() : text;
    for (let size = start; size >= min - 1e-9; size -= 1) {
      const ls = lsEm * size;
      const over = (ITALIC(font) ? 0.22 * size : 0) + ls;
      const lines = wrapParas(t, font, size, maxW - over, ls);
      if (lines && lines.length <= maxLines) {
        const lh = lineHeight !== undefined ? lineHeight : size * LH(font);
        const width = Math.max(0, ...lines.map((l) => (l ? measureText(l, font, size, ls) : 0))) + over;
        return { text: t, lines: [...lines], offsets: lines.offs, fontKey: font, size: r2(size), ls: r2(ls), lineHeight: r2(lh), w: r2(width), h: r2(lines.length * lh) };
      }
    }
    throw new LimitError(`${what} does not fit: ${JSON.stringify(String(text).slice(0, 48))} font=${font} maxWidth=${Math.round(maxW)} maxLines=${maxLines} minSize=${Math.round(min)}`);
  }

  const place = (b, x, y, extra = {}) => ({ ...b, x: r2(x), y: r2(y), ...extra });

  function frameOf(env) {
    const W = env.width;
    const H = env.height;
    const s = H / 1080;
    const margin = G.safe_margin_px_at_1080 * s;
    const mx = Math.max(margin, 0.1 * W);
    const my = Math.max(margin, 0.08 * H);
    return { W, H, s, mx, my, x0: mx, x1: W - mx, sw: W - 2 * mx, ess: G.essential_text_min_px_at_1080 * s, cred: G.credit_text_min_px_at_1080 * s };
  }

  // A status / stamp badge: a dot (optional) + one upper-case line.
  function badge(what, label, size, maxW, s, dot = true, maxLines = 2) {
    const b = fit(what, label, { font: 'garamond700', start: size, maxW: maxW - (dot ? 52 : 32) * s, lsEm: 0.08, upper: true, maxLines });
    const padX = 16 * s;
    const padY = 6 * s;
    const dotW = dot ? 10 * s : 0;
    const gap = dot ? 10 * s : 0;
    const w = padX * 2 + dotW + gap + b.w;
    if (w > maxW + 0.5) throw new LimitError(`${what} badge ${JSON.stringify(label)} is wider than its card (${Math.round(w)} > ${Math.round(maxW)}px)`);
    return { w: r2(w), h: r2(b.h + 2 * padY), padX: r2(padX), padY: r2(padY), dot: r2(dotW), gap: r2(gap), text: b };
  }

  // ---------------------------------------------------------------
  // DossierCastGrid
  // ---------------------------------------------------------------
  function dossierGeometry(props, env, L = {}) {
    const F = frameOf(env);
    const { W, H, s, x0, x1, sw, my, ess, cred } = F;
    const members = props.members ?? [];
    const n = members.length;
    const minM = L.min_members ?? 2;
    const maxM = L.max_members ?? 5;
    if (n < minM || n > maxM) throw new LimitError(`DossierCastGrid needs ${minM}..${maxM} members (has ${n})`);
    const layout = props.layout ?? 'grid';
    if (layout !== 'grid' && layout !== 'sequential') throw new LimitError(`DossierCastGrid layout must be grid | sequential`);
    const labels = [];
    const add = (role, b, extra = {}) => { const l = { role, ...b, ...extra }; labels.push(l); return l; };

    // Header: kicker, title, gold rule.
    let y = my;
    let kicker = null;
    if (props.kicker) {
      kicker = add('kicker', place(fit('kicker', props.kicker, { font: 'garamond700', start: ess, maxW: sw, lsEm: 0.14, upper: true }), x0, y));
      y += kicker.h + 10 * s;
    }
    const title = add('title', place(fit('title', props.title, { font: 'playfair700', start: 60 * s, min: 44 * s, maxW: sw }), x0, y));
    y += title.h + 14 * s;
    const rule = { x: r2(x0), y: r2(y), w: r2(sw), h: r2(2 * s) };
    const stageTop = y + 2 * s + 40 * s;
    let source = null;
    let stageBottom = H - my;
    if (props.source) {
      const b = fit('source', props.source, { font: 'garamond400', start: cred, maxW: sw });
      source = add('attribution', place(b, x0, H - my - b.h), { attribution: true });
      stageBottom = source.y - 32 * s;
    }
    const avail = stageBottom - stageTop;

    const monogram = (box, name) => {
      const d = Math.min(box.w, box.h) * 0.62;
      const size = Math.max(ess, Math.round(d * 0.4));
      const text = initialsOf(name);
      const tw = measureText(text, 'playfair700', size, 0.04 * size);
      if (tw > d * 0.9) throw new LimitError(`DossierCastGrid monogram ${JSON.stringify(text)} does not fit its ${Math.round(d)}px disc`);
      const lh = size * LH('playfair700');
      const cx = box.x + box.w / 2;
      const cy = box.y + box.h / 2;
      return {
        cx: r2(cx), cy: r2(cy), d: r2(d), shade: monogramShadeIndex(name, 4),
        label: { role: 'monogram', text, lines: [text], fontKey: 'playfair700', size: r2(size), ls: r2(0.04 * size), lineHeight: r2(lh), x: r2(cx - tw / 2), y: r2(cy - lh / 2), w: r2(tw), h: r2(lh) },
      };
    };

    const out = { kind: 'DossierCastGrid', layout, W, H, s, margins: { x: r2(F.mx), y: r2(my) }, kicker, title, rule, source, labels, stage: { top: r2(stageTop), bottom: r2(stageBottom) } };

    if (layout === 'grid') {
      const gap = (n >= 5 ? 24 : n === 4 ? 36 : 48) * s;
      const cardW = Math.min(440 * s, (sw - gap * (n - 1)) / n);
      const rowW = n * cardW + (n - 1) * gap;
      const rowX = x0 + (sw - rowW) / 2;
      // Text stacks per member (relative to the text top).
      const stacks = members.map((m, i) => {
        const what = `member ${i}`;
        const name = fit(`${what} name`, m.name, { font: 'playfair700', start: 40 * s, min: ess, maxW: cardW, maxLines: 2 });
        const role = m.role ? fit(`${what} role`, m.role, { font: 'garamond400i', start: ess, maxW: cardW, maxLines: 2 }) : null;
        const fact = m.keyFact ? fit(`${what} keyFact`, m.keyFact, { font: 'garamond400', start: ess, maxW: cardW, maxLines: 3 }) : null;
        const st = m.status ? badge(`${what} status`, m.status.label, ess, cardW, s) : null;
        let h = 22 * s;
        const pos = {};
        pos.name = h; h += name.h;
        if (role) { h += 8 * s; pos.role = h; h += role.h; }
        h += 14 * s; pos.rule = h; h += 1 * s;
        if (fact) { h += 14 * s; pos.fact = h; h += fact.h; }
        if (st) { h += 18 * s; pos.badge = h; h += st.h; }
        return { name, role, fact, st, pos, h };
      });
      const textH = Math.max(...stacks.map((t) => t.h));
      const portraitH = Math.min(Math.round(cardW * 1.25), 400 * s, avail - textH);
      const minPortrait = (L.min_portrait_px_at_1080 ?? 150) * s;
      if (portraitH < minPortrait - 1e-6) {
        throw new LimitError(`DossierCastGrid cast does not fit: ${n} cards leave a ${Math.round(portraitH / s)}px portrait (< ${Math.round(minPortrait / s)}px@1080) — shorten the copy or use layout 'sequential'`);
      }
      const blockH = portraitH + textH;
      const top = stageTop + (avail - blockH) / 2;
      const cards = stacks.map((t, i) => {
        const x = rowX + i * (cardW + gap);
        const portrait = { x: r2(x), y: r2(top), w: r2(cardW), h: r2(portraitH) };
        const ty = top + portraitH;
        const idxB = fit(`member ${i} index`, String(i + 1).padStart(2, '0'), { font: 'garamond700', start: ess, maxW: cardW, lsEm: 0.14 });
        const card = {
          x: r2(x), y: r2(top), w: r2(cardW), h: r2(blockH), portrait,
          index: add('index', place(idxB, x + 16 * s, top + 10 * s)),
          name: add('name', place(t.name, x, ty + t.pos.name)),
          role: t.role ? add('role', place(t.role, x, ty + t.pos.role)) : null,
          rule: { x: r2(x), y: r2(ty + t.pos.rule), w: r2(cardW), h: r2(1 * s) },
          fact: t.fact ? add('fact', place(t.fact, x, ty + t.pos.fact)) : null,
          badge: null,
          monogram: monogram(portrait, members[i].name),
        };
        labels.push(card.monogram.label);
        if (t.st) {
          const bx = x;
          const by = ty + t.pos.badge;
          card.badge = { x: r2(bx), y: r2(by), w: t.st.w, h: t.st.h, dot: t.st.dot, padX: t.st.padX, padY: t.st.padY, gap: t.st.gap, tone: members[i].status.tone,
            label: add('status', place(t.st.text, bx + t.st.padX + t.st.dot + t.st.gap, by + t.st.padY)) };
        }
        return card;
      });
      out.grid = { gap: r2(gap), cardW: r2(cardW), portraitH: r2(portraitH), textH: r2(textH), cards };
    } else {
      // Roster row (every last name), then the feature card above it.
      const rb = members.map((m, i) => fit(`member ${i} roster`, lastNameOf(m.name), { font: 'garamond700', start: ess, maxW: sw, lsEm: 0.1, upper: true }));
      const rosterGap = 44 * s;
      const rosterW = rb.reduce((a, b) => a + b.w, 0) + rosterGap * (n - 1);
      if (rosterW > sw + 0.5) throw new LimitError(`DossierCastGrid roster (${Math.round(rosterW)}px) is wider than the safe width — shorten the names or use layout 'grid'`);
      const rosterH = Math.max(...rb.map((b) => b.h)) + 12 * s;
      const rosterY = stageBottom - rosterH;
      let rx = x0;
      const roster = rb.map((b) => { const l = add('roster', place(b, rx, rosterY)); rx += b.w + rosterGap; return l; });
      const featureH = Math.min(560 * s, rosterY - 40 * s - stageTop);
      const pw = Math.round(featureH * 0.8);
      const portrait = { x: r2(x0), y: r2(stageTop), w: r2(pw), h: r2(featureH) };
      const colX = x0 + pw + 72 * s;
      const colW = x1 - colX;
      if (featureH < (L.min_portrait_px_at_1080 ?? 150) * s || colW < 480 * s) {
        throw new LimitError(`DossierCastGrid sequential feature card does not fit the stage (${Math.round(featureH / s)}px tall)`);
      }
      const factW = Math.min(colW, 860 * s);
      const feats = members.map((m, i) => {
        const what = `member ${i}`;
        const idx = fit(`${what} index`, `${String(i + 1).padStart(2, '0')} / ${String(n).padStart(2, '0')}`, { font: 'garamond700', start: ess, maxW: colW, lsEm: 0.14 });
        const name = fit(`${what} name`, m.name, { font: 'playfair700', start: 76 * s, min: 48 * s, maxW: colW, maxLines: 2 });
        const role = m.role ? fit(`${what} role`, m.role, { font: 'garamond400i', start: 40 * s, min: ess, maxW: colW, maxLines: 2 }) : null;
        const fact = m.keyFact ? fit(`${what} keyFact`, m.keyFact, { font: 'garamond400', start: 40 * s, min: ess, maxW: factW, maxLines: 4 }) : null;
        const st = m.status ? badge(`${what} status`, m.status.label, 40 * s, colW, s) : null;
        let h = 0;
        const pos = { index: 0 };
        h += idx.h + 12 * s; pos.name = h; h += name.h;
        if (role) { h += 14 * s; pos.role = h; h += role.h; }
        h += 22 * s; pos.rule = h; h += 1 * s;
        if (fact) { h += 22 * s; pos.fact = h; h += fact.h; }
        if (st) { h += 26 * s; pos.badge = h; h += st.h; }
        if (h > featureH + 0.5) throw new LimitError(`DossierCastGrid ${what} column (${Math.round(h / s)}px@1080) is taller than the feature card (${Math.round(featureH / s)}px) — shorten the copy`);
        const cy = stageTop + (featureH - h) / 2;
        const f = {
          index: add('index', place(idx, colX, cy)),
          name: add('name', place(name, colX, cy + pos.name)),
          role: role ? add('role', place(role, colX, cy + pos.role)) : null,
          rule: { x: r2(colX), y: r2(cy + pos.rule), w: r2(factW), h: r2(1 * s) },
          fact: fact ? add('fact', place(fact, colX, cy + pos.fact)) : null,
          badge: null,
          monogram: monogram(portrait, m.name),
        };
        labels.push(f.monogram.label);
        if (st) {
          const by = cy + pos.badge;
          f.badge = { x: r2(colX), y: r2(by), w: st.w, h: st.h, dot: st.dot, padX: st.padX, padY: st.padY, gap: st.gap, tone: m.status.tone,
            label: add('status', place(st.text, colX + st.padX + st.dot + st.gap, by + st.padY)) };
        }
        return f;
      });
      out.sequential = { portrait, colX: r2(colX), colW: r2(colW), features: feats, roster, rosterY: r2(rosterY), rosterH: r2(rosterH) };
    }
    assertInside('DossierCastGrid', labels, F);
    return out;
  }

  // ---------------------------------------------------------------
  // PrimaryArtifactCard
  // ---------------------------------------------------------------
  function artifactGeometry(props, env, L = {}) {
    const F = frameOf(env);
    const { W, H, s, x0, sw, my, ess, cred } = F;
    const labels = [];
    const add = (role, b, extra = {}) => { const l = { role, ...b, ...extra }; labels.push(l); return l; };
    const variant = props.variant;
    if (!['tweet', 'email', 'headline', 'court_filing'].includes(variant)) throw new LimitError(`PrimaryArtifactCard variant must be tweet | email | headline | court_filing`);
    const text = normalizeArtifactText(props.text);
    if (!text.trim()) throw new LimitError(`PrimaryArtifactCard text is empty`);
    let range = null;
    if (props.highlightPhrase) {
      range = findPhraseRange(text, normalizeArtifactText(props.highlightPhrase), props.highlightOccurrence ?? 0);
      if (!range) throw new LimitError(`PrimaryArtifactCard highlightPhrase ${JSON.stringify(props.highlightPhrase)} (occurrence ${props.highlightOccurrence ?? 0}) is not in the artifact text — a highlight is never guessed`);
    }
    // Attribution band: gold dash + one upper-case line (credit floor).
    const dashW = 28 * s;
    const srcB = fit('source', props.source ?? '', { font: 'garamond700', start: cred, maxW: sw - dashW - 14 * s, lsEm: 0.12, upper: true });
    const source = add('attribution', place(srcB, x0 + dashW + 14 * s, H - my - srcB.h), { attribution: true });
    const dash = { x: r2(x0), y: r2(source.y + source.h / 2 - 1 * s), w: r2(dashW), h: r2(2 * s) };
    const stageTop = my;
    const stageBottom = source.y - 28 * s;
    const stageH = stageBottom - stageTop;

    // Card content is built at (0,0) and shifted into the stage.
    const parts = [];
    const put = (role, b, x, y, extra = {}) => { const l = { role, ...b, x, y, ...extra }; parts.push(l); return l; };
    const rules = [];
    const boxes = {};
    let cardW;
    let cardH;
    if (variant === 'tweet') {
      cardW = 1120 * s;
      const padX = 64 * s;
      const inner = cardW - 2 * padX;
      let y = 56 * s;
      const av = 96 * s;
      const name = fit('authorName', props.authorName ?? 'Unknown', { font: 'garamond700', start: 40 * s, min: ess, maxW: inner - av - 22 * s - (props.verified ? 44 * s : 0) });
      const handle = props.authorHandle ? fit('authorHandle', props.authorHandle, { font: 'garamond400', start: ess, maxW: inner - av - 22 * s }) : null;
      const headH = Math.max(av, name.h + (handle ? 2 * s + handle.h : 0));
      boxes.avatar = { x: padX, y, w: av, h: av };
      const hx = padX + av + 22 * s;
      const hy = y + (headH - (name.h + (handle ? 2 * s + handle.h : 0))) / 2;
      put('author', name, hx, hy);
      if (props.verified) boxes.verified = { x: hx + name.w + 10 * s, y: hy + (name.h - 34 * s) / 2, w: 34 * s, h: 34 * s };
      if (handle) put('handle', handle, hx, hy + name.h + 2 * s);
      const avText = initialsOf(props.authorName ?? 'Unknown');
      const avSize = ess;
      const avW = measureText(avText, 'playfair700', avSize);
      put('avatar-initials', { text: avText, lines: [avText], fontKey: 'playfair700', size: r2(avSize), ls: 0, lineHeight: r2(avSize * LH('playfair700')), w: r2(avW), h: r2(avSize * LH('playfair700')) }, padX + (av - avW) / 2, y + (av - avSize * LH('playfair700')) / 2);
      y += headH + 34 * s;
      const body = fit('text', text, { font: 'garamond400', start: 52 * s, min: 40 * s, maxW: inner, maxLines: L.tweet_max_lines ?? 7 });
      put('body', body, padX, y);
      y += body.h;
      if (props.timestamp) { y += 30 * s; const t = fit('timestamp', props.timestamp, { font: 'garamond400', start: ess, maxW: inner }); put('timestamp', t, padX, y); y += t.h; }
      const mk = props.metrics ? [['replies', 'Replies'], ['reposts', 'Reposts'], ['likes', 'Likes']].filter(([k]) => props.metrics[k]) : [];
      if (mk.length) {
        y += 24 * s;
        rules.push({ x: padX, y, w: inner, h: 1 * s });
        y += 24 * s;
        let mx = padX;
        let mh = 0;
        for (const [k, lab] of mk) {
          const b = fit(`metrics.${k}`, `${props.metrics[k]} ${lab}`, { font: 'garamond400', start: ess, maxW: inner });
          put('metric', b, mx, y, { strong: String(props.metrics[k]).length });
          mx += b.w + 48 * s;
          mh = Math.max(mh, b.h);
        }
        if (mx - 48 * s > padX + inner + 0.5) throw new LimitError(`PrimaryArtifactCard tweet metrics row is wider than the card`);
        y += mh;
      }
      cardH = y + 44 * s;
    } else if (variant === 'email') {
      cardW = 1320 * s;
      const padX = 64 * s;
      const inner = cardW - 2 * padX;
      let y = 44 * s;
      let stamp = null;
      if (props.exhibitLabel) stamp = badge('exhibitLabel', props.exhibitLabel, ess, 420 * s, s, false);
      const head = fit('email header', 'Email message', { font: 'garamond700', start: ess, maxW: inner - (stamp ? stamp.w + 40 * s : 0), lsEm: 0.2, upper: true });
      put('kicker', head, padX, y);
      if (stamp) {
        boxes.stamp = { x: cardW - 48 * s - stamp.w, y: 30 * s, w: stamp.w, h: stamp.h, lines: 1 };
        put('stamp', stamp.text, boxes.stamp.x + stamp.padX, boxes.stamp.y + stamp.padY);
      }
      y += Math.max(head.h, stamp ? stamp.h - (44 - 30) * s : 0) + 14 * s;
      rules.push({ x: padX, y, w: inner, h: 1 * s });
      y += 8 * s;
      const labW = 220 * s;
      for (const [k, lab, big] of [['from', 'From'], ['to', 'To'], ['cc', 'Cc'], ['timestamp', 'Sent'], ['subject', 'Subject', true]]) {
        if (!props[k]) continue;
        y += 10 * s;
        const lb = fit(`${k} label`, lab, { font: 'garamond700', start: ess, maxW: labW, lsEm: 0.12, upper: true });
        const vb = fit(k, props[k], big
          ? { font: 'playfair700', start: 40 * s, min: ess, maxW: inner - labW - 24 * s, maxLines: 2 }
          : { font: 'garamond400', start: ess, maxW: inner - labW - 24 * s, maxLines: 2 });
        put('field-label', lb, padX, y + (big ? (40 * s * LH('playfair700') - lb.h) / 2 : 0));
        put(big ? 'subject' : 'field', vb, padX + labW + 24 * s, y);
        y += Math.max(lb.h, vb.h) + 10 * s;
      }
      y += 8 * s;
      rules.push({ x: padX, y, w: inner, h: 1 * s });
      y += 34 * s;
      const body = fit('text', text, { font: 'garamond400', start: 40 * s, min: ess, maxW: inner, maxLines: L.email_max_lines ?? 9 });
      put('body', body, padX, y);
      y += body.h;
      cardH = y + 56 * s;
    } else if (variant === 'headline') {
      cardW = 1400 * s;
      const padX = 84 * s;
      const inner = cardW - 2 * padX;
      let y = 52 * s;
      const pub = fit('publication', props.publication ?? 'The Publication', { font: 'playfair900', start: 52 * s, min: 40 * s, maxW: inner });
      put('publication', pub, padX + (inner - pub.w) / 2, y, { align: 'center' });
      y += pub.h + 18 * s;
      rules.push({ x: padX, y, w: inner, h: 3 * s });
      y += 3 * s + 4 * s;
      rules.push({ x: padX, y, w: inner, h: 1 * s });
      y += 1 * s + 12 * s;
      const sec = props.section ? fit('section', props.section, { font: 'garamond700', start: ess, maxW: inner / 2 - 20 * s, lsEm: 0.12, upper: true }) : null;
      const ts = props.timestamp ? fit('timestamp', props.timestamp, { font: 'garamond700', start: ess, maxW: inner / 2 - 20 * s, lsEm: 0.12, upper: true }) : null;
      const rowH = Math.max(sec ? sec.h : 0, ts ? ts.h : 0, ess * LH('garamond700'));
      if (sec) put('section', sec, padX, y);
      if (ts) put('timestamp', ts, padX + inner - ts.w, y, { align: 'right' });
      y += rowH + 12 * s;
      rules.push({ x: padX, y, w: inner, h: 1 * s });
      y += 36 * s;
      const body = fit('text', text, { font: 'playfair700', start: 84 * s, min: 52 * s, maxW: inner, maxLines: L.headline_max_lines ?? 3 });
      put('body', body, padX, y);
      y += body.h;
      if (props.dek) { y += 26 * s; const d = fit('dek', props.dek, { font: 'garamond400i', start: 38 * s, min: ess, maxW: inner, maxLines: 3 }); put('dek', d, padX, y); y += d.h; }
      if (props.byline) { y += 28 * s; const b = fit('byline', props.byline, { font: 'garamond700', start: ess, maxW: inner, lsEm: 0.12, upper: true }); put('byline', b, padX, y); y += b.h; }
      cardH = y + 60 * s;
    } else {
      cardW = 1400 * s;
      const marginW = 92 * s;
      const cx = marginW + 44 * s;
      const inner = cardW - cx - 60 * s;
      let y = 44 * s;
      let filed = null;
      if (props.filedDate) {
        const l1 = fit('filed stamp', 'Filed', { font: 'garamond700', start: ess, maxW: 380 * s, lsEm: 0.08, upper: true });
        const l2 = fit('filedDate', props.filedDate, { font: 'garamond700', start: ess, maxW: 380 * s, lsEm: 0.08, upper: true });
        const w = Math.max(l1.w, l2.w) + 32 * s;
        filed = { x: cardW - 44 * s - w, y: 34 * s, w, h: l1.h + l2.h + 16 * s, lines: 2 };
        boxes.filed = filed;
        put('stamp', l1, filed.x + (w - l1.w) / 2, filed.y + 8 * s, { align: 'center' });
        put('stamp', l2, filed.x + (w - l2.w) / 2, filed.y + 8 * s + l1.h, { align: 'center' });
      }
      // The court heading centres in the width left of the FILED stamp.
      const headW = filed ? filed.x - 24 * s - cx : inner;
      const court = fit('court', props.court ?? 'United States District Court', { font: 'garamond700', start: ess, maxW: headW, maxLines: 4, lsEm: 0.03, upper: true });
      put('court', court, cx + (headW - court.w) / 2, y, { align: 'center' });
      y += Math.max(court.h, filed ? filed.y + filed.h - y : 0) + 24 * s;
      const tableTop = y;
      rules.push({ x: cx, y, w: inner, h: 1 * s });
      const leftW = inner * 1.2 / 2.2;
      const rightW = inner - leftW;
      const cap = props.caseCaption ? fit('caseCaption', normalizeArtifactText(props.caseCaption), { font: 'garamond400', start: ess, maxW: leftW - 24 * s, maxLines: 8 }) : null;
      const num = props.caseNumber ? fit('caseNumber', props.caseNumber, { font: 'garamond700', start: ess, maxW: rightW - 28 * s, maxLines: 2 }) : null;
      const doc = props.documentTitle ? fit('documentTitle', props.documentTitle, { font: 'garamond700', start: ess, maxW: rightW - 28 * s, maxLines: 3, lsEm: 0.05, upper: true }) : null;
      const rightH = (num ? num.h : 0) + (num && doc ? 12 * s : 0) + (doc ? doc.h : 0);
      const tableH = Math.max(cap ? cap.h : 0, rightH, ess * LH('garamond400')) + 32 * s;
      if (cap) put('caption', cap, cx, y + 16 * s);
      let ry = y + (tableH - rightH) / 2;
      if (num) { put('case-number', num, cx + leftW + 28 * s, ry); ry += num.h + 12 * s; }
      if (doc) put('document-title', doc, cx + leftW + 28 * s, ry);
      boxes.divider = { x: cx + leftW, y, w: 1 * s, h: tableH };
      y += tableH;
      rules.push({ x: cx, y, w: inner, h: 1 * s });
      boxes.table = { x: cx, y: tableTop, w: inner, h: tableH };
      y += 26 * s;
      const pitch = 52 * s;
      const body = fit('text', text, { font: 'garamond400', start: ess, maxW: inner, maxLines: L.filing_max_lines ?? 7, lineHeight: pitch });
      put('body', body, cx, y);
      body.lines.forEach((_, i) => {
        const t = String(i + 1);
        const tw = measureText(t, 'garamond400', ess);
        put('line-number', { text: t, lines: [t], fontKey: 'garamond400', size: r2(ess), ls: 0, lineHeight: r2(pitch), w: r2(tw), h: r2(pitch) }, marginW - 16 * s - tw, y + i * pitch, { align: 'right' });
      });
      y += body.h;
      if (props.pageLabel) { y += 24 * s; const p = fit('pageLabel', props.pageLabel, { font: 'garamond400', start: ess, maxW: inner }); put('page-label', p, cx + (inner - p.w) / 2, y, { align: 'center' }); y += p.h; }
      if (props.exhibitLabel) {
        const st = badge('exhibitLabel', props.exhibitLabel, ess, 420 * s, s, false);
        y += 24 * s;
        boxes.stamp = { x: cardW - 48 * s - st.w, y, w: st.w, h: st.h, lines: 1 };
        put('stamp', st.text, boxes.stamp.x + st.padX, y + st.padY);
        y += st.h;
      }
      boxes.margin = { x: 0, y: 0, w: marginW, h: 0 };
      cardH = y + 30 * s;
      boxes.margin.h = cardH;
    }

    // The slow 3D drift scales the card up to 1.03 and tilts it: the
    // card at 1.04x must still sit inside the stage.
    if (cardW * 1.04 > sw + 0.5 || cardH * 1.04 > stageH + 0.5) {
      throw new LimitError(`PrimaryArtifactCard ${variant} card (${Math.round(cardW / s)}x${Math.round(cardH / s)}px@1080) does not fit the stage (${Math.round(sw / s)}x${Math.round(stageH / s)}) — shorten the artifact text`);
    }
    const ox = x0 + (sw - cardW) / 2;
    const oy = stageTop + (stageH - cardH) / 2;
    const shift = (b) => ({ ...b, x: r2(b.x + ox), y: r2(b.y + oy), w: r2(b.w), h: r2(b.h) });
    const card = { x: r2(ox), y: r2(oy), w: r2(cardW), h: r2(cardH) };
    const shifted = parts.map((p) => add(p.role, shift(p)));
    const out = {
      kind: 'PrimaryArtifactCard', variant, W, H, s, text, range,
      card, source, dash,
      parts: shifted,
      rules: rules.map(shift),
      boxes: Object.fromEntries(Object.entries(boxes).map(([k, b]) => [k, { ...shift(b), ...(b.lines ? { lines: b.lines } : {}) }])),
      labels,
      stage: { top: r2(stageTop), bottom: r2(stageBottom) },
    };
    assertInside('PrimaryArtifactCard', labels, F);
    return out;
  }

  // ---------------------------------------------------------------
  // Shared: time-windowed overlap refusal. Items {name, box, from, to}
  // that are on screen together must not intersect (a label over a
  // label, a pill over a node, a callout over a caption).
  // ---------------------------------------------------------------
  function assertNoOverlap(tpl, items, s) {
    const tol = 2 * s;
    for (let i = 0; i < items.length; i++) {
      for (let j = i + 1; j < items.length; j++) {
        const a = items[i];
        const b = items[j];
        if (a.group !== undefined && a.group === b.group) continue;
        const af = a.from ?? 0; const at = a.to ?? Infinity;
        const bf = b.from ?? 0; const bt = b.to ?? Infinity;
        if (!(af < bt && bf < at)) continue;
        if (boxesIntersect(a.box, b.box, tol)) {
          const bx = (q) => `[${[q.x, q.y, q.w, q.h].map((v) => Math.round(v / s)).join(',')}]`;
          throw new LimitError(`${tpl} ${a.name} ${bx(a.box)} overlaps ${b.name} ${bx(b.box)} — shorten the copy or re-order the layout (never painted over)`);
        }
      }
    }
  }
  const boxOf = (l) => ({ x: l.x, y: l.y, w: l.w, h: l.h });
  const grow = (b, d) => ({ x: b.x - d, y: b.y - d, w: b.w + 2 * d, h: b.h + 2 * d });

  function headerAndSource(props, F, add, titleMax = 2) {
    const { H, s, x0, sw, my, ess, cred } = F;
    let y = my;
    let kicker = null;
    let title = null;
    if (props.kicker) {
      kicker = add('kicker', place(fit('kicker', props.kicker, { font: 'garamond700', start: ess, maxW: sw, lsEm: 0.14, upper: true }), x0, y), { from: 0 });
      y += kicker.h + 8 * s;
    }
    if (props.title) {
      title = add('title', place(fit('title', props.title, { font: 'playfair700', start: 56 * s, min: 44 * s, maxW: sw, maxLines: titleMax }), x0, y), { from: 0 });
      y += title.h;
    }
    let source = null;
    if (props.source) {
      const b = fit('source', props.source, { font: 'garamond400', start: cred, maxW: sw });
      source = add('attribution', place(b, x0, H - my - b.h), { attribution: true, from: 0 });
    }
    return { kicker, title, source, headBottom: (kicker || title) ? y : null };
  }

  // ---------------------------------------------------------------
  // FlowNetworkDiagram
  // ---------------------------------------------------------------
  function flowGeometry(props, env, L = {}) {
    const F = frameOf(env);
    const { W, H, s, x0, x1, sw, my, ess } = F;
    const labels = [];
    const add = (role, b, extra = {}) => { const l = { role, ...b, ...extra }; labels.push(l); return l; };
    const nodes = props.nodes ?? [];
    const edges = props.edges ?? [];
    const n = nodes.length;
    const minN = L.min_nodes ?? 3;
    const maxN = L.max_nodes ?? 6;
    const maxE = L.max_edges ?? 8;
    if (n < minN || n > maxN) throw new LimitError(`FlowNetworkDiagram needs ${minN}..${maxN} nodes (has ${n})`);
    if (edges.length < 1 || edges.length > maxE) throw new LimitError(`FlowNetworkDiagram needs 1..${maxE} edges (has ${edges.length})`);
    const ids = new Set();
    nodes.forEach((nd, i) => {
      if (!nd || typeof nd.id !== 'string' || !nd.id) throw new LimitError(`FlowNetworkDiagram node ${i} needs an id`);
      if (ids.has(nd.id)) throw new LimitError(`FlowNetworkDiagram node id ${JSON.stringify(nd.id)} is not unique`);
      if (typeof nd.label !== 'string' || !nd.label.trim()) throw new LimitError(`FlowNetworkDiagram node ${nd.id} needs a label`);
      ids.add(nd.id);
    });
    edges.forEach((e, k) => {
      if (!ids.has(e.from) || !ids.has(e.to)) throw new LimitError(`FlowNetworkDiagram edge ${k} ${JSON.stringify(e.from)} -> ${JSON.stringify(e.to)} names a node that does not exist`);
      if (e.from === e.to) throw new LimitError(`FlowNetworkDiagram edge ${k} loops on ${JSON.stringify(e.from)}`);
      if (e.warning && !e.broken) throw new LimitError(`FlowNetworkDiagram edge ${k} carries a warning but is not broken`);
    });
    const layout = props.layout ?? 'auto';
    if (layout !== 'auto' && layout !== 'manual') throw new LimitError('FlowNetworkDiagram layout must be auto | manual');
    const hs = headerAndSource(props, F, add);
    const stageTop = hs.headBottom !== null ? hs.headBottom + 36 * s : my;
    const stageBottom = hs.source ? hs.source.y - 28 * s : H - my;
    const stageH = stageBottom - stageTop;
    const R = 58 * s;
    const lw = layout === 'manual' ? 300 * s : Math.min(320 * s, (sw - 28 * s * (n - 1)) / n);
    const stacks = nodes.map((nd) => {
      const what = `node ${JSON.stringify(nd.id)}`;
      const lab = fit(`${what} label`, nd.label, { font: 'playfair700', start: 40 * s, min: ess, maxW: lw, maxLines: 2 });
      const role = nd.role ? fit(`${what} role`, nd.role, { font: 'garamond400i', start: ess, maxW: lw, maxLines: 2 }) : null;
      return { lab, role };
    });
    const rel = {};
    if (layout === 'manual') {
      for (const nd of nodes) {
        const ok = (v) => typeof v === 'number' && Number.isFinite(v) && v >= 0 && v <= 1;
        if (!ok(nd.x) || !ok(nd.y)) throw new LimitError(`FlowNetworkDiagram manual layout needs x, y in [0, 1] for node ${JSON.stringify(nd.id)}`);
        rel[nd.id] = { x: x0 + nd.x * sw, y: stageTop + nd.y * stageH };
      }
    } else {
      const pad = lw / 2;
      nodes.forEach((nd, i) => {
        rel[nd.id] = { x: x0 + pad + (i * (sw - 2 * pad)) / (n - 1), y: n > 4 ? (i % 2 === 0 ? -72 * s : 72 * s) : 0 };
      });
    }
    const tl = flowTimeline(props);
    const build = (dy) => {
      const pos = {};
      for (const nd of nodes) pos[nd.id] = { x: rel[nd.id].x, y: rel[nd.id].y + dy };
      const circles = nodes.map((nd) => ({ id: nd.id, x: pos[nd.id].x - R, y: pos[nd.id].y - R, w: 2 * R, h: 2 * R }));
      const nodeLabels = nodes.map((nd, i) => {
        const st = stacks[i];
        const p = pos[nd.id];
        const ly = p.y + R + 18 * s;
        return {
          lab: { ...st.lab, x: p.x - st.lab.w / 2, y: ly, align: 'center' },
          role: st.role ? { ...st.role, x: p.x - st.role.w / 2, y: ly + st.lab.h + 6 * s, align: 'center' } : null,
        };
      });
      const eg = edges.map((e, k) => {
        const a = pos[e.from];
        const b = pos[e.to];
        const dx = b.x - a.x;
        const dyy = b.y - a.y;
        const len = Math.hypot(dx, dyy) || 1;
        const ux = dx / len;
        const uy = dyy / len;
        const p0 = { x: a.x + ux * (R + 12 * s), y: a.y + uy * (R + 12 * s) };
        const p2 = { x: b.x - ux * (R + 20 * s), y: b.y - uy * (R + 20 * s) };
        const bend = e.curve ?? (dx < 0 ? -Math.min(1.5, Math.max(0.6, (600 * s) / len)) : 0.12);
        const c = { x: (p0.x + p2.x) / 2 + uy * bend * len * 0.5, y: (p0.y + p2.y) / 2 - ux * bend * len * 0.5 };
        let top = Infinity;
        let bottom = -Infinity;
        for (let i = 0; i <= 32; i++) { const q = qAt(p0, c, p2, i / 32); top = Math.min(top, q.y); bottom = Math.max(bottom, q.y); }
        const out = { k, from: e.from, to: e.to, broken: !!e.broken, tone: e.tone ?? null, p0, c, p2, top, bottom, xmark: null, pill: null, callout: null };
        if (e.broken) {
          const bp = qAt(p0, c, p2, 0.55);
          out.xmark = { cx: bp.x, cy: bp.y, r: 22 * s };
        } else if (e.label || e.value) {
          const mid = qAt(p0, c, p2, 0.5);
          const val = e.value ? fit(`edge ${k} value`, e.value, { font: 'garamond700', start: 40 * s, min: ess, maxW: 440 * s }) : null;
          const lab = e.label ? fit(`edge ${k} label`, e.label, { font: 'garamond400i', start: ess, maxW: 440 * s }) : null;
          const padX = 18 * s;
          const padY = 8 * s;
          const gapI = val && lab ? 2 * s : 0;
          const w = Math.max(val ? val.w : 0, lab ? lab.w : 0) + 2 * padX;
          const h = (val ? val.h : 0) + (lab ? lab.h : 0) + gapI + 2 * padY;
          let bottomY = mid.y - 18 * s;
          for (let it = 0; it <= n; it++) {
            let moved = false;
            for (const cb of circles) {
              if (boxesIntersect({ x: mid.x - w / 2, y: bottomY - h, w, h }, grow(cb, 10 * s))) { bottomY = cb.y - 10 * s; moved = true; }
            }
            if (!moved) break;
          }
          const py = bottomY - h;
          out.pill = {
            x: mid.x - w / 2, y: py, w, h, padX, padY, anchor: mid,
            value: val ? { ...val, x: mid.x - val.w / 2, y: py + padY, align: 'center' } : null,
            label: lab ? { ...lab, x: mid.x - lab.w / 2, y: py + padY + (val ? val.h + gapI : 0), align: 'center' } : null,
          };
        }
        return out;
      });
      return { pos, circles, nodeLabels, eg };
    };
    // Callouts (anchored on the stage floor; x follows the X mark).
    const cw = Math.min(720 * s, sw);
    const cpad = 22 * s;
    const calloutOf = (e, k, bpx) => {
      const head = fit(`edge ${k} warning head`, e.label ?? 'Broken link', { font: 'garamond700', start: ess, maxW: cw - 2 * cpad - 40 * s, lsEm: 0.12, upper: true });
      const body = fit(`edge ${k} warning`, e.warning, { font: 'garamond400', start: ess, maxW: cw - 2 * cpad - 4 * s, maxLines: 4 });
      const h = 2 * cpad + head.h + 8 * s + body.h;
      const x = Math.min(Math.max(bpx - cw / 2, x0), x1 - cw);
      const y = stageBottom - h;
      return { x, y, w: cw, h, pad: cpad, head: { ...head, x: x + cpad + 4 * s + 40 * s, y: y + cpad }, body: { ...body, x: x + cpad + 4 * s, y: y + cpad + head.h + 8 * s } };
    };
    let dy = 0;
    let g = build(0);
    const calloutTop = () => {
      let t = Infinity;
      edges.forEach((e, k) => { if (e.broken && e.warning) t = Math.min(t, calloutOf(e, k, g.eg[k].xmark.cx).y); });
      return t;
    };
    if (layout === 'auto') {
      let top = Infinity;
      let bottom = -Infinity;
      for (const cb of g.circles) { top = Math.min(top, cb.y); bottom = Math.max(bottom, cb.y + cb.h); }
      for (const nl of g.nodeLabels) { const l = nl.role ?? nl.lab; bottom = Math.max(bottom, l.y + l.h); }
      for (const e of g.eg) {
        top = Math.min(top, e.top);
        bottom = Math.max(bottom, e.bottom);
        if (e.pill) top = Math.min(top, e.pill.y);
        if (e.xmark) { top = Math.min(top, e.xmark.cy - e.xmark.r - 2 * s); bottom = Math.max(bottom, e.xmark.cy + e.xmark.r + 2 * s); }
      }
      const ct = calloutTop();
      const floor = Number.isFinite(ct) ? ct - 24 * s : stageBottom;
      const blockH = bottom - top;
      const slack = floor - stageTop - blockH;
      if (slack < -0.5) {
        throw new LimitError(`FlowNetworkDiagram graph (${Math.round(blockH / s)}px@1080 with its labels, pills and warning) does not fit the stage (${Math.round((floor - stageTop) / s)}px) — shorten labels or warnings, or drop the title`);
      }
      dy = stageTop - top + slack / 2;
      g = build(dy);
    }
    // Absolute records + labels with their on-screen windows.
    const surfaces = [];
    const items = [];
    const nodesOut = nodes.map((nd, i) => {
      const nl = g.nodeLabels[i];
      const from = tl.appear[nd.id] + 4;
      const lab = add('node-label', place(nl.lab, nl.lab.x, nl.lab.y), { from, align: 'center', node: nd.id });
      const role = nl.role ? add('node-role', place(nl.role, nl.role.x, nl.role.y), { from, align: 'center', node: nd.id }) : null;
      const cb = g.circles[i];
      surfaces.push({ key: `node-${i}`, x: r2(cb.x), y: r2(cb.y), w: r2(cb.w), h: r2(cb.h) });
      items.push({ name: `node ${JSON.stringify(nd.id)}`, box: cb, from: tl.appear[nd.id], group: `n${i}` });
      items.push({ name: `node ${JSON.stringify(nd.id)} label`, box: boxOf(lab), from, group: `n${i}` });
      if (role) items.push({ name: `node ${JSON.stringify(nd.id)} role`, box: boxOf(role), from, group: `n${i}` });
      return { id: nd.id, x: r2(g.pos[nd.id].x), y: r2(g.pos[nd.id].y), icon: nd.icon ?? null, tone: nd.tone ?? null, initial: [...nd.label.trim()][0].toUpperCase(), appear: tl.appear[nd.id], label: lab, role };
    });
    const edgesOut = g.eg.map((e, k) => {
      const ed = edges[k];
      const start = tl.edgeStart[k];
      const o = {
        k, from: e.from, to: e.to, broken: e.broken, tone: e.tone, start,
        p0: { x: r2(e.p0.x), y: r2(e.p0.y) }, c: { x: r2(e.c.x), y: r2(e.c.y) }, p2: { x: r2(e.p2.x), y: r2(e.p2.y) },
        d: `M${r2(e.p0.x)} ${r2(e.p0.y)} Q${r2(e.c.x)} ${r2(e.c.y)} ${r2(e.p2.x)} ${r2(e.p2.y)}`,
        xmark: e.xmark ? { cx: r2(e.xmark.cx), cy: r2(e.xmark.cy), r: r2(e.xmark.r) } : null, pill: null, callout: null,
      };
      if (e.xmark) items.push({ name: `edge ${k} X mark`, box: { x: e.xmark.cx - e.xmark.r, y: e.xmark.cy - e.xmark.r, w: 2 * e.xmark.r, h: 2 * e.xmark.r }, from: start });
      if (e.pill) {
        const p = e.pill;
        const from = start + tl.drawFrames * 0.45;
        o.pill = {
          x: r2(p.x), y: r2(p.y), w: r2(p.w), h: r2(p.h), padX: r2(p.padX), padY: r2(p.padY),
          value: p.value ? add('edge-value', place(p.value, p.value.x, p.value.y), { from, align: 'center', edge: k }) : null,
          label: p.label ? add('edge-label', place(p.label, p.label.x, p.label.y), { from, align: 'center', edge: k }) : null,
        };
        surfaces.push({ key: `pill-${k}`, x: o.pill.x, y: o.pill.y, w: o.pill.w, h: o.pill.h });
        items.push({ name: `edge ${k} pill`, box: p, from });
      }
      if (ed.broken && ed.warning) {
        const co = calloutOf(ed, k, e.xmark.cx);
        const from = start + tl.drawFrames * 0.75;
        o.callout = {
          x: r2(co.x), y: r2(co.y), w: r2(co.w), h: r2(co.h), pad: r2(co.pad),
          head: add('warning-head', place(co.head, co.head.x, co.head.y), { from, edge: k }),
          body: add('warning', place(co.body, co.body.x, co.body.y), { from, edge: k }),
        };
        surfaces.push({ key: `callout-${k}`, x: o.callout.x, y: o.callout.y, w: o.callout.w, h: o.callout.h });
        items.push({ name: `edge ${k} warning callout`, box: co, from });
      }
      return o;
    });
    for (const l of [hs.kicker, hs.title, hs.source]) if (l) items.push({ name: l.role, box: boxOf(l), from: 0 });
    assertInside('FlowNetworkDiagram', labels, F);
    const m = G.safe_margin_px_at_1080 * s;
    for (const sf of surfaces) {
      if (sf.x < m - 0.5 || sf.y < m - 0.5 || sf.x + sf.w > W - m + 0.5 || sf.y + sf.h > H - m + 0.5) {
        throw new LimitError(`FlowNetworkDiagram ${sf.key} sits outside the ${G.safe_margin_px_at_1080}px@1080 safe area`);
      }
    }
    assertNoOverlap('FlowNetworkDiagram', items, s);
    return {
      kind: 'FlowNetworkDiagram', layout, W, H, s, R: r2(R), kicker: hs.kicker, title: hs.title, source: hs.source,
      labels, surfaces, nodes: nodesOut, edges: edgesOut, timeline: tl,
      stage: { top: r2(stageTop), bottom: r2(stageBottom) },
    };
  }

  // ---------------------------------------------------------------
  // MapLocationZoom
  // ---------------------------------------------------------------
  function mapGeometry(props, env, L = {}) {
    const F = frameOf(env);
    const { W, H, s, x0, x1, sw, my, ess } = F;
    const labels = [];
    const add = (role, b, extra = {}) => { const l = { role, ...b, ...extra }; labels.push(l); return l; };
    const stops = props.stops ?? [];
    const minS = L.min_stops ?? 1;
    const maxS = L.max_stops ?? 3;
    const maxZ = L.max_zoom ?? 2000;
    if (stops.length < minS || stops.length > maxS) throw new LimitError(`MapLocationZoom needs ${minS}..${maxS} stops (has ${stops.length})`);
    const num = (v) => typeof v === 'number' && Number.isFinite(v);
    stops.forEach((st, i) => {
      if (!st || typeof st.name !== 'string' || !st.name.trim()) throw new LimitError(`MapLocationZoom stop ${i} needs a name`);
      if (!num(st.lon) || st.lon < -180 || st.lon > 180) throw new LimitError(`MapLocationZoom stop ${i} lon must be -180..180`);
      if (!num(st.lat) || st.lat < -84 || st.lat > 84) throw new LimitError(`MapLocationZoom stop ${i} lat must be -84..84 (Mercator)`);
      if (st.zoom !== undefined && (!num(st.zoom) || st.zoom <= 0 || st.zoom > maxZ)) throw new LimitError(`MapLocationZoom stop ${i} zoom must be in (0, ${maxZ}]`);
    });
    const hs = headerAndSource({ kicker: props.kicker, source: props.source }, F, add);
    const topLimit = hs.kicker ? hs.kicker.y + hs.kicker.h + 24 * s : my;
    const bottomLimit = hs.source ? hs.source.y - 24 * s : H - my;
    const tl = mapTimeline(props);
    const cx = W / 2;
    const cy = H / 2;
    const cw = 600 * s;
    const padX = 30 * s;
    const padY = 26 * s;
    const inner = cw - 2 * padX;
    const items = [];
    for (const l of [hs.kicker, hs.source]) if (l) items.push({ name: l.role, box: boxOf(l), from: 0 });
    const surfaces = [];
    const cards = stops.map((st, i) => {
      const seg = tl.segs[i];
      const from = seg.arrive + 6;
      const to = seg.holdEnd;
      const parts = [];
      let y = padY;
      if (st.date) { const b = fit(`stop ${i} date`, st.date, { font: 'garamond700', start: ess, maxW: inner, lsEm: 0.08 }); parts.push(['date', b, y]); y += b.h + 8 * s; }
      const nm = fit(`stop ${i} name`, st.name, { font: 'playfair700', start: 52 * s, min: 40 * s, maxW: inner, maxLines: 2 });
      parts.push(['name', nm, y]);
      y += nm.h;
      if (st.caption) { y += 10 * s; const b = fit(`stop ${i} caption`, st.caption, { font: 'garamond400', start: ess, maxW: inner, maxLines: 3 }); parts.push(['caption', b, y]); y += b.h; }
      y += 12 * s;
      const co = fit(`stop ${i} coords`, formatLatLon(st.lat, st.lon), { font: 'garamond400', start: ess, maxW: inner, lsEm: 0.04 });
      parts.push(['coords', co, y]);
      y += co.h;
      const ch = y + padY;
      const x = cx + 64 * s;
      if (x + cw > x1 + 0.5) throw new LimitError(`MapLocationZoom stop ${i} card is wider than the safe area right of the pin`);
      const yy = Math.max(topLimit, cy - 48 * s - ch);
      if (yy + ch > bottomLimit + 0.5) throw new LimitError(`MapLocationZoom stop ${i} card (${Math.round(ch / s)}px@1080) does not fit between the kicker and the source — shorten the caption`);
      const box = { x: r2(x), y: r2(yy), w: r2(cw), h: r2(ch) };
      const ls = parts.map(([role, b, py]) => add(role, place(b, x + padX, yy + py), { from, to, stop: i }));
      surfaces.push({ key: `card-${i}`, ...box });
      items.push({ name: `stop ${i} card`, box, from, to, group: `c${i}` });
      const pl = fit(`stop ${i} pin label`, st.name, { font: 'garamond700', start: ess, maxW: cx - 30 * s - x0, lsEm: 0.1, upper: true });
      const pinTo = i + 1 < stops.length ? tl.segs[i + 1].travelStart + 10 : Infinity;
      const pin = add('pin', place(pl, cx - 30 * s - pl.w, cy - 30 * s - pl.h / 2), { align: 'right', from: seg.arrive, to: pinTo, stop: i });
      items.push({ name: `stop ${i} pin label`, box: boxOf(pin), from: seg.arrive, to: pinTo });
      return { box, pad: { x: r2(padX), y: r2(padY) }, parts: ls, pin, from, to };
    });
    const last = tl.segs[stops.length - 1];
    const overlays = (props.overlays ?? []).map((o, i) => {
      if (!o || !['road', 'river', 'border', 'area'].includes(o.kind)) throw new LimitError(`MapLocationZoom overlay ${i} kind must be road | river | border | area`);
      if (!Array.isArray(o.points) || o.points.length < 2 || !o.points.every((p) => Array.isArray(p) && p.length === 2 && num(p[0]) && num(p[1]))) {
        throw new LimitError(`MapLocationZoom overlay ${i} needs >= 2 [lon, lat] points`);
      }
      let label = null;
      if (o.label) {
        const b = fit(`overlay ${i} label`, o.label, { font: 'garamond700', start: ess, maxW: sw / 2, lsEm: 0.1, upper: true });
        const mid = o.points[Math.floor(o.points.length / 2)];
        const anchors = [last.arrive, Math.max(last.arrive, last.holdEnd - 1)].map((f) => {
          const p = mapToScreen(mercator(mid[0], mid[1]), mapCameraAt(props, f, env), env);
          return { x: p.x - 12 * s - b.w, y: p.y + 12 * s };
        });
        const ux0 = Math.min(...anchors.map((q) => q.x));
        const uy0 = Math.min(...anchors.map((q) => q.y));
        const ux1 = Math.max(...anchors.map((q) => q.x)) + b.w;
        const uy1 = Math.max(...anchors.map((q) => q.y)) + b.h;
        // Below-left of the polyline's middle point (the card sits
        // right of the centred pin, the pin label left of it and above
        // its foot). Registered as the union of its box over the final
        // hold (the label rides the slow zoom drift); painted on the
        // live camera.
        label = add('overlay', { ...b, x: r2(ux0), y: r2(uy0), w: r2(ux1 - ux0), h: r2(uy1 - uy0) }, { from: last.arrive, to: Infinity, overlay: i, textW: b.w });
        items.push({ name: `overlay ${i} label`, box: boxOf(label), from: last.arrive });
      }
      return { kind: o.kind, label };
    });
    assertInside('MapLocationZoom', labels, F);
    assertNoOverlap('MapLocationZoom', items, s);
    return {
      kind: 'MapLocationZoom', W, H, s, kicker: hs.kicker, source: hs.source, labels, surfaces, cards, overlays,
      timeline: tl, pin: { x: r2(cx), y: r2(cy) },
    };
  }

  // ---------------------------------------------------------------
  // CodeSpecTerminal
  // ---------------------------------------------------------------
  function codeGeometry(props, env, L = {}) {
    const F = frameOf(env);
    const { W, H, s, x0, sw, my, ess } = F;
    const labels = [];
    const add = (role, b, extra = {}) => { const l = { role, ...b, ...extra }; labels.push(l); return l; };
    const variant = props.variant ?? 'editor';
    if (!['editor', 'terminal', 'spec'].includes(variant)) throw new LimitError('CodeSpecTerminal variant must be editor | terminal | spec');
    if (!CODE_LANGUAGES.includes(props.language)) throw new LimitError(`CodeSpecTerminal language must be ${CODE_LANGUAGES.join(' | ')}`);
    if (typeof props.windowTitle !== 'string' || !props.windowTitle.trim()) throw new LimitError('CodeSpecTerminal needs a windowTitle (the file or document the excerpt is from)');
    const rows = codeRows(props.code);
    const n = rows.length;
    const maxL = L.max_lines ?? 40;
    if (!rows.some((r) => r.text) || n > maxL) throw new LimitError(`CodeSpecTerminal code needs 1..${maxL} lines (has ${n})`);
    const first = props.firstLineNumber ?? 1;
    if (!Number.isInteger(first) || first < 0) throw new LimitError('CodeSpecTerminal firstLineNumber must be an integer >= 0');
    const hls = props.highlights ?? [];
    let prevFrom = -1;
    const ranges = hls.map((h, k) => {
      if (!Number.isInteger(h.line) || h.line < first || h.line >= first + n) throw new LimitError(`CodeSpecTerminal highlight ${k} line ${h.line} is not a displayed line (${first}..${first + n - 1})`);
      if (!Number.isInteger(h.fromFrame) || h.fromFrame <= prevFrom) throw new LimitError('CodeSpecTerminal highlights must run in strictly increasing fromFrame order');
      prevFrom = h.fromFrame;
      if (h.toFrame !== undefined && h.toFrame !== null && (!Number.isInteger(h.toFrame) || h.toFrame <= h.fromFrame)) throw new LimitError(`CodeSpecTerminal highlight ${k} toFrame must be after its fromFrame`);
      const next = hls[k + 1];
      if (next && h.toFrame !== undefined && h.toFrame !== null && h.toFrame > next.fromFrame) throw new LimitError(`CodeSpecTerminal highlight ${k} ends after highlight ${k + 1} starts`);
      if (h.match === undefined || h.match === null) return null;
      const r = findCodeMatch(rows[h.line - first].text, h.match);
      if (!r) throw new LimitError(`CodeSpecTerminal highlight ${k} match ${JSON.stringify(h.match)} is not on line ${h.line} — a highlight is never guessed`);
      return r;
    });
    const hs = headerAndSource({ kicker: props.kicker, source: props.source }, F, add);
    const stageTop = hs.kicker ? hs.kicker.y + hs.kicker.h + 24 * s : my;
    const stageBottom = hs.source ? hs.source.y - 28 * s : H - my;
    const avail = stageBottom - stageTop;
    const FS = ess;
    const LH = Math.round(FS * 1.45);
    const PADY = 20 * s;
    const hasAnn = hls.some((h) => h.annotation);
    const annW = 460 * s;
    const gap = 56 * s;
    const winW = hasAnn ? sw - annW - gap : Math.min(1400 * s, sw);
    const tbPad = 24 * s;
    const badge = fit('language badge', variant === 'terminal' ? 'tty' : props.language, { font: 'garamond700', start: ess, maxW: 300 * s, lsEm: 0.1, upper: true });
    const lead = variant === 'spec' ? fit('spec label', 'Specification', { font: 'garamond700', start: ess, maxW: 420 * s, lsEm: 0.16, upper: true }) : null;
    const dots = { d: 13 * s, gap: 10 * s };
    const leadW = lead ? lead.w : 3 * dots.d + 2 * dots.gap;
    const bw = badge.w + 20 * s;
    const bh = badge.h + 8 * s;
    const wt = fit('windowTitle', props.windowTitle, { font: 'garamond400', start: ess, maxW: winW - 2 * tbPad - leadW - bw - 36 * s });
    const TB = Math.max(64 * s, Math.max(wt.h, bh, lead ? lead.h : 0) + 20 * s);
    // Code rows and line numbers are set in the bundled IBM Plex Mono
    // 400 (CODE_FONT, owner order 2027-01-01 07:36 EST) and measured with
    // its hash-pinned metrics; an indent column is one mono space.
    const maxNum = String(first + n - 1);
    const gutW = measureText(maxNum, CODE_FONT, FS) + 52 * s;
    const codeW = winW - gutW - 28 * s;
    const IND = (FONT_METRICS[CODE_FONT].widths[' '] / 1000) * FS;
    const measured = rows.map((r, i) => {
      const w = r.text ? measureText(r.text, CODE_FONT, FS) : 0;
      const ip = r.indent * IND;
      if (ip + w > codeW + 0.5) throw new LimitError(`CodeSpecTerminal line ${first + i} (${Math.round((ip + w) / s)}px@1080) is wider than the ${Math.round(codeW / s)}px code column — it does not fit at ${Math.round(FS / s)}px; excerpt a shorter line (never clipped)`);
      return { w, ip };
    });
    const fitRows = Math.floor((avail / 1.02 - TB - 2 * PADY) / LH);
    let V;
    if (props.maxVisibleLines !== undefined && props.maxVisibleLines !== null) {
      V = Math.min(n, props.maxVisibleLines);
      if (V > fitRows) throw new LimitError(`CodeSpecTerminal maxVisibleLines ${props.maxVisibleLines} does not fit the stage at ${Math.round(FS / s)}px rows (room for ${fitRows})`);
    } else V = Math.min(n, fitRows);
    if (V < Math.min(n, L.min_visible_lines ?? 3)) throw new LimitError(`CodeSpecTerminal has room for ${V} rows — drop the kicker or shorten the excerpt`);
    const bodyH = V * LH + 2 * PADY;
    const winH = TB + bodyH;
    const totalW = hasAnn ? winW + gap + annW : winW;
    const wx = x0 + (sw - totalW) / 2;
    const wy = stageTop + (avail - winH) / 2;
    const win = { x: r2(wx), y: r2(wy), w: r2(winW), h: r2(winH), tb: r2(TB), bodyH: r2(bodyH), padY: r2(PADY), lh: LH, fs: r2(FS), gutW: r2(gutW), indentPx: r2(IND), visible: V };
    if (lead) add('spec-label', place(lead, wx + tbPad, wy + (TB - lead.h) / 2), { from: 0 });
    const badgeBox = { x: r2(wx + winW - tbPad - bw), y: r2(wy + (TB - bh) / 2), w: r2(bw), h: r2(bh) };
    add('badge', place(badge, badgeBox.x + 10 * s, badgeBox.y + 4 * s), { from: 0 });
    const trX = wx + tbPad + leadW + 18 * s;
    const trW = badgeBox.x - 18 * s - trX;
    add('window-title', place(wt, trX + (trW - wt.w) / 2, wy + (TB - wt.h) / 2), { from: 0, align: 'center' });
    const bodyTop = wy + TB + PADY;
    const rowLabel = (text, fontKey, w, x, y) => ({ text, lines: [text], offsets: [0], fontKey, size: r2(FS), ls: 0, lineHeight: LH, w: r2(w), h: LH, x: r2(x), y: r2(y) });
    const rowsOut = rows.map((r, i) => ({ n: first + i, text: r.text, indent: r.indent, indentPx: r2(measured[i].ip), w: r2(measured[i].w) }));
    for (let i = 0; i < V; i++) {
      const num = String(first + i);
      const nw = measureText(num, CODE_FONT, FS);
      labels.push({ role: 'line-number', ...rowLabel(num, CODE_FONT, nw, wx + gutW - 26 * s - nw, bodyTop + i * LH), align: 'right', from: 0, row: i });
      if (rows[i].text) labels.push({ role: 'code', ...rowLabel(rows[i].text, CODE_FONT, measured[i].w, wx + gutW + measured[i].ip, bodyTop + i * LH), from: 0, row: i });
    }
    const rowsOf = hls.map((h) => h.line - first);
    const items = [];
    for (const l of [hs.kicker, hs.source]) if (l) items.push({ name: l.role, box: boxOf(l), from: 0 });
    items.push({ name: 'code window', box: { x: wx - winW * 0.01, y: wy - winH * 0.01, w: winW * 1.02, h: winH * 1.02 }, from: 0 });
    const surfaces = [{ key: 'window', ...win }];
    const anns = hls.map((h, k) => {
      const row = rowsOf[k];
      const sc = codeScrollFor(row, n, V);
      const to = h.toFrame ?? (hls[k + 1] ? hls[k + 1].fromFrame : null);
      const out = { k, row, scroll: sc, range: ranges[k], tone: h.tone ?? 'gold', from: h.fromFrame, to, box: null };
      if (h.annotation) {
        const a = h.annotation;
        if (typeof a.title !== 'string' || !a.title.trim()) throw new LimitError(`CodeSpecTerminal highlight ${k} annotation needs a title`);
        const pad = 26 * s;
        const inner = annW - 2 * pad - 3 * s;
        const lab = a.label ? fit(`highlight ${k} annotation label`, a.label, { font: 'garamond700', start: ess, maxW: inner, lsEm: 0.12, upper: true }) : null;
        const title = fit(`highlight ${k} annotation title`, a.title, { font: 'playfair700', start: 44 * s, min: ess, maxW: inner, maxLines: 2 });
        const body = a.body ? fit(`highlight ${k} annotation body`, a.body, { font: 'garamond400', start: ess, maxW: inner, maxLines: 5 }) : null;
        const ah = 2 * 22 * s + (lab ? lab.h + 10 * s : 0) + title.h + (body ? 12 * s + body.h : 0);
        if (ah > winH + 0.5) throw new LimitError(`CodeSpecTerminal highlight ${k} annotation (${Math.round(ah / s)}px@1080) is taller than the window (${Math.round(winH / s)}px) — shorten it`);
        const rowCenter = TB + PADY + (row - sc) * LH + LH / 2;
        const top = Math.max(0, Math.min(winH - ah, rowCenter - 60 * s));
        const ax = wx + winW + gap;
        const ay = wy + top;
        const win2 = { from: h.fromFrame, to: to ?? Infinity };
        let yy = ay + 22 * s;
        const tx = ax + 3 * s + pad;
        const lbl = lab ? add('ann-label', place(lab, tx, yy), { ...win2, highlight: k }) : null;
        if (lab) yy += lab.h + 10 * s;
        const ttl = add('ann-title', place(title, tx, yy), { ...win2, highlight: k });
        yy += title.h;
        const bdy = body ? add('ann-body', place(body, tx, yy + 12 * s), { ...win2, highlight: k }) : null;
        out.box = { x: r2(ax), y: r2(ay), w: r2(annW), h: r2(ah), pad: r2(pad) };
        out.leader = { rowCenterY: r2(rowCenter), top: r2(top), gap: r2(gap) };
        out.label = lbl; out.title = ttl; out.body = bdy;
        surfaces.push({ key: `annotation-${k}`, ...out.box });
        items.push({ name: `annotation ${k}`, box: out.box, ...win2, group: 'annotations' });
      }
      return out;
    });
    assertInside('CodeSpecTerminal', labels, F);
    assertNoOverlap('CodeSpecTerminal', items, s);
    return {
      kind: 'CodeSpecTerminal', variant, language: props.language, W, H, s, kicker: hs.kicker, source: hs.source,
      labels, surfaces, window: win, titlebar: { pad: r2(tbPad), dots: { d: r2(dots.d), gap: r2(dots.gap) }, badge: badgeBox, lead: !!lead },
      rows: rowsOut, first, highlights: anns, rowsOf,
    };
  }

  function assertInside(tpl, labels, F) {
    const m = G.safe_margin_px_at_1080 * F.s;
    for (const l of labels) {
      if (l.x < m - 0.5 || l.y < m - 0.5 || l.x + l.w > F.W - m + 0.5 || l.y + l.h > F.H - m + 0.5) {
        throw new LimitError(`${tpl} ${l.role} ${JSON.stringify(l.text.slice(0, 32))} sits outside the ${G.safe_margin_px_at_1080}px@1080 safe area`);
      }
    }
  }

  return { dossierGeometry, artifactGeometry, flowGeometry, mapGeometry, codeGeometry };
}
