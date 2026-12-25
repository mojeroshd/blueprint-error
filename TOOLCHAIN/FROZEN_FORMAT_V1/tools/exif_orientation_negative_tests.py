#!/usr/bin/env python3
"""exif_orientation_negative_tests.py — source photos are
prepared in their DISPLAYED orientation (2026-12-24 root
cause).

A camera JPEG can store its pixels sideways and carry an
EXIF Orientation tag; the browser renders it upright from
the tag. Every tool that opens a SOURCE photo and writes a
prepared asset from it must transpose by the tag first
(PIL.ImageOps.exif_transpose), or the prepared asset — and
anything measured on it — disagrees with the render:

- tools/bake_grade.py bake(): the graded asset the
  renderer shows;
- SYSTEM/scripts/python/measure_faces.py prepare_probe():
  the probe the pool face boxes are measured on (the save
  dropped the tag, so a tagged photo was measured
  sideways).

The fixture is an upright 120x240 picture (red top half,
blue bottom half) stored rotated as 240x120 with
Orientation 6 (rotate 90 CW to display). POSITIVE: each
prepared output is 120x240, red on top, with no
Orientation tag left to double-rotate it. NEGATIVE: the
stored pixels really are sideways (the fixture is not
vacuous). CONTROL: a file with no Orientation tag (and one
tagged Orientation 1) prepares BYTE-IDENTICALLY to the
pre-fix path (no transpose at all) — already-upright
assets do not move by a single byte.

Exit 0 = PASS, 1 = FAIL.
"""
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "SYSTEM" / "scripts" / "python"))

import numpy as np  # noqa: E402
from PIL import Image, ImageOps  # noqa: E402

import bake_grade  # noqa: E402
import measure_faces  # noqa: E402

ORIENTATION = 0x0112
W, H = 120, 240  # upright (displayed) geometry


