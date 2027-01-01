#!/usr/bin/env node
// Storytelling contrast gate (PR storytelling-guardrails, owner order
// 2027-01-01 07:36 EST). Zero-dependency WCAG 2.x check of the colours
// the five storytelling templates paint, read from the real sources:
// src/theme.ts (tokens), src/templates/storytelling/story-palette.ts
// (the storytelling tokens) and each template's *_THEME block plus its
// inline alpha() text colours.
//
//   text          every text token of a *_THEME block (and every inline
//                 `color` alpha of a token) against the background it is
//                 painted on — CHARCOAL and PLATE_BG over CHARCOAL for the
//                 dark templates (the worse of the two), INK paper for
//                 PrimaryArtifactCard's ink* keys. WCAG: >= 4.5:1 for text
//                 under 24 px, >= 3.0:1 for large text (>= 24 px) and
//                 graphics. The smallest painted storytelling text is
//                 measured from the real layout of the golden shots, so
//                 the threshold follows the layout, not an assumption.
//   size          no storytelling label under 18 px at 1080p (the
//                 owner's contrast-tool floor; the layout's own floor is
//                 the stricter 36 px, 30 px attribution — unchanged).
//   tokens        STORY_TEXT_FAINT >= 4.5:1 and STORY_CRIMSON_TEXT >=
//                 7.0:1 on every dark storytelling background, whatever
//                 the text size (owner targets).
//   graphics      the crimson and gold stroke tokens >= 3.0:1.
//   crimson-text  the crimson stroke/fill token (STORY_CRIMSON,
//                 T.CRIMSON, *_THEME.crimson) is never a text colour on a
//                 dark template — crimson words use STORY_CRIMSON_TEXT.
//                 The one reviewed exception: PrimaryArtifactCard's FILED
//                 / email stamp, crimson on the INK paper card (large
//                 stamp type, judged as large text on paper).
//
// Run:  node tools/contrast-check.mjs             (gate; exit 1 on failure)
//       node tools/contrast-check.mjs --self-test (red tests)
//       node tools/contrast-check.mjs --json      (measured ratios)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const LIB = path.resolve(HERE, '..');
const SRC = path.join(LIB, 'src');
const ST = path.join(SRC, 'templates', 'storytelling');
export const TEMPLATES = ['DossierCastGrid', 'PrimaryArtifactCard', 'FlowNetworkDiagram', 'MapLocationZoom', 'CodeSpecTerminal'];
export const MIN_TEXT = 4.5;
export const MIN_LARGE = 3.0;
export const LARGE_PX = 24;
export const MIN_PX = 18;
export const FAINT_MIN = 4.5;
export const CRIMSON_TEXT_MIN = 7.0;

// ------------------------------------------------------------ colour math
export function parseColor(s) {
  s = String(s).trim();
  let m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(s);
  if (m) {
    const h = m[1].length === 3 ? m[1].split('').map((c) => c + c).join('') : m[1];
    const n = parseInt(h, 16);
    return { rgb: [(n >> 16) & 255, (n >> 8) & 255, n & 255], a: 1 };
  }
  m = /^rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*(?:,\s*([\d.]+)\s*)?\)$/i.exec(s);
  if (m) return { rgb: [Number(m[1]), Number(m[2]), Number(m[3])], a: m[4] === undefined ? 1 : Number(m[4]) };
  throw new Error(`unparseable colour ${s}`);
}
export const over = (fg, bgRgb) => fg.rgb.map((v, i) => v * fg.a + bgRgb[i] * (1 - fg.a));
const lin = (c) => { c /= 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; };
export const luminance = ([r, g, b]) => 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
export function ratio(a, b) {
  const x = luminance(a); const y = luminance(b);
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
}
const hex = (rgb) => '#' + rgb.map((v) => Math.round(v).toString(16).padStart(2, '0')).join('').toUpperCase();
const r2 = (x) => Math.round(x * 100) / 100;

