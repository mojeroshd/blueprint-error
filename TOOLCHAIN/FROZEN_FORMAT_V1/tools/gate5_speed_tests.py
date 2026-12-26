#!/usr/bin/env python3
"""Programme item a (whole-system synthesis §2a) — Gate 5
speed + per-chunk reuse: the standing tests.

  1. Chunk inputs are scoped to the chunk's actual inputs
     (render_chunks.chunk_inputs): a change invalidates
     exactly the chunks whose shot slice / template scope /
     asset scope contains it — no more (the E13 fix round
     re-rendered 21 chunks for 6 chunks' worth of changes),
     no less (a change inside the slice always moves the
     chunk). SYNC.json bookkeeping (kit_commit, and its
     files map at chunk scope) never invalidates; the
     encoder category binds package-lock + the Remotion
     binary version, not a walk of node_modules.
  2. The TEMPLATE_MODULES / QUOTE_BACKDROP_FILES registries
     in render_chunks.py still match the library sources
     they describe (the scoping is sound only while
     animated-line-chart.mjs executes exclusively for
     AnimatedLineChart shots and the backdrop bank is the
     bank layout.mjs picks from).
  3. check_render.extract_frame_png returns byte-identical
     PNGs to the unseeked select=eq(n,N) form it replaced,
     at frame 0, at keyframe boundaries and at the last
     frame.
  4. The render watchdog (render_chunks.run_render) kills
     a hung worker (no output growth, ~0% CPU) loudly, and
     never kills a busy or a producing one.
  5. The per-shot outcome cache replays a shot's recorded
     lines under an unchanged digest and reproduces the
     fresh run's outcomes exactly; a header mismatch
     ignores the cache.

Run: python3 -B tools/gate5_speed_tests.py
(needs ffmpeg, numpy and Pillow — the same prerequisites
as the sibling checker suites.)
"""
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
SRC = TOOLS.parent / "src"
sys.path.insert(0, str(TOOLS))

import check_render as cr  # noqa: E402
import render_chunks as rc  # noqa: E402

FAILURES = []


def expect(name, cond, detail=""):
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def _write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_text(content)


def make_project(root):
    """A minimal render project: one segment, four shots
    tiling four 900-frame chunks exactly, so every chunk
    boundary is also a shot boundary (the transition-
    neighbour cases are exercised by construction)."""
    shots = []
    specs = [
        ("E99_01", "PhotoFull", "pa.jpg"),
        ("E99_02", "DocPage", "db.jpg"),
        ("E99_03", "AnimatedLineChart", None),
        ("E99_04", "QuoteCard", None),
    ]
    for i, (sid, tpl, asset) in enumerate(specs):
        shot = {"shot_id": sid, "start": i * 30.0,
                "end": (i + 1) * 30.0, "duration_s": 30.0,
                "template": tpl, "props": {"n": i}}
        if asset:
            shot["asset"] = {"file": asset}
            shot["asset_id"] = asset.split(".")[0]
        shots.append({"shot": shot, "from": i * 900,
                      "durFrames": 900})
    data = {"fps": 30, "goldens": {},
            "segments": [{"id": "SegA", "start": 0, "end": 120,
                          "frames": 3600, "shots": shots,
                          "w": 1920, "h": 1080}]}
    _write(root / "src" / "data.json", json.dumps(data))
    _write(root / "src" / "index.ts", "export {};\n")
    _write(root / "src" / "templates.tsx", "// fixture\n")
    _write(root / "src" / "frozen" / "layout.mjs", "// layout v1\n")
    _write(root / "src" / "frozen" / "animated-line-chart.mjs",
           "// chart v1\n")
    _write(root / "src" / "frozen" / "limits.json", "{}\n")
    _write(root / "src" / "frozen" / "limits.mjs", "// limits\n")
    _write(root / "src" / "frozen" / "fonts.json", "{}\n")
    sync = {"library": "FROZEN_FORMAT_V1", "kit_commit": "c1",
            "files": {"layout.mjs": "x", "animated-line-chart.mjs": "y"},
            "assets": {}}
    _write(root / "src" / "frozen" / "SYNC.json", json.dumps(sync))
    for name in ("pa.jpg", "db.jpg", "unused.jpg",
                 *rc.QUOTE_BACKDROP_FILES):
        _write(root / "public" / "img" / name,
               f"img:{name}:v1".encode())
    _write(root / "package.json", '{"name":"fixture"}\n')
    _write(root / "package-lock.json", '{"lockfileVersion":3}\n')
    cli = root / "node_modules" / "@remotion" / "cli"
    _write(cli / "package.json",
           json.dumps({"name": "@remotion/cli",
                       "version": "4.0.999-test"}))
    _write(cli / "remotion.js", "// cli\n")
    bin_dir = root / "node_modules" / ".bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    (bin_dir / "remotion").symlink_to("../@remotion/cli/remotion.js")
    return data


