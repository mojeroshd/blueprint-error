#!/usr/bin/env node
// FROZEN FORMAT — the generated edge grid (stability build,
// 2026-11-24; shora #4 item 2).
//
// Generates boundary cases FROM the machine-readable contracts
// (src/contracts.json) and limits (src/limits.json), using the
// golden registry's props as the valid base per template: every
// case is a golden shot mutated to sit exactly ON an envelope
// edge — text at max_chars in the widest glyph, counts at min
// and max, the shortest strings the font layer ever measured
// (the E7_32 "153" class), counts whose intermediate strings
// span every width, asset aspects at the envelope edges with
// focals at the frame's edge, DocPage aspects at both ends and
// a band hugging the page. A case that fails is either a real
// template defect or a case outside the envelope the contracts
// declare — both are findings, never noise.
//
// Output: {cases: [{case_id, template, dimension,
// asset_aspect, shot}]} — the shot is validator-dialect minus
// start/end/narration/asset_id, which the runner assigns.
//
// Usage: node tools/edge_grid.mjs --out grid.json
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..');
const out = process.argv[process.argv.indexOf('--out') + 1];
const limits = JSON.parse(readFileSync(join(root, 'src', 'limits.json'), 'utf8'));
const contracts = JSON.parse(readFileSync(join(root, 'src', 'contracts.json'), 'utf8'));
const goldens = JSON.parse(readFileSync(join(root, 'goldens', 'golden-props.json'), 'utf8'));
const baseByTemplate = new Map(goldens.shots.map((s) => [s.template, s]));
const L = (t) => limits.templates[t];
const W = (n) => 'W'.repeat(n);
// Widest-glyph text that can still wrap: words of W separated by
// spaces, exactly n chars. (One unbroken W-word cannot wrap at
// all — that tests the word-breaker, not the envelope.)
const wspaced = (n) => {
  let s = '';
  while (s.length < n) s += (s ? ' ' : '') + 'WWWW';
  return s.slice(0, n).trimEnd();
};
// Realistic prose at exactly n chars: ordinary English words
// (the letter distribution the char limits are calibrated to),
// cut at a word boundary. The all-wide-glyph variant of the
// same length is the reject-clean case beside it.
const WIDE_WORDS = ['THE', 'WASHINGTON', 'TREASURY', 'WARRANT', 'OF', 'MARCH', 'AND', 'THE', 'BANKS', 'OF', 'MICHIGAN', 'PAID', 'IN', 'GOLD'];
const wprose = (n) => {
  let s = '';
  let i = 0;
  while (s.length < n) {
    const w = WIDE_WORDS[i++ % WIDE_WORDS.length];
    if (s.length + w.length + 1 > n) break;
    s += (s ? ' ' : '') + w;
  }
  return s;
};
// Sentence-case realistic prose at up to n chars, from a word
// list, cut at a word boundary.
const mprose = (n, vocab) => {
  let s = '';
  let i = 0;
  while (s.length < n) {
    const w = vocab[i++ % vocab.length];
    if (s.length + w.length + 1 > n) break;
    s += (s ? ' ' : '') + w;
  }
  return s;
};
const SENT_WORDS = ['The', 'Washington', 'treasury', 'warrant', 'of', 'March', 'and', 'the', 'banks', 'of', 'Michigan', 'paid', 'in', 'gold', 'coin'];
const SUBLINE_WORDS = ['the', 'banks', 'of', 'Michigan', 'paid', 'in', 'gold', 'and', 'paper', 'notes', 'when', 'debt', 'came', 'due'];
const clone = (o) => JSON.parse(JSON.stringify(o));
const CALM_CAM = { scaleFrom: 1.04, scaleTo: 1.10, txFrom: -1.2, txTo: 1.2 };

const cases = [];
// Successors (fix-design v2, lib-2.12) accept their
// original's props verbatim — that is the successor
// contract — so a successor's grid base is its original's
// golden shot with the template renamed. The goldens
// themselves stay the protected originals-only registry.
const SUCCESSOR_BASE = {
  MoneyFlow2: 'MoneyFlow', DualLineChart2: 'DualLineChart',
  TimelineChart2: 'TimelineChart', ShareDonut2: 'ShareDonut',
  UnitGrid2: 'UnitGrid', SlopeChart2: 'SlopeChart',
  TimeBreakdown2: 'TimeBreakdown',
  WaterfallChart2: 'WaterfallChart',
  NumberCard2: 'NumberCard',
};
function add(template, suffix, dimension, mutate, aspect = 1.6, expect = 'pass', dur = 6.0) {
  const base = baseByTemplate.get(template)
    ?? baseByTemplate.get(SUCCESSOR_BASE[template]);
  if (!base) throw new Error(`no golden base for ${template}`);
  const shot = clone(base);
  shot.template = template;
  delete shot.start; delete shot.end; delete shot.narration;
  delete shot.asset_id;
  const caseId = `EG-${template}-${suffix}`;
  shot.shot_id = caseId;
  shot.duration_s = dur;
  shot.asset = { file: `eg-${caseId.toLowerCase()}.jpg` };
  // Grid data is NEW data under the v2.2 contracts: where the
  // contract requires a focal and the (pre-focal) golden base
  // carries none, the case carries the neutral default.
  const ct = contracts.templates[template];
  if (ct && ct.asset.focal_required && shot.asset
      && !(shot.props && shot.props.focal)) {
    shot.props = shot.props || {};
    shot.props.focal = { x: 0.5, y: 0.4 };
  }
  mutate(shot.props, shot);
  cases.push({ case_id: caseId, template, dimension, asset_aspect: aspect, expect, shot });
}

