#!/usr/bin/env python3
"""FROZEN FORMAT — negative tests for the post-E8 fix build,
workstream F (validators & geometry; audit R6-F10 + R4-E,
shora synthesis decisions 5 and 8).

Must-report / must-pass pairs, one per fail condition.
Six-gate (2026-12-19): path-points and the face-box
mandate are subordinate — reported ADVISORY FAIL
(exit 0), never blocking; detection is pinned here.

  PATH-POINTS (R6-F10 validator half; the margin is the
  contract's — contracts.json MapShot.path_points_margin = 0.0):
    BAD  MapShot path point at x = 1.15   -> validator advisory
    GOOD MapShot path points in square,
         one on the corner (1.0, 0.0)     -> validator exit 0

  FOCAL-FACE PROXIMITY (R4-E half; near = the face box expanded
  by 0.25 of its own size on each side):
    BAD  focal parked far from the
         recorded face box                -> validator exit 1
    GOOD focal inside the recorded face   -> validator exit 0

  FACE-BOX MANDATE, SCOPED (synthesis decision 5) — a
  photo-subject pool entry (content_class 'photograph' whose
  identity audit read it as a portrait):
    BAD  neither face box nor face_none   -> validator advisory
    BAD  face_none present but UNVERIFIED
         (no identity_audit_ref binding)  -> validator advisory
    GOOD verified face_none (bound to the
         entry's identity audit, checker
         and date recorded)               -> validator exit 0
    GOOD a recorded face box              -> validator exit 0
    GOOD a non-portrait photograph (a
         street scene) with no face data  -> validator exit 0
         (out of the mandate's scope)

Usage: python3 tools/fixbuild_f_negative_tests.py
Exit 0 when every expectation holds.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
VALIDATOR = HERE / "validate_shotlist.py"

CUE_TEXT = "the bankers met at noon"
FACE = {"x0": 0.40, "y0": 0.10, "x1": 0.60, "y1": 0.45}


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
            assets / "map.jpg")
        (td / "cues.json").write_text(json.dumps({"spans": [{
            "id": "C1", "span_start": 0.0, "span_end": 6.0,
            "text": CUE_TEXT}]}))

        def validate(shot, entry):
            (td / "shotlist.json").write_text(
                json.dumps({"shots": [shot]}))
            (td / "pool.json").write_text(
                json.dumps({"synthetic": True,
                            "assets": {"A1": entry}}))
            # v2.11 (CE-2): narration matching the cue, so
            # the F-31 narration binding runs without
            # becoming the variable under test.
            (td / "narr.txt").write_text(CUE_TEXT + "\n")
            r = run([sys.executable, str(VALIDATOR),
                     "--shotlist", str(td / "shotlist.json"),
                     "--pool", str(td / "pool.json"),
                     "--cues", str(td / "cues.json"),
                     "--narration", str(td / "narr.txt"),
                     "--assets-dir", str(assets)])
            return r.returncode, r.stdout + r.stderr

        def base_entry(**kw):
            e = {"file": "portrait.jpg", "verdict": "PASS",
                 "audit_verdict": "PASS",
                 "license": "Public domain",
                 "narration_line": CUE_TEXT,
                 "credit": "Public domain",
                 "content_class": "photograph",
                 "identity_as_read": "Portrait of a banker, head "
                                     "and shoulders, facing left."}
            e.update(kw)
            return e

        def photo_shot(focal):
            return {"shot_id": "T1", "template": "PhotoFull",
                    "start": 0.0, "end": 6.0, "duration_s": 6.0,
                    "narration": {"cue_id": "C1"}, "asset_id": "A1",
                    "asset": {"file": "portrait.jpg"},
                    "credit": "Public domain",
                    "props": {"focal": focal,
                              "camera": {"scaleFrom": 1.04,
                                         "scaleTo": 1.10,
                                         "txFrom": -1.2,
                                         "txTo": 1.2}}}

        # ---------- path-points bounds ----------
        def map_shot(points):
            return {"shot_id": "T1", "template": "MapShot",
                    "start": 0.0, "end": 6.0, "duration_s": 6.0,
                    "narration": {"cue_id": "C1"}, "asset_id": "A1",
                    "asset": {"file": "map.jpg"},
                    "props": {"path": {"points": points,
                                       "reveal": [0, 1],
                                       "out": 6.0}}}

        map_entry = base_entry(file="map.jpg", content_class="map",
                               identity_as_read="Engraved map of "
                                                "the state.")
        rc, out = validate(map_shot([[0.2, 0.8], [1.15, 0.4]]),
                           map_entry)
        expect("BAD path point outside the unit square (margin "
               "0): validator reports advisory, naming the point",
               rc == 0 and "VALIDATOR ADVISORY FAIL" in out
               and "path point" in out, out[-300:])
        rc, out = validate(map_shot([[0.2, 0.8], [1.0, 0.0]]),
                           map_entry)
        expect("GOOD path points in the unit square (corner "
               "point on the edge): validator passes",
               rc == 0, out[-300:])

        # ---------- focal-face proximity ----------
        # The BAD focal sits far in x only: on a portrait cover
        # crop the vertical anchor keeps the face in frame, so
        # the older face-in-frame check passes and the proximity
        # check is the one that must fire.
        rc, out = validate(photo_shot({"x": 0.02, "y": 0.28}),
                           base_entry(face=FACE))
        expect("BAD focal far from the recorded face box: "
               "validator rejects, naming the face box",
               rc == 1 and "recorded face" in out, out[-300:])
        # focal y 0.12 (inside the face box, near its top):
        # the eye-framing check (E20_90) clips the forehead
        # at y 0.28 under this portrait cover crop.
        rc, out = validate(photo_shot({"x": 0.50, "y": 0.12}),
                           base_entry(face=FACE))
        expect("GOOD focal inside the recorded face box: "
               "validator passes", rc == 0, out[-300:])

        # ---------- face-box mandate, scoped ----------
        rc, out = validate(photo_shot({"x": 0.5, "y": 0.4}),
                           base_entry())
        expect("BAD photo-subject entry with neither face box "
               "nor face_none: validator reports advisory (mandate)",
               rc == 0 and "VALIDATOR ADVISORY FAIL" in out
               and "face-box" in out, out[-300:])

        rc, out = validate(photo_shot({"x": 0.5, "y": 0.4}),
                           base_entry(face_none={
                               "checked_by": "identity audit",
                               "checked_on": "2026-11-24"}))
        expect("BAD face_none without the identity-audit "
               "binding: validator reports it advisory as unverified",
               rc == 0 and "VALIDATOR ADVISORY FAIL" in out
               and "UNVERIFIED face_none" in out,
               out[-300:])

        rc, out = validate(photo_shot({"x": 0.5, "y": 0.4}),
                           base_entry(face_none={
                               "identity_audit_ref": "A1",
                               "checked_by": "identity audit "
                                             "(Gemini second read)",
                               "checked_on": "2026-11-24"}))
        expect("GOOD verified face_none bound to the identity "
               "audit: validator passes", rc == 0, out[-300:])

        rc, out = validate(photo_shot({"x": 0.50, "y": 0.12}),
                           base_entry(face=FACE))
        expect("GOOD photo-subject entry with a face box: "
               "validator passes (mandate satisfied)",
               rc == 0, out[-300:])

        rc, out = validate(photo_shot({"x": 0.5, "y": 0.4}),
                           base_entry(identity_as_read=
                                      "Engraving of a street with "
                                      "a church and market stalls."))
        expect("GOOD non-portrait photograph with no face "
               "data: validator passes (out of mandate scope)",
               rc == 0, out[-300:])

    print()
    if fails:
        print(f"FIXBUILD-F NEGATIVE TESTS: FAIL ({len(fails)})")
        for f in fails:
            print(" -", f)
        return 1
    print("FIXBUILD-F NEGATIVE TESTS: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
