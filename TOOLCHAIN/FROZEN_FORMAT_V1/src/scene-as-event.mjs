/**
 * Scene-as-event motion layer — FROZEN FORMAT v1 (contracts v2.4).
 *
 * A scene is an EVENT, not a slide: something changes at a stated moment, and
 * every element of the frame exists to show that change. This module is the
 * motion layer on top of the existing templates; it reuses them as vehicles
 * (see VEHICLES) and adds six capabilities:
 *
 *   1. document-to-diagram   text document  -> node/edge graph -> MoneyFlow2 'flow' prop
 *   2. 2.5D parallax         depth-stratified plates; spring-baked camera drives offsets
 *   3. animated SVG icons    stroke draw-on bound to the scene's event time
 *   4. number comparison     two values, computed delta, no hand-written arithmetic
 *   5. camera/transitions    spring-baked moves + motivated transitions between events
 *   6. no overlap            every foreground box reserved and audited, never silently fixed
 *
 * ADD-ONLY: no existing template, layout, contract or tool is modified. The
 * only import is the frozen spring camera, which is reused as-is.
 */
import { springProgress, springTable, springAt } from "./camera.mjs";

export const SCENE_AS_EVENT_VERSION = "1.0.0";

export const FRAME = Object.freeze({
  w: 1920,
  h: 1080,
  safe: { x: 96, y: 72 },
  min_gap: 24,
});

/* ------------------------------------------------------------------ errors */

export class SceneEventError extends Error {
  constructor(code, message, detail = null) {
    super(`${code}: ${message}`);
    this.code = code;
    this.detail = detail;
  }
}
const fail = (code, message, detail = null) => {
  throw new SceneEventError(code, message, detail);
};

/* --------------------------------------------------- frozen template surface */

// The 29 templates declared in src/contracts.json (version 2.4). A shot naming
// anything else is outside the format and is rejected here exactly as the
// validator rejects it upstream.
export const TEMPLATES = Object.freeze([
  "AnimatedLineChart", "AreaCompare", "BarChart", "DocPage", "EndCard",
  "KineticStatement", "LineChart", "DualLineChart", "DualLineChart2", "MapShot",
  "MoneyFlow", "MoneyFlow2", "NumberCard", "NumberCard2", "PhotoCard",
  "PhotoFull", "QuoteCard", "ShareDonut", "ShareDonut2", "SlopeChart",
  "SlopeChart2", "TimeBreakdown", "TimeBreakdown2", "TimelineChart",
  "TimelineChart2", "UnitGrid", "UnitGrid2", "WaterfallChart", "WaterfallChart2",
]);

// Required props, copied from src/contracts.json v2.4 (the contract stays the
// single source of truth; this is the layer's local conformance check).
export const REQUIRED_PROPS = Object.freeze({
  AnimatedLineChart: ["source", "chart"],
  AreaCompare: ["source", "chart"],
  BarChart: ["source", "chart"],
  DocPage: ["docAspect"],
  EndCard: ["card"],
  KineticStatement: ["statement"],
  LineChart: ["source", "chart"],
  DualLineChart: ["source", "chart"],
  DualLineChart2: ["source", "chart"],
  MapShot: [],
  MoneyFlow: ["source", "flow"],
  MoneyFlow2: ["source", "flow"],
  NumberCard: ["value"],
  NumberCard2: ["value"],
  PhotoCard: ["card"],
  PhotoFull: [],
  QuoteCard: ["quote"],
  ShareDonut: ["source", "chart"],
  ShareDonut2: ["source", "chart"],
  SlopeChart: ["source", "chart"],
  SlopeChart2: ["source", "chart"],
  TimeBreakdown: ["source", "chart"],
  TimeBreakdown2: ["source", "chart"],
  TimelineChart: ["source", "chart"],
  TimelineChart2: ["source", "chart"],
  UnitGrid: ["source", "chart"],
  UnitGrid2: ["source", "chart"],
  WaterfallChart: ["source", "chart"],
  WaterfallChart2: ["source", "chart"],
});

export const TEMPLATE_CLASS = Object.freeze({
  AnimatedLineChart: "chart", AreaCompare: "chart", BarChart: "chart",
  LineChart: "chart", DualLineChart: "chart", DualLineChart2: "chart",
  MoneyFlow: "chart", MoneyFlow2: "chart", ShareDonut: "chart",
  ShareDonut2: "chart", SlopeChart: "chart", SlopeChart2: "chart",
  TimeBreakdown: "chart", TimeBreakdown2: "chart", TimelineChart: "chart",
  TimelineChart2: "chart", UnitGrid: "chart", UnitGrid2: "chart",
  WaterfallChart: "chart", WaterfallChart2: "chart",
  NumberCard: "number", NumberCard2: "number",
  DocPage: "docpage",
  PhotoCard: "photo", PhotoFull: "photo",
  QuoteCard: "quote", EndCard: "endcard", MapShot: "map",
  KineticStatement: "kinetic",
});

// Which existing template carries which capability. Nothing new is introduced:
// each capability is a modifier bound to a template that already exists.
export const VEHICLES = Object.freeze({
  document_to_diagram: {
    template: "MoneyFlow2",
    source_template: "DocPage",
    props: ["source", "flow"],
    why: "MoneyFlow2 already renders nodes and directed links; a document becomes its flow payload instead of a second diagram engine.",
  },
  parallax: {
    templates: ["PhotoFull", "PhotoCard", "DocPage", "MapShot", "QuoteCard"],
    prop: "depth_layers",
    why: "Plates already sit behind dimmed panels; depth is a property of the plate, not a new template.",
  },
  icons: {
    templates: "*",
    prop: "icons",
    why: "Icons annotate the scene's event; they are overlay elements, so any template can carry them.",
  },
  number_compare: {
    template: "NumberCard2",
    partner: "SlopeChart2",
    props: ["value"],
    why: "NumberCard2 already owns the big figure; the comparison adds the from-value and the computed delta, nothing else.",
  },
  camera: {
    templates: ["DocPage", "PhotoFull", "MapShot"],
    prop: "camera_move",
    why: "DocPage already declares camera_move (contracts v2.4); the POV moves reuse the same record shape.",
  },
  transitions: {
    prop: "transition",
    why: "A transition is the seam between two events, so it is declared on the outgoing scene, not in a template.",
  },
});

// Templates that already own their text; adding a title band would double the
// text and break the one-message-per-frame rule.
const OWNS_TEXT = new Set(["DocPage", "QuoteCard", "EndCard", "PhotoCard", "KineticStatement"]);

