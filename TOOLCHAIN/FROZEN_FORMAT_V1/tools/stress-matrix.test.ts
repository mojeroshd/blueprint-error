// Storytelling stress matrix (PR storytelling-guardrails, owner order
// 2027-01-01 07:36 EST): worst-case inputs across all five registered
// storytelling templates — empty strings, 60-character unbreakable
// names, huge numbers, the min / max schema counts and one past them,
// invalid references, antimeridian and near-identical geo stops,
// 120-character code lines.
//
// Every case must end in exactly one of two clean outcomes:
//   * a refusal — a LimitError from layout (or a Zod issue from the
//     template's own schema) with a readable message (never a TypeError,
//     "undefined", "NaN" or a stack from a crash); or
//   * a layout whose every painted label sits inside the title-safe
//     rectangle, is at least the 36 px floor (30 px attribution), holds
//     each of its measured lines (no clipped text), carries no NaN /
//     Infinity geometry, and whose server-rendered markup at fixed
//     frames carries no NaN / Infinity in any SVG or style attribute.
//
// Run (CI, Node 24):  node TOOLCHAIN/FROZEN_FORMAT_V1/tools/stress-matrix.test.ts --node-modules <tree>
// Node 22:            node --experimental-strip-types ... (same args)
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { SRC, ST, STORY_TEMPLATES, goldenShots, importTs, nodeModules, reporter, requireTree } from './story_test_harness.mjs';

const NM: string = nodeModules();
const { check, done } = reporter('stress-matrix.test');
const req = requireTree(NM, ['esbuild', 'remotion', 'react', 'react-dom', 'zod']);
const LAY = await import(pathToFileURL(path.join(SRC, 'layout.mjs')).href);
const LIM = JSON.parse(fs.readFileSync(path.join(SRC, 'limits.json'), 'utf8'));
const { env, shots } = goldenShots();
const G = (t: string) => JSON.parse(JSON.stringify(shots.find((s: any) => s.template === t)));

// Markup bundle (the real library entry) with a frame-driven remotion shim.
const shimDir = fs.mkdtempSync(path.join(process.env.TMPDIR ?? '/tmp', 'stress-shim-'));
const shim = path.join(shimDir, 'remotion-shim.mjs');
fs.writeFileSync(shim, `
export * from ${JSON.stringify(req.resolve('remotion'))};
export const useCurrentFrame = () => globalThis.__STRESS__.frame;
export const useVideoConfig = () => globalThis.__STRESS__.config;
export const delayRender = () => 0;
export const continueRender = () => {};
export const staticFile = (f) => '/static/' + f;
import { createElement as __ce } from 'react';
export const Img = ({ maxRetries, onError, ...p }) => __ce('img', p);
`);
const entry = path.join(shimDir, 'entry.tsx');
fs.writeFileSync(entry, `
import React from 'react';
import { renderToString } from 'react-dom/server';
export * from ${JSON.stringify(path.join(SRC, 'index.ts'))};
${STORY_TEMPLATES.map((t) => `export * as ${t} from ${JSON.stringify(path.join(ST, t + '.tsx'))};`).join('\n')}
export * as motion from ${JSON.stringify(path.join(ST, 'motion.ts'))};
export { React, renderToString };
`);
const { mod: lib0 } = await importTs(NM, entry, { shims: { remotion: shim } });
// Template painters (TEMPLATES) from the library entry; schemas, default
// props from each template file, motion presets from ./motion.ts.
const lib: any = { ...Object.assign({}, ...STORY_TEMPLATES.map((t) => lib0[t])), ...lib0.motion, TEMPLATES: lib0.TEMPLATES, React: lib0.React, renderToString: lib0.renderToString };
const SCHEMA: Record<string, any> = {
  DossierCastGrid: lib.dossierCastGridSchema, PrimaryArtifactCard: lib.primaryArtifactCardSchema,
  FlowNetworkDiagram: lib.flowNetworkDiagramSchema, MapLocationZoom: lib.mapLocationZoomSchema, CodeSpecTerminal: lib.codeSpecTerminalSchema,
};
check('every template exports its Zod schema and defaultProps', STORY_TEMPLATES.every((t) => SCHEMA[t] && lib[t[0].toLowerCase() + t.slice(1) + 'DefaultProps']));
check('every defaultProps parses against its own schema', STORY_TEMPLATES.every((t) => SCHEMA[t].safeParse(lib[t[0].toLowerCase() + t.slice(1) + 'DefaultProps']).success));
check('motion presets: STAGGER {step 4, max 24, maxMovers 3}; EASE SETTLE/GLIDE/EXIT/PRESS land on 0 and 1',
  lib.STAGGER.step === 4 && lib.STAGGER.max === 24 && lib.STAGGER.maxMovers === 3
  && ['SETTLE', 'GLIDE', 'EXIT', 'PRESS'].every((k) => Math.abs(lib.EASE[k](0)) < 1e-9 && Math.abs(lib.EASE[k](1) - 1) < 1e-9));