// ------------------------------------------------------------ token reading
/** Token name -> colour string, from theme.ts and story-palette.ts. */
export function readTokens(themeSrc, paletteSrc) {
  const tok = {};
  for (const m of themeSrc.matchAll(/export const (\w+) = '(#[0-9a-fA-F]{3,6}|rgba?\([^)]*\))'/g)) tok[m[1]] = m[2];
  for (const m of themeSrc.matchAll(/export const (\w+) = (\w+);/g)) if (tok[m[2]]) tok[m[1]] = tok[m[2]];
  const crim = /export const STORY_CRIMSON = (\w+);/.exec(paletteSrc);
  if (!crim || !tok[crim[1]]) throw new Error('story-palette.ts: STORY_CRIMSON must name a theme.ts token');
  tok.CRIMSON = tok[crim[1]];
  const ct = /export const STORY_CRIMSON_TEXT = '(#[0-9a-fA-F]{6})'/.exec(paletteSrc);
  if (!ct) throw new Error('story-palette.ts: STORY_CRIMSON_TEXT (#rrggbb) missing');
  tok.CRIMSON_TEXT = ct[1];
  const tf = /export const STORY_TEXT_FAINT = alpha\((\w+), ([\d.]+)\)/.exec(paletteSrc);
  if (!tf || !tok[tf[1]]) throw new Error('story-palette.ts: STORY_TEXT_FAINT = alpha(TOKEN, a) missing');
  tok.TEXT_FAINT = alphaOf(tok[tf[1]], Number(tf[2]));
  tok.TEXT_FAINT_ALPHA = tf[2];
  return tok;
}
function alphaOf(c, a) { const p = parseColor(c); return `rgba(${p.rgb.join(',')},${a})`; }

/** `T.X` / `alpha(T.X, a)` -> colour string (or null if not a token). */
export function resolveExpr(expr, tok) {
  expr = expr.trim();
  let m = /^T\.(\w+)$/.exec(expr);
  if (m) return tok[m[1]] ?? null;
  m = /^alpha\(T\.(\w+),\s*([\d.]+)\)$/.exec(expr);
  if (m && tok[m[1]]) return alphaOf(tok[m[1]], Number(m[2]));
  return null;
}

const TEXT_KEYS = new Set(['text', 'textMuted', 'textFaint', 'crimsonText', 'plain', 'keyword', 'string', 'number', 'literal', 'key', 'fn', 'comment', 'punct', 'prompt', 'specKey', 'ink', 'inkMuted', 'inkFaint']);

/** The *_THEME block entries {key, expr} of one template source
 * (nested objects such as CODE_THEME.syntax flattened). */
export function themeEntries(src) {
  const m = /export const (\w+_THEME) = \{([\s\S]*?)\n\} as const;/.exec(src);
  if (!m) return { name: null, entries: [] };
  const entries = [];
  for (const line of m[2].split('\n')) {
    const e = /^\s*(\w+):\s*(T\.\w+|alpha\(T\.\w+,\s*[\d.]+\)),?\s*$/.exec(line);
    if (e) entries.push({ key: e[1], expr: e[2] });
  }
  return { name: m[1], entries };
}