// Bounded data panels: the only regions a scene may not draw over. Full-bleed
// plates (photo class) are plates, not panels — the frozen layout dims them for
// exactly this reason, so they are not collision bodies.
const CLASS_PANEL = {
  chart: { x: 200, y: 290, w: 1520, h: 560 },
  number: { x: 470, y: 300, w: 900, h: 460 },
  docpage: { x: 140, y: 120, w: 1640, h: 720 },
  map: null,
  kinetic: { x: 300, y: 220, w: 1320, h: 600 },
  endcard: { x: 400, y: 280, w: 1120, h: 460 },
  quote: null,
  photo: null,
};

export const CAMERA_MOVES = Object.freeze(["push-in", "pull-out", "pan-h", "pan-v", "pan-zoom"]);
export const TRANSITIONS = Object.freeze({
  cut: { dur: 0 },
  crossfade: { dur: 0.35 },
  whip: { dur: 0.18 },
  wipe: { dur: 0.24 },
  "match-cut": { dur: 0 },
});

export const CAMERA = Object.freeze({
  min_window_s: 0.6,
  min_hold_s: 0.55,
  max_end_zoom: 1.6,
  min_end_zoom: 1.05,
  pan_min_travel: 0.04,
});
export const PARALLAX = Object.freeze({ px: 240, py: 160, max_depth_layers: 4 });

/* ------------------------------------------------------------- text metrics */

const NARROW = "iljtfrI.,:;'!|()[]";
const WIDE = "mwMW@%";

export function measureText(text, fontSize, opts = {}) {
  const tracking = opts.tracking || 0;
  const weight = opts.weight || 400;
  const lines = String(text).split("\n");
  let max = 0;
  for (const line of lines) {
    let units = 0;
    for (const ch of line) {
      let u = 0.52;
      if (NARROW.includes(ch)) u = 0.28;
      else if (WIDE.includes(ch)) u = 0.88;
      else if (ch === " ") u = 0.26;
      else if (ch >= "A" && ch <= "Z") u = 0.64;
      else if (ch >= "0" && ch <= "9") u = 0.56;
      units += u;
    }
    const w = units * fontSize * (weight >= 600 ? 1.04 : 1) + tracking * Math.max(0, line.length - 1);
    max = Math.max(max, w);
  }
  return {
    w: Math.ceil(max),
    h: Math.ceil(lines.length * fontSize * 1.18),
    lines: lines.length,
  };
}

export function wrapText(text, maxWidth, fontSize, opts = {}) {
  const words = String(text).replace(/\s+/g, " ").trim().split(" ");
  const out = [];
  let line = "";
  for (const word of words) {
    const next = line ? `${line} ${word}` : word;
    if (measureText(next, fontSize, opts).w <= maxWidth || !line) line = next;
    else {
      out.push(line);
      line = word;
    }
  }
  if (line) out.push(line);
  return out;
}

/* --------------------------------------------------------------- geometry */

export function boxesOverlap(a, b) {
  return a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
}

export function boxesClear(a, b, gap = FRAME.min_gap) {
  const inflated = { x: b.x - gap, y: b.y - gap, w: b.w + 2 * gap, h: b.h + 2 * gap };
  return !boxesOverlap(a, inflated);
}

export function boxInside(a, area, tol = 0) {
  return (
    a.x >= area.x - tol &&
    a.y >= area.y - tol &&
    a.x + a.w <= area.x + area.w + tol &&
    a.y + a.h <= area.y + area.h + tol
  );
}

export function intersectArea(a, b) {
  const x = Math.max(a.x, b.x);
  const y = Math.max(a.y, b.y);
  const w = Math.min(a.x + a.w, b.x + b.w) - x;
  const h = Math.min(a.y + a.h, b.y + b.h) - y;
  return w > 0 && h > 0 ? w * h : 0;
}

const CONTENT = Object.freeze({
  x: FRAME.safe.x,
  y: FRAME.safe.y,
  w: FRAME.w - 2 * FRAME.safe.x,
  h: FRAME.h - 2 * FRAME.safe.y,
});

/**
 * Reserve a box. Candidate anchors are deterministic (no search randomness), and
 * a box that fits nowhere raises instead of overlapping something: the layout is
 * never silently degraded.
 */
export function placeBox(box, occupied, opts = {}) {
  const gap = opts.gap ?? FRAME.min_gap;
  const area = opts.area || CONTENT;
  const anchors = opts.anchors || ["top-left", "bottom-left", "top-right", "bottom-right", "center"];
  for (const anchor of anchors) {
    let x;
    let y;
    if (anchor === "top-left") { x = area.x; y = area.y; }
    else if (anchor === "bottom-left") { x = area.x; y = area.y + area.h - box.h; }
    else if (anchor === "top-right") { x = area.x + area.w - box.w; y = area.y; }
    else if (anchor === "bottom-right") { x = area.x + area.w - box.w; y = area.y + area.h - box.h; }
    else { x = area.x + (area.w - box.w) / 2; y = area.y + (area.h - box.h) / 2; }
    const cand = { ...box, x: Math.round(x), y: Math.round(y) };
    if (!boxInside(cand, area)) continue;
    if (occupied.every((o) => boxesClear(cand, o, gap))) return { ok: true, box: cand, anchor };
  }
  return { ok: false, box: null, code: "E_LAYOUT_UNFIT", requested: box };
}

/* ------------------------------------------------------- document to diagram */

const RELATION_PATTERNS = [
  { re: /\s*(?:->|→|—>|=>|\u21d2)\s*/, kind: "directed" },
  { re: /\s+(?:leads? to|led to)\s+/i, kind: "causal" },
  { re: /\s+(?:causes?|caused)\s+/i, kind: "causal" },
  { re: /\s+(?:funds?|funded)\s+/i, kind: "flow" },
  { re: /\s+(?:drains?|drained)\s+/i, kind: "flow" },
  { re: /\s+(?:buys?|bought)\s+/i, kind: "flow" },
  { re: /\s+(?:pushes?|pushed)\s+/i, kind: "causal" },
  { re: /\s+(?:becomes?|became)\s+/i, kind: "transform" },
];

const FIGURE_RE = /(\$?\d[\d,]*(?:\.\d+)?\s*(?:%|bn|billion|mn|million|tn|trillion|k|thousand|b|m)?)/i;

const slug = (s) =>
  String(s).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 40) || "node";