// --- text at the envelope edge (widest glyph at max_chars) ---
add('PhotoFull', 'base', 'golden base, unmutated', () => {});
add('PhotoFull', 'caption-max', 'caption at max_chars in widest glyphs — single-line field, width-bound envelope: expect a clean fail-closed layout rejection', (p) => { p.caption.text = W(L('PhotoFull').caption_max_chars); }, 1.6, 'reject-clean');
add('PhotoFull', 'caption-prose', 'caption at max_chars in realistic sentence-case prose (passes)', (p) => { p.caption.text = mprose(L('PhotoFull').caption_max_chars, SENT_WORDS); });
add('PhotoFull', 'portrait-focal', 'portrait aspect edge (0.5), focal low in frame, calm camera', (p) => { p.focal = { x: 0.5, y: 0.12 }; p.camera = clone(CALM_CAM); }, 0.5);
add('PhotoFull', 'landscape-focal-edge', 'landscape aspect edge (2.4), focal at the right edge, calm camera', (p) => { p.focal = { x: 0.88, y: 0.5 }; p.camera = clone(CALM_CAM); }, 2.4);
add('PhotoCard', 'base', 'golden base, unmutated', () => {});
add('PhotoCard', 'title-max', 'card title at max_chars in spaced widest glyphs — the card width is the binding envelope: expect a clean fail-closed layout rejection', (p) => { p.card.title = wspaced(L('PhotoCard').title_max_chars); p.card.out = 7.8; }, 1.6, 'reject-clean', 8.0);
add('PhotoCard', 'title-prose', 'card title at max_chars in realistic prose (passes, over its two lines)', (p) => { p.card.title = wprose(L('PhotoCard').title_max_chars); });
add('PhotoCard', 'subline-max', 'card subline at max_chars in spaced widest glyphs — single-line, width-bound: expect a clean fail-closed layout rejection', (p) => { p.card.subline = wspaced(L('PhotoCard').subline_max_chars); p.card.out = 7.8; }, 1.6, 'reject-clean', 8.0);
add('PhotoCard', 'subline-prose', 'card subline at max_chars in realistic prose (passes; longer shot for the D6 reading hold)', (p) => { p.card.subline = mprose(L('PhotoCard').subline_max_chars, SUBLINE_WORDS); p.card.out = 7.8; }, 1.6, 'pass', 8.0);
add('DocPage', 'base', 'golden base, unmutated', () => {});
add('DocPage', 'caption-max', 'caption at max_chars in spaced widest glyphs — wider than the single-line field can hold at its minimum size: the envelope edge for a single-line field is its WIDTH, so the honest expectation is a clean fail-closed layout rejection, never a silent overflow', (p) => { p.caption.text = wspaced(L('DocPage').caption_max_chars); p.caption.out = 11.8; }, 1.6, 'reject-clean', 12.0);
add('DocPage', 'caption-prose', 'caption at max_chars in realistic sentence-case prose (passes: the prose envelope the char limit actually describes; the shot is long enough for the D6 reading hold)', (p) => { p.caption.text = mprose(L('DocPage').caption_max_chars, SENT_WORDS); p.caption.out = 11.8; }, 1.6, 'pass', 12.0);
add('DocPage', 'aspect-min', 'docAspect at the portrait edge of the envelope', (p) => { p.docAspect = 0.4; });
add('DocPage', 'aspect-max', 'docAspect at the wide edge of the envelope', (p) => { p.docAspect = 3.0; });
add('DocPage', 'band-wide', 'highlight band hugging the page edges', (p) => { p.band = { x0: 0.05, y0: 0.40, x1: 0.95, y1: 0.52 }; });
add('MapShot', 'base', 'golden base, unmutated', () => {});
add('MapShot', 'label-max', 'label at max_chars in spaced widest glyphs — single-line field, width-bound envelope: expect a clean fail-closed layout rejection', (p) => { p.label.text = wspaced(L('MapShot').label_max_chars); }, 1.6, 'reject-clean');
add('MapShot', 'label-prose', 'label at max_chars in realistic sentence-case prose (passes)', (p) => { p.label.text = 'Washington and the banks of Michigan in March'; });
add('MapShot', 'path-in-square', 'path points inside the unit square, one point on the corner edge (passes)', (p) => { p.path = { points: [[0.05, 0.95], [0.5, 0.5], [1.0, 0.0]], reveal: [0, 1], out: 6 }; });
add('MapShot', 'path-out', 'path point outside the unit square (x=1.15, margin 0) — expect-reject: the validator rejects the point and geometry_check rejects the real bbox resolved from the points (post-E8 fix build, R6-F10)', (p) => { p.path = { points: [[0.2, 0.8], [1.15, 0.4]], reveal: [0, 1], out: 6 }; }, 1.6, 'expect-reject');

// --- numbers: shortest strings and widest counts ---
add('NumberCard', 'base', 'golden base, unmutated', () => {});
add('NumberCard', 'short-153', 'the E7_32 case: a 3-char value with <=4 unique chars (font-load measurement class)', (p) => { p.value = { text: '153', count: true, reveal: [0.4, 2.2], out: 5.8 }; });
add('NumberCard', 'short-6pct', 'a 2-char value (percent)', (p) => { p.value = { text: '6%', count: true, reveal: [0.4, 2.2], out: 5.8 }; });
add('NumberCard', 'value-max', 'value at max_chars, anchored count 0 -> 999,999,999 — counters count smoothly between anchors (owner 2026-12-15) and the plate is sized to the widest intermediate string: expect a pass (promoted from reject-clean when fake intermediates were deleted)', (p) => { p.value = { text: '999,999,999', count: true, anchors: [{ at: 0.4, value: 0 }, { at: 2.4, value: 999999999 }], reveal: [0.4, 2.4], out: 5.8 }; });
add('NumberCard', 'count-widths', 'count-up whose intermediate strings span 1..6 digits', (p) => { p.value = { text: '999,999', count: true, anchors: [{ at: 0.4, value: 0 }, { at: 2.4, value: 999999 }], reveal: [0.4, 2.4], out: 5.8 }; });
add('NumberCard', 'decimal-count', 'the E8_09 case (library v2.3): a free count whose declared text carries a decimal — the held string must equal the declared text', (p) => { p.value = { text: '$64.5M', count: true, reveal: [0.4, 2.2], out: 5.8 }; });
add('NumberCard', 'decimal-anchored', 'the anchored twin of decimal-count (library v2.3): anchors landing on a decimal the declared text carries', (p) => { p.value = { text: '$64.5M', count: true, anchors: [{ at: 0.4, value: 0 }, { at: 2.4, value: 64.5 }], reveal: [0.4, 2.4], out: 5.8 }; });