// ------------------------------------------------------------ the checks
export function evaluate({ tok, sources, minTextPx }) {
  const fails = [];
  const rows = [];
  const CH = parseColor(tok.CHARCOAL).rgb;
  const PLATE = over(parseColor(tok.PLATE_BG), CH);
  const PAPER = parseColor(tok.INK).rgb;
  const darkBgs = [['CHARCOAL', CH], ['PLATE_BG/CHARCOAL', PLATE]];
  const textMin = minTextPx < LARGE_PX ? MIN_TEXT : MIN_LARGE;
  const judge = (what, colour, bgs, min, kind) => {
    const fg = parseColor(colour);
    let worst = Infinity; let worstBg = '';
    for (const [bn, b] of bgs) { const c = ratio(over(fg, b), b); if (c < worst) { worst = c; worstBg = bn; } }
    rows.push({ what, kind, colour, on: worstBg, ratio: r2(worst), min });
    if (!(worst >= min)) fails.push(`${what}: ${r2(worst)}:1 on ${worstBg} (< ${min}:1 ${kind})`);
    return worst;
  };
  // tokens
  judge('STORY_TEXT_FAINT', tok.TEXT_FAINT, darkBgs, FAINT_MIN, 'token floor');
  judge('STORY_CRIMSON_TEXT', tok.CRIMSON_TEXT, darkBgs, CRIMSON_TEXT_MIN, 'token floor');
  judge('STORY_CRIMSON (stroke/fill)', tok.CRIMSON, darkBgs, MIN_LARGE, 'graphic');
  judge('GOLD (stroke)', tok.GOLD, darkBgs, MIN_LARGE, 'graphic');
  // per-template text
  for (const [name, src] of Object.entries(sources)) {
    const { name: theme, entries } = themeEntries(src);
    if (!theme) { fails.push(`${name}: no *_THEME block found`); continue; }
    for (const e of entries) {
      if (!TEXT_KEYS.has(e.key)) continue;
      const c = resolveExpr(e.expr, tok);
      if (!c) { fails.push(`${name} ${theme}.${e.key}: unresolvable ${e.expr}`); continue; }
      const onPaper = name === 'PrimaryArtifactCard' && e.key.startsWith('ink');
      judge(`${name} ${theme}.${e.key}`, c, onPaper ? [['INK paper', PAPER]] : darkBgs, textMin, `text (>= ${minTextPx} px)`);
    }
    const code = src.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/[^\n]*/g, '');
    for (const m of code.matchAll(/\bcolor(?:=\{|:\s*)[^{}\n]*?(alpha\(T\.\w+,\s*[\d.]+\))/g)) {
      const c = resolveExpr(m[1], tok);
      if (c) judge(`${name} inline color ${m[1]}`, c, name === 'PrimaryArtifactCard' ? [['INK paper', PAPER]] : darkBgs, textMin, `text (>= ${minTextPx} px)`);
    }
    // crimson stroke token used as a text colour
    code.split('\n').forEach((line, i) => {
      const asText = /(<Lines\b[^>]*\bcolor=\{[^}]*(?:\bT\.CRIMSON\b|_THEME\.crimson\b|\bSTORY_CRIMSON\b)(?!_TEXT))|(\bcolor:\s*(?:[^,}]*\?\s*)?(?:T\.CRIMSON\b|\w+_THEME\.crimson\b|STORY_CRIMSON\b)(?!_TEXT|Text))/.test(line);
      if (!asText) return;
      if (name === 'PrimaryArtifactCard' && /stampsOf\(|StampFrame/.test(line)) {
        judge(`${name} crimson stamp text (reviewed: on INK paper, large)`, tok.CRIMSON, [['INK paper', PAPER]], MIN_LARGE, 'large text on paper');
        return;
      }
      fails.push(`${name}.tsx:${i + 1}: the crimson stroke/fill token is used as a text colour — use STORY_CRIMSON_TEXT (T.CRIMSON_TEXT / storyToneText)`);
    });
  }
  if (minTextPx < MIN_PX) fails.push(`smallest storytelling label is ${minTextPx} px (< ${MIN_PX} px at 1080p)`);
  return { fails, rows, textMin };
}

/** Smallest painted label (px at 1080) over the golden storytelling shots. */
export async function minLabelPx() {
  const LAY = await import(pathToFileURL(path.join(SRC, 'layout.mjs')).href);
  const golden = JSON.parse(fs.readFileSync(path.join(LIB, 'goldens', 'golden-props.json'), 'utf8'));
  const env = golden.env ?? { width: 1920, height: 1080, fps: 30 };
  let min = Infinity;
  for (const s of golden.shots.filter((x) => TEMPLATES.includes(x.template))) {
    const g = LAY.layoutShot(s, env).elements.find((e) => e.kind === 'story').geometry;
    for (const l of g.labels) min = Math.min(min, l.size * (1080 / env.height));
  }
  return Math.round(min * 100) / 100;
}

function loadReal() {
  const tok = readTokens(fs.readFileSync(path.join(SRC, 'theme.ts'), 'utf8'), fs.readFileSync(path.join(ST, 'story-palette.ts'), 'utf8'));
  const sources = Object.fromEntries(TEMPLATES.map((t) => [t, fs.readFileSync(path.join(ST, `${t}.tsx`), 'utf8')]));
  return { tok, sources };
}

