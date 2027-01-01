#!/usr/bin/env node
// Remotion guardrail linter (PR storytelling-guardrails, owner order
// 2027-01-01 07:36 EST). Static, zero-dependency scan of
// src/templates/** (the storytelling registry) for what breaks
// frame-purity or the asset route in a Remotion render:
//
//   css-animation   CSS animation / transition properties, @keyframes
//                   (Chrome animates them on its own clock — a still at
//                   frame N is not a function of N)
//   timer           setTimeout / setInterval / requestAnimationFrame /
//                   requestIdleCallback
//   clock           Date.now() / new Date / performance.now()
//   random          Math.random() (seeded, frame-keyed values only)
//   raw-media       raw <img> / <video> / <audio> (use Remotion's <Img> /
//                   media components with staticFile — they hold
//                   delayRender until the asset is decoded)
//   css-url         url() in background / background-image / mask /
//                   mask-image (an unheld network/static fetch)
//   fontface        `new FontFace` outside the one reviewed loader
//                   (src/templates/storytelling/font-loader.ts), which
//                   must itself hold delayRender / continueRender
//   contract        every registered storytelling template exports a
//                   Zod schema (`<name>Schema = z.object(`) and its
//                   `<name>DefaultProps`
//   font-gate       the editorial faces (FrozenShot's useFontsReady in
//                   src/templates.tsx) and the mono face (font-loader.ts)
//                   both wait on delayRender before any frame or
//                   browser-side measurement
//
// Comments are stripped before scanning (prose may name a banned API).
// Run:  node tools/lint-remotion.mjs            (scan; exit 1 on findings)
//       node tools/lint-remotion.mjs --self-test (red tests: every rule
//                                                  catches its pattern)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const LIB = path.resolve(HERE, '..');
const SRC = path.join(LIB, 'src');
const ROOT = path.join(SRC, 'templates');
const FONT_LOADER = 'storytelling/font-loader.ts';
export const TEMPLATES = ['DossierCastGrid', 'PrimaryArtifactCard', 'FlowNetworkDiagram', 'MapLocationZoom', 'CodeSpecTerminal'];

/** Remove // and block comments, keeping strings, template literals
 * and line structure (so findings report real line numbers). */
export function stripComments(src) {
  let out = '';
  let i = 0;
  let q = null;
  while (i < src.length) {
    const c = src[i];
    const d = src[i + 1];
    if (q) {
      out += c;
      if (c === '\\') { out += d ?? ''; i += 2; continue; }
      if (c === q) q = null;
      i++;
      continue;
    }
    if (c === '"' || c === "'" || c === '`') { q = c; out += c; i++; continue; }
    if (c === '/' && d === '/') { while (i < src.length && src[i] !== '\n') i++; continue; }
    if (c === '/' && d === '*') {
      i += 2;
      while (i < src.length && !(src[i] === '*' && src[i + 1] === '/')) { if (src[i] === '\n') out += '\n'; i++; }
      i += 2;
      continue;
    }
    out += c;
    i++;
  }
  return out;
}