def chunk_hashes(project, data):
    cats = rc.enumerate_inputs(project)
    plan = rc.plan_chunks(data["segments"], 900)
    out = {}
    for it in plan:
        _, h = rc.chunk_inputs(cats, data, it["segment"],
                               it["start"], it["end"])
        out[(it["start"], it["end"])] = h
    return out


def test_chunk_scoping(td):
    counter = [0]

    def changed_set(mutate):
        """Changed chunk keys when `mutate` is applied to a
        pristine project (each case starts fresh — mutations
        must not accumulate across cases)."""
        counter[0] += 1
        proj_a, proj_b = td / f"a{counter[0]}", td / f"b{counter[0]}"
        data_a = make_project(proj_a)
        data_b = make_project(proj_b)
        mutate(proj_b)
        data_b = json.loads(
            (proj_b / "src" / "data.json").read_text())
        base = chunk_hashes(proj_a, data_a)
        after = chunk_hashes(proj_b, data_b)
        return {k for k in base if base[k] != after[k]}, base

    def edit_data(proj, fn):
        p = proj / "src" / "data.json"
        d = json.loads(p.read_text())
        fn(d)
        p.write_text(json.dumps(d))

    # (b) a shot-record change: its chunk + the chunks its
    # boundary transitions touch (chunk 0 via the
    # end-at-boundary neighbour, chunk 2 via start-at-
    # boundary), never the far chunk.
    got, base = changed_set(lambda proj: edit_data(
        proj,
        lambda d: d["segments"][0]["shots"][1]["shot"]
        ["props"].update({"n": 99})))
    expect("scoping: 4 chunks hashed", len(base) == 4,
           str(sorted(base)))
    expect("scoping: shot 2 change -> chunks {0,1,2}",
           got == {(0, 899), (900, 1799), (1800, 2699)},
           str(sorted(got)))
    # (c) the last shot: its own chunk + the previous chunk
    # (it is that chunk's end-at-boundary neighbour).
    got, _ = changed_set(lambda proj: edit_data(
        proj,
        lambda d: d["segments"][0]["shots"][3]["shot"]
        ["props"].update({"n": 42})))
    expect("scoping: shot 4 change -> chunks {2,3}",
           got == {(1800, 2699), (2700, 3599)}, str(sorted(got)))
    # (d) the chart module: only chunks whose slice holds
    # an AnimatedLineChart shot (1: as neighbour, 2: own,
    # 3: as neighbour) — never chunk 0.
    def chart_change(proj):
        (proj / "src" / "frozen"
         / "animated-line-chart.mjs").write_text("// chart v2\n")
    got, _ = changed_set(chart_change)
    expect("scoping: chart module -> chunks {1,2,3}",
           got == {(900, 1799), (1800, 2699), (2700, 3599)},
           str(sorted(got)))
    # (e) a shot's asset: only chunks whose slice holds it.
    def asset_change(proj):
        (proj / "public" / "img" / "pa.jpg").write_bytes(
            b"img:pa.jpg:v2")
    got, _ = changed_set(asset_change)
    expect("scoping: shot 1 asset -> chunks {0,1}",
           got == {(0, 899), (900, 1799)}, str(sorted(got)))
    # (f) an unreferenced asset: nothing.
    def unused_change(proj):
        (proj / "public" / "img" / "unused.jpg").write_bytes(b"v2")
    got, _ = changed_set(unused_change)
    expect("scoping: unreferenced asset -> no chunk", got == set(),
           str(sorted(got)))
    # (g) a backdrop-bank file: the QuoteCard chunks only.
    def bank_change(proj):
        (proj / "public" / "img"
         / rc.QUOTE_BACKDROP_FILES[0]).write_bytes(b"bank v2")
    got, _ = changed_set(bank_change)
    expect("scoping: backdrop bank -> chunks {2,3}",
           got == {(1800, 2699), (2700, 3599)}, str(sorted(got)))
    # (h) SYNC bookkeeping alone: nothing. A core source
    # file: everything.
    def sync_only(proj):
        p = proj / "src" / "frozen" / "SYNC.json"
        d = json.loads(p.read_text())
        d["kit_commit"] = "c2-different"
        p.write_text(json.dumps(d))
    got, _ = changed_set(sync_only)
    expect("scoping: SYNC kit_commit only -> no chunk",
           got == set(), str(sorted(got)))

    def core_change(proj):
        (proj / "src" / "frozen" / "layout.mjs").write_text(
            "// layout v2\n")
    got, base = changed_set(core_change)
    expect("scoping: core template source -> all chunks",
           got == set(base), str(sorted(got)))
    # (i) encoder: installed-tree churn is invisible; the
    # lockfile and the Remotion version are bound.
    proj = td / "enc"
    make_project(proj)
    cats = rc.enumerate_inputs(proj)
    enc_files = cats["encoder"]["files"]
    expect("encoder: no node_modules walk entries",
           not any(k.startswith("node_modules/")
                   for k in enc_files),
           str([k for k in enc_files
                if k.startswith("node_modules/")][:3]))
    expect("encoder: remotion version bound",
           enc_files.get("<remotion:version>")
           == rc._canonical_sha("4.0.999-test"))
    enc0 = cats["encoder"]["sha256"]
    _write(proj / "node_modules" / "react" / "index.js",
           "// hand-patched install\n")
    enc1 = rc.enumerate_inputs(proj)["encoder"]["sha256"]
    expect("encoder: node_modules content churn invisible",
           enc1 == enc0)
    _write(proj / "node_modules" / "@remotion" / "cli"
           / "package.json",
           json.dumps({"name": "@remotion/cli",
                       "version": "4.0.1000-test"}))
    enc2 = rc.enumerate_inputs(proj)["encoder"]["sha256"]
    expect("encoder: remotion version change invalidates",
           enc2 != enc0)
    # (j) the legacy whole-segment call shape still works
    # and equals the full-range chunk.
    cats = rc.enumerate_inputs(proj)
    data_now = json.loads((proj / "src" / "data.json").read_text())
    _, whole = rc.chunk_inputs(cats, data_now, "SegA")
    _, ranged = rc.chunk_inputs(cats, data_now, "SegA", 0, 3599)
    expect("scoping: whole-segment call == full-range chunk",
           whole == ranged)


