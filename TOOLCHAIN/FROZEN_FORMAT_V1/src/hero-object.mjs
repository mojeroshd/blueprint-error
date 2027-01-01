// HeroObject — the reusable "hero object" template (owner order
// 2026-12-30, PR #2 of the visual-quality programme). Admitted
// additively under the template-expansion rules: this file is
// NEW; layout.mjs only registers, dispatches and paints it.
//
// One template, two kinds of hero object, chosen by
// props.chart.kind:
//
//   cross_section — a 2.5D structural member (i_beam | box |
//     slab | eyebar profile on its end face) that walks a
//     failure progression in canonical order:
//       load -> stress -> crack -> failure
//     (any strictly increasing subset, 2..4 stages). Load
//     arrows press on the top face, a stress field heats the
//     front face at the weak point, a crack climbs from the
//     tension face, and at failure the member splits and the
//     far piece drops about the crack hinge. Blueprint Error's
//     primary hero.
//
//   ledger — a 2.5D "Living Ledger": an open account book with
//     2..4 account columns; each entry (1..5) is written as a
//     row at its own beat while a money-flow arc carries a
//     pulse from the paying account to the receiving one, where
//     the entry's amount lands. Kit Builder's primary hero.
//
// Honesty rules (the chart family's): every number on screen is
// a declared value + valueText + claim id (assertValueText
// grammar via format.mjs valueTextConsistent); no running
// balance or derived figure is ever invented. Stage / entry
// beats are shot-local seconds inside the chart's reveal
// window; the completed object rests >= min_final_hold_s.
//
// Strict grammar: undeclared keys are refused by name.
// Factory pattern (as animated-line-chart.mjs): measureText /
// LimitError / chartLabel are injected by layout.mjs, so there
// is no import cycle.
import { FONT_METRICS } from './font-metrics.mjs';
import { CH } from './chart.mjs';
import { valueTextConsistent } from './format.mjs';

const r2 = (x) => Math.round(x * 100) / 100;

export const HERO_KINDS = ['cross_section', 'ledger'];
export const HERO_PHASES = ['load', 'stress', 'crack', 'failure'];
export const HERO_PROFILES = ['i_beam', 'box', 'slab', 'eyebar'];

const PROP_KEYS = new Set(['source', 'title', 'chart', 'focal', 'camera', 'band_none']);
// `orientation` {left, right} and member `source` (broadcast standard,
// owner 2026-12-31) are declarations the validator binds: the
// episode's locked spatial orientation, and the citation proving the
// member's real section profile. Neither changes the painted object.
const CS_KEYS = new Set(['kind', 'reveal', 'out', 'member', 'stages', 'crack_at', 'section_id', 'stage', 'orientation']);
const MEMBER_KEYS = new Set(['label', 'profile', 'source']);
const STAGE_KEYS = new Set(['phase', 'at', 'label', 'value', 'valueText', 'claim', 'carried']);
const LEDGER_KEYS = new Set(['kind', 'reveal', 'out', 'accounts', 'entries']);
const ACCOUNT_KEYS = new Set(['label']);
const ENTRY_KEYS = new Set(['at', 'from', 'to', 'label', 'value', 'valueText', 'claim']);

// Beat ramp: how long one stage / entry takes to play out,
// clipped by the next beat (and by the reveal end for the last).
export function beatRamps(ats, re, rampMax) {
  return ats.map((a, i) => r2(Math.max(0, Math.min(rampMax, (i + 1 < ats.length ? ats[i + 1] : re) - a))));
}

// Progress of beat i at shot-local time t (pure; the renderer and
// any gate sample the same function). 0 before its beat, 1 after
// its ramp.
export function beatProgress(geom, i, t) {
  const b = geom.beats[i];
  if (!b) return 0;
  // A stage carried from an earlier appearance of the same
  // section stands complete from the first frame.
  if (b.carried) return 1;
  if (t <= b.at) return 0;
  if (b.ramp <= 0) return 1;
  return Math.min(1, (t - b.at) / b.ramp);
}