check('motion presets: every EASE curve is monotone (no overshoot on data geometry)', ['SETTLE', 'GLIDE', 'EXIT', 'PRESS'].every((k) => {
  let prev = -1; for (let i = 0; i <= 100; i++) { const v = lib.EASE[k](i / 100); if (v < prev - 1e-9 || v > 1 + 1e-9) return false; prev = v; } return true;
}));
check('motion presets: stagger caps at STAGGER.max; dwell grows with words, never under 18 f',
  lib.stagger(0) === 0 && lib.stagger(3) === 12 && lib.stagger(50) === 24 && lib.stagger(2, 7) === 14 && lib.dwell(0) === 18 && lib.dwell(20) > lib.dwell(5));

const SAFE = LIM.global.safe_margin_px_at_1080;
const BAD_MSG = /TypeError|ReferenceError|Cannot read|undefined|\bNaN\b|is not a function|Maximum call stack/;

function walkNums(o: any, at: string, out: string[]) {
  if (typeof o === 'number') { if (!Number.isFinite(o)) out.push(at); return; }
  if (!o || typeof o !== 'object') return;
  for (const [k, v] of Object.entries(o)) {
    if (k === 'to' && v === Infinity) continue; // an element window open to the shot's end
    walkNums(v, `${at}.${k}`, out);
  }
}

type Case = { name: string; shot: any; expect?: 'ok' | 'refuse' | 'either'; refuse?: RegExp };
const cases: Case[] = [];
const add = (tpl: string, name: string, mutate: (p: any, s: any) => void, expect: Case['expect'] = 'either', refuse?: RegExp) => {
  const s = G(tpl); s.shot_id = `S-${tpl}-${cases.length}`; mutate(s.props, s); cases.push({ name: `${tpl}: ${name}`, shot: s, expect, refuse });
};
const LONG60 = 'Wolfeschlegelsteinhausenbergerdorffvoralternwarengewissenhaft';
const HUGE = '$18,446,744,073,709,551,615';