def test_registries():
    layout_src = (SRC / "layout.mjs").read_text()
    i = layout_src.find("QUOTE_BACKDROPS")
    seg = layout_src[i:i + 400]
    bank = tuple(n for n in rc.QUOTE_BACKDROP_FILES if n in seg)
    expect("registry: QUOTE_BACKDROP_FILES == layout.mjs bank",
           bank == rc.QUOTE_BACKDROP_FILES)
    tpl = (SRC / "templates.tsx").read_text()
    case = tpl.find("case 'AnimatedLineChart'")
    nxt = tpl.find("case '", case + 10)
    calls = [m for m in range(len(tpl))
             if tpl.startswith("frontAt(", m)
             and "import" not in tpl[max(0, m - 30):m]]
    expect("registry: frontAt called only inside the "
           "AnimatedLineChart case",
           len(calls) == 1 and case < calls[0] < nxt,
           str(calls))
    lay = layout_src
    spans = []
    pos = 0
    while True:
        c = lay.find("case 'AnimatedLineChart'", pos)
        if c < 0:
            break
        n = lay.find("case '", c + 10)
        spans.append((c, n if n >= 0 else len(lay)))
        pos = c + 10
    calls = [m for m in range(len(lay))
             if lay.startswith("buildAnimatedLineChart(", m)]
    expect("registry: buildAnimatedLineChart called only "
           "inside AnimatedLineChart cases",
           bool(calls) and all(
               any(a <= m <= b for a, b in spans)
               for m in calls),
           str(calls))