// The hero state at shot-local time t: one progress per beat
// plus, for cross_section, the per-phase progress (a phase that
// is absent stays 0, except crack which rides failure when the
// shotlist skips it).
export function heroStateAt(geom, t) {
  const beats = geom.beats.map((_b, i) => r2(beatProgress(geom, i, t)));
  if (geom.kind !== 'cross_section') return { beats };
  const phase = {};
  for (const ph of HERO_PHASES) {
    const i = geom.beats.findIndex((b) => b.phase === ph);
    phase[ph] = i >= 0 ? beats[i] : 0;
  }
  if (geom.beats.findIndex((b) => b.phase === 'crack') < 0) phase.crack = phase.failure;
  return { beats, phase };
}

function unitProfile(profile) {
  // Profile outline in end-face unit coords (u across depth, v
  // down the height), plus an optional hole (box section).
  switch (profile) {
    case 'i_beam': {
      const f = 0.18; const w0 = 0.36; const w1 = 0.64;
      return {
        outline: [[0, 0], [1, 0], [1, f], [w1, f], [w1, 1 - f], [1, 1 - f], [1, 1], [0, 1], [0, 1 - f], [w0, 1 - f], [w0, f], [0, f]],
        hole: null, flanges: [f, 1 - f],
      };
    }
    case 'box':
      return {
        outline: [[0, 0], [1, 0], [1, 1], [0, 1]],
        hole: [[0.2, 0.16], [0.8, 0.16], [0.8, 0.84], [0.2, 0.84]], flanges: [0.16, 0.84],
      };
    case 'slab':
      return { outline: [[0, 0], [1, 0], [1, 1], [0, 1]], hole: null, flanges: [] };
    case 'eyebar': {
      const pts = [];
      for (let k = 0; k < 16; k++) {
        const a = (k / 16) * Math.PI * 2;
        pts.push([r2(0.5 + 0.5 * Math.cos(a)), r2(0.5 + 0.5 * Math.sin(a))]);
      }
      return { outline: pts, hole: null, flanges: [] };
    }
    default:
      return null;
  }
}