// DossierCastGrid
add('DossierCastGrid', 'golden', () => {}, 'ok');
add('DossierCastGrid', 'empty title', (p) => { p.title = ''; }, 'refuse');
add('DossierCastGrid', 'empty member name', (p) => { p.members[0].name = ''; }, 'refuse');
add('DossierCastGrid', '60-char unbreakable name', (p) => { p.members[0].name = LONG60; });
add('DossierCastGrid', 'huge number key fact', (p) => { p.members[1].keyFact = `Owed ${HUGE} to creditors`; });
add('DossierCastGrid', 'min count (2 members)', (p) => { p.members = p.members.slice(0, 2); p.spotlight = (p.spotlight ?? []).filter((c: any) => c.index === null || c.index < 2); }, 'ok');
add('DossierCastGrid', 'max count (5 members)', (p) => { while (p.members.length < 5) p.members.push({ ...p.members[0], name: `Member ${p.members.length}` }); });
add('DossierCastGrid', 'one past max (6 members)', (p) => { while (p.members.length < 6) p.members.push({ ...p.members[0], name: `Member ${p.members.length}` }); }, 'refuse');
add('DossierCastGrid', 'one under min (1 member)', (p) => { p.members = p.members.slice(0, 1); p.spotlight = []; }, 'refuse');
add('DossierCastGrid', 'invalid spotlight ref', (p) => { p.spotlight = [{ fromFrame: 30, index: 9 }]; }, 'refuse', /not a member index/);
// PrimaryArtifactCard
add('PrimaryArtifactCard', 'golden', () => {}, 'ok');
add('PrimaryArtifactCard', 'empty text', (p) => { p.text = ''; }, 'refuse');
add('PrimaryArtifactCard', '60-char unbreakable author', (p) => { p.authorName = LONG60; });
add('PrimaryArtifactCard', 'huge numbers in the text', (p) => { p.text = `Customer liabilities of ${HUGE} against ${HUGE} in assets.`; p.highlightPhrase = HUGE; });
add('PrimaryArtifactCard', 'invalid highlight ref (phrase not in text)', (p) => { p.highlightPhrase = 'this phrase is nowhere'; }, 'refuse');
// FlowNetworkDiagram
add('FlowNetworkDiagram', 'golden', () => {}, 'ok');
add('FlowNetworkDiagram', 'empty node label', (p) => { p.nodes[0].label = ''; }, 'refuse');
add('FlowNetworkDiagram', '60-char unbreakable node label', (p) => { p.nodes[0].label = LONG60; });
add('FlowNetworkDiagram', 'huge number edge value', (p) => { p.edges[0].value = HUGE; });
add('FlowNetworkDiagram', 'one past max edges (9)', (p) => { while (p.edges.length < 9) p.edges.push({ from: p.nodes[0].id, to: p.nodes[1].id }); }, 'refuse');
add('FlowNetworkDiagram', 'one past max nodes (7)', (p) => { while (p.nodes.length < 7) p.nodes.push({ id: `n${p.nodes.length}`, label: `Node ${p.nodes.length}` }); }, 'refuse');
add('FlowNetworkDiagram', 'one under min nodes (2)', (p) => { p.nodes = p.nodes.slice(0, 2); }, 'refuse');
add('FlowNetworkDiagram', 'invalid edge ref (unknown node)', (p) => { p.edges[0].to = 'ghost'; }, 'refuse');
add('FlowNetworkDiagram', 'invalid spotlight ref', (p) => { p.spotlight = [{ fromFrame: 20, nodeId: 'ghost' }]; }, 'refuse', /is not a node/);
add('FlowNetworkDiagram', 'edgeStarts not increasing', (p) => { p.edgeStarts = p.edges.map(() => 30); }, 'refuse', /strictly increasing/);
add('FlowNetworkDiagram', 'edgeStarts wrong length', (p) => { p.edgeStarts = [10]; }, 'refuse', /one frame per edge/);
// MapLocationZoom
add('MapLocationZoom', 'golden', () => {}, 'ok');
add('MapLocationZoom', 'empty stop name', (p) => { p.stops[0].name = ''; }, 'refuse');
add('MapLocationZoom', '60-char unbreakable stop name', (p) => { p.stops[0].name = LONG60; });
add('MapLocationZoom', 'antimeridian stops (179.9 E -> 179.9 W)', (p) => { p.stops = [{ name: 'Suva side', lon: 179.9, lat: -16.5, zoom: 8 }, { name: 'Taveuni side', lon: -179.9, lat: -16.8, zoom: 8 }]; });
add('MapLocationZoom', 'near-identical stops (0.0001 deg apart)', (p) => { p.stops = [{ name: 'Gate A', lon: -73.9857, lat: 40.7484, zoom: 400 }, { name: 'Gate B', lon: -73.9856, lat: 40.7484, zoom: 400 }]; });
add('MapLocationZoom', 'polar edge stops (lat +-84)', (p) => { p.stops = [{ name: 'North', lon: 0, lat: 84 }, { name: 'South', lon: 0, lat: -84 }]; });
add('MapLocationZoom', 'min count (1 stop)', (p) => { p.stops = p.stops.slice(0, 1); }, 'ok');
add('MapLocationZoom', 'one past max stops (4)', (p) => { while (p.stops.length < 4) p.stops.push({ name: `Stop ${p.stops.length}`, lon: 10 * p.stops.length, lat: 10 }); }, 'refuse', /1\.\.3 stops/);
add('MapLocationZoom', 'lat outside Mercator', (p) => { p.stops[0].lat = 89.9; }, 'refuse');
add('MapLocationZoom', 'arriveFrames hold < 18 f', (p) => { p.arriveFrames = p.stops.map((_: any, i: number) => 90 + i * 70); }, 'refuse', /held/);
add('MapLocationZoom', 'arriveFrames = default cadence', (p) => { p.arriveFrames = [90, 231, 372]; }, 'ok');
// CodeSpecTerminal
add('CodeSpecTerminal', 'golden', () => {}, 'ok');
add('CodeSpecTerminal', 'empty code', (p) => { p.code = ''; p.highlights = []; }, 'refuse');
add('CodeSpecTerminal', '120-char code line', (p) => { p.code += '\n' + 'x'.repeat(120); }, 'refuse', /wider than the/);
add('CodeSpecTerminal', '120-char code line without annotations', (p) => { p.code = 'y'.repeat(120); p.firstLineNumber = 1; p.highlights = []; }, 'refuse', /wider than the/);
add('CodeSpecTerminal', 'huge line numbers (9 digits)', (p) => { p.firstLineNumber = 999999990; p.highlights.forEach((h: any, i: number) => { h.line = 999999991 + i; }); });
add('CodeSpecTerminal', 'max count (40 lines, scrolled)', (p) => { p.code = Array.from({ length: 40 }, (_, i) => `\tline_${i} = ${i};`).join('\n'); p.firstLineNumber = 1; p.highlights = [{ line: 35, fromFrame: 60, match: 'line_34' }]; p.reveal = 'all'; });
add('CodeSpecTerminal', 'one past max lines (41)', (p) => { p.code = Array.from({ length: 41 }, (_, i) => `v${i};`).join('\n'); p.firstLineNumber = 1; p.highlights = []; }, 'refuse', /1\.\.40 lines/);
add('CodeSpecTerminal', 'invalid highlight line ref', (p) => { p.highlights[0].line = 1; }, 'refuse', /not a displayed line/);
add('CodeSpecTerminal', 'invalid highlight match (never guessed)', (p) => { p.highlights[0].match = 'PAYLOAD'; }, 'refuse', /never guessed/);