const cleanLabel = (s) =>
  String(s)
    .replace(/^[#>\-*+\s(]+/, "")
    .replace(/[.;:,)\s]+$/, "")
    .replace(/\s+/g, " ")
    .trim();

/**
 * Read a document (markdown-ish: headings, bullets, arrow/causal sentences) and
 * return the graph it actually states. Relations are only taken where the text
 * states one; a document with no relations is refused, so the builder falls
 * back to a DocPage pan instead of inventing a diagram.
 */
export function parseDocument(text, opts = {}) {
  const lines = String(text).split(/\r?\n/);
  const nodes = new Map();
  const edges = [];
  const figures = [];
  let section = opts.title || null;

  const addNode = (label, kind = "entity") => {
    const clean = cleanLabel(label);
    if (!clean) return null;
    const id = slug(clean);
    if (!nodes.has(id)) nodes.set(id, { id, label: clean, kind, section, rank: 0 });
    return nodes.get(id);
  };

  for (const raw of lines) {
    const line = raw.trim();
    if (!line || /^([-*_])\1{2,}$/.test(line)) continue;

    const heading = line.match(/^#{1,6}\s+(.+)$/);
    if (heading) {
      section = cleanLabel(heading[1]);
      continue;
    }
    const bullet = /^([-*+]|\d+[.)])\s+/.test(line);
    const body = bullet ? line.replace(/^([-*+]|\d+[.)])\s+/, "") : line;

    let matched = null;
    for (const pat of RELATION_PATTERNS) {
      const m = body.split(pat.re);
      if (m.length >= 2) {
        matched = { parts: [m[0], m.slice(1).join(" ")], kind: pat.kind };
        break;
      }
    }
    if (matched) {
      const from = addNode(matched.parts[0]);
      const to = addNode(matched.parts[1]);
      if (from && to && from.id !== to.id) {
        const fig = body.match(FIGURE_RE);
        if (fig) figures.push({ id: `${from.id}->${to.id}`, text: fig[1].trim() });
        edges.push({ from: from.id, to: to.id, kind: matched.kind, label: fig ? fig[1].trim() : null });
      }
      continue;
    }
    if (bullet) addNode(body, "item");
  }

  if (edges.length === 0) {
    fail("E_DIAGRAM_NO_RELATIONS", "document states no relation the diagram could show", {
      nodes: nodes.size,
      hint: "use a DocPage pan-v/push-in instead of fabricating edges",
    });
  }

  // Rank = longest path from the roots; simple relaxation capped at node count
  // so a stated cycle cannot hang the layout.
  const ids = [...nodes.keys()];
  const incoming = new Map(ids.map((id) => [id, []]));
  for (const e of edges) incoming.get(e.to)?.push(e.from);
  for (let pass = 0; pass < ids.length; pass++) {
    let changed = false;
    for (const e of edges) {
      const a = nodes.get(e.from);
      const b = nodes.get(e.to);
      if (a && b && b.rank < a.rank + 1) {
        b.rank = a.rank + 1;
        changed = true;
      }
    }
    if (!changed) break;
  }

  const graph = {
    title: opts.title || null,
    nodes: [...nodes.values()].map((n) => ({ ...n, isolated: !edges.some((e) => e.from === n.id || e.to === n.id) })),
    edges,
    figures,
  };
  return graph;
}

/** Lay out the graph inside `area` with columns per rank; never overlapping. */
export function layoutDiagram(graph, area, opts = {}) {
  const fontSize = opts.fontSize || 27;
  const padX = 26;
  const padY = 22;
  const colGap = opts.colGap ?? 66;
  const rowGap = opts.rowGap ?? 30;
  const maxNodeW = opts.maxNodeW ?? 232;
  const minScale = opts.minScale ?? 0.6;

  const ranks = [...new Set(graph.nodes.map((n) => n.rank))].sort((a, b) => a - b);
  const cols = new Map(ranks.map((r) => [r, []]));
  for (const n of graph.nodes) cols.get(n.rank).push(n);

  // Node width is capped and the label wraps inside it, so a long phrase makes a
  // taller box instead of a wider one — columns stay narrow enough to fit.
  const metrics = new Map();
  for (const n of graph.nodes) {
    const lines = wrapText(n.label, maxNodeW - 2 * padX, fontSize, { weight: 600 });
    const w = Math.min(
      maxNodeW,
      Math.max(...lines.map((l) => measureText(l, fontSize, { weight: 600 }).w)) + 2 * padX,
    );
    const h = Math.max(82, Math.round(lines.length * fontSize * 1.18 + 2 * padY));
    metrics.set(n.id, { lines, w: Math.ceil(w), h });
  }

  const widths = new Map(
    ranks.map((r) => [r, Math.max(132, ...cols.get(r).map((n) => metrics.get(n.id).w))]),
  );
  const totalW = ranks.reduce((s2, r) => s2 + widths.get(r), 0) + colGap * Math.max(0, ranks.length - 1);

  let scale = 1;
  if (totalW > area.w) {
    scale = area.w / totalW;
    if (scale < minScale) {
      fail("E_DIAGRAM_UNFIT", "graph does not fit the panel even at minimum scale", {
        columns: ranks.length,
        needed: totalW,
        available: area.w,
        min_scale: minScale,
      });
    }
  }

  const placed = [];
  let x = area.x + Math.max(0, (area.w - totalW * scale) / 2);
  for (const r of ranks) {
    const colNodes = cols.get(r).sort((a, b) => a.label.localeCompare(b.label));
    const colW = widths.get(r) * scale;
    const heights = colNodes.map((n) => metrics.get(n.id).h);
    const totalH = heights.reduce((s2, h) => s2 + h, 0) + rowGap * Math.max(0, colNodes.length - 1);
    let y = area.y + Math.max(0, (area.h - totalH) / 2);
    colNodes.forEach((n, i) => {
      const m = metrics.get(n.id);
      placed.push({
        id: n.id,
        label: n.label,
        lines: m.lines,
        kind: n.kind,
        rank: n.rank,
        x: Math.round(x),
        y: Math.round(y),
        w: Math.round(colW),
        h: Math.round(heights[i]),
        fontSize: Math.max(20, Math.round(fontSize * Math.max(0.72, scale))),
      });
      y += heights[i] + rowGap;
    });
    x += colW + colGap * scale;
  }

  // Node-vs-node overlap is impossible by construction, but a guarantee that is
  // not checked is not a guarantee.
  for (let i = 0; i < placed.length; i++) {
    for (let j = i + 1; j < placed.length; j++) {
      if (!boxesClear(placed[i], placed[j], 12)) {
        fail("E_DIAGRAM_OVERLAP", "two diagram nodes collide", { a: placed[i].id, b: placed[j].id });
      }
    }
  }
  return { nodes: placed, edges: graph.edges, area, scale: Math.round(scale * 1000) / 1000 };
}

/** The document graph as the flow payload MoneyFlow2 already declares. */
export function toMoneyFlowProps(graph, layout, source = {}) {
  return {
    source: { label: source.label || graph.title || "document", page: source.page ?? null },
    flow: {
      nodes: layout.nodes.map((n) => ({ id: n.id, label: n.label, kind: n.kind, value: null })),
      links: graph.edges.map((e) => ({ from: e.from, to: e.to, kind: e.kind, label: e.label })),
      layout: layout.nodes.map((n) => ({ id: n.id, x: n.x, y: n.y, w: n.w, h: n.h })),
    },
  };
}

/* ------------------------------------------------------------ number compare */

