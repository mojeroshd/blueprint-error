#!/usr/bin/env node
// Storytelling shot templates smoke (owner order 2027-01-01):
// DossierCastGrid + PrimaryArtifactCard, and the second set
// FlowNetworkDiagram + MapLocationZoom + CodeSpecTerminal (stage 1b:
// pure helpers — easing, flow timing / spotlight, map camera / timeline,
// code tokenizer / exact match / scroll — and their real layout and
// refusals; stage 2: markup at fixed frames, HTML byte-identical per
// frame; stage 3: stills rendered twice within the tolerance below, and
// a one-box 1 px layout shift that must FAIL that tolerance).
//
// Three deterministic stages, one exit code:
//   1. Unit: the pure helpers (story-geometry.mjs) — findPhraseRange
//      (exact, occurrence, case-insensitive fallback, refusal), the
//      spotlight cue state before / during / after a cue, deterministic
//      initials + monogram shade, line segments of a wrapped phrase — and
//      the real layout (layoutShot) of both templates: a phrase that
//      wraps across two painted lines, painted-text floors, refusals.
//   2. Markup: bundles the real library entry (src/index.ts) with esbuild
//      from the pinned bootstrap tree and renders both registered shot
//      templates with react-dom/server at fixed frames: the highlight
//      sweep marks every phrase word on BOTH lines once complete and none
//      before it starts; the spotlight dims/raises the right card before,
//      during and after a cue; an omitted portrait paints the monogram;
//      two renders of the same frame are byte-identical.
//   3. Pixels (unless --no-pixels): bundles a tiny Remotion project with
//      @remotion/bundler and renders real stills with @remotion/renderer
//      (headless Chrome): a cast whose portrait src is BROKEN (404) and
//      one with no portrait must finish rendering (the <Img> onError ->
//      monogram state flip releases delayRender; no hang, no cancel) and
//      paint the monogram disc; a court filing whose highlight wraps two
//      lines paints the crimson marker on both line bands; each still
//      rendered twice hashes identically.
//
// Run:
//   node TOOLCHAIN/FROZEN_FORMAT_V1/tools/storytelling_templates_smoke.mjs \
//     --node-modules TOOLCHAIN/FROZEN_FORMAT_V1/bootstrap/node_modules
// Exit 0 = pass, 1 = a check failed, 3 = cannot run (no tree).
import { createRequire } from 'node:module';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const LIB = path.resolve(HERE, '..');
const SRC = path.join(LIB, 'src');
const argi = process.argv.indexOf('--node-modules');
const NM = path.resolve(argi > 0 ? process.argv[argi + 1] : path.join(LIB, 'bootstrap', 'node_modules'));
const PIXELS = !process.argv.includes('--no-pixels');

const fails = [];
let ran = 0;
const check = (name, cond, detail = '') => {
  ran++;
  console.log(`${cond ? 'PASS' : 'FAIL'} ${name}${!cond && detail ? ' — ' + detail : ''}`);
  if (!cond) fails.push(name);
};

const golden = JSON.parse(fs.readFileSync(path.join(LIB, 'goldens', 'golden-props.json'), 'utf8'));
const env = golden.env ?? { width: 1920, height: 1080, fps: 30 };
const G_CAST = golden.shots.find((s) => s.template === 'DossierCastGrid');
const G_ART = golden.shots.find((s) => s.template === 'PrimaryArtifactCard');
check('golden props carry a DossierCastGrid and a PrimaryArtifactCard shot', !!G_CAST && !!G_ART);
const clone = (o) => JSON.parse(JSON.stringify(o));

// A court filing whose highlight wraps across two painted lines.
const PHRASE = 'used those funds for venture investments';
const FILING = {
  shot_id: 'T-Filing', template: 'PrimaryArtifactCard', duration_s: 6,
  props: {
    variant: 'court_filing',
    court: 'United States District Court\nSouthern District of New York',
    caseCaption: 'UNITED STATES OF AMERICA\n\n– v. –\n\nSAMUEL BANKMAN-FRIED,\nDefendant.',
    caseNumber: 'S6 22 Cr. 673 (LAK)',
    documentTitle: 'Superseding indictment',
    text: 'The defendant misappropriated customer deposits and used those funds for venture investments, real estate purchases, and political contributions, while publicly representing that customer assets were safe.',
    highlightPhrase: PHRASE,
    highlightColor: 'crimson',
    highlightStartFrame: 30,
    highlightDurationFrames: 30,
    pageLabel: 'Page 3 of 14',
    source: 'Source: SDNY, S6 22 Cr. 673, Dkt. 115',
  },
};
const CAST = (photo) => {
  const s = clone(G_CAST);
  s.shot_id = 'T-Cast';
  s.props.members = s.props.members.map((m, i) => {
    const x = { ...m };
    delete x.photoSrc;
    if (i === 0 && photo) x.photoSrc = photo;
    return x;
  });
  return s;
};