// --- prose at the envelope edge ---
add('QuoteCard', 'base', 'golden base, unmutated', () => {});
add('QuoteCard', 'quote-max', 'quote text at max_chars in spaced widest glyphs (the shot is long enough for the D6 reading hold of a max-length quote)', (p) => { p.quote.text = wspaced(L('QuoteCard').quote_max_chars); p.quote.out = 17.8; }, 1.6, 'pass', 18.0);
add('QuoteCard', 'author-max', 'quote author at max_chars in W', (p) => { p.quote.author = W(L('QuoteCard').author_max_chars); });
add('KineticStatement', 'base', 'golden base, unmutated', () => {});
add('KineticStatement', 'max-words', 'statement at max_words (40 words of realistic prose, also ~max_chars)', (p) => {
  const vocab = ['the', 'bank', 'paid', 'gold', 'notes', 'when', 'debt', 'came', 'due', 'and', 'paper', 'money', 'lost', 'value', 'overnight', 'in', 'panic'];
  const words = Array.from({ length: L('KineticStatement').statement_max_words }, (_, i) => ({ text: vocab[i % vocab.length], at: 0.3 + i * 0.11 }));
  p.statement = { text: words.map((w) => w.text).join(' '), words, out: 5.8 };
});
add('KineticStatement', 'one-word', 'a one-word statement', (p) => { p.statement = { text: 'GOLD.', words: [{ text: 'GOLD.', at: 0.3 }], out: 5.8 }; });
add('EndCard', 'base', 'golden base, unmutated', () => {});
add('EndCard', 'title-max', 'card title at max_chars in spaced widest glyphs (wraps over its two lines)', (p) => { p.card.title = wspaced(L('EndCard').title_max_chars); });
add('EndCard', 'subline-max', 'card subline at max_chars in spaced widest glyphs — single-line field, width-bound envelope: expect a clean fail-closed layout rejection (dur 8.0 like the PhotoCard sibling: since v2.6/G2 the validator binds the subline hold too — 5.20s required — so the shot runs long enough to isolate the WIDTH envelope this case tests; re-based 2026-11-24 in the v2.6 build, same treatment as EG-WaterfallChart-steps-max in v2.5)', (p) => { p.card.subline = wspaced(L('EndCard').subline_max_chars); p.card.out = 7.8; }, 1.6, 'reject-clean', 8.0);
add('EndCard', 'subline-prose', 'card subline at max_chars in widest realistic prose (passes)', (p) => { p.card.subline = wprose(L('EndCard').subline_max_chars); });

