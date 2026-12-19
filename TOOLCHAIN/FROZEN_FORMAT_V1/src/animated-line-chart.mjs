// AnimatedLineChart — admitted to the library under the v2.12
// template-expansion rules (first candidate; lab-proven in the
// E13 chart lab, 86/86 lab gates, then admitted additively: this
// file is NEW, no existing template's code is touched).
//
// What it is: a time-true line chart. X positions are
// proportional to the data's own x values (years), the y axis is
// zero-anchored and nice-rounded with readable tick labels, and
// the draw front sweeps x at a CONSTANT rate (no spring — the
// frozen LineChart's arc-length spring walk is the dishonesty
// this template exists to remove). A point may carry
// value: null — a GAP: the line is never interpolated across it.
// A point may declare breakFromPrevious {kind, note}: that
// segment draws dashed with its note on screen (a re-denomination
// is not growth). Every plotted value is bound to a claim-ledger
// id (point.claim); the claim gate verifies the binding, the
// builder requires its presence.
//
// Strict grammar: the chart object declares exactly
// {points, reveal, out, unit} and a point exactly {x, label,
// value, valueText, claim, breakFromPrevious}. An `axis` key —
// any axis override — is rejected by name: the axis is derived
// (zero-anchored, fixed at frame 0), never declared. Motion is
// the draw only: the geometry reports exactly 2 moving objects
// (the line front and its dot) against the contract cap of 4.
//
// Factory pattern (the lab core's zero-layout-import design,
// kept): measureText / LimitError / chartLabel live in
// layout.mjs, which imports this module — they are injected so
// there is no import cycle. Palette, marker geometry, font
// metrics and the value<->valueText binding are the library's
// own modules, imported directly (one definition, no drift).
import { FONT_METRICS } from './font-metrics.mjs';
import { CH, MARKER_GEOMETRY, markerReach } from './chart.mjs';
import { valueTextConsistent } from './format.mjs';

const r2 = (x) => Math.round(x * 100) / 100;

const CHART_KEYS = new Set(['points', 'reveal', 'out', 'unit', 'reference']);
const POINT_KEYS = new Set(['x', 'label', 'value', 'valueText', 'claim', 'breakFromPrevious']);
const BREAK_KEYS = new Set(['kind', 'note']);
// The frozen scaffold owns the backdrop props (focal / camera)
// for every chart template; the strict grammar governs the
// chart DATA keys above, where the override risk lives.
// v2.12 re-landing (2026-12-03, friction 258): 'band_none' is
// admitted alongside the declared props. The validator's F4
// document-content policy REQUIRES a document-class asset in
// any non-DocPage template to declare props.band_none, while
// this strict grammar rejected it — no shotlist could satisfy
// both for a document-backed chart (proven on episode/e13,
// E13_45 over doc-frbny-reserves, where the fix was first
// applied; the original admission goldens carry photo
// backings, so the two checks never fired together).
// band_none is a declaration, not a visual prop; the builder
// below ignores it. The contract records the admission
// (contracts.json: band_none_declaration), and the
// G-AnimatedLineChart-Doc golden exercises the pair.
const PROP_KEYS = new Set(['source', 'title', 'caption', 'chart', 'focal', 'camera', 'band_none']);