// ------------------------------------------------------------ 1. unit
const SG = await import(pathToFileURL(path.join(SRC, 'templates', 'storytelling', 'story-geometry.mjs')).href);
const LAY = await import(pathToFileURL(path.join(SRC, 'layout.mjs')).href);
{
  const t = 'Assets are fine. FTX is fine. assets ARE FINE.';
  check('findPhraseRange: exact substring', JSON.stringify(SG.findPhraseRange(t, 'Assets are fine.')) === '[0,16]');
  check('findPhraseRange: second occurrence (highlightOccurrence=1)', JSON.stringify(SG.findPhraseRange(t, 'is fine', 0)) === '[21,28]'
    && SG.findPhraseRange('fine fine fine', 'fine', 2)?.[0] === 10);
  check('findPhraseRange: case-insensitive fallback when no exact match', JSON.stringify(SG.findPhraseRange(t, 'ftx IS FINE')) === '[17,28]');
  check('findPhraseRange: exact match wins over the fallback', SG.findPhraseRange(t, 'assets ARE FINE')?.[0] === 30);
  check('findPhraseRange: absent phrase / occurrence past the end -> null',
    SG.findPhraseRange(t, 'solvent') === null && SG.findPhraseRange(t, 'Assets', 5) === null && SG.findPhraseRange(t, '') === null);
  const segs = SG.lineSegments('and used those funds for', 50, [54, 80]);
  check('lineSegments: a phrase starting mid-line splits plain | highlighted',
    segs.length === 2 && segs[0].text === 'and ' && !segs[0].hl && segs[1].text === 'used those funds for' && segs[1].hl);

  const cues = SG.normalizeCues([{ fromFrame: 80, index: 0 }, { fromFrame: 0, index: null }, { fromFrame: 140, index: 9 }], 4);
  check('cues: sorted, out-of-cast index -> null', JSON.stringify(cues) === '[{"fromFrame":0,"index":null},{"fromFrame":80,"index":0},{"fromFrame":140,"index":null}]');
  const before = SG.resolveCue(79, cues);
  const at = SG.resolveCue(80, cues);
  const after = SG.resolveCue(139, cues);
  check('cue state before the cue: nobody spotlit', before.current === null && before.hasCue);
  check('cue state at the cue frame: transition starts from the previous state', at.current === 0 && at.previous === null && at.since === 80
    && SG.cueEmphasis(at, 0, 0) === 0 && SG.cueEmphasis(at, 1, 0) === 0);
  check('cue state during the transition: spotlit rises, others dim', SG.cueEmphasis(at, 0, 0.5) === 0.5 && SG.cueEmphasis(at, 1, 0.5) === -0.5);
  check('cue state after the transition settles: 1 spotlit, -1 dimmed', after.current === 0 && SG.cueEmphasis(after, 0, 1) === 1 && SG.cueEmphasis(after, 2, 1) === -1);
  check('cue state before any cue: no cue', SG.resolveCue(5, SG.normalizeCues([{ fromFrame: 10, index: 1 }], 3)).hasCue === false);
  check('initials are deterministic', SG.initialsOf('Sam Bankman-Fried') === 'SB' && SG.initialsOf('  gary  wang ') === 'GW' && SG.initialsOf('Plato') === 'P' && SG.initialsOf('') === '?');
  check('monogram shade is a stable hash of the name', SG.stableHash('Gary Wang') === SG.stableHash('Gary Wang')
    && SG.monogramShadeIndex('Gary Wang', 4) === SG.monogramShadeIndex(' gary wang ', 4)
    && new Set(['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H'].map((n) => SG.monogramShadeIndex(n, 4))).size > 1);

  const lay = (shot) => { try { return LAY.layoutShot(shot, env); } catch (e) { return { error: String(e.message) }; } };
  const f = lay(FILING);
  check('filing lays out', !f.error, f.error);
  const g = f.elements?.find((e) => e.kind === 'story')?.geometry;
  const body = g?.parts.find((p) => p.role === 'body');
  const hitLines = body ? body.lines.map((ln, i) => [i, body.offsets[i], ln]).filter(([, o, ln]) => g.range[0] < o + ln.length && g.range[1] > o) : [];
  check('filing highlight wraps across two painted lines (multi-line phrase)', hitLines.length === 2, JSON.stringify(body?.lines));
  check('filing highlight range is the exact phrase', g && g.text.slice(g.range[0], g.range[1]) === PHRASE);
  check('every painted label clears the phone floors', g && g.labels.every((l) => l.size >= (l.attribution ? 30 : 36) - 0.01));
  check('registration records every painted line', f.registration && f.registration.filter((r) => r.kind === 'story-label').length === g.labels.length);
  const bad = clone(FILING); bad.props.highlightPhrase = 'assets were solvent';
  check('a phrase not in the text refuses at layout (never guessed)', /not in the artifact text/.test(lay(bad).error ?? ''));
  const ci = clone(FILING); ci.props.highlightPhrase = 'USED THOSE FUNDS';
  check('a case-insensitive phrase lays out on the artifact\'s own characters', !lay(ci).error);
  const c = lay(CAST(null));
  check('cast lays out (no portraits)', !c.error, c.error);
  const cg = c.elements?.find((e) => e.kind === 'story')?.geometry;
  check('cast: every card carries its monogram initials', cg && cg.grid.cards.every((cd, i) => cd.monogram.label.text === SG.initialsOf(G_CAST.props.members[i].name)));
  const tight = CAST(null); tight.props.members.push({ name: 'Ryan Salame', role: 'Co-CEO, FTX Digital Markets', keyFact: 'Pleaded guilty to campaign-finance and money-transmitting charges, Sept 2023, and was sentenced to seven and a half years', status: { label: '7.5 years', tone: 'crimson' } });
  check('an over-long key fact refuses (fail closed, never clipped)', /does not fit/.test(lay(tight).error ?? ''), lay(tight).error);
  const credit = CAST(null); credit.credit = 'Photo: someone';
  check('a free-text credit on the shot refuses (credits ride in props.source)', /free-text credit/.test(lay(credit).error ?? ''));
  const cue = CAST(null); cue.props.spotlight = [{ fromFrame: 0, index: null }, { fromFrame: 400, index: 1 }];
  check('a spotlight cue outside the shot refuses', /inside the shot/.test(lay(cue).error ?? ''));
}