// --- charts: counts at min and max ---
add('MoneyFlow', 'base', 'golden base, unmutated', () => {});
add('MoneyFlow', 'sources-min', 'sources at min_sources', (p) => { p.flow.sources = [{ label: 'LOCAL DEPOSITS', value: 500, valueText: '$500k' }, { label: 'BORROWED COIN', value: 276, valueText: '$276k' }]; });
add('MoneyFlow', 'sources-max', 'sources at max_sources', (p) => { p.flow.sources = [200, 180, 150, 120, 80, 46].map((v, i) => ({ label: `SOURCE ${i + 1}`, value: v, valueText: `$${v}k` })); });
add('BarChart', 'base', 'golden base, unmutated', () => {});
add('BarChart', 'bars-min', 'bars at min_bars', (p) => { p.chart.bars = p.chart.bars.slice(0, 2); p.chart.highlight = '1835'; });
add('BarChart', 'bars-max', 'bars at max_bars', (p) => { p.chart.bars = [5, 9, 14, 18, 23, 29, 34, 40].map((v, i) => ({ label: `${1834 + i}`, value: v, valueText: `${v}` })); p.chart.highlight = '1841'; });
add('BarChart', 'labels-max', 'bar labels at max_chars in W', (p) => { p.chart.bars = p.chart.bars.map((b) => ({ ...b, label: W(L('BarChart').label_max_chars) })); p.chart.highlight = p.chart.bars[0].label; });
add('LineChart', 'base', 'golden base, unmutated', () => {});
add('DualLineChart', 'base', 'golden base, unmutated', () => {});
add('DualLineChart', 'points-min', 'both series at min_points', (p) => { for (const ser of p.chart.series) { ser.points = ser.points.slice(0, 2); ser.points[1].valueText = ser.points[1].valueText || `${ser.points[1].value}`; } });
add('DualLineChart', 'points-max', 'both series at max_points', (p) => { for (const [si, ser] of p.chart.series.entries()) ser.points = Array.from({ length: L('DualLineChart').max_points }, (_, i) => { const v = 90 + ((i * 37 + si * 11) % 60); return { label: `P${i + 1}`, value: v, valueText: `${v}` }; }); });
add('DualLineChart', 'crossing', 'the two series cross mid-chart and end close — callouts and end names must stay clear of each other', (p) => { p.chart.series[0].points = [{ label: '1958', value: 30, valueText: '30' }, { label: '1962', value: 55 }, { label: '1966', value: 80, valueText: '80' }, { label: '1971', value: 52, valueText: '52' }]; p.chart.series[1].points = [{ label: '1958', value: 78, valueText: '78' }, { label: '1962', value: 60 }, { label: '1966', value: 35, valueText: '35' }, { label: '1971', value: 50, valueText: '50' }]; });
add('LineChart', 'points-min', 'points at min_points', (p) => { p.chart.points = [{ label: '1834', value: 95, valueText: '$95M' }, { label: '1839', value: 135, valueText: '$135M' }]; });
add('LineChart', 'points-max', 'points at max_points', (p) => { p.chart.points = Array.from({ length: L('LineChart').max_points }, (_, i) => { const v = 90 + ((i * 37) % 60); return { label: `P${i + 1}`, value: v, valueText: `${v}` }; }); });
add('LineChart', 'extreme-ends', 'extreme first and last points (library v2.3, the E8_35 class): first point is the series max at the plot top-left, last point the series min at the bottom-right — every callout must stay inside the plot and clear of its marker disc / endpoint ring', (p) => { p.chart.points = [{ label: 'JAN', value: 150, valueText: '150' }, { label: 'FEB', value: 90 }, { label: 'MAR', value: 40, valueText: '40' }]; });
add('AnimatedLineChart', 'base', 'golden base, unmutated (Series B: the 1934 revaluation break with its note)', () => {});
add('AnimatedLineChart', 'points-min', 'points at min_points (3 — a two-point line is a slope, not a series, and is rejected below the envelope)', (p) => { p.chart.points = [{ x: 1900, label: '1900', value: 100, valueText: '$100', claim: 'EG' }, { x: 1950, label: '1950', value: 150, claim: 'EG' }, { x: 2000, label: '2000', value: 200, valueText: '$200', claim: 'EG' }]; });
add('AnimatedLineChart', 'points-max', 'points at max_points (60): sparse axis labels only — every label must still fit the two stagger rows, first/peak/last carry callouts', (p) => { p.chart.points = Array.from({ length: L('AnimatedLineChart').max_points }, (_, i) => { const v = i === 59 ? 500 : 100 + ((i * 37) % 80); const pt = { x: 1900 + i, label: i % 10 === 0 || i === 59 ? `${1900 + i}` : null, value: v, claim: 'EG' }; if (i === 0) pt.valueText = '$100'; if (i === 59) pt.valueText = '$500'; return pt; }); });
add('AnimatedLineChart', 'gap', 'a value:null point mid-series — no segment may span the gap', (p) => { p.chart.points = [{ x: 1929, label: '1929', value: 4284, valueText: '$4,284M', claim: 'EG' }, { x: 1930, label: '1930', value: 4593, valueText: '$4,593M', claim: 'EG' }, { x: 1931, label: '1931', value: null }, { x: 1932, label: '1932', value: 4513, claim: 'EG' }, { x: 1933, label: '1933', value: 4323, valueText: '$4,323M', claim: 'EG' }]; });
add('AnimatedLineChart', 'near-flat', 'values within ~3% — the designed near-flat case on the zero-anchored axis (an exactly flat series is rejected below the envelope)', (p) => { p.chart.points = [{ x: 1900, label: '1900', value: 100, valueText: '$100', claim: 'EG' }, { x: 1910, label: '1910', value: 102, claim: 'EG' }, { x: 1920, label: '1920', value: 101, claim: 'EG' }, { x: 1930, label: '1930', value: 103, valueText: '$103', claim: 'EG' }]; });
add('AnimatedLineChart', 'labels-max', 'axis labels at label_max_chars in widest glyphs on sparse points — the two stagger rows must hold them', (p) => { p.chart.points = [{ x: 1900, label: 'MWMWMWMWMW', value: 100, valueText: '$100', claim: 'EG' }, { x: 1950, label: 'MWMWMWMWMW', value: 150, claim: 'EG' }, { x: 2000, label: 'MWMWMWMWMW', value: 200, valueText: '$200', claim: 'EG' }]; });
add('AnimatedLineChart', 'band-none', 'props.band_none declared on the golden base (v2.12 re-landing, friction 258: the declaration the F4 document-content policy requires of a document-class backing) — admitted by the strict grammar and ignored by the layout, so the case must build clean', (p) => { p.band_none = 'document shown as texture under the chart plate; no specific printed line of it is spoken'; });
add('WaterfallChart', 'base', 'golden base, unmutated', () => {});
add('WaterfallChart', 'steps-max', 'steps at max_steps, still closing on the total (short labels: at max columns the slot is the binding width; the start label is shortened too — the golden base\'s 14-char start label fit its slot only under the pre-v2.5 italic metric, 209.3px against a ~210px slot, and measures 215.2px in the true font: at max columns a max-length start label is outside the envelope, which labels-max covers as reject-clean)', (p) => { p.chart.start.label = 'SPECIE'; if (p.chart.total) p.chart.total.label = 'LEFT'; p.chart.steps = [{ label: 'LOANS', value: -38, valueText: '-$38k' }, { label: 'REDEEMED', value: -27, valueText: '-$27k' }, { label: 'DEPOSITS', value: 19, valueText: '+$19k' }, { label: 'BORROW', value: 12, valueText: '+$12k' }, { label: 'FEES', value: -6, valueText: '-$6k' }, { label: 'REBATED', value: 6, valueText: '+$6k' }]; });
add('WaterfallChart', 'labels-max', 'step labels at max_chars in spaced widest glyphs — the column slot is the binding width: expect a clean fail-closed layout rejection', (p) => { p.chart.steps = p.chart.steps.map((s) => ({ ...s, label: wspaced(L('WaterfallChart').label_max_chars) })); }, 1.6, 'reject-clean');
add('SlopeChart', 'base', 'golden base, unmutated', () => {});
add('SlopeChart', 'lines-min', 'lines at min_lines', (p) => { p.chart.lines = p.chart.lines.slice(0, 2); p.chart.highlight = 'MICHIGAN'; });
add('SlopeChart', 'lines-max', 'lines at max_lines, values spread so no labels collide', (p) => { p.chart.lines = [5, 23, 41, 59, 77, 95].map((b, i) => ({ label: `LINE ${i + 1}`, before: b, beforeText: `${b}`, after: 95 - b, afterText: `${95 - b}` })); p.chart.highlight = 'LINE 1'; });
add('AreaCompare', 'base', 'golden base, unmutated', () => {});
add('AreaCompare', 'ratio-max', 'after/before at max_ratio', (p) => { p.chart.after = { label: 'CAPITAL', value: p.chart.before.value * L('AreaCompare').max_ratio, valueText: '$400M' }; });
add('ShareDonut', 'base', 'golden base, unmutated', () => {});
add('ShareDonut', 'segments-min', 'segments at min_segments', (p) => { p.chart.segments = [{ label: 'REAL COIN', value: 30, valueText: '30%' }, { label: 'PAPER', value: 70, valueText: '70%' }]; p.chart.highlight = 'PAPER'; });
add('ShareDonut', 'segments-max', 'segments at max_segments', (p) => { p.chart.segments = [40, 25, 15, 10, 6, 4].map((v, i) => ({ label: `PART ${i + 1}`, value: v, valueText: `${v}%` })); p.chart.highlight = 'PART 1'; });
add('TimeBreakdown', 'base', 'golden base, unmutated', () => {});
add('TimeBreakdown', 'segments-min', 'segments at min_segments, both sides summing to their totals', (p) => { p.chart.segments = [{ label: 'SPECIE', before: 60, beforeText: '60%', after: 30, afterText: '30%' }, { label: 'PAPER', before: 40, beforeText: '40%', after: 70, afterText: '70%' }]; });
add('TimeBreakdown', 'segments-max', 'segments at max_segments, both sides summing to their totals', (p) => { p.chart.segments = [[40, 10], [25, 20], [15, 30], [12, 25], [8, 15]].map(([b, a], i) => ({ label: `PART ${i + 1}`, before: b, beforeText: `${b}%`, after: a, afterText: `${a}%` })); });
add('UnitGrid', 'base', 'golden base, unmutated', () => {});
add('UnitGrid', 'highlight-min', 'highlighted at 1', (p) => { p.chart.highlighted = 1; p.chart.countText = '1 OF 100'; });
add('UnitGrid', 'highlight-max', 'highlighted at total - 1', (p) => { p.chart.highlighted = 99; p.chart.countText = '99 OF 100'; });
add('TimelineChart', 'base', 'golden base, unmutated', () => {});
add('TimelineChart', 'events-max', 'events at max_events inside the axis', (p) => { p.chart.events = [['1837-01', '1837-04', 'EVENT ONE'], ['1837-05', '1837-09', 'EVENT TWO'], ['1837-10', '1838-03', 'EVENT THREE'], ['1838-04', '1838-09', 'EVENT FOUR'], ['1838-10', '1839-03', 'EVENT FIVE'], ['1839-04', '1839-10', 'EVENT SIX']].map(([from, to, label]) => ({ from, to, label })); });
add('TimelineChart', 'milestones-max', 'milestones at max_milestones inside the axis', (p) => { p.chart.milestones = [['1837-03', 'ACT PASSES'], ['1838-01', 'FIRST FAILURE'], ['1838-09', 'SECOND FAILURE'], ['1839-06', 'THE INQUIRY']].map(([at, label]) => ({ at, label })); });

