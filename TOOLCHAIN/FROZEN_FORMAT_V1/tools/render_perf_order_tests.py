#!/usr/bin/env python3
"""Ordering + identity tests for the render driver's parallel
paths (perf pass 2026-12-24, re-based on the Phase 2A port of
kit-builder PR #20, 2026-12-26): the parallel paths must
produce exactly what the serial paths produced — same bytes,
same order, same first refusal.

  * band-off references: the reference index lists the shots
    in plan order; every reference render ran under a one-CPU
    mask (the encode determinism pin, now taken by each pool
    worker for itself) and the CALLING thread's mask is never
    narrowed (Phase 2A: the single-core leak is gone).
  * determinism_check.extract_frames: byte-identical to the
    pre-pass serial select extraction (no -frames:v, batches in
    sequence) on an open-GOP fixture, across several batches.
  * test_extraction_parity: the single-pass rawvideo decode
    (decode_wanted_frames) delivers pixel-hash-identical
    frames to the select path on the open-GOP fixture,
    including the frames presented before a keyframe.
  (The encode-floor identity moved to v212_item6r_negative_
  tests with the segment-weighted-average floor.)

Exit 0 when every check passes.
"""
import contextlib
import hashlib
import io
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_chunks as rc  # noqa: E402
import determinism_check as dc  # noqa: E402

FAILURES = []


def check(name, cond, detail=""):
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def black_chunk(path, frames):
    r = sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
            "color=c=black:s=320x180:r=30", "-frames:v",
            str(frames), "-c:v", "libx264", "-preset", "medium",
            "-profile:v", "high", "-pix_fmt", "yuv420p",
            "-b:v", "9M", "-maxrate", "25M", "-bufsize", "31250k",
            "-x264-params",
            "colorprim=bt709:transfer=bt709:colormatrix=bt709",
            "-color_primaries", "bt709", "-color_trc", "bt709",
            "-colorspace", "bt709", "-video_track_timescale",
            "90000", str(path)])
    if r.returncode != 0:
        raise RuntimeError(r.stderr)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


FAKE_REMOTION = """#!/bin/sh
exit 0
"""


def test_band_off_order(td):
    proj = td / "bo-proj"
    (proj / "src" / "frozen").mkdir(parents=True)
    (proj / "public" / "img").mkdir(parents=True)
    (proj / "public" / "img" / "a.png").write_bytes(b"png")
    (proj / "src" / "frozen" / "templates.tsx").write_text(
        "x = {\n  " + rc.BAND_OFF_ANCHOR + "\n};\n")
    (proj / "src" / "index.tsx").write_text("export default 0;\n")
    out = td / "bo-out"
    out.mkdir()
    man = td / "bo-manifest.json"
    man.write_text(json.dumps({"shots": []}))
    plan = [{"shot_id": f"S{i:02d}", "segment": "SegA",
             "start_frame": 10 * i, "frame": 10 * i + 5}
            for i in range(9)]
    masks = []
    lock = threading.Lock()
    real_run = rc.run

    def fake_run(cmd, cwd=None, env=None):
        if len(cmd) > 1 and cmd[1] == "render":
            time.sleep(random.uniform(0, 0.05))
            with lock:
                masks.append(len(os.sched_getaffinity(0))
                             if hasattr(os, "sched_getaffinity")
                             else 1)
            dest = Path(cmd[4])
            dest.write_bytes(dest.name.encode())
        return subprocess.CompletedProcess(cmd, 0, "", "")

    saved_plan = rc.band_off_plan
    rc.band_off_plan = lambda manifest, data: plan
    rc.run = fake_run
    caller_before = (os.sched_getaffinity(0)
                     if hasattr(os, "sched_getaffinity") else None)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            segfile = rc.produce_band_off_references(
                proj, out, man, {"fps": 30}, Path("remotion"))
    finally:
        rc.run = real_run
        rc.band_off_plan = saved_plan
    caller_after = (os.sched_getaffinity(0)
                    if hasattr(os, "sched_getaffinity") else None)
    check("band-off: the calling thread's CPU mask is unchanged "
          "(no single-core leak)", caller_before == caller_after,
          f"{caller_before} -> {caller_after}")
    doc = json.loads(Path(segfile).read_text())
    check("band-off: reference index in PLAN order",
          [s["shots"][0]["shot_id"] for s in doc["segments"]]
          == [p["shot_id"] for p in plan]
          and [s["first_frame"] for s in doc["segments"]]
          == [p["frame"] for p in plan], str(doc)[:300])
    check("band-off: every reference render ran under a "
          "one-CPU mask (encode determinism pin)",
          len(masks) == len(plan) and set(masks) == {1},
          str(masks))
    variant_public = out / "band-off-project" / "public"
    check("band-off: variant public/ links the project's "
          "public/ (no copy)",
          variant_public.is_symlink()
          and variant_public.resolve()
          == (proj / "public").resolve())
    check("band-off: the variant still patches its own "
          "templates copy; the project is untouched",
          "opacity: 0," in (out / "band-off-project" / "src"
                            / "frozen" / "templates.tsx")
          .read_text()
          and rc.BAND_OFF_ANCHOR in (proj / "src" / "frozen"
                                     / "templates.tsx")
          .read_text())
    # Re-running removes the variant without touching the
    # project's public/ through the link.
    rc.run = fake_run
    rc.band_off_plan = lambda manifest, data: plan
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            rc.produce_band_off_references(
                proj, out, man, {"fps": 30}, Path("remotion"))
    finally:
        rc.run = real_run
        rc.band_off_plan = saved_plan
    check("band-off: rebuilding the variant leaves the "
          "project's public/ intact",
          (proj / "public" / "img" / "a.png").read_bytes()
          == b"png")