export function createAnimatedLineChartBuilder({ measureText, LimitError, chartLabel }) {
  function fail(shot, msg) {
    throw new LimitError(`${shot.shot_id}: AnimatedLineChart ${msg}`);
  }

  function niceCeil(v) {
    if (v <= 0) return 0;
    const m = 10 ** Math.floor(Math.log10(v));
    for (const k of [1, 2, 2.5, 5, 10]) if (v <= k * m) return k * m;
    return 10 * m;
  }
  function niceFloor(v) {
    if (v >= 0) return 0;
    return -niceCeil(-v);
  }
  function tickStep(range) {
    const raw = range / 5;
    const m = 10 ** Math.floor(Math.log10(raw));
    for (const k of [1, 2, 2.5, 5, 10]) {
      const step = k * m;
      const n = range / step;
      if (n <= 6 && n >= 2) return step;
    }
    return 10 * m;
  }
  const tickText = (v, unit) => {
    const t = Number.isInteger(v)
      ? Math.abs(v) >= 1000
        ? v.toLocaleString('en-US')
        : String(v)
      : String(Math.round(v * 100) / 100);
    return unit ? `${unit}${t}` : t;
  };

  function buildAnimatedLineChart(shot, ctx, plot, L) {
    const { s } = ctx;
    const props = shot.props ?? {};
    for (const k of Object.keys(props)) {
      if (!PROP_KEYS.has(k)) fail(shot, `undeclared prop ${JSON.stringify(k)} — strict grammar (the contract declares source/title/caption/chart only)`);
    }
    if (typeof props.source !== 'string' || !props.source.trim()) {
      fail(shot, 'chart credit renders from props.source (the data source) — declare it');
    }
    const chart = props.chart;
    if (!chart || typeof chart !== 'object') fail(shot, 'requires props.chart');
    for (const k of Object.keys(chart)) {
      if (!CHART_KEYS.has(k)) {
        fail(shot, `undeclared chart key ${JSON.stringify(k)} — strict grammar: the axis is derived (zero-anchored, fixed at frame 0) and motion is the draw only; an axis override or extra motion is outside the contract`);
      }
    }

    // Window discipline: the scaffold's chartWindow has already
    // enforced reveal/out and the global hold floor; the
    // expansion contract adds the final-state hold (the completed
    // chart must rest >= min_final_hold_s, spoken figure lands
    // during the hold).
    const [rs, re] = chart.reveal ?? [];
    const out = chart.out;
    if (out - re < L.min_final_hold_s - 1e-6) {
      fail(shot, `final state holds ${r2(out - re)}s < ${L.min_final_hold_s}s — the completed chart must rest (expansion gate: final state holds >= 2s, the spoken figure lands during the hold)`);
    }

    // Points: grammar + envelopes.
    const ptsIn = chart.points;
    if (!Array.isArray(ptsIn) || ptsIn.length < L.min_points) {
      fail(shot, `needs at least ${L.min_points} points — a two-point line is a slope, not a series (got ${Array.isArray(ptsIn) ? ptsIn.length : 'none'})`);
    }
    if (ptsIn.length > L.max_points) {
      fail(shot, `needs at most ${L.max_points} points (got ${ptsIn.length}) — thin the series; beyond this the axis labels cannot stay legible`);
    }
    let prevX = -Infinity;
    ptsIn.forEach((p, i) => {
      if (!p || typeof p !== 'object') fail(shot, `point ${i} is not an object`);
      for (const k of Object.keys(p)) {
        if (!POINT_KEYS.has(k)) fail(shot, `point ${i}: undeclared key ${JSON.stringify(k)} — strict grammar`);
      }
      if (typeof p.x !== 'number' || !Number.isFinite(p.x)) fail(shot, `point ${i} x must be a finite number`);
      if (p.x <= prevX) fail(shot, `point ${i} x=${p.x} is not strictly increasing`);
      prevX = p.x;
      if (p.label !== null && p.label !== undefined) {
        if (typeof p.label !== 'string' || !p.label) fail(shot, `point ${i} label must be a non-empty string or null`);
        if (p.label.length > L.label_max_chars) fail(shot, `point ${i} label over ${L.label_max_chars} chars`);
      }
      if (p.value !== null && (typeof p.value !== 'number' || !Number.isFinite(p.value))) {
        fail(shot, `point ${i} value must be a finite number or null (a gap)`);
      }
      if (p.value !== null && p.value !== undefined) {
        if (typeof p.claim !== 'string' || !p.claim) {
          fail(shot, `point ${i} carries a value but no claim id — every plotted value is bound to a claim-ledger id`);
        }
        if (p.valueText !== undefined) {
          if (typeof p.valueText !== 'string' || p.valueText.length > L.value_max_chars) {
            fail(shot, `point ${i} valueText over ${L.value_max_chars} chars`);
          }
          if (!valueTextConsistent(p.value, p.valueText)) {
            fail(shot, `point ${i} valueText ${JSON.stringify(p.valueText)} does not render its value ${p.value} (value<->valueText binding)`);
          }
        }
      }
      if (p.breakFromPrevious !== undefined) {
        const b = p.breakFromPrevious;
        if (!b || typeof b !== 'object') fail(shot, `point ${i} breakFromPrevious must be an object`);
        for (const k of Object.keys(b)) {
          if (!BREAK_KEYS.has(k)) fail(shot, `point ${i} breakFromPrevious: undeclared key ${JSON.stringify(k)}`);
        }
        if (typeof b.note !== 'string' || !b.note || b.note.length > L.note_max_chars) {
          fail(shot, `point ${i} break note must be 1..${L.note_max_chars} chars`);
        }
        if (i === 0) fail(shot, 'point 0 cannot declare breakFromPrevious — there is no previous segment');
        if (p.value === null || ptsIn[i - 1].value === null) {
          fail(shot, `point ${i} breakFromPrevious spans a gap — a break annotates a drawn segment`);
        }
      }
    });
    if (ptsIn[0].label == null) fail(shot, 'the first point must carry an axis label');
    if (ptsIn[ptsIn.length - 1].label == null) fail(shot, 'the last point must carry an axis label');

    const solid = ptsIn.map((p, i) => ({ p, i })).filter(({ p }) => p.value !== null && p.value !== undefined);
    if (solid.length < 2) fail(shot, 'fewer than two non-gap points — nothing to draw');
    let hasSegment = false;
    for (let i = 1; i < ptsIn.length; i++) {
      if (ptsIn[i].value !== null && ptsIn[i - 1].value !== null) { hasSegment = true; break; }
    }
    if (!hasSegment) fail(shot, 'no drawable segment — every non-gap point is isolated by gaps');

    const values = solid.map(({ p }) => p.value);
    const minV = Math.min(...values);
    const maxV = Math.max(...values);
    if (maxV === minV) fail(shot, 'a flat series says nothing — use NumberCard');
    const peak = solid[values.indexOf(maxV)];
    for (const { p, i } of [solid[0], peak, solid[solid.length - 1]]) {
      if (!p.valueText) fail(shot, `point ${i} (first/peak/last) needs a valueText callout`);
    }

    // Geometry. The plot box is the scaffold's (same plate the
    // family uses); inside it the lab candidate's layout runs
    // unchanged: two stagger rows of axis labels reserved below
    // the axis, callout headroom above.
    const labelSize = L.label_font_px_at_1080 * s;
    const valueSize = L.value_font_px_at_1080 * s;
    const tickSize = 20 * s;
    const labelH = labelSize * FONT_METRICS.garamond400.line_height;
    const valueH = valueSize * FONT_METRICS.garamond700.line_height;
    const rowGap = 2 * s;
    const labelBlockH = 2 * labelH + rowGap + 8 * s;
    const axisBaseY = plot.y + plot.h - labelBlockH;
    const topY = plot.y + valueH + 12 * s;
    const padX = 14 * s;

    // HONEST AXIS: zero-anchored, nice-rounded, computed once.
    const lo = niceFloor(minV);
    const hi = niceCeil(maxV);
    const xMin = ptsIn[0].x;
    const xMax = ptsIn[ptsIn.length - 1].x;

    // v2.12 re-landing (2026-12-03; first applied on
    // episode/e13, cold-review fix round 1, finding A3): the
    // scaffold leaves the plot only 36*s inside the chart
    // plate, but the renderer end-anchors each y tick label at
    // plot.x - 10 (fixed px) — a wide label ("$M20,000", 83 px
    // at 1080p) extends past the plate's left edge onto the
    // bright backdrop (E13_45: label left edge 57 px outside
    // the plate; E13_33 crosses by 3 px). Inset the plot's
    // left edge by the widest tick label so every label lands
    // fully inside the plate with an 8*s margin, at any
    // resolution (the width is measured at this build's own
    // resolution, so 1080p and 540p each get their correct
    // inset).
    const tickStep0 = tickStep(hi - lo);
    let maxTickW = 0;
    for (let v = lo; v <= hi + 1e-9; v = r2(v + tickStep0)) {
      maxTickW = Math.max(maxTickW, measureText(tickText(v, chart.unit ?? ''), 'garamond400', tickSize));
    }
    const tickInset = Math.max(0, r2(maxTickW + 10 + 8 * s - 36 * s));
    const plotBox = tickInset > 0
      ? { x: r2(plot.x + tickInset), y: plot.y, w: r2(plot.w - tickInset), h: plot.h }
      : plot;

    const px = (x) => r2(plotBox.x + padX + ((x - xMin) / (xMax - xMin)) * (plotBox.w - 2 * padX));
    const py = (v) => r2(axisBaseY - ((v - lo) / (hi - lo)) * (axisBaseY - topY));

    const points = ptsIn.map((p, i) => ({
      i, x: p.x, value: p.value ?? null, claim: p.claim ?? null,
      label: p.label ?? null, valueText: p.valueText ?? null,
      gap: p.value === null || p.value === undefined,
      cx: px(p.x), cy: p.value === null || p.value === undefined ? null : py(p.value),
      breakFromPrevious: p.breakFromPrevious
        ? { kind: p.breakFromPrevious.kind ?? 'break', note: p.breakFromPrevious.note }
        : null,
    }));

    // Subpaths: maximal runs of adjacent non-gap points. A
    // segment never spans a gap, by construction.
    const subpaths = [];
    let run = [];
    for (const pt of points) {
      if (pt.gap) { if (run.length) subpaths.push(run); run = []; }
      else run.push(pt.i);
    }
    if (run.length) subpaths.push(run);
    const segments = [];
    for (const sp of subpaths) {
      for (let k = 1; k < sp.length; k++) {
        const a = points[sp[k - 1]];
        const b = points[sp[k]];
        segments.push({
          from: sp[k - 1], to: sp[k], broken: !!b.breakFromPrevious,
          x1: a.cx, y1: a.cy, x2: b.cx, y2: b.cy,
        });
      }
    }

    // Axis labels: greedy two-row stagger, fail closed.
    const CLEAR = 4 * s;
    const rows = [[], []];
    const labels = [];
    for (const pt of points) {
      if (pt.label === null) continue;
      const w = measureText(pt.label, 'garamond400', labelSize);
      let x = pt.cx - w / 2;
      x = Math.max(plotBox.x, Math.min(plotBox.x + plotBox.w - w, x));
      let placed = null;
      for (let row = 0; row < 2 && !placed; row++) {
        const clash = rows[row].some((o) => !(x + w + CLEAR <= o.x || o.x + o.w + CLEAR <= x));
        if (!clash) placed = { row, x };
      }
      if (!placed) {
        fail(shot, `axis label ${JSON.stringify(pt.label)} (point ${pt.i}) fits neither stagger row — thin the series or shorten labels`);
      }
      const rec = chartLabel(pt.label, placed.x, axisBaseY + 8 * s + placed.row * (labelH + rowGap),
        w, 'garamond400', labelSize, CH.muted, 'left', 'axis-label');
      rec.point = pt.i;
      rec.row = placed.row;
      rows[placed.row].push({ x: rec.x, w: rec.w });
      labels.push(rec);
    }

    // Callouts: the frozen placement discipline (above / below /
    // beside-outward; inside the plot; clear of every disc, the
    // axis labels and earlier callouts), fail closed.
    const CALLOUT_CLEAR = 4;
    const lastSolid = solid[solid.length - 1].i;
    const discs = points.filter((p) => !p.gap).map((p) => ({
      x: p.cx, y: p.cy, r: markerReach(p.i === lastSolid), point: p.i,
    }));
    const hitsDisc = (x, y, w, h) => discs.some((d) => !(
      x + w + CALLOUT_CLEAR <= d.x - d.r + 0.01 || d.x + d.r + CALLOUT_CLEAR <= x + 0.01
      || y + h + CALLOUT_CLEAR <= d.y - d.r + 0.01 || d.y + d.r + CALLOUT_CLEAR <= y + 0.01));
    const hitsLabel = (x, y, w, h) => labels.some((lab) => !(
      x + w + CALLOUT_CLEAR <= lab.x + 0.01 || lab.x + lab.w + CALLOUT_CLEAR <= x + 0.01
      || y + h + CALLOUT_CLEAR <= lab.y + 0.01 || lab.y + lab.h + CALLOUT_CLEAR <= y + 0.01));
    const callouts = [];
    const hitsCallout = (x, y, w, h) => callouts.some((c) => !(
      x + w + CALLOUT_CLEAR <= c.x + 0.01 || c.x + c.w + CALLOUT_CLEAR <= x + 0.01
      || y + h + CALLOUT_CLEAR <= c.y + 0.01 || c.y + c.h + CALLOUT_CLEAR <= y + 0.01));
    const calloutIdx = [...new Set([solid[0].i, peak.i, lastSolid,
      ...points.filter((p) => p.valueText && !p.gap).map((p) => p.i)])].sort((a, b) => a - b);
    for (const i of calloutIdx) {
      const pt = points[i];
      const vt = pt.valueText;
      if (!vt) continue;
      const vw = measureText(vt, 'garamond700', valueSize);
      const discR = markerReach(i === lastSolid);
      const gap = discR + CALLOUT_CLEAR;
      const centeredX = Math.max(plotBox.x, Math.min(plotBox.x + plotBox.w - vw, pt.cx - vw / 2));
      const sideX = i === solid[0].i ? pt.cx + gap : pt.cx - gap - vw;
      const candidates = [
        { x: centeredX, y: pt.cy - gap - valueH },
        { x: centeredX, y: pt.cy + gap },
        { x: sideX, y: pt.cy - valueH / 2 },
      ];
      const inside = (b) => b.x >= plotBox.x - 0.01 && b.y >= plotBox.y - 0.01
        && b.x + vw <= plotBox.x + plotBox.w + 0.01 && b.y + valueH <= plotBox.y + plotBox.h + 0.01;
      const pick = candidates.find((b) => inside(b)
        && !hitsDisc(b.x, b.y, vw, valueH) && !hitsLabel(b.x, b.y, vw, valueH)
        && !hitsCallout(b.x, b.y, vw, valueH));
      if (!pick) fail(shot, `callout ${JSON.stringify(vt)} (point ${i}) cannot be placed clear of its marker inside the plot`);
      const rec = chartLabel(vt, pick.x, pick.y, vw, 'garamond700', valueSize, CH.ink, 'left', 'value-callout');
      rec.point = i;
      callouts.push(rec);
    }

    // Break annotations: above/below the break segment, clear of
    // discs, labels and callouts; fail closed.
    const notes = [];
    for (const seg of segments) {
      if (!seg.broken) continue;
      const a = points[seg.from];
      const b = points[seg.to];
      const note = b.breakFromPrevious.note;
      const nw = measureText(note, 'garamond400', labelSize);
      const midX = (a.cx + b.cx) / 2;
      const x0 = Math.max(plotBox.x, Math.min(plotBox.x + plotBox.w - nw, midX - nw / 2));
      const candidates = [
        { x: x0, y: Math.min(a.cy, b.cy) - 14 * s - labelH },
        { x: x0, y: Math.max(a.cy, b.cy) + 14 * s },
        { x: Math.max(plotBox.x, Math.min(plotBox.x + plotBox.w - nw, a.cx - nw / 2)), y: a.cy - 14 * s - labelH },
        { x: Math.max(plotBox.x, Math.min(plotBox.x + plotBox.w - nw, b.cx - nw / 2)), y: b.cy + 14 * s },
      ];
      const inside = (c) => c.x >= plotBox.x - 0.01 && c.y >= plotBox.y - 0.01
        && c.x + nw <= plotBox.x + plotBox.w + 0.01 && c.y + labelH <= axisBaseY + 0.01;
      const hitsNote = (x, y, w, h) => notes.some((n) => !(
        x + w + CALLOUT_CLEAR <= n.x + 0.01 || n.x + n.w + CALLOUT_CLEAR <= x + 0.01
        || y + h + CALLOUT_CLEAR <= n.y + 0.01 || n.y + n.h + CALLOUT_CLEAR <= y + 0.01));
      const pick = candidates.find((c) => inside(c)
        && !hitsDisc(c.x, c.y, nw, labelH) && !hitsLabel(c.x, c.y, nw, labelH)
        && !hitsCallout(c.x, c.y, nw, labelH) && !hitsNote(c.x, c.y, nw, labelH));
      if (!pick) fail(shot, `break note ${JSON.stringify(note)} cannot be placed clear inside the plot — shorten the note`);
      const rec = chartLabel(note, pick.x, pick.y, nw, 'garamond400', labelSize, CH.muted, 'left', 'chart-note');
      rec.segmentTo = seg.to;
      rec.atCx = b.cx;
      notes.push(rec);
    }

    // Y ticks: labels exist (the visible difference from the
    // frozen line family — declared for admission).
    const step = tickStep(hi - lo);
    const ticks = [];
    for (let v = lo; v <= hi + 1e-9; v = r2(v + step)) {
      const text = tickText(v, chart.unit ?? '');
      ticks.push({
        value: v, y: py(v), text,
        w: r2(measureText(text, 'garamond400', tickSize)),
      });
    }
    const zeroY = lo < 0 ? py(0) : null;
    // Optional flat reference (e.g. statutory price on a market
    // chart): dashed line at its true axis height + label.
    let reference = null;
    if (chart.reference !== undefined) {
      const r = chart.reference;
      if (!r || typeof r.value !== 'number' || !Number.isFinite(r.value)
          || typeof r.label !== 'string' || !r.label
          || typeof r.claim !== 'string' || !r.claim) {
        fail(shot, 'chart.reference needs {value, label, claim}');
      }
      reference = { value: r.value, label: r.label, claim: r.claim, y: r2(py(r.value)) };
    }

    return {
      kind: 'animatedline',
      plot: plotBox, axisBaseY: r2(axisBaseY), topY: r2(topY), padX: r2(padX),
      domain: { lo, hi }, xMin, xMax,
      ticks, tickSize: r2(tickSize),
      zeroY: zeroY === null ? null : r2(zeroY), reference,
      points, subpaths, segments, labels, callouts, notes,
      fonts: { labelSize: r2(labelSize), valueSize: r2(valueSize) },
      motion: { movers: ['line', 'dot'], moving_objects: 2 },
      marker: MARKER_GEOMETRY,
    };
  }

  return { buildAnimatedLineChart };
}