// --- successors (lib-2.12): the original's envelope cases
// run against the successor builder on the original's golden
// base — the props dialect is shared by design, so every
// edge the original is held to is an edge the successor is
// held to. (Coverage was missing at the Stage-2 landings;
// CI's edge-grid job caught it, 2026-12-03.)
add('MoneyFlow2', 'base', 'golden base, unmutated', () => {});
add('MoneyFlow2', 'sources-min', 'sources at min_sources', (p) => { p.flow.sources = [{ label: 'LOCAL DEPOSITS', value: 500, valueText: '$500k' }, { label: 'BORROWED COIN', value: 276, valueText: '$276k' }]; });
add('MoneyFlow2', 'sources-max', 'sources at max_sources', (p) => { p.flow.sources = [200, 180, 150, 120, 80, 46].map((v, i) => ({ label: `SOURCE ${i + 1}`, value: v, valueText: `$${v}k` })); });
add('DualLineChart2', 'base', 'golden base, unmutated', () => {});
add('DualLineChart2', 'points-min', 'both series at min_points', (p) => { for (const ser of p.chart.series) { ser.points = ser.points.slice(0, 2); ser.points[1].valueText = ser.points[1].valueText || `${ser.points[1].value}`; } });
add('DualLineChart2', 'points-max', 'both series at max_points', (p) => { for (const [si, ser] of p.chart.series.entries()) ser.points = Array.from({ length: L('DualLineChart').max_points }, (_, i) => { const v = 90 + ((i * 37 + si * 11) % 60); return { label: `P${i + 1}`, value: v, valueText: `${v}` }; }); });
add('DualLineChart2', 'crossing', 'the two series cross mid-chart and end close — callouts and end names must stay clear of each other', (p) => { p.chart.series[0].points = [{ label: '1958', value: 30, valueText: '30' }, { label: '1962', value: 55 }, { label: '1966', value: 80, valueText: '80' }, { label: '1971', value: 52, valueText: '52' }]; p.chart.series[1].points = [{ label: '1958', value: 78, valueText: '78' }, { label: '1962', value: 60 }, { label: '1966', value: 35, valueText: '35' }, { label: '1971', value: 50, valueText: '50' }]; });
add('TimelineChart2', 'base', 'golden base, unmutated', () => {});
add('TimelineChart2', 'events-max', 'events at max_events inside the axis', (p) => { p.chart.events = [['1837-01', '1837-04', 'EVENT ONE'], ['1837-05', '1837-09', 'EVENT TWO'], ['1837-10', '1838-03', 'EVENT THREE'], ['1838-04', '1838-09', 'EVENT FOUR'], ['1838-10', '1839-03', 'EVENT FIVE'], ['1839-04', '1839-10', 'EVENT SIX']].map(([from, to, label]) => ({ from, to, label })); });
add('TimelineChart2', 'milestones-max', 'milestones at max_milestones inside the axis', (p) => { p.chart.milestones = [['1837-03', 'ACT PASSES'], ['1838-01', 'FIRST FAILURE'], ['1838-09', 'SECOND FAILURE'], ['1839-06', 'THE INQUIRY']].map(([at, label]) => ({ at, label })); });
add('ShareDonut2', 'base', 'golden base, unmutated', () => {});
add('ShareDonut2', 'segments-min', 'segments at min_segments', (p) => { p.chart.segments = [{ label: 'REAL COIN', value: 30, valueText: '30%' }, { label: 'PAPER', value: 70, valueText: '70%' }]; p.chart.highlight = 'PAPER'; });
add('ShareDonut2', 'segments-max', 'segments at max_segments', (p) => { p.chart.segments = [40, 25, 15, 10, 6, 4].map((v, i) => ({ label: `PART ${i + 1}`, value: v, valueText: `${v}%` })); p.chart.highlight = 'PART 1'; });
add('UnitGrid2', 'base', 'golden base, unmutated', () => {});
add('UnitGrid2', 'highlight-min', 'highlighted at 1', (p) => { p.chart.highlighted = 1; p.chart.countText = '1 OF 100'; });
add('UnitGrid2', 'highlight-max', 'highlighted at total - 1', (p) => { p.chart.highlighted = 99; p.chart.countText = '99 OF 100'; });
add('SlopeChart2', 'base', 'golden base, unmutated', () => {});
add('SlopeChart2', 'lines-min', 'lines at min_lines', (p) => { p.chart.lines = p.chart.lines.slice(0, 2); p.chart.highlight = 'MICHIGAN'; });
add('SlopeChart2', 'lines-max', 'lines at max_lines, values spread so no labels collide', (p) => { p.chart.lines = [5, 23, 41, 59, 77, 95].map((b, i) => ({ label: `LINE ${i + 1}`, before: b, beforeText: `${b}`, after: 95 - b, afterText: `${95 - b}` })); p.chart.highlight = 'LINE 1'; });
add('TimeBreakdown2', 'base', 'golden base, unmutated', () => {});
add('TimeBreakdown2', 'segments-min', 'segments at min_segments, both sides summing to their totals', (p) => { p.chart.segments = [{ label: 'SPECIE', before: 60, beforeText: '60%', after: 30, afterText: '30%' }, { label: 'PAPER', before: 40, beforeText: '40%', after: 70, afterText: '70%' }]; });
add('TimeBreakdown2', 'segments-max', 'segments at max_segments, both sides summing to their totals', (p) => { p.chart.segments = [[40, 10], [25, 20], [15, 30], [12, 25], [8, 15]].map(([b, a], i) => ({ label: `PART ${i + 1}`, before: b, beforeText: `${b}%`, after: a, afterText: `${a}%` })); });
add('WaterfallChart2', 'base', 'golden base, unmutated', () => {});
add('WaterfallChart2', 'steps-max', 'steps at max_steps, still closing on the total', (p) => { p.chart.start.label = 'SPECIE'; if (p.chart.total) p.chart.total.label = 'LEFT'; p.chart.steps = [{ label: 'LOANS', value: -38, valueText: '-$38k' }, { label: 'REDEEMED', value: -27, valueText: '-$27k' }, { label: 'DEPOSITS', value: 19, valueText: '+$19k' }, { label: 'BORROW', value: 12, valueText: '+$12k' }, { label: 'FEES', value: -6, valueText: '-$6k' }, { label: 'REBATED', value: 6, valueText: '+$6k' }]; });
add('WaterfallChart2', 'labels-max', 'step labels at max_chars in spaced widest glyphs — the column slot is the binding width: expect a clean fail-closed layout rejection', (p) => { p.chart.steps = p.chart.steps.map((s) => ({ ...s, label: wspaced(L('WaterfallChart').label_max_chars) })); }, 1.6, 'reject-clean');
// --- NumberCard2 (R8-F4 root fix, 2026-12-04): the original's
// envelope cases run against the successor; the value-max
// expectation FLIPS — the count the original refuses (widest
// intermediate wider than the final-string plate) fits by
// construction under the successor, whose plate is sized to
// the widest enumerated string. The new count-unfittable case
// carries the successor's own fail-closed boundary.
add('NumberCard2', 'base', 'golden base, unmutated', () => {});
add('NumberCard2', 'short-153', 'the E7_32 case: a 3-char value with <=4 unique chars (font-load measurement class)', (p) => { p.value = { text: '153', count: true, reveal: [0.4, 2.2], out: 5.8 }; });
add('NumberCard2', 'short-6pct', 'a 2-char value (percent)', (p) => { p.value = { text: '6%', count: true, reveal: [0.4, 2.2], out: 5.8 }; });
add('NumberCard2', 'value-max', 'value at max_chars, counted to the widest formatted number — under NumberCard2 the plate is sized to the widest enumerated string (104,000,000, 980px), so the count the original refuses FITS by construction: expect a pass (worst-case fit by construction, R8-F4 root fix)', (p) => { p.value = { text: '999,999,999', count: true, anchors: [{ at: 0.4, value: 0 }, { at: 2.4, value: 999999999 }], reveal: [0.4, 2.4], out: 5.8 }; });
add('NumberCard2', 'count-widths', 'count-up whose intermediate strings span 1..6 digits', (p) => { p.value = { text: '999,999', count: true, anchors: [{ at: 0.4, value: 0 }, { at: 2.4, value: 999999 }], reveal: [0.4, 2.4], out: 5.8 }; });
add('NumberCard2', 'decimal-count', 'the E8_09 case (library v2.3): a free count whose declared text carries a decimal — the held string must equal the declared text', (p) => { p.value = { text: '$64.5M', count: true, reveal: [0.4, 2.2], out: 5.8 }; });
add('NumberCard2', 'decimal-anchored', 'the anchored twin of decimal-count (library v2.3): anchors landing on a decimal the declared text carries', (p) => { p.value = { text: '$64.5M', count: true, anchors: [{ at: 0.4, value: 0 }, { at: 2.4, value: 64.5 }], reveal: [0.4, 2.4], out: 5.8 }; });
add('NumberCard2', 'count-unfittable', 'an anchored count swept through an intermediate so wide (1e24) that its widest enumerated string cannot fit the max width even at the minimum font — expect a clean fail-closed layout rejection at design time, never a static card (NumberCard2 worst-case fit, R8-F4 root fix)', (p) => { p.value = { text: '$1,000,000', count: true, anchors: [{ at: 0.4, value: 0 }, { at: 1.4, value: 1e24 }, { at: 2.4, value: 1000000 }], reveal: [0.4, 2.4], out: 5.8 }; }, 1.6, 'reject-clean');

