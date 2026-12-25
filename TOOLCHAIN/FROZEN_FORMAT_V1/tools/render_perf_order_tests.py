#!/usr/bin/env python3
"""Ordering + identity tests for the render driver's perf pass
(2026-12-24): the parallel paths must produce exactly what the
serial paths produced — same bytes, same order, same first
refusal.

  * _map_ordered: results in input order whatever the finish
    order; a failure is returned in its slot, never raised
    early.
  * enforce_encode_floor: one worker (the serial order) vs the
    default pool over two sub-floor segments — byte-identical
    chunks and evidence, identical phases (bar their seconds)
    and identical printed lines; an unmeasurable chunk fails
    closed with the serial message.
  * band-off references: the reference index lists the shots
    in plan order, every reference render ran under a one-CPU
    mask, and the variant's public/ is a link to the project's
    (never written through).
  * determinism_check.extract_frames: byte-identical to the
    pre-pass serial select extraction (no -frames:v, batches in
    sequence) on an open-GOP fixture, across several batches.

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


def test_map_ordered():
    def slow(x):
        time.sleep(random.uniform(0, 0.05))
        if x in (3, 7):
            raise SystemExit(f"boom {x}")
        return x * x

    res = rc._map_ordered(slow, range(10), workers=8)
    check("_map_ordered keeps input order",
          [v for ok, v in res if ok]
          == [x * x for x in range(10) if x not in (3, 7)])
    first = next(v for ok, v in res if not ok)
    check("_map_ordered: first failure in INPUT order is "
          "the one a serial loop hits first",
          isinstance(first, SystemExit) and str(first) == "boom 3",
          repr(first))
    check("_map_ordered of nothing is empty",
          rc._map_ordered(slow, []) == [])


def _floor_run(base, workers):
    seg_dims = {"SEGA": (320, 180), "SEGB": (320, 180)}
    plan = []
    for seg, spans in (("SEGA", ((0, 29), (30, 59), (60, 69))),
                       ("SEGB", ((0, 44), (45, 89)))):
        for s, e in spans:
            plan.append({"segment": seg, "start": s, "end": e,
                         "frames": e - s + 1})
    dests = {}
    for it in plan:
        dests[(it["segment"], it["start"])] = \
            base / f"{it['segment']}-{it['start']:06d}.mp4"

    def dest_for(it):
        return dests[(it["segment"], it["start"])]

    saved = rc._parallel_workers
    if workers == 1:
        rc._parallel_workers = lambda n: 1
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            phases = rc.enforce_encode_floor(
                plan, dest_for, floor_kbps=8000.0, fps=30,
                seg_dims=seg_dims)
    finally:
        rc._parallel_workers = saved
    files = {p.name: sha(p) for p in sorted(base.iterdir())}
    for ph in phases:
        ph.pop("seconds", None)
    return phases, buf.getvalue(), files


def test_floor_identity(td):
    src = td / "floor-src"
    src.mkdir()
    for seg, spans in (("SEGA", ((0, 29), (30, 59), (60, 69))),
                       ("SEGB", ((0, 44), (45, 89)))):
        for s, e in spans:
            black_chunk(src / f"{seg}-{s:06d}.mp4", e - s + 1)
    serial = td / "floor-serial"
    par = td / "floor-parallel"
    shutil.copytree(src, serial)
    shutil.copytree(src, par)
    p1, out1, f1 = _floor_run(serial, 1)
    p2, out2, f2 = _floor_run(par, None)
    check("encode floor: both segments floored",
          [p["name"] for p in p1]
          == ["encode-floor:SEGA", "encode-floor:SEGB"], str(p1))
    check("encode floor: parallel phases == serial phases",
          p1 == p2, f"{p1} vs {p2}")
    check("encode floor: parallel prints == serial prints "
          "(same lines, same order)",
          out1 == out2 and out1.count("encode floor:") == 2,
          f"{out1!r} vs {out2!r}")
    check("encode floor: chunks + evidence byte-identical "
          "(serial vs parallel)",
          f1 == f2 and len(f1) >= 10,
          json.dumps({k: (f1.get(k), f2.get(k))
                      for k in set(f1) | set(f2)
                      if f1.get(k) != f2.get(k)})[:400])
    check("encode floor: no .floor.mp4 temp left behind",
          not any(n.endswith(".floor.mp4") for n in f2))

    # Fail closed in serial order: SEGB's second chunk is
    # missing — the measurement refuses with the serial
    # message, naming that chunk.
    gone = td / "floor-missing"
    shutil.copytree(src, gone)
    (gone / "SEGB-000045.mp4").unlink()
    plan = [{"segment": "SEGB", "start": 0, "end": 44,
             "frames": 45},
            {"segment": "SEGB", "start": 45, "end": 89,
             "frames": 45}]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            rc.enforce_encode_floor(
                plan, lambda it: gone / f"SEGB-{it['start']:06d}.mp4",
                floor_kbps=8000.0, fps=30,
                seg_dims={"SEGB": (320, 180)})
        msg = None
    except SystemExit as exc:
        msg = str(exc)
    check("encode floor: an unmeasurable chunk fails closed "
          "with the serial message",
          msg is not None and "SEGB-000045.mp4 cannot be "
          "measured" in msg, str(msg))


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
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            segfile = rc.produce_band_off_references(
                proj, out, man, {"fps": 30}, Path("remotion"))
    finally:
        rc.run = real_run
        rc.band_off_plan = saved_plan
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


def main():
    random.seed(20261224)
    test_map_ordered()
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        test_floor_identity(td)
        test_band_off_order(td)
        test_extract_identity(td)
    print()
    if FAILURES:
        print(f"render_perf_order_tests: {len(FAILURES)} FAILURES")
        return 1
    print("render_perf_order_tests: ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
