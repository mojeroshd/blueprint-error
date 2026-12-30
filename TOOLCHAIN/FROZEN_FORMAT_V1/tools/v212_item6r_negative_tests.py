#!/usr/bin/env python3
"""FROZEN FORMAT v1 — v2.12 item 6 REMAINDER negative tests.

Covers the remainder build's checker/driver behaviours:

  * the encode floor (render_chunks): the 9M pin, the
    packet-sum measurement, and the segment-uniform filler
    re-encode that guarantees the spec floor on the
    lowest-complexity fixture (a black segment — the E12
    failure shape, where an ABR target alone measured
    ~19 kbps against a 9M target);
  * the highlight oracle (check_render section D): the
    reference is a band-off render of the SAME shot/frame;
    no reference -> UNDETERMINED (an INCOMPLETE outcome,
    never a FAIL, never the old cross-shot fallback);
  * doc_zoom_centre (check_render section A): scoped by
    the manifest-DECLARED move, with the anti-relabelling
    control (a pan whose zoom changes is rejected);
  * the named-FAIL adjudication path
    (adjudicate_run_record.py): releasing X must not
    release Y; hash mismatch rejected; expired rejected;
    incomplete sign-off rejected; a controlled check
    without its checker-defect ticket rejected.

Fixtures are generated in a temp dir (ffmpeg lavfi videos,
PIL frames, synthetic manifests). Usage:
    python3 v212_item6r_negative_tests.py
Exit code 0 when every expectation holds.
"""
import datetime
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

import render_chunks as rc  # noqa: E402

PY = sys.executable


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def make_video(path, frames_spec, size="320x180", fps=30):
    """frames_spec: list of (color, frame_count) lavfi segments
    concatenated into one h264 file with the pinned colour trio."""
    inputs = []
    filters = []
    for i, (color, _n) in enumerate(frames_spec):
        inputs += ["-f", "lavfi", "-i",
                   f"color={color}:s={size}:r={fps}"]
    n = len(frames_spec)
    if n == 1:
        filt = "[0:v]null[v]"
    else:
        filt = "".join(f"[{i}:v]" for i in range(n)) + \
            f"concat=n={n}:v=1:a=0[v]"
    total = sum(cnt for _c, cnt in frames_spec)
    r = sh(["ffmpeg", "-y", "-v", "error", *inputs,
            "-filter_complex", filt, "-map", "[v]",
            "-frames:v", str(total),
            "-c:v", "libx264", "-preset", "medium",
            "-profile:v", "high", "-pix_fmt", "yuv420p",
            "-b:v", rc.ENCODE_VIDEO_BITRATE, "-maxrate", "25M",
            "-bufsize", "31250k",
            "-x264-params", "colorprim=bt709:transfer=bt709:"
                            "colormatrix=bt709",
            "-color_primaries", "bt709", "-color_trc", "bt709",
            "-colorspace", "bt709", str(path)])
    if r.returncode != 0:
        raise RuntimeError(f"fixture encode failed: {r.stderr}")
    return path


