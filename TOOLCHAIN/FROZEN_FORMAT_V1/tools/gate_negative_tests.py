#!/usr/bin/env python3
"""FROZEN FORMAT v1 — negative tests for the final-file gate tools.

Audit 2026-11-22, finding 9: a detector must never certify absence
without inspecting. final_gates.py used to PASS when a measurement
subprocess failed or its output was missing (LUFS/TP stayed None and
no failure was appended), and golden_diff.py used to PASS on two
empty directories. These tests pin the fail-closed behaviour:

  * final_gates on a missing file      -> exit 1, FINAL GATES FAIL
  * final_gates with a wrong plan      -> exit 1, FINAL GATES FAIL
  * golden_diff on two empty dirs      -> exit 1, GOLDEN DIFF: FAIL
  * golden_diff on a missing dir       -> exit 1, GOLDEN DIFF: FAIL
  * golden_diff on identical PNGs      -> exit 0, GOLDEN DIFF: PASS

Root-fix build (2026-11-23) — check_render's new gates.
Six-gate (2026-12-19): section A plate gates are not
core sections (B/C/F/G/H/J decide exit) — they report
CHECK ADVISORY FAIL, exit 0, never blocking; the
named detection is pinned here:
  * plate-lead: a manifest whose statement plate starts at frame
    0 while its words land at 3.0 s -> advisory, plate-lead named;
    the corrected manifest (plate at the onset) -> exit 0
  * black-screen recalibration: a dark QuoteCard frame whose
    elements all pass their section B probes -> exit 0 (designed
    frame); the same shot rendered pure black -> exit 1,
    black-screen gate named
  * centre-content chart recalibration: a LineChart whose plate
    carries content at the chart's complete state -> exit 0; the
    same shot rendered pure black -> exit 1, chart plate named

Early-detection layer (2026-11-23) — check_render section A:
  * plate vs foreign text: the E7 court-DocPage geometry (caption
    plate over the credit's glyphs) -> advisory, plate-covers named;
    an isolated variant whose TEXT boxes never overlap (only the
    plate covers the credit) -> advisory, plate-covers named, and
    the text-vs-text check stays silent; the corrected E7
    geometry -> exit 0
  * plate-content gap, id-paired: a NumberCard whose value texts
    sit outside the plate's box (containment pairing blind) with
    the plate 6 s ahead of the count -> advisory, id-paired
    plate-lead named; a plate with no content at all -> advisory,
    no-identifiable-content named; the corrected E7 timings
    (plate 4 frames ahead of the count) -> exit 0

Usage: python3 tools/gate_negative_tests.py   (exit 0 = all pass)
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(args):
    return subprocess.run([sys.executable, *args], capture_output=True,
                          text=True)


def main() -> int:
    failures = []

    def expect(name, cond, detail=""):
        print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            failures.append(name)

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        # final_gates: missing input file must FAIL, never PASS or crash-pass.
        r = run([str(HERE / "final_gates.py"), str(td / "nope.mp4"),
                 "--plan-frames", "100"])
        expect("final_gates missing file fails closed",
               r.returncode == 1 and "FINAL GATES FAIL" in r.stdout,
               r.stdout[-200:] + r.stderr[-200:])

        # final_gates: a real file with a wrong frame plan must FAIL.
        tiny = td / "tiny.mp4"
        mk = subprocess.run(
            ["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
             "testsrc=duration=0.34:size=64x64:rate=30",
             "-f", "lavfi", "-i", "sine=frequency=440:duration=0.34",
             "-shortest", "-pix_fmt", "yuv420p", str(tiny)],
            capture_output=True, text=True)
        if mk.returncode != 0:
            expect("fixture encode", False, mk.stderr[-200:])
        else:
            r = run([str(HERE / "final_gates.py"), str(tiny),
                     "--plan-frames", "9999"])
            expect("final_gates wrong plan fails",
                   r.returncode == 1 and "FINAL GATES FAIL" in r.stdout,
                   r.stdout[-200:])

        # golden_diff: two empty dirs must FAIL (nothing was compared).
        (td / "a").mkdir(); (td / "b").mkdir()
        r = run([str(HERE / "golden_diff.py"), str(td / "a"), str(td / "b")])
        expect("golden_diff empty dirs fail closed",
               r.returncode == 1 and "GOLDEN DIFF: FAIL" in r.stdout,
               r.stdout[-200:])

        # golden_diff: a missing dir must FAIL.
        r = run([str(HERE / "golden_diff.py"), str(td / "a"),
                 str(td / "missing")])
        expect("golden_diff missing dir fails closed",
               r.returncode == 1 and "GOLDEN DIFF: FAIL" in r.stdout,
               r.stdout[-200:])

        # golden_diff: identical real PNGs still PASS (the gate did
        # not become a blanket failure).
        from PIL import Image
        img = Image.new("RGB", (8, 8), (10, 20, 30))
        img.save(td / "a" / "x.png"); img.save(td / "b" / "x.png")
        r = run([str(HERE / "golden_diff.py"), str(td / "a"), str(td / "b")])
        expect("golden_diff identical PNGs pass",
               r.returncode == 0 and "GOLDEN DIFF: PASS" in r.stdout,
               r.stdout[-200:])

        # ---- check_render root-fix gates ------------------------------
        import json
        import random

        def run_check(shotlist, manifest, segments=None):
            ps, pm = td / "cr-shotlist.json", td / "cr-manifest.json"
            ps.write_text(json.dumps(shotlist))
            pm.write_text(json.dumps(manifest))
            args = [str(HERE / "check_render.py"), "--shotlist", str(ps),
                    "--manifest", str(pm)]
            if segments is not None:
                pg = td / "cr-segments.json"
                pg.write_text(json.dumps(segments))
                args += ["--segments", str(pg)]
            return run(args)

        env320 = {"width": 320, "height": 180, "fps": 30}

        # plate-lead: statement words land at 3.0 s (frame 90).
        ks_sl = {"shots": [{"shot_id": "G1", "template": "KineticStatement",
                            "duration_s": 6.0,
                            "props": {"statement": {
                                "text": "A LEGEND NEEDS A DATE",
                                "groups": [{"text": "A LEGEND", "at": 3.0},
                                           {"text": "NEEDS A DATE", "at": 4.0}],
                                "out": 5.8}}}]}

        def ks_manifest(plate_from):
            return {"env": env320, "shots": [{"shot_id": "G1", "elements": [
                {"id": "G1:statement-plate", "kind": "plate", "plate": True,
                 "bbox": {"x": 96, "y": 66, "w": 128, "h": 38},
                 "frames": {"from": plate_from, "to": 174}},
                {"id": "G1:statement", "kind": "text", "role": "statement",
                 "plate": True, "text": "A LEGEND NEEDS A DATE", "fontSize": 20,
                 "bbox": {"x": 100, "y": 70, "w": 120, "h": 30},
                 "frames": {"from": 90, "to": 174}}]}]}

        r = run_check(ks_sl, ks_manifest(0))
        expect("check_render plate-lead reports advisory on an "
               "empty-plate manifest",
               r.returncode == 0
               and "CHECK ADVISORY FAIL" in r.stdout
               and "plate-lead" in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])
        r = run_check(ks_sl, ks_manifest(86))
        expect("check_render plate-lead passes the onset-derived manifest",
               r.returncode == 0, r.stdout[-300:] + r.stderr[-200:])

        # Synthetic videos: 90 frames at 320x180. A sparse bright
        # pattern (text-like strokes) inside a bbox from a given
        # frame on; or pure black.
        def make_video(name, pattern):
            fdir = td / name
            fdir.mkdir()
            rng = random.Random(7)
            for f in range(90):
                im = Image.new("L", (320, 180), 0)
                if pattern and f >= pattern["from"]:
                    px = im.load()
                    bx, by, bw, bh = pattern["bbox"]
                    n = int(bw * bh * pattern["density"])
                    for _ in range(n):
                        px[bx + rng.randrange(bw), by + rng.randrange(bh)] = pattern["value"]
                im.save(fdir / f"f{f:03d}.png")
            out = td / f"{name}.mp4"
            enc = subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-framerate", "30",
                 "-i", str(fdir / "f%03d.png"), "-c:v", "libx264",
                 "-pix_fmt", "yuv420p", str(out)],
                capture_output=True, text=True)
            if enc.returncode != 0:
                raise RuntimeError("fixture encode failed: " + enc.stderr)
            return str(out)

        # QuoteCard: quote lands at frame 6 (0.2 s) inside the
        # centre box; the full frame stays dark (a designed quiet
        # frame, the E1 bare-QuoteCard calibration shape).
        quote_sl = {"shots": [{"shot_id": "G2", "template": "QuoteCard",
                               "duration_s": 3.0, "props": {}}]}
        quote_man = {"env": env320, "shots": [{"shot_id": "G2", "elements": [
            {"id": "G2:quote-plate", "kind": "plate", "plate": True,
             "bbox": {"x": 96, "y": 66, "w": 128, "h": 38},
             "frames": {"from": 6, "to": 89}},
            {"id": "G2:quote", "kind": "text", "role": "quote", "plate": True,
             "text": "A QUOTED LINE", "fontKey": "garamond400",
             "fontSize": 15,
             "bbox": {"x": 100, "y": 70, "w": 120, "h": 30},
             "frames": {"from": 6, "to": 89}}]}]}
        good_v = make_video("qgood", {"from": 6, "bbox": (100, 70, 120, 30),
                                      "density": 0.16, "value": 110})
        seg = [{"video": good_v, "fps": 30,
                "shots": [{"shot_id": "G2", "start_frame": 0}]}]
        r = run_check(quote_sl, quote_man, seg)
        expect("check_render accepts a dark designed QuoteCard frame "
               "(elements probed present)",
               r.returncode == 0, r.stdout[-400:] + r.stderr[-200:])
        bad_v = make_video("qbad", None)
        seg = [{"video": bad_v, "fps": 30,
                "shots": [{"shot_id": "G2", "start_frame": 0}]}]
        r = run_check(quote_sl, quote_man, seg)
        expect("check_render black-screen gate fires on a pure-black QuoteCard",
               r.returncode == 1 and "black-screen gate" in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])

        # LineChart: content inside the chart plate by the chart's
        # complete state (chart frames 12..80; probe at 69).
        chart_sl = {"shots": [{"shot_id": "G3", "template": "LineChart",
                               "duration_s": 3.0, "props": {}}]}
        chart_man = {"env": env320, "shots": [{"shot_id": "G3", "elements": [
            {"id": "G3:chart-plate", "kind": "plate", "plate": True,
             "bbox": {"x": 40, "y": 30, "w": 240, "h": 120},
             "frames": {"from": 12, "to": 89}},
            {"id": "G3:chart", "kind": "chart", "plate": False,
             "bbox": {"x": 60, "y": 50, "w": 200, "h": 80},
             "frames": {"from": 12, "to": 80}},
            {"id": "G3:title", "kind": "text", "role": "title", "plate": False,
             "text": "A CHART TITLE", "fontKey": "playfair700",
             "fontSize": 20,
             "bbox": {"x": 60, "y": 34, "w": 160, "h": 14},
             "frames": {"from": 12, "to": 89}}]}]}
        good_v = make_video("cgood", {"from": 12, "bbox": (44, 34, 232, 112),
                                      "density": 0.08, "value": 140})
        seg = [{"video": good_v, "fps": 30,
                "shots": [{"shot_id": "G3", "start_frame": 0}]}]
        r = run_check(chart_sl, chart_man, seg)
        expect("check_render accepts a chart plate with content at completion",
               r.returncode == 0, r.stdout[-400:] + r.stderr[-200:])
        seg = [{"video": bad_v, "fps": 30,
                "shots": [{"shot_id": "G3", "start_frame": 0}]}]
        r = run_check(chart_sl, chart_man, seg)
        expect("check_render centre-content fires on an empty chart plate",
               r.returncode == 1 and "chart plate is near-black" in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])

        # ---- check_render early-detection gates (2026-11-23) ---------
        # Fixtures at the real 960x540 manifest scale, geometry and
        # numbers taken from the E7 type cases (court DocPage credit
        # vs caption plate; NumberCard empty plate).
        env960 = {"width": 960, "height": 540, "fps": 30}
        credit_rule = {"w": 1.5, "h": 16.97, "gap": 6, "padX": 9,
                       "padY": 4.5, "side": "left"}

        def docpage_manifest(credit_w, plate_bbox, caption_bbox):
            return {"env": env960, "shots": [{"shot_id": "G4", "elements": [
                {"id": "G4:credit", "kind": "credit", "plate": True,
                 "text": "U.S. Court of Appeals, Fourth Circuit",
                 "fontSize": 13, "rule": credit_rule,
                 # v2.11 Batch 15 (CE-B15-H6): raised from
                 # y 491.9 (bottom gap 22 px) to clear the
                 # shared bottom margin at this scale
                 # (28.1 px); the caption plates below still
                 # overlap the credit's row, so the
                 # plate-covers cases are unaffected.
                 "bbox": {"x": 32, "y": 482, "w": credit_w, "h": 26},  # 64px margin / 64px bottom at 1080, halved
                 "frames": {"from": 5, "to": 172}},
                {"id": "G4:doc", "kind": "doc", "plate": False,
                 "bbox": {"x": 313.1, "y": 32.4, "w": 333.8, "h": 432},
                 "frames": {"from": 0, "to": 175},
                 "zoom": {"cx": 480.0, "cy": 248.4, "z": 1.6,
                          "land_s": 2.0}},
                {"id": "G4:caption-plate", "kind": "plate", "plate": True,
                 "bbox": plate_bbox, "frames": {"from": 106, "to": 175}},
                {"id": "G4:caption", "kind": "text", "role": "caption",
                 "plate": True, "text": "THE INSURERS' SUIT",
                 "fontSize": 15, "bbox": caption_bbox,
                 "frames": {"from": 110, "to": 175}}]}]}

        docpage_sl = {"shots": [{"shot_id": "G4", "template": "DocPage",
                                 "duration_s": 5.9,
                                 "props": {"caption": {
                                     "text": "THE INSURERS' SUIT"}}}]}
        # Type case: the caption plate (x 278..628) sits on the
        # credit's glyphs (credit text runs to x 429.7).
        r = run_check(docpage_sl, docpage_manifest(
            398, {"x": 278, "y": 493.4, "w": 350, "h": 28.6},
            {"x": 286, "y": 497.9, "w": 334, "h": 19.6}))
        expect("check_render plate-covers reports advisory on the "
               "E7 court geometry",
               r.returncode == 0
               and "CHECK ADVISORY FAIL" in r.stdout
               and "plate covers foreign text" in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])
        # Isolated: the caption TEXT starts right of the credit's end
        # (no text-vs-text overlap); only the plate covers glyphs.
        r = run_check(docpage_sl, docpage_manifest(
            398, {"x": 428, "y": 493.4, "w": 210, "h": 28.6},
            {"x": 436, "y": 497.9, "w": 194, "h": 19.6}))
        expect("check_render plate-covers reports advisory when only "
               "the plate overlaps (text-vs-text silent)",
               r.returncode == 0
               and "CHECK ADVISORY FAIL" in r.stdout
               and "plate covers foreign text" in r.stdout
               and "while both visible" not in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])
        # Corrected E7 geometry: credit ends x 258.3, plate x 379.2.
        r = run_check(docpage_sl, docpage_manifest(
            226.6, {"x": 379.2, "y": 483.4, "w": 201.6, "h": 28.6},
            {"x": 387.2, "y": 487.9, "w": 185.6, "h": 19.6}))
        expect("check_render accepts the corrected E7 court geometry",
               r.returncode == 0, r.stdout[-300:] + r.stderr[-200:])

        def numbercard_manifest(plate_from, value_from, displaced=False,
                                orphan=False):
            els = [
                {"id": "G5:photo", "kind": "photo", "plate": False,
                 "bbox": {"x": 0, "y": 0, "w": 960, "h": 540},
                 "frames": {"from": 0, "to": 522},
                 "camera": {"scaleFrom": 1.2, "scaleTo": 1.04,
                            "txFrom": 1.2, "txTo": -1.2}},
                {"id": "G5:credit", "kind": "credit", "plate": True,
                 "text": "Harper's Weekly — Oct. 3, 1857", "fontSize": 13,
                 "rule": credit_rule,
                 # v2.11 Batch 15 (CE-B15-H6): raised from
                 # y 491.9 (bottom gap 22 px) to clear the
                 # shared bottom margin at this scale
                 # (28.1 px) — the corrected-timings control
                 # below must be section-A clean.
                 "bbox": {"x": 32, "y": 482, "w": 200.77, "h": 25.97},
                 "frames": {"from": 5, "to": 519}},
                {"id": "G5:value-plate", "kind": "plate", "plate": True,
                 "frosted": True,
                 "bbox": {"x": 206.71, "y": 180.61, "w": 546.58,
                          "h": 146.16},
                 "frames": {"from": plate_from, "to": 522}}]
            if not orphan:
                vy = 340 if displaced else 187.61
                ly = 460 if displaced else 297.59
                els += [
                    {"id": "G5:value", "kind": "text", "role": "value",
                     "plate": True, "text": "$1.2 MILLION", "fontSize": 75,
                     "bbox": {"x": 218.71, "y": vy, "w": 522.58,
                              "h": 99.98},
                     "frames": {"from": value_from, "to": 522}},
                    {"id": "G5:value-label", "kind": "text",
                     "role": "value-label", "plate": True,
                     "text": "REGISTERED TREASURE, SHIPPER BY SHIPPER",
                     "fontSize": 17,
                     "bbox": {"x": 271.54, "y": ly, "w": 416.92,
                              "h": 22.19},
                     "frames": {"from": value_from, "to": 522}}]
            return {"env": env960,
                    "shots": [{"shot_id": "G5", "elements": els}]}

        numbercard_sl = {"shots": [{"shot_id": "G5",
                                    "template": "NumberCard",
                                    "duration_s": 17.4, "props": {}}]}
        # Type case: plate at the shot's start, count ~6 s later
        # (the pre-fix E7_02 numbers).
        r = run_check(numbercard_sl, numbercard_manifest(10, 190))
        expect("check_render plate-lead reports advisory on the E7 "
               "NumberCard gap",
               r.returncode == 0
               and "CHECK ADVISORY FAIL" in r.stdout
               and "plate-lead" in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])
        # Same gap with the texts displaced outside the plate's box:
        # containment pairing is blind; the id pairing must fire.
        r = run_check(numbercard_sl,
                      numbercard_manifest(10, 190, displaced=True))
        expect("check_render id-paired plate-lead reports advisory "
               "when containment pairing is blind",
               r.returncode == 0
               and "CHECK ADVISORY FAIL" in r.stdout
               and "id-paired" in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])
        # A plate carrying nothing at all must report, not skip.
        r = run_check(numbercard_sl,
                      numbercard_manifest(10, 190, orphan=True))
        expect("check_render orphan plate reports advisory instead "
               "of skipping",
               r.returncode == 0
               and "CHECK ADVISORY FAIL" in r.stdout
               and "no identifiable content" in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])
        # Corrected E7 timings: plate 4 frames ahead of the count.
        r = run_check(numbercard_sl, numbercard_manifest(198, 202))
        expect("check_render accepts the corrected E7 NumberCard timings",
               r.returncode == 0, r.stdout[-300:] + r.stderr[-200:])

    print("GATE NEGATIVE TESTS: " + ("FAIL" if failures else "PASS"))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