def test_extraction_parity(td):
    # The encode mirrors the delivered films' conditions —
    # timescale 90000, long GOP with scenecut keyframes —
    # because the first version of the seeked form (no
    # -vsync 0) duplicated the first emitted frame exactly
    # under those conditions and returned frame N-1 for
    # frame N on E13's film, while passing on a plain
    # encode. testsrc2 changes every frame, so any
    # off-by-one or duplication breaks the byte comparison.
    video = td / "synth.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
         "testsrc2=duration=20:size=320x240:rate=30",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", "250",
         "-sc_threshold", "40", "-video_track_timescale",
         "90000", str(video)],
        check=True, stdin=subprocess.DEVNULL)
    bad = []
    for n in (0, 1, 2, 29, 30, 31, 60, 89, 250, 251, 400, 599):
        old_png, new_png = td / f"o{n}.png", td / f"n{n}.png"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(video),
             "-vf", f"select=eq(n\\,{n})", "-vsync", "0",
             "-frames:v", "1", str(old_png)],
            check=True, stdin=subprocess.DEVNULL)
        if not cr.extract_frame_png(video, n, 30, new_png) \
                or old_png.read_bytes() != new_png.read_bytes():
            bad.append(n)
    expect("extraction: seeked == select, byte-identical "
           "(film-like encode; frames 0,1,2,29,30,31,60,89,"
           "250,251,400,599)", not bad, str(bad))


def _parameter_sets_reference(data):
    """The pre-Phase-2 byte-by-byte NAL walk, verbatim — the
    reference render_chunks._parameter_set_digests must
    reproduce exactly."""
    out = set()
    i = 0
    n = len(data)
    while i < n:
        if data[i:i + 4] == b"\x00\x00\x00\x01":
            start, hdr = i + 4, 4
        elif data[i:i + 3] == b"\x00\x00\x01":
            start, hdr = i + 3, 3
        else:
            i += 1
            continue
        j = start
        while j < n and not (
                data[j:j + 4] == b"\x00\x00\x00\x01"
                or data[j:j + 3] == b"\x00\x00\x01"):
            j += 1
        nal = data[start:j]
        if nal and (nal[0] & 0x1F) in (7, 8):
            out.add(hashlib.sha256(nal).hexdigest())
        i = j if j > i else i + hdr
    return out


def test_parameter_sets_parity(td):
    """Phase 2 item 2: parameter_sets' bytes.find scan returns
    exactly the old per-byte loop's digest set — on a real
    Annex-B dump (two encodes with different SPS) and on
    adversarial byte strings built from start-code
    fragments (runs of zeros, 3- and 4-byte codes back to
    back, codes at both ends, truncated codes)."""
    import random
    video = td / "ps.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
         "testsrc2=duration=2:size=320x240:rate=30",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", "15",
         "-x264-params", "repeat-headers=1", str(video)],
        check=True, stdin=subprocess.DEVNULL)
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video), "-map", "0:v",
         "-c", "copy", "-bsf:v", "h264_mp4toannexb", "-f", "h264",
         "-"], capture_output=True, check=True)
    real = r.stdout
    got = rc._parameter_set_digests(real)
    expect("parameter_sets: bytes.find scan == old loop on a real "
           "Annex-B dump (and finds SPS+PPS)",
           got == _parameter_sets_reference(real) and len(got) >= 2,
           f"{len(got)} sets")
    expect("parameter_sets: the file-level wrapper agrees",
           rc.parameter_sets(video) == got)
    rng = random.Random(20261226)
    frags = [b"\x00", b"\x00\x00", b"\x00\x00\x01",
             b"\x00\x00\x00\x01", b"\x67", b"\x68", b"\x65",
             b"\x01", b"\xff", b"\x27", b"\x28", b"\x07\x08"]
    bad = 0
    for _ in range(3000):
        blob = b"".join(rng.choice(frags)
                        for _ in range(rng.randint(0, 40)))
        if rc._parameter_set_digests(blob) \
                != _parameter_sets_reference(blob):
            bad += 1
    for blob in (b"", b"\x00\x00\x01", b"\x00\x00\x00\x01",
                 b"\x00\x00\x01\x67", b"\x00\x00\x00\x00\x01\x68",
                 b"\x67\x00\x00\x01\x68\x00\x00",
                 real[:4096], real[-4096:]):
        if rc._parameter_set_digests(blob) \
                != _parameter_sets_reference(blob):
            bad += 1
    expect("parameter_sets: bytes.find scan == old loop on 3000 "
           "adversarial start-code strings + edge cases",
           bad == 0, f"{bad} mismatches")