function compactValue(v) {
  const a = Math.abs(v);
  if (a >= 1e9) return { n: v / 1e9, suffix: "B" };
  if (a >= 1e6) return { n: v / 1e6, suffix: "M" };
  if (a >= 1e3) return { n: v / 1e3, suffix: "k" };
  return { n: v, suffix: "" };
}

const UNIT_PREFIX = { USD: "$", EUR: "€", GBP: "£", PCT: "", NONE: "" };

export function formatNumber(v, opts = {}) {
  const unit = opts.unit ?? "NONE";
  const compact = opts.compact !== false;
  const signed = opts.signed === true;
  if (!Number.isFinite(v)) fail("E_NUMBER_INVALID", "value is not finite", { v });
  const sign = v < 0 ? "-" : signed && v > 0 ? "+" : "";
  const abs = Math.abs(v);
  if (unit === "PCT") {
    const dec = opts.decimals ?? (abs < 10 ? 1 : 0);
    return `${sign}${abs.toFixed(dec)}%`;
  }
  const prefix = UNIT_PREFIX[unit] ?? "";
  let body;
  if (compact) {
    const c = compactValue(abs);
    const dec = opts.decimals ?? (Math.abs(c.n) < 10 ? 1 : 0);
    body = `${c.n.toFixed(dec)}${c.suffix}`;
  } else {
    body = abs.toLocaleString("en-US", {
      minimumFractionDigits: opts.decimals ?? 0,
      maximumFractionDigits: opts.decimals ?? 0,
    });
  }
  return `${sign}${prefix}${body}`;
}

/**
 * Compare two measured values. The delta and the percentage are always computed
 * here; a caller-supplied delta would be a claim, not a calculation.
 */
export function compareNumbers(input) {
  const { a, b, unit = "NONE", label_a = "then", label_b = "now", decimals } = input;
  if (!Number.isFinite(a) || !Number.isFinite(b)) fail("E_NUMBER_INVALID", "compare needs two finite values", { a, b });
  if (input.unit_a && input.unit_a !== unit) fail("E_UNIT_MISMATCH", "both values must share the scene unit", { unit, unit_a: input.unit_a });
  if (input.unit_b && input.unit_b !== unit) fail("E_UNIT_MISMATCH", "both values must share the scene unit", { unit, unit_b: input.unit_b });

  const delta = b - a;
  const pct = a === 0 ? null : delta / Math.abs(a);
  const direction = delta > 0 ? "up" : delta < 0 ? "down" : "flat";
  const ratio = a === 0 ? null : b / a;

  return {
    a, b, unit, label_a, label_b, delta, pct, ratio, direction,
    verdict: direction === "flat" ? "unchanged" : direction === "up" ? "rose" : "fell",
    display: {
      a: formatNumber(a, { unit, decimals }),
      b: formatNumber(b, { unit, decimals }),
      delta: formatNumber(delta, { unit, decimals, signed: true }),
      pct: pct === null ? null : formatNumber(pct * 100, { unit: "PCT", signed: true, decimals: 1 }),
      ratio: ratio === null ? null : `${ratio.toFixed(2)}x`,
    },
    basis: pct === null ? "percentage change is undefined from a zero baseline" : `change against ${label_a}`,
  };
}

/* -------------------------------------------------------------- camera */

function clamp(v, lo, hi) {
  return Math.min(hi, Math.max(lo, v));
}

export function cameraPlan(move = "push-in", durationS, opts = {}) {
  if (!CAMERA_MOVES.includes(move)) fail("E_CAMERA_MOVE", "unknown camera move", { move, allowed: CAMERA_MOVES });
  let from = opts.from || { z: 1, cx: 0, cy: 0 };
  let to;
  switch (move) {
    case "push-in":
      to = { z: 1.25, cx: from.cx, cy: from.cy };
      break;
    case "pull-out":
      // A pull-out needs something to pull out of: without an explicit start
      // framing the move begins where a push-in would have ended.
      if (from.z <= 1.02) from = { z: 1.25, cx: from.cx, cy: from.cy };
      to = { z: 1, cx: 0, cy: 0 };
      break;
    case "pan-h":
      to = { z: Math.max(CAMERA.min_end_zoom, 1.15), cx: 0.06, cy: 0 };
      break;
    case "pan-v":
      to = { z: Math.max(CAMERA.min_end_zoom, 1.15), cx: 0, cy: 0.08 };
      break;
    default:
      to = { z: 1.3, cx: 0.05, cy: 0.03 };
  }
  const start = from.z < to.z ? from : to;
  const end = from.z < to.z ? to : from;
  if (move === "push-in" || move === "pan-zoom") {
    if (end.z > CAMERA.max_end_zoom) fail("E_CAMERA_ZOOM", "end zoom above the envelope", { end_z: end.z });
  }
  if (move === "pull-out") {
    const travel = Math.abs(from.z - to.z);
    if (travel < 0.1) fail("E_CAMERA_TRAVEL", "pull-out must actually pull", { travel });
  }
  if (move === "pan-h" && Math.abs(to.cx - from.cx) < CAMERA.pan_min_travel) {
    fail("E_CAMERA_TRAVEL", "pan shorter than the minimum travel", { travel: Math.abs(to.cx - from.cx) });
  }
  if (move === "pan-v" && Math.abs(to.cy - from.cy) < CAMERA.pan_min_travel) {
    fail("E_CAMERA_TRAVEL", "pan shorter than the minimum travel", { travel: Math.abs(to.cy - from.cy) });
  }
  const land_s = Math.round(clamp(durationS * 0.55, 0.9, Math.max(0.9, durationS - CAMERA.min_hold_s)) * 1000) / 1000;
  if (land_s < CAMERA.min_window_s) fail("E_CAMERA_WINDOW", "move does not land inside the shot", { land_s, durationS });
  return {
    mode: move,
    from,
    to,
    land_s,
    hold_s: Math.round((durationS - land_s) * 1000) / 1000,
    table: springTable(land_s), // the frozen baked spring, reused
    start_delay: 0,
  };
}

export function cameraStateAt(scene, t) {
  const cam = scene.camera;
  const local = clamp(t - scene.t0 - cam.start_delay, 0, cam.land_s);
  const p = cam.table ? springAt(cam.table, local, cam.land_s) : springProgress(local / cam.land_s);
  return {
    z: cam.from.z + (cam.to.z - cam.from.z) * p,
    cx: cam.from.cx + (cam.to.cx - cam.from.cx) * p,
    cy: cam.from.cy + (cam.to.cy - cam.from.cy) * p,
    p,
  };
}

/** Depth-stratified offset. Text is depth 0 by construction and stays exact. */
export function parallaxTransform(depth, cam) {
  const d = clamp(depth, 0, 1);
  return {
    tx: Math.round(cam.cx * PARALLAX.px * d * 1000) / 1000,
    ty: Math.round(cam.cy * PARALLAX.py * d * 1000) / 1000,
    s: d === 0 ? 1 : Math.round((1 + (cam.z - 1) * d) * 1e6) / 1e6,
  };
}