def serial_extract(video, frame_numbers, out_dir):
    """The pre-perf-pass extraction, verbatim: serial batches,
    no -frames:v."""
    wanted = sorted(set(frame_numbers))
    out = {}
    for i in range(0, len(wanted), 100):
        batch = wanted[i:i + 100]
        expr = "+".join(f"eq(n\\,{n})" for n in batch)
        bdir = out_dir / f"b{i}"
        bdir.mkdir()
        r = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(video),
             "-vf", f"select='{expr}'", "-vsync", "0",
             str(bdir / "%06d.png")],
            capture_output=True, text=True)
        got = sorted(bdir.glob("*.png"))
        if r.returncode != 0 or len(got) != len(batch):
            return {}
        out.update(dict(zip(batch, got)))
    return out


def test_extract_identity(td):
    v = td / "opengop.mp4"
    r = sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
            "testsrc2=size=160x90:rate=30", "-frames:v", "330",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-x264-params", "open-gop=1:keyint=60",
            "-video_track_timescale", "90000", str(v)])
    check("open-GOP fixture encodes", r.returncode == 0,
          r.stderr[-200:])
    cases = [list(range(0, 330)),
             [0, 1, 57, 58, 59, 60, 61, 119, 120, 329],
             list(range(40, 75)) + list(range(200, 260))
             + list(range(300, 330)),
             list(range(0, 330, 3))]
    for i, frames in enumerate(cases):
        a_dir = td / f"ext-a{i}"
        b_dir = td / f"ext-b{i}"
        a_dir.mkdir()
        b_dir.mkdir()
        a = serial_extract(v, frames, a_dir)
        b = dc.extract_frames(v, frames, b_dir)
        same = a.keys() == b.keys() and all(
            a[k].read_bytes() == b[k].read_bytes() for k in a)
        check(f"extract_frames case {i}: byte-identical to the "
              f"serial select extraction ({len(a)} frames)",
              same)
    (td / "ext-x").mkdir()
    check("extract_frames: an out-of-range frame still fails "
          "the whole extraction closed",
          dc.extract_frames(v, [5, 10000], td / "ext-x") == {})


def test_extraction_parity(td):
    """Pixel-hash parity: decode_wanted_frames (one rawvideo
    decode) vs extract_frames (the select path) on the
    open-GOP fixture test_extract_identity built."""
    v = td / "opengop.mp4"
    frames = [0, 1, 57, 58, 59, 60, 61, 99, 100, 101, 119, 120,
              199, 200, 329]
    pdir = td / "parity-sel"
    pdir.mkdir()
    sel = dc.extract_frames(v, frames, pdir)
    try:
        import numpy as np
        from PIL import Image
    except ImportError as exc:  # gate deps are required in CI
        check("parity: numpy/Pillow available", False, str(exc))
        return
    sel_h = {n: hashlib.sha256(np.asarray(Image.open(p)
             .convert("RGB")).tobytes()).hexdigest()
             for n, p in sel.items()}
    raw_h = {}
    ok = dc.decode_wanted_frames(
        v, frames, lambda n, a: raw_h.__setitem__(
            n, hashlib.sha256(a.tobytes()).hexdigest()))
    check("test_extraction_parity: single-pass decode is "
          "pixel-hash identical to the select path (open GOP)",
          ok and len(sel_h) == len(frames) and sel_h == raw_h,
          f"ok={ok} diff="
          f"{[n for n in frames if sel_h.get(n) != raw_h.get(n)]}")


def main():
    random.seed(20261224)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        test_band_off_order(td)
        test_extract_identity(td)
        test_extraction_parity(td)
    print()
    if FAILURES:
        print(f"render_perf_order_tests: {len(FAILURES)} FAILURES")
        return 1
    print("render_perf_order_tests: ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