def test_join_probe_parity(td):
    """Phase 2 item 6: the join proof's ONE packet probe per
    file (packet=pts,size,flags,duration) yields exactly the
    pts order, layout and timeline the three separate
    ffprobe calls it replaced produced (reproduced here
    independently), on a B-frame encode where storage and
    presentation order differ."""
    video = td / "jp.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
         "testsrc2=duration=3:size=160x120:rate=30",
         "-c:v", "libx264", "-bf", "3", "-g", "30",
         "-pix_fmt", "yuv420p", "-video_track_timescale", "90000",
         str(video)], check=True, stdin=subprocess.DEVNULL)

    def probe(entries):
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", f"packet={entries}", "-of", "json",
             str(video)], capture_output=True, text=True, check=True)
        return json.loads(r.stdout)["packets"]
    old_pts = [int(p["pts"]) for p in probe("pts")]
    lay = sorted(probe("pts,size,flags"), key=lambda p: int(p["pts"]))
    old_layout = [(int(p["size"]), "K" in (p.get("flags") or ""))
                  for p in lay]
    old_tl = sorted((int(p["pts"]), int(p.get("duration") or 0))
                    for p in probe("pts,duration"))
    table = rc.packet_table(video)
    expect("join probe: one packet table reproduces the three "
           "separate probes (pts order, layout, timeline)",
           rc._pts_order(video, table) == old_pts
           and rc.packet_layout(video, table) == old_layout
           and rc.packet_timeline(video, table) == old_tl
           and old_pts != sorted(old_pts),
           f"{len(old_pts)} packets")
    expect("join probe: a failed table (None) fails every view "
           "closed, never re-probes into a pass",
           rc._pts_order(video, None) is None
           and rc.packet_layout(video, None) is None
           and rc.packet_timeline(video, None) is None
           and rc.packet_hashes(video, None) is None)


def _renderer(script):
    return [sys.executable, "-c", script]


def test_watchdog(td):
    dest = td / "chunk.mp4"
    # The watchdog reads its tuning from the DRIVER's
    # environment (os.environ — where an operator sets it;
    # renderer_env() also forwards TAL_RENDER_* into the
    # render subprocess itself).
    saved = dict(os.environ)
    os.environ["TAL_RENDER_HANG_SECONDS"] = "1.5"
    os.environ["TAL_RENDER_WATCHDOG_POLL_SECONDS"] = "0.2"
    try:
        t0 = time.monotonic()
        try:
            rc.run_render(
                _renderer("import time; time.sleep(30)"), dest)
            hung_err = ""
        except SystemExit as exc:
            hung_err = str(exc)
        dt = time.monotonic() - t0
        expect("watchdog: hung worker killed, driver fails "
               "loudly", "HUNG" in hung_err and dt < 10,
               f"err={hung_err[:80]} dt={dt:.1f}")
        r = rc.run_render(
            _renderer("import time\n"
                      "t0 = time.time()\n"
                      "while time.time() - t0 < 3: pass\n"
                      f"open({str(dest)!r}, 'w').write('x')\n"),
            dest)
        expect("watchdog: busy worker (CPU moving, no "
               "growth) is never killed", r.returncode == 0,
               f"rc={r.returncode}")
        dest2 = td / "chunk2.mp4"
        r = rc.run_render(
            _renderer("import time\n"
                      "for i in range(6):\n"
                      f"    open({str(dest2)!r}, 'a').write('x')\n"
                      "    time.sleep(0.4)\n"),
            dest2)
        expect("watchdog: producing worker (file growing, "
               "idle CPU) is never killed", r.returncode == 0,
               f"rc={r.returncode}")
    finally:
        os.environ.clear()
        os.environ.update(saved)