// --- HeroObject (owner 2026-12-30): the reusable hero-object
// template. Base = the cross_section golden; the ledger cases
// swap the chart for the Living Ledger kind. Shots run 9 s (the
// goldens' window).
const HERO_LEDGER = () => clone(baseByTemplate.get('HeroObject') && goldens.shots.find((s) => s.shot_id === 'G-HeroObject-Ledger').props.chart);
add('HeroObject', 'base', 'golden base (cross_section, box profile, 4 stages), unmutated', () => {}, 1.6, 'pass', 9);
add('HeroObject', 'stages-min', 'cross_section at min_stages (load -> failure)', (p) => { p.chart.stages = [{ phase: 'load', at: 0.8, label: 'DESIGN LOAD' }, { phase: 'failure', at: 3.0, label: 'COLLAPSE' }]; }, 1.6, 'pass', 9);
add('HeroObject', 'profile-ibeam', 'cross_section, i_beam profile, crack at the 0.2 envelope edge', (p) => { p.chart.member.profile = 'i_beam'; p.chart.crack_at = 0.2; }, 1.6, 'pass', 9);
add('HeroObject', 'profile-eyebar', 'cross_section, eyebar profile, crack at the 0.8 envelope edge', (p) => { p.chart.member.profile = 'eyebar'; p.chart.crack_at = 0.8; }, 1.6, 'pass', 9);
add('HeroObject', 'stage-labels-max', 'stage labels at max_chars in spaced widest glyphs — the stage slot is the binding width: expect a clean fail-closed layout rejection', (p) => { p.chart.stages = p.chart.stages.map((s) => ({ ...s, label: wspaced(L('HeroObject').label_max_chars) })); }, 1.6, 'reject-clean', 9);
add('HeroObject', 'ledger-base', 'Living Ledger kind: 3 accounts, 3 entries', (p) => { p.chart = HERO_LEDGER(); }, 1.6, 'pass', 9);
add('HeroObject', 'ledger-max', 'Living Ledger at max_accounts and max_entries', (p) => { p.chart = HERO_LEDGER(); p.chart.accounts = [{ label: 'SAVERS' }, { label: 'BANK' }, { label: 'BORROWERS' }, { label: 'TREASURY' }]; p.chart.entries = [0.8, 1.8, 2.8, 3.8, 4.8].map((at, i) => ({ at, from: i % 4, to: (i + 1) % 4, label: `ENTRY ${i + 1}`, value: 10 * (i + 1), valueText: `$${10 * (i + 1)}M`, claim: 'EG' })); }, 1.6, 'pass', 9);
add('HeroObject', 'ledger-accounts-min', 'Living Ledger at min_accounts and min_entries', (p) => { p.chart = HERO_LEDGER(); p.chart.accounts = p.chart.accounts.slice(0, 2); p.chart.entries = [{ at: 1.0, from: 0, to: 1, label: 'NEW DEPOSITS', value: 5, valueText: '$5B', claim: 'EG' }]; }, 1.6, 'pass', 9);

