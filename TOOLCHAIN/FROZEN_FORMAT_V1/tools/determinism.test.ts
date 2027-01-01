// Frame-purity determinism test (PR storytelling-guardrails, owner
// order 2027-01-01 07:36 EST). Renders the five registered storytelling
// templates (golden props, through FrozenShot — fonts gated by
// delayRender, the mono face by font-loader.ts) in headless Chrome:
//
//   1. stills in the order [last, 0, mid, last] in one browser: the two
//      renders of the LAST frame must hash identically (sha256) — a
//      frame is a function of its number, not of what rendered before
//      it (a CSS animation, a timer, a clock or an accumulating state
//      would break it);
//   2. a 24-frame slice rendered at concurrency 1 and at concurrency 4
//      (different tab / frame assignment): every frame pair must have
//      SSIM >= 0.999 (plain-JS SSIM, tools/story_test_harness.mjs).
//
// Run (CI, Node 24):  node TOOLCHAIN/FROZEN_FORMAT_V1/tools/determinism.test.ts --node-modules <tree>
// Node 22:            node --experimental-strip-types ... (same args)
// Exit 0 pass, 1 fail, 3 cannot run (no tree / no browser — never a pass).
import { createRequire } from 'node:module';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { LIB, SRC, STORY_TEMPLATES, decodePng, goldenShots, nodeModules, reporter, requireTree, ssim } from './story_test_harness.mjs';

const NM: string = nodeModules();
const { check, done } = reporter('determinism.test');
requireTree(NM, ['@remotion/bundler', '@remotion/renderer', 'remotion', 'react']);
const SSIM_MIN = 0.999;
// The owner's pair is concurrency 1 vs 4 (GitHub's ubuntu-latest has 4
// cores). Remotion caps concurrency at the core count, so a smaller
// machine runs 1 vs its maximum and says so.
const CONC = Math.min(4, os.cpus().length);
if (CONC < 4) console.log(`NOTE: ${os.cpus().length} cores — comparing concurrency 1 vs ${CONC} (CI runs 1 vs 4)`);
const SLICE = 24;
const { shots } = goldenShots();
const golden = STORY_TEMPLATES.map((t) => shots.find((s: any) => s.template === t));
check('golden props carry all five storytelling templates', golden.every(Boolean));

const work = fs.mkdtempSync(path.join(os.tmpdir(), 'story-determinism-'));
const proj = path.join(work, 'proj');
fs.mkdirSync(path.join(proj, 'src'), { recursive: true });
fs.mkdirSync(path.join(proj, 'public', 'img'), { recursive: true });
fs.symlinkSync(NM, path.join(proj, 'node_modules'), 'dir');
fs.cpSync(SRC, path.join(proj, 'src', 'frozen'), { recursive: true });
fs.writeFileSync(path.join(proj, 'src', 'index.tsx'), `
import '@fontsource/eb-garamond/400.css';
import '@fontsource/eb-garamond/700.css';
import '@fontsource/eb-garamond/400-italic.css';
import '@fontsource/playfair-display/700.css';
import '@fontsource/playfair-display/900.css';
import React from 'react';
import { Composition, registerRoot } from 'remotion';
// @ts-ignore
import { FrozenShot } from './frozen/templates';
const SHOTS: any[] = ${JSON.stringify(golden)};
const Root: React.FC = () => (
  <>
    {SHOTS.map((s) => (
      <Composition key={s.template} id={s.template} component={() => <FrozenShot shot={s} />}
        durationInFrames={Math.round(s.duration_s * 30)} fps={30} width={1920} height={1080} />
    ))}
  </>
);
registerRoot(Root);
`);
const preq = createRequire(path.join(proj, 'noop.js'));
const { bundle } = preq('@remotion/bundler');
const { renderStill, renderFrames, selectComposition, ensureBrowser, openBrowser } = preq('@remotion/renderer');
const sha = (f: string) => crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');