def main() -> int:
    fails = []

    def expect(name, cond, detail=""):
        print(f"{'PASS' if cond else 'FAIL'}: {name}"
              + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            fails.append(f"{name}: {detail}")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)

        # ---------- encode floor ----------
        expect("render pin targets 9M",
               rc.ENCODE_VIDEO_BITRATE == "9M",
               rc.ENCODE_VIDEO_BITRATE)
        cmd = rc.render_command("remotion", "url",
                                {"segment": "S", "start": 0,
                                 "end": 9}, "d", 1)
        # 540p draft mode (2026-12-29): 1080p (default)
        # carries no --scale; RENDER_RESOLUTION=540p adds
        # exactly --scale=0.5 and halves the expected dims;
        # any other value fails closed.
        _old_res = os.environ.pop("RENDER_RESOLUTION", None)
        try:
            expect("1080p render carries no --scale",
                   not any(a.startswith("--scale") for a in cmd)
                   and rc.render_dims(1920, 1080) == (1920, 1080),
                   " ".join(cmd))
            os.environ["RENDER_RESOLUTION"] = "540p"
            _dcmd = rc.render_command(
                "remotion", "url",
                {"segment": "S", "start": 0, "end": 9}, "d", 1)
            expect("540p draft adds --scale=0.5 and nothing else",
                   _dcmd == cmd + ["--scale=0.5"]
                   and rc.render_dims(1920, 1080) == (960, 540)
                   and rc.is_draft_render(),
                   " ".join(_dcmd))
            os.environ["RENDER_RESOLUTION"] = "720p"
            try:
                rc.render_scale()
                _bad_ok = False
            except SystemExit:
                _bad_ok = True
            expect("unknown RENDER_RESOLUTION fails closed",
                   _bad_ok, "accepted 720p")
        finally:
            os.environ.pop("RENDER_RESOLUTION", None)
            if _old_res is not None:
                os.environ["RENDER_RESOLUTION"] = _old_res
        # Hotfix 2026-12-30 (first real 540p run): the plan
        # job pipes `render_chunks.py --plan` stdout into jq,
        # so stdout must be pure JSON at every resolution;
        # the draft banner goes to stderr.
        _pp = td / "plan-project"
        (_pp / "src").mkdir(parents=True)
        (_pp / "src" / "data.json").write_text(json.dumps(
            {"fps": 30, "segments": [{"id": "S1", "w": 1920,
                                      "h": 1080, "frames": 60}]}))
        for _res in ("1080p", "540p"):
            _env = dict(os.environ, RENDER_RESOLUTION=_res)
            _r = subprocess.run(
                [sys.executable, "-B",
                 str(TOOLS / "render_chunks.py"),
                 "--project", str(_pp),
                 "--out", str(td / f"plan-out-{_res}"),
                 "--chunk-frames", "900", "--plan"],
                capture_output=True, text=True, env=_env)
            try:
                _doc = json.loads(_r.stdout)
                _ok = (_r.returncode == 0
                       and isinstance(_doc.get("chunks"), list)
                       and len(_doc["chunks"]) == 1)
            except ValueError as _e:
                _ok, _doc = False, str(_e)
            expect(f"--plan stdout is pure JSON at {_res}",
                   _ok, f"rc={_r.returncode} stdout="
                   f"{_r.stdout[:120]!r} ({_doc if not _ok else ''})")
            expect(f"--plan draft banner on stderr only at {_res}",
                   ("never uploadable" in _r.stderr)
                   == (_res == "540p")
                   and "never uploadable" not in _r.stdout,
                   _r.stderr[-200:])
        expect("render_command carries the 9M pin",
               "--video-bitrate" in cmd
               and cmd[cmd.index("--video-bitrate") + 1] == "9M",
               " ".join(cmd))
        # Encode determinism (parity round, 2026-12-07):
        # the VBV pair stays pinned (the Batch 16 Q6
        # agreement is untouched) and repeatability comes
        # from the threads-1 pin, not from dropping VBV.
        expect("render_command still carries the VBV pair "
               "(determinism is not bought by dropping it)",
               "--max-rate" in cmd
               and cmd[cmd.index("--max-rate") + 1] == "25M"
               and "--buffer-size" in cmd
               and cmd[cmd.index("--buffer-size") + 1]
               == "31250k",
               " ".join(cmd))
        expect("the determinism pin is threads-1",
               rc.ENCODE_DETERMINISM == "threads-1",
               rc.ENCODE_DETERMINISM)
        if hasattr(rc.os, "sched_getaffinity"):
            saved = rc.os.sched_getaffinity(0)
            try:
                cpu = rc.pin_render_thread()
                now = rc.os.sched_getaffinity(0)
                expect("pin_render_thread pins the calling "
                       "thread to exactly one CPU",
                       cpu is not None and len(now) == 1
                       and cpu in now,
                       f"cpu={cpu} mask={now}")
            finally:
                rc.os.sched_setaffinity(0, saved)

        # The lowest-complexity fixture: a segment of two
        # black chunks. The plain ABR encode measures in
        # the tens of kbps — the E12 shape.
        seg_dir = td / "floorseg"
        seg_dir.mkdir()
        items = []
        dests = {}
        for i, (start, end) in enumerate(((0, 59), (60, 119))):
            p = seg_dir / f"SEG-{start}-{end}.mp4"
            make_video(p, [("black", 60)])
            item = {"segment": "SEG", "start": start,
                    "end": end, "frames": 60}
            items.append(item)
            dests[start] = p
        before = {it["start"]: rc.measure_avg_video_bitrate_kbps(
            dests[it["start"]]) for it in items}
        expect("black chunks measure far below the floor "
               "before the pass (the defect shape)",
               all(v is not None and v < 1000
                   for v in before.values()),
               str(before))
        phases = rc.enforce_encode_floor(
            items, lambda it: dests[it["start"]],
            floor_kbps=8000.0, fps=30,
            seg_dims={"SEG": (320, 180)})
        after = {it["start"]: rc.measure_avg_video_bitrate_kbps(
            dests[it["start"]]) for it in items}
        expect("every floored chunk measures at/above "
               "the 8000 kbps floor",
               all(v is not None and v >= 8000
                   for v in after.values()),
               str(after))
        expect("floor pass reports one phase for the segment",
               len(phases) == 1
               and phases[0]["name"] == "encode-floor:SEG"
               and phases[0]["min_before_kbps"] < 8000
               and phases[0]["min_after_kbps"] >= 8000,
               str(phases))
        expect("floored chunks keep their frame counts",
               all(rc.probe_frames(dests[it["start"]]) == 60
                   for it in items))
        ps = [rc.parameter_sets(dests[it["start"]])
              for it in items]
        expect("floored chunks share ONE parameter-set "
               "tuple (the join contract survives)",
               ps[0] is not None and ps[0] == ps[1],
               str(ps))
        expect("chunk evidence re-issued over floored bytes",
               all(Path(str(dests[it["start"]])
                        + ".evidence.json").is_file()
                   for it in items),
               str(sorted(p.name for p in seg_dir.iterdir())))
        # The re-encode must be bit-deterministic: the
        # W2 clean comparison judges an incremental build
        # against a clean build frame for frame, and a
        # multithreaded x264 encode is not reproducible
        # across runs on a shared-quota host (measured —
        # the batch16 A-C7 regression this guards).
        det_src = td / "floor-det-src.mp4"
        make_video(det_src, [("black", 60)])
        det_hashes = set()
        for i in range(2):
            det_dest = td / f"floor-det-{i}.mp4"
            sh(rc.filler_reencode_command(
                det_src, det_dest, 10000, 30, 1500))
            det_hashes.add(hashlib.sha256(
                det_dest.read_bytes()).hexdigest())
        expect("the filler re-encode is bit-deterministic "
               "across runs (W2 clean-compare contract)",
               len(det_hashes) == 1, str(det_hashes))

        # The re-encode must keep the native chunk track
        # timescale (1/90000): an unpinned ffmpeg encode
        # lands at 1/15360, the floored segment joins at
        # that timescale beside 1/90000 segments, and the
        # assembly's stream-copy concat collapses the
        # later segments' timestamps onto the first
        # segment's duration (E15 Gate 5, measured: the
        # assembled film probed 200.26 s of video against
        # 593.39 s of audio; the same concat over
        # timescale-uniform segments measures 593.37 s).
        det_stream = rc.probe_stream(det_dest)
        expect("the filler re-encode keeps the native "
               "1/90000 track timescale",
               det_stream is not None
               and det_stream.get("time_base") == "1/90000",
               str(det_stream and det_stream.get("time_base")))

        # A segment already above the floor is untouched.
        rich = td / "rich.mp4"
        make_video(rich, [("white", 30)])
        # White at CRF-less ABR is still low; use noise for
        # a genuinely rich chunk instead.
        r = sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                "-i", "nullsrc=s=320x180:r=30:d=2,geq=random(1)*255:128:128",
                "-frames:v", "60", "-c:v", "libx264",
                "-preset", "medium", "-profile:v", "high",
                "-pix_fmt", "yuv420p", "-b:v", "9M",
                "-maxrate", "25M", "-bufsize", "31250k",
                "-x264-params", "colorprim=bt709:"
                                "transfer=bt709:"
                                "colormatrix=bt709",
                "-color_primaries", "bt709", "-color_trc",
                "bt709", "-colorspace", "bt709", str(rich)])
        expect("noise fixture encodes", r.returncode == 0,
               r.stderr[-200:])
        rich_item = {"segment": "RICH", "start": 0, "end": 59,
                     "frames": 60}
        rich_avg = rc.measure_avg_video_bitrate_kbps(rich)
        rich_hash = hashlib.sha256(rich.read_bytes()).hexdigest()
        phases2 = rc.enforce_encode_floor(
            [rich_item], lambda it: rich,
            floor_kbps=8000.0, fps=30,
            seg_dims={"RICH": (320, 180)})
        if rich_avg is not None and rich_avg >= 8000:
            # Phase 2: the decision is recorded even when it
            # is a no-op ("held"), and the bytes stay the
            # renderer's own.
            expect("above-floor segment is byte-untouched and "
                   "its 'held' decision is recorded",
                   len(phases2) == 1
                   and phases2[0]["decision"] == "held"
                   and phases2[0]["segment_avg_kbps"] >= 8000
                   and hashlib.sha256(
                       rich.read_bytes()).hexdigest() == rich_hash,
                   f"avg={rich_avg} phases={phases2}")
        else:
            expect("noise fixture measures above the floor "
                   "(fixture sanity)", False,
                   f"avg={rich_avg}")

        # Phase 2 item 1: the floor is judged on the
        # SEGMENT-weighted average (final_gates' own
        # measurement at segment scope). A segment whose
        # rich chunk carries a short black chunk above the
        # floor is held — the black chunk alone is under
        # the floor, the joined segment is not — and its
        # bytes are untouched; the same black chunk with a
        # rich chunk too short to carry it is re-encoded.
        mix_dir = td / "floormix"
        mix_dir.mkdir()
        rich_long = mix_dir / "MIX-0-59.mp4"
        rich_long.write_bytes(rich.read_bytes())
        black_short = mix_dir / "MIX-60-62.mp4"
        make_video(black_short, [("black", 3)])
        mix_items = [{"segment": "MIX", "start": 0, "end": 59,
                      "frames": 60},
                     {"segment": "MIX", "start": 60, "end": 62,
                      "frames": 3}]
        mix_dest = {0: rich_long, 60: black_short}
        _bm = rc.measure_video_bytes_seconds(black_short)
        _rm = rc.measure_video_bytes_seconds(rich_long)
        _seg = rc.segment_weighted_kbps([_rm, _bm], 63, 30)
        expect("mixed segment fixture: black chunk under the "
               "floor, segment-weighted average above it",
               _bm is not None and _bm[0] * 8 / _bm[1] / 1000 < 8000
               and _seg is not None and _seg >= 8000,
               f"black={_bm} seg={_seg}")
        _hashes = {k: hashlib.sha256(v.read_bytes()).hexdigest()
                   for k, v in mix_dest.items()}
        ph_mix = rc.enforce_encode_floor(
            mix_items, lambda it: mix_dest[it["start"]],
            floor_kbps=8000.0, fps=30,
            seg_dims={"MIX": (320, 180)})
        expect("segment-weighted average above the floor: "
               "held, no re-encode, every byte untouched",
               len(ph_mix) == 1 and ph_mix[0]["decision"] == "held"
               and ph_mix[0]["min_chunk_kbps"] < 8000
               and all(hashlib.sha256(v.read_bytes()).hexdigest()
                       == _hashes[k] for k, v in mix_dest.items()),
               str(ph_mix))
        # The plan-duration term keeps the estimate honest:
        # a segment the plan says is long cannot be carried
        # by a short rich chunk's bytes.
        expect("segment-weighted average errs low: the plan "
               "duration bounds the denominator",
               rc.segment_weighted_kbps([_rm, _bm], 6300, 30)
               < 8000)

        # ---------- check_render: doc_zoom_centre scoping ----------
        a_dir = td / "zoom"
        a_dir.mkdir()

        def zoom_fixture(name, doc_el, band_el=None):
            els = [doc_el] + ([band_el] if band_el else [])
            manifest = {"env": {"width": 1920, "height": 1080,
                                "fps": 30},
                        "shots": [{"shot_id": "T1_01",
                                   "elements": els}]}
            shotlist = {"shots": [{
                "shot_id": "T1_01", "template": "DocPage",
                "duration_s": 2.0, "props": {}}]}
            mp = a_dir / f"{name}-manifest.json"
            sp = a_dir / f"{name}-shotlist.json"
            mp.write_text(json.dumps(manifest))
            sp.write_text(json.dumps(shotlist))
            out = a_dir / f"{name}-outcomes.json"
            r = sh([PY, "-B", str(TOOLS / "check_render.py"),
                    "--shotlist", str(sp), "--manifest", str(mp),
                    "--outcomes-out", str(out)])
            doc = json.loads(out.read_text()) \
                if out.is_file() else {}
            ids = [f["check_id"]
                   for f in doc.get("failures", [])]
            return ids

        DOC_BBOX = {"x": 673.11, "y": 64.8, "w": 573.78,
                    "h": 864}
        honest_pan = {"kind": "doc", "id": "T1_01:doc",
                      "frames": {"from": 0, "to": 60},
                      "bbox": DOC_BBOX,
                      "zoom": {"z": 1.5, "cx": 960,
                               "cy": 496.8, "land_s": 1.92},
                      "cam": {"move": "pan-v",
                              "from": {"z": 2, "cx": 960,
                                       "cy": 864},
                              "to": {"z": 2, "cx": 960,
                                     "cy": 216},
                              "land_s": 1.92}}
        ids = zoom_fixture("honest-pan", honest_pan)
        expect("honest band-less pan-v passes doc_zoom_centre "
               "(the E12 false positive)",
               "A:T1_01:doc_zoom_centre" not in ids, str(ids))

        zooming_pan = json.loads(json.dumps(honest_pan))
        zooming_pan["cam"]["to"]["z"] = 2.5
        ids = zoom_fixture("zooming-pan", zooming_pan)
        expect("a 'pan-v' whose zoom changes is rejected "
               "(anti-relabelling)",
               "A:T1_01:doc_zoom_centre" in ids, str(ids))

        drifting_pan = json.loads(json.dumps(honest_pan))
        drifting_pan["cam"]["to"]["cx"] = 900
        ids = zoom_fixture("drifting-pan", drifting_pan)
        expect("a 'pan-v' travelling on the x axis is rejected",
               "A:T1_01:doc_zoom_centre" in ids, str(ids))

        offcentre_push = {"kind": "doc", "id": "T1_01:doc",
                          "frames": {"from": 0, "to": 60},
                          "bbox": DOC_BBOX,
                          "zoom": {"z": 1.5, "cx": 700,
                                   "cy": 496.8, "land_s": 1.5}}
        ids = zoom_fixture("offcentre-push", offcentre_push)
        expect("band-less push-in off the document centre "
               "still fails (pre-v2.12 behaviour preserved)",
               "A:T1_01:doc_zoom_centre" in ids, str(ids))

        band_el = {"kind": "band", "id": "T1_01:band",
                   "bbox": {"x": 760, "y": 300, "w": 400,
                            "h": 200},
                   "frames": {"from": 0, "to": 60},
                   "lines": [{"x": 780, "y": 320, "w": 360,
                              "h": 40}]}
        ids = zoom_fixture("banded-zooming-pan", zooming_pan,
                           band_el)
        expect("a banded 'pan-v' whose zoom changes is "
               "rejected too",
               "A:T1_01:doc_zoom_centre" in ids, str(ids))
        ids = zoom_fixture("banded-honest-pan", honest_pan,
                           band_el)
        expect("a banded honest pan-v is not rejected by "
               "the anti-relabelling control",
               "A:T1_01:doc_zoom_centre" not in ids, str(ids))

        # Programme item (b): pan-zoom scoping. The layout's
        # pan-zoom lands on the LAST spoken region — E12_20's
        # real cam record lands at (940.59, 648) on a page
        # whose centre is (960, 496.8). Before the scoping,
        # the band-less centre test compared that landing
        # against the document centre and false-failed it;
        # E12's three band-less pan-zooms escaped only
        # because their last region was the page centre.
        honest_pan_zoom = {"kind": "doc", "id": "T1_01:doc",
                           "frames": {"from": 0, "to": 60},
                           "bbox": DOC_BBOX,
                           "zoom": {"z": 1.5, "cx": 940.59,
                                    "cy": 648, "land_s": 1.92},
                           "cam": {"move": "pan-zoom",
                                   "from": {"z": 1.2,
                                            "cx": 960,
                                            "cy": 300},
                                   "to": {"z": 1.5,
                                          "cx": 940.59,
                                          "cy": 648},
                                   "land_s": 1.92}}
        ids = zoom_fixture("honest-pan-zoom", honest_pan_zoom)
        expect("honest band-less pan-zoom landing off the "
               "document centre passes doc_zoom_centre "
               "(programme (b): judged on its declared intent)",
               "A:T1_01:doc_zoom_centre" not in ids, str(ids))

        still_pan_zoom = json.loads(json.dumps(honest_pan_zoom))
        still_pan_zoom["cam"]["from"] = {"z": 1.5, "cx": 960,
                                         "cy": 496.8}
        still_pan_zoom["cam"]["to"] = {"z": 1.5, "cx": 960,
                                       "cy": 496.8}
        ids = zoom_fixture("still-pan-zoom", still_pan_zoom)
        expect("a 'pan-zoom' that neither travels nor zooms "
               "is rejected (anti-relabelling)",
               "A:T1_01:doc_zoom_centre" in ids, str(ids))

        ids = zoom_fixture("banded-honest-pan-zoom",
                           honest_pan_zoom, band_el)
        expect("a banded honest pan-zoom is not rejected by "
               "the centre test (halves judged at the "
               "declared end states)",
               "A:T1_01:doc_zoom_centre" not in ids, str(ids))

        # ---------- check_render: highlight oracle ----------
        from PIL import Image, ImageDraw
        d_dir = td / "oracle"
        d_dir.mkdir()
        W, H, FPS, FRAMES = 320, 180, 30, 40
        LINE2 = (40, 80, 280, 92)       # x0, y0, x1, y1
        BAND = (30, 74, 290, 98)        # covers LINE2 + margin

        def page(with_band, opaque_band=False):
            img = Image.new("RGB", (W, H), (245, 242, 235))
            dr = ImageDraw.Draw(img, "RGBA")
            for (x0, y0, x1, y1) in ((40, 40, 280, 52), LINE2,
                                     (40, 120, 280, 132)):
                dr.rectangle([x0, y0, x1, y1], fill=(20, 20, 20))
            if with_band:
                if opaque_band:
                    dr.rectangle([BAND[0], BAND[1], BAND[2],
                                  BAND[3]], fill=(255, 217, 77))
                else:
                    dr.rectangle([BAND[0], BAND[1], BAND[2],
                                  BAND[3]],
                                 fill=(255, 217, 77, 140))
            return img

        def encode(frames, path):
            tmp = d_dir / (path.stem + "-frames")
            tmp.mkdir(exist_ok=True)
            for i, fr in enumerate(frames):
                fr.save(tmp / f"f{i:03d}.png")
            # Lossless: the oracle's channel eps (3) sits
            # just above the production masters' noise
            # floor; a default-CRF toy encode rings around
            # every glyph and drowns the differential.
            r = sh(["ffmpeg", "-y", "-v", "error", "-framerate",
                    str(FPS), "-i", str(tmp / "f%03d.png"),
                    "-c:v", "libx264", "-qp", "0",
                    "-pix_fmt", "yuv420p", str(path)])
            if r.returncode != 0:
                raise RuntimeError(r.stderr)

        seg_video = d_dir / "seg.mp4"
        encode([page(True)] * FRAMES
               + [page(True, opaque_band=True)] * FRAMES,
               seg_video)
        # The band-off reference: T1_01's own page, band
        # unpainted — one frame, at the with-frame index.
        bo_video = d_dir / "band-off.mp4"
        encode([page(False)], bo_video)

        doc_el_d = {"kind": "doc", "id": "T1_01:doc",
                    "frames": {"from": 0, "to": FRAMES},
                    "bbox": {"x": 0, "y": 0, "w": W, "h": H},
                    "zoom": {"z": 1.0, "cx": W / 2, "cy": H / 2,
                             "land_s": 1.0}}
        band_el_d = {"kind": "band", "id": "T1_01:band",
                     "bbox": {"x": BAND[0], "y": BAND[1],
                              "w": BAND[2] - BAND[0],
                              "h": BAND[3] - BAND[1]},
                     "frames": {"from": 0, "to": FRAMES},
                     "lines": [{"x": LINE2[0], "y": LINE2[1],
                                "w": LINE2[2] - LINE2[0],
                                "h": LINE2[3] - LINE2[1]}]}
        manifest_d = {"env": {"width": W, "height": H,
                              "fps": FPS},
                      "shots": [
                          {"shot_id": "T1_01",
                           "elements": [doc_el_d, band_el_d]},
                          {"shot_id": "T1_02",
                           "elements": [doc_el_d]}]}
        shotlist_d = {"shots": [
            {"shot_id": "T1_01", "template": "DocPage",
             "duration_s": FRAMES / FPS, "props": {}},
            {"shot_id": "T1_02", "template": "DocPage",
             "duration_s": FRAMES / FPS,
             "props": {"band_none": "second page shown as "
                                    "evidence"}}]}
        mp = d_dir / "manifest.json"
        sp = d_dir / "shotlist.json"
        mp.write_text(json.dumps(manifest_d))
        sp.write_text(json.dumps(shotlist_d))
        segs = d_dir / "segments.json"
        segs.write_text(json.dumps([{
            "video": str(seg_video), "fps": FPS,
            "shots": [{"shot_id": "T1_01", "start_frame": 0},
                      {"shot_id": "T1_02",
                       "start_frame": FRAMES}]}]))
        bosegs = d_dir / "band-off-segments.json"
        bosegs.write_text(json.dumps({"segments": [{
            "video": str(bo_video), "fps": FPS,
            "first_frame": FRAMES - 5,
            "shots": [{"shot_id": "T1_01",
                       "start_frame": 0}]}]}))

        def run_checker(extra):
            out = d_dir / "outcomes.json"
            r = sh([PY, "-B", str(TOOLS / "check_render.py"),
                    "--shotlist", str(sp), "--manifest", str(mp),
                    "--segments", str(segs),
                    "--outcomes-out", str(out), *extra])
            doc = json.loads(out.read_text()) \
                if out.is_file() else {}
            return r, doc

        # (1) No band-off reference: UNDETERMINED — an
        # INCOMPLETE entry, NOT a FAIL (the old code
        # borrowed T1_02's first frame here and failed the
        # honest band: the next shot's opaque band rect
        # collapses the differential).
        r, doc = run_checker([])
        d_fails = [f for f in doc.get("failures", [])
                   if f["check_id"] == "D:T1_01:highlight"]
        d_inc = [f for f in doc.get("incomplete", [])
                 if f["check_id"] == "D:T1_01:highlight"]
        expect("no band-off reference -> UNDETERMINED "
               "(INCOMPLETE), never a FAIL",
               not d_fails and len(d_inc) == 1
               and doc["sections"]["D"]["outcome"]
               == "INCOMPLETE",
               f"fails={d_fails} incomplete={d_inc}")
        # (2) With the band-off reference of the same
        # shot/frame: the honest band PASSes section D.
        r, doc = run_checker(["--band-off-segments",
                              str(bosegs)])
        d_fails = [f for f in doc.get("failures", [])
                   if f["check_id"].startswith("D:")]
        d_inc = [f for f in doc.get("incomplete", [])
                 if f["check_id"].startswith("D:")]
        expect("band-off reference -> section D PASSes "
               "the honest band",
               not d_fails and not d_inc
               and doc["sections"]["D"]["outcome"] == "PASS",
               f"fails={d_fails} incomplete={d_inc}")
        # (3) A band-off reference of a DIFFERENT page
        # (its ink sits nowhere near the band): the
        # containment proof FAILs — the reference is
        # used, not trusted. (A reference with NO ink at
        # all is the degenerate case: unmeasurable ->
        # INCOMPLETE, like any unusable reference.)
        wrong_bo = d_dir / "band-off-wrong.mp4"
        wrong = Image.new("RGB", (W, H), (245, 242, 235))
        _dr = ImageDraw.Draw(wrong)
        for (x0, y0, x1, y1) in ((40, 16, 280, 28),
                                 (40, 140, 280, 152),
                                 (40, 158, 280, 170)):
            _dr.rectangle([x0, y0, x1, y1], fill=(20, 20, 20))
        encode([wrong], wrong_bo)
        bosegs_wrong = d_dir / "band-off-segments-wrong.json"
        bosegs_wrong.write_text(json.dumps({"segments": [{
            "video": str(wrong_bo), "fps": FPS,
            "first_frame": FRAMES - 5,
            "shots": [{"shot_id": "T1_01",
                       "start_frame": 0}]}]}))
        r, doc = run_checker(["--band-off-segments",
                              str(bosegs_wrong)])
        d_fails = [f for f in doc.get("failures", [])
                   if f["check_id"] == "D:T1_01:highlight"]
        expect("band-off reference of another page -> "
               "highlight FAIL (the proof still bites)",
               len(d_fails) >= 1, str(doc.get("failures")))
        # (4) parse_outcomes expands the UNDETERMINED
        # channel into INCOMPLETE run-record entries.
        r2, doc2 = run_checker([])
        entries = rc.parse_outcomes(doc2)
        inc_entries = [e for e in entries
                       if e["outcome"] == "INCOMPLETE"
                       and e["check_id"] == "D:T1_01:highlight"]
        expect("parse_outcomes expands UNDETERMINED into "
               "an INCOMPLETE entry",
               len(inc_entries) == 1, str(entries))

        # ---------- band-off variant machinery ----------
        src_text = "a\nopacity: elOpacity(frame, band, 8, 5),\nb"
        expect("band-off patch replaces the one anchor",
               rc.patch_band_off_templates(src_text)
               == "a\nopacity: 0,\nb")
        for bad in ("no anchor here",
                    src_text + "\n" + src_text):
            try:
                rc.patch_band_off_templates(bad)
                ok = False
            except ValueError:
                ok = True
            expect("band-off patch refuses a missing/"
                   "duplicated anchor", ok)
        plan = rc.band_off_plan(manifest_d, {"fps": FPS,
                                             "segments": [{
                                                 "id": "SegA",
                                                 "shots": [
                                                     {"from": 0,
                                                      "shot": {"shot_id": "T1_01"}},
                                                     {"from": FRAMES,
                                                      "shot": {"shot_id": "T1_02"}}]}]})
        expect("band_off_plan picks the banded shot at "
               "band_to - 5",
               plan == [{"shot_id": "T1_01",
                         "segment": "SegA", "start_frame": 0,
                         "frame": FRAMES - 5}], str(plan))

        # End-to-end --band-off production against a fake
        # remotion (the render_pipeline convention): the
        # variant is a COPY — the source project's
        # templates.tsx keeps its anchor byte for byte.
        FAKE_REMOTION = """#!/bin/sh
if [ "$1" = "bundle" ]; then
  prev=""; out=""
  for a in "$@"; do [ "$prev" = "--out-dir" ] && out="$a"; prev="$a"; done
  mkdir -p "$out"
  exit 0
fi
if [ "$1" = "render" ]; then
  cp "$TAL_RENDER_FAKE_FRESH_MP4" "$4"
  exit 0
fi
exit 0
"""
        bo_dir = td / "band-off-e2e"
        proj = bo_dir / "proj"
        (proj / "src" / "frozen").mkdir(parents=True)
        (proj / "node_modules" / ".bin").mkdir(parents=True)
        stub = proj / "node_modules" / ".bin" / "remotion"
        stub.write_text(FAKE_REMOTION)
        stub.chmod(0o755)
        anchor_line = ("opacity: elOpacity(frame, band, "
                       "8, 5),")
        (proj / "src" / "frozen" / "templates.tsx").write_text(
            "// fixture templates\nexport const x = {\n  "
            + anchor_line + "\n};\n")
        (proj / "src" / "index.tsx").write_text(
            "export default 0;\n")
        (proj / "package.json").write_text(
            '{"name": "fixture", "version": "1.0.0"}\n')
        data_bo = {"fps": FPS, "segments": [{
            "id": "SegA", "frames": 2 * FRAMES, "w": W,
            "h": H,
            "shots": [{"from": 0,
                       "shot": {"shot_id": "T1_01"}},
                      {"from": FRAMES,
                       "shot": {"shot_id": "T1_02"}}]}]}
        (proj / "src" / "data.json").write_text(
            json.dumps(data_bo))
        man_bo = bo_dir / "manifest.json"
        man_bo.write_text(json.dumps(manifest_d))
        out_bo = bo_dir / "out"
        env = {**os.environ,
               "TAL_RENDER_FAKE_FRESH_MP4": str(bo_video)}
        r = sh([PY, "-B", str(TOOLS / "render_chunks.py"),
                "--project", str(proj), "--out", str(out_bo),
                "--manifest", str(man_bo), "--band-off"],
               env=env)
        segfile = out_bo / "band-off-segments.json"
        doc = json.loads(segfile.read_text()) \
            if segfile.is_file() else {}
        entries = doc.get("segments", [])
        expect("--band-off production writes the reference "
               "index for the banded shot",
               r.returncode == 0 and len(entries) == 1
               and entries[0]["first_frame"] == FRAMES - 5
               and entries[0]["shots"] == [{
                   "shot_id": "T1_01", "start_frame": 0}]
               and Path(entries[0]["video"]).is_file(),
               f"rc={r.returncode} doc={doc} "
               f"err={r.stderr[-300:]}")
        variant_tpl = (out_bo / "band-off-project" / "src"
                       / "frozen" / "templates.tsx")
        expect("the variant copy carries the band-off "
               "patch; the source project is untouched",
               variant_tpl.is_file()
               and "opacity: 0," in variant_tpl.read_text()
               and anchor_line not in variant_tpl.read_text()
               and anchor_line in (
                   proj / "src" / "frozen"
                   / "templates.tsx").read_text())
        # A project whose band paint moved: production
        # refuses (the driver exits non-zero) rather than
        # deriving a variant it cannot trust.
        (proj / "src" / "frozen" / "templates.tsx").write_text(
            "// no anchor here\n")
        r = sh([PY, "-B", str(TOOLS / "render_chunks.py"),
                "--project", str(proj), "--out", str(out_bo),
                "--manifest", str(man_bo), "--band-off"],
               env=env)
        expect("--band-off production refuses a project "
               "without the band-paint anchor",
               r.returncode != 0, f"rc={r.returncode}")

        # ---------- adjudication path (apply tool) ----------
        import seal_key
        adj_dir = td / "adjudication"
        key_file = adj_dir / "throwaway-key.txt"
        key_file.parent.mkdir(parents=True)
        key_file.write_text("v212-item6r-fixture-key\n")
        adj_env = {**os.environ,
                   "TAL_SEAL_HMAC_KEY_FILE": str(key_file)}
        os.environ["TAL_SEAL_HMAC_KEY_FILE"] = str(key_file)
        checker_sha = rc.sha256_file(TOOLS / "check_render.py")
        film_bytes = b"film-bytes-for-adjudication"
        film_sha = hashlib.sha256(film_bytes).hexdigest()
        ev_bytes = b"evidence-frame-bytes"
        ev_sha = hashlib.sha256(ev_bytes).hexdigest()
        # Hardened contract (2026-12-03): the regression
        # case is a named test in a repo file — this file
        # itself, hashed at runtime; the token below is
        # the named case: hardening_regression_case.
        reg_sha = rc.sha256_file(
            TOOLS / "v212_item6r_negative_tests.py")
        reg_artifact = (
            "TOOLCHAIN/FROZEN_FORMAT_V1/tools/"
            "v212_item6r_negative_tests.py"
            "::hardening_regression_case")
        roster_seats = json.loads(
            (TOOLS / "council_roster.json").read_text())["seats"]

        def make_adj_case(name, adj_mutate=None,
                          record_mutate=None):
            root = adj_dir / name
            packet = (root / "docs" / "ledger" / "task"
                      / "e99-test")
            packet.mkdir(parents=True)
            (packet / "full.mp4").write_bytes(film_bytes)
            (packet / "T1_01-frame.png").write_bytes(ev_bytes)
            (packet / "T1_02-frame.png").write_bytes(
                b"evidence-frame-bytes-t102")
            (packet / "episode-state.json").write_text(
                json.dumps({"episode": "e99-test"}))
            # Fix 13 reproduction inputs: a checker run on
            # these packet files FAILs both checks below —
            # T1_01's off-centre push-in (doc_zoom_centre,
            # the zoom fixture's shape) and T1_02's
            # slab plate (plate_hug).
            cr_manifest = {
                "env": {"width": 1920, "height": 1080,
                        "fps": 30},
                "shots": [
                    {"shot_id": "T1_01", "elements": [
                        {"kind": "doc", "id": "T1_01:doc",
                         "frames": {"from": 0, "to": 60},
                         "bbox": {"x": 673.11, "y": 64.8,
                                  "w": 573.78, "h": 864},
                         "zoom": {"z": 1.5, "cx": 700,
                                  "cy": 496.8,
                                  "land_s": 1.5}}]},
                    {"shot_id": "T1_02", "elements": [
                        {"kind": "plate", "id": "T1_02:plate",
                         "frames": {"from": 0, "to": 60},
                         "bbox": {"x": 100, "y": 100,
                                  "w": 1500, "h": 800}},
                        {"kind": "text", "id": "T1_02:text",
                         "plate": True,
                         "frames": {"from": 0, "to": 60},
                         "bbox": {"x": 700, "y": 400,
                                  "w": 200, "h": 50}}]}]}
            (packet / "cr-manifest.json").write_text(
                json.dumps(cr_manifest))
            (packet / "cr-shotlist.json").write_text(
                json.dumps({"shots": [
                    {"shot_id": "T1_01",
                     "template": "DocPage",
                     "duration_s": 2.0, "props": {}},
                    {"shot_id": "T1_02",
                     "template": "PhotoCard",
                     "duration_s": 2.0, "props": {}}]}))
            run_record = {"gate_outcomes": [
                {"gate": "final_gates",
                 "check_id": "final_gates:final",
                 "outcome": "PASS", "file_sha256": film_sha,
                 "spec_sha256": "s" * 64},
                {"gate": "check_render",
                 "check_id": "A:T1_01:doc_zoom_centre",
                 "outcome": "FAIL",
                 "detail": "doc_zoom_centre T1_01: push-in "
                           "centre off the document centre"},
                {"gate": "check_render",
                 "check_id": "A:T1_02:plate_hug",
                 "outcome": "FAIL",
                 "detail": "plate padding T1_02: plate "
                           "does not hug its text"}],
                "phases": []}
            if record_mutate:
                record_mutate(run_record)
            rr_path = packet / "run-record.json"
            rc._write_run_record(rr_path, run_record)
            register = {"comment": "fixture", "version": 1,
                        "exceptions": []}
            reg_path = root / "docs" / "exceptions-register.json"
            reg_path.write_text(json.dumps(
                register, separators=(",", ":"),
                sort_keys=True))
            sr_path = root / "docs" / "STAGE_RULES.md"
            sr_path.write_text(
                "## Exceptions register\n\n"
                "| ID | Rule | Path | Reason | Owner | Expires |\n"
                "|----|------|------|--------|-------|---------|\n")
            # Date-bomb repair (2026-12-06): the release's
            # dates derive from the run date — the checker
            # refuses a release whose expiry precedes
            # date.today() and caps expiry at recorded_on
            # + 90 days, so the fixed 2026-12-03 /
            # 2027-03-03 pair this fixture once carried
            # became a fuse with a 2027-03-04 deadline.
            # Recorded today, expiring at the cap, the
            # modelled live release is live on any run
            # date. (The expired-release control below
            # mutates the built dict to 2000-01-01 and is
            # unaffected.)
            recorded = datetime.date.today()
            live_expiry = (recorded + datetime.timedelta(
                days=90)).isoformat()
            release = {
                "gate": "check_render",
                "check_id": "A:T1_01:doc_zoom_centre",
                "checker": {"tool": "check_render.py",
                            "sha256": checker_sha},
                "checker_run": {
                    "shotlist": "cr-shotlist.json",
                    "manifest": "cr-manifest.json"},
                "film_sha256": film_sha,
                "shot_id": "T1_01",
                "evidence": [{"artifact": "T1_01-frame.png",
                              "sha256": ev_sha}],
                "root_cause": "the oracle borrowed the "
                              "next shot's first frame",
                "regression_case": {
                    "artifact": reg_artifact,
                    "sha256": reg_sha},
                "seated_voices": list(roster_seats),
                "sign_off": {"owner": "ACCEPT",
                             "voices": {s: "ACCEPT"
                                        for s in roster_seats}},
                "recorded_on": recorded.isoformat(),
                "expires": live_expiry}
            adj_doc = {"episode": "E99",
                       "releases": [release]}
            if adj_mutate:
                adj_mutate(adj_doc)
            adj_path = root / "adjudication.json"
            adj_path.write_text(json.dumps(adj_doc))
            return root, packet, rr_path, adj_path, reg_path, \
                sr_path

        def run_adj_tool(rr_path, adj_path, packet, reg_path,
                         sr_path):
            return sh([PY, "-B",
                       str(TOOLS / "adjudicate_run_record.py"),
                       "--run-record", str(rr_path),
                       "--adjudication", str(adj_path),
                       "--packet", str(packet),
                       "--episode-record",
                       str(packet / "episode-state.json"),
                       "--register", str(reg_path),
                       "--stage-rules", str(sr_path),
                       "--ticket-dir",
                       str(rr_path.parent.parent.parent
                           / "checker-defects")],
                      env=adj_env)

        # Happy path: the release lands inside the signed
        # record; the other FAIL (Y) is untouched; the
        # register row and the checker-defect ticket land.
        (root, packet, rr_path, adj_path, reg_path,
         sr_path) = make_adj_case("happy")
        r = run_adj_tool(rr_path, adj_path, packet, reg_path,
                         sr_path)
        doc = json.loads(rr_path.read_text())
        by_id = {(e["gate"], e["check_id"]): e
                 for e in doc["gate_outcomes"]}
        rel_entry = by_id[("check_render",
                           "A:T1_01:doc_zoom_centre")]
        other = by_id[("check_render", "A:T1_02:plate_hug")]
        reg_doc = json.loads(reg_path.read_text())
        ticket_path = (root / "docs" / "ledger"
                       / "checker-defects" / "E99-CD1.json")
        expect("adjudication lands: outcome released_by_"
               "ruling, original FAIL preserved, Y untouched",
               r.returncode == 0
               and rel_entry["outcome"] == "released_by_ruling"
               and rel_entry["original_outcome"] == "FAIL"
               and rel_entry["release"]["register_id"]
               == "E99-ADJ1"
               and other["outcome"] == "FAIL",
               f"rc={r.returncode} err={r.stderr[-300:]}")
        expect("the re-signed record still verifies",
               seal_key.verify_record(doc)[0])
        expect("register row + STAGE_RULES row + ticket "
               "landed (controlled metric)",
               len(reg_doc["exceptions"]) == 1
               and reg_doc["exceptions"][0]["id"] == "E99-ADJ1"
               and reg_doc["exceptions"][0]["rule"]
               == "check_render:A:T1_01:doc_zoom_centre"
               and "E99-ADJ1" in sr_path.read_text()
               and ticket_path.is_file()
               and rel_entry["release"]
               ["checker_defect_ticket"]["id"] == "E99-CD1")

        def adj_refused(name, adj_mutate=None,
                        record_mutate=None):
            case = make_adj_case(name, adj_mutate,
                                 record_mutate)
            r = run_adj_tool(case[2], case[3], case[1],
                             case[4], case[5])
            return r.returncode != 0

        expect("film hash mismatch is rejected",
               adj_refused("badfilm", lambda a: a["releases"][0]
                           .update(film_sha256="0" * 64)))
        expect("an expired release is rejected",
               adj_refused("expired", lambda a: a["releases"][0]
                           .update(expires="2000-01-01")))
        expect("an incomplete sign-off is rejected",
               adj_refused("signoff", lambda a: a["releases"][0]
                           ["sign_off"].update(
                               voices={"Xingchi": "ACCEPT"})))
        expect("a stale checker version is rejected",
               adj_refused("checker", lambda a: a["releases"][0]
                           ["checker"].update(
                               sha256="0" * 64)))
        expect("the final_gates hash gate can never be "
               "released",
               adj_refused("hashgate", lambda a: a.update(
                   releases=[{**a["releases"][0],
                              "gate": "final_gates",
                              "check_id": "final_gates:final"}])))

        # ---- hardening (2026-12-03 red-team constructions)
        expect("hardening: a join_proof packet-identity "
               "FAIL can never be released (fix 1)",
               adj_refused("joinproof", lambda a: a.update(
                   releases=[{**a["releases"][0],
                              "gate": "join_proof",
                              "check_id": "SegA:packet-identity",
                              "shot_id": "SegA"}])))
        expect("hardening: a shot that is not the check's "
               "own shot is refused (fix 2)",
               adj_refused("badshot", lambda a: a["releases"][0]
                           .update(shot_id="T1_99")))
        expect("hardening: a different checker tool is "
               "refused (fix 3)",
               adj_refused("badtool", lambda a: a["releases"][0]
                           .update(checker={
                               "tool": "seal_key.py",
                               "sha256": rc.sha256_file(
                                   TOOLS / "seal_key.py")})))
        expect("hardening: the film itself as evidence is "
               "refused (fix 4)",
               adj_refused("filmev", lambda a: a["releases"][0]
                           .update(evidence=[{
                               "artifact": "full.mp4",
                               "sha256": film_sha}])))
        expect("hardening: a self-declared one-voice "
               "roster is refused (fix 5)",
               adj_refused("roster", lambda a: a["releases"][0]
                           .update(
                               seated_voices=["A"],
                               sign_off={
                                   "owner": "ACCEPT",
                                   "voices": {"A": "ACCEPT"}})))
        expect("hardening: a 2099 expiry is refused "
               "(fix 6)",
               adj_refused("longexp", lambda a: a["releases"][0]
                           .update(expires="2099-12-31")))
        # Construction 4a: a ticket dir outside the
        # canonical scanned tree refuses at apply (fix 7).
        (root, packet, rr_path, adj_path, reg_path,
         sr_path) = make_adj_case("outsideticket")
        r = sh([PY, "-B",
                str(TOOLS / "adjudicate_run_record.py"),
                "--run-record", str(rr_path),
                "--adjudication", str(adj_path),
                "--packet", str(packet),
                "--episode-record",
                str(packet / "episode-state.json"),
                "--register", str(reg_path),
                "--stage-rules", str(sr_path),
                "--ticket-dir", str(adj_dir / "outside")],
               env=adj_env)
        expect("hardening: --ticket-dir outside the "
               "canonical checker-defects tree is refused "
               "(fix 7)", r.returncode != 0,
               f"rc={r.returncode}")

        # Fix 11 (forward 3, construction 4-2): applying
        # this episode's release with ANOTHER episode's
        # episode-state.json is refused — the ticket can
        # no longer be made to read as the other
        # episode's own.
        (root, packet, rr_path, adj_path, reg_path,
         sr_path) = make_adj_case("mislabelled")
        other_packet = (root / "docs" / "ledger" / "task"
                        / "e98-other")
        other_packet.mkdir(parents=True)
        (other_packet / "episode-state.json").write_text(
            json.dumps({"episode": "e98-other"}))
        r = sh([PY, "-B",
                str(TOOLS / "adjudicate_run_record.py"),
                "--run-record", str(rr_path),
                "--adjudication", str(adj_path),
                "--packet", str(packet),
                "--episode-record",
                str(other_packet / "episode-state.json"),
                "--register", str(reg_path),
                "--stage-rules", str(sr_path),
                "--ticket-dir",
                str(root / "docs" / "ledger"
                    / "checker-defects")],
               env=adj_env)
        expect("hardening: another episode's "
               "--episode-record is refused (fix 11)",
               r.returncode != 0, f"rc={r.returncode}")

        # Fix 13: checker_run inputs that do NOT
        # reproduce the FAIL (the same shot, honestly
        # centred) refuse the release — a fabricated FAIL
        # entry cannot be applied.
        (root, packet, rr_path, adj_path, reg_path,
         sr_path) = make_adj_case("norepro")
        clean_manifest = json.loads(
            (packet / "cr-manifest.json").read_text())
        clean_manifest["shots"][0]["elements"][0][
            "zoom"]["cx"] = 960
        (packet / "cr-manifest.json").write_text(
            json.dumps(clean_manifest))
        r = run_adj_tool(rr_path, adj_path, packet, reg_path,
                         sr_path)
        expect("hardening: a FAIL the canonical checker "
               "does not reproduce is refused (fix 13)",
               r.returncode != 0, f"rc={r.returncode}")

        (root, packet, rr_path, adj_path, reg_path,
         sr_path) = make_adj_case("tampered")
        raw = json.loads(rr_path.read_text())
        raw["gate_outcomes"][1]["detail"] = "rewritten"
        rr_path.write_text(json.dumps(raw))
        r = run_adj_tool(rr_path, adj_path, packet, reg_path,
                         sr_path)
        expect("a tampered (unsigned-content) run record "
               "is refused", r.returncode != 0)

        # A non-controlled metric releases WITHOUT a ticket.
        def make_noncontrolled(a):
            a["releases"][0].update(
                check_id="A:T1_02:plate_hug",
                shot_id="T1_02",
                evidence=[{
                    "artifact": "T1_02-frame.png",
                    "sha256": hashlib.sha256(
                        b"evidence-frame-bytes-t102"
                    ).hexdigest()}])

        (root, packet, rr_path, adj_path, reg_path,
         sr_path) = make_adj_case("noncontrolled",
                                  make_noncontrolled)
        r = run_adj_tool(rr_path, adj_path, packet, reg_path,
                         sr_path)
        doc = json.loads(rr_path.read_text())
        rel_entry = [e for e in doc["gate_outcomes"]
                     if e["check_id"] == "A:T1_02:plate_hug"][0]
        expect("a non-controlled release lands with no "
               "checker-defect ticket",
               r.returncode == 0
               and rel_entry["release"]
               ["checker_defect_ticket"] is None
               and not (root / "docs" / "ledger"
                        / "checker-defects").exists(),
               f"rc={r.returncode} err={r.stderr[-300:]}")
        del os.environ["TAL_SEAL_HMAC_KEY_FILE"]

    print(f"\n{len(fails)} failure(s)")
    for f in fails:
        print(" -", f)
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