def test_outcome_cache(td):
    video = td / "seg.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
         "testsrc2=duration=2:size=320x240:rate=30",
         "-c:v", "libx264", "-pix_fmt", "yuv420p",
         str(video)], check=True, stdin=subprocess.DEVNULL)

    def shot(sid):
        return {"shot_id": sid, "template": "PhotoFull",
                "duration_s": 1.0}

    def el(sid):
        return {"id": f"{sid}:photo", "shot_id": sid,
                "kind": "photo",
                "bbox": {"x": 0, "y": 0, "w": 320, "h": 240},
                "frames": {"from": 0, "to": 29},
                "camera": {"scaleFrom": 1.0, "scaleTo": 1.5,
                           "txFrom": 0.0, "txTo": 10.0}}

    shotlist = {"shots": [shot("E99_01"), shot("E99_02")]}
    manifest = {"env": {"width": 320, "height": 240, "fps": 30},
                "shots": [{"shot_id": "E99_01",
                           "elements": [el("E99_01")]},
                          {"shot_id": "E99_02",
                           "elements": [el("E99_02")]}]}
    segments = [{"video": str(video), "fps": 30,
                 "shots": [{"shot_id": "E99_01", "start_frame": 0},
                           {"shot_id": "E99_02", "start_frame": 30}]}]
    sl_p, man_p, seg_p = (td / "shotlist.json", td / "manifest.json",
                          td / "segments.json")
    _write(sl_p, json.dumps(shotlist))
    _write(man_p, json.dumps(manifest))
    _write(seg_p, json.dumps(segments))

    def digest(sid, v):
        return hashlib.sha256(f"{v}:{sid}".encode()).hexdigest()

    def run_check(tag, digests, cache_in=None):
        dig_p = td / f"dig-{tag}.json"
        _write(dig_p, json.dumps(digests))
        out_p = td / f"out-{tag}.json"
        cmd = [sys.executable, "-B", str(TOOLS / "check_render.py"),
               "--shotlist", str(sl_p), "--manifest", str(man_p),
               "--segments", str(seg_p),
               "--limits", str(SRC / "limits.json"),
               "--spec", str(SRC / "deliverable-spec.json"),
               "--shot-digests", str(dig_p),
               "--outcomes-out", str(out_p),
               "--outcomes-cache-out", str(td / f"cache-{tag}.json")]
        if cache_in:
            cmd += ["--outcomes-cache-in", str(cache_in)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        return r, json.loads(out_p.read_text())

    def canon(doc):
        return {"overall": doc["overall"],
                "sections": doc["sections"],
                "failures": sorted(
                    (f["check_id"], f["line"])
                    for f in doc["failures"]),
                "incomplete": sorted(
                    (f["check_id"], f["line"])
                    for f in doc["incomplete"])}

    d1 = {"E99_01": digest("E99_01", "v1"),
          "E99_02": digest("E99_02", "v1")}
    r1, o1 = run_check("fresh", d1)
    cache1 = td / "cache-fresh.json"
    expect("cache: fresh run produced a cache",
           cache1.is_file(), r1.stdout[-300:])
    d2 = {"E99_01": digest("E99_01", "v1"),
          "E99_02": digest("E99_02", "v2")}
    r2, o2 = run_check("replay", d2, cache_in=cache1)
    expect("cache: one shot replayed, outcomes identical "
           "to the fresh run",
           "1 shot(s) replayed" in r2.stdout
           and canon(o2) == canon(o1),
           r2.stdout[-300:])
    r3, o3 = run_check("allreplay", d1, cache_in=cache1)
    expect("cache: both shots replayed, outcomes identical",
           "2 shot(s) replayed" in r3.stdout
           and canon(o3) == canon(o1),
           r3.stdout[-300:])
    tampered = json.loads(cache1.read_text())
    tampered["header"]["spec_sha256"] = "0" * 64
    bad_p = td / "cache-bad.json"
    _write(bad_p, json.dumps(tampered))
    r4, o4 = run_check("badheader", d1, cache_in=bad_p)
    expect("cache: header mismatch ignores the cache, "
           "outcomes still identical",
           "header mismatch" in r4.stdout
           and canon(o4) == canon(o1),
           r4.stdout[-300:])


def main() -> int:
    with tempfile.TemporaryDirectory() as td_s:
        td = Path(td_s)
        for sub in ("scope", "ext", "watch", "cache", "ps", "jp"):
            (td / sub).mkdir()
        test_chunk_scoping(td / "scope")
        test_registries()
        test_extraction_parity(td / "ext")
        test_parameter_sets_parity(td / "ps")
        test_join_probe_parity(td / "jp")
        test_watchdog(td / "watch")
        test_outcome_cache(td / "cache")
    print("ALL PASS" if not FAILURES
          else f"FAILURES: {', '.join(FAILURES)}")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    raise SystemExit(main())
