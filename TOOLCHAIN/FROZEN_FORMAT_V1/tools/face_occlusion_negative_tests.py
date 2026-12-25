#!/usr/bin/env python3
"""face_occlusion_negative_tests.py — standing planted-defect
suite for E21 correction round 2 (owner 2026-12-15):

  * a plate planted over the MOUTH blocks (landmark-mouth)
    — before this round only eyes were judged and the
    Nixon quote attribution plate covered 88% of the mouth
    width under an advisory marking;
  * a plate planted over an EYE blocks (landmark-eye);
  * a portrait/quote/name shot with NO registered face
    blocks (no-face-registered, fail closed);
  * face occlusion is BLOCKING from Episode 21 in the lean
    contract (not in ADVISORY_LAYERS; an E21 record's
    face_overlap advisory marking excuses nothing, a
    sealed pre-E21 record keeps its excuse);
  * the canonical finding count: a marking whose `count`
    disagrees with its findings is void (95-vs-98 class);
  * landmark-mouth emission: enumerated faces carry named
    landmarks including both mouth corners.

The modern-asset-on-historical-beat plant lives in
scripts/test_planted_defects.py (image enforcement, from
Episode 21). When cv2 is unavailable this suite exits 1
with an ENVIRONMENT GAP message: a suite that cannot run
must not report PASS.
"""
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

try:
    import face_overlap as fo
    import lean_contract as lc
except Exception as exc:  # noqa: BLE001
    print(f"ENVIRONMENT GAP: imports failed: {exc}")
    raise SystemExit(1)

FIX = HERE / "fixtures_fix3"
FAILURES = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def spec_for(asset, occluders, require_face=False):
    from PIL import Image
    with Image.open(asset) as im:
        iw, ih = im.size
    chain = fo.photo_chain(iw, ih, {"x": 0.5, "y": 0.5},
                           None, 1920, 1080)
    return {"shot_id": "E21_99", "frames": 30,
            "duration_s": 1.0, "fps": 30,
            "env": {"width": 1920, "height": 1080},
            "carriers": [{"asset": str(asset),
                          "chain": chain, "kind": "photo",
                          "bbox": {"x": 0, "y": 0, "w": 1920,
                                   "h": 1080},
                          "frames": {"from": 0, "to": 29}}],
            "occluders": occluders,
            "require_face": require_face}, chain


def plate(cx, cy, w=700, h=90):
    return {"id": "planted-plate",
            "bbox": [cx - w / 2, cy - h / 2, w, h],
            "frames": {"from": 0, "to": 29},
            "space": "frame", "chain": None}