/* --------------------------------------------------------------- icons */

// 24x24 stroke icons; every one is drawn the same way (pathLength=1, dash) so a
// single animator covers the set.
export const ICONS = Object.freeze({
  document: "M6 3h9l4 4v14H6z M15 3v4h4 M9 12h7 M9 16h5",
  arrow_up: "M12 20V5 M6 11l6-6 6 6",
  arrow_down: "M12 4v15 M6 13l6 6 6-6",
  money: "M4 7h16v10H4z M12 9.5a2.5 2.5 0 100 5 2.5 2.5 0 000-5",
  network: "M6 6a2 2 0 104 0 2 2 0 10-4 0 M14 18a2 2 0 104 0 2 2 0 10-4 0 M8 8l8 8 M17 8h-4",
  clock: "M12 21a9 9 0 100-18 9 9 0 000 18 M12 7v5l3 2",
  scale: "M12 4v16 M6 8h12 M6 8l-3 6h6z M18 8l-3 6h6z",
  camera: "M4 8h4l2-2h4l2 2h4v11H4z M12 17a3.5 3.5 0 100-7 3.5 3.5 0 000 7",
});

export const ICON_MIN_SIZE = 72;
export const ICON_MAX_SIZE = 112;

export function iconStateAt(icon, t) {
  if (!(icon.name in ICONS)) fail("E_ICON_UNKNOWN", "icon is not in the set", { name: icon.name });
  const p = clamp((t - icon.draw_start) / Math.max(0.001, icon.draw_end - icon.draw_start), 0, 1);
  return { progress: p, dash: Math.round((1 - p) * 1e6) / 1e6, opacity: p > 0 ? 1 : 0 };
}

/* --------------------------------------------------------------- scenes */

function sceneTitle(props) {
  return props.title || props.statement || props.headline || null;
}

function buildTextLayers(scene, props, template) {
  const layers = [];
  if (OWNS_TEXT.has(template)) return layers;
  const title = sceneTitle(props);
  const kicker = props.kicker || template;
  const kickerFont = 24;
  const kickerBox = {
    x: FRAME.safe.x,
    y: FRAME.safe.y,
    w: measureText(kicker, kickerFont, { tracking: 2 }).w + 8,
    h: kickerFont * 1.4,
  };
  layers.push({
    id: "kicker", role: "text", text: kicker, fontSize: kickerFont,
    box: kickerBox, depth: 0, opacityStart: scene.t0, opacityEnd: scene.t0 + 0.2,
  });
  if (!title) return layers;

  const maxWidth = 1360;
  const maxLines = 2;
  let fontSize = 48;
  let lines = wrapText(title, maxWidth, fontSize);
  while (lines.length > maxLines && fontSize > 40) {
    fontSize -= 4;
    lines = wrapText(title, maxWidth, fontSize);
  }
  if (lines.length > maxLines) fail("E_TITLE_OVERFLOW", "title does not fit two lines above the minimum size", { title });
  const m = measureText(lines.join("\n"), fontSize, { weight: 700 });
  layers.push({
    id: "title", role: "text", text: lines.join("\n"), fontSize,
    box: { x: FRAME.safe.x, y: FRAME.safe.y + 74, w: m.w, h: m.h }, depth: 0,
    opacityStart: scene.t0 + 0.05, opacityEnd: scene.t0 + 0.25,
  });
  return layers;
}

function buildIconRail(scene, props) {
  if (!props.icons || props.icons.length === 0) return [];
  if (props.icons.length > 6) fail("E_ICON_COUNT", "icon rail carries at most six icons", { count: props.icons.length });
  const size = clamp(props.icon_size || 88, ICON_MIN_SIZE, ICON_MAX_SIZE);
  const gap = 28;
  const n = props.icons.length;
  const totalW = n * size + (n - 1) * gap;
  const y = FRAME.h - FRAME.safe.y - size;
  const x0 = FRAME.safe.x;
  const drawSpan = Math.min(0.7, scene.duration_s * 0.35);
  return props.icons.map((entry, i) => {
    const name = typeof entry === "string" ? entry : entry.name;
    if (!(name in ICONS)) fail("E_ICON_UNKNOWN", "icon is not in the set", { name });
    const start = scene.t0 + (typeof entry === "object" && entry.delay ? entry.delay : 0.1 + i * 0.12);
    return {
      id: `icon-${name}-${i}`, role: "icon", name, size,
      box: { x: x0 + i * (size + gap), y, w: size, h: size },
      depth: 0,
      draw_start: start,
      draw_end: Math.min(scene.t1 - 0.2, start + drawSpan),
      label: typeof entry === "object" ? entry.label || null : null,
      total_w: totalW,
    };
  });
}

function buildNumbers(scene, props, panel) {
  if (!props.compare) return null;
  const cmp = compareNumbers({ ...props.compare, unit: props.compare.unit || props.unit || "NONE" });
  const railX = panel ? Math.min(FRAME.w - FRAME.safe.x - 340, panel.x + panel.w + 60) : FRAME.safe.x;
  const railW = FRAME.w - FRAME.safe.x - railX;
  if (railW < 280) fail("E_NUMBER_UNFIT", "no room beside the number panel for the comparison rail", { railW });

  const rows = [];
  const mk = (id, text, fontSize, weight) => {
    const w = Math.min(railW, measureText(text, fontSize, { weight }).w + 28);
    return { id, text, fontSize, weight, w: Math.ceil(w), h: Math.ceil(fontSize * 1.5) };
  };
  rows.push(mk("cmp-a", `${cmp.label_a} ${cmp.display.a}`, 28, 500));
  rows.push(mk("cmp-delta", cmp.display.delta, 44, 700));
  if (cmp.display.pct) rows.push(mk("cmp-pct", `${cmp.display.pct} vs ${cmp.label_a}`, 24, 500));

  const gap = 32;
  const totalH = rows.reduce((s, r) => s + r.h, 0) + gap * (rows.length - 1);
  let y = Math.round(FRAME.h / 2 - totalH / 2);
  const layers = rows.map((r) => {
    const layer = {
      id: r.id, role: "number", text: r.text, fontSize: r.fontSize, weight: r.weight,
      box: { x: railX, y, w: r.w, h: r.h }, depth: 0,
      opacityStart: scene.t0 + 0.2, opacityEnd: scene.t0 + 0.45,
    };
    y += r.h + gap;
    return layer;
  });
  return { compare: cmp, layers, rail: { x: railX, y: FRAME.safe.y, w: railW, h: FRAME.h - 2 * FRAME.safe.y } };
}