let browser: any = null;
try {
  await ensureBrowser();
  browser = await openBrowser('chrome', { chromiumOptions: { gl: 'swangle' } });
} catch (e: any) {
  console.error(`CANNOT RUN: no headless browser (${e?.message})`);
  process.exit(3);
}
try {
  const serveUrl = await bundle({
    entryPoint: path.join(proj, 'src', 'index.tsx'),
    publicDir: path.join(proj, 'public'),
    webpackOverride: (c: any) => ({ ...c, resolve: { ...c.resolve, alias: { ...(c.resolve?.alias ?? {}), '@remotion/layout-utils': path.join(LIB, 'vendor', '@remotion', 'layout-utils') } } }),
  });
  for (const s of golden) {
    const id = s.template;
    const comp = await selectComposition({ serveUrl, id, puppeteerInstance: browser });
    const last = comp.durationInFrames - 1;
    const mid = Math.floor(comp.durationInFrames / 2);
    const order = [last, 0, mid, last];
    const files: string[] = [];
    for (let k = 0; k < order.length; k++) {
      const out = path.join(work, `${id}-${k}-f${order[k]}.png`);
      await renderStill({ composition: comp, serveUrl, frame: order[k], output: out, puppeteerInstance: browser, timeoutInMilliseconds: 60000, chromiumOptions: { gl: 'swangle' } });
      files.push(out);
    }
    const a = sha(files[0]); const b = sha(files[3]);
    check(`${id}: stills [last, 0, mid, last] — both renders of frame ${last} hash identically`, a === b, `${a.slice(0, 12)} vs ${b.slice(0, 12)}`);
    check(`${id}: frame 0, mid and last are distinct frames (the shot moves)`, new Set([sha(files[1]), sha(files[2]), a]).size === 3);
    const from = Math.max(0, Math.min(comp.durationInFrames - SLICE, mid - SLICE / 2));
    const range: [number, number] = [from, from + SLICE - 1];
    const dirs: Record<number, string> = {};
    for (const conc of [1, CONC]) {
      const dir = path.join(work, `${id}-c${conc}`);
      fs.mkdirSync(dir);
      await renderFrames({ composition: comp, serveUrl, outputDir: dir, imageFormat: 'png', frameRange: range, concurrency: conc, inputProps: {}, puppeteerInstance: browser, onStart: () => {}, onFrameUpdate: () => {}, timeoutInMilliseconds: 60000, chromiumOptions: { gl: 'swangle' } });
      dirs[conc] = dir;
    }
    const list = (d: string) => fs.readdirSync(d).filter((f) => f.endsWith('.png')).sort();
    const f1 = list(dirs[1]); const f4 = list(dirs[CONC]);
    let worst = 1; let worstAt = '';
    for (let i = 0; i < Math.min(f1.length, f4.length); i++) {
      const v = f1[i] === f4[i] && sha(path.join(dirs[1], f1[i])) === sha(path.join(dirs[CONC], f4[i])) ? 1
        : ssim(decodePng(fs.readFileSync(path.join(dirs[1], f1[i]))), decodePng(fs.readFileSync(path.join(dirs[CONC], f4[i]))));
      if (v < worst) { worst = v; worstAt = f1[i]; }
    }
    check(`${id}: ${SLICE}-frame slice ${range[0]}..${range[1]} rendered at concurrency 1 and ${CONC} — ${f1.length} frames each`, f1.length === SLICE && f4.length === SLICE, `${f1.length} / ${f4.length}`);
    check(`${id}: concurrency 1 vs ${CONC} SSIM >= ${SSIM_MIN} on every frame (worst ${worst.toFixed(5)}${worstAt ? ' at ' + worstAt : ''})`, worst >= SSIM_MIN);
  }
} catch (e: any) {
  check('renders complete', false, `${e?.name}: ${e?.message}`);
} finally {
  await browser?.close?.({ silent: true }).catch?.(() => {});
}
if (!process.argv.includes('--keep')) fs.rmSync(work, { recursive: true, force: true });
done();
