#!/usr/bin/env python3
"""FROZEN FORMAT — negative tests for tools/geometry_check.mjs
(stability build, 2026-11-24; shora #4 item 4).

Geometry before pixels: the resolved boxes are asserted from
the layout record, without rendering.

  GOOD the golden props               -> exit 0
  GOOD portrait focal the camera
       keeps in frame                 -> exit 0
  BAD  portrait focal the camera
       pushes OUT of frame            -> geometry exit 1 —
       while the VALIDATOR alone passes the same shot: the
       escape this layer exists to close (a declared focal is
       no proof the crop keeps it; the E7_29 class in its
       declared-focal form)

Post-E8 fix build (R6-F10 geometry half):
  GOOD MapShot path points inside
       the unit square                -> exit 0
  BAD  MapShot path point outside
       the unit square (x = 1.15)     -> geometry exit 1,
       naming the REAL bbox resolved from the points — the
       layout record carries the path element's bbox as the
       full frame, so the generic in-frame assertion alone
       passes this shot; the points are the evidence

Usage: python3 tools/geometry_negative_tests.py
Exit 0 when every expectation holds.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
GEOMETRY = HERE / "geometry_check.mjs"
VALIDATOR = HERE / "validate_shotlist.py"
GOLDENS = HERE.parent / "goldens" / "golden-props.json"


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def main() -> int:
    fails = []

    def expect(name, cond, detail=""):
        print(f"{'PASS' if cond else 'FAIL'}: {name}"
              + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            fails.append(f"{name}: {detail}")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        assets = td / "assets"
        assets.mkdir()
        Image.new("RGB", (1000, 1500), (90, 80, 70)).save(
            assets / "portrait.jpg")
        Image.new("RGB", (1600, 1000), (90, 80, 70)).save(
            assets / "wide.jpg")
        # Golden props reference E6 pool file names; give the
        # geometry check real files under those names.
        golden = json.loads(GOLDENS.read_text())
        for g in golden["shots"]:
            f = (g.get("asset") or {}).get("file")
            if f and not (assets / f).exists():
                Image.new("RGB", (1600, 1000), (90, 80, 70)).save(
                    assets / f)
        # v2.11 Batch 8 (CE-B8-1): the goldens file is
        # pinned and keeps its authored bands; the geometry
        # run consumes a converted COPY — each band (in
        # crop-view coordinates, per B-F3) is mapped back
        # to full-image fractions and sliced into three
        # line rects as the derived record layout consumes,
        # so the resolved band boxes are exactly the
        # golden ones. Provenance is the validator's axis,
        # not this layer's (the suite's own premise).
        for g in golden["shots"]:
            p = g.get("props") or {}
            band = p.pop("band", None)
            p.pop("bandWindow", None)
            if band is None:
                continue
            crop = p.get("crop")
            if crop:
                fx0 = crop["x0"] + band["x0"] * (
                    crop["x1"] - crop["x0"])
                fy0 = crop["y0"] + band["y0"] * (
                    crop["y1"] - crop["y0"])
                fx1 = crop["x0"] + band["x1"] * (
                    crop["x1"] - crop["x0"])
                fy1 = crop["y0"] + band["y1"] * (
                    crop["y1"] - crop["y0"])
            else:
                fx0, fy0 = band["x0"], band["y0"]
                fx1, fy1 = band["x1"], band["y1"]
            lines = [[fx0, fy0 + (fy1 - fy0) * i / 3,
                      fx1, fy0 + (fy1 - fy0) * (i + 1) / 3]
                     for i in range(3)]
            p["passage"] = {"lines": [0, 2]}
            p["band_derived"] = {
                "lines": lines, "rect": [fx0, fy0, fx1, fy1]}
        golden_path = td / "golden-converted.json"
        golden_path.write_text(json.dumps(golden))
        r = run(["node", str(GEOMETRY), str(golden_path),
                 "--assets-dir", str(assets)])
        expect("GOOD golden props pass the geometry check",
               r.returncode == 0, r.stdout[-300:] + r.stderr[-300:])

        cues = {"spans": [{"id": "C1", "span_start": 0.0,
                           "span_end": 6.0,
                           "text": "the bankers met at noon"}]}
        (td / "cues.json").write_text(json.dumps(cues))
        pool = {"synthetic": True, "assets": {"A1": {
            "file": "portrait.jpg", "verdict": "PASS",
            "license": "Public domain",
            "narration_line": "the bankers met at noon",
            "credit": "Public domain"}}}
        (td / "pool.json").write_text(json.dumps(pool))

        def shotlist(focal, camera):
            return {"shots": [{
                "shot_id": "T-FOCAL", "template": "PhotoFull",
                "start": 0.0, "end": 6.0, "duration_s": 6.0,
                "narration": {"cue_id": "C1"}, "asset_id": "A1",
                "asset": {"file": "portrait.jpg"},
                "credit": "Public domain",
                "props": {"focal": focal, "camera": camera}}]}

        def run_both(sl):
            p = td / "shotlist.json"
            p.write_text(json.dumps(sl))
            # v2.11 (CE-2): narration derived from the case's
            # own cue texts, so the F-31 narration binding
            # runs without becoming the variable under test.
            spans = json.loads(
                (td / "cues.json").read_text()).get("spans", [])
            narr = td / "narr.txt"
            narr.write_text("\n".join(
                s.get("text", "") for s in spans if s.get("text"))
                + "\n")
            rv = run([sys.executable, str(VALIDATOR),
                      "--shotlist", str(p), "--pool",
                      str(td / "pool.json"), "--cues",
                      str(td / "cues.json"), "--narration",
                      str(narr), "--assets-dir",
                      str(assets)])
            rg = run(["node", str(GEOMETRY), str(p),
                      "--assets-dir", str(assets)])
            return (rv.returncode, rv.stdout + rv.stderr), \
                   (rg.returncode, rg.stdout + rg.stderr)

        cam_push = {"scaleFrom": 1.4, "scaleTo": 1.4,
                    "txFrom": 0, "txTo": 0}
        (rcv, outv), (rcg, outg) = run_both(
            shotlist({"x": 0.5, "y": 0.02}, cam_push))
        expect("BAD focal pushed out of frame: the validator "
               "alone passes it (the escape)",
               rcv == 0, outv[-300:])
        expect("BAD focal pushed out of frame: the geometry "
               "check rejects it, naming the focal",
               rcg == 1 and "focal" in outg, outg[-300:])

        cam_calm = {"scaleFrom": 1.04, "scaleTo": 1.2,
                    "txFrom": -1.2, "txTo": 1.2}
        (rcv, outv), (rcg, outg) = run_both(
            shotlist({"x": 0.5, "y": 0.1}, cam_calm))
        expect("GOOD portrait focal kept in frame passes both "
               "layers", rcv == 0 and rcg == 0,
               outv[-200:] + outg[-200:])

        # ---- R6-F10 geometry half: the path's real bbox ----
        def map_shotlist(points):
            return {"shots": [{
                "shot_id": "T-PATH", "template": "MapShot",
                "start": 0.0, "end": 6.0, "duration_s": 6.0,
                "narration": {"cue_id": "C1"}, "asset_id": "A2",
                "asset": {"file": "wide.jpg"},
                "props": {"path": {"points": points,
                                   "reveal": [0, 1], "out": 6.0}}}]}

        p = td / "map-shotlist.json"
        p.write_text(json.dumps(map_shotlist(
            [[0.2, 0.8], [0.5, 0.5], [1.0, 0.0]])))
        rg = run(["node", str(GEOMETRY), str(p),
                  "--assets-dir", str(assets)])
        expect("GOOD MapShot path points in the unit square "
               "pass the geometry check (real bbox in frame)",
               rg.returncode == 0, rg.stdout[-300:] + rg.stderr[-300:])

        p.write_text(json.dumps(map_shotlist(
            [[0.2, 0.8], [1.15, 0.4]])))
        rg = run(["node", str(GEOMETRY), str(p),
                  "--assets-dir", str(assets)])
        outg = rg.stdout + rg.stderr
        expect("BAD MapShot path point outside the unit square: "
               "the geometry check rejects it, naming the real "
               "bbox resolved from the points",
               rg.returncode == 1 and "real bbox" in outg,
               outg[-300:])

    print()
    if fails:
        print(f"GEOMETRY NEGATIVE TESTS: FAIL ({len(fails)})")
        for f in fails:
            print(" -", f)
        return 1
    print("GEOMETRY NEGATIVE TESTS: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