const RULES = [
  { id: 'css-animation', re: /@keyframes\b/g, msg: '@keyframes (CSS animation runs on the browser clock)' },
  { id: 'css-animation', re: /(?:^|[\s{,;'"`(])(animation(?:Name|Duration|Delay|Iteration(?:Count)?|Timing(?:Function)?|PlayState)?|transition(?:Property|Duration|Delay|TimingFunction)?|-webkit-animation|-webkit-transition)\s*:/gm, msg: 'CSS animation / transition property (use interpolate / spring on useCurrentFrame)' },
  { id: 'timer', re: /\b(setTimeout|setInterval|requestAnimationFrame|requestIdleCallback)\s*\(/g, msg: 'timer (frames must not depend on wall-clock callbacks)' },
  { id: 'clock', re: /\bDate\.now\s*\(|\bnew\s+Date\b|\bperformance\.now\s*\(/g, msg: 'wall clock (Date.now / new Date / performance.now)' },
  { id: 'random', re: /\bMath\.random\s*\(/g, msg: 'Math.random (use a seeded / name-keyed hash)' },
  { id: 'raw-media', re: /<(img|video|audio)(?=[\s/>])/g, msg: 'raw media element (use Remotion <Img> / media components with staticFile)' },
  { id: 'css-url', re: /\b(background(?:Image)?|background-image|mask(?:Image)?|mask-image|WebkitMaskImage|-webkit-mask-image)\s*:\s*[^;,}\n]*url\(/g, msg: 'url() in background / mask (unheld fetch)' },
  { id: 'fontface', re: /\bnew\s+FontFace\s*\(/g, msg: `FontFace outside the reviewed loader (${FONT_LOADER})` },
];

function lineOf(src, idx) { return src.slice(0, idx).split('\n').length; }

/** Findings [{file, line, rule, msg}] for one source text. */
export function lintSource(rel, text) {
  const code = stripComments(text);
  const out = [];
  for (const r of RULES) {
    if (r.id === 'fontface' && rel.replace(/\\/g, '/').endsWith(FONT_LOADER)) continue;
    r.re.lastIndex = 0;
    let m;
    while ((m = r.re.exec(code))) out.push({ file: rel, line: lineOf(code, m.index), rule: r.id, msg: r.msg });
  }
  if (rel.replace(/\\/g, '/').endsWith(FONT_LOADER)) {
    for (const need of ['delayRender(', 'continueRender(', 'new FontFace(', 'document.fonts.add(', 'document.fonts.load(']) {
      if (!code.includes(need)) out.push({ file: rel, line: 1, rule: 'font-gate', msg: `the font loader must call ${need.replace('(', '')}` });
    }
    if (/\burl\(/.test(code)) out.push({ file: rel, line: 1, rule: 'font-gate', msg: 'the font loader must load the bundled bytes (no url())' });
  }
  const tpl = TEMPLATES.find((t) => rel.replace(/\\/g, '/').endsWith(`storytelling/${t}.tsx`));
  if (tpl) {
    const lc = tpl[0].toLowerCase() + tpl.slice(1);
    if (!new RegExp(`export const ${lc}Schema = z\\.object\\(`).test(code)) out.push({ file: rel, line: 1, rule: 'contract', msg: `${tpl} must export ${lc}Schema = z.object(...)` });
    if (!new RegExp(`export const ${lc}DefaultProps\\b`).test(code)) out.push({ file: rel, line: 1, rule: 'contract', msg: `${tpl} must export ${lc}DefaultProps` });
  }
  return out;
}

function walk(dir) {
  const out = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) out.push(...walk(p));
    else if (/\.(tsx?|mjs|js)$/.test(e.name)) out.push(p);
  }
  return out.sort();
}

/** The whole-tree scan plus the cross-file font gate. */
export function lintTree() {
  const files = walk(ROOT);
  const findings = [];
  for (const f of files) findings.push(...lintSource(path.relative(SRC, f), fs.readFileSync(f, 'utf8')));
  for (const t of TEMPLATES) if (!files.some((f) => f.endsWith(`${t}.tsx`))) findings.push({ file: `templates/storytelling/${t}.tsx`, line: 0, rule: 'contract', msg: 'registered template file missing' });
  if (!files.some((f) => f.replace(/\\/g, '/').endsWith(FONT_LOADER))) findings.push({ file: FONT_LOADER, line: 0, rule: 'font-gate', msg: 'font loader missing' });
  const host = stripComments(fs.readFileSync(path.join(SRC, 'templates.tsx'), 'utf8'));
  const gate = /function useFontsReady\(\)\s*\{[\s\S]*?delayRender\([\s\S]*?document\.fonts\.ready[\s\S]*?document\.fonts\.load\([\s\S]*?continueRender\(/;
  if (!gate.test(host)) findings.push({ file: 'templates.tsx', line: 0, rule: 'font-gate', msg: 'FrozenShot useFontsReady must hold delayRender until document.fonts.ready + every face loaded' });
  const code = stripComments(fs.readFileSync(path.join(ROOT, 'storytelling', 'CodeSpecTerminal.tsx'), 'utf8'));
  if (!/useMonoFont\(\)/.test(code)) findings.push({ file: 'templates/storytelling/CodeSpecTerminal.tsx', line: 0, rule: 'font-gate', msg: 'CodeSpecTerminal must hold the render on useMonoFont() (the bundled mono FontFace)' });
  return { files, findings };
}

function selfTest() {
  let fails = 0;
  const expect = (name, src, rule, file = 'templates/storytelling/X.tsx') => {
    const got = lintSource(file, src).map((f) => f.rule);
    const ok = rule === null ? got.length === 0 : got.includes(rule);
    console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${ok ? '' : ` — got ${JSON.stringify(got)}`}`);
    if (!ok) fails++;
  };
  expect('catches @keyframes', 'const css = `@keyframes spin { to { opacity: 1 } }`;', 'css-animation');
  expect('catches a CSS transition style key', '<div style={{transition: "opacity 0.3s"}} />', 'css-animation');
  expect('catches a CSS animation style key', '<div style={{animation: "spin 1s"}} />', 'css-animation');
  expect('catches animationName', '<div style={{ animationName: "x" }} />', 'css-animation');
  expect('catches setTimeout', 'setTimeout(() => setOk(true), 10);', 'timer');
  expect('catches setInterval', 'const h = setInterval(tick, 16);', 'timer');
  expect('catches requestAnimationFrame', 'requestAnimationFrame(step);', 'timer');
  expect('catches Date.now()', 'const t = Date.now();', 'clock');
  expect('catches new Date', 'const d = new Date();', 'clock');
  expect('catches performance.now()', 'const t0 = performance.now();', 'clock');
  expect('catches Math.random()', 'const j = Math.random() * 4;', 'random');
  expect('catches a raw <img>', 'return <img src={staticFile("a.png")} />;', 'raw-media');
  expect('catches a raw <video>', 'return <video src="a.mp4" />;', 'raw-media');
  expect('catches a raw <audio>', 'return <audio src="a.mp3"></audio>;', 'raw-media');
  expect('catches url() in backgroundImage', '<div style={{backgroundImage: `url(${src})`}} />', 'css-url');
  expect('catches url() in background shorthand', "<div style={{background: 'url(/paper.jpg) center'}} />", 'css-url');
  expect('catches url() in maskImage', "<div style={{maskImage: 'url(m.svg)'}} />", 'css-url');
  expect('catches url() in mask-image CSS', 'const css = "mask-image: url(m.svg)";', 'css-url');
  expect('catches new FontFace outside the loader', 'const f = new FontFace("X", buf);', 'fontface');
  expect('allows new FontFace in the reviewed loader (with its gate)', "import {continueRender, delayRender} from 'remotion';\nconst h = delayRender('f'); const f = new FontFace('X', b); f.load().then((x) => { document.fonts.add(x); return document.fonts.load('1px X'); }).then(() => continueRender(h));", null, 'templates/storytelling/font-loader.ts');
  expect('the loader without delayRender fails the font gate', "const f = new FontFace('X', b); document.fonts.add(f); document.fonts.load('1px X'); continueRender(0);", 'font-gate', 'templates/storytelling/font-loader.ts');
  expect('the loader fetching a url() fails the font gate', "const h = delayRender('f'); const f = new FontFace('X', 'url(x.woff2)'); document.fonts.add(f); document.fonts.load('1px X'); continueRender(h);", 'font-gate', 'templates/storytelling/font-loader.ts');
  expect('a template without its Zod schema fails the contract', 'export const codeSpecTerminalDefaultProps = {};', 'contract', 'templates/storytelling/CodeSpecTerminal.tsx');
  expect('a template without defaultProps fails the contract', 'export const codeSpecTerminalSchema = z.object({});', 'contract', 'templates/storytelling/CodeSpecTerminal.tsx');
  expect('comments naming banned APIs are ignored', '// no Math.random(), no setTimeout(), no <img>\n/* Date.now() */\nconst a = 1;', null);
  expect('an svg filter url(#id) is not a background url', '<rect filter={`url(#${id})`} />', null);
  expect('Remotion <Img> is allowed', 'return <Img src={staticFile("a.png")} />;', null);
  expect('a word containing "transition" in prose strings is allowed', 'const label = "state transition diagram";', null);
  expect('interpolate on the frame is allowed', 'const o = interpolate(frame, [0, 10], [0, 1], clamp);', null);
  const tree = lintTree();
  const ok = tree.findings.length === 0;
  console.log(`${ok ? 'PASS' : 'FAIL'} the real src/templates/** tree is clean (${tree.files.length} files)${ok ? '' : ' — ' + JSON.stringify(tree.findings)}`);
  if (!ok) fails++;
  console.log(`\nlint-remotion self-test: ${fails ? `FAILED ${fails}` : 'ALL PASS'}`);
  return fails ? 1 : 0;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  if (process.argv.includes('--self-test')) process.exit(selfTest());
  const { files, findings } = lintTree();
  for (const f of findings) console.log(`FAIL ${f.file}:${f.line} [${f.rule}] ${f.msg}`);
  console.log(`lint-remotion: ${findings.length ? `${findings.length} finding(s)` : 'clean'} (${files.length} files under src/templates/)`);
  process.exit(findings.length ? 1 : 0);
}