function buildDiagram(scene, props, template) {
  if (!props.document) return null;
  if (template !== VEHICLES.document_to_diagram.template) {
    fail("E_DIAGRAM_VEHICLE", "document-to-diagram rides MoneyFlow2 only", { template });
  }
  const graph = parseDocument(props.document, { title: props.document_title });
  const panel = { x: 200, y: 290, w: 1520, h: 540 };
  const layout = layoutDiagram(graph, panel, { colGap: props.diagram_col_gap ?? 66 });
  const flow = toMoneyFlowProps(graph, layout, props.source || {});
  return { graph, layout, flow, panel };
}

function defaultTransition(prev, next, declared) {
  if (declared) {
    if (!(declared in TRANSITIONS)) fail("E_TRANSITION_UNKNOWN", "unknown transition", { declared });
    return declared;
  }
  if (prev && prev.template === "DocPage" && next === VEHICLES.document_to_diagram.template) return "match-cut";
  return "cut";
}

/**
 * Plan one scene as an event. Returns the scene graph: plates, panels, text,
 * icons, numbers, diagram, camera and transition, plus the event it shows.
 */
export function planScene(shot, ctx = {}) {
  const { shot_id, template, start, end, narration, props = {} } = shot;
  if (!shot_id) fail("E_SHOT_ID", "shot has no shot_id");
  if (!TEMPLATES.includes(template)) fail("E_TEMPLATE_UNKNOWN", "template is outside contracts v2.4", { template });
  const required = REQUIRED_PROPS[template] || [];
  // A document supplies MoneyFlow2's 'source' and 'flow' by derivation; the
  // emitted props are asserted present right after the diagram is laid out.
  const derived = new Set(
    props.document && template === VEHICLES.document_to_diagram.template ? ["source", "flow"] : [],
  );
  for (const key of required) {
    if (derived.has(key)) continue;
    if (props[key] === undefined || props[key] === null) {
      fail("E_CONTRACT_PROPS", "template contract prop missing", { template, prop: key, required });
    }
  }
  const duration_s = typeof shot.duration_s === "number" ? shot.duration_s : Number(end) - Number(start);
  if (!(duration_s >= 1.2)) fail("E_DURATION", "a scene event needs at least 1.2 s", { duration_s });

  const cls = TEMPLATE_CLASS[template];
  const panelBase = CLASS_PANEL[cls] || null;

  const scene = {
    scene_id: shot_id,
    template,
    class: cls,
    vehicle: template,
    t0: Number(start),
    t1: Number(end),
    duration_s,
    event: {
      at: Number(start),
      kind: props.document ? "document_to_diagram" : props.compare ? "number_compare" : "statement",
      label: props.event || narration || "",
    },
    layers: [],
    panel: panelBase,
    camera: null,
    transition: { in: null, out: null, type: null },
    diagram: null,
    numbers: null,
    icons: [],
    guard: null,
  };

  scene.layers.push(...buildTextLayers(scene, props, template));

  if (panelBase) {
    scene.layers.push({ id: "panel", role: "panel", box: { ...panelBase }, depth: 0 });
  }

  const diagram = buildDiagram(scene, props, template);
  if (diagram) {
    if (!diagram.flow || !diagram.flow.flow || !diagram.flow.flow.nodes || !diagram.flow.flow.links) {
      fail("E_CONTRACT_PROPS", "derived flow payload is incomplete", { template });
    }
    if (!diagram.flow.source && !props.source) {
      fail("E_CONTRACT_PROPS", "derived flow payload has no source", { template });
    }
    scene.diagram = diagram;
    scene.panel = diagram.panel;
    const pi = scene.layers.findIndex((l) => l.id === "panel");
    if (pi >= 0) scene.layers[pi].box = { ...diagram.panel };
    else scene.layers.push({ id: "panel", role: "panel", box: { ...diagram.panel }, depth: 0 });
    scene.event.kind = "document_to_diagram";
  }

  const numbers = buildNumbers(scene, props, scene.panel);
  if (numbers) {
    scene.numbers = numbers;
    scene.layers.push(...numbers.layers);
    if (!props.document) scene.event.kind = "number_compare";
  }

  const icons = buildIconRail(scene, props);
  scene.icons = icons.map((i) => ({ name: i.name, draw_start: i.draw_start, draw_end: i.draw_end, box: i.box }));
  scene.layers.push(...icons);

  if (diagram) {
    for (const node of diagram.layout.nodes) {
      scene.layers.push({
        id: `node-${node.id}`, role: "diagram_node", text: node.label, fontSize: node.fontSize,
        box: { x: node.x, y: node.y, w: node.w, h: node.h }, depth: 0,
        opacityStart: scene.t0 + 0.15, opacityEnd: scene.t0 + 0.35,
      });
    }
  }

  // Plates: only where the template already carries a full-frame visual.
  const depthLayers = props.depth_layers || (cls === "photo" || cls === "docpage" ? 2 : 0);
  if (depthLayers > PARALLAX.max_depth_layers) fail("E_PARALLAX_DEPTH", "too many depth layers", { depthLayers });
  for (let i = 0; i < depthLayers; i++) {
    scene.layers.push({
      id: `plate-${i}`, role: "plate",
      depth: Math.round((0.25 + 0.5 * (i / Math.max(1, depthLayers - 1))) * 100) / 100,
      box: { x: 0, y: 0, w: FRAME.w, h: FRAME.h },
      blur: i === 0 ? 0.6 : 0,
      opacityStart: scene.t0, opacityEnd: scene.t0,
    });
  }

  const move = props.camera_move || (cls === "docpage" ? suggestDocMove(props) : "push-in");
  if (!(cls === "docpage") && props.camera_move) {
    if (!VEHICLES.camera.templates.includes(template)) {
      fail("E_CAMERA_VEHICLE", "this template does not carry a camera move", { template });
    }
  }
  scene.camera = cameraPlan(move, duration_s, props.camera || {});

  const prev = ctx.prev || null;
  const type = defaultTransition(prev, template, props.transition);
  if (type === "match-cut" && prev && prev.template !== "DocPage") {
    fail("E_MATCHCUT_UNMOTIVATED", "match-cut needs a document on the outgoing scene", { prev: prev.template });
  }
  scene.transition = { type, dur: TRANSITIONS[type].dur, in: scene.t0, out: scene.t1 };

  if (prev && (scene.t0 - prev.t1) > 0.001) {
    fail("E_SEQUENCE_GAP", "shot starts after the previous one ends", { gap: scene.t0 - prev.t1 });
  }
  scene.guard = auditScene(scene);
  return scene;
}

/** DocPage move assignment (contracts v2.4 guidance), then adjacency rotation. */
export function suggestDocMove(props = {}) {
  const aspect = props.docAspect || 1;
  if (props.dense) return "pull-out";
  if (props.focus && !props.travels) return "push-in";
  if (props.travels) return "pan-zoom";
  if (aspect < 0.75) return "pan-v";
  if (aspect > 1.6) return "pan-h";
  return "push-in";
}

