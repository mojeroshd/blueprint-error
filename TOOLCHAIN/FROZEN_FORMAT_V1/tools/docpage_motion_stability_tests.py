#!/usr/bin/env python3
"""FROZEN FORMAT — DocPage motion-stability test (standing test).

Defect class (owner report 2026-12-07, proven by measurement on the
E14/E15 films): a DocPage push-in on a heavily downscaled scan
(portrait scan shown at ~0.40x native) rendered in TWO ALTERNATING
RESAMPLING STATES on alternate frames when the camera was a CSS
transform on the wrapper div and the render ran at concurrency >= 2
— a +-0.6-1.2 px 15 Hz square-wave oscillation, worst at the side
farthest from the transform origin, present through the whole hold
(worst measured: E15_42, right strip +-1.21 px). The fix expresses
the camera as layout geometry in templates.tsx (DocPage); this test
is the standing proof that the class stays dead.

What it does:
  1. generates a synthetic downscaled scan (1603x2141 portrait page,
     dense text-like lines — the E15_42 asset's geometry class);
  2. builds a throwaway host project, syncs the library under test
     into it, and renders ONE 6 s DocPage push-in through Remotion
     at concurrency 2 (the production trigger condition). The shot
     mirrors the E15_42 configuration exactly — focus target, its
     caption plate and long credit included: both the fine texture
     and the full layer stack proved load-bearing for reproduction
     (a coarse page, or the shot rendered bare, stays clean even on
     the broken code — measured during this test's own build);
  3. measures the hold with sub-pixel phase correlation on a
     right-side strip of the document (the investigation's method):
     per-frame dx over the hold must stay at the clean-shot level.

Verdicts: exit 0 PASS, exit 1 FAIL (alternation present, or the
render did not move — a static render never passes vacuously),
exit 3 CANNOT RUN (no node, no node_modules source, no cv2/PIL —
an environment gap is reported, never converted into a pass).

Usage:
  python3 -B tools/docpage_motion_stability_tests.py \
      --node-modules <dir with @remotion/* + react + @fontsource> \
      [--toolchain <FROZEN_FORMAT_V1 dir>] [--keep]

--toolchain defaults to this script's own toolchain; point it at a
pre-fix checkout to watch the test go red (the fix's red/green proof
was run exactly that way, 2026-12-07).
"""
import argparse
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRAMES = 180          # 6 s at 30 fps
HOLD_FROM = 85        # landing is ~2.5 s in (frame 75); margin added
STRIP = (1040, 240, 1240, 740)   # x0, y0, x1, y1 — right doc strip
DX_RMS_MAX = 0.05     # clean shots measure 0.001-0.003; defective ~1.2
MAD_MAX = 0.5         # clean holds measure ~0.08; defective 3.9-18.9
MIN_MOVE_PX = 20.0    # the push-in must visibly move the texture

PACKAGE_JSON = {
    "name": "docpage-motion-test",
    "version": "1.0.0",
    "private": True,
    "dependencies": {
        "@fontsource/eb-garamond": "^5.2.7",
        "@fontsource/playfair-display": "^5.2.8",
        "@remotion/bundler": "4.0.534",
        "@remotion/cli": "4.0.534",
        "@remotion/renderer": "4.0.534",
        "react": "19.2.4",
        "react-dom": "19.2.4",
        "remotion": "4.0.534",
    },
}