def upright_image():
    a = np.zeros((H, W, 3), dtype=np.uint8)
    a[: H // 2] = (220, 30, 30)   # red top
    a[H // 2:] = (30, 30, 220)    # blue bottom
    return Image.fromarray(a)


def write_jpeg(path, im, orientation=None):
    kw = {"quality": 95}
    if orientation is not None:
        ex = Image.Exif()
        ex[ORIENTATION] = orientation
        kw["exif"] = ex.tobytes()
    im.save(path, format="JPEG", **kw)


def red_on_top(im):
    a = np.asarray(im.convert("RGB"), dtype=np.float64)
    h = a.shape[0]
    top = a[: h // 3]
    bot = a[2 * h // 3:]
    rb_top = float((top[..., 0] - top[..., 2]).mean())
    rb_bot = float((bot[..., 0] - bot[..., 2]).mean())
    # The grade warms blues, so judge the top-vs-bottom
    # contrast: upright, the top third is red and the bottom
    # third blue (a gap of ~400 raw, ~80 after the bake);
    # sideways, both thirds are the same half-red/half-blue
    # mix (gap ~0).
    return rb_top - rb_bot > 50, rb_top, rb_bot


def orientation_tag(path):
    with Image.open(path) as im:
        return im.getexif().get(ORIENTATION)


def main() -> int:
    fails = []
    passes = 0

    def expect(name, cond, detail=""):
        nonlocal passes
        if cond:
            passes += 1
            print("PASS:", name)
        else:
            fails.append(f"{name} {detail}".strip())
            print("FAIL:", name, detail)

    recipe = json.loads(bake_grade.LIMITS.read_text())["grade"]
    cls = recipe["default_class"]

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        # Stored sideways: Orientation 6 means "rotate 90 CW to
        # display", so the stored pixels are the upright image
        # rotated 90 CCW (PIL ROTATE_90 is counter-clockwise).
        tagged = td / "photo-tagged.jpg"
        write_jpeg(tagged, upright_image().transpose(Image.Transpose.ROTATE_90), 6)
        plain = td / "photo-plain.jpg"
        write_jpeg(plain, upright_image())
        tag1 = td / "photo-tag1.jpg"
        write_jpeg(tag1, upright_image(), 1)

        # NEGATIVE: the fixture is genuinely sideways on disk.
        with Image.open(tagged) as raw:
            ok, _, _ = red_on_top(raw)
            expect("fixture: stored pixels are sideways (240x120, tag 6)",
                   raw.size == (H, W) and raw.getexif().get(ORIENTATION) == 6
                   and not ok, f"size={raw.size}")
        with Image.open(tagged) as raw:
            ok, t, b = red_on_top(ImageOps.exif_transpose(raw))
            expect("fixture: displayed orientation is upright, red on top",
                   ok, f"rb_top={t:.1f} rb_bot={b:.1f}")

        # POSITIVE — bake_grade: the graded asset is upright.
        out = td / "baked"
        out.mkdir()
        bake_grade.bake(tagged, out / tagged.name, cls, recipe)
        with Image.open(out / tagged.name) as baked:
            ok, t, b = red_on_top(baked)
            expect("bake_grade: 90-degree EXIF photo bakes upright (120x240, red top)",
                   baked.size == (W, H) and ok,
                   f"size={baked.size} rb_top={t:.1f} rb_bot={b:.1f}")
        expect("bake_grade: baked asset carries no Orientation tag",
               orientation_tag(out / tagged.name) in (None, 1),
               f"tag={orientation_tag(out / tagged.name)}")

        # POSITIVE — measure_faces probe: measured upright.
        for edge, label in ((2048, "full size"), (100, "downscaled")):
            probe = td / f"probe-{edge}-{tagged.name}"
            size = measure_faces.prepare_probe(tagged, probe, edge)
            with Image.open(probe) as pim:
                ok, t, b = red_on_top(pim)
                expect(f"measure_faces: probe ({label}) is upright",
                       pim.size == size and size[1] > size[0] and ok,
                       f"size={size} rb_top={t:.1f} rb_bot={b:.1f}")
            expect(f"measure_faces: probe ({label}) carries no Orientation tag",
                   orientation_tag(probe) in (None, 1))

        # CONTROL — untagged / Orientation 1: byte-identical to the
        # pre-fix path (no transpose).
        real_transpose = ImageOps.exif_transpose
        for src in (plain, tag1):
            ref_dir, new_dir = td / f"ref-{src.stem}", td / f"new-{src.stem}"
            ref_dir.mkdir()
            new_dir.mkdir()
            bake_grade.bake(src, new_dir / src.name, cls, recipe)
            new_probe_full = new_dir / "probe-full.jpg"
            new_probe_small = new_dir / "probe-small.jpg"
            measure_faces.prepare_probe(src, new_probe_full, 2048)
            measure_faces.prepare_probe(src, new_probe_small, 100)
            ImageOps.exif_transpose = lambda im, **kw: im
            try:
                bake_grade.bake(src, ref_dir / src.name, cls, recipe)
                ref_probe_full = ref_dir / "probe-full.jpg"
                ref_probe_small = ref_dir / "probe-small.jpg"
                measure_faces.prepare_probe(src, ref_probe_full, 2048)
                measure_faces.prepare_probe(src, ref_probe_small, 100)
            finally:
                ImageOps.exif_transpose = real_transpose
            expect(f"control ({src.stem}): bake bytes identical to no-transpose path",
                   (new_dir / src.name).read_bytes()
                   == (ref_dir / src.name).read_bytes())
            expect(f"control ({src.stem}): probe bytes identical to no-transpose path",
                   new_probe_full.read_bytes() == ref_probe_full.read_bytes()
                   and new_probe_small.read_bytes() == ref_probe_small.read_bytes())

        # The no-transpose reference really is the broken path:
        # with the transpose stubbed out, the tagged photo bakes
        # sideways — so the positive cases above are proving the
        # transpose, not an accident of the fixture.
        ImageOps.exif_transpose = lambda im, **kw: im
        try:
            bake_grade.bake(tagged, out / "sideways.jpg", cls, recipe)
        finally:
            ImageOps.exif_transpose = real_transpose
        with Image.open(out / "sideways.jpg") as sw:
            ok, _, _ = red_on_top(sw)
            expect("negative: without the transpose the tagged photo bakes sideways",
                   sw.size == (H, W) and not ok, f"size={sw.size}")
        # ...and the pre-fix probe (resize/save of the stored
        # pixels) measured it sideways too.
        ImageOps.exif_transpose = lambda im, **kw: im
        try:
            size = measure_faces.prepare_probe(tagged, td / "probe-sideways.jpg", 2048)
        finally:
            ImageOps.exif_transpose = real_transpose
        with Image.open(td / "probe-sideways.jpg") as sw:
            ok, _, _ = red_on_top(sw)
            expect("negative: without the transpose the probe is sideways",
                   size == (H, W) and not ok, f"size={size}")

    print()
    if fails:
        print(f"EXIF ORIENTATION NEGATIVE TESTS: FAIL ({len(fails)}/{len(fails) + passes})")
        for f in fails:
            print(" -", f)
        return 1
    print(f"EXIF ORIENTATION NEGATIVE TESTS: PASS ({passes})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