// ------------------------------------------- 1b. unit (second set)
// FlowNetworkDiagram / MapLocationZoom / CodeSpecTerminal (owner order
// 2027-01-01, second storytelling set): pure helpers + real layout.
const G_FLOW = golden.shots.find((s) => s.template === 'FlowNetworkDiagram');
const G_MAP = golden.shots.find((s) => s.template === 'MapLocationZoom');
const G_CODE = golden.shots.find((s) => s.template === 'CodeSpecTerminal');
check('golden props carry a FlowNetworkDiagram, a MapLocationZoom and a CodeSpecTerminal shot', !!G_FLOW && !!G_MAP && !!G_CODE);
{
  const lay = (shot) => { try { return LAY.layoutShot(shot, env); } catch (e) { return { error: String(e.message) }; } };
  // easing
  const e = SG.STORY_EASE;
  check('ease: cubic-bezier(0.65,0,0.35,1) pins 0, 0.5, 1 and is monotone',
    e(0) === 0 && e(1) === 1 && Math.abs(e(0.5) - 0.5) < 1e-6 && [0.1, 0.2, 0.3, 0.4, 0.6, 0.7, 0.8, 0.9].every((x, i, a) => i === 0 || e(x) > e(a[i - 1])));
  // flow timing + spotlight
  const tl = SG.flowTimeline(G_FLOW.props);
  check('flow: edge i starts at startFrame + i*stepFrames', JSON.stringify(tl.edgeStart) === '[18,58,98,138]' && tl.end === 164, JSON.stringify(tl));
  check('flow: progressive reveal — a node appears 12 frames before its first outgoing edge, a target when its edge lands',
    JSON.stringify(tl.appear) === '{"customers":6,"fiat":37.5,"alameda":77.5,"spend":117.5}', JSON.stringify(tl.appear));
  check('flow spotlight: the source first, then each landed target; a broken edge spotlights its source',
    SG.flowActiveNode(G_FLOW.props, tl, 0) === 'customers' && SG.flowActiveNode(G_FLOW.props, tl, 18 + 20) === 'fiat'
    && SG.flowActiveNode(G_FLOW.props, tl, 98 + 20) === 'spend' && SG.flowActiveNode(G_FLOW.props, tl, 138 + 20) === 'alameda');
  check('flow spotlight: timed cues override (null = nobody)',
    SG.flowActiveNode({ ...G_FLOW.props, spotlight: [{ fromFrame: 0, nodeId: null }, { fromFrame: 50, nodeId: 'spend' }] }, tl, 49) === null
    && SG.flowActiveNode({ ...G_FLOW.props, spotlight: [{ fromFrame: 0, nodeId: null }, { fromFrame: 50, nodeId: 'spend' }] }, tl, 50) === 'spend');
  // map camera
  const mtl = SG.mapTimeline(G_MAP.props);
  check('map: timeline intro + (travel + hold) per stop', mtl.end === 24 + 3 * (66 + 75) && mtl.segs[1].travelStart === 24 + 66 + 75, JSON.stringify(mtl));
  const held = SG.mapCameraAt(G_MAP.props, mtl.segs[1].arrive + 30, env);
  const at = SG.mapToScreen(SG.mercator(G_MAP.props.stops[1].lon, G_MAP.props.stops[1].lat), held, env);
  check('map: a held stop sits at the frame centre (its card and pin label are static boxes)',
    held.current === 1 && Math.abs(at.x - env.width / 2) < 1e-6 && Math.abs(at.y - env.height / 2) < 1e-6, JSON.stringify(at));
  const flying = SG.mapCameraAt(G_MAP.props, mtl.segs[1].travelStart + 30, env);
  check('map: mid-flight no stop is held and the camera pulls back for a long flight',
    flying.current === -1 && flying.zoom < 7, JSON.stringify(flying));
  check('map: the camera is a pure function of the frame', JSON.stringify(SG.mapCameraAt(G_MAP.props, 200, env)) === JSON.stringify(SG.mapCameraAt(G_MAP.props, 200, env)));
  check('map: drift zooms the hold by at most +14.4 %',
    Math.abs(SG.mapCameraAt(G_MAP.props, mtl.segs[0].arrive + 74, env).zoom / 14 - (1 + 74 * 0.0006)) < 1e-9);
  check('map: mercator / unprojectLat round-trip', Math.abs(SG.unprojectLat(SG.mercator(10, 51.5).y) - 51.5) < 1e-9);
  check('map: coordinate line', SG.formatLatLon(25.0443, -77.3504) === '25.04°N 77.35°W');
  // code
  const line = '    if acct.flags.allow_negative { // x';
  const toks = SG.tokenizeCode(line, 'rust');
  check('code tokenizer: tokens concatenate back to the line', toks.map((t) => t.text).join('') === line);
  check('code tokenizer: keyword, comment', toks.find((t) => t.text === 'if')?.kind === 'keyword' && toks[toks.length - 1].kind === 'comment');
  check('code tokenizer: C block comment and terminal prompt',
    SG.tokenizeCode('/* Read type */', 'c')[0].kind === 'comment'
    && SG.tokenizeCodeLine('$ grep -r allow_negative', 'shell', 'terminal')[0].kind === 'prompt');
  const sp = SG.splitCodeTokens(toks, 18, 32);
  check('code: a match splits tokens exactly (text preserved, only the match marked)',
    sp.map((t) => t.text).join('') === line && sp.filter((t) => t.inMatch).map((t) => t.text).join('') === 'allow_negative');
  check('code: findCodeMatch is exact (no case folding — never guessed)',
    JSON.stringify(SG.findCodeMatch('n2s(p, payload);', 'payload')) === '[7,14]' && SG.findCodeMatch('n2s(p, payload);', 'Payload') === null);
  const rows = SG.codeRows('\tif (x)\n\t\treturn 0;\r\n');
  check('code: rows — CRLF, trailing newline, tab = 4 columns', rows.length === 2 && rows[0].indent === 4 && rows[1].indent === 8 && rows[1].text === 'return 0;');
  check('code: scroll centres the row and clamps at both ends',
    SG.codeScrollFor(0, 20, 9) === 0 && SG.codeScrollFor(10, 20, 9) === 6 && SG.codeScrollFor(19, 20, 9) === 11);
  const st = SG.codeHighlightState([{ fromFrame: 10, toFrame: 20 }, { fromFrame: 30 }], 25);
  check('code: highlight state between a toFrame and the next start', st.active === -1 && st.last === 0);
  // real layout of the three goldens
  for (const gsh of [G_FLOW, G_MAP, G_CODE]) {
    const r = lay(gsh);
    check(`${gsh.template}: golden lays out`, !r.error, r.error);
    const g = r.elements?.find((x) => x.kind === 'story')?.geometry;
    check(`${gsh.template}: every painted label clears the 36 px floor (30 px source)`, g && g.labels.every((l) => l.size >= (l.attribution ? 30 : 36) - 0.01));
    check(`${gsh.template}: registration records every painted label`, r.registration && r.registration.filter((x) => x.kind === 'story-label').length === g.labels.length);
    // Editorial text is Playfair / EB Garamond; the bundled mono face
    // (plexmono400) paints CodeSpecTerminal's code rows and line numbers
    // and nothing else (owner order 2027-01-01 07:36 EST).
    check(`${gsh.template}: no theme-external font key`, g && g.labels.every((l) => /^(garamond|playfair)/.test(l.fontKey)
      || (gsh.template === 'CodeSpecTerminal' && l.fontKey === 'plexmono400' && ['code', 'line-number'].includes(l.role))));
    if (gsh.template === 'CodeSpecTerminal') {
      check('CodeSpecTerminal: every code row and line number is measured in the mono face', g && g.labels.filter((l) => ['code', 'line-number'].includes(l.role)).every((l) => l.fontKey === 'plexmono400')
        && g.labels.filter((l) => !['code', 'line-number'].includes(l.role)).every((l) => /^(garamond|playfair)/.test(l.fontKey)));
    }
  }
  const noSrc = (sh) => { const x = clone(sh); delete x.props.source; return x; };
  for (const gsh of [G_FLOW, G_MAP, G_CODE]) check(`${gsh.template}: no source refuses (RULES S06 citation)`, /requires props\.source/.test(lay(noSrc(gsh)).error ?? ''));
  const f1 = clone(G_FLOW); f1.props.edges[0].to = 'nobody';
  check('flow: an edge to a missing node refuses', /does not exist/.test(lay(f1).error ?? ''));
  const f2 = clone(G_FLOW); f2.props.edges[3].warning = 'The repayment path was never built, and when customers asked for their money in November 2022 the exchange had nothing left to send them.';
  check('flow: an over-long warning refuses (fail closed, never painted over)', /does not fit|overlaps/.test(lay(f2).error ?? ''), lay(f2).error);
  const f3 = clone(G_FLOW); f3.duration_s = 5;
  check('flow: the last edge must finish drawing inside the shot', /not inside the shot/.test(lay(f3).error ?? ''));
  const m1 = clone(G_MAP); m1.duration_s = 10;
  check('map: the last hold must end inside the shot', /after the shot/.test(lay(m1).error ?? ''));
  const m2 = clone(G_MAP); m2.props.stops.push({ name: 'Manhattan', lon: -74, lat: 40.7 });
  check('map: more than 3 stops refuses', /1\.\.3 stops/.test(lay(m2).error ?? ''));
  const c1 = clone(G_CODE); c1.props.code += '\n\tmemcpy(bp, pl, payload); /* copies payload bytes from the request into the response buffer */';
  check('code: a line wider than the code column refuses (never clipped)', /wider than the/.test(lay(c1).error ?? ''), lay(c1).error);
  const c2 = clone(G_CODE); c2.props.highlights[0].match = 'Payload';
  check('code: a match not on its line refuses (never guessed)', /never guessed/.test(lay(c2).error ?? ''));
  const c3 = clone(G_CODE); delete c3.props.highlights[0].toFrame; c3.props.highlights[1].fromFrame = 40;
  check('code: highlights must run in increasing order', /strictly increasing/.test(lay(c3).error ?? ''));
}