async function selfTest() {
  let fails = 0;
  const ok = (name, cond, detail = '') => { console.log(`${cond ? 'PASS' : 'FAIL'} ${name}${cond ? '' : ' — ' + detail}`); if (!cond) fails++; };
  ok('WCAG ratio: white on black is 21:1, equal colours 1:1', r2(ratio([255, 255, 255], [0, 0, 0])) === 21 && ratio([9, 9, 9], [9, 9, 9]) === 1);
  ok('alpha compositing over the background', hex(over(parseColor('rgba(242,236,225,0.5)'), [20, 22, 26])) === '#83817E');
  const { tok, sources } = loadReal();
  const base = evaluate({ tok, sources, minTextPx: 30 });
  ok('the real palette and templates pass', base.fails.length === 0, JSON.stringify(base.fails));
  const faint45 = { ...tok, TEXT_FAINT: 'rgba(242,236,225,0.45)' };
  ok('red: TEXT_FAINT at the old 0.45 alpha fails the 4.5:1 floor', evaluate({ tok: faint45, sources, minTextPx: 30 }).fails.some((f) => /STORY_TEXT_FAINT/.test(f)));
  ok('red: CRIMSON_TEXT = the stroke crimson fails the 7:1 floor', evaluate({ tok: { ...tok, CRIMSON_TEXT: tok.CRIMSON }, sources, minTextPx: 30 }).fails.some((f) => /STORY_CRIMSON_TEXT/.test(f)));
  const dim = { ...sources, FlowNetworkDiagram: sources.FlowNetworkDiagram.replace('  textFaint: T.TEXT_FAINT,', '  textFaint: alpha(T.INK, 0.2),') };
  ok('red: a template text token at INK 20 % fails', evaluate({ tok, sources: dim, minTextPx: 30 }).fails.some((f) => /FLOW_THEME\.textFaint/.test(f)));
  const crimsonText = { ...sources, MapLocationZoom: sources.MapLocationZoom + '\nconst X = () => <Lines l={g.kicker} color={MAP_THEME.crimson} />;\n' };
  ok('red: the crimson stroke token used as a text colour fails', evaluate({ tok, sources: crimsonText, minTextPx: 30 }).fails.some((f) => /crimson stroke\/fill token is used as a text colour/.test(f)));
  const inline = { ...sources, DossierCastGrid: sources.DossierCastGrid + "\nconst Y = () => <Lines l={a} color={alpha(T.INK, 0.25)} />;\n" };
  ok('red: an inline low-alpha text colour fails', evaluate({ tok, sources: inline, minTextPx: 30 }).fails.some((f) => /inline color alpha\(T\.INK, 0\.25\)/.test(f)));
  ok('red: a label under 18 px fails the size floor', evaluate({ tok, sources, minTextPx: 16 }).fails.some((f) => /< 18 px/.test(f)));
  const small = evaluate({ tok, sources, minTextPx: 20 });
  ok('text under 24 px is judged at 4.5:1 (not 3.0:1)', small.textMin === 4.5 && evaluate({ tok, sources, minTextPx: 30 }).textMin === 3.0);
  ok('red: a 20 px layout makes the 3.4:1 paper ink faint fail', small.fails.some((f) => /ARTIFACT_THEME\.inkFaint/.test(f)), JSON.stringify(small.fails));
  const px = await minLabelPx();
  ok(`the real golden layouts paint no label under 24 px (min ${px} px)`, px >= LARGE_PX);
  console.log(`\ncontrast-check self-test: ${fails ? `FAILED ${fails}` : 'ALL PASS'}`);
  return fails ? 1 : 0;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  if (process.argv.includes('--self-test')) process.exit(await selfTest());
  const { tok, sources } = loadReal();
  const minPx = await minLabelPx();
  const res = evaluate({ tok, sources, minTextPx: minPx });
  if (process.argv.includes('--json')) console.log(JSON.stringify({ minTextPx: minPx, textMin: res.textMin, rows: res.rows, fails: res.fails }, null, 1));
  else {
    for (const r of res.rows) console.log(`${r.ratio >= r.min ? 'PASS' : 'FAIL'} ${r.what} ${r.colour} on ${r.on}: ${r.ratio}:1 (min ${r.min}, ${r.kind})`);
    for (const f of res.fails) if (!res.rows.some((r) => f.startsWith(r.what))) console.log(`FAIL ${f}`);
  }
  console.log(`contrast-check: ${res.fails.length ? `FAILED ${res.fails.length}` : 'ALL PASS'} (smallest label ${minPx} px -> text min ${res.textMin}:1)`);
  process.exit(res.fails.length ? 1 : 0);
}