// --- Storytelling shot templates (owner 2027-01-01): asset-less
// structured graphics (the runner builds no page for them). Base =
// the golden cast (4 members, grid) and the golden tweet card.
const NOASSET = (p, s) => { delete s.asset; };
const CAST5 = { name: 'Ryan Salame', role: 'Co-CEO, FTX Digital Markets', keyFact: 'Pleaded guilty, Sept 2023', status: { label: '7.5 years', tone: 'crimson' } };
const MEMBER = (i) => ({ name: `Member Number ${i + 1}`, role: 'Director of operations', keyFact: 'Signed the quarterly attestation letters', status: { label: 'Charged', tone: 'gold' } });
add('DossierCastGrid', 'base', 'golden base (4 members, grid, timed spotlight cues), no portraits -> monograms', NOASSET, 1.6, 'pass', 9);
add('DossierCastGrid', 'members-min', 'grid at min_members (2), one static activeIndex', (p, s) => { NOASSET(p, s); p.members = p.members.slice(0, 2); delete p.spotlight; p.activeIndex = 1; }, 1.6, 'pass', 9);
add('DossierCastGrid', 'members-max', 'grid at max_members (5): the narrowest cards, two-line badge', (p, s) => { NOASSET(p, s); p.members = [...p.members, clone(CAST5)]; }, 1.6, 'pass', 9);
add('DossierCastGrid', 'sequential-max', 'sequential layout at max_members with the roster row', (p, s) => { NOASSET(p, s); p.members = [...p.members, clone(CAST5)]; p.layout = 'sequential'; }, 1.6, 'pass', 9);
add('DossierCastGrid', 'fact-max', 'keyFact at fact_max_chars in widest glyphs on 5 cards — the card is the binding width: expect a clean fail-closed layout rejection', (p, s) => { NOASSET(p, s); p.members = [0, 1, 2, 3, 4].map(MEMBER); p.members[0].keyFact = wspaced(L('DossierCastGrid').fact_max_chars); }, 1.6, 'reject-clean', 9);
add('DossierCastGrid', 'title-max', 'title at title_max_chars in widest glyphs (single line): expect a clean fail-closed layout rejection', (p, s) => { NOASSET(p, s); p.title = W(L('DossierCastGrid').title_max_chars); }, 1.6, 'reject-clean', 9);
add('PrimaryArtifactCard', 'base', 'golden base (tweet, verified, gold highlight)', NOASSET);
add('PrimaryArtifactCard', 'email', 'email with exhibit stamp, crimson highlight across a paragraph', (p, s) => { NOASSET(p, s); Object.assign(p, { variant: 'email', from: 'J. Doe <jdoe@example-corp.com>', to: 'Finance Team <finance@example-corp.com>', timestamp: 'Tue, Aug 14, 2001, 9:12 AM', subject: 'Re: Q3 reserve adjustments', text: 'Please hold the reserve release until after the analyst call.\n\nWe cannot let these numbers reach the market before Thursday.', highlightPhrase: 'We cannot let these numbers reach the market', highlightColor: 'crimson', exhibitLabel: 'Exhibit 14' }); delete p.authorName; delete p.authorHandle; delete p.verified; });
add('PrimaryArtifactCard', 'headline', 'headline card at headline_max_lines with dek and byline', (p, s) => { NOASSET(p, s); Object.assign(p, { variant: 'headline', publication: 'The Ledger Review', section: 'Markets', timestamp: 'Nov 11, 2022', text: 'Crypto Exchange Files for Bankruptcy as Billions Go Missing', highlightPhrase: 'Billions Go Missing', dek: 'Customers rushed to withdraw funds that the platform could no longer cover.', byline: 'By Staff Reporters' }); delete p.authorName; delete p.authorHandle; delete p.verified; });
add('PrimaryArtifactCard', 'court-filing', 'court filing: highlight wraps across two lines, FILED stamp, line numbers', (p, s) => { NOASSET(p, s); Object.assign(p, { variant: 'court_filing', court: 'United States District Court\nSouthern District of New York', caseCaption: 'UNITED STATES OF AMERICA\n\n– v. –\n\nSAMUEL BANKMAN-FRIED,\nDefendant.', caseNumber: 'S6 22 Cr. 673 (LAK)', documentTitle: 'Superseding indictment', filedDate: 'Aug 14, 2023', text: 'The defendant misappropriated customer deposits and used those funds for venture investments, real estate purchases, and political contributions, while publicly representing that customer assets were safe.', highlightPhrase: 'used those funds for venture investments', highlightColor: 'crimson', pageLabel: 'Page 3 of 14' }); delete p.authorName; delete p.authorHandle; delete p.verified; });
add('PrimaryArtifactCard', 'tweet-max', 'tweet body at text_max_chars in widest glyphs — the card height is the binding bound: expect a clean fail-closed layout rejection', (p, s) => { NOASSET(p, s); p.text = wspaced(L('PrimaryArtifactCard').text_max_chars); delete p.highlightPhrase; }, 1.6, 'reject-clean');