export function createHeroObjectBuilder({ measureText, LimitError, chartLabel }) {
  function fail(shot, msg) {
    throw new LimitError(`${shot.shot_id}: HeroObject ${msg}`);
  }
  const reqLabel = (shot, text, max, what) => {
    if (typeof text !== 'string' || !text.trim()) fail(shot, `${what} must be a non-empty string`);
    if (text.length > max) fail(shot, `${what} ${JSON.stringify(text)} over ${max} chars`);
  };
  const strict = (shot, obj, keys, what) => {
    if (!obj || typeof obj !== 'object' || Array.isArray(obj)) fail(shot, `${what} must be an object`);
    for (const k of Object.keys(obj)) {
      if (!keys.has(k)) fail(shot, `${what}: undeclared key ${JSON.stringify(k)} — strict grammar`);
    }
  };
  // A number on screen is declared, formatted and claim-bound,
  // all three or none (required = all three mandatory).
  function boundValue(shot, el, L, what, required) {
    const has = ['value', 'valueText', 'claim'].filter((k) => el[k] !== undefined && el[k] !== null);
    if (!has.length && !required) return false;
    if (has.length !== 3) {
      fail(shot, `${what} must carry value + valueText + claim together (has ${JSON.stringify(has)}) — an on-screen figure is declared and claim-bound, never invented`);
    }
    if (typeof el.value !== 'number' || !Number.isFinite(el.value)) fail(shot, `${what} value must be a finite number`);
    reqLabel(shot, el.valueText, L.value_max_chars, `${what} valueText`);
    if (typeof el.claim !== 'string' || !el.claim.trim()) fail(shot, `${what} claim must be a claim-ledger id`);
    if (!valueTextConsistent(el.value, el.valueText)) {
      fail(shot, `${what} valueText ${JSON.stringify(el.valueText)} does not state value ${el.value}`);
    }
    return true;
  }
  function beats(shot, list, rs, re, L, what) {
    let prev = -Infinity;
    const ats = list.map((x, i) => {
      if (typeof x.at !== 'number' || !Number.isFinite(x.at)) fail(shot, `${what} ${i} at must be a number (shot-local seconds)`);
      if (x.at < rs - 1e-6 || x.at > re + 1e-6) fail(shot, `${what} ${i} at=${x.at} outside the chart reveal [${rs}, ${re}]`);
      if (x.at <= prev + 1e-6) fail(shot, `${what} ${i} at=${x.at} is not strictly after the previous beat`);
      prev = x.at;
      return x.at;
    });
    if (re - ats[ats.length - 1] < L.min_last_beat_s - 1e-6) {
      fail(shot, `last ${what} at=${ats[ats.length - 1]} leaves ${r2(re - ats[ats.length - 1])}s before the reveal end ${re} — it needs >= ${L.min_last_beat_s}s to play`);
    }
    const ramps = beatRamps(ats, re, L.beat_ramp_s);
    return ats.map((a, i) => ({ at: a, ramp: ramps[i] }));
  }

  function buildCrossSection(shot, ctx, plot, L, chart, rs, re) {
    const { s } = ctx;
    for (const k of Object.keys(chart)) {
      if (!CS_KEYS.has(k)) fail(shot, `cross_section: undeclared chart key ${JSON.stringify(k)} — strict grammar`);
    }
    strict(shot, chart.member, MEMBER_KEYS, 'member');
    reqLabel(shot, chart.member.label, L.label_max_chars, 'member label');
    const prof = unitProfile(chart.member.profile);
    if (!prof) fail(shot, `member profile must be one of ${HERO_PROFILES.join(' | ')}`);
    if (chart.member.source !== undefined && (typeof chart.member.source !== 'string' || !chart.member.source.trim())) {
      fail(shot, 'member source must be a non-empty citation (the document proving the section profile)');
    }
    if (chart.orientation !== undefined) {
      const o = chart.orientation;
      if (!o || typeof o !== 'object' || Object.keys(o).some((k) => k !== 'left' && k !== 'right')
          || typeof o.left !== 'string' || !o.left.trim() || typeof o.right !== 'string' || !o.right.trim()) {
        fail(shot, 'orientation must be {left, right} with both non-empty (the episode\'s locked orientation)');
      }
    }
    const stages = chart.stages;
    if (!Array.isArray(stages) || stages.length < L.min_stages || stages.length > L.max_stages) {
      fail(shot, `cross_section needs ${L.min_stages}..${L.max_stages} stages (got ${Array.isArray(stages) ? stages.length : 'none'})`);
    }
    // Recurring across the episode (owner 2026-12-30, PR #2): a
    // cross_section with section_id + stage is one appearance of
    // the episode's hero member. Stages reached in earlier
    // appearances are carried (carried: true, no `at`, listed
    // first) and stand complete from the first frame; the
    // appearance adds >= 1 new stage on its own beat. The
    // validator proves the appearances cumulative across shots.
    const staged = chart.section_id !== undefined || chart.stage !== undefined;
    if (staged) {
      if (typeof chart.section_id !== 'string' || !chart.section_id.trim()) fail(shot, 'section_id must be a non-empty string (the hero member\'s identity across the episode)');
      if (!Number.isInteger(chart.stage) || chart.stage < 1) fail(shot, 'stage must be an integer >= 1 (declared with section_id)');
    }
    let prevPhase = -1;
    let sawFresh = false;
    stages.forEach((st, i) => {
      strict(shot, st, STAGE_KEYS, `stage ${i}`);
      if (st.carried !== undefined) {
        if (st.carried !== true) fail(shot, `stage ${i} carried must be true when present`);
        if (!staged) fail(shot, `stage ${i} is carried but the cross_section declares no section_id/stage`);
        if (st.at !== undefined) fail(shot, `stage ${i} is carried from an earlier appearance — it stands from the first frame and carries no at`);
        if (sawFresh) fail(shot, `stage ${i} is carried but follows a new stage — carried stages come first`);
      } else {
        sawFresh = true;
      }
      const pi = HERO_PHASES.indexOf(st.phase);
      if (pi < 0) fail(shot, `stage ${i} phase must be one of ${HERO_PHASES.join(' | ')}`);
      if (pi <= prevPhase) fail(shot, `stage ${i} phase ${st.phase} breaks the canonical progression load -> stress -> crack -> failure`);
      prevPhase = pi;
      reqLabel(shot, st.label, L.label_max_chars, `stage ${i} label`);
      boundValue(shot, st, L, `stage ${i}`, false);
    });
    const crackAt = chart.crack_at ?? 0.62;
    if (typeof crackAt !== 'number' || crackAt < 0.2 || crackAt > 0.8) fail(shot, 'crack_at must be a span fraction in [0.2, 0.8]');
    const fresh = stages.map((st, i) => [st, i]).filter(([st]) => st.carried !== true);
    if (!fresh.length) fail(shot, 'every stage is carried — each appearance adds at least one new stage on its beat');
    const freshBts = beats(shot, fresh.map(([st]) => st), rs, re, L, 'stage');
    const bts = stages.map(() => ({ at: 0, ramp: 0, carried: true }));
    fresh.forEach(([, i], k) => { bts[i] = freshBts[k]; });

    const labelSize = L.label_font_px_at_1080 * s;
    const valueSize = L.value_font_px_at_1080 * s;
    const labH = labelSize * FONT_METRICS.garamond700.line_height;
    const valH = valueSize * FONT_METRICS.playfair700.line_height;
    const anyVal = stages.some((st) => st.valueText);
    const dotR = 9 * s;
    const rowH = dotR * 2 + 10 * s + labH + (anyVal ? valH + 4 * s : 0);
    const rowTop = plot.y + plot.h - rowH;
    // Body area: above the stage row, below the member label.
    const memberLab = measureText(chart.member.label, 'garamond700', labelSize);
    const bodyTop = plot.y + labH + 18 * s;
    const bodyBottom = rowTop - 26 * s;
    const avail = bodyBottom - bodyTop;
    if (avail < 160 * s) fail(shot, 'plot too short for the member — shorten the title or drop the stage values');
    // Vertical budget: arrows (0.26) + depth rise + front face +
    // failure drop envelope (0.30 of the face).
    const dropDeg = 9;
    const sinD = Math.sin((dropDeg * Math.PI) / 180);
    const bw = plot.w * 0.74;
    // Solve the face height so arrows + depth rise + face + the
    // failure swing envelope fit the body area exactly.
    const fh = Math.min(260 * s,
      (avail - sinD * bw * (1 - crackAt) - 12 * s) / (0.42 + 0.275 + 1 + 0.3 + sinD * 0.375));
    if (fh < 70 * s) fail(shot, 'plot too short for the member — shorten the title or drop the stage values');
    const depth = fh * 0.5;
    const dx = depth * 0.75;
    const dy = -depth * 0.55;
    const arrowLen = fh * 0.42;
    const x0 = plot.x + (plot.w - bw - dx) / 2;
    const y0 = bodyTop + arrowLen + 8 * s - dy;
    const P = (x, y) => [r2(x), r2(y)];
    const front = [P(x0, y0), P(x0 + bw, y0), P(x0 + bw, y0 + fh), P(x0, y0 + fh)];
    const top = [P(x0, y0), P(x0 + bw, y0), P(x0 + bw + dx, y0 + dy), P(x0 + dx, y0 + dy)];
    const endFace = [P(x0 + bw, y0), P(x0 + bw + dx, y0 + dy), P(x0 + bw + dx, y0 + dy + fh), P(x0 + bw, y0 + fh)];
    const map = ([u, v]) => P(x0 + bw + u * dx, y0 + u * dy + v * fh);
    const profile = { outline: prof.outline.map(map), hole: prof.hole ? prof.hole.map(map) : null };
    const flangeLines = prof.flanges.map((v) => ({ x1: r2(x0), y1: r2(y0 + v * fh), x2: r2(x0 + bw), y2: r2(y0 + v * fh) }));
    const supports = [0.05, 0.95].map((f) => {
      const cx = x0 + bw * f;
      return [P(cx, y0 + fh), P(cx - 16 * s, y0 + fh + 24 * s), P(cx + 16 * s, y0 + fh + 24 * s)];
    });
    const arrows = [0.18, 0.34, 0.5, 0.66, 0.82].map((f) => {
      const ax = x0 + bw * f + dx * 0.5;
      const tipY = y0 + dy * 0.5;
      return { x: r2(ax), y0: r2(tipY - arrowLen), y1: r2(tipY - 4 * s), head: r2(14 * s) };
    });
    const cx = x0 + bw * crackAt;
    const stress = { cx: r2(cx), cy: r2(y0 + fh * 0.75), rx: r2(bw * 0.16), ry: r2(fh * 0.7), x: r2(cx - bw * 0.16), y: r2(y0), w: r2(bw * 0.32), h: r2(fh) };
    const crackPts = [];
    const nSeg = 7;
    for (let k = 0; k <= nSeg; k++) {
      const v = 1 - (k / nSeg) * 0.86;
      const jog = k === 0 ? 0 : (k % 2 ? 1 : -1) * bw * 0.012 * (1 + (k % 3) * 0.4);
      crackPts.push(P(cx + jog, y0 + v * fh));
    }
    const hinge = P(cx, y0 + fh);
    const dropY = fh * 0.3;
    // Envelope of every pose (the far piece swings down about the
    // hinge): registered once as the body's padded extent.
    const rad = (dropDeg * Math.PI) / 180;
    const farX = x0 + bw + dx - cx;
    const swing = Math.sin(rad) * farX;
    const body = {
      x: r2(x0 - 2 * s), y: r2(y0 + dy - 2 * s),
      w: r2(bw + dx + 4 * s), h: r2(fh - dy + Math.max(swing + dropY, 24 * s) + 4 * s),
    };
    if (body.y + body.h > rowTop - 4 * s) fail(shot, 'failure drop envelope reaches the stage row — plot too short');

    const labels = [];
    labels.push(chartLabel(chart.member.label, x0, plot.y + 4 * s, memberLab, 'garamond700', labelSize, CH.ink, 'left', 'hero-member'));
    // Stage row: one slot per stage, a dot per beat on a rail.
    const n = stages.length;
    const slotW = plot.w / n;
    const dots = [];
    stages.forEach((st, i) => {
      const scx = plot.x + slotW * (i + 0.5);
      dots.push({ cx: r2(scx), cy: r2(rowTop + dotR), r: r2(dotR), phase: st.phase });
      const lw = measureText(st.label, 'garamond700', labelSize);
      if (lw > slotW - 16 * s) fail(shot, `stage ${i} label ${JSON.stringify(st.label)} does not fit its slot — shorten it`);
      const ly = rowTop + dotR * 2 + 10 * s;
      const lab = chartLabel(st.label, scx - lw / 2, ly, lw, 'garamond700', labelSize, CH.ink, 'left', 'hero-stage');
      lab.heroBeat = i;
      labels.push(lab);
      if (st.valueText) {
        const vw = measureText(st.valueText, 'playfair700', valueSize);
        if (vw > slotW - 16 * s) fail(shot, `stage ${i} valueText does not fit its slot`);
        const vl = chartLabel(st.valueText, scx - vw / 2, ly + labH + 4 * s, vw, 'playfair700', valueSize, CH.gold, 'left', 'value-label');
        vl.heroBeat = i;
        labels.push(vl);
      }
    });
    const rail = { x1: dots[0].cx, x2: dots[dots.length - 1].cx, y: dots[0].cy };
    return {
      kind: 'cross_section', profileKind: chart.member.profile,
      ...(staged ? { sectionId: chart.section_id, stage: chart.stage } : {}),
      front, top, endFace, profile, flangeLines, supports, arrows,
      stress, crack: crackPts, hinge, dropDeg, dropY: r2(dropY), splitX: r2(cx),
      body, dots, rail,
      beats: stages.map((st, i) => ({ ...bts[i], phase: st.phase })),
      labels, movers: 3,
    };
  }

  function buildLedger(shot, ctx, plot, L, chart, rs, re) {
    const { s } = ctx;
    for (const k of Object.keys(chart)) {
      if (!LEDGER_KEYS.has(k)) fail(shot, `ledger: undeclared chart key ${JSON.stringify(k)} — strict grammar (no running balance: every figure is a declared, claim-bound entry)`);
    }
    const acc = chart.accounts;
    if (!Array.isArray(acc) || acc.length < L.min_accounts || acc.length > L.max_accounts) {
      fail(shot, `ledger needs ${L.min_accounts}..${L.max_accounts} accounts`);
    }
    acc.forEach((a, i) => { strict(shot, a, ACCOUNT_KEYS, `account ${i}`); reqLabel(shot, a.label, L.label_max_chars, `account ${i} label`); });
    const ents = chart.entries;
    if (!Array.isArray(ents) || ents.length < L.min_entries || ents.length > L.max_entries) {
      fail(shot, `ledger needs ${L.min_entries}..${L.max_entries} entries`);
    }
    ents.forEach((e, i) => {
      strict(shot, e, ENTRY_KEYS, `entry ${i}`);
      for (const k of ['from', 'to']) {
        if (!Number.isInteger(e[k]) || e[k] < 0 || e[k] >= acc.length) fail(shot, `entry ${i} ${k} must be an account index 0..${acc.length - 1}`);
      }
      if (e.from === e.to) fail(shot, `entry ${i} moves money from an account to itself`);
      reqLabel(shot, e.label, L.label_max_chars, `entry ${i} label`);
      boundValue(shot, e, L, `entry ${i}`, true);
      if (!(e.value > 0)) fail(shot, `entry ${i} value must be > 0 (direction is from -> to)`);
    });
    const bts = beats(shot, ents, rs, re, L, 'entry');

    const labelSize = L.label_font_px_at_1080 * s;
    const valueSize = L.value_font_px_at_1080 * s;
    const labH = labelSize * FONT_METRICS.garamond700.line_height;
    const valH = valueSize * FONT_METRICS.playfair700.line_height;
    const thick = 14 * s;
    const pad = 18 * s;
    const rowH = Math.max(labH, valH) + 26 * s;
    const pw = plot.w - thick - 8 * s;
    const maxPh = plot.h - thick - 8 * s;
    // The book is as tall as its rows (never a near-empty page),
    // centred in the plot.
    const needPh = pad + labH + 10 * s + 14 * s + ents.length * rowH + pad;
    if (needPh > maxPh + 1e-6) fail(shot, `${ents.length} entries do not fit the page — use fewer entries`);
    const ph = Math.max(needPh, maxPh * 0.45);
    const px = plot.x;
    const py = plot.y + (maxPh - ph) / 2;
    const page = { x: r2(px), y: r2(py), w: r2(pw), h: r2(ph) };
    const edges = [
      [[px + pw, py + 6 * s], [px + pw + thick, py + 6 * s + thick], [px + pw + thick, py + ph + thick], [px + pw, py + ph]].map(([a, b]) => [r2(a), r2(b)]),
      [[px + 6 * s, py + ph], [px + pw, py + ph], [px + pw + thick, py + ph + thick], [px + 6 * s + thick, py + ph + thick]].map(([a, b]) => [r2(a), r2(b)]),
    ];
    const leftW = Math.max(...ents.map((e) => measureText(e.label, 'garamond700', labelSize))) + 2 * pad;
    if (leftW > pw * 0.42) fail(shot, 'entry labels take over 42% of the page — shorten them');
    const colW = (pw - leftW) / acc.length;
    const cols = acc.map((a, i) => ({ x: r2(px + leftW + i * colW), w: r2(colW), cx: r2(px + leftW + (i + 0.5) * colW) }));
    const labels = [];
    const headerY = py + pad;
    acc.forEach((a, i) => {
      const w = measureText(a.label, 'garamond700', labelSize);
      if (w > colW - 12 * s) fail(shot, `account ${i} label ${JSON.stringify(a.label)} does not fit its column — shorten it`);
      labels.push(chartLabel(a.label, cols[i].cx - w / 2, headerY, w, 'garamond700', labelSize, CH.gold, 'left', 'hero-account'));
    });
    const ruleY = headerY + labH + 10 * s;
    const rowsTop = ruleY + 14 * s;
    const rows = [];
    const flows = [];
    ents.forEach((e, i) => {
      const ry = rowsTop + i * rowH;
      const lw = measureText(e.label, 'garamond700', labelSize);
      const ll = chartLabel(e.label, px + pad, ry + (rowH - labH) / 2, lw, 'garamond700', labelSize, CH.ink, 'left', 'hero-entry');
      ll.heroBeat = i;
      labels.push(ll);
      const vw = measureText(e.valueText, 'playfair700', valueSize);
      if (vw > colW - 12 * s) fail(shot, `entry ${i} valueText does not fit its column`);
      const tc = cols[e.to];
      const vx = tc.cx - vw / 2;
      const vl = chartLabel(e.valueText, vx, ry + (rowH - valH) / 2, vw, 'playfair700', valueSize, CH.gold, 'left', 'value-label');
      vl.heroBeat = i;
      labels.push(vl);
      rows.push({ y: r2(ry), h: r2(rowH), rule: r2(ry + rowH) });
      const fc = cols[e.from];
      const yMid = ry + rowH / 2;
      const xA = fc.cx;
      const xB = e.to > e.from ? vx - 8 * s : vx + vw + 8 * s;
      const lift = Math.min(rowH * 0.45, 26 * s);
      flows.push({
        from: e.from, to: e.to,
        d: `M ${r2(xA)} ${r2(yMid)} C ${r2(xA)} ${r2(yMid - lift)}, ${r2(xB)} ${r2(yMid - lift)}, ${r2(xB)} ${r2(yMid)}`,
        p0: [r2(xA), r2(yMid)], c1: [r2(xA), r2(yMid - lift)], c2: [r2(xB), r2(yMid - lift)], p1: [r2(xB), r2(yMid)],
        tick: { x: r2(xA), y: r2(yMid) },
      });
    });
    return {
      kind: 'ledger', page, edges, cols, ruleY: r2(ruleY), leftX: r2(px + leftW), rows, flows,
      body: { x: r2(px), y: r2(py), w: r2(pw + thick), h: r2(ph + thick) },
      beats: bts.map((b, i) => ({ ...b, entry: i })),
      labels, movers: 2,
    };
  }

  function buildHeroObject(shot, ctx, plot, L) {
    const props = shot.props ?? {};
    for (const k of Object.keys(props)) {
      if (!PROP_KEYS.has(k)) fail(shot, `undeclared prop ${JSON.stringify(k)} — strict grammar (source/title/chart only; the hero object is its own subject)`);
    }
    if (typeof props.source !== 'string' || !props.source.trim()) fail(shot, 'credit renders from props.source — declare it');
    const chart = props.chart;
    if (!chart || typeof chart !== 'object') fail(shot, 'requires props.chart');
    if (!HERO_KINDS.includes(chart.kind)) fail(shot, `chart.kind must be one of ${HERO_KINDS.join(' | ')}`);
    const [rs, re] = chart.reveal ?? [];
    if (chart.out - re < L.min_final_hold_s - 1e-6) {
      fail(shot, `final state holds ${r2(chart.out - re)}s < ${L.min_final_hold_s}s — the completed hero object must rest`);
    }
    return chart.kind === 'cross_section'
      ? buildCrossSection(shot, ctx, plot, L, chart, rs, re)
      : buildLedger(shot, ctx, plot, L, chart, rs, re);
  }

  return { buildHeroObject };
}

// Cubic point on a ledger flow at u in [0, 1] (the pulse).
export function flowPoint(f, u) {
  const t = Math.min(1, Math.max(0, u));
  const m = 1 - t;
  const x = m * m * m * f.p0[0] + 3 * m * m * t * f.c1[0] + 3 * m * t * t * f.c2[0] + t * t * t * f.p1[0];
  const y = m * m * m * f.p0[1] + 3 * m * m * t * f.c1[1] + 3 * m * t * t * f.c2[1] + t * t * t * f.p1[1];
  return [r2(x), r2(y)];
}