export function planSequence(input) {
  if (!input || !Array.isArray(input.shots) || input.shots.length === 0) {
    fail("E_SEQUENCE_EMPTY", "a sequence needs at least one shot");
  }
  const shots = [...input.shots].sort((a, b) => a.start - b.start);
  const scenes = [];
  let prev = null;
  for (const shot of shots) {
    const scene = planScene(shot, { prev });
    if (prev && prev.template === "DocPage" && scene.template === "DocPage") {
      if (prev.camera.mode === scene.camera.mode) {
        if (!input.rotate_doc_moves) {
          fail("E_ADJACENT_MOVE", "adjacent DocPage shots share a camera move", {
            a: prev.scene_id, b: scene.scene_id, move: scene.camera.mode,
          });
        }
        const order = CAMERA_MOVES;
        const idx = order.indexOf(scene.camera.mode);
        const next = order[(idx + 1) % order.length];
        scene.camera = cameraPlan(next, scene.duration_s, shot.props?.camera || {});
        scene.guard = auditScene(scene);
      }
    }
    scenes.push(scene);
    prev = scene;
  }
  return { version: SCENE_AS_EVENT_VERSION, scenes, audit: auditSequence(scenes) };
}

/* --------------------------------------------------------------- audits */

export function auditScene(scene) {
  const violations = [];
  const checks = [];
  const note = (id, ok, detail = null) => checks.push({ id, ok, detail });
  const push = (code, detail) => violations.push({ code, detail });

  // 1. no overlap among foreground boxes (plates excluded: a full-bleed plate is
  //    a plate, not a collision body). Text-to-text uses the wider reading gap.
  const fg = scene.layers.filter((l) => l.role !== "plate");
  const nodes = fg.filter((l) => l.role === "diagram_node");
  let pairCount = 0;
  for (let i = 0; i < fg.length; i++) {
    for (let j = i + 1; j < fg.length; j++) {
      const a = fg[i];
      const b = fg[j];
      // diagram nodes are children of the panel; panel-vs-node is containment
      if ((a.role === "panel" && b.role === "diagram_node") || (b.role === "panel" && a.role === "diagram_node")) continue;
      const gap = a.role === "text" && b.role === "text" ? FRAME.min_gap * 1.5 : FRAME.min_gap;
      pairCount++;
      if (!boxesClear(a.box, b.box, gap)) {
        push("E_OVERLAP", { a: a.id, b: b.id, gap, area: intersectArea({ ...a.box, w: a.box.w + gap, h: a.box.h + gap }, b.box) });
      }
    }
  }
  // every foreground box must stay inside the safe frame
  for (const l of fg) {
    if (!boxInside(l.box, CONTENT, 0.5)) push("E_OUT_OF_FRAME", { id: l.id, box: l.box });
  }
  // diagram nodes must live inside the panel they belong to
  if (scene.diagram) {
    for (const n of scene.diagram.layout.nodes) {
      if (!boxInside(n, scene.diagram.panel, 1)) push("E_DIAGRAM_OUTSIDE", { node: n.id });
    }
  }
  note("overlap", violations.filter((v) => v.code === "E_OVERLAP").length === 0, { pairs: pairCount, nodes: nodes.length });

  // 2. text never moves: depth 0 and identity transform at every sample
  const textLayers = scene.layers.filter((l) => l.role === "text" || l.role === "number" || l.role === "diagram_node" || l.role === "icon");
  let textMoved = false;
  for (const t of sampleTimes(scene, 6)) {
    const cam = cameraStateAt(scene, t);
    for (const l of textLayers) {
      const tr = parallaxTransform(l.depth, cam);
      if (tr.tx !== 0 || tr.ty !== 0 || tr.s !== 1) textMoved = true;
    }
  }
  if (textMoved) push("E_TEXT_DEPTH", "a foreground layer was transformed by the camera");
  if (textLayers.some((l) => l.depth !== 0)) push("E_TEXT_DEPTH", "foreground layer declared a non-zero depth");
  note("text_locked", !textMoved, { layers: textLayers.length });

  // 3. camera lands inside the shot and holds
  if (scene.camera.land_s + scene.camera.start_delay > scene.duration_s) {
    push("E_CAMERA_WINDOW", { land_s: scene.camera.land_s, duration_s: scene.duration_s });
  }
  if (scene.camera.hold_s < CAMERA.min_hold_s - 0.001) push("E_CAMERA_HOLD", { hold_s: scene.camera.hold_s });
  note("camera_window", !violations.some((v) => v.code.startsWith("E_CAMERA")), {
    move: scene.camera.mode, land_s: scene.camera.land_s, hold_s: scene.camera.hold_s,
  });

  // 4. icons draw inside their own window and land before the cut
  for (const icon of scene.icons) {
    if (icon.draw_start < scene.t0 || icon.draw_end > scene.t1) push("E_ICON_WINDOW", { icon: icon.name });
    if (icon.draw_end <= icon.draw_start) push("E_ICON_WINDOW", { icon: icon.name, reason: "empty draw window" });
    if (!boxInside(icon.box, CONTENT, 0.5)) push("E_OUT_OF_FRAME", { id: icon.name });
  }
  note("icons", scene.icons.length === 0 || !violations.some((v) => v.code === "E_ICON_WINDOW"), { count: scene.icons.length });

  // 5. numbers: the displayed delta must equal the computed one
  if (scene.numbers) {
    const cmp = scene.numbers.compare;
    const recomputed = compareNumbers({ a: cmp.a, b: cmp.b, unit: cmp.unit, label_a: cmp.label_a, label_b: cmp.label_b });
    if (recomputed.display.delta !== cmp.display.delta || recomputed.display.pct !== cmp.display.pct) {
      push("E_NUMBER_DRIFT", { displayed: cmp.display, recomputed: recomputed.display });
    }
    if (cmp.direction === "flat" && scene.icons.some((i) => i.name === "arrow_up")) {
      push("E_NUMBER_CONTRADICTION", "flat comparison carries a rising arrow");
    }
    note("numbers", !violations.some((v) => v.code === "E_NUMBER_DRIFT" || v.code === "E_NUMBER_CONTRADICTION"), {
      delta: cmp.display.delta, pct: cmp.display.pct,
    });
  }

  // 6. transition seam
  if (!(scene.transition.type in TRANSITIONS)) push("E_TRANSITION_UNKNOWN", { type: scene.transition.type });
  note("transition", !violations.some((v) => v.code === "E_TRANSITION_UNKNOWN"), { type: scene.transition.type });

  return { ok: violations.length === 0, checks, violations, pairs: pairCount };
}

function sampleTimes(scene, n) {
  const out = [];
  for (let i = 0; i <= n; i++) out.push(scene.t0 + ((scene.t1 - scene.t0) * i) / n);
  return out;
}