def main():
    asset = FIX / "nixon-address-close.jpg"
    try:
        enum = fo.enumerate_backing(str(asset))
    except fo.FaceCheckUnavailable as exc:
        print(f"ENVIRONMENT GAP: detector unavailable: {exc}")
        return 1
    faces = enum["faces"]
    check("fixture enumerates a face", bool(faces))
    if not faces:
        return 1
    face = max(faces, key=lambda f: f["w"] * f["h"])
    lm = fo.landmark_points(face)
    check("landmark emission carries mouth corners",
          lm is not None and "right_mouth" in lm
          and "left_mouth" in lm
          and face.get("mouth_path") in ("landmarks", "band"),
          str(lm))
    _, chain = spec_for(asset, [])
    at = chain.at(0, 30, 1.0, 30)
    eye = fo._map_point(at, face["landmarks"][0])
    mouth = fo._map_point(
        at, ((face["landmarks"][3][0]
              + face["landmarks"][4][0]) / 2,
             (face["landmarks"][3][1]
              + face["landmarks"][4][1]) / 2))

    spec, _ = spec_for(asset, [plate(*mouth)])
    out = fo.check_shot(spec)
    rules = [v["rule"] for v in out["violations"]]
    check("planted plate over mouth BLOCKS (landmark-mouth)",
          out["state"] == "FAIL"
          and "landmark-mouth" in rules, str(rules))
    cov = [v.get("mouth_coverage") for v in out["violations"]
           if v["rule"] == "landmark-mouth"]
    check("mouth coverage fraction recorded",
          any(c is not None and c > 0.5 for c in cov),
          str(cov))

    spec, _ = spec_for(asset, [plate(*eye)])
    out = fo.check_shot(spec)
    rules = [v["rule"] for v in out["violations"]]
    check("planted plate over eye BLOCKS (landmark-eye)",
          out["state"] == "FAIL"
          and "landmark-eye" in rules, str(rules))

    # 2026-12-15 plants (face plates 2/4): every painted
    # non-carrier element occludes, whatever its kind/plate
    # flag, through the real consumer run_face_layer. The
    # old kind whitelist passed text plate=false,
    # diagram-node, icon, chart and compare-bar over a mouth.
    import still_preflight as _sp
    def _face_layer(el):
        shotlist = {"shots": [{
            "shot_id": "E21_99", "template": "QuoteCard",
            "asset": {"file": asset.name}, "asset_id": "a1",
            "duration_s": 1.0}]}
        manifest = {"shots": [{"shot_id": "E21_99",
                               "elements": [
            {"id": "E21_99:photo", "kind": "photo",
             "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
             "frames": {"from": 0, "to": 29},
             "focal": {"x": 0.5, "y": 0.5}}, el]}]}
        return _sp.run_face_layer(
            shotlist, manifest, str(FIX), {}, {},
            {"width": 1920, "height": 1080}, 30, episode=21,
            pool_doc={"assets": {"a1": {"face": True}}})
    for _kind, _plate in [("plate", True), ("text", True),
                          ("text", False), ("text", None),
                          ("diagram-node", True),
                          ("icon", False), ("chart", None),
                          ("compare-bar", False)]:
        _el = {"id": f"E21_99:{_kind}", "kind": _kind,
               "bbox": {"x": mouth[0] - 350,
                        "y": mouth[1] - 45,
                        "w": 700, "h": 90},
               "frames": {"from": 0, "to": 29}}
        if _plate is not None:
            _el["plate"] = _plate
        _out = _face_layer(_el)
        check(f"planted {_kind} plate={_plate} over mouth "
              f"BLOCKS via run_face_layer",
              _out["status"] == "FAIL"
              and any(v["rule"] == "landmark-mouth"
                      for v in _out["violations"]),
              f"{_out['status']} {_out['violations']}")

    # No-face portrait: a blank backing, require_face on.
    with tempfile.TemporaryDirectory() as td:
        from PIL import Image
        blank = Path(td) / "blank.jpg"
        Image.new("RGB", (800, 600), (40, 40, 40)).save(blank)
        spec, _ = spec_for(blank, [plate(960, 800)],
                           require_face=True)
        out = fo.check_shot(spec)
        rules = [v["rule"] for v in out["violations"]]
        check("no-face portrait BLOCKS (no-face-registered)",
              out["state"] == "FAIL"
              and "no-face-registered" in rules, str(rules))
        spec, _ = spec_for(blank, [], require_face=False)
        out = fo.check_shot(spec)
        check("no-face non-portrait stays NO_FACES",
              out["state"] == "NO_FACES", out["state"])

    # Lean contract era behaviour.
    # Six-gate (2026-12-19): zoom_framing is core
    # design-framing evidence too; no advisory layer
    # remains (sealed pre-E21 records keep their excuse
    # via LEGACY_ADVISORY_LAYERS / excused_layers).
    check("face_overlap/zoom_framing not in ADVISORY_LAYERS",
          "face_overlap" not in lc.ADVISORY_LAYERS
          and "zoom_framing" not in lc.ADVISORY_LAYERS)
    check("occlusion blocking from episode 2 (era skip removed 2026-12-25)",
          lc.FACE_OCCLUSION_BLOCKING_FROM_EPISODE == 2
          and fo.FACE_OCCLUSION_BLOCKING_FROM_EPISODE == 2)

    def record(episode, count=None):
        marking = {"findings": ["E21_10: rule landmark-mouth "
                                "at frame 0 — planted"]}
        if count is not None:
            marking["count"] = count
        return {
            "episode": episode,
            "record_shape": lc.RECORD_SHAPE_STRUCTURED,
            "layers": {"face_overlap": "FAIL"},
            "face_check": {
                "status": "FAIL",
                "violations": [{
                    "shot_id": "E21_10",
                    "rule": "landmark-mouth", "frame": 0,
                    "detail": "planted"}],
                "shots": []},
            "advisory": {
                "contract": lc.LEAN_RELEASE_CONTRACT,
                "layers": {"face_overlap": marking}}}

    check("E2+ face advisory marking excuses NOTHING",
          "face_overlap" not in lc.excused_layers(record(2))
          and "face_overlap" not in lc.excused_layers(record(21)))
    check("sealed E1 face marking still excuses",
          "face_overlap" in lc.excused_layers(record(1, 1)))
    check("canonical count mismatch voids the marking",
          lc.advisory_marking(record(1, 98),
                              "face_overlap") is None)
    check("canonical count match validates",
          lc.advisory_marking(record(1, 1),
                              "face_overlap") is not None)

    print()
    if FAILURES:
        print(f"FACE OCCLUSION TESTS: FAIL ({len(FAILURES)})")
        return 1
    print("FACE OCCLUSION TESTS: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