const measure = LAY.measureText;
for (const c of cases) {
  const tpl = c.shot.template;
  const z = SCHEMA[tpl].safeParse(c.shot.props);
  let lay: any = null; let err = '';
  try { lay = LAY.layoutShot(c.shot, env); } catch (e: any) { err = `${e?.name}: ${e?.message}`; if (e?.name !== 'LimitError' && !/LimitError/.test(e?.constructor?.name ?? '')) err = `CRASH ${err}`; }
  if (err) {
    check(`${c.name} -> clean refusal`, c.expect !== 'ok' && !err.startsWith('CRASH') && !BAD_MSG.test(err) && (!c.refuse || c.refuse.test(err)), err);
    continue;
  }
  if (c.expect === 'refuse') {
    // Layout accepted: the template's own schema must be the refusal.
    check(`${c.name} -> refused (by Zod when layout admits it)`, !z.success && z.error.issues.every((i: any) => i.message && !BAD_MSG.test(i.message)), z.success ? 'layout AND schema accepted it' : JSON.stringify(z.error.issues));
    continue;
  }
  const g = lay.elements.find((e: any) => e.kind === 'story')?.geometry;
  const nonFinite: string[] = []; walkNums(g, 'geometry', nonFinite);
  const outside = g.labels.filter((l: any) => l.x < SAFE - 0.5 || l.y < SAFE - 0.5 || l.x + l.w > env.width - SAFE + 0.5 || l.y + l.h > env.height - SAFE + 0.5);
  const small = g.labels.filter((l: any) => l.size < (l.attribution ? 30 : 36) - 0.01);
  const clipped = g.labels.filter((l: any) => (l.lines ?? [l.text]).some((ln: string) => ln && measure(ln, l.fontKey, l.size, l.ls ?? 0) > l.w + 0.75));
  let markupBad = '';
  const dur = Math.round(c.shot.duration_s * env.fps);
  for (const f of [0, Math.floor(dur / 2), dur - 1]) {
    (globalThis as any).__STRESS__ = { frame: f, config: { width: env.width, height: env.height, fps: env.fps, durationInFrames: dur, id: 'stress' } };
    let html = '';
    try { html = lib.renderToString(lib.React.createElement(lib.TEMPLATES[tpl], { shot: c.shot })); } catch (e: any) { markupBad = `render crash at frame ${f}: ${e?.message}`; break; }
    const bad = [...html.matchAll(/\s([a-zA-Z-:]+)="([^"]*)"/g)].find(([, , v]) => /\bNaN\b|\bInfinity\b/.test(v));
    if (bad) { markupBad = `frame ${f} ${bad[1]}="${bad[2].slice(0, 80)}"`; break; }
  }
  check(`${c.name} -> lays out clean (inside titleSafe, >= floor, unclipped, finite, markup finite)`,
    c.expect !== 'refuse' && z.success && !nonFinite.length && !outside.length && !small.length && !clipped.length && !markupBad,
    JSON.stringify({ zod: z.success ? 'ok' : z.error.issues.slice(0, 2), nonFinite: nonFinite.slice(0, 3), outside: outside.map((l: any) => l.role), small: small.map((l: any) => l.role), clipped: clipped.map((l: any) => l.role), markupBad }));
}
check(`matrix covers all five templates (${cases.length} cases)`, STORY_TEMPLATES.every((t) => cases.some((c) => c.shot.template === t)) && cases.length >= 40);
done();
