// Shared harness of the storytelling guardrail tests (PR
// storytelling-guardrails, owner order 2027-01-01 07:36 EST):
// tools/determinism.test.ts, tools/stress-matrix.test.ts,
// tools/vo-cues.test.ts.
//
// Zero new dependencies: the .test.ts files run on Node's own type
// stripping (Node 24 in CI; `node --experimental-strip-types` on 22),
// and TypeScript/TSX library modules are bundled with the esbuild that
// the pinned bootstrap Remotion tree already carries (as
// tools/storytelling_templates_smoke.mjs does). PNGs are decoded on
// node:zlib; SSIM is computed here in plain JS.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath, pathToFileURL } from 'node:url';

export const HERE = path.dirname(fileURLToPath(import.meta.url));
export const LIB = path.resolve(HERE, '..');
export const SRC = path.join(LIB, 'src');
export const ST = path.join(SRC, 'templates', 'storytelling');

/** --node-modules DIR (default: the bootstrap tree). */
export function nodeModules(argv = process.argv) {
  const i = argv.indexOf('--node-modules');
  return path.resolve(i > 0 ? argv[i + 1] : path.join(LIB, 'bootstrap', 'node_modules'));
}

/** A PASS/FAIL reporter with one exit code. */
export function reporter(name) {
  const fails = [];
  let ran = 0;
  const check = (what, cond, detail = '') => {
    ran++;
    console.log(`${cond ? 'PASS' : 'FAIL'} ${what}${!cond && detail ? ' — ' + detail : ''}`);
    if (!cond) fails.push(what);
  };
  const done = () => {
    console.log(`\n${name}: ${fails.length ? 'FAILED ' + fails.length + ' ' + JSON.stringify(fails) : 'ALL PASS'} (${ran} checks)`);
    process.exit(fails.length ? 1 : 0);
  };
  return { check, done, fails };
}

/** Exit 3 (cannot run — never a pass) when the tree is missing. */
export function requireTree(NM, pkgs) {
  for (const p of pkgs) {
    if (!fs.existsSync(path.join(NM, p))) {
      console.error(`CANNOT RUN: no ${p} under ${NM} (npm ci in TOOLCHAIN/FROZEN_FORMAT_V1/bootstrap)`);
      process.exit(3);
    }
  }
  return createRequire(path.join(NM, 'noop.js'));
}

/** Bundle a library TS/TSX module (and what it imports) with the
 * tree's esbuild and import it. `shims` maps bare specifiers to files. */
export async function importTs(NM, entryAbs, { shims = {} } = {}) {
  const req = requireTree(NM, ['esbuild']);
  const esbuild = req('esbuild');
  const work = fs.mkdtempSync(path.join(os.tmpdir(), 'story-ts-'));
  const out = path.join(work, 'bundle.mjs');
  await esbuild.build({
    entryPoints: [entryAbs], bundle: true, format: 'esm', platform: 'node', outfile: out, jsx: 'automatic',
    nodePaths: [NM], logLevel: 'error',
    alias: { '@remotion/layout-utils': path.join(LIB, 'vendor', '@remotion', 'layout-utils') },
    plugins: [{
      name: 'story-shims',
      setup(b) {
        for (const [spec, file] of Object.entries(shims)) {
          b.onResolve({ filter: new RegExp(`^${spec.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&')}$`) }, () => ({ path: file }));
        }
      },
    }],
    banner: { js: "import { createRequire as __cr } from 'node:module'; const require = __cr(import.meta.url);" },
  });
  const mod = await import(pathToFileURL(out).href);
  return { mod, work };
}

/** Minimal PNG decoder (8-bit RGB/RGBA, non-interlaced). */
export function decodePng(buf) {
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
}

/** Mean SSIM of two decoded images on luma, over non-overlapping 8x8
 * windows (Wang et al. 2004 constants, L = 255). 1 = identical. */
export function ssim(A, B, win = 8) {
  if (A.width !== B.width || A.height !== B.height) return 0;
  const W = A.width; const H = A.height;
  const lum = (img) => {
    const l = new Float64Array(W * H);
    for (let i = 0; i < W * H; i++) l[i] = 0.299 * img.data[4 * i] + 0.587 * img.data[4 * i + 1] + 0.114 * img.data[4 * i + 2];
    return l;
  };
  const a = lum(A); const b = lum(B);
  const C1 = (0.01 * 255) ** 2; const C2 = (0.03 * 255) ** 2;
  let sum = 0; let n = 0;
  for (let y0 = 0; y0 + win <= H; y0 += win) {
    for (let x0 = 0; x0 + win <= W; x0 += win) {
      let ma = 0; let mb = 0;
      for (let y = y0; y < y0 + win; y++) for (let x = x0; x < x0 + win; x++) { ma += a[y * W + x]; mb += b[y * W + x]; }
      const N = win * win; ma /= N; mb /= N;
      let va = 0; let vb = 0; let cov = 0;
      for (let y = y0; y < y0 + win; y++) {
        for (let x = x0; x < x0 + win; x++) {
          const da = a[y * W + x] - ma; const db = b[y * W + x] - mb;
          va += da * da; vb += db * db; cov += da * db;
        }
      }
      va /= N - 1; vb /= N - 1; cov /= N - 1;
      sum += ((2 * ma * mb + C1) * (2 * cov + C2)) / ((ma * ma + mb * mb + C1) * (va + vb + C2));
      n++;
    }
  }
  return n ? sum / n : 1;
}

export function goldenShots() {
  const golden = JSON.parse(fs.readFileSync(path.join(LIB, 'goldens', 'golden-props.json'), 'utf8'));
  return { env: golden.env ?? { width: 1920, height: 1080, fps: 30 }, shots: golden.shots };
}

export const STORY_TEMPLATES = ['DossierCastGrid', 'PrimaryArtifactCard', 'FlowNetworkDiagram', 'MapLocationZoom', 'CodeSpecTerminal'];