INDEX_TSX = """import '@fontsource/eb-garamond/400.css';
import '@fontsource/eb-garamond/500.css';
import '@fontsource/eb-garamond/700.css';
import '@fontsource/eb-garamond/400-italic.css';
import '@fontsource/playfair-display/700.css';
import '@fontsource/playfair-display/900.css';
import { AbsoluteFill, Composition, Img, Sequence, registerRoot, staticFile } from 'remotion';
// @ts-ignore - vendored frozen library (synced from the kit)
import { FrozenShot } from './frozen/templates';

const SHOT: any = {
  shot_id: 'T-DocShake', start: 0, end: 6.0, duration_s: 6.0,
  template: 'DocPage',
  props: {
    camera_move: 'push-in',
    caption: { text: 'LICENSED TO REOPEN \\u00b7 THE RESERVE BANKS\\' LISTS', reveal: [2.2, 3.0], out: 6.0 },
    focus: { x0: 0.2059, y0: 0.2059, x1: 0.7941, y1: 0.7941 },
    docAspect: 1603 / 2141,
    band_none: 'synthetic stability-test page; no spoken passage',
  },
  asset: { file: 'synthetic-scan.jpg' },
  credit: 'Licensed banks list, circular of March 13, 1933 \\u00b7 Federal Reserve Bank of Dallas (FRASER)',
};

// Mirrors the production segment composition (pilot Grade wrapper:
// dark ground + vignette + grain overlay above the shot) — the layer
// stack is part of the trigger conditions, so the test renders the
// shot the way production does, not bare.
export const TestComp: React.FC = () => (
  <AbsoluteFill style={{ background: '#0e0d0b' }}>
    <Sequence from={0} durationInFrames={180}>
      <FrozenShot shot={SHOT} />
    </Sequence>
    <AbsoluteFill style={{
      background: 'radial-gradient(ellipse at 50% 45%, transparent 55%, rgba(0,0,0,0.42) 100%)',
    }} />
    <Img src={staticFile('img/grain.png')} style={{
      width: '100%', height: '100%', objectFit: 'cover', opacity: 0.05,
    }} />
  </AbsoluteFill>
);

const Root: React.FC = () => (
  <Composition id="DocShakeTest" component={TestComp}
    durationInFrames={180} fps={30} width={1920} height={1080} />
);

registerRoot(Root);
"""

RENDER_MJS = """import fs from 'node:fs';
import path from 'node:path';
import { bundle } from '@remotion/bundler';
import { renderMedia, selectComposition } from '@remotion/renderer';

const out = process.argv[2];
const serveUrl = await bundle({
  entryPoint: path.resolve('src/index.tsx'),
  onProgress: () => {},
  webpackOverride: (c) => c,
});
const comp = await selectComposition({ serveUrl, id: 'DocShakeTest' });
await renderMedia({
  composition: comp, serveUrl, codec: 'h264',
  outputLocation: out, concurrency: 2,
});
fs.writeFileSync(out + '.done', 'done\\n');
console.log('docpage-motion-test render complete ->', out);
"""


def make_synthetic_scan(dest: Path) -> None:
    """A portrait 'scan': warm paper with strong per-pixel grain and
    dense text lines built from 2-4 px vertical strokes — hairline
    detail at the resampling limit, the texture class that triggers
    the defect (a coarse-bar page measured clean even on the broken
    code, so the fine recipe is load-bearing). Deterministic."""
    from PIL import Image, ImageDraw

    rng = random.Random(1837)
    W, H = 1603, 2141
    img = Image.new("RGB", (W, H), (233, 224, 199))
    px = img.load()
    for _ in range(400000):
        x, y = rng.randrange(W), rng.randrange(H)
        dv = rng.randrange(-16, 17)
        r, g, b = px[x, y]
        px[x, y] = (max(0, min(255, r + dv)), max(0, min(255, g + dv)),
                    max(0, min(255, b + dv)))
    d = ImageDraw.Draw(img)
    ink = (40, 36, 31)

    def text_line(x0, x1, y, thick=3, height=11):
        x = x0
        while x < x1 - 20:
            wlen = rng.randrange(30, 110)
            cx = x
            while cx < min(x + wlen, x1):
                sw = max(2, int(thick * rng.choice((0.8, 1.0, 1.2))))
                d.rectangle([cx, y, cx + sw, y + height], fill=ink)
                cx += sw + rng.randrange(2, 5)
            x += wlen + rng.randrange(10, 22)

    for col_x, col_w in ((110, 660), (840, 660)):
        y = 120
        while y < H - 120:
            if rng.random() < 0.08:
                text_line(col_x, col_x + col_w, y, thick=5, height=17)
                y += 44
            else:
                text_line(col_x, col_x + col_w, y)
                y += 27
    img.save(dest, quality=92)


