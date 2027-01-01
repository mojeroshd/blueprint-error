#!/usr/bin/env node
// Storytelling registry render smoke (owner order 2027-01-01).
//
// Bundles the real library entry (src/index.ts, which now imports
// src/templates/storytelling/) with esbuild from the pinned bootstrap
// tree and renders a QuoteCard whose source_excerpt.highlight is the
// exact quoted substring, with react-dom/server renderToString. It
// proves the REVIVE port TextLockedHighlight evaluates inside the
// registered QuoteCard and marks exactly the quoted characters (one
// data-text-lock span whose text is the quote), and that a legacy
// integer highlight still paints no span. Same harness as
// hero_object_smoke.mjs; renders no pixels.
//
// Run:
//   node TOOLCHAIN/FROZEN_FORMAT_V1/tools/storytelling_smoke.mjs \
//     --node-modules TOOLCHAIN/FROZEN_FORMAT_V1/bootstrap/node_modules
// Exit 0 = pass, 1 = a render failed, 3 = cannot run (no tree).
import { createRequire } from 'node:module';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const LIB = path.resolve(HERE, '..');
const argi = process.argv.indexOf('--node-modules');
const NM = path.resolve(argi > 0 ? process.argv[argi + 1] : path.join(LIB, 'bootstrap', 'node_modules'));

if (!fs.existsSync(path.join(NM, 'esbuild')) || !fs.existsSync(path.join(NM, 'remotion'))) {
  console.error(`CANNOT RUN: no esbuild/remotion under ${NM} (npm ci in TOOLCHAIN/FROZEN_FORMAT_V1/bootstrap)`);
  process.exit(3);
}
const req = createRequire(path.join(NM, 'noop.js'));
const esbuild = req('esbuild');
const realRemotion = req.resolve('remotion');

const work = fs.mkdtempSync(path.join(os.tmpdir(), 'story-smoke-'));
const shim = path.join(work, 'remotion-shim.mjs');
fs.writeFileSync(shim, `
export * from ${JSON.stringify(realRemotion)};
export const useCurrentFrame = () => globalThis.__STORY_SMOKE__.frame;
export const useVideoConfig = () => globalThis.__STORY_SMOKE__.config;
export const delayRender = () => 0;
export const continueRender = () => {};
// Img stood in as a plain <img>: the real one reads the composition
// context that only a registered composition provides (the backdrop
// image is not what this smoke judges).
import { createElement as __ce } from 'react';
export const Img = (p) => __ce('img', p);
`);
const entry = path.join(work, 'entry.tsx');
fs.writeFileSync(entry, `
import React from 'react';
import { renderToString } from 'react-dom/server';
export * from ${JSON.stringify(path.join(LIB, 'src', 'index.ts'))};
export { React, renderToString };
`);
const out = path.join(work, 'bundle.mjs');
await esbuild.build({
  entryPoints: [entry],
  bundle: true,
  format: 'esm',
  platform: 'node',
  outfile: out,
  jsx: 'automatic',
  nodePaths: [NM],
  alias: { '@remotion/layout-utils': path.join(LIB, 'vendor', '@remotion', 'layout-utils') },
  // Only the bare 'remotion' specifier is stood in; subpaths such as
  // 'remotion/no-react' (layout-utils) resolve to the real package.
  plugins: [{
    name: 'remotion-context-shim',
    setup(b) { b.onResolve({ filter: /^remotion$/ }, () => ({ path: shim })); },
  }],
  logLevel: 'error',
  banner: { js: "import { createRequire as __cr } from 'node:module'; const require = __cr(import.meta.url);" },
});
const lib = await import(pathToFileURL(out).href);

const golden = JSON.parse(fs.readFileSync(path.join(LIB, 'goldens', 'golden-props.json'), 'utf8'));
const env = golden.env;
const base = golden.shots.find((s) => s.template === 'QuoteCard');
const fails = [];
const check = (name, cond, detail = '') => {
  console.log(`${cond ? 'PASS' : 'FAIL'} ${name}${detail ? ' — ' + detail : ''}`);
  if (!cond) fails.push(name);
};
const lines = ['the commission examined the charters issued',
  'Lending coin to start banks became an ordinary traffic.',
  'and the practice spread to other states'];
const QUOTE = 'start banks became an ordinary traffic';
const render = (highlight, s) => {
  const shot = JSON.parse(JSON.stringify(base));
  shot.props.source_excerpt = { lines, highlight, citation: 'Michigan Bank Commissioners, Report 1839, p.12' };
  globalThis.__STORY_SMOKE__ = {
    frame: Math.round(s * env.fps),
    config: { width: env.width, height: env.height, fps: env.fps,
      durationInFrames: Math.round(shot.duration_s * env.fps), id: 'story-smoke' },
  };
  return lib.renderToString(lib.React.createElement(lib.QuoteCard, { shot }));
};
check('golden props carry a QuoteCard shot', !!base);
if (base) {
  const at = Math.min(base.duration_s - 0.2, 2.5);
  let html = '';
  try { html = render(QUOTE, at); } catch (e) { check('text-locked QuoteCard renders', false, `${e?.name}: ${e?.message}`); }
  if (html) {
    const marks = [...html.matchAll(/<span data-text-lock="1"[^>]*>([^<]*)<\/span>/g)].map((m) => m[1]);
    check('text-locked QuoteCard renders', html.length > 0, `${html.length} chars`);
    check('exactly one marked span', marks.length === 1, JSON.stringify(marks));
    check('the marked span is the quoted substring, verbatim', marks[0] === QUOTE, JSON.stringify(marks[0]));
    check('the unquoted words stay unmarked', html.includes('Lending coin to </span>') || html.includes('>Lending coin to <'));
    check('the marker is the amber-alpha token', html.includes('rgba(245,158,11,0.34)'));
  }
  let legacy = '';
  try { legacy = render(1, at); } catch (e) { check('legacy integer highlight renders', false, `${e?.name}: ${e?.message}`); }
  if (legacy) {
    check('legacy integer highlight renders', legacy.length > 0);
    check('legacy integer highlight paints no text-lock span', !legacy.includes('data-text-lock'));
  }
}
fs.rmSync(work, { recursive: true, force: true });
console.log(fails.length ? `FAILED ${fails.length}` : 'ALL PASS');
process.exit(fails.length ? 1 : 0);
