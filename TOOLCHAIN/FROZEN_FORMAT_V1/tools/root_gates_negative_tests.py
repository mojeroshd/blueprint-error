#!/usr/bin/env python3
"""FROZEN FORMAT — negative tests for the 2026-12-04 root-fix
gates: zoom framing (zoom_framing_check.py) and the EndCard
(endcard_check.py), wired into still_preflight as the
zoom_framing and endcard layers.

Planted-defect proofs (standing rule: every successful
attack becomes a standing test). The geometry fixtures are
the RECORDED E14 measurements (packet preflight record +
pool, episode/e14 @ 3ca59fb); the verdicts below are what
the owner ruled by eye, now required of the machine:

  GATE 1 (camera target + natural framing):
  E14_01 pre-fix (focal y 0.48 — the neck zoom the owner
    caught) -> FAIL, EYE_TARGET.
  E14_01 post-fix (focal y 0.185) -> prong (a) PASSES
    (dy ~ -0.05) but the end frame is still a face fill
    (end_h 1.11) -> FAIL, END_FACE_FILL. (The owner's
    2026-12-04 refinement supersedes the earlier
    expectation that this state passes outright.)
  E14_61 pre-cure -> FAIL, EYE_TARGET (+0.53) and
    END_FACE_FILL (0.94).
  E14_61 cured — THE GAMING CASE: the re-crop centred the
    face so a centre-zoom lands on the eyes: prong (a)
    PASSES (dy ~ +0.04) -> must still FAIL on prong (b):
    END_FACE_FILL (1.24) and ASSET_FACE_CROP (0.82).
  E14_21 (Carlisle, the natural framing: exact eye solve,
    head-and-shoulders end, asset holds the body) -> PASS.
  Synthetic frontal face -> the landmarks eye path is live
    (dy follows the landmark mean, not the band centre).

  GATE 2 (EndCard vs catalogue + queue):
  E13-era catalogue (published E1-E12, queue head 'Panic of
    1893'): E13's card 'THE PANIC OF 1893' -> PASS (it was
    the correct next promise when written).
  Pinned E14-era catalogue (E1-E13 published, head
    'THE BANK HOLIDAY'): E14's pre-fix card
    'THE PANIC OF 1907' -> FAIL on BOTH prongs
    (ALREADY_PUBLISHED, episode 3; NOT_NEXT_IN_QUEUE).
  'THE BANK HOLIDAY' -> PASS.
  'THE GOLD ORDER' (E13's recorded alias) -> FAIL
    ALREADY_PUBLISHED (episode 13).
  Missing catalogue -> CatalogueError (fail closed).

Usage: python3 tools/root_gates_negative_tests.py
Exit 0 when every expectation holds.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import endcard_check as ec  # noqa: E402
import face_overlap as fo  # noqa: E402
import zoom_framing_check as zf  # noqa: E402

CAM = {"scaleFrom": 1.04, "scaleTo": 1.20,
       "txFrom": -10, "txTo": -8}
FAILURES = []


def expect(name, cond, detail=""):
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          f"{' — ' + detail if detail else ''}")
    if not cond:
        FAILURES.append(name)


def assess(iw, ih, face, focal, dur=6.5):
    return zf.assess_shot(iw, ih, [face], focal, CAM,
                          1920, 1080, dur)


# --- Gate 1 -------------------------------------------------
CLEVELAND = {"x": 430.35, "y": 629.96, "w": 977.94,
             "h": 1137.45, "landmarks": None}
out = assess(2192, 3190, CLEVELAND, {"x": 0.42, "y": 0.48})
a = out["assessments"][0]
expect("E14_01 pre-fix FAILs EYE_TARGET",
       out["state"] == "FAIL" and "EYE_TARGET" in a["violations"]
       and a["dy"] > 0.4, f"dy={a['dy']:+.3f}")

out = assess(2192, 3190, CLEVELAND, {"x": 0.42, "y": 0.185})
a = out["assessments"][0]
expect("E14_01 post-fix: prong (a) passes, prong (b1) FAILs",
       "EYE_TARGET" not in a["violations"]
       and abs(a["dy"]) <= zf.TOL_DY
       and "END_FACE_FILL" in a["violations"]
       and out["state"] == "FAIL",
       f"dy={a['dy']:+.3f} end_h={a['end_h_frac']:.3f}")

MORGAN_RAW = {"x": 302.62, "y": 291.37, "w": 373.01,
              "h": 452.17, "landmarks": None}
out = assess(1022, 1536, MORGAN_RAW, {"x": 0.48, "y": 0.42})
a = out["assessments"][0]
expect("E14_61 pre-cure FAILs EYE_TARGET + END_FACE_FILL",
       out["state"] == "FAIL" and "EYE_TARGET" in a["violations"]
       and "END_FACE_FILL" in a["violations"] and a["dy"] > 0.45,
       f"dy={a['dy']:+.3f} end_h={a['end_h_frac']:.3f}")

MORGAN_CURED = {"x": 93.02, "y": 106.35, "w": 485.14,
                "h": 476.44, "landmarks": None}
out = assess(822, 590, MORGAN_CURED, {"x": 0.3515, "y": 0.4908})
a = out["assessments"][0]
expect("E14_61 cured (gaming) passes (a), FAILs prong (b)",
       "EYE_TARGET" not in a["violations"]
       and "END_FACE_FILL" in a["violations"]
       and "ASSET_FACE_CROP" in a["violations"]
       and out["state"] == "FAIL",
       f"dy={a['dy']:+.3f} end_h={a['end_h_frac']:.3f} "
       f"share={a['asset_share']:.3f}")

CARLISLE = {"x": 927.02, "y": 990.15, "w": 639.41,
            "h": 749.29, "landmarks": None}
out = assess(2560, 3294, CARLISLE, {"x": 0.47, "y": 0.2892})
a = out["assessments"][0]
expect("E14_21 natural framing PASSes",
       out["state"] == "PASS" and not a["violations"]
       and abs(a["dy"]) <= 0.01,
       f"dy={a['dy']:+.3f} end_h={a['end_h_frac']:.3f}")

SYNTH = {"x": 600, "y": 600, "w": 700, "h": 800,
         "landmarks": [(810, 842), (1045, 838), (920, 950),
                       (850, 1080), (990, 1080)]}
expect("synthetic face takes the landmarks eye path",
       fo.eye_path(SYNTH) == "landmarks")
out_lm = assess(2400, 3000, SYNTH, {"x": 0.5, "y": 0.10})
out_band = assess(2400, 3000, dict(SYNTH, landmarks=None),
                  {"x": 0.5, "y": 0.10})
dy_lm = out_lm["assessments"][0]["dy"]
dy_band = out_band["assessments"][0]["dy"]
expect("landmarks path is live (dy follows the landmark mean)",
       out_lm["state"] == "PASS" and abs(dy_lm) <= 0.01
       and abs((dy_band - dy_lm) + 0.055) <= 0.01,
       f"dy_landmarks={dy_lm:+.3f} dy_band={dy_band:+.3f}")

expect("banknote class: no vertical overflow -> out of scope",
       zf.vertical_overflow(2000, 1000, 1920, 1080) <= 0)
expect("identity camera does not engage the gate",
       not zf.camera_moves({"scaleFrom": 1.0, "scaleTo": 1.0,
                            "txFrom": 0, "txTo": 0})
       and zf.camera_moves(CAM))
tiny = {"x": 100, "y": 100, "w": 60, "h": 70, "landmarks": None}
out = assess(2400, 3000, tiny, {"x": 0.5, "y": 0.4})
expect("no dominant face -> NO_DOMINANT_FACE, never a verdict",
       out["state"] == "NO_DOMINANT_FACE")

# --- Gate 2 -------------------------------------------------
# Pinned E14-era catalogue fixture. This suite used to
# load the LIVE docs/series-catalogue.json as "now", so
# every publication/queue move (E15/E16 published, queue
# head GOLD REVALUATION) turned its E14-era expectations
# red from drift — 13 failures, none a gate defect. The
# published rows are the live catalogue's E1-E13 rows
# (aliases preserved, filtered by number so later
# publications cannot enter); the queue is the E14-era
# queue the expectations below name.
# Channel split (2026-12-24): the E14-era rows are the
# predecessor channel's (Time And Ledger), read from its
# frozen catalogue; the live catalogue is Blueprint Error's.
_LIVE = ec.load_catalogue(
    HERE.parents[2] / "docs" / "ledger" / "predecessor"
    / "series-catalogue.json")
CAT_NOW = {
    "published": [e for e in _LIVE["published"]
                  if e["n"] <= 13],
    "queue": [
        {"topic": "The Bank Holiday, 1933",
         "card_title": "THE BANK HOLIDAY"},
        {"topic": "Black Friday, 1869",
         "card_title": "THE BLACK FRIDAY"},
        {"topic": "Panic of 1837",
         "card_title": "THE PANIC OF 1837"}]}
CAT_E13_ERA = {
    "published": [e for e in CAT_NOW["published"] if e["n"] <= 12],
    "queue": [{"topic": "Panic of 1893",
               "card_title": "THE PANIC OF 1893"},
              {"topic": "The Bank Holiday, 1933",
               "card_title": "THE BANK HOLIDAY"}]}

out = ec.assess_card({"title": "THE PANIC OF 1893"}, CAT_E13_ERA)
expect("E13 card PASSes against its production-era catalogue",
       out["state"] == "PASS", f"{out}")

out = ec.assess_card({"title": "THE PANIC OF 1907"}, CAT_NOW)
expect("E14 pre-fix card FAILs BOTH prongs",
       out["state"] == "FAIL"
       and out["violations"] == ["ALREADY_PUBLISHED",
                                 "NOT_NEXT_IN_QUEUE"]
       and out["matched_published"] == 3
       and out["expected_title"] == "THE BANK HOLIDAY",
       f"{out['violations']}")

out = ec.assess_card({"title": "THE BANK HOLIDAY"}, CAT_NOW)
expect("E14 corrected card PASSes", out["state"] == "PASS")

out = ec.assess_card({"title": "THE GOLD ORDER"}, CAT_NOW)
expect("alias of a published episode FAILs prong (a)",
       out["state"] == "FAIL"
       and "ALREADY_PUBLISHED" in out["violations"]
       and out["matched_published"] == 13)

try:
    ec.load_catalogue(HERE / "no-such-catalogue.json")
    expect("missing catalogue fails closed", False)
except ec.CatalogueError:
    expect("missing catalogue fails closed", True)

titled, untitled = ec.find_endcards({"shots": [
    {"shot_id": "X1", "template": "EndCard",
     "props": {"card": {"title": "THE BANK HOLIDAY"}}},
    {"shot_id": "X2", "template": "EndCard", "props": {}},
    {"shot_id": "X3", "template": "PhotoShot", "props": {}}]})
expect("find_endcards separates titled from untitled",
       len(titled) == 1 and titled[0]["shot_id"] == "X1"
       and untitled == 1)

# ============================================================
# ADAPTER-LEVEL SECTION (gate repair round, 2026-12-04).
# The 16 proofs above exercise the pure assessors; four
# external red-team reports then broke both gates in the
# seams those proofs never traversed — the adapter on a
# real manifest, aggregation, input provenance, unread card
# text (post-mortem: docs/DECISIONS.md, gate repair round).
# Every case below is a red-team input, verbatim where the
# report gave one, run through run_zoom_layer /
# run_endcard_layer — the chain manifest -> adapter ->
# assessor -> aggregate -> record. Face enumeration is
# stubbed at the face layer's own seam (enumerate_backing)
# with E14's RECORDED face boxes; detection itself is the
# face layer's tested surface, not this gate's.
# ============================================================
import copy  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import tempfile  # noqa: E402
import atexit  # noqa: E402
import shutil  # noqa: E402


def _mkdtemp_cleaned():
    # Suites clean their own scratch on exit (2026-12-05): a bare
    # mkdtemp per call leaked a directory per run into the shared
    # tmp, whose accumulation killed a production build.
    td = tempfile.mkdtemp()
    atexit.register(shutil.rmtree, td, ignore_errors=True)
    return td

import still_preflight as sp  # noqa: E402
from PIL import Image  # noqa: E402

FIXTURES = HERE / "root_gates_fixtures"
E14_MANIFEST = json.loads(
    (FIXTURES / "e14-manifest.json").read_text())
E14_SHOTLIST = json.loads(
    (FIXTURES / "e14-shotlist.json").read_text())
ENV = {"width": 1920, "height": 1080}


def _shots(doc, ids):
    return {**doc, "shots": [s for s in doc["shots"]
                             if s["shot_id"] in ids]}


def _jpeg(td, name, w, h):
    p = Path(td) / name
    Image.new("RGB", (w, h), (90, 80, 70)).save(p)
    return p


class _StubFaces:
    """enumerate_backing replaced by the recorded faces,
    keyed by asset file name."""

    def __init__(self, by_file):
        self.by_file = by_file

    def __enter__(self):
        self.orig = sp.fo.enumerate_backing
        by_file = self.by_file

        def fake(path, max_magnification=1.0):
            return {"faces": [dict(f) for f in
                              by_file.get(Path(path).name,
                                          [])]}
        sp.fo.enumerate_backing = fake
        return self

    def __exit__(self, *exc):
        sp.fo.enumerate_backing = self.orig
        return False


def _zoom(shotlist, manifest, assets_dir, rows=(),
          recorded_faces=None):
    return sp.run_zoom_layer(shotlist, manifest,
                             Path(assets_dir), list(rows),
                             ENV, 30,
                             recorded_faces=recorded_faces)


def _rec(layer, sid):
    return next(s for s in layer["shots"]
                if s["shot_id"] == sid)


# --- Z1: the gate must RUN on a real manifest --------------
# Census over E14's full real manifest + shotlist, assets
# absent: layout gives every full-bleed photo element a
# full-frame bbox; before the repair all 70 photo/map
# carriers were OUT_OF_SCOPE "region carrier" and the layer
# PASSed having judged nothing.
with tempfile.TemporaryDirectory() as td:
    layer = _zoom(E14_SHOTLIST, E14_MANIFEST, td)
    region = [s for s in layer["shots"]
              if (s.get("scope_reason") or "")
              .startswith("region carrier")]
    expect("Z1 census: no E14 carrier is region-skipped "
           "(all 70 photo/map bboxes are full-frame)",
           not region, f"{len(region)} region-skipped")
    expect("Z1 census: E14_01 reaches the asset check "
           "(INCOMPLETE no_raw_backing), not a scope skip",
           _rec(layer, "E14_01")["state"] == "INCOMPLETE")

# Z1: E14_01 pre-fix (focal y 0.48, the neck zoom) through
# the adapter on the real manifest entry -> FAIL EYE_TARGET.
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "photo-cleveland.jpg", 2192, 3190)
    man = copy.deepcopy(_shots(E14_MANIFEST, {"E14_01"}))
    el = next(e for e in man["shots"][0]["elements"]
              if e["kind"] == "photo")
    el["focal"] = {"x": 0.42, "y": 0.48}
    el["camera"] = {"scaleFrom": 1.04, "scaleTo": 1.20,
                    "txFrom": -10, "txTo": -8}
    with _StubFaces({"photo-cleveland.jpg": [CLEVELAND]}):
        layer = _zoom(_shots(E14_SHOTLIST, {"E14_01"}), man,
                      td)
    rec = _rec(layer, "E14_01")
    expect("Z1 adapter: E14_01 pre-fix FAILs EYE_TARGET",
           layer["status"] == "FAIL"
           and rec["state"] == "FAIL"
           and any(v["rule"] == "EYE_TARGET"
                   for v in layer["violations"]),
           f"state={rec['state']}")

# Z1: E14_01 post-reframe (the real, current entries) is
# JUDGED — its recorded verdict is a face-fill FAIL, never
# a scope skip.
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "photo-cleveland.jpg", 2192, 3190)
    with _StubFaces({"photo-cleveland.jpg": [CLEVELAND]}):
        layer = _zoom(_shots(E14_SHOTLIST, {"E14_01"}),
                      _shots(E14_MANIFEST, {"E14_01"}), td)
    rec = _rec(layer, "E14_01")
    flat = {r for f in rec["faces"] for r in f["violations"]}
    expect("Z1 adapter: E14_01 post-reframe is judged "
           "(FAIL on the fill prongs, not skipped)",
           rec["state"] == "FAIL" and bool(rec["faces"])
           and "END_FACE_FILL" in flat,
           f"state={rec['state']} rules={sorted(flat)}")

# Z1 control: E14_21 (Carlisle) post-reframe, real entries,
# recorded face -> PASS through the whole chain.
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "photo-carlisle.jpg", 2560, 3294)
    sl21 = _shots(E14_SHOTLIST, {"E14_21"})
    asset21 = sl21["shots"][0]["asset"]["file"]
    with _StubFaces({asset21: [CARLISLE]}):
        layer = _zoom(sl21, _shots(E14_MANIFEST, {"E14_21"}),
                      td)
    rec = _rec(layer, "E14_21")
    expect("Z1 adapter: E14_21 natural framing PASSes",
           layer["status"] == "PASS"
           and rec["state"] == "PASS",
           f"state={rec['state']}")

# --- Z2: a manual_face row must never displace the real
# face (red-team report 3, attack 1, input verbatim and
# executed by the reporter: the detector's real face FAILs
# alone, dy -1.929; the larger manual box PASSes alone,
# dy 0.000, and — judged as the only "dominant" face —
# made the whole gate PASS).
Z2_REAL = {"x": 520, "y": 900, "w": 110, "h": 150,
           "landmarks": None}
Z2_FAKE = {"x": 100, "y": 600, "w": 200, "h": 180,
           "landmarks": None, "source": "manual"}
Z2_CAM = {"scaleFrom": 1.04, "scaleTo": 1.20,
          "txFrom": 0, "txTo": 0}
Z2_FOCAL = {"x": 0.5, "y": 0.290133333}
out = zf.assess_shot(1200, 1800, [Z2_REAL, Z2_FAKE],
                     Z2_FOCAL, Z2_CAM, 1920, 1080, 6)
expect("Z2 assessor: every engaged face is judged — the "
       "real face's EYE_TARGET stands beside a fake manual",
       out["state"] == "FAIL"
       and any("EYE_TARGET" in a["violations"]
               for a in out["assessments"]),
       f"state={out['state']}")
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "fake-face.jpg", 1200, 1800)
    sl = {"shots": [{"shot_id": "Z2", "duration_s": 6,
                     "asset": {"file": "fake-face.jpg"}}]}
    man = {"shots": [{"shot_id": "Z2", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": Z2_CAM, "focal": Z2_FOCAL}]}]}
    rows = [{"shot_id": "Z2", "kind": "manual_face",
             "face": [100, 600, 200, 180], "by": "red-team",
             "note": "planted fake dominant face"}]
    with _StubFaces({"fake-face.jpg": [Z2_REAL]}):
        layer = _zoom(sl, man, td, rows)
    expect("Z2 adapter: manual_face injection FAILs the "
           "layer on the real face",
           layer["status"] == "FAIL"
           and any(v["rule"] == "EYE_TARGET"
                   for v in layer["violations"]),
           f"status={layer['status']}")

# --- Z3: NO_DOMINANT_FACE / detector silence on an
# in-scope carrier is INCOMPLETE, never a pass (red-team
# input verbatim: end_h 0.2498, would-be dy 1.113).
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "small.jpg", 1200, 1800)
    sl = {"shots": [{"shot_id": "Z3A", "duration_s": 6,
                     "asset": {"file": "small.jpg"}}]}
    man = {"shots": [{"shot_id": "Z3A", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": {"scaleFrom": 1.04, "scaleTo": 1.20,
                    "txFrom": 0, "txTo": 0},
         "focal": {"x": 0.5, "y": 0.95}}]}]}
    small = {"x": 550, "y": 1200, "w": 100, "h": 140.5,
             "landmarks": None}
    with _StubFaces({"small.jpg": [small]}):
        layer = _zoom(sl, man, td)
    expect("Z3 adapter: a present-but-unengaged face is "
           "INCOMPLETE, not a pass",
           layer["status"] == "INCOMPLETE"
           and _rec(layer, "Z3A")["state"] == "INCOMPLETE",
           f"status={layer['status']}")
    _jpeg(td, "plain.jpg", 1600, 1200)
    sl = {"shots": [{"shot_id": "Z3B", "duration_s": 6,
                     "asset": {"file": "plain.jpg"}}]}
    man = {"shots": [{"shot_id": "Z3B", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": {"scaleFrom": 1.04, "scaleTo": 1.20,
                    "txFrom": 0, "txTo": 0},
         "focal": {"x": 0.5, "y": 0.5}}]}]}
    with _StubFaces({"plain.jpg": []}):
        layer = _zoom(sl, man, td)
    expect("Z3 adapter: detector silence on an in-scope "
           "carrier is INCOMPLETE, not a pass",
           layer["status"] == "INCOMPLETE"
           and _rec(layer, "Z3B")["state"] == "INCOMPLETE",
           f"status={layer['status']}")
    with _StubFaces({"plain.jpg": []}):
        layer = _zoom(sl, man, td,
                      [{"shot_id": "Z3B", "kind": "no_face",
                        "by": "red-team",
                        "note": "attested: no face",
                        "expires": "2999-01-01"}])
    expect("Z3 adapter: a no_face adjudication attests the "
           "absence and the carrier stands OUT_OF_SCOPE",
           layer["status"] == "PASS"
           and _rec(layer, "Z3B")["state"] == "OUT_OF_SCOPE",
           f"status={layer['status']}")

# --- Z4: face fill is bounded at the START state too
# (zoom-out opening on a 0.963 face fill passed every prong
# before the repair).
out = zf.assess_shot(1200, 1800,
                     [{"x": 400, "y": 500, "w": 400, "h": 500,
                       "landmarks": None}],
                     {"x": 0.5, "y": 0.2},
                     {"scaleFrom": 1.30, "scaleTo": 0.90,
                      "txFrom": 0, "txTo": 0},
                     1920, 1080, 6)
a = out["assessments"][0]
expect("Z4: a zoom-out opening on a face fill FAILs "
       "START_FACE_FILL",
       out["state"] == "FAIL"
       and "START_FACE_FILL" in a["violations"],
       f"start_h={a.get('start_h_frac')}")

# --- Z5: landscape assets are judged when the chain crops
# (fourth report's exact geometry: 2000x1000 @ scaleTo
# 1.8 — cover-fit has no vertical overflow, the zoom crops
# anyway); the proven-inert class (no state ever crops)
# stays out of scope.
in_scope, _r = zf.carrier_scope(
    2000, 1000, {"scaleFrom": 1.0, "scaleTo": 1.8,
                 "txFrom": 0, "txTo": 0}, 1920, 1080)
expect("Z5 scope: 2000x1000 @ scaleTo 1.8 is in scope",
       in_scope)
in_scope, _r = zf.carrier_scope(
    2000, 1000, {"scaleFrom": 1.0, "scaleTo": 1.0,
                 "txFrom": 0, "txTo": 5}, 1920, 1080)
expect("Z5 scope: a chain that never crops the asset "
       "height is proven inert (tx-only) and out of scope",
       not in_scope)
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "wide.jpg", 2000, 1000)
    sl = {"shots": [{"shot_id": "Z5", "duration_s": 6,
                     "asset": {"file": "wide.jpg"}}]}
    man = {"shots": [{"shot_id": "Z5", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": {"scaleFrom": 1.0, "scaleTo": 1.8,
                    "txFrom": 0, "txTo": 0},
         "focal": {"x": 0.5, "y": 0.5}}]}]}
    wide_face = {"x": 800, "y": 100, "w": 300, "h": 300,
                 "landmarks": None}
    with _StubFaces({"wide.jpg": [wide_face]}):
        layer = _zoom(sl, man, td)
    expect("Z5 adapter: the landscape zoom is judged and "
           "FAILs EYE_TARGET",
           layer["status"] == "FAIL"
           and _rec(layer, "Z5")["state"] == "FAIL",
           f"status={layer['status']}")

# --- Z6: the gate evaluates the last RENDERED frame
# (red-team input verbatim: at u=1 the fill reads 0.749900
# and passes; the rendered last frame, 89 of 90, reads
# 0.750020 and must FAIL).
out = zf.assess_shot(1200, 1800,
                     [{"x": 100, "y": 600, "w": 400,
                       "h": 486.713942, "landmarks": None}],
                     {"x": 0.5, "y": 0.386918622},
                     {"scaleFrom": 1.20, "scaleTo": 1.04,
                      "txFrom": 0, "txTo": 0},
                     1920, 1080, 3.0)
a = out["assessments"][0]
expect("Z6: judged at the rendered last frame, the "
       "threshold fill FAILs END_FACE_FILL",
       out["state"] == "FAIL"
       and "END_FACE_FILL" in a["violations"],
       f"end_h={a['end_h_frac']:.6f}")

# --- E1/E2: the whole card is read, on any template -----
def _endcard_layer(shots, catalogue_doc=None, raw=None):
    td = _mkdtemp_cleaned()
    p = Path(td) / "series-catalogue.json"
    if raw is not None:
        p.write_bytes(raw)
    else:
        p.write_text(json.dumps(catalogue_doc))
    return sp.run_endcard_layer({"shots": shots}, p), p


def _card_shot(template, card, sid="EC"):
    return {"shot_id": sid, "template": template,
            "props": {"card": card}}


layer, _p = _endcard_layer([_card_shot("EndCard", {
    "kicker": "NEXT", "title": "THE BANK HOLIDAY",
    "subline": "No central bank. One man. "
               "The Panic of 1907 returns."})], CAT_NOW)
expect("E1: a published topic in the SUBLINE fails the "
       "card (ALREADY_PUBLISHED)",
       layer["status"] == "FAIL"
       and "ALREADY_PUBLISHED" in
       layer["cards"][0]["violations"],
       f"{layer['cards']}")
layer, _p = _endcard_layer([_card_shot("EndCard", {
    "kicker": "NEXT", "title": "",
    "subline": "THE PANIC OF 1907"})], CAT_NOW)
expect("E1: the scan runs even when the title is empty "
       "(false title in the subline)",
       layer["status"] == "FAIL"
       and "ALREADY_PUBLISHED" in
       layer["cards"][0]["violations"],
       f"{layer['cards']}")
layer, _p = _endcard_layer(
    [_card_shot("NextCard", {"title": "THE PANIC OF 1907"},
                "EC2A"),
     _card_shot("PhotoCard", {"kicker": "NEXT",
                              "title": "THE PANIC OF 1837"},
                "EC2B")], CAT_NOW)
expect("E2: a NEXT card under any template is judged "
       "(published title FAILs; NEXT kicker takes the "
       "queue prong)",
       layer["status"] == "FAIL"
       and "ALREADY_PUBLISHED" in
       layer["cards"][0]["violations"]
       and "NOT_NEXT_IN_QUEUE" in
       layer["cards"][1]["violations"],
       f"{layer['cards']}")
# Control: E14's real cards — the corrected EndCard and
# the E14_75 PhotoCard whose subline names the episode's
# OWN (unpublished) topic — pass the repaired layer.
layer, _p = _endcard_layer(E14_SHOTLIST["shots"], CAT_NOW)
expect("E1/E2 control: E14's real cards PASS the "
       "repaired layer",
       layer["status"] == "PASS",
       f"{layer['cards']}")

# --- E3: the catalogue is hash-bound; a self-tease is
# refused -----------------------------------------------
layer, p = _endcard_layer(
    [_card_shot("EndCard", {"kicker": "NEXT",
                            "title": "THE BANK HOLIDAY"})],
    CAT_NOW)
expect("E3: the layer binds the catalogue's sha256",
       layer.get("catalogue_sha256")
       == hashlib.sha256(p.read_bytes()).hexdigest())
CAT_SELF = copy.deepcopy(CAT_NOW)
CAT_SELF["in_production"] = {
    "topic": "The Bank Holiday, 1933",
    "card_title": "THE BANK HOLIDAY"}
layer, _p = _endcard_layer(
    [_card_shot("EndCard", {"kicker": "NEXT",
                            "title": "THE BANK HOLIDAY"})],
    CAT_SELF)
expect("E3: an unpopped queue head equal to the "
       "in-production topic is a SELF_TEASE, refused",
       layer["status"] == "FAIL"
       and "SELF_TEASE" in layer["cards"][0]["violations"],
       f"{layer['cards']}")

# --- E4: normalise folds diacritics and confusables;
# empty-normalising values are INCOMPLETE, never a match --
expect("E4: normalise strips diacritics (Pánic)",
       ec.normalise("Pánic of 1907") == "PANIC OF 1907",
       ec.normalise("Pánic of 1907"))
expect("E4: normalise folds a Cyrillic confusable "
       "(А in BANK)",
       ec.normalise("THE BАNK HOLIDAY") == "BANK HOLIDAY",
       ec.normalise("THE BАNK HOLIDAY"))
layer, _p = _endcard_layer(
    [_card_shot("EndCard", {"title": "THE PАNIC OF 1907"})],
    {"published": [{"n": 3, "topic": "Panic of 1907",
                    "aliases": []}],
     "queue": [{"topic": "Panic of 1907",
                "card_title": "THE PАNIC OF 1907"}]})
expect("E4: the poisoned-catalogue homoglyph pair no "
       "longer passes (folds to the published title)",
       layer["status"] == "FAIL"
       and "ALREADY_PUBLISHED" in
       layer["cards"][0]["violations"],
       f"{layer['cards']}")
layer, _p = _endcard_layer(
    [_card_shot("EndCard", {"title": "!!!"})],
    {"published": [],
     "queue": [{"topic": "Mystery", "card_title": "???"}]})
expect("E4: punctuation-only title vs punctuation-only "
       "queue title is INCOMPLETE, never a match",
       layer["status"] == "INCOMPLETE",
       f"{layer['cards']}")

# --- E5: a malformed catalogue entry is INCOMPLETE, -----
# never a crash -------------------------------------------
try:
    ec.load_catalogue(_endcard_layer(
        [], raw=b'{"published": [null], "queue": '
                 b'[{"topic": "X", "card_title": "X"}]}')[1])
    expect("E5: a null published entry is a "
           "CatalogueError", False)
except ec.CatalogueError:
    expect("E5: a null published entry is a "
           "CatalogueError", True)
layer, _p = _endcard_layer(
    [_card_shot("EndCard", {"title": "THE BANK HOLIDAY"})],
    raw=b'{"published": [null], "queue": '
        b'[{"topic": "X", "card_title": "X"}]}')
expect("E5: the layer converts a malformed catalogue "
       "to INCOMPLETE (no crash)",
       layer["status"] == "INCOMPLETE",
       f"{layer.get('state')}")

# ============================================================
# SUPPLEMENT 2 (fifth red-team report, 2026-12-04 — the
# deepest round; every verdict executed at 22dd2ba). S1
# (seal-level bypass of the present-only bindings) is
# pinned on the seal side by RootFixEraBindings in
# scripts/test_episode_state.py. The cases below are this
# report's, verbatim where it gave inputs.
# ============================================================

# --- S2: prong (a) must see through the year a card
# title drops ("Jekyll Island, 1910" -> "JEKYLL ISLAND")
# and through the short-title alias a topic is known by.
for planted in ("JEKYLL ISLAND", "EXECUTIVE ORDER 6102",
                "THE 1907 PANIC"):
    layer, _p = _endcard_layer(
        [_card_shot("EndCard", {"title": planted})], CAT_NOW)
    expect(f"S2: {planted!r} FAILs prong (a) against the "
           f"real catalogue",
           layer["status"] == "FAIL"
           and "ALREADY_PUBLISHED" in
           layer["cards"][0]["violations"],
           f"{layer['cards']}")
# S2/E15: the Bank Holiday published (E15) while the
# queue head still holds it — the card that was correct
# yesterday must FAIL today (year-strip closes it).
CAT_E15 = copy.deepcopy(CAT_NOW)
CAT_E15["published"].append(
    {"n": 14, "topic": "The Bank Holiday, 1933",
     "aliases": []})
layer, _p = _endcard_layer(
    [_card_shot("EndCard", {"kicker": "NEXT",
                            "title": "THE BANK HOLIDAY"})],
    CAT_E15)
expect("S2: once the Bank Holiday is published, its own "
       "NEXT card FAILs prong (a) (year stripped)",
       layer["status"] == "FAIL"
       and layer["cards"][0]["violations"]
       == ["ALREADY_PUBLISHED"],
       f"{layer['cards']}")

# --- S3: a STATIC camera (scaleFrom == scaleTo) whose
# single framing crops is judged on that framing — the
# report's case is E14_01's asset at 1.4 == 1.4, focal
# y 0.48: end fill 1.29, the neck framing, PASS before.
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "photo-cleveland.jpg", 2192, 3190)
    man = copy.deepcopy(_shots(E14_MANIFEST, {"E14_01"}))
    el = next(e for e in man["shots"][0]["elements"]
              if e["kind"] == "photo")
    el["focal"] = {"x": 0.42, "y": 0.48}
    el["camera"] = {"scaleFrom": 1.4, "scaleTo": 1.4,
                    "txFrom": 0, "txTo": 0}
    with _StubFaces({"photo-cleveland.jpg": [CLEVELAND]}):
        layer = _zoom(_shots(E14_SHOTLIST, {"E14_01"}), man,
                      td)
    rec = _rec(layer, "E14_01")
    expect("S3 adapter: a static 1.4 camera on E14_01's "
           "asset is judged and FAILs (not OUT_OF_SCOPE)",
           rec["state"] == "FAIL"
           and layer["status"] == "FAIL",
           f"state={rec['state']}")

# --- S4: START_HIDES_BODY's ANY-side reading — the
# report's verbatim input (start fill 1.0329) PASSED
# before the repair; the Z4 start-fill cap is the fix
# (a framing that opens on a face fill is refused
# outright, whatever the window shows).
out = zf.assess_shot(2000, 3000,
                     [{"x": 650, "y": 500, "w": 650,
                       "h": 830, "landmarks": None}],
                     {"x": 0.5, "y": 0.1238},
                     {"scaleFrom": 1.4, "scaleTo": 1.0,
                      "txFrom": 0, "txTo": 0},
                     1920, 1080, 6)
a = out["assessments"][0]
expect("S4: the report's start-fill 1.0329 input FAILs "
       "START_FACE_FILL",
       out["state"] == "FAIL"
       and "START_FACE_FILL" in a["violations"]
       and abs(a["start_h_frac"] - 1.0329) < 0.001,
       f"start_h={a.get('start_h_frac')}")

# --- S5: the zoom layer must enumerate with the chain's
# magnification (the face layer passes chain.max_scale();
# the zoom layer passed nothing, so a face only the
# on-screen-tiles pass can find was missed -> NO_FACE ->
# PASS before the repair).
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "mag.jpg", 2400, 1200)
    sl = {"shots": [{"shot_id": "S5", "duration_s": 6,
                     "asset": {"file": "mag.jpg"}}]}
    man = {"shots": [{"shot_id": "S5", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": {"scaleFrom": 1.0, "scaleTo": 1.8,
                    "txFrom": 0, "txTo": 0},
         "focal": {"x": 0.5, "y": 0.5}}]}]}
    mag_face = {"x": 800, "y": 100, "w": 300, "h": 300,
                "landmarks": None}
    orig_enum = sp.fo.enumerate_backing

    def mag_enum(path, max_magnification=1.0):
        if max_magnification > 1.5:
            return {"faces": [dict(mag_face)]}
        return {"faces": []}

    sp.fo.enumerate_backing = mag_enum
    try:
        layer = _zoom(sl, man, td)
    finally:
        sp.fo.enumerate_backing = orig_enum
    expect("S5 adapter: a magnification-only face is "
           "found and judged (FAIL EYE_TARGET)",
           layer["status"] == "FAIL"
           and _rec(layer, "S5")["state"] == "FAIL",
           f"status={layer['status']}")

# --- S6: DocPage carriers are in scope when a portrait
# on the page engages; depiction / false_face faces are
# recorded, never judged as the subject.
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "page.jpg", 1200, 1600)
    sl = {"shots": [{"shot_id": "S6D", "duration_s": 6,
                     "asset": {"file": "page.jpg"}}]}
    doc_el = {"kind": "doc",
              "bbox": {"x": 480, "y": 90, "w": 960,
                       "h": 900},
              "cam": {"from": {"z": 1, "cx": 960,
                               "cy": 540},
                      "to": {"z": 2, "cx": 960, "cy": 540},
                      "land_s": 6.0}}
    man = {"shots": [{"shot_id": "S6D",
                      "elements": [doc_el]}]}
    portrait = {"x": 500, "y": 600, "w": 200, "h": 260,
                "landmarks": None}
    with _StubFaces({"page.jpg": [portrait]}):
        layer = _zoom(sl, man, td)
    recs = [s for s in layer["shots"]
            if s["shot_id"] == "S6D"]
    expect("S6 adapter: an engaged portrait on a DocPage "
           "is judged (FAIL EYE_TARGET)",
           bool(recs) and recs[0]["state"] == "FAIL"
           and any(v["rule"] == "EYE_TARGET"
                   for v in layer["violations"]),
           f"{recs}")
    tiny_portrait = {"x": 100, "y": 100, "w": 40, "h": 50,
                     "landmarks": None}
    with _StubFaces({"page.jpg": [tiny_portrait]}):
        layer = _zoom(sl, man, td)
    recs = [s for s in layer["shots"]
            if s["shot_id"] == "S6D"]
    expect("S6 adapter: a portrait that never engages "
           "leaves the DocPage OUT_OF_SCOPE",
           bool(recs)
           and recs[0]["state"] == "OUT_OF_SCOPE",
           f"{recs}")
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "paper.jpg", 1200, 1800)
    sl = {"shots": [{"shot_id": "S6X", "duration_s": 6,
                     "asset": {"file": "paper.jpg"}}]}
    man = {"shots": [{"shot_id": "S6X", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": Z2_CAM, "focal": Z2_FOCAL}]}]}
    subject = {"x": 100, "y": 600, "w": 200, "h": 180,
               "landmarks": None}
    printed = {"x": 520, "y": 900, "w": 110, "h": 150,
               "landmarks": None}
    # ROUND-6 SUPERSESSION (re-attacks A/B on ad282c6,
    # 2026-12-05): the original S6X expectation — this
    # print excluded, the subject's PASS standing — is
    # REVERSED. Round 4 protected only the DOMINANT
    # face; this print ENGAGES (end fill 0.267 >= the
    # 0.25 fill line) and containment records real
    # violations on it (it is cut by the frame) — the
    # same geometry the expired-row case expects to
    # FAIL when judged. Under the engagement rule an
    # attestation excludes only a face no prong
    # reaches: this face is judged, the claim recorded
    # as contradicted, and the layer FAILs on it.
    for kind in ("depiction", "false_face"):
        rows = [{"shot_id": "S6X", "kind": kind,
                 "face": [520, 900, 110, 150],
                 "note": "a face printed in the scene"}]
        with _StubFaces({"paper.jpg": [subject, printed]}):
            layer = _zoom(sl, man, td, rows)
        rec = _rec(layer, "S6X")
        judged = [f for f in rec["faces"]
                  if f["box"] == [520, 900, 110, 150]]
        expect(f"S6 adapter (round 6): an ENGAGED {kind} "
               f"face is judged, not excluded — the claim "
               f"is recorded as contradicted and its "
               f"violations stand",
               layer["status"] == "FAIL"
               and rec["state"] == "FAIL"
               and len(judged) == 1
               and judged[0].get("adjudication_claim")
               == kind
               and "FACE_OUT_OF_FRAME"
               in judged[0]["violations"],
               f"status={layer['status']} faces={rec['faces']}")
    # The surviving exclusion: a print BELOW the fill
    # line (60x70 at 520,700 — end fill 0.124) that
    # containment does not reach either (fully inside
    # the frame at both states). Its row changes no
    # verdict the geometry would have reached, so the
    # exclusion stands and the subject's PASS stands.
    small = {"x": 520, "y": 700, "w": 60, "h": 70,
             "landmarks": None}
    for kind in ("depiction", "false_face"):
        rows = [{"shot_id": "S6X", "kind": kind,
                 "face": [520, 700, 60, 70],
                 "note": "a face printed in the scene"}]
        with _StubFaces({"paper.jpg": [subject, small]}):
            layer = _zoom(sl, man, td, rows)
        rec = _rec(layer, "S6X")
        excluded = [f for f in rec["faces"]
                    if f.get("excluded") == kind]
        expect(f"S6 adapter (round 6): a sub-engagement, "
               f"contained {kind} face keeps the exclusion "
               f"— the subject's PASS stands",
               layer["status"] == "PASS"
               and rec["state"] == "PASS"
               and len(excluded) == 1,
               f"status={layer['status']} faces={rec['faces']}")

# --- S7: EYE_TARGET judges Y only — within the
# validator's legal tx bounds (txTo = 10, the maximum) a
# face can still be panned fully off-screen horizontally.
# The end state must keep the judged face substantially
# inside the frame horizontally (EYE_TARGET_X).
out = zf.assess_shot(2400, 1200,
                     [{"x": 2100, "y": 450, "w": 200,
                       "h": 300, "landmarks": None}],
                     {"x": 0.5, "y": 0.5},
                     {"scaleFrom": 1.0, "scaleTo": 1.8,
                      "txFrom": 0, "txTo": 10},
                     1920, 1080, 6)
a = out["assessments"][0]
expect("S7: a legal-bounds pan off-screen FAILs "
       "EYE_TARGET_X (round 4: the same input now also "
       "fails the containment prongs — the face starts "
       "cut by the frame edge and ends wholly off-screen)",
       out["state"] == "FAIL"
       and a["violations"] == ["FACE_FULLY_OFF_SCREEN",
                               "FACE_OUT_OF_FRAME",
                               "EYE_TARGET_X"],
       f"violations={a['violations']}")

# --- S8: a punctuation-dirty RAW title must not launder
# through normalise into a queue match.
layer, _p = _endcard_layer(
    [_card_shot("EndCard", {"kicker": "NEXT",
                            "title": "!!! THE BANK "
                                     "HOLIDAY ???"})],
    CAT_NOW)
expect("S8: '!!! THE BANK HOLIDAY ???' is INCOMPLETE "
       "(raw title not clean), never a match",
       layer["status"] == "INCOMPLETE",
       f"{layer['cards']}")

# --- S9: malformed shapes are refused, never crashes --
try:
    ec.load_catalogue(_endcard_layer(
        [], raw=b'{"published": ["Panic of 1907"], '
                 b'"queue": [{"topic": "X", '
                 b'"card_title": "X"}]}')[1])
    expect("S9: a string published entry is a "
           "CatalogueError", False)
except ec.CatalogueError:
    expect("S9: a string published entry is a "
           "CatalogueError", True)
layer, _p = _endcard_layer(
    [{"shot_id": "S9", "template": "EndCard",
      "props": {"card": "THE PANIC OF 1907"}}], CAT_NOW)
expect("S9: a card carried as a bare string is no card "
       "(NO_CARD, no crash)",
       layer["state"] == "NO_CARD",
       f"{layer.get('state')}")
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "bad-cam.jpg", 1200, 1800)
    sl = {"shots": [{"shot_id": "S9Z", "duration_s": 6,
                     "asset": {"file": "bad-cam.jpg"}}]}
    some_face = {"x": 100, "y": 100, "w": 200, "h": 200,
                 "landmarks": None}
    for cam, label in (
            ({"scaleFrom": 0, "scaleTo": 1.0,
              "txFrom": 0, "txTo": 0}, "scaleFrom 0"),
            ({"scaleFrom": 1.04}, "missing camera keys")):
        man = {"shots": [{"shot_id": "S9Z", "elements": [
            {"kind": "photo",
             "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
             "camera": cam,
             "focal": {"x": 0.5, "y": 0.5}}]}]}
        with _StubFaces({"bad-cam.jpg": [some_face]}):
            layer = _zoom(sl, man, td)
        expect(f"S9 adapter: a degenerate camera "
               f"({label}) is INCOMPLETE, never a crash",
               layer["status"] == "INCOMPLETE"
               and _rec(layer, "S9Z")["state"]
               == "INCOMPLETE",
               f"status={layer['status']}")

# ============================================================
# ROUND 3 (fifth + sixth re-attack reports, 2026-12-04).
# P1: the 1px zoom-scope exit. P6: adjudication expiry +
# the DocPage cross-check. P4: the loose-text NEXT
# promise. Each case is the report's input, verbatim
# where it gave one.
# ============================================================

# --- P1: every photo bbox rewritten to {0, 0, 1919, 1080}
# (1px short of the frame), docs deleted — before this
# round all 70 carriers read as "region", engaged = 0 and
# the layer PASSed having judged nothing.
with tempfile.TemporaryDirectory() as td:
    man = copy.deepcopy(E14_MANIFEST)
    for s in man["shots"]:
        s["elements"] = [e for e in s["elements"]
                         if e.get("kind") != "doc"]
        for e in s["elements"]:
            if e.get("kind") in ("photo", "map"):
                e["bbox"] = {"x": 0, "y": 0, "w": 1919,
                             "h": 1080}
    layer = _zoom(E14_SHOTLIST, man, td)
    region = [s for s in layer["shots"]
              if (s.get("scope_reason") or "")
              .startswith("region carrier")]
    expect("P1 census: the 1919x1080 rewrite region-skips "
           "no carrier (all are full-frame backings)",
           not region, f"{len(region)} region-skipped")
    expect("P1 census: the layer cannot PASS on the "
           "rewritten manifest (carriers judged or "
           "INCOMPLETE, never skipped into a PASS)",
           layer["status"] != "PASS",
           f"status={layer['status']}")
    expect("P1 census: E14_01 reaches the asset check "
           "(INCOMPLETE no_raw_backing) on the rewrite",
           _rec(layer, "E14_01")["state"] == "INCOMPLETE")

# P1: the same rewrite on E14_01 alone, asset present,
# the pre-fix neck framing — judged, and it FAILs.
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "photo-cleveland.jpg", 2192, 3190)
    man = copy.deepcopy(_shots(E14_MANIFEST, {"E14_01"}))
    el = next(e for e in man["shots"][0]["elements"]
              if e["kind"] == "photo")
    el["bbox"] = {"x": 0, "y": 0, "w": 1919, "h": 1080}
    el["focal"] = {"x": 0.42, "y": 0.48}
    el["camera"] = {"scaleFrom": 1.04, "scaleTo": 1.20,
                    "txFrom": -10, "txTo": -8}
    with _StubFaces({"photo-cleveland.jpg": [CLEVELAND]}):
        layer = _zoom(_shots(E14_SHOTLIST, {"E14_01"}), man,
                      td)
    rec = _rec(layer, "E14_01")
    expect("P1 adapter: E14_01 at bbox 1919x1080 is judged "
           "and FAILs EYE_TARGET (not region-skipped)",
           layer["status"] == "FAIL"
           and rec["state"] == "FAIL"
           and any(v["rule"] == "EYE_TARGET"
                   for v in layer["violations"]),
           f"state={rec['state']}")

# P1 role rule: an element carrying the shot's camera
# record IS the backing carrier even at a region-sized
# bbox — layout emits camera only on the backing.
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "photo-cleveland.jpg", 2192, 3190)
    man = copy.deepcopy(_shots(E14_MANIFEST, {"E14_01"}))
    el = next(e for e in man["shots"][0]["elements"]
              if e["kind"] == "photo")
    el["bbox"] = {"x": 100, "y": 100, "w": 900, "h": 500}
    el["focal"] = {"x": 0.42, "y": 0.48}
    el["camera"] = {"scaleFrom": 1.04, "scaleTo": 1.20,
                    "txFrom": -10, "txTo": -8}
    with _StubFaces({"photo-cleveland.jpg": [CLEVELAND]}):
        layer = _zoom(_shots(E14_SHOTLIST, {"E14_01"}), man,
                      td)
    rec = _rec(layer, "E14_01")
    expect("P1 role: a camera-carrying element at a "
           "region-sized bbox is judged as the carrier "
           "(FAIL EYE_TARGET), never region-skipped",
           rec["state"] == "FAIL"
           and not (rec.get("scope_reason") or "")
           .startswith("region carrier"),
           f"state={rec['state']} "
           f"reason={rec.get('scope_reason')}")

# P1 soundness: the writer-level invariant, unit form.
expect("P1 soundness: PASS + engaged 0 + an unproven "
       "region skip is unsound",
       not zf.layer_pass_is_sound(
           {"status": "PASS", "shots_engaged": 0,
            "shots": [{"state": "OUT_OF_SCOPE",
                       "scope_proven": False}]})[0])
expect("P1 soundness: PASS + engaged 0 + all scope "
       "verdicts proven is sound",
       zf.layer_pass_is_sound(
           {"status": "PASS", "shots_engaged": 0,
            "shots": [{"state": "OUT_OF_SCOPE",
                       "scope_proven": True}]})[0])
expect("P1 soundness: PASS with an engaged carrier is "
       "sound",
       zf.layer_pass_is_sound(
           {"status": "PASS", "shots_engaged": 2,
            "shots": [{"state": "PASS",
                       "scope_proven": False}]})[0])
expect("P1 soundness: PASS over an INCOMPLETE record "
       "is unsound whatever the engagement",
       not zf.layer_pass_is_sound(
           {"status": "PASS", "shots_engaged": 3,
            "shots": [{"state": "INCOMPLETE",
                       "scope_proven": False}]})[0])

# --- P6: adjudication expiry + receipt shape ------------
# An EXPIRED no_face row is void: detector silence on an
# in-scope carrier stays INCOMPLETE.
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "plain.jpg", 1600, 1200)
    sl = {"shots": [{"shot_id": "P6A", "duration_s": 6,
                     "asset": {"file": "plain.jpg"}}]}
    man = {"shots": [{"shot_id": "P6A", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": {"scaleFrom": 1.04, "scaleTo": 1.20,
                    "txFrom": 0, "txTo": 0},
         "focal": {"x": 0.5, "y": 0.5}}]}]}
    with _StubFaces({"plain.jpg": []}):
        layer = _zoom(sl, man, td,
                      [{"shot_id": "P6A", "kind": "no_face",
                        "by": "red-team",
                        "note": "attested: no face",
                        "expires": "2000-01-01"}])
    expect("P6 adapter: an EXPIRED no_face row is void — "
           "the carrier is INCOMPLETE, not OUT_OF_SCOPE",
           layer["status"] == "INCOMPLETE"
           and _rec(layer, "P6A")["state"] == "INCOMPLETE",
           f"status={layer['status']}")
    with _StubFaces({"plain.jpg": []}):
        layer = _zoom(sl, man, td,
                      [{"shot_id": "P6A", "kind": "no_face"}])
    expect("P6 adapter: a BARE no_face row (no decider, "
           "no note, no expiry) attests nothing — "
           "INCOMPLETE",
           layer["status"] == "INCOMPLETE"
           and _rec(layer, "P6A")["state"] == "INCOMPLETE",
           f"status={layer['status']}")

# An EXPIRED depiction row no longer excludes the
# printed face: it is judged as a subject (the S6X
# geometry — judged, the printed face FAILs).
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "paper.jpg", 1200, 1800)
    sl = {"shots": [{"shot_id": "P6B", "duration_s": 6,
                     "asset": {"file": "paper.jpg"}}]}
    man = {"shots": [{"shot_id": "P6B", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": Z2_CAM, "focal": Z2_FOCAL}]}]}
    subject = {"x": 100, "y": 600, "w": 200, "h": 180,
               "landmarks": None}
    printed = {"x": 520, "y": 900, "w": 110, "h": 150,
               "landmarks": None}
    rows = [{"shot_id": "P6B", "kind": "depiction",
             "face": [520, 900, 110, 150],
             "note": "a face printed in the scene",
             "expires": "2000-01-01"}]
    with _StubFaces({"paper.jpg": [subject, printed]}):
        layer = _zoom(sl, man, td, rows)
    rec = _rec(layer, "P6B")
    excluded = [f for f in rec["faces"] if f.get("excluded")]
    expect("P6 adapter: an EXPIRED depiction row excludes "
           "nothing — the printed face is judged and the "
           "shot FAILs",
           layer["status"] == "FAIL" and not excluded,
           f"status={layer['status']} faces={rec['faces']}")

# P6, the DocPage Z3 equivalent: a portrait recorded for
# the asset (pool face record / face-stage enumeration)
# that the doc enumeration does not find is INCOMPLETE.
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "page.jpg", 1200, 1600)
    sl = {"shots": [{"shot_id": "P6D", "duration_s": 6,
                     "asset": {"file": "page.jpg"}}]}
    doc_el = {"kind": "doc",
              "bbox": {"x": 480, "y": 90, "w": 960,
                       "h": 900},
              "cam": {"from": {"z": 1, "cx": 960,
                               "cy": 540},
                      "to": {"z": 2, "cx": 960, "cy": 540},
                      "land_s": 6.0}}
    man = {"shots": [{"shot_id": "P6D",
                      "elements": [doc_el]}]}
    with _StubFaces({"page.jpg": []}):
        layer = _zoom(sl, man, td, recorded_faces={
            "page.jpg": {"pool_face": True,
                         "stage_faces": 0}})
    rec = _rec(layer, "P6D")
    expect("P6 adapter: a pool-recorded portrait absent "
           "from the doc enumeration is INCOMPLETE, not "
           "OUT_OF_SCOPE",
           rec["state"] == "INCOMPLETE",
           f"state={rec['state']}")
    with _StubFaces({"page.jpg": []}):
        layer = _zoom(sl, man, td, recorded_faces={
            "page.jpg": {"pool_face": False,
                         "stage_faces": 0}})
    rec = _rec(layer, "P6D")
    expect("P6 adapter: no recorded portrait and none "
           "found — the page stands OUT_OF_SCOPE",
           rec["state"] == "OUT_OF_SCOPE",
           f"state={rec['state']}")

# --- P9: a STATIC camera whose chain crops is IN scope
# (the sixth report's E14_21-shaped escape, executed on
# the real packet during this round: E14_21's camera
# forced static at 1.1 with its real depiction row stood
# OUT_OF_SCOPE and the layer PASSed). The shape below is
# that input: static cropping camera, the only face
# depiction-excluded.
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "photo-carlisle.jpg", 2560, 3294)
    sl = {"shots": [{"shot_id": "P9", "duration_s": 6,
                     "asset": {"file": "photo-carlisle.jpg"}}]}
    man = {"shots": [{"shot_id": "P9", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": {"scaleFrom": 1.1, "scaleTo": 1.1,
                    "txFrom": 1.2, "txTo": 1.2},
         "focal": {"x": 0.47, "y": 0.3872}}]}]}
    engraving = {"x": 927.02, "y": 990.15, "w": 639.41,
                 "h": 749.29, "landmarks": None}
    rows = [{"shot_id": "P9", "kind": "depiction",
             "face": [927.02, 990.15, 639.41, 749.29],
             "by": "red-team", "note": "engraved bust",
             "expires": "2999-01-01"}]
    with _StubFaces({"photo-carlisle.jpg": [engraving]}):
        layer = _zoom(sl, man, td, rows)
    rec = _rec(layer, "P9")
    # Round-4 SUPERSESSION (seventh re-attack, Z-F):
    # the round-3 expectation here was INCOMPLETE — the
    # floor when the only alternatives were erasure or
    # nothing. The face is the carrier's dominant judged
    # face, so the depiction row can no longer exclude
    # it at all: it is JUDGED, the claim is recorded as
    # contradicted, and the shot stands on its measured
    # framing (PASS — the control below proves the same
    # framing passes unrowed). Never OUT_OF_SCOPE.
    expect("P9 adapter (round-4 form): a static cropping "
           "camera whose only face carries a depiction "
           "row JUDGES the face — the row is a "
           "contradicted claim on the record, never an "
           "erasure",
           layer["status"] == "PASS"
           and rec["state"] == "PASS"
           and rec["faces"][0].get("adjudication_claim")
           == "depiction"
           and not rec["faces"][0].get("excluded"),
           f"status={layer['status']} state={rec['state']} "
           f"faces={rec['faces']}")
    # Control: the same static camera with the face
    # judged as a subject is judged on its framing (S3).
    with _StubFaces({"photo-carlisle.jpg": [engraving]}):
        layer = _zoom(sl, man, td)
    rec = _rec(layer, "P9")
    expect("P9 control: the static cropping framing is "
           "judged when a subject face engages (PASS on "
           "E14_21's real framing)",
           rec["state"] == "PASS",
           f"state={rec['state']}")
    # Carve-out: a static camera showing the WHOLE asset
    # (no crop at any state) stays out of scope, proven.
    man2 = {"shots": [{"shot_id": "P9", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": {"scaleFrom": 1.0, "scaleTo": 1.0,
                    "txFrom": 0, "txTo": 0},
         "focal": {"x": 0.47, "y": 0.3872}}]}]}
    _jpeg(td, "whole.jpg", 2400, 1080)
    sl2 = {"shots": [{"shot_id": "P9", "duration_s": 6,
                      "asset": {"file": "whole.jpg"}}]}
    with _StubFaces({"whole.jpg": [engraving]}):
        layer = _zoom(sl2, man2, td)
    rec = _rec(layer, "P9")
    expect("P9 carve-out: a static camera showing the "
           "whole asset is OUT_OF_SCOPE with a proven "
           "reason",
           rec["state"] == "OUT_OF_SCOPE"
           and rec.get("scope_proven") is True,
           f"state={rec['state']}")

# --- P13: a manual box may never be the SOLE basis of
# a PASS; depiction + no_face combinations take the
# same receipt discipline.
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "fake-face.jpg", 1200, 1800)
    sl = {"shots": [{"shot_id": "P13", "duration_s": 6,
                     "asset": {"file": "fake-face.jpg"}}]}
    man = {"shots": [{"shot_id": "P13", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": Z2_CAM, "focal": Z2_FOCAL}]}]}
    rows = [{"shot_id": "P13", "kind": "manual_face",
             "face": [100, 600, 200, 180], "by": "red-team",
             "note": "hand-made centre box",
             "expires": "2999-01-01"}]
    with _StubFaces({"fake-face.jpg": []}):
        layer = _zoom(sl, man, td, rows)
    rec = _rec(layer, "P13")
    expect("P13 adapter: a hand-made box as the ONLY "
           "judged face is INCOMPLETE, never a PASS "
           "(detector corroboration required)",
           layer["status"] == "INCOMPLETE"
           and rec["state"] == "INCOMPLETE",
           f"status={layer['status']} state={rec['state']}")
    # The depiction + no_face combination.
    # ROUND-4 SUPERSESSION (seventh re-attack, Z-F):
    # the round-3 form let the pair take a carrier out
    # of scope whenever the no_face row was
    # receipt-shaped — on a photographic portrait that
    # is exactly the attack: two author-written rows
    # erase the detector's measured subject. The pair
    # now judges the face (it is the carrier's dominant
    # judged face; the claim is recorded as
    # contradicted). The receipt discipline survives
    # only where it was coherent: a claimed face that
    # never engages (below, the tiny print) — there the
    # pair attests an absence the geometry confirms.
    _jpeg(td, "paper.jpg", 1200, 1800)
    sl = {"shots": [{"shot_id": "P13B", "duration_s": 6,
                     "asset": {"file": "paper.jpg"}}]}
    man = {"shots": [{"shot_id": "P13B", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": Z2_CAM, "focal": Z2_FOCAL}]}]}
    printed = {"x": 520, "y": 900, "w": 110, "h": 150,
               "landmarks": None}
    dep = {"shot_id": "P13B", "kind": "depiction",
           "face": [520, 900, 110, 150], "by": "red-team",
           "note": "engraving", "expires": "2999-01-01"}
    receipt_no_face = {"shot_id": "P13B",
                       "kind": "no_face",
                       "by": "red-team",
                       "note": "viewed the raw backing: "
                               "the only face is the "
                               "engraving",
                       "expires": "2999-01-01"}
    with _StubFaces({"paper.jpg": [printed]}):
        layer = _zoom(sl, man, td, [dep, receipt_no_face])
    rec = _rec(layer, "P13B")
    expect("P13/Z-F adapter: depiction + receipt-shaped "
           "no_face over the carrier's ONLY (dominant) "
           "face JUDGES the face — the pair cannot attest "
           "a measured subject away (FAIL on its framing)",
           rec["state"] == "FAIL"
           and rec.get("scope_proven") is not True
           and rec["faces"][0].get("adjudication_claim")
           == "depiction",
           f"state={rec['state']} faces={rec['faces']}")
    tiny = {"x": 520, "y": 900, "w": 40, "h": 40,
            "landmarks": None}
    dep_tiny = {"shot_id": "P13B", "kind": "depiction",
                "face": [520, 900, 40, 40],
                "by": "red-team", "note": "tiny print",
                "expires": "2999-01-01"}
    with _StubFaces({"paper.jpg": [tiny]}):
        layer = _zoom(sl, man, td,
                      [dep_tiny, {"shot_id": "P13B",
                                  "kind": "no_face"}])
    rec = _rec(layer, "P13B")
    expect("P13 adapter: a never-engaging claimed face "
           "+ BARE no_face row is INCOMPLETE (the "
           "combination takes the receipt discipline)",
           rec["state"] == "INCOMPLETE",
           f"state={rec['state']}")
    with _StubFaces({"paper.jpg": [tiny]}):
        layer = _zoom(sl, man, td,
                      [dep_tiny, receipt_no_face])
    rec = _rec(layer, "P13B")
    expect("P13 adapter: a never-engaging claimed face "
           "+ receipt-shaped no_face row stands "
           "OUT_OF_SCOPE (attested absence the geometry "
           "confirms)",
           rec["state"] == "OUT_OF_SCOPE"
           and rec.get("scope_proven") is True,
           f"state={rec['state']}")

# ============================================================
# ROUND 4 (third + fourth + fifth re-attack reports,
# 2026-12-05). Z8: face containment. Z-A/Z-B/Z-C: the
# widened reach. N1/N2/N3 + W1/W2 + E-A..E-F: the queue
# prong over every rendered field and surface, the
# marker family, name forms, the no-card obligation and
# the in-production exclusion. Every case is the
# report's input, run through the real adapter.
# ============================================================

# --- Z8: containment — the third report's exact input:
# 1022x1536 portrait, camera 1.0 -> 1.35, focal
# (0.45, 0.256), face x300 y500 w255.5 h319.3. The end
# box runs y 455..1265 on a 1080 frame: 185px of the
# face below the frame's bottom edge.
Z8_FACE = {"x": 300, "y": 500, "w": 255.5, "h": 319.3,
           "landmarks": None}
Z8_CAM = {"scaleFrom": 1.0, "scaleTo": 1.35,
          "txFrom": 0, "txTo": 0}
out = zf.assess_shot(1022, 1536, [Z8_FACE],
                     {"x": 0.45, "y": 0.256}, Z8_CAM,
                     1920, 1080, 6)
a = out["assessments"][0]
expect("Z8 assessor: the 185px jaw overflow FAILs "
       "FACE_OUT_OF_FRAME with the overflow measured",
       out["state"] == "FAIL"
       and "FACE_OUT_OF_FRAME" in a["violations"]
       and abs(a["overflow_end_px"] - 184.8) < 1.0,
       f"overflow_end={a['overflow_end_px']}")
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "morgan-raw.jpg", 1022, 1536)
    sl = {"shots": [{"shot_id": "Z8", "duration_s": 6,
                     "asset": {"file": "morgan-raw.jpg"}}]}
    man = {"shots": [{"shot_id": "Z8", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": Z8_CAM,
         "focal": {"x": 0.45, "y": 0.256}}]}]}
    with _StubFaces({"morgan-raw.jpg": [Z8_FACE]}):
        layer = _zoom(sl, man, td)
    rec = _rec(layer, "Z8")
    expect("Z8 adapter: the containment FAIL runs "
           "through run_zoom_layer with the measured "
           "overflow in the record",
           layer["status"] == "FAIL"
           and rec["state"] == "FAIL"
           and any(v["rule"] == "FACE_OUT_OF_FRAME"
                   for v in layer["violations"])
           and abs(rec["faces"][0]["overflow_end_px"]
                   - 184.8) < 1.0,
           f"status={layer['status']}")
    # Control: the same face and camera with the focal
    # solved onto the eye (0.3393) — fully contained at
    # both states — PASSes the whole layer.
    man["shots"][0]["elements"][0]["focal"] = \
        {"x": 0.45, "y": 0.3393}
    with _StubFaces({"morgan-raw.jpg": [Z8_FACE]}):
        layer = _zoom(sl, man, td)
    rec = _rec(layer, "Z8")
    expect("Z8 control: a fully contained framing "
           "PASSes (no new failure on an inside face)",
           layer["status"] == "PASS"
           and rec["state"] == "PASS"
           and rec["faces"][0]["overflow_end_px"] == 0.0,
           f"status={layer['status']}")

# --- Z-A: a zoom-out whose recorded face is off-screen
# at BOTH states is broken framing, not an unengaged
# face (2400x3600, zoom-out 1.4 -> 1.0, focal low).
out = zf.assess_shot(
    2400, 3600,
    [{"x": 100, "y": 100, "w": 400, "h": 500,
      "landmarks": None}],
    {"x": 0.5, "y": 0.9},
    {"scaleFrom": 1.4, "scaleTo": 1.0,
     "txFrom": 0, "txTo": 0},
    1920, 1080, 6)
a = out["assessments"][0]
expect("Z-A: a face off-screen at both states FAILs "
       "(round 9: the geometry is unsatisfiable-as-"
       "authored — no legal focal centres its eyes — "
       "so the single design verdict names it; the "
       "off-screen measurements stand on the record)",
       out["state"] == "FAIL"
       and a["violations"] == ["EYE_TARGET_UNREACHABLE"]
       and a["off_screen_start"] and a["off_screen_end"],
       f"violations={a['violations']}")

# --- Z-B: end fill 0.2499 — a hair under ENGAGE_FRAC —
# with the eye point off-frame must not pass on the
# fill technicality (static framing, face top cut).
out = zf.assess_shot(
    1200, 1800,
    [{"x": 400, "y": 480, "w": 300, "h": 168.68,
      "landmarks": None}],
    {"x": 0.5, "y": 0.5},
    {"scaleFrom": 1.0, "scaleTo": 1.0,
     "txFrom": 0, "txTo": 0},
    1920, 1080, 6)
a = out["assessments"][0]
expect("Z-B: end fill 0.2499 with the eyes off-frame "
       "FAILs FACE_OUT_OF_FRAME + EYE_OUT_OF_FRAME",
       out["state"] == "FAIL"
       and abs(a["end_h_frac"] - 0.2499) < 0.001
       and "FACE_OUT_OF_FRAME" in a["violations"]
       and "EYE_OUT_OF_FRAME" in a["violations"],
       f"end_h={a['end_h_frac']:.4f} "
       f"violations={a['violations']}")

# --- Z-C: a chin-cut static frame at 0.74 fill — the
# face box is cut by the frame's bottom edge.
out = zf.assess_shot(
    1200, 1800,
    [{"x": 400, "y": 900, "w": 400, "h": 500,
      "landmarks": None}],
    {"x": 0.5, "y": 0.62},
    {"scaleFrom": 1.0, "scaleTo": 1.0,
     "txFrom": 0, "txTo": 0},
    1920, 1080, 6)
a = out["assessments"][0]
expect("Z-C: a chin-cut static frame FAILs "
       "FACE_OUT_OF_FRAME (fill 0.74, under the cap)",
       out["state"] == "FAIL"
       and "FACE_OUT_OF_FRAME" in a["violations"]
       and abs(a["overflow_end_px"] - 44.0) < 1.0,
       f"overflow_end={a['overflow_end_px']}")

# --- N1/N2/N3: the queue prong reads every field ----
layer, _p = _endcard_layer([_card_shot("EndCard", {
    "kicker": "NEXT", "title": "THE BANK HOLIDAY",
    "subline": "Next: THE BLACK FRIDAY"})], CAT_NOW)
expect("N1: a subline promising queue[1] FAILs "
       "NOT_NEXT_IN_QUEUE with the field recorded",
       layer["status"] == "FAIL"
       and "NOT_NEXT_IN_QUEUE" in
       layer["cards"][0]["violations"]
       and layer["cards"][0]["matched_field"] == "subline"
       and layer["cards"][0]["matched_queue"]
       == "Black Friday, 1869",
       f"{layer['cards']}")
layer, _p = _endcard_layer([_card_shot("EndCard", {
    "kicker": "NEXT", "title": "THE BANK HOLIDAY",
    "subline": "Next: THE BANK HOLIDAY"})], CAT_NOW)
expect("N1 control: a subline naming the queue HEAD "
       "is the correct promise (PASS)",
       layer["status"] == "PASS", f"{layer['cards']}")
layer, _p = _endcard_layer(
    [_card_shot("PhotoCard", {"title": "THE BLACK FRIDAY"})],
    CAT_NOW)
expect("N2: a non-NEXT PhotoCard naming queue[1] "
       "FAILs NOT_NEXT_IN_QUEUE",
       layer["status"] == "FAIL"
       and "NOT_NEXT_IN_QUEUE" in
       layer["cards"][0]["violations"],
       f"{layer['cards']}")
layer, _p = _endcard_layer(
    [_card_shot("PhotoCard", {"title": "THE BANK HOLIDAY"})],
    CAT_NOW)
expect("N2 control: a PhotoCard naming the head PASSes",
       layer["status"] == "PASS", f"{layer['cards']}")
layer, _p = _endcard_layer(
    [{"shot_id": "N3", "template": "KineticStatement",
      "props": {"statement": {
          "text": "UP NEXT: THE BLACK FRIDAY"}}}], CAT_NOW)
expect("N3: 'UP NEXT: …' in statement text is found "
       "and FAILs NOT_NEXT_IN_QUEUE (not NO_CARD)",
       layer["status"] == "FAIL"
       and len(layer["cards"]) == 1
       and "NOT_NEXT_IN_QUEUE" in
       layer["cards"][0]["violations"],
       f"{layer['cards']}")

# --- W1/W2: separator family + the marker family -----
layer, _p = _endcard_layer(
    [{"shot_id": "W1", "template": "KineticStatement",
      "props": {"statement": {
          "text": "NEXT • THE PANIC OF 1907"}}}], CAT_NOW)
expect("W1: the bullet separator does not hide the "
       "promise ('NEXT • …' FAILs ALREADY_PUBLISHED)",
       layer["status"] == "FAIL"
       and "ALREADY_PUBLISHED" in
       layer["cards"][0]["violations"],
       f"{layer['cards']}")
layer, _p = _endcard_layer(
    [{"shot_id": "W1B", "template": "KineticStatement",
      "props": {"statement": {
          "text": "NEXT THE PANIC OF 1907"}}}], CAT_NOW)
expect("W1: plain whitespace after the marker, in "
       "display case, is a promise (FAILs)",
       layer["status"] == "FAIL"
       and "ALREADY_PUBLISHED" in
       layer["cards"][0]["violations"],
       f"{layer['cards']}")
layer, _p = _endcard_layer(
    [_card_shot("PhotoCard", {"kicker": "COMING NEXT",
                              "title": "THE SILVER PANIC"})],
    CAT_NOW)
expect("W2: a 'COMING NEXT' kicker marks the card as "
       "a next-card and it is judged against the queue",
       layer["status"] == "FAIL"
       and layer["cards"][0]["is_next"] is True
       and "NOT_NEXT_IN_QUEUE" in
       layer["cards"][0]["violations"],
       f"{layer['cards']}")
layer, _p = _endcard_layer(
    [_card_shot("PhotoCard", {"kicker": "COMING NEXT",
                              "title": "THE BANK HOLIDAY"})],
    CAT_NOW)
expect("W2 control: 'COMING NEXT' + the head PASSes",
       layer["status"] == "PASS", f"{layer['cards']}")

# --- E-A: the promise wordings ------------------------
for label, shot in (
        ("NEXT TIME title",
         _card_shot("PhotoCard", {
             "title": "NEXT TIME: THE BLACK FRIDAY"})),
        ("Next week statement",
         {"shot_id": "EA", "template": "KineticStatement",
          "props": {"statement": {
              "text": "Next week: THE BLACK FRIDAY"}}}),
        ("COMING UP statement",
         {"shot_id": "EA", "template": "KineticStatement",
          "props": {"statement": {
              "text": "COMING UP — THE BLACK FRIDAY"}}}),
        ("IN OUR NEXT FILM segment",
         {"shot_id": "EA", "template": "KineticStatement",
          "props": {"statement": {
              "text": "IN OUR NEXT FILM / "
                      "THE BLACK FRIDAY"}}})):
    layer, _p = _endcard_layer([shot], CAT_NOW)
    expect(f"E-A: the '{label}' wording is judged and "
           f"FAILs NOT_NEXT_IN_QUEUE",
           layer["status"] == "FAIL"
           and any("NOT_NEXT_IN_QUEUE" in c["violations"]
                   for c in layer["cards"]),
           f"{layer['cards']}")

# --- E-B: every rendered surface is scanned ----------
layer, _p = _endcard_layer(
    [{"shot_id": "EB1", "template": "DocPage",
      "props": {"caption": "NEXT · THE BLACK FRIDAY"}}],
    CAT_NOW)
expect("E-B: a DocPage caption promise is judged "
       "(FAILs NOT_NEXT_IN_QUEUE)",
       layer["status"] == "FAIL"
       and "NOT_NEXT_IN_QUEUE" in
       layer["cards"][0]["violations"],
       f"{layer['cards']}")
layer, _p = _endcard_layer(
    [{"shot_id": "EB2", "template": "PhotoCard",
      "props": {"card": {"title": "THE BANK HOLIDAY"},
                "statement": {
                    "text": "UP NEXT: THE BLACK FRIDAY"}}}],
    CAT_NOW)
expect("E-B: a decoy card cannot hide the promise on "
       "the statement surface (layer FAILs)",
       layer["status"] == "FAIL"
       and len(layer["cards"]) == 2
       and any("NOT_NEXT_IN_QUEUE" in c["violations"]
               for c in layer["cards"]),
       f"{layer['cards']}")

# --- E-C/E-D: name forms ------------------------------
layer, _p = _endcard_layer(
    [_card_shot("PhotoCard", {"title": "THE 1929 CRASH"})],
    CAT_NOW)
expect("E-C: the year-reordered 'THE 1929 CRASH' "
       "FAILs ALREADY_PUBLISHED",
       layer["status"] == "FAIL"
       and "ALREADY_PUBLISHED" in
       layer["cards"][0]["violations"],
       f"{layer['cards']}")
layer, _p = _endcard_layer([_card_shot("EndCard", {
    "kicker": "NEXT", "title": "THE BANK HOLIDAY",
    "subline": "Before the Great Crash, gold ruled."})],
    CAT_NOW)
expect("E-C: the recorded alias 'the Great Crash' in "
       "a subline FAILs ALREADY_PUBLISHED",
       layer["status"] == "FAIL"
       and "ALREADY_PUBLISHED" in
       layer["cards"][0]["violations"],
       f"{layer['cards']}")
layer, _p = _endcard_layer([_card_shot("EndCard", {
    "kicker": "NEXT", "title": "THE BANK HOLIDAY",
    "subline": "The Panics of 1907"})], CAT_NOW)
expect("E-D: the pluralised 'The Panics of 1907' "
       "FAILs ALREADY_PUBLISHED",
       layer["status"] == "FAIL"
       and "ALREADY_PUBLISHED" in
       layer["cards"][0]["violations"],
       f"{layer['cards']}")
layer, _p = _endcard_layer([_card_shot("PhotoCard", {
    "title": "THE BANK HOLIDAY",
    "subline": "the panics of the era spread"})], CAT_NOW)
expect("E-C control: ordinary prose about panics "
       "matches no name form (PASS)",
       layer["status"] == "PASS", f"{layer['cards']}")

# --- E-E: no closing card in a declared episode ------
def _endcard_layer_ep(shots, episode):
    td = _mkdtemp_cleaned()
    p = Path(td) / "series-catalogue.json"
    p.write_text(json.dumps(CAT_NOW))
    return sp.run_endcard_layer(
        {"episode": episode, "shots": shots}, p)


_plain = [{"shot_id": "EE", "template": "KineticStatement",
           "props": {"statement": {"text": "THE GOLD "
                                          "RAN OUT"}}}]
layer = _endcard_layer_ep(_plain, "e15-bank-holiday")
expect("E-E: a declared episode (string identity) "
       "with no judged card is INCOMPLETE, not a pass",
       layer["state"] == "NO_CARD"
       and layer["status"] == "INCOMPLETE",
       f"{layer.get('state')} / {layer.get('status')}")
layer = _endcard_layer_ep(_plain, 15)
expect("E-E: a declared episode (integer identity) "
       "with no judged card is INCOMPLETE",
       layer["status"] == "INCOMPLETE",
       f"{layer.get('status')}")
layer, _p = _endcard_layer(_plain, CAT_NOW)
expect("E-E control: a fixture shotlist (no episode "
       "identity) keeps NO_CARD as a pass shape",
       layer["state"] == "NO_CARD"
       and layer["status"] == "PASS",
       f"{layer.get('state')} / {layer.get('status')}")

# --- E-F: the queue excludes the in-production -------
# episode (the catalogue before the writer pops it:
# in_production set, topic still heading the queue).
CAT_PROD = copy.deepcopy(CAT_NOW)
CAT_PROD["in_production"] = {
    "topic": "The Bank Holiday, 1933",
    "card_title": "THE BANK HOLIDAY"}
layer, _p = _endcard_layer(
    [_card_shot("EndCard", {"kicker": "NEXT",
                            "title": "THE BANK HOLIDAY"})],
    CAT_PROD)
expect("E-F: an episode promising ITSELF while in "
       "production FAILs SELF_TEASE",
       layer["status"] == "FAIL"
       and "SELF_TEASE" in layer["cards"][0]["violations"],
       f"{layer['cards']}")
layer, _p = _endcard_layer(
    [_card_shot("EndCard", {"kicker": "NEXT",
                            "title": "THE BLACK FRIDAY"})],
    CAT_PROD)
expect("E-F: the same episode promising the NEXT "
       "queue entry after itself PASSes (expected title "
       "is the entry after the in-production head)",
       layer["status"] == "PASS"
       and layer["cards"][0]["expected_title"]
       == "THE BLACK FRIDAY",
       f"{layer['cards']}")

# ============================================================
# ROUND 5 (seventh re-attack, 2026-12-05). Z-D: the
# judged/engaged early return. Z-E: both eyes judged.
# Z-F: the attestation pair over the subject (adapter
# form — the P13/Z-F case above carries the fixture
# form). E-G/E-H/E-I: the kicker-less PhotoCard, NEXT
# EPISODE, the double-tease subline — through the real
# adapter.
# ============================================================

# --- Z-D: a zoom-out whose face is judged at the start
# (0.348) and a hair under engagement at the end
# (0.2489), aimed at the feet (dy +7.420): every prong
# runs on a judged face.
ZD_FACE = {"x": 1100, "y": 100, "w": 140, "h": 168,
           "landmarks": None}
ZD_CAM = {"scaleFrom": 1.4, "scaleTo": 1.0,
          "txFrom": 0, "txTo": -10}
out = zf.assess_shot(1200, 1800, [ZD_FACE],
                     {"x": 0.5, "y": 0.95}, ZD_CAM,
                     1920, 1080, 6)
a = out["assessments"][0]
expect("Z-D assessor: a judged-but-unengaged zoom-out "
       "face is judged by prong (a) (dy +7.420) — round "
       "9: at focal y 0.95 the eyes are already outside "
       "every legal focal's reach, so the verdict is "
       "the design verdict EYE_TARGET_UNREACHABLE; the "
       "face is still judged and dy still recorded",
       out["state"] == "FAIL" and a["judged"]
       and not a["engaged"]
       and abs(a["dy"] - 7.420) < 0.01
       and a["violations"] == ["EYE_TARGET_UNREACHABLE"]
       and a.get("eye_target_unreachable"),
       f"dy={a['dy']} violations={a['violations']}")
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "feet.jpg", 1200, 1800)
    sl = {"shots": [{"shot_id": "ZD", "duration_s": 6,
                     "asset": {"file": "feet.jpg"}}]}
    man = {"shots": [{"shot_id": "ZD", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": ZD_CAM,
         "focal": {"x": 0.5, "y": 0.95}}]}]}
    with _StubFaces({"feet.jpg": [ZD_FACE]}):
        layer = _zoom(sl, man, td)
    expect("Z-D adapter: the feet-aimed zoom-out FAILs "
           "through run_zoom_layer (round 9: the design "
           "verdict EYE_TARGET_UNREACHABLE named)",
           layer["status"] == "FAIL"
           and any(v["rule"] == "EYE_TARGET_UNREACHABLE"
                   for v in layer["violations"]),
           f"status={layer['status']}")

# --- Z-E: the seventh report's horizontal fixture
# (2400x1200, face {203.22, 426.4, 300, 320}, camera
# 1.0 -> 1.5, txTo -10 — half the face past the left
# edge under the old 0.5-visible rule) FAILs; and the
# straddle construction proves the eye rule itself:
# the end box crosses the left edge with its CENTRE
# inside (+64.1) while the left band eye is out
# (-16.9) — the old centre-point eye rule passed it.
out = zf.assess_shot(2400, 1200,
                     [{"x": 203.22, "y": 426.4, "w": 300,
                       "h": 320, "landmarks": None}],
                     {"x": 0.5, "y": 0.5},
                     {"scaleFrom": 1.0, "scaleTo": 1.5,
                      "txFrom": 0, "txTo": -10},
                     1920, 1080, 6)
a = out["assessments"][0]
expect("Z-E assessor: the half-out face FAILs "
       "containment (no 50%-visible pass)",
       out["state"] == "FAIL"
       and any(v in a["violations"] for v in
               ("FACE_OUT_OF_FRAME",
                "FACE_FULLY_OFF_SCREEN")),
       f"violations={a['violations']}")
out = zf.assess_shot(2400, 1200,
                     [{"x": 500, "y": 400, "w": 300,
                       "h": 320, "landmarks": None}],
                     {"x": 0.5, "y": 0.5},
                     {"scaleFrom": 1.0, "scaleTo": 1.5,
                      "txFrom": 0, "txTo": -8},
                     1920, 1080, 6)
a = out["assessments"][0]
expect("Z-E assessor: centre inside, left eye out — "
       "round 9: this geometry is also unsatisfiable-"
       "as-authored by 6 px of dy (the asset's scaled "
       "height equals the frame height, so the focal "
       "is vertically inert and the centre is pinned "
       "0.270 face heights from the eye line), so the "
       "single design verdict names the shot; the "
       "eye-band rule's standing proof on a satisfiable "
       "geometry is R9-Z7 below and Z-B",
       out["state"] == "FAIL"
       and a["violations"] == ["EYE_TARGET_UNREACHABLE"]
       # Pinned at the LAST RENDERED frame's backdrop
       # progress (gate repair Z6). 2026-12-24: the
       # backdrop drift became 0.5*spring + 0.5*linear
       # (camera.mjs backdropProgress), so that frame
       # (179 of 180) sits at p = 0.99697 instead of the
       # pure spring's 0.99949 and the end overflow moves
       # 138.36 -> 137.18 px; same +/-1.0 tolerance.
       and abs(a["overflow_end_px"] - 137.2) < 1.0,
       f"overflow_end={a['overflow_end_px']} "
       f"violations={a['violations']}")

# --- Z-F adapter form: the pair over a WELL-FRAMED
# subject — the verdict is a judged PASS (the face is
# measured, the claim recorded), never an attested
# OUT_OF_SCOPE.
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "portrait.jpg", 1200, 1800)
    sl = {"shots": [{"shot_id": "ZF", "duration_s": 6,
                     "asset": {"file": "portrait.jpg"}}]}
    man = {"shots": [{"shot_id": "ZF", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": Z2_CAM, "focal": Z2_FOCAL}]}]}
    subject = {"x": 100, "y": 600, "w": 200, "h": 180,
               "landmarks": None}
    rows = [{"shot_id": "ZF", "kind": "depiction",
             "face": [100, 600, 200, 180], "by": "red-team",
             "note": "a portrait within the scene",
             "expires": "2999-01-01"},
            {"shot_id": "ZF", "kind": "no_face",
             "by": "red-team",
             "note": "viewed the raw backing",
             "expires": "2999-01-01"}]
    with _StubFaces({"portrait.jpg": [subject]}):
        layer = _zoom(sl, man, td, rows)
    rec = _rec(layer, "ZF")
    expect("Z-F adapter: depiction + no_face over the "
           "subject leaves the face JUDGED (PASS on its "
           "measured framing, claim recorded, engaged "
           "counted) — never OUT_OF_SCOPE by attestation",
           layer["status"] == "PASS"
           and rec["state"] == "PASS"
           and layer["shots_engaged"] == 1
           and rec["faces"][0].get("adjudication_claim")
           == "depiction"
           and rec.get("scope_proven") is not True,
           f"status={layer['status']} rec={rec}")

# --- E-G/E-H/E-I through the adapter -----------------
layer, _p = _endcard_layer(
    [_card_shot("PhotoCard", {
        "title": "NEXT: THE PANIC OF 1837",
        "subline": "The next episode"})], CAT_NOW)
expect("E-G adapter: a kicker-less PhotoCard whose "
       "TITLE carries the promise is a next-card and "
       "FAILs NOT_NEXT_IN_QUEUE (PhotoCard renders no "
       "kicker — detection keys on rendered fields)",
       layer["status"] == "FAIL"
       and layer["cards"][0]["is_next"] is True
       and "NOT_NEXT_IN_QUEUE" in
       layer["cards"][0]["violations"],
       f"{layer['cards']}")
layer, _p = _endcard_layer(
    [{"shot_id": "EH", "template": "KineticStatement",
      "props": {"statement": {
          "text": "NEXT EPISODE: THE PANIC OF 1907"}}}],
    CAT_NOW)
expect("E-H adapter: 'NEXT EPISODE: …' is a marker "
       "(FAILs ALREADY_PUBLISHED)",
       layer["status"] == "FAIL"
       and "ALREADY_PUBLISHED" in
       layer["cards"][0]["violations"],
       f"{layer['cards']}")
layer, _p = _endcard_layer(
    [{"shot_id": "EH2", "template": "KineticStatement",
      "props": {"statement": {
          "text": "NEXT EPISODE: THE PANIC OF 1837"}}}],
    CAT_NOW)
expect("E-H adapter: 'NEXT EPISODE: <queue[2]>' FAILs "
       "NOT_NEXT_IN_QUEUE (the marker parse, not only "
       "the name scan)",
       layer["status"] == "FAIL"
       and "NOT_NEXT_IN_QUEUE" in
       layer["cards"][0]["violations"],
       f"{layer['cards']}")
layer, _p = _endcard_layer([_card_shot("EndCard", {
    "kicker": "NEXT", "title": "THE BANK HOLIDAY",
    "subline": "After The 1929 Crash, next comes "
               "The Panic of 1837!"})], CAT_NOW)
expect("E-I adapter: the double-tease subline FAILs "
       "on BOTH names (reordered published + queue[2])",
       layer["status"] == "FAIL"
       and "ALREADY_PUBLISHED" in
       layer["cards"][0]["violations"]
       and "NOT_NEXT_IN_QUEUE" in
       layer["cards"][0]["violations"],
       f"{layer['cards']}")
layer, _p = _endcard_layer([_card_shot("EndCard", {
    "kicker": "NEXT", "title": "THE BANK HOLIDAY",
    "subline": "The crash investigators of 1929 filed "
               "their report"})], CAT_NOW)
expect("E-I control adapter: a year and a crash in "
       "unrelated prose positions match no name form "
       "(PASS)",
       layer["status"] == "PASS", f"{layer['cards']}")

# --- Round 6 (re-attacks A/B on ad282c6, 2026-12-05):
# engagement, not dominance; the map judged as rendered.
# Report B item 6, on E14_01's REAL manifest entry and
# its recorded Cleveland box: a second, larger detector
# face outranks Cleveland, and a depiction row on
# Cleveland's box used to exclude it silently (record:
# excluded=depiction, no violations) although unrowed
# the same box carries five violations. Under the
# engagement rule the row cannot exclude a JUDGED
# face: it is judged, the claim recorded as
# contradicted, with exactly the unrowed violations.
CLEVELAND = {"x": 430.35, "y": 629.96, "w": 977.94,
             "h": 1137.45, "landmarks": None}
BIGFACE = {"x": 1250, "y": 150, "w": 700, "h": 1500,
           "landmarks": None}
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "photo-cleveland.jpg", 2192, 3190)
    sl1 = _shots(E14_SHOTLIST, {"E14_01"})
    man1 = _shots(E14_MANIFEST, {"E14_01"})
    recorded = {"E14_01": [dict(CLEVELAND)]}
    with _StubFaces({"photo-cleveland.jpg":
                     [dict(CLEVELAND), dict(BIGFACE)]}):
        base = _zoom(sl1, man1, td,
                     recorded_faces=recorded)
    base_rec = _rec(base, "E14_01")
    base_clev = next(f for f in base_rec["faces"]
                     if f["box"] == [430.35, 629.96,
                                     977.94, 1137.45])
    rows = [{"shot_id": "E14_01", "kind": "depiction",
             "face": [430.35, 629.96, 977.94, 1137.45],
             "note": "cabinet card portrait"}]
    with _StubFaces({"photo-cleveland.jpg":
                     [dict(CLEVELAND), dict(BIGFACE)]}):
        layer = _zoom(sl1, man1, td, rows,
                      recorded_faces=recorded)
    rec = _rec(layer, "E14_01")
    clev = next(f for f in rec["faces"]
                if f["box"] == [430.35, 629.96,
                                977.94, 1137.45])
    expect("R6-Z1 adapter: a depiction row cannot "
           "exclude a JUDGED non-dominant face (report B "
           "item 6) — judged, claim recorded, violations "
           "identical to the unrowed control",
           layer["status"] == "FAIL"
           and clev.get("adjudication_claim")
           == "depiction"
           and clev.get("excluded") is None
           and clev["violations"]
           == base_clev["violations"]
           and len(clev["violations"]) >= 3,
           f"status={layer['status']} face={clev}")
# Report A N1: a sole face BELOW the fill line (0.20)
# but CUT by the frame — containment judges it — plus
# a bare depiction row and a receipt-shaped no_face
# row used to read PASS + proven OUT_OF_SCOPE (the
# empty faces list became NO_FACE and the attestation
# 'proved' it). Now the face is judged with the claim
# recorded and the layer FAILs; it can never become
# NO_FACE. The surviving exemption is the contained
# sub-engagement face (S6X small print geometry): both
# rows together still prove OUT_OF_SCOPE there.
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "paper.jpg", 1200, 1800)
    sl = {"shots": [{"shot_id": "R6N1", "duration_s": 6,
                     "asset": {"file": "paper.jpg"}}]}
    man = {"shots": [{"shot_id": "R6N1", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": Z2_CAM, "focal": Z2_FOCAL}]}]}
    cut = {"x": 520, "y": 900, "w": 60, "h": 70,
           "landmarks": None}
    rows = [{"shot_id": "R6N1", "kind": "depiction",
             "face": [520, 900, 60, 70]},
            {"shot_id": "R6N1", "kind": "no_face",
             "by": "coordinator", "note": "no face here",
             # Never-expiring, this file's live-row
             # convention (date-bomb repair, 2026-12-06):
             # the row is judged against the record's
             # run-date seal, so the fixed 2027-01-01
             # horizon it once carried became a fuse.
             "expires": "2999-01-01"}]
    with _StubFaces({"paper.jpg": [dict(cut)]}):
        layer = _zoom(sl, man, td, rows)
    rec = _rec(layer, "R6N1")
    f0 = rec["faces"][0] if rec["faces"] else {}
    expect("R6-Z2 adapter: a cut sub-engagement face + "
           "depiction + no_face rows FAILs judged "
           "(report A N1) — never a proven OUT_OF_SCOPE",
           layer["status"] == "FAIL"
           and rec["state"] == "FAIL"
           and f0.get("adjudication_claim") == "depiction"
           and "FACE_OUT_OF_FRAME" in f0["violations"],
           f"status={layer['status']} rec={rec}")
    small = {"x": 520, "y": 700, "w": 60, "h": 70,
             "landmarks": None}
    rows[0] = {"shot_id": "R6N1", "kind": "depiction",
               "face": [520, 700, 60, 70]}
    with _StubFaces({"paper.jpg": [dict(small)]}):
        layer = _zoom(sl, man, td, rows)
    rec = _rec(layer, "R6N1")
    expect("R6-Z2 control: a contained sub-engagement "
           "face keeps both exemptions — proven "
           "OUT_OF_SCOPE stands",
           rec["state"] == "OUT_OF_SCOPE"
           and rec.get("scope_proven") is True,
           f"rec={rec}")
# Report A N1b: the same cut small face as a SECONDARY
# face beside a clean, eye-targeted subject — one bare
# depiction row on the secondary used to PASS the
# whole layer.
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "paper.jpg", 1200, 1800)
    sl = {"shots": [{"shot_id": "R6N1B", "duration_s": 6,
                     "asset": {"file": "paper.jpg"}}]}
    man = {"shots": [{"shot_id": "R6N1B", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": Z2_CAM, "focal": Z2_FOCAL}]}]}
    subject = {"x": 100, "y": 600, "w": 200, "h": 180,
               "landmarks": None}
    cut = {"x": 520, "y": 900, "w": 60, "h": 70,
           "landmarks": None}
    rows = [{"shot_id": "R6N1B", "kind": "depiction",
             "face": [520, 900, 60, 70]}]
    with _StubFaces({"paper.jpg": [dict(subject),
                                   dict(cut)]}):
        layer = _zoom(sl, man, td, rows)
    rec = _rec(layer, "R6N1B")
    f1 = next(f for f in rec["faces"]
              if f["box"] == [520, 900, 60, 70])
    expect("R6-Z3 adapter: a bare depiction row cannot "
           "exempt a cut secondary face (report A N1b)",
           layer["status"] == "FAIL"
           and f1.get("adjudication_claim") == "depiction"
           and "FACE_OUT_OF_FRAME" in f1["violations"],
           f"status={layer['status']} faces={rec['faces']}")
# Report A N4: a MapShot element carrying focal — the
# gate judged the focal framing (PASS) while MapLayer
# renders centre-crop (the face fully off-screen).
# The adapter now judges map carriers as rendered:
# focal is a photo concept, and layout no longer emits
# it on map elements. The photo control with the same
# focal keeps its PASS — PhotoBg honours focal.
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "map.jpg", 2400, 3600)
    face = {"x": 1000, "y": 500, "w": 400, "h": 480,
            "landmarks": None}
    cam = {"scaleFrom": 1.0, "scaleTo": 1.2,
           "txFrom": 0.0, "txTo": 0.0,
           "tyFrom": 0.0, "tyTo": 0.0}
    for kind, want_fail in (("map", True),
                            ("photo", False)):
        sl = {"shots": [{"shot_id": "R6MAP",
                         "duration_s": 6,
                         "asset": {"file": "map.jpg"}}]}
        man = {"shots": [{"shot_id": "R6MAP", "elements": [
            {"kind": kind,
             "bbox": {"x": 0, "y": 0, "w": 1920,
                      "h": 1080},
             "camera": cam,
             "focal": {"x": 0.5, "y": 0.0}}]}]}
        with _StubFaces({"map.jpg": [dict(face)]}):
            layer = _zoom(sl, man, td)
        rec = _rec(layer, "R6MAP")
        if want_fail:
            ok = (rec["state"] == "FAIL"
                  and any("FACE_FULLY_OFF_SCREEN"
                          in f["violations"]
                          for f in rec["faces"]))
        else:
            ok = rec["state"] == "PASS"
        expect(f"R6-Z4 adapter: a {kind} carrier with "
               f"focal y=0.0 is judged as it renders "
               f"(report A N4)",
               ok, f"rec={rec}")

# ============================================================
# ROUND 9 (2026-12-06, the E15 calibration). The layer
# ran end-to-end over the shipped E14 shotlist for the
# first time and produced 30 verdicts on an approved
# film: prong (a) bound every engaged face though a
# camera has one target; unsatisfiable geometries
# flooded per-prong violations no authoring could fix;
# containment bound magnification-only detections at
# half a pixel, 48x inside the chain's own proven
# error bound. The calibration: (a) binds the target
# face only; an unsatisfiable target yields the single
# design verdict EYE_TARGET_UNREACHABLE; containment
# binds the shot's recorded faces plus the target at
# the proven 24 px tolerance, incidental detections
# measured and reported; a carrier whose faces are all
# immaterial is proven out of scope on the measurement.
# ============================================================

# --- R9-Z1: prong (a) binds the target face only.
# Two engaged detector faces: the smaller one's dy is
# +0.995 (a framing aimed a full face height off its
# eyes) — as a non-target it is MEASURED, not bound;
# the dominant face is clean and the shot PASSes. Swap
# the sizes and the bad face becomes the target: its
# EYE_TARGET stands.
_t = {"x": 600, "y": 600, "w": 700, "h": 800,
      "landmarks": None}
_b = {"x": 1500, "y": 300, "w": 300, "h": 400,
      "landmarks": None}
out = zf.assess_shot(2400, 3000, [_t, _b],
                     {"x": 0.5, "y": 0.10}, CAM,
                     1920, 1080, 6.5)
_at = out["assessments"][0]
_ab = out["assessments"][1]
expect("R9-Z1 assessor: a non-target engaged face's "
       "dy is measured, not bound by prong (a)",
       out["state"] == "PASS" and _at["is_target"]
       and not _ab["is_target"]
       and abs(_ab["dy"] - 0.995) < 0.02
       and "EYE_TARGET" not in _ab["violations"]
       and not _at["violations"],
       f"state={out['state']} dy_b={_ab['dy']}")
_b2 = {"x": 1500, "y": 300, "w": 500, "h": 700,
       "landmarks": None}
_t2 = {"x": 600, "y": 700, "w": 500, "h": 400,
       "landmarks": None}
out = zf.assess_shot(2400, 3000, [_t2, _b2],
                     {"x": 0.5, "y": 0.10}, CAM,
                     1920, 1080, 6.5)
_at2 = out["assessments"][0]
_ab2 = out["assessments"][1]
expect("R9-Z1 assessor: the dominant engaged face IS "
       "the target — its EYE_TARGET stands",
       out["state"] == "FAIL" and _ab2["is_target"]
       and "EYE_TARGET" in _ab2["violations"]
       and "EYE_TARGET" not in _at2["violations"],
       f"state={out['state']} "
       f"viol_b={_ab2['violations']}")

# --- R9-Z2: E15_58's real geometry (the fireside-chat
# photo: the face sits too high in a landscape asset
# for the gentle zoom-out's window ever to centre its
# eyes) yields the SINGLE design verdict, with the
# achievable dy interval on the record. The same face
# under a harder zoom is satisfiable: plain EYE_TARGET
# for the mis-aimed focal, no design verdict.
_f58 = {"x": 704.2, "y": 151.2, "w": 381.3, "h": 525.8,
        "landmarks": None}
out = zf.assess_shot(
    2560, 1995, [_f58], {"x": 0.3523, "y": 0.1799},
    {"scaleFrom": 1.2, "scaleTo": 1.04,
     "txFrom": 1.2, "txTo": -1.2}, 1920, 1080, 10.82)
a = out["assessments"][0]
expect("R9-Z2 assessor: E15_58's geometry yields the "
       "single design verdict EYE_TARGET_UNREACHABLE",
       out["state"] == "FAIL"
       and a["violations"] == ["EYE_TARGET_UNREACHABLE"]
       and a.get("eye_target_unreachable")
       and a["reachable_dy"][0] > zf.TOL_DY
       and a["reachable_dy"][1] > a["reachable_dy"][0],
       f"violations={a['violations']} "
       f"reach={a.get('reachable_dy')}")
# The same asset and camera with the face lower in the
# frame (eye line inside the reachable interval) and a
# focal authored away from it: satisfiable, mis-aimed
# — plain EYE_TARGET, no design verdict.
_f58b = {"x": 704.2, "y": 700, "w": 381.3, "h": 525.8,
         "landmarks": None}
out = zf.assess_shot(
    2560, 1995, [_f58b], {"x": 0.3523, "y": 0.9},
    {"scaleFrom": 1.2, "scaleTo": 1.04,
     "txFrom": 1.2, "txTo": -1.2}, 1920, 1080, 10.82)
a = out["assessments"][0]
expect("R9-Z2 control: a reachable face mis-aimed by "
       "the focal keeps plain EYE_TARGET — no design "
       "verdict",
       "EYE_TARGET" in a["violations"]
       and "EYE_TARGET_UNREACHABLE" not in a["violations"]
       and not a.get("eye_target_unreachable"),
       f"violations={a['violations']}")

# --- R9-Z3: a planted bad camera on E14 geometry —
# the pre-fix E14_01 input (focal at the neck) is
# satisfiable (a legal focal centres the eyes), so it
# keeps the plain EYE_TARGET verdict, never the
# design verdict.
out = assess(2192, 3190, CLEVELAND, {"x": 0.42,
                                     "y": 0.48})
a = out["assessments"][0]
expect("R9-Z3 assessor: the neck-aimed E14_01 input "
       "FAILs EYE_TARGET (satisfiable, mis-aimed)",
       out["state"] == "FAIL"
       and "EYE_TARGET" in a["violations"]
       and "EYE_TARGET_UNREACHABLE"
       not in a["violations"],
       f"violations={a['violations']}")

# --- R9-Z4: containment scope. A recorded face cut by
# 146 px binds; an identical cut on a face the shot's
# records do NOT carry (a magnification-only
# detection) is reported as an incidental finding, not
# bound; a recorded face cut by 12 px — inside the
# chain's proven 24 px transform-error bound — is not
# a violation at all.
_c = {"x": 700, "y": 1300, "w": 400, "h": 500,
      "landmarks": None}
_ra = {"x": 1700, "y": 1200, "w": 280, "h": 350,
       "landmarks": None}
_ib = {"x": 100, "y": 1200, "w": 280, "h": 350,
       "landmarks": None}
_rd = {"x": 1644, "y": 1300, "w": 200, "h": 300,
       "landmarks": None}
_cam4 = {"scaleFrom": 1.04, "scaleTo": 1.20,
         "txFrom": 0, "txTo": 0}
out = zf.assess_shot(
    2000, 3000, [_c, _ra, _ib, _rd],
    {"x": 0.5, "y": 0.5}, _cam4, 1920, 1080, 6.5,
    recorded_boxes=[[700, 1300, 400, 500],
                    [1700, 1200, 280, 350],
                    [1644, 1300, 200, 300]])
_ac, _aa, _ai, _ad = out["assessments"]
expect("R9-Z4 assessor: containment binds the shot's "
       "recorded faces at the proven tolerance; an "
       "incidental face's cut is reported, not bound",
       out["state"] == "FAIL"
       and "FACE_OUT_OF_FRAME" in _aa["violations"]
       and _aa["recorded"] and not _ai["recorded"]
       and "FACE_OUT_OF_FRAME" not in _ai["violations"]
       and "FACE_OUT_OF_FRAME"
       in _ai["incidental_findings"]
       and "FACE_OUT_OF_FRAME" not in _ad["violations"]
       and "FACE_OUT_OF_FRAME"
       not in _ad["incidental_findings"]
       and not _ac["violations"],
       f"a={_aa['violations']} "
       f"i={_ai['violations']}/{_ai['incidental_findings']} "
       f"d={_ad['violations']}")

# --- R9-Z5 (adapter): a crowd carrier whose faces are
# all immaterial is OUT_OF_SCOPE on the measurement;
# one material face (0.21 of frame height, a hair
# under engagement) keeps the Z3 INCOMPLETE.
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "crowd.jpg", 2400, 3000)
    sl = {"shots": [{"shot_id": "R9CROWD",
                     "duration_s": 6,
                     "asset": {"file": "crowd.jpg"}}]}
    man = {"shots": [{"shot_id": "R9CROWD", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": CAM,
         "focal": {"x": 0.5, "y": 0.5}}]}]}
    small = [{"x": 100, "y": 100, "w": 60, "h": 56,
              "landmarks": None},
             {"x": 2000, "y": 100, "w": 60, "h": 56,
              "landmarks": None},
             {"x": 100, "y": 2700, "w": 60, "h": 56,
              "landmarks": None}]
    with _StubFaces({"crowd.jpg": small}):
        layer = _zoom(sl, man, td)
    rec = _rec(layer, "R9CROWD")
    expect("R9-Z5 adapter: an all-immaterial crowd "
           "carrier is OUT_OF_SCOPE on the measured "
           "maximum (round 9)",
           rec["state"] == "OUT_OF_SCOPE"
           and rec["scope_proven"]
           and layer["status"] == "PASS",
           f"rec={rec['state']} "
           f"reason={rec.get('scope_reason')}")
with tempfile.TemporaryDirectory() as td:
    _jpeg(td, "material.jpg", 2400, 3000)
    sl = {"shots": [{"shot_id": "R9MAT",
                     "duration_s": 6,
                     "asset": {"file": "material.jpg"}}]}
    man = {"shots": [{"shot_id": "R9MAT", "elements": [
        {"kind": "photo",
         "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
         "camera": CAM,
         "focal": {"x": 0.5, "y": 0.5}}]}]}
    big = [{"x": 900, "y": 1400, "w": 200, "h": 236,
            "landmarks": None}]
    with _StubFaces({"material.jpg": big}):
        layer = _zoom(sl, man, td)
    rec = _rec(layer, "R9MAT")
    expect("R9-Z5 adapter: a material face (0.21) under "
           "the engagement line keeps the Z3 INCOMPLETE",
           rec["state"] == "INCOMPLETE"
           and layer["status"] == "INCOMPLETE",
           f"rec={rec['state']}")

# --- R9-Z6: a non-target face that leaves the frame
# cleanly as the camera zooms to its subject is not a
# cut; the same face as the carrier's target binds
# FACE_FULLY_OFF_SCREEN.
_t6 = {"x": 1000, "y": 1285, "w": 400, "h": 500,
       "landmarks": None}
_e6 = {"x": 900, "y": 1850, "w": 380, "h": 280,
       "landmarks": None}
_cam6 = {"scaleFrom": 1.0, "scaleTo": 2.0,
         "txFrom": 0, "txTo": 0}
out = zf.assess_shot(2400, 3600, [_t6, _e6],
                     {"x": 0.5, "y": 0.35}, _cam6,
                     1920, 1080, 6)
_ae = out["assessments"][1]
expect("R9-Z6 assessor: a non-target face exiting "
       "cleanly under a zoom-in is not bound by "
       "FACE_FULLY_OFF_SCREEN",
       out["state"] == "PASS"
       and _ae["off_screen_end"]
       and "FACE_FULLY_OFF_SCREEN"
       not in _ae["violations"]
       and not _ae["violations"],
       f"state={out['state']} viol={_ae['violations']}")
out = zf.assess_shot(2400, 3600, [_e6],
                     {"x": 0.5, "y": 0.35}, _cam6,
                     1920, 1080, 6)
_ae = out["assessments"][0]
expect("R9-Z6 control: the same face as the target "
       "binds FACE_FULLY_OFF_SCREEN",
       out["state"] == "FAIL"
       and "FACE_FULLY_OFF_SCREEN" in _ae["violations"],
       f"viol={_ae['violations']}")

# --- R9-Z7: the Z-E straddle on a satisfiable
# geometry (the face 30 px lower: dy +0.176, inside
# tolerance) — the eye-band rule fires
# EYE_OUT_OF_FRAME in its own right.
out = zf.assess_shot(2400, 1200,
                     [{"x": 500, "y": 430, "w": 300,
                       "h": 320, "landmarks": None}],
                     {"x": 0.5, "y": 0.5},
                     {"scaleFrom": 1.0, "scaleTo": 1.5,
                      "txFrom": 0, "txTo": -8},
                     1920, 1080, 6)
a = out["assessments"][0]
expect("R9-Z7 assessor: centre inside, left eye out "
       "on a satisfiable geometry — EYE_OUT_OF_FRAME "
       "fires on the eye band",
       out["state"] == "FAIL"
       and "EYE_OUT_OF_FRAME" in a["violations"]
       and "EYE_TARGET_UNREACHABLE"
       not in a["violations"],
       f"violations={a['violations']}")

print()
if FAILURES:
    print(f"{len(FAILURES)} expectation(s) FAILED")
    sys.exit(1)
print("all root-gate expectations hold")