// ---------------------------------------------------------- 2. markup
if (!fs.existsSync(path.join(NM, 'esbuild')) || !fs.existsSync(path.join(NM, 'remotion'))) {
  console.error(`CANNOT RUN: no esbuild/remotion under ${NM} (npm ci in TOOLCHAIN/FROZEN_FORMAT_V1/bootstrap)`);
  process.exit(3);
}
const req = createRequire(path.join(NM, 'noop.js'));
const esbuild = req('esbuild');
const realRemotion = req.resolve('remotion');
const work = fs.mkdtempSync(path.join(os.tmpdir(), 'story-tpl-smoke-'));
{
  const shim = path.join(work, 'remotion-shim.mjs');
  fs.writeFileSync(shim, `
export * from ${JSON.stringify(realRemotion)};
export const useCurrentFrame = () => globalThis.__STORY_SMOKE__.frame;
export const useVideoConfig = () => globalThis.__STORY_SMOKE__.config;
export const delayRender = () => 0;
export const continueRender = () => {};
export const staticFile = (f) => '/static/' + f;
import { createElement as __ce } from 'react';
export const Img = ({ maxRetries, onError, ...p }) => __ce('img', p);
`);
  const entry = path.join(work, 'entry.tsx');
  fs.writeFileSync(entry, `
import React from 'react';
import { renderToString } from 'react-dom/server';
export * from ${JSON.stringify(path.join(SRC, 'index.ts'))};
export { React, renderToString };
`);
  const out = path.join(work, 'bundle.mjs');
  await esbuild.build({
    entryPoints: [entry], bundle: true, format: 'esm', platform: 'node', outfile: out, jsx: 'automatic',
    nodePaths: [NM],
    alias: { '@remotion/layout-utils': path.join(LIB, 'vendor', '@remotion', 'layout-utils') },
    plugins: [{ name: 'remotion-context-shim', setup(b) { b.onResolve({ filter: /^remotion$/ }, () => ({ path: shim })); } }],
    logLevel: 'error',
    banner: { js: "import { createRequire as __cr } from 'node:module'; const require = __cr(import.meta.url);" },
  });
  const lib = await import(pathToFileURL(out).href);
  const render = (C, shot, frame) => {
    globalThis.__STORY_SMOKE__ = { frame, config: { width: env.width, height: env.height, fps: env.fps, durationInFrames: Math.round(shot.duration_s * env.fps), id: 'story-smoke' } };
    return lib.renderToString(lib.React.createElement(C, { shot }));
  };
  check('both templates are registered in TEMPLATES', lib.TEMPLATES.DossierCastGrid === lib.DossierCastGrid && lib.TEMPLATES.PrimaryArtifactCard === lib.PrimaryArtifactCard);
  // Highlight sweep across the wrapped phrase.
  const words = PHRASE.split(' ');
  const sizesOf = (html) => [...html.matchAll(/<span data-hl-word="(\d+)" style="([^"]*)"/g)].map((m) => [Number(m[1]), (/background-size:([^;%]+)%/.exec(m[2]) ?? [])[1]]);
  let h0 = ''; let hMid = ''; let hEnd = ''; let hEnd2 = '';
  try {
    h0 = render(lib.PrimaryArtifactCard, FILING, 20);
    hMid = render(lib.PrimaryArtifactCard, FILING, 45);
    hEnd = render(lib.PrimaryArtifactCard, FILING, 90);
    hEnd2 = render(lib.PrimaryArtifactCard, FILING, 90);
  } catch (e) { check('PrimaryArtifactCard renders', false, `${e?.name}: ${e?.message}`); }
  if (hEnd) {
    const s0 = sizesOf(h0); const sm = sizesOf(hMid); const se = sizesOf(hEnd);
    check('markup: every phrase word is a marked span', se.length === words.length && se.map(([i]) => i).join() === words.map((_, i) => i).join(), JSON.stringify(se));
    check('markup: before the highlight starts no word is marked', s0.every(([, v]) => Number(v) === 0));
    check('markup: mid-sweep the first word is marked and the last is not', Number(sm[0][1]) === 100 && Number(sm[sm.length - 1][1]) === 0, JSON.stringify(sm));
    check('markup: after the sweep every word is fully marked', se.every(([, v]) => Number(v) === 100));
    const lineDivs = hEnd.split('<div style="height:52px">').filter((x) => x.includes('data-hl-word'));
    check('markup: the marked words sit on two painted lines', lineDivs.length === 2, String(lineDivs.length));
    check('markup: crimson marker is the channel token', hEnd.includes(`linear-gradient(${lib_crimson()}, ${lib_crimson()})`));
    check('markup: two renders of one frame are byte-identical', hEnd === hEnd2);
    check('markup: no hard-coded non-theme font family', !/Inter|Source Serif|Helvetica|Arial|Plex Mono/.test(hEnd));
  }
  // Spotlight before / during / after the cue at frame 80.
  const cast = CAST(null);
  const opa = (html) => [...html.matchAll(/<div data-cast-card="\d+" style="position:absolute;inset:0;opacity:([0-9.]+);/g)].map((m) => Number(m[1]));
  let c79 = ''; let c86 = ''; let c130 = ''; let c130b = '';
  try {
    c79 = render(lib.DossierCastGrid, cast, 79);
    c86 = render(lib.DossierCastGrid, cast, 86);
    c130 = render(lib.DossierCastGrid, cast, 130);
    c130b = render(lib.DossierCastGrid, cast, 130);
  } catch (e) { check('DossierCastGrid renders', false, `${e?.name}: ${e?.message}`); }
  if (c130) {
    const o79 = opa(c79); const o86 = opa(c86); const o130 = opa(c130);
    check('markup: one card per member', o130.length === cast.props.members.length, JSON.stringify(o130));
    check('markup: before the cue every card is at full opacity', o79.every((v) => v > 0.99), JSON.stringify(o79));
    check('markup: during the cue the others are dimming', o86[0] > 0.99 && o86[1] < 0.99 && o86[1] > 0.45, JSON.stringify(o86));
    check('markup: after the cue the others are dimmed and the spotlit card is full', o130[0] > 0.99 && o130.slice(1).every((v) => v < 0.5), JSON.stringify(o130));
    const monos = [...c130.matchAll(/data-monogram="([^"]+)"/g)].map((m) => m[1]);
    check('markup: omitted portraits paint the deterministic monogram', monos.join() === cast.props.members.map((m) => SG.initialsOf(m.name)).join(), JSON.stringify(monos));
    check('markup: cast renders are byte-identical', c130 === c130b);
    const withPhoto = render(lib.DossierCastGrid, CAST('portrait.jpg'), 130);
    check('markup: a portrait src renders an <img> through staticFile img/', withPhoto.includes('src="/static/img/portrait.jpg"'));
  }
  // ---- second set (FlowNetworkDiagram / MapLocationZoom / CodeSpecTerminal)
  check('second set: all three are registered in TEMPLATES',
    lib.TEMPLATES.FlowNetworkDiagram === lib.FlowNetworkDiagram && lib.TEMPLATES.MapLocationZoom === lib.MapLocationZoom
    && lib.TEMPLATES.CodeSpecTerminal === lib.CodeSpecTerminal);
  const safeRender = (C, shot, frame) => { try { return render(C, shot, frame); } catch (e) { return `ERROR ${e?.name}: ${e?.message}`; } };
  // HTML identical per frame: every fixed frame, rendered twice.
  const FIXED = [[lib.FlowNetworkDiagram, G_FLOW, [0, 40, 120, 200]], [lib.MapLocationZoom, G_MAP, [0, 60, 120, 200, 440]], [lib.CodeSpecTerminal, G_CODE, [0, 30, 100, 200]]];
  for (const [C, sh, frames] of FIXED) {
    const same = frames.every((f) => { const a = safeRender(C, sh, f); return !a.startsWith('ERROR') && a === safeRender(C, sh, f); });
    check(`markup: ${sh.template} HTML is byte-identical per frame (${frames.join(', ')})`, same, safeRender(C, sh, frames[0]).slice(0, 200));
  }
  const opOf = (html, attr, v) => { const m = new RegExp(`data-${attr}="${v}"[^>]*style="[^"]*opacity:([0-9.e-]+)`).exec(html); return m ? Number(m[1]) : null; };
  // Flow: nothing drawn before the first edge; pills fade in; the broken
  // edge's callout after it lands; the spotlight on the landed node.
  const fl10 = safeRender(lib.FlowNetworkDiagram, G_FLOW, 10);
  const fl200 = safeRender(lib.FlowNetworkDiagram, G_FLOW, 200);
  check('markup: flow — before the first edge no edge is drawn and no pill shows', !/data-flow-edge=/.test(fl10) && [0, 1, 2].every((k) => (opOf(fl10, 'flow-pill', k) ?? 0) === 0), String(opOf(fl10, 'flow-pill', 0)));
  check('markup: flow — after the sequence every pill and the warning callout are up', [0, 1, 2].every((k) => opOf(fl200, 'flow-pill', k) > 0.99) && opOf(fl200, 'flow-callout', 3) > 0.99);
  check('markup: flow — the broken edge spotlights its source node', /data-flow-node="alameda" data-active="1"/.test(fl200));
  check('markup: flow — no theme-external font family', !/Inter|Source Serif|Helvetica|Arial|Plex Mono|JetBrains|Menlo|Georgia/.test(fl200));
  // Map: the held stop's card, none mid-flight.
  const mtl = SG.mapTimeline(G_MAP.props);
  const mHold = safeRender(lib.MapLocationZoom, G_MAP, mtl.segs[0].arrive + 40);
  const mFly = safeRender(lib.MapLocationZoom, G_MAP, mtl.segs[1].travelStart + 30);
  check('markup: map — the held stop shows its card', /data-map-card="0"/.test(mHold));
  check('markup: map — mid-flight there is no card', !/data-map-card=/.test(mFly) && !mFly.startsWith('ERROR'));
  check('markup: map — the route to the next stop is drawing mid-flight', /data-map-route="1"/.test(mFly));
  check('markup: map — embedded geography, no tile or network URL', !/https?:\/\//.test(mHold));
  // Code: the match marked only while its highlight is active.
  const c20 = safeRender(lib.CodeSpecTerminal, G_CODE, 20);
  const c100 = safeRender(lib.CodeSpecTerminal, G_CODE, 100);
  const c200 = safeRender(lib.CodeSpecTerminal, G_CODE, 200);
  check('markup: code — no row is active before the first highlight', !/data-active="1"/.test(c20) && !/data-code-match/.test(c20));
  // The golden is OpenSSL 1.0.1f ssl/t1_lib.c lines 2562-2564, verbatim.
  check('markup: code — highlight 1 marks "payload" on line 2563 with its annotation', /data-code-row="2563" data-active="1"/.test(c100) && /data-code-match="1"[^>]*>payload</.test(c100) && /data-code-annotation="0"/.test(c100));
  check('markup: code — highlight 2 takes over on line 2564', /data-code-row="2564" data-active="1"/.test(c200) && /data-code-annotation="1"/.test(c200) && !/data-code-row="2563" data-active="1"/.test(c200));
  const monoRuns = (c100.match(/font-family:IBM Plex Mono/g) ?? []).length;
  check('markup: code — rows and line numbers set in the bundled IBM Plex Mono, never EB Garamond', monoRuns === 2 * codeRowsOf(G_CODE) && !/font-family:EB Garamond;font-weight:400;font-size:36px;line-height:52px;white-space:pre">\s*(hbtype|n2s|pl)/.test(c100), String(monoRuns));
  check('markup: code — editorial text stays Playfair / EB Garamond', /font-family:Playfair Display/.test(c100) && /font-family:EB Garamond/.test(c100) && !/Menlo|Consolas|JetBrains|monospace/.test(c100));
}

// ---------------------------------------------------------- 3. pixels
if (PIXELS) {
  if (!fs.existsSync(path.join(NM, '@remotion', 'bundler')) || !fs.existsSync(path.join(NM, '@remotion', 'renderer'))) {
    console.error(`CANNOT RUN pixel stage: no @remotion/bundler|renderer under ${NM}`);
    process.exit(3);
  }
  const proj = path.join(work, 'proj');
  fs.mkdirSync(path.join(proj, 'src'), { recursive: true });
  fs.mkdirSync(path.join(proj, 'public', 'img'), { recursive: true });
  fs.symlinkSync(NM, path.join(proj, 'node_modules'), 'dir');
  fs.cpSync(SRC, path.join(proj, 'src', 'frozen'), { recursive: true });
  const broken = CAST('missing-portrait-404.jpg');
  fs.writeFileSync(path.join(proj, 'src', 'index.tsx'), `
import '@fontsource/eb-garamond/400.css';
import '@fontsource/eb-garamond/700.css';
import '@fontsource/eb-garamond/400-italic.css';
import '@fontsource/playfair-display/700.css';
import '@fontsource/playfair-display/900.css';
import React from 'react';
import { Composition, registerRoot, delayRender, continueRender } from 'remotion';
// @ts-ignore
import { FrozenShot } from './frozen/templates';
// @ts-ignore
import { flowGeometry, mapGeometry, codeGeometry } from './frozen/layout.mjs';
import { FlowNetworkDiagram as FlowView } from './frozen/templates/storytelling/FlowNetworkDiagram';
import { MapLocationZoom as MapView } from './frozen/templates/storytelling/MapLocationZoom';
import { CodeSpecTerminal as CodeView } from './frozen/templates/storytelling/CodeSpecTerminal';
const CAST: any = ${JSON.stringify(broken)};
const FILING: any = ${JSON.stringify(FILING)};
const FLOW: any = ${JSON.stringify(G_FLOW)};
const MAP: any = ${JSON.stringify(G_MAP)};
const CODE: any = ${JSON.stringify(G_CODE)};
// The registered templates wait for the fonts (FrozenShot); the direct
// renders below wait the same way so the two are comparable.
const FontGate: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [h] = React.useState(() => delayRender('smoke fonts'));
  const [ok, setOk] = React.useState(false);
  React.useEffect(() => {
    (async () => {
      await document.fonts.ready;
      await Promise.all(['700 40px "Playfair Display"', '400 40px "EB Garamond"', 'italic 400 40px "EB Garamond"', '700 40px "EB Garamond"'].map((f) => document.fonts.load(f)));
      setOk(true);
      continueRender(h);
    })();
  }, []);
  return ok ? <>{children}</> : null;
};
const ENV = { width: 1920, height: 1080 };
const shifted = (g: any, fn: (x: any) => void) => { const c = JSON.parse(JSON.stringify(g)); fn(c); return c; };
const FLOW_G = flowGeometry(FLOW.props, ENV);
const MAP_G = mapGeometry(MAP.props, ENV);
const CODE_G = codeGeometry(CODE.props, ENV);
const FLOW_S = shifted(FLOW_G, (g) => { g.nodes[1].label.x += 1; });
const MAP_S = shifted(MAP_G, (g) => { g.cards[0].box.x += 1; g.cards[0].parts.forEach((l: any) => { l.x += 1; }); });
const CODE_S = shifted(CODE_G, (g) => { g.kicker.x += 1; });
const Root: React.FC = () => (
  <>
    <Composition id="Cast" component={() => <FrozenShot shot={CAST} />} durationInFrames={${Math.round(broken.duration_s * 30)}} fps={30} width={1920} height={1080} />
    <Composition id="Filing" component={() => <FrozenShot shot={FILING} />} durationInFrames={180} fps={30} width={1920} height={1080} />
    <Composition id="Flow" component={() => <FrozenShot shot={FLOW} />} durationInFrames={${Math.round(G_FLOW.duration_s * 30)}} fps={30} width={1920} height={1080} />
    <Composition id="FlowDirect" component={() => <FontGate><FlowView {...FLOW.props} grainOpacity={0} geometry={FLOW_G} /></FontGate>} durationInFrames={${Math.round(G_FLOW.duration_s * 30)}} fps={30} width={1920} height={1080} />
    <Composition id="FlowShift" component={() => <FontGate><FlowView {...FLOW.props} grainOpacity={0} geometry={FLOW_S} /></FontGate>} durationInFrames={${Math.round(G_FLOW.duration_s * 30)}} fps={30} width={1920} height={1080} />
    <Composition id="Map" component={() => <FrozenShot shot={MAP} />} durationInFrames={${Math.round(G_MAP.duration_s * 30)}} fps={30} width={1920} height={1080} />
    <Composition id="MapDirect" component={() => <FontGate><MapView {...MAP.props} grainOpacity={0} geometry={MAP_G} /></FontGate>} durationInFrames={${Math.round(G_MAP.duration_s * 30)}} fps={30} width={1920} height={1080} />
    <Composition id="MapShift" component={() => <FontGate><MapView {...MAP.props} grainOpacity={0} geometry={MAP_S} /></FontGate>} durationInFrames={${Math.round(G_MAP.duration_s * 30)}} fps={30} width={1920} height={1080} />
    <Composition id="Code" component={() => <FrozenShot shot={CODE} />} durationInFrames={${Math.round(G_CODE.duration_s * 30)}} fps={30} width={1920} height={1080} />
    <Composition id="CodeDirect" component={() => <FontGate><CodeView {...CODE.props} grainOpacity={0} geometry={CODE_G} /></FontGate>} durationInFrames={${Math.round(G_CODE.duration_s * 30)}} fps={30} width={1920} height={1080} />
    <Composition id="CodeShift" component={() => <FontGate><CodeView {...CODE.props} grainOpacity={0} geometry={CODE_S} /></FontGate>} durationInFrames={${Math.round(G_CODE.duration_s * 30)}} fps={30} width={1920} height={1080} />
  </>
);
registerRoot(Root);
`);
  const preq = createRequire(path.join(proj, 'noop.js'));
  const { bundle } = preq('@remotion/bundler');
  const { renderStill, selectComposition, ensureBrowser } = preq('@remotion/renderer');
  try {
    await ensureBrowser();
    const serveUrl = await bundle({
      entryPoint: path.join(proj, 'src', 'index.tsx'),
      publicDir: path.join(proj, 'public'),
      webpackOverride: (c) => ({ ...c, resolve: { ...c.resolve, alias: { ...(c.resolve?.alias ?? {}), '@remotion/layout-utils': path.join(LIB, 'vendor', '@remotion', 'layout-utils') } } }),
    });
    const still = async (id, frame, tag) => {
      const comp = await selectComposition({ serveUrl, id });
      const file = path.join(work, `${tag}.png`);
      const t0 = Date.now();
      await renderStill({ composition: comp, serveUrl, frame, output: file, timeoutInMilliseconds: 60000, chromiumOptions: { gl: 'swangle' } });
      return { file, ms: Date.now() - t0, sha: crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex') };
    };
    const decode = await pngDecoder();
    // Determinism. The markup stage already proves the component is
    // deterministic (byte-identical HTML per frame). Here the PNGs must
    // be byte-identical, or differ only by Chrome's glyph anti-aliasing:
    // text under a fractional scale transform (the spotlit card's 1.03,
    // the dimmed cards' 0.98 at opacity 0.45) is rasterised at a raster
    // scale Chrome's compositor picks per launch, so glyph edges can
    // move by a few levels — seen on CI up to 23 levels on ~250 pixels,
    // never as a moved box. So: at most 2 levels on at most 200 pixels
    // passes outright; otherwise every 8x8 block's mean |difference|
    // must stay <= 12 levels (edge jitter averages out in a block; a box
    // moved by 1 px, a portrait <-> monogram swap or a missing line
    // does not) and at most 4000 channel values may differ. Anything
    // else fails.
    const BLOCK = 8; const BLOCK_MEAN_MAX = 12; const N_MAX = 4000;
    const diffOf = (x, y) => {
      const A = decode(fs.readFileSync(x.file)); const B = decode(fs.readFileSync(y.file));
      const W = A.width; const H = A.height;
      if (W !== B.width || H !== B.height) return { n: Infinity, mx: 255, block: 255 };
      let n = 0; let mx = 0; let block = 0;
      const bw = Math.ceil(W / BLOCK); const sums = new Float64Array(bw * Math.ceil(H / BLOCK));
      for (let i = 0; i < A.data.length; i++) {
        if (i % 4 === 3) continue;
        const d = Math.abs(A.data[i] - B.data[i]);
        if (!d) continue;
        n++; if (d > mx) mx = d;
        const px = (i >> 2); const bx = Math.floor((px % W) / BLOCK); const by = Math.floor(Math.floor(px / W) / BLOCK);
        sums[by * bw + bx] += d;
      }
      for (const v of sums) block = Math.max(block, v / (BLOCK * BLOCK * 3));
      return { n, mx, block: Math.round(block * 100) / 100 };
    };
    const same = (x, y) => {
      if (x.sha === y.sha) return true;
      const d = diffOf(x, y);
      return (d.mx <= 2 && d.n <= 200) || (d.block <= BLOCK_MEAN_MAX && d.n <= N_MAX);
    };
    const jitter = (x, y) => (x.sha === y.sha ? '' : JSON.stringify(diffOf(x, y)));
    // Cast with a broken portrait (member 0) and omitted portraits.
    const a = await still('Cast', 75, 'cast-a');
    const b = await still('Cast', 75, 'cast-b');
    check('pixels: a broken portrait still renders (no hang, no cancelRender)', fs.existsSync(a.file) && a.ms < 60000, `${a.ms} ms`);
    check('pixels: cast still is deterministic across two renders', same(a, b), jitter(a, b));
    const lg = LAY.layoutShot(broken, env).elements.find((e) => e.kind === 'story').geometry;
    const img = decode(fs.readFileSync(a.file));
    const gold = hexRgb('#c9aa73');
    const mono0 = lg.grid.cards[0].monogram;
    // The monogram initials are GOLD at 0.75-1.0 opacity over the dark
    // disc: count warm, bright pixels (gold family) in the label box.
    void gold;
    const goldIn = (box) => countWarm(img, box);
    const discBox = { x: mono0.label.x, y: mono0.label.y, w: mono0.label.w, h: mono0.label.h };
    check('pixels: the broken portrait paints the gold monogram initials', goldIn(discBox) > 40, String(goldIn(discBox)));
    const mono1 = lg.grid.cards[1].monogram.label;
    check('pixels: an omitted portrait paints the gold monogram initials', goldIn({ x: mono1.x, y: mono1.y, w: mono1.w, h: mono1.h }) > 40);
    // Mid-spotlight frame (cue at 80, card 0 spotlit): deterministic too.
    const s1 = await still('Cast', 130, 'cast-130a');
    const s2 = await still('Cast', 130, 'cast-130b');
    check('pixels: spotlit cast still is deterministic across two renders', same(s1, s2), jitter(s1, s2));
    if (s1.sha !== s2.sha) console.log('  spotlit jitter (within tolerance when PASS):', jitter(s1, s2));
    // Court filing highlight wrapping two lines.
    const f1 = await still('Filing', 120, 'filing-a');
    const f2 = await still('Filing', 120, 'filing-b');
    check('pixels: filing still is deterministic across two renders', same(f1, f2), jitter(f1, f2));
    const fg = LAY.layoutShot(FILING, env).elements.find((e) => e.kind === 'story').geometry;
    const body = fg.parts.find((p) => p.role === 'body');
    const fimg = decode(fs.readFileSync(f1.file));
    const crimson = hexRgb(lib_crimson());
    const bands = body.lines.map((ln, i) => {
      const o = body.offsets[i];
      const on = fg.range[0] < o + ln.length && fg.range[1] > o;
      return { on, n: countNear(fimg, { x: fg.card.x - 80, y: body.y + i * body.lineHeight + 8, w: fg.card.w + 160, h: body.lineHeight - 16 }, crimson, 70) };
    });
    check('pixels: the crimson marker paints on both highlighted line bands', bands.filter((b) => b.on).length === 2 && bands.filter((b) => b.on).every((b) => b.n > 800), JSON.stringify(bands));
    check('pixels: lines outside the phrase carry no marker', bands.filter((b) => !b.on).every((b) => b.n < 200), JSON.stringify(bands));
    // ---- second set: stills, two-render determinism, and the proof that
    // the tolerance above still FAILS a one-box 1 px layout shift.
    const bases = {};
    for (const [id, frame] of [['Flow', 200], ['Map', 130], ['Code', 100]]) {
      const x = await still(id, frame, `${id}-a`);
      const y = await still(id, frame, `${id}-b`);
      bases[id] = x;
      check(`pixels: ${id} still is deterministic across two renders`, same(x, y), jitter(x, y));
      const sx = await still(`${id}Shift`, frame, `${id}-shift`);
      const dx = await still(`${id}Direct`, frame, `${id}-direct`);
      check(`pixels: ${id} — the direct component render equals the registered template`, same(x, dx), jitter(x, dx));
      check(`pixels: ${id} — a 1 px shift of one box FAILS the determinism tolerance`, !same(dx, sx), jitter(dx, sx));
    }
    const gold2 = hexRgb('#c9aa73');
    const flowG = LAY.layoutShot(G_FLOW, env).elements.find((e) => e.kind === 'story').geometry;
    const fimg2 = decode(fs.readFileSync(bases.Flow.file));
    const xm = flowG.edges[3].xmark;
    const crimson2 = hexRgb(lib_crimson());
    check('pixels: flow — the crimson X paints on the broken edge', countNear(fimg2, { x: xm.cx - xm.r, y: xm.cy - xm.r, w: 2 * xm.r, h: 2 * xm.r }, crimson2, 90) > 30);
    const mapG = LAY.layoutShot(G_MAP, env).elements.find((e) => e.kind === 'story').geometry;
    const mimg = decode(fs.readFileSync(bases.Map.file));
    const dl = mapG.cards[0].parts.find((l) => l.role === 'date');
    check('pixels: map — the held stop card paints its gold date line', countWarm(mimg, dl) > 40, String(countWarm(mimg, dl)));
    const codeG = LAY.layoutShot(G_CODE, env).elements.find((e) => e.kind === 'story').geometry;
    const cimg = decode(fs.readFileSync(bases.Code.file));
    const w2 = codeG.window;
    // Frame 100: highlight 1 is active on line 2563 — row index 1 of the
    // excerpt (lines 2562-2564).
    const row3 = { x: w2.x + w2.gutW, y: w2.y + w2.tb + w2.padY + 1 * w2.lh + 6, w: w2.w - w2.gutW, h: w2.lh - 12 };
    const row1 = { x: w2.x + w2.gutW, y: w2.y + w2.tb + w2.padY + 0 * w2.lh + 6, w: w2.w - w2.gutW, h: w2.lh - 12 };
    check('pixels: code — the gold marker paints on the highlighted row only', countNear(cimg, row3, gold2, 60) > 400 && countNear(cimg, row1, gold2, 60) < 100,
      `${countNear(cimg, row3, gold2, 60)} / ${countNear(cimg, row1, gold2, 60)}`);
  } catch (e) {
    check('pixels: stills render', false, `${e?.name}: ${e?.message}`);
  }
}

if (process.argv.includes('--keep')) console.log(`kept ${work}`); else fs.rmSync(work, { recursive: true, force: true });
console.log(`\nstorytelling_templates_smoke: ${fails.length ? 'FAILED ' + fails.length + ' ' + JSON.stringify(fails) : 'ALL PASS'} (${ran} checks)`);
process.exit(fails.length ? 1 : 0);

// ------------------------------------------------------------ helpers
function lib_crimson() {
  const t = fs.readFileSync(path.join(SRC, 'templates', 'storytelling', 'story-palette.ts'), 'utf8');
  const name = /export const STORY_CRIMSON = (\w+);/.exec(t)[1];
  const theme = fs.readFileSync(path.join(SRC, 'theme.ts'), 'utf8');
  return new RegExp(`export const ${name} = '(#[0-9a-fA-F]{6})'`).exec(theme)[1];
}
function codeRowsOf(shot) { return String(shot.props.code).split('\n').length; }
function hexRgb(h) { const n = parseInt(h.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
function countWarm(img, box) {
  let n = 0;
  const x0 = Math.max(0, Math.floor(box.x)); const y0 = Math.max(0, Math.floor(box.y));
  const x1 = Math.min(img.width, Math.ceil(box.x + box.w)); const y1 = Math.min(img.height, Math.ceil(box.y + box.h));
  for (let y = y0; y < y1; y++) {
    for (let x = x0; x < x1; x++) {
      const i = (y * img.width + x) * 4;
      const r = img.data[i]; const g = img.data[i + 1]; const b = img.data[i + 2];
      if (r > 120 && r - b > 35 && r >= g && g >= b) n++;
    }
  }
  return n;
}
function countNear(img, box, rgb, tol) {
  let n = 0;
  const x0 = Math.max(0, Math.floor(box.x)); const y0 = Math.max(0, Math.floor(box.y));
  const x1 = Math.min(img.width, Math.ceil(box.x + box.w)); const y1 = Math.min(img.height, Math.ceil(box.y + box.h));
  for (let y = y0; y < y1; y++) {
    for (let x = x0; x < x1; x++) {
      const i = (y * img.width + x) * 4;
      if (Math.abs(img.data[i] - rgb[0]) + Math.abs(img.data[i + 1] - rgb[1]) + Math.abs(img.data[i + 2] - rgb[2]) <= tol) n++;
    }
  }
  return n;
}
// Minimal PNG decoder (8-bit RGB/RGBA, non-interlaced: what Remotion
// writes) on node:zlib — no new dependency.
async function pngDecoder() {
  const zlib = await import('node:zlib');
  return (buf) => {
    let p = 8; let width = 0; let height = 0; let ct = 0; const idat = [];
    while (p < buf.length) {
      const len = buf.readUInt32BE(p); const type = buf.toString('ascii', p + 4, p + 8);
      const d = buf.subarray(p + 8, p + 8 + len);
      if (type === 'IHDR') { width = d.readUInt32BE(0); height = d.readUInt32BE(4); ct = d[9]; if (d[8] !== 8 || d[12] !== 0) throw new Error('unsupported PNG'); }
      if (type === 'IDAT') idat.push(d);
      p += 12 + len;
    }
    const bpp = ct === 6 ? 4 : ct === 2 ? 3 : (() => { throw new Error(`PNG colour type ${ct}`); })();
    const raw = zlib.inflateSync(Buffer.concat(idat));
    const stride = width * bpp; const out = Buffer.alloc(width * height * 4); const prev = Buffer.alloc(stride); const cur = Buffer.alloc(stride);
    for (let y = 0; y < height; y++) {
      const f = raw[y * (stride + 1)];
      raw.copy(cur, 0, y * (stride + 1) + 1, (y + 1) * (stride + 1));
      for (let i = 0; i < stride; i++) {
        const a = i >= bpp ? cur[i - bpp] : 0; const b = prev[i]; const c = i >= bpp ? prev[i - bpp] : 0;
        let v = cur[i];
        if (f === 1) v += a; else if (f === 2) v += b; else if (f === 3) v += (a + b) >> 1;
        else if (f === 4) { const pp = a + b - c; const pa = Math.abs(pp - a); const pb = Math.abs(pp - b); const pc = Math.abs(pp - c); v += pa <= pb && pa <= pc ? a : pb <= pc ? b : c; }
        cur[i] = v & 255;
      }
      for (let x = 0; x < width; x++) {
        out[(y * width + x) * 4] = cur[x * bpp]; out[(y * width + x) * 4 + 1] = cur[x * bpp + 1]; out[(y * width + x) * 4 + 2] = cur[x * bpp + 2]; out[(y * width + x) * 4 + 3] = bpp === 4 ? cur[x * bpp + 3] : 255;
      }
      cur.copy(prev);
    }
    return { width, height, data: out };
  };
}