// --- Second storytelling set (owner 2027-01-01): asset-less. Base =
// the golden flow (4 nodes, broken edge), map (3 stops) and code
// window (2 annotated highlights).
add('FlowNetworkDiagram', 'base', 'golden base (4 nodes, a broken edge with its warning callout)', NOASSET, 1.6, 'pass', 8);
add('FlowNetworkDiagram', 'nodes-max', 'max_nodes (6) auto layout with the zig-zag row, no header', (p, s) => { NOASSET(p, s); delete p.kicker; delete p.title; p.nodes = ['a', 'b', 'c', 'd', 'e', 'f'].map((id, i) => ({ id, label: `Party ${i + 1}`, role: 'Named entity', icon: 'building' })); p.edges = [['a', 'b'], ['b', 'c'], ['c', 'd'], ['d', 'e'], ['e', 'f']].map(([from, to]) => ({ from, to, value: '$1M' })); }, 1.6, 'pass', 8);
add('FlowNetworkDiagram', 'manual', 'manual layout: a triangle of three nodes', (p, s) => { NOASSET(p, s); p.layout = 'manual'; p.nodes = [{ id: 'a', label: 'Owner', x: 0.15, y: 0.2 }, { id: 'b', label: 'Engineer', x: 0.85, y: 0.2 }, { id: 'c', label: 'Fabricator', x: 0.5, y: 0.75 }]; p.edges = [{ from: 'a', to: 'b', label: 'Commission' }, { from: 'b', to: 'c', label: 'Design' }]; }, 1.6, 'pass', 8);
add('FlowNetworkDiagram', 'warning-max', 'warning at warning_max_chars in widest glyphs: expect a clean fail-closed layout rejection', (p, s) => { NOASSET(p, s); p.edges[3].warning = wspaced(L('FlowNetworkDiagram').warning_max_chars); }, 1.6, 'reject-clean', 8);
add('MapLocationZoom', 'base', 'golden base (3 stops, long flights, crimson final pin)', NOASSET, 1.6, 'pass', 15);
add('MapLocationZoom', 'street', 'one stop at street zoom with labelled overlays on the final hold', (p, s) => { NOASSET(p, s); p.kicker = 'Little Havana, Miami'; p.stops = [{ name: 'SW 8th St', lon: -80.2197, lat: 25.7655, zoom: 900, date: 'Calle Ocho', caption: 'The corridor at the centre of the story.' }]; p.introFrames = 20; p.travelFrames = 70; p.holdFrames = 110; p.overlays = [{ kind: 'road', label: 'SW 8th St', points: [[-80.233, 25.7652], [-80.2197, 25.7655], [-80.206, 25.7659]] }, { kind: 'river', points: [[-80.226, 25.779], [-80.215, 25.777], [-80.203, 25.7745]] }]; p.source = 'Map: Natural Earth; street overlay approximate'; }, 1.6, 'pass', 7);
add('MapLocationZoom', 'caption-max', 'caption at caption_max_chars in widest glyphs: expect a clean fail-closed layout rejection', (p, s) => { NOASSET(p, s); p.stops[0].caption = wspaced(L('MapLocationZoom').caption_max_chars); }, 1.6, 'reject-clean', 15);
add('CodeSpecTerminal', 'base', 'golden base (C excerpt, two annotated highlights)', NOASSET, 1.6, 'pass', 8);
add('CodeSpecTerminal', 'terminal', 'terminal log, no annotations (the wide window), prompts tokenised', (p, s) => { NOASSET(p, s); Object.assign(p, { variant: 'terminal', language: 'shell', windowTitle: 'build log', firstLineNumber: 1, code: '$ make test\nrunning 48 tests\ntest ledger::replay ... FAILED\n1 failed, 47 passed', highlights: [{ line: 3, fromFrame: 60, match: 'FAILED', tone: 'crimson' }] }); }, 1.6, 'pass', 8);
add('CodeSpecTerminal', 'spec-scroll', 'spec variant, 24 lines in a scrolling window, highlight near the end', (p, s) => { NOASSET(p, s); Object.assign(p, { variant: 'spec', language: 'spec', windowTitle: 'Clause table', firstLineNumber: 1, code: Array.from({ length: 24 }, (_, i) => `Clause ${i + 1}: value ${i * 3}`).join('\n'), highlights: [{ line: 21, fromFrame: 120, match: 'value 60', tone: 'gold' }], lineRevealFrames: 2 }); }, 1.6, 'pass', 8);
add('CodeSpecTerminal', 'line-wide', 'one code line far wider than the column: expect a clean fail-closed layout rejection', (p, s) => { NOASSET(p, s); p.code += '\n' + wspaced(120); }, 1.6, 'reject-clean', 8);

const missing = Object.keys(contracts.templates).filter((t) => !cases.some((c) => c.template === t));
if (missing.length) throw new Error(`grid does not cover templates: ${missing.join(', ')}`);
writeFileSync(out, JSON.stringify({ version: contracts.version, cases }, null, 1));
console.log(`edge grid: ${cases.length} cases covering ${new Set(cases.map((c) => c.template)).size} templates -> ${out}`);