// The reveal front at draw progress u in [0, 1]: pure and
// deterministic — the renderer paints exactly what this returns
// and the admission gates sample it. Returns drawn SEGMENTS
// (never subpaths), so a break segment keeps its identity — and
// its dash — at every partial length, and no returned segment
// can ever span a gap. The front sweeps DATA-x at a constant
// rate: u maps linearly onto [xMin, xMax]; there is no spring.
export function frontAt(geom, u) {
  const uu = Math.min(1, Math.max(0, u));
  const frontXData = geom.xMin + uu * (geom.xMax - geom.xMin);
  const drawnSegments = [];
  let dot = null;
  const visiblePoints = [];
  for (const pt of geom.points) {
    if (!pt.gap && pt.x <= frontXData + 1e-9) visiblePoints.push(pt.i);
  }
  for (const seg of geom.segments) {
    const a = geom.points[seg.from];
    const b = geom.points[seg.to];
    if (a.x > frontXData + 1e-9) continue;
    if (b.x <= frontXData + 1e-9) {
      drawnSegments.push({ from: seg.from, to: seg.to, broken: seg.broken, pts: [[a.cx, a.cy], [b.cx, b.cy]] });
      dot = [b.cx, b.cy];
    } else if (a.x < frontXData) {
      const f = (frontXData - a.x) / (b.x - a.x);
      const vx = r2(a.cx + (b.cx - a.cx) * f);
      const vy = r2(a.cy + (b.cy - a.cy) * f);
      drawnSegments.push({ from: seg.from, to: seg.to, broken: seg.broken, pts: [[a.cx, a.cy], [vx, vy]], partial: true });
      dot = [vx, vy];
    }
  }
  // An isolated non-gap point (a run of one between gaps) has no
  // segment; it appears as a marker only, and the dot rests on
  // it while the front crosses the following gap.
  const inSegment = new Set(geom.segments.flatMap((sg) => [sg.from, sg.to]));
  for (const pt of geom.points) {
    if (!pt.gap && !inSegment.has(pt.i) && pt.x <= frontXData + 1e-9) {
      const later = drawnSegments.some((sg) => geom.points[sg.to].x > pt.x);
      if (!later) dot = [pt.cx, pt.cy];
    }
  }
  return {
    u: Math.round(uu * 10000) / 10000,
    frontXData: Math.round(frontXData * 10000) / 10000,
    drawnSegments, dot, visiblePoints,
    visibleCallouts: geom.callouts.filter((c) => geom.points[c.point].x <= frontXData + 1e-9).map((c) => c.point),
    visibleNotes: geom.notes.filter((n) => geom.points[n.segmentTo].x <= frontXData + 1e-9).map((n) => n.segmentTo),
  };
}