def make_grain(dest: Path) -> None:
    """The grade wrapper's grain overlay tile (production uses a
    static grain.png; the test generates its own)."""
    from PIL import Image

    rng = random.Random(77)
    img = Image.new("L", (512, 512))
    img.putdata([rng.randrange(0, 256) for _ in range(512 * 512)])
    img.convert("RGB").save(dest)


def link_node_modules(src: Path, dest: Path) -> None:
    """Symlink a node_modules tree entry-by-entry (the pipeline's
    host pattern); @remotion gets a real dir so the vendored
    layout-utils can sit beside the symlinks."""
    dest.mkdir(parents=True)
    for entry in sorted(src.iterdir()):
        if entry.name == "@remotion":
            sub = dest / "@remotion"
            sub.mkdir()
            for e2 in sorted(entry.iterdir()):
                if e2.name != "layout-utils":
                    (sub / e2.name).symlink_to(e2)
        elif entry.name != "layout-utils":
            (dest / entry.name).symlink_to(entry)


def measure(mp4: Path) -> dict:
    import cv2
    import numpy as np

    cap = cv2.VideoCapture(str(mp4))
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32))
    cap.release()
    if len(frames) < FRAMES:
        raise RuntimeError(f"render produced {len(frames)} frames, "
                           f"expected {FRAMES}")
    x0, y0, x1, y1 = STRIP
    win = cv2.createHanningWindow((x1 - x0, y1 - y0), cv2.CV_32F)
    dxs, mads = [], []
    for i in range(HOLD_FROM, FRAMES - 1):
        a = frames[i][y0:y1, x0:x1]
        b = frames[i + 1][y0:y1, x0:x1]
        (dx, _dy), _r = cv2.phaseCorrelate(a, b, win)
        dxs.append(dx)
        mads.append(float(np.abs(a - b).mean()))
    # Motion sanity: the page's right edge displacement
    # between early and landed. Phase correlation on the
    # strip aliases under the 1.83x scale change (periodic
    # text lines; measured 6.0 px on a render whose edge
    # travelled ~270 px, 2026-12-14) — a translation
    # estimator cannot price a zoom. The bright page edge
    # against the dark ground is the direct measurement:
    # median rightmost bright column over rows clear of
    # the caption/credit plates.
    def right_edge(frame):
        cols = []
        for y in range(150, 700, 10):
            bright = [x for x in range(frame.shape[1] - 1,
                                        700, -1)
                      if frame[y, x] > 150]
            if bright:
                cols.append(bright[0])
        cols.sort()
        return cols[len(cols) // 2] if cols else 0
    move = abs(right_edge(frames[70]) - right_edge(frames[5]))
    return {
        "hold_dx_rms": math.sqrt(sum(d * d for d in dxs) / len(dxs)),
        "hold_dx_max": max(abs(d) for d in dxs),
        "hold_mad_mean": sum(mads) / len(mads),
        "move_displacement_px": float(move),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--node-modules", type=Path, default=None,
                    help="a node_modules tree carrying the pinned "
                         "Remotion/React/fontsource packages")
    ap.add_argument("--toolchain", type=Path, default=HERE.parent,
                    help="FROZEN_FORMAT_V1 dir whose library is tested "
                         "(default: this script's own)")
    ap.add_argument("--keep", action="store_true",
                    help="keep the throwaway project/render for review")
    args = ap.parse_args()

    try:
        import cv2  # noqa: F401
        import PIL  # noqa: F401
    except ImportError:
        print("docpage-motion-test: CANNOT RUN — cv2/PIL not importable "
              "in this interpreter (the suite environment provides "
              "both); refusing to report a verdict")
        return 3
    if shutil.which("node") is None:
        print("docpage-motion-test: CANNOT RUN — node not on PATH")
        return 3
    nm_src = args.node_modules
    if nm_src is None or not (nm_src / "@remotion" / "renderer").exists():
        print("docpage-motion-test: CANNOT RUN — --node-modules must "
              "name a tree with @remotion/renderer (a provisioned "
              "host project's node_modules)")
        return 3
    toolchain = args.toolchain.resolve()
    if not (toolchain / "tools" / "sync_library.py").exists():
        print(f"docpage-motion-test: CANNOT RUN — no toolchain at "
              f"{toolchain}")
        return 3
    kit_repo = toolchain.parents[1]

    work = Path(tempfile.mkdtemp(prefix="docpage-motion-"))
    proj = work / "project"
    (proj / "src").mkdir(parents=True)
    (proj / "public" / "img").mkdir(parents=True)
    try:
        (proj / "package.json").write_text(json.dumps(PACKAGE_JSON,
                                                      indent=1))
        (proj / "src" / "index.tsx").write_text(INDEX_TSX)
        (proj / "render.mjs").write_text(RENDER_MJS)
        make_synthetic_scan(proj / "public" / "img" / "synthetic-scan.jpg")
        make_grain(proj / "public" / "img" / "grain.png")
        link_node_modules(nm_src.resolve(), proj / "node_modules")
        # the vendored layout-utils rides with the library, as in a
        # provisioned host (sync does not carry it)
        vend = toolchain / "vendor" / "@remotion" / "layout-utils"
        if vend.exists():
            shutil.copytree(vend, proj / "node_modules" / "@remotion"
                            / "layout-utils")
        sync = subprocess.run(
            [sys.executable, "-B", str(toolchain / "tools"
                                       / "sync_library.py"),
             str(proj), str(kit_repo)],
            capture_output=True, text=True)
        if sync.returncode != 0:
            print("docpage-motion-test: CANNOT RUN — library sync "
                  f"failed:\n{sync.stdout}\n{sync.stderr}")
            return 3
        out_mp4 = work / "docshake-test.mp4"
        env = dict(os.environ)
        env.setdefault("TMPDIR", str(work))
        render = subprocess.run(
            ["node", "render.mjs", str(out_mp4)], cwd=proj, env=env,
            capture_output=True, text=True, timeout=1200)
        if render.returncode != 0 or not out_mp4.exists():
            print("docpage-motion-test: CANNOT RUN — render failed:\n"
                  + (render.stdout or "")[-2000:] + "\n"
                  + (render.stderr or "")[-2000:])
            return 3
        m = measure(out_mp4)
        print("docpage-motion-test measurements: "
              f"hold dx RMS {m['hold_dx_rms']:.4f} px "
              f"(max {m['hold_dx_max']:.3f}), "
              f"hold MAD mean {m['hold_mad_mean']:.3f}, "
              f"move displacement {m['move_displacement_px']:.1f} px")
        if m["move_displacement_px"] < MIN_MOVE_PX:
            print("docpage-motion-test: FAIL — the render barely moved "
                  "(< 20 px page-edge displacement); a static render "
                  "proves nothing about the shake")
            return 1
        if m["hold_dx_rms"] > DX_RMS_MAX or m["hold_mad_mean"] > MAD_MAX:
            print("docpage-motion-test: FAIL — hold-period alternate-"
                  "frame resampling alternation is present (the "
                  "2026-12-07 document-shake defect class)")
            return 1
        print("docpage-motion-test: PASS — hold is stable at the "
              "clean-shot level under a concurrency-2 render")
        return 0
    finally:
        if args.keep:
            print(f"docpage-motion-test: kept work dir {work}")
        else:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
