#!/usr/bin/env node
// HeroObject render smoke test (hotfix 2026-12-30).
//
// Why: the HeroObject painter (src/templates.tsx, case
// 'HeroObject') shipped referencing GOLD without importing it from
// ./theme, so every real render died with
//   ReferenceError: GOLD is not defined
// while the Python suites (validator + layout.mjs geometry) stayed
// green — none of them ever evaluated the React painter.
//
// What: bundles the real library entry (src/index.ts) with esbuild
// (already in the pinned bootstrap Remotion tree), then renders
// <HeroObject> for BOTH kinds (cross_section and ledger, the
// G-HeroObject / G-HeroObject-Ledger golden props) with
// react-dom/server renderToString at a mid-progression frame and a
// fully-revealed frame. Only the Remotion composition context is
// stood in (useCurrentFrame / useVideoConfig / delayRender /
// continueRender); every other Remotion export, layout.mjs,
// hero-object.mjs and theme.ts are the real modules. Any undefined
// identifier in the painter throws here, so this fails at once.
//
// This is a test, not a gate: it renders no pixels and judges no
// visuals beyond "the painter evaluates and paints its object".
//
// Run:
//   node TOOLCHAIN/FROZEN_FORMAT_V1/tools/hero_object_smoke.mjs \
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

const work = fs.mkdtempSync(path.join(os.tmpdir(), 'hero-smoke-'));
const shim = path.join(work, 'remotion-shim.mjs');
fs.writeFileSync(shim, `
export * from ${JSON.stringify(realRemotion)};
export const useCurrentFrame = () => globalThis.__HERO_SMOKE__.frame;
export const useVideoConfig = () => globalThis.__HERO_SMOKE__.config;
export const delayRender = () => 0;
export const continueRender = () => {};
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
const shots = golden.shots.filter((s) => s.template === 'HeroObject');
const fails = [];
const check = (name, cond, detail = '') => {
  console.log(`${cond ? 'PASS' : 'FAIL'} ${name}${detail ? ' — ' + detail : ''}`);
  if (!cond) fails.push(name);
};

for (const kind of ['cross_section', 'ledger']) {
  const shot = shots.find((s) => s.props?.chart?.kind === kind);
  check(`golden props carry a HeroObject ${kind} shot`, !!shot);
  if (!shot) continue;
  const reveal = shot.props.chart.reveal;
  // mid-progression (stages partly lit) and fully revealed (every
  // stage / entry visible, before the chart's out).
  const midS = (reveal[0] + reveal[1]) / 2;
  const fullS = Math.min(reveal[1] + 1, shot.props.chart.out - 0.5);
  for (const [tag, s] of [['mid', midS], ['revealed', fullS]]) {
    globalThis.__HERO_SMOKE__ = {
      frame: Math.round(s * env.fps),
      config: { width: env.width, height: env.height, fps: env.fps,
        durationInFrames: Math.round(shot.duration_s * env.fps), id: 'hero-smoke' },
    };
    let html = '';
    try {
      html = lib.renderToString(lib.React.createElement(lib.HeroObject, { shot }));
    } catch (e) {
      check(`${kind} @ ${tag} (${s}s) renders`, false, `${e?.name}: ${e?.message}`);
      continue;
    }
    check(`${kind} @ ${tag} (${s}s) renders`, html.includes('<svg'), `${html.length} chars`);
    check(`${kind} @ ${tag} paints theme GOLD`, html.includes(lib.GOLD));
    if (kind === 'cross_section') check(`${kind} @ ${tag} paints the stress field`, html.includes('hero-stress'));
    else check(`${kind} @ ${tag} paints money-flow arcs`, html.includes('stroke-dasharray'));
  }
}
fs.rmSync(work, { recursive: true, force: true });
console.log(fails.length ? `FAILED ${fails.length}` : 'ALL PASS');
process.exit(fails.length ? 1 : 0);
