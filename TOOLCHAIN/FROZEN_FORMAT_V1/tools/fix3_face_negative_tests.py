#!/usr/bin/env python3
"""fix3_face_negative_tests.py — the face gate's episode
fixtures (v2.10 item B shapes, rebuilt on the v2.11 Class B
basis).

The gate (tools/face_overlap.py, face_overlap/2.11): faces
are enumerated on the RAW backing asset and judged on
geometry derived from the transform chain, per frame —
never on the composited still. The fixtures are REAL
episode shapes: E9's sealed manifest geometry
(fixtures_fix3/e9_face_geometry.json, at 960x540 — doubled
here to the 1920x1080 frame) and the shots' real raw
backings, vendored beside the stills (public-domain federal
works).

E9_32 is the frame the Gemini QC pass caught — statement
plates across the lower half of Nixon's face; on the raw
basis it MUST fail. E9_01 (Nixon at the podium, plates
clear) MUST pass. E9_41 (statement over the presidential-
seal ENGRAVING and the printed portraits inside the seal
photo) must fail unadjudicated AND with depiction rows:
depiction exemption is matte/diagram only (tenth audit),
a photo backing is never excused by a depiction claim.

When cv2 is unavailable this suite exits 1 with an
ENVIRONMENT GAP message: a suite that cannot run must not
report PASS.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

try:
    import face_overlap as fo
except Exception as exc:  # noqa: BLE001
    print(f"ENVIRONMENT GAP: face_overlap not importable: "
          f"{exc}")
    raise SystemExit(1)

FIX = HERE / "fixtures_fix3"
GEO = json.loads((FIX / "e9_face_geometry.json").read_text())

FAILURES = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def env_ready():
    try:
        fo.detect_faces(FIX / "E9_01__final.jpg")
        return True
    except fo.FaceCheckUnavailable:
        return False


CAMERA = {"scaleFrom": 1.04, "scaleTo": 1.20,
          "txFrom": -1.2, "txTo": 1.2}


def shot_spec(sid, asset, focal, frames, duration_s, rows=None):
    """One shot on the raw basis: the vendored backing, the
    shot's real camera/focal, and the sealed manifest's
    occluders (960x540 geometry doubled to 1920x1080)."""
    from PIL import Image
    with Image.open(FIX / asset) as im:
        iw, ih = im.size
    chain = fo.photo_chain(iw, ih, focal, CAMERA, 1920, 1080)
    occluders = [{"id": f"{sid}:occ-{i}",
                  "bbox": [v * 2 for v in box],
                  "frames": {"from": 0, "to": frames - 1},
                  "space": "frame", "chain": None}
                 for i, box in enumerate(GEO[sid]["occluders"])]
    return {"shot_id": sid, "frames": frames,
            "duration_s": duration_s, "fps": 30,
            "env": {"width": 1920, "height": 1080},
            "carriers": [{"asset": str(FIX / asset),
                          "chain": chain, "kind": "photo",
                          "bbox": None, "frames": {}}],
            "occluders": occluders,
            "manual_faces": [],
            "adjudications": rows or [],
            "probe_stills": []}


def main():
    if not env_ready():
        print("ENVIRONMENT GAP: cv2/YuNet unavailable — the "
              "face suite cannot run here and must not "
              "report PASS. Install opencv-python-headless "
              "and re-run.")
        return 1

    # --- unit: union coverage geometry (the area rule's
    # exact-union primitive, unchanged from v2.10) ---
    face = {"x": 0.0, "y": 0.0, "w": 100.0, "h": 100.0}
    check("unit coverage none",
          fo.union_coverage(face, []) == 0.0)
    check("unit coverage half",
          abs(fo.union_coverage(face, [[0, 0, 100, 50]])
              - 0.5) < 1e-9)
    check("unit coverage union not double-counted",
          abs(fo.union_coverage(
              face, [[0, 0, 100, 60], [0, 40, 100, 60]])
              - 1.0) < 1e-9)
    check("unit coverage clipped to the face",
          abs(fo.union_coverage(face, [[50, 50, 400, 400]])
              - 0.25) < 1e-9)

    # --- unit: adjudication matching discipline ---
    rows = [{"shot_id": "S1", "kind": "depiction",
             "surface": "diagram",
             "face": [0, 0, 100, 100], "note": "coin"}]
    check("unit adjudication matches its shot + box "
          "(diagram surface)",
          fo.adjudication_for(rows, "S1", face,
                              backing="diagram") is not None)
    check("unit depiction on photo backing never excuses",
          fo.adjudication_for(rows, "S1", face,
                              backing="photo") is None)
    bare = [{"shot_id": "S1", "kind": "depiction",
             "face": [0, 0, 100, 100], "note": "coin"}]
    check("unit depiction without matte/diagram surface "
          "never excuses",
          fo.adjudication_for(bare, "S1", face,
                              backing="matte") is None)
    check("unit adjudication wrong shot does not match",
          fo.adjudication_for(rows, "S2", face) is None)
    photo_rows = [{"shot_id": "S1", "kind": "photo",
                   "face": [0, 0, 100, 100]}]
    check("unit adjudication kind=photo never adjudicates",
          fo.adjudication_for(photo_rows, "S1", face) is None)
    far = {"x": 500.0, "y": 500.0, "w": 100.0, "h": 100.0}
    check("unit adjudication distant box does not match",
          fo.adjudication_for(rows, "S1", far) is None)

    # --- unit: the classification bands (OQ-12 ruling) ---
    out = fo.classify_detections([
        {"x": 0, "y": 0, "w": 10, "h": 10, "score": 0.42},
        {"x": 100, "y": 0, "w": 10, "h": 10, "score": 0.62},
        {"x": 200, "y": 0, "w": 10, "h": 10, "score": 0.91}])
    check("unit review band recorded, not a face",
          len(out["review_band"]) == 1
          and len(out["faces"]) == 2)
    check("unit marginal face carries the REVIEW flag",
          any(f["score"] == 0.62 and f["review"]
              for f in out["faces"])
          and any(f["score"] == 0.91 and not f["review"]
                  for f in out["faces"]))

    # --- the E9_32 shot MUST fail (raw basis) ---
    out = fo.check_shot(shot_spec(
        "E9_32", "nixon-address-close.jpg",
        {"x": 0.5, "y": 0.33}, 375, 12.467))
    check("E9_32 face enumerated on the raw backing",
          len(out["faces"]) >= 1, f"faces={out['faces']}")
    check("E9_32 is a violation",
          len(out["violations"]) >= 1,
          f"out={out['violations']}")
    check("E9_32 violations name the rule that fired",
          all("rule" in v for v in out["violations"]))
    # ... and no adjudication row may excuse a photographic
    # face unless it declares a depiction (it would be a lie
    # here, and the record would show it).
    raw0 = out["faces"][0]["raw"]
    lie = [{"shot_id": "E9_32", "kind": "photo",
            "face": [raw0["x"], raw0["y"], raw0["w"],
                     raw0["h"]]}]
    out2 = fo.check_shot(shot_spec(
        "E9_32", "nixon-address-close.jpg",
        {"x": 0.5, "y": 0.33}, 375, 12.467, rows=lie))
    check("E9_32 kind=photo row does not excuse it",
          len(out2["violations"]) >= 1)

    # --- E9_01 MUST pass (face present, plates clear) ---
    out = fo.check_shot(shot_spec(
        "E9_01", "nixon-address-whpo.jpg",
        {"x": 0.5, "y": 0.21}, 267, 8.867))
    check("E9_01 face enumerated on the raw backing",
          len(out["faces"]) >= 1, f"faces={out['faces']}")
    check("E9_01 no violation", out["violations"] == [],
          f"violations={out['violations']}")

    # --- E9_41: the seal engraving — adjudication path ---
    out = fo.check_shot(shot_spec(
        "E9_41", "nixon-seal.jpg", {"x": 0.5, "y": 0.5},
        238, 7.933))
    check("E9_41 detector fires on the depictions",
          len(out["violations"]) >= 1,
          f"faces={len(out['faces'])} "
          f"violations={out['violations']}")
    adj = [{"shot_id": "E9_41", "kind": "depiction",
            "surface": "diagram",
            "face": [f["raw"]["x"], f["raw"]["y"],
                     f["raw"]["w"], f["raw"]["h"]],
            "note": "printed depiction inside the seal "
                    "photo (engraving / printed portrait), "
                    "not a photographic face"}
           for f in out["faces"]]
    out = fo.check_shot(shot_spec(
        "E9_41", "nixon-seal.jpg", {"x": 0.5, "y": 0.5},
        238, 7.933, rows=adj))
    # Tenth audit: depiction exemption only matte/diagram —
    # the seal shot is photo-backed, so even surface-typed
    # depiction rows no longer excuse it; reframe instead.
    check("E9_41 depiction rows do not excuse photo backing",
          len(out["violations"]) >= 1
          and not [a for a in out["adjudicated"]
                   if a.get("kind") == "depiction"],
          f"out={out['violations']}")

    # --- fail closed when the detector cannot run ---
    saved = fo.MODEL_PATH
    try:
        fo.MODEL_PATH = FIX / "no-such-model.onnx"
        fo._detectors.clear()
        try:
            fo.detect_faces(FIX / "E9_01__final.jpg")
            raised = False
        except fo.FaceCheckUnavailable:
            raised = True
    finally:
        fo.MODEL_PATH = saved
        fo._detectors.clear()
    check("missing model fails closed (unavailable, not a "
          "pass)", raised)

    print()
    if FAILURES:
        print(f"{len(FAILURES)} FAILING: {FAILURES}")
        return 1
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