export function auditSequence(scenes) {
  const violations = [];
  for (const s of scenes) {
    if (!s.guard.ok) violations.push({ scene: s.scene_id, codes: s.guard.violations.map((v) => v.code) });
  }
  for (let i = 1; i < scenes.length; i++) {
    const a = scenes[i - 1];
    const b = scenes[i];
    if (Math.abs(b.t0 - a.t1) > 0.001) violations.push({ seam: `${a.scene_id}->${b.scene_id}`, code: "E_SEQUENCE_GAP" });
    if (a.template === "DocPage" && b.template === "DocPage" && a.camera.mode === b.camera.mode) {
      violations.push({ seam: `${a.scene_id}->${b.scene_id}`, code: "E_ADJACENT_MOVE" });
    }
    if (a.transition.type === "crossfade" && b.transition.type === "crossfade") {
      violations.push({ seam: `${a.scene_id}->${b.scene_id}`, code: "E_DOUBLE_CROSSFADE" });
    }
    if (a.transition.type === "whip" && a.duration_s < 1.2) {
      violations.push({ scene: a.scene_id, code: "E_WHIP_TOO_SHORT" });
    }
  }
  const kinds = [...new Set(scenes.map((s) => s.event.kind))];
  return {
    ok: violations.length === 0,
    violations,
    scenes: scenes.length,
    duration_s: Math.round((scenes[scenes.length - 1].t1 - scenes[0].t0) * 1000) / 1000,
    event_kinds: kinds,
    min_gap_px: minGap(scenes),
  };
}

function minGap(scenes) {
  let min = Infinity;
  for (const s of scenes) {
    const fg = s.layers.filter((l) => l.role !== "plate");
    for (let i = 0; i < fg.length; i++) {
      for (let j = i + 1; j < fg.length; j++) {
        const a = fg[i].box;
        const b = fg[j].box;
        const dx = Math.max(0, Math.max(a.x - (b.x + b.w), b.x - (a.x + a.w)));
        const dy = Math.max(0, Math.max(a.y - (b.y + b.h), b.y - (a.y + a.h)));
        min = Math.min(min, Math.round(Math.hypot(dx, dy)));
      }
    }
  }
  return Number.isFinite(min) ? min : null;
}

/* ------------------------------------------------------------- rendering */

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

export function renderSceneSvg(scene, t, opts = {}) {
  const cam = cameraStateAt(scene, t);
  const parts = [];
  parts.push(`<rect width="${FRAME.w}" height="${FRAME.h}" fill="${opts.bg || "#101014"}"/>`);

  for (const layer of scene.layers.filter((l) => l.role === "plate")) {
    const tr = parallaxTransform(layer.depth, cam);
    parts.push(
      `<g opacity="${0.55 - layer.depth * 0.2}" transform="translate(${FRAME.w / 2} ${FRAME.h / 2}) translate(${tr.tx} ${tr.ty}) scale(${tr.s}) translate(${-FRAME.w / 2} ${-FRAME.h / 2})">` +
        `<rect x="-40" y="-40" width="${FRAME.w + 80}" height="${FRAME.h + 80}" fill="#2a3038"/>` +
        `<rect x="${160 + layer.depth * 240}" y="${120 + layer.depth * 160}" width="${FRAME.w - 320}" height="${FRAME.h - 240}" fill="#333a44"/>` +
        `</g>`,
    );
  }

  if (scene.panel) {
    parts.push(`<rect x="${scene.panel.x}" y="${scene.panel.y}" width="${scene.panel.w}" height="${scene.panel.h}" rx="18" fill="#171b22" stroke="#2e3642"/>`);
  }

  if (scene.diagram) {
    const byId = new Map(scene.diagram.layout.nodes.map((n) => [n.id, n]));
    for (const e of scene.diagram.layout.edges) {
      const a = byId.get(e.from);
      const b = byId.get(e.to);
      if (!a || !b) continue;
      const x1 = a.x + a.w;
      const y1 = a.y + a.h / 2;
      const x2 = b.x;
      const y2 = b.y + b.h / 2;
      const mx = (x1 + x2) / 2;
      parts.push(`<path d="M${x1} ${y1} C${mx} ${y1} ${mx} ${y2} ${x2} ${y2}" fill="none" stroke="#4b8bf5" stroke-width="3" opacity="0.9"/>`);
      if (e.label) {
        parts.push(`<text x="${mx}" y="${(y1 + y2) / 2 - 10}" fill="#9fb6d8" font-size="20" text-anchor="middle" font-family="Georgia,serif">${esc(e.label)}</text>`);
      }
    }
    for (const n of scene.diagram.layout.nodes) {
      parts.push(`<rect x="${n.x}" y="${n.y}" width="${n.w}" height="${n.h}" rx="12" fill="#1d2430" stroke="#3d4a5c"/>`);
      const words = n.lines || wrapText(n.label, n.w - 24, n.fontSize);
      const lineH = n.fontSize * 1.18;
      const y0 = n.y + n.h / 2 - ((words.length - 1) * lineH) / 2;
      words.forEach((w, i) => {
        parts.push(`<text x="${n.x + n.w / 2}" y="${y0 + i * lineH}" fill="#e8eef7" font-size="${n.fontSize}" text-anchor="middle" dominant-baseline="middle" font-family="Georgia,serif">${esc(w)}</text>`);
      });
    }
  }

  for (const l of scene.layers.filter((x) => x.role === "text" || x.role === "number")) {
    const op = t >= l.opacityStart ? 1 : 0;
    const font = l.role === "text" && l.id === "title" ? 700 : l.weight || 500;
    const lines = String(l.text).split("\n");
    lines.forEach((line, i) => {
      const y = l.box.y + l.fontSize * 0.92 + i * l.fontSize * 1.18;
      parts.push(`<text x="${l.box.x}" y="${y}" fill="${l.role === "number" ? "#8fb7ff" : "#f2f5f9"}" font-size="${l.fontSize}" font-weight="${font}" opacity="${op}" font-family="Georgia,serif">${esc(line)}</text>`);
    });
  }

  for (const icon of scene.layers.filter((x) => x.role === "icon")) {
    const st = iconStateAt(icon, t);
    const d = ICONS[icon.name];
    const scale = icon.size / 24;
    parts.push(
      `<g transform="translate(${icon.box.x} ${icon.box.y}) scale(${scale})" opacity="${st.opacity}">` +
        `<path d="${d}" fill="none" stroke="#e8eef7" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="${st.dash}"/>` +
        `</g>`,
    );
  }

  return `<svg xmlns="http://www.w3.org/2000/svg" width="${FRAME.w}" height="${FRAME.h}" viewBox="0 0 ${FRAME.w} ${FRAME.h}">${parts.join("")}</svg>`;
}
