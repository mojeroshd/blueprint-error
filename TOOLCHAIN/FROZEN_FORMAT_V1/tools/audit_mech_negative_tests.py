#!/usr/bin/env python3
"""Standing negative tests: audit 2026-12-15 mechanisms.

Four planted defects that passed before, each now FAILs
through the real consumer, with the honest case passing:

  1. Diagram node onset absent from check_render section K
     (planted static node passed): synthesized mech record
     from manifest frames/bbox — static node FAILs, fading
     node PASSes, unsamplable/frame-0 onset INCOMPLETE.
     Masked child ink (title/sub/value/icon) carries its own
     reveal + settlement proof across its hold, proven on
     rendered (encoded) frames through the real consumer:
     correctly fading plate PASSes, already-visible plate
     with later child ink FAILs, child ink changing after
     its reveal FAILs.
  2. counter_film bare 0 OCR-blind + no pre-onset sample
     (planted held zero passed): pre-onset ink proof —
     bare 0 before a reveal / early onset / onset-at-start /
     first anchor FAILs on ink with OCR returning nothing;
     clean reveal and background small print PASS.
  3. Final-film face occlusion absent in final_gates (only
     top clipping): manifest plate over mouth/eye on sampled
     final frames FAILs; clear plate PASSes; band fallback
     when landmarks are missing.
  4. unexpected_text_scan advisory FAIL blocked nothing:
     hash-bound triage — untriaged / undeclared-overlay /
     stale / wrong-hash BLOCK (exit 4, blocking FAIL under
     --require-film-checks); period-signage triage PASSes.

Run: python3 -B TOOLCHAIN/FROZEN_FORMAT_V1/tools/audit_mech_negative_tests.py
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_render as cr  # noqa: E402
import counter_film_check as cf  # noqa: E402
import final_gates as fg  # noqa: E402
import unexpected_text_scan as uts  # noqa: E402

FAILURES = []
N = [0]


def check(name, cond, detail=""):
    N[0] += 1
    print(("PASS " if cond else "FAIL ") + name
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


# ---------- 1. diagram node pixel proof ----------
import numpy as np  # noqa: E402

_node = [{"id": "S1:diagram-node-0", "kind": "diagram-node",
          "bbox": {"x": 100, "y": 100, "w": 200, "h": 100},
          "frames": {"from": 30, "to": 200}}]
_rec = cr.diagram_mech_record(_node)
check("diagram record synthesized from manifest element",
      bool(_rec) and _rec["elements"][0]["draw_frames"]
      == [30, 39] and _rec["elements"][0]["require_pre"])


def _provider(static):
    def f(i):
        fr = np.full((360, 640), 30.0)
        if static or i >= 30:
            a = 1.0 if static or i >= 35 else (i - 30) / 5
            fr[100:200, 100:300] = 30 + a * 170
        return fr
    return f


def _statuses(rec, prov):
    return [(o["check"], o["status"])
            for o in cr.evaluate_mech_shot(
                "S1", rec, prov, fps=30, shot_last_frame=200,
                env_w=640, env_h=360)]


check("planted static diagram node FAILs region proof",
      ("region", "FAIL") in _statuses(_rec, _provider(True)),
      str(_statuses(_rec, _provider(True))))
check("fading diagram node PASSes region+progression",
      _statuses(_rec, _provider(False))
      == [("region", "PASS"), ("progression", "PASS")],
      str(_statuses(_rec, _provider(False))))
check("unsamplable diagram frame INCOMPLETE fail-closed",
      ("region", "INCOMPLETE")
      in _statuses(_rec, lambda i: None))
_rec0 = cr.diagram_mech_record(
    [dict(_node[0], frames={"from": 0, "to": 200})])
check("frame-0 diagram node INCOMPLETE, never by-record",
      _statuses(_rec0, _provider(True))
      == [("region", "INCOMPLETE")],
      str(_statuses(_rec0, _provider(True))))
check("no diagram nodes -> no synthesized record",
      cr.diagram_mech_record(
          [{"id": "S1:plate", "kind": "plate"}]) is None)

# Late sub (E21 r9): the sub paints inside the node bbox on
# its own spoken-word window, after the node's settle
# window. The draw window must extend to the sub's paint
# completion, or the settled proof measures the sub
# arriving. A static node+sub must still FAIL.
_node_sub = [
    {"id": "S1:diagram-node-0", "kind": "diagram-node",
     "hero": True, "bbox": {"x": 100, "y": 100, "w": 200,
                            "h": 100},
     "frames": {"from": 30, "to": 200}},
    {"id": "S1:diagram-node-0-sub", "kind": "text",
     "role": "diagram-node-sub",
     "parent": "S1:diagram-node-0",
     "bbox": {"x": 120, "y": 160, "w": 160, "h": 30},
     "frames": {"from": 80, "to": 200}}]
_rec_sub = cr.diagram_mech_record(_node_sub)
# No record-only assertion on _rec_sub (CR finding 1): that
# the mask matches the child's rendered ink is proven below
# on encoded frames through the real consumer, by behaviour —
# honest late sub PASSes, already-visible plate FAILs despite
# the late child ink, child ink changing after its reveal
# FAILs its own proof while the masked node proof PASSes.


def _provider_sub(static):
    def f(i):
        fr = np.full((360, 640), 30.0)
        if static or i >= 30:
            a = 1.0 if static or i >= 39 else (i - 30) / 9
            fr[100:200, 100:300] = 30 + a * 120
        if static or i >= 80:
            a = 1.0 if static or i >= 85 else (i - 80) / 5
            fr[160:190, 120:280] = 30 + a * 200
        return fr
    return f


check("honest late-sub node PASSes region+progression+child",
      _statuses(_rec_sub, _provider_sub(False))
      == [("region", "PASS"), ("progression", "PASS"),
          ("child", "PASS")],
      str(_statuses(_rec_sub, _provider_sub(False))))
check("planted static node+sub FAILs region proof",
      ("region", "FAIL")
      in _statuses(_rec_sub, _provider_sub(True)),
      str(_statuses(_rec_sub, _provider_sub(True))))


def _provider_plate_early(i):
    # CR28: plate already visible before the step; only the
    # child (sub) ink arrives later — must not pass as onset.
    fr = np.full((360, 640), 30.0)
    fr[100:200, 100:300] = 150
    if i >= 80:
        a = 1.0 if i >= 85 else (i - 80) / 5
        fr[160:190, 120:280] = 150 + a * 100
    return fr


check("node visible before its step FAILs despite late child ink",
      ("region", "FAIL")
      in _statuses(_rec_sub, _provider_plate_early),
      str(_statuses(_rec_sub, _provider_plate_early)))


# Masked child ink is judged, not ignored (CR finding 4):
# a sub that changes after its reveal (frame 90, inside its
# hold) FAILs its own proof while the masked node region
# proof still PASSes — before the child proof this passed.
def _provider_sub_changing(i):
    fr = _provider_sub(False)(i)
    if i >= 90:
        fr[160:190, 120:280] = 90
    return fr


check("sub changing after reveal FAILs child proof, node PASSes",
      _statuses(_rec_sub, _provider_sub_changing)
      == [("region", "PASS"), ("progression", "PASS"),
          ("child", "FAIL")],
      str(_statuses(_rec_sub, _provider_sub_changing)))


def _provider_no_sub(i):
    fr = np.full((360, 640), 30.0)
    if i >= 30:
        a = 1.0 if i >= 39 else (i - 30) / 9
        fr[100:200, 100:300] = 30 + a * 120
    return fr


# Node settle probe at last child paint (CR PR #8): a
# non-hero node (window ends 39, old settled probe 69) whose
# plate shifts at frame 90, after the late sub paints (85),
# outside the sub bbox — the shift must FAIL the region
# proof, not settle unjudged before the child paint.
_rec_late = cr.diagram_mech_record(
    [dict(_node_sub[0], hero=False), _node_sub[1]])


def _provider_node_shifts_late(i):
    fr = _provider_sub(False)(i)
    if i >= 90:
        fr[100:150, 100:300] = 60  # plate band above the sub
    return fr


check("node shifting after last child paint FAILs region",
      ("region", "FAIL")
      in _statuses(_rec_late, _provider_node_shifts_late),
      str(_statuses(_rec_late, _provider_node_shifts_late)))
check("honest non-hero late-sub node PASSes region",
      ("region", "PASS")
      in _statuses(_rec_late, _provider_sub(False)),
      str(_statuses(_rec_late, _provider_sub(False))))


# Earlier settlement coverage restored (CR PR #8 review
# 6425046859): extending the probe to frame 115 must not
# drop the earlier settled sample at frame 69 or the
# intervening frames. A plate band above the sub (outside
# its bbox, so the child proof cannot see it) that changes
# only during frames 60-75 — post frame 39 and extended
# probe 115 match — FAILs the region proof, while the
# honest late sub above still PASSes. A blink that returns
# before the earlier sample (45-55) FAILs too: every
# intervening frame is judged, masks applied.
def _provider_plate_temp(lo, hi):
    def f(i):
        fr = _provider_sub(False)(i)
        if lo <= i <= hi:
            fr[100:150, 100:300] = 60  # band above the sub
        return fr
    return f


check("temporary plate change 60-75 between probes "
      "FAILs region",
      ("region", "FAIL")
      in _statuses(_rec_late, _provider_plate_temp(60, 75)),
      str(_statuses(_rec_late, _provider_plate_temp(60, 75))))
check("temporary plate change before earlier settled "
      "sample FAILs region",
      ("region", "FAIL")
      in _statuses(_rec_late, _provider_plate_temp(45, 55)),
      str(_statuses(_rec_late, _provider_plate_temp(45, 55))))


def _provider_intervening_missing(i):
    return None if i == 70 else _provider_sub(False)(i)


check("unsamplable intervening frame INCOMPLETE, "
      "never a pass",
      ("region", "INCOMPLETE")
      in _statuses(_rec_late, _provider_intervening_missing),
      str(_statuses(_rec_late,
                    _provider_intervening_missing)))

check("sub never painted FAILs child arrival proof",
      ("child", "FAIL") in _statuses(_rec_sub, _provider_no_sub),
      str(_statuses(_rec_sub, _provider_no_sub)))
_rec_sub_no_window = cr.diagram_mech_record(
    [_node_sub[0], {k: v for k, v in _node_sub[1].items()
                    if k != "frames"}])
check("child without frame window INCOMPLETE, never skipped",
      ("child", "INCOMPLETE")
      in _statuses(_rec_sub_no_window, _provider_sub(False)),
      str(_statuses(_rec_sub_no_window,
                    _provider_sub(False))))

# Title/value/icon children (paint with the node; icon
# strokes draw to draw.to): honest stack PASSes every child
# proof; a value changing after reveal FAILs only its own.
_node_stack = [
    {"id": "S1:diagram-node-0", "kind": "diagram-node",
     "hero": True, "bbox": {"x": 100, "y": 100, "w": 200,
                            "h": 100},
     "frames": {"from": 30, "to": 200}},
    {"id": "S1:diagram-node-0-icon", "kind": "icon",
     "parent": "S1:diagram-node-0",
     "bbox": {"x": 175, "y": 104, "w": 50, "h": 18},
     "frames": {"from": 30, "to": 200},
     "draw": {"from": 1.0, "to": 1.7}},
    {"id": "S1:diagram-node-0-title", "kind": "text",
     "role": "diagram-node-title",
     "parent": "S1:diagram-node-0",
     "bbox": {"x": 120, "y": 128, "w": 160, "h": 20},
     "frames": {"from": 30, "to": 200}},
    {"id": "S1:diagram-node-0-value", "kind": "text",
     "role": "diagram-node-value",
     "parent": "S1:diagram-node-0",
     "bbox": {"x": 140, "y": 152, "w": 120, "h": 18},
     "frames": {"from": 30, "to": 200}}]
_rec_stack = cr.diagram_mech_record(_node_stack)


def _provider_stack(value_changes):
    def f(i):
        fr = np.full((360, 640), 30.0)
        if i >= 30:
            a = 1.0 if i >= 39 else (i - 30) / 9
            fr[100:200, 100:300] = 30 + a * 120
            a = 1.0 if i >= 51 else (i - 30) / 21
            fr[104:122, 175:225] = 150 + a * 60
            a = 1.0 if i >= 35 else (i - 30) / 5
            fr[128:148, 120:280] = 150 + a * 80
            fr[152:170, 140:260] = 150 + a * 80
        if value_changes and i >= 120:
            fr[152:170, 140:260] = 90
        return fr
    return f


def _keyed(rec, prov):
    return [(o["check"], o["key"], o["status"])
            for o in cr.evaluate_mech_shot(
                "S1", rec, prov, fps=30, shot_last_frame=200,
                env_w=640, env_h=360)]


check("honest icon+title+value stack PASSes every child proof",
      _keyed(_rec_stack, _provider_stack(False))
      == [("region", "S1:diagram-node-0", "PASS"),
          ("progression", "S1:diagram-node-0", "PASS"),
          ("child", "S1:diagram-node-0-icon", "PASS"),
          ("child", "S1:diagram-node-0-title", "PASS"),
          ("child", "S1:diagram-node-0-value", "PASS")],
      str(_keyed(_rec_stack, _provider_stack(False))))
check("value changing after reveal FAILs only its child proof",
      _keyed(_rec_stack, _provider_stack(True))
      == [("region", "S1:diagram-node-0", "PASS"),
          ("progression", "S1:diagram-node-0", "PASS"),
          ("child", "S1:diagram-node-0-icon", "PASS"),
          ("child", "S1:diagram-node-0-title", "PASS"),
          ("child", "S1:diagram-node-0-value", "FAIL")],
      str(_keyed(_rec_stack, _provider_stack(True))))

# Same-onset child missing: plate arrives, title never paints.
def _provider_stack_no_title(i):
    fr = _provider_stack(False)(i)
    if i >= 30:
        fr[128:148, 120:280] = 150  # plate colour, no title ink
    return fr
check("missing same-onset title FAILs child proof, plate is not evidence",
      ("child", "S1:diagram-node-0-title", "FAIL")
      in _keyed(_rec_stack, _provider_stack_no_title),
      str(_keyed(_rec_stack, _provider_stack_no_title)))
# One-frame change between former 0.5s samples + cumulative drift.
def _provider_sub_blink(i):
    fr = _provider_sub(False)(i)
    if i == 97:
        fr[160:190, 120:280] = 90
    return fr
check("child change between hold samples FAILs",
      ("child", "FAIL") in _statuses(_rec_sub, _provider_sub_blink),
      str(_statuses(_rec_sub, _provider_sub_blink)))
def _provider_sub_drift(i):
    fr = _provider_sub(False)(i)
    if i >= 85:
        fr[160:190, 120:280] = 230 - min(60, (i - 85) * 2)
    return fr
check("cumulative child drift FAILs against settled reference",
      ("child", "FAIL") in _statuses(_rec_sub, _provider_sub_drift),
      str(_statuses(_rec_sub, _provider_sub_drift)))
check("child without end frame INCOMPLETE",
      cr.mech_child_verdict(
          {"bbox": {"x": 0, "y": 0, "w": 10, "h": 10},
           "frames": {"from": 30}}, [], 39,
          _provider_sub(False), fps=30, shot_last_frame=200,
          env_w=640, env_h=360)[0] == "INCOMPLETE")

# Title ink already painted before the plate arrives.
def _provider_early_title(i):
    fr = np.full((360, 640), 30.0)
    fr[132:144, 140:260] = 230  # title ink, from frame 0
    if i >= 30:
        a = 1.0 if i >= 39 else (i - 30) / 9
        plate = 30 + a * 120
        region = fr[100:200, 100:300]
        mask = region < 200
        region[mask] = plate
        fr[104:122, 175:225] = 210 if i >= 51 else 150 + (i-30)/21*60
        fr[152:170, 140:260] = 230 if i >= 35 else 150 + (i-30)/5*80
    return fr
check("title painted before its window FAILs child proof",
      ("child", "S1:diagram-node-0-title", "FAIL")
      in _keyed(_rec_stack, _provider_early_title),
      str(_keyed(_rec_stack, _provider_early_title)))

# CR PR #8: a partial title (first ~40% of settled ink)
# painted from frame 0 passed the >0.5 early-share guard.
# A meaningful connected early-ink component now FAILs;
# an honest reveal and scattered noise pixels PASS.
_title_child = {"bbox": {"x": 120, "y": 128, "w": 160,
                         "h": 20},
                "frames": {"from": 30, "to": 200}}


def _provider_partial_title(mode):
    def f(i):
        fr = np.full((360, 640), 30.0)
        if mode == "partial":
            fr[132:144, 140:188] = 230  # first ~40% of ink
        elif mode == "noise":
            for x in range(140, 260, 16):
                fr[132, x] = 230  # scattered single pixels
        if i >= 30:
            fr[100:200, 100:300] = 150
        if i >= 35:
            fr[132:144, 140:260] = 230  # settled title ink
        return fr
    return f


def _title_verdict(mode):
    return cr.mech_child_verdict(
        _title_child, [], 39, _provider_partial_title(mode),
        fps=30, shot_last_frame=200, env_w=640, env_h=360)


check("partial title ink from frame 0 FAILs child proof",
      _title_verdict("partial")[0] == "FAIL",
      str(_title_verdict("partial")))
check("honest title reveal PASSes child proof",
      _title_verdict("honest")[0] == "PASS",
      str(_title_verdict("honest")))
check("scattered early noise, no component, PASSes",
      _title_verdict("noise")[0] == "PASS",
      str(_title_verdict("noise")))

# CR PR #8 review 6426069946: early title ink at partial
# opacity. Title luma 110 against a pre-reveal background
# of 30 is already visible, though it settles at 230 — the
# old mask (within 25 of the settled value) counted none
# of it. Measured against the pre-reveal background in the
# settled glyph shape it FAILs; a uniform pre-reveal
# background change across the whole bbox (not glyph
# shaped) still PASSes.
def _provider_faint_title(mode):
    def f(i):
        fr = np.full((360, 640), 30.0)
        if mode == "faint":
            fr[132:144, 140:260] = 110  # visible, not settled
        elif mode == "bgshift":
            fr[128:148, 120:280] = 110  # whole bbox, no glyph
        if i >= 30:
            fr[100:200, 100:300] = 150
        if i >= 35:
            fr[132:144, 140:260] = 230  # settled title ink
        return fr
    return f


def _faint_verdict(mode):
    return cr.mech_child_verdict(
        _title_child, [], 39, _provider_faint_title(mode),
        fps=30, shot_last_frame=200, env_w=640, env_h=360)


check("faint early title ink (110 vs bg 30, settles 230) "
      "FAILs child proof",
      _faint_verdict("faint")[0] == "FAIL",
      str(_faint_verdict("faint")))
check("uniform pre-reveal background shift, no glyph, "
      "PASSes child proof",
      _faint_verdict("bgshift")[0] == "PASS",
      str(_faint_verdict("bgshift")))

# CR PR #8 review 6429625073: static background inside
# the child bbox is not premature ink. A bright region
# covering the bbox's left half sits far from its row
# median in the glyph shape (the old mask FAILed it);
# high-frequency photo texture stands off any smooth
# estimate in both directions with no net shift. Both
# PASS; faint ink painted over the same bright region
# still FAILs.
def _provider_static_bg(mode):
    def f(i):
        if mode == "texture":
            fr = np.random.default_rng(1).uniform(
                20, 140, (360, 640))
        else:
            fr = np.full((360, 640), 30.0)
            fr[:, :200] = 110  # bright left half
            if mode == "faint-over-bright":
                fr[132:144, 140:260] = 170
        if i >= 30:
            fr[100:200, 100:300] = 150
        if i >= 35:
            fr[132:144, 140:260] = 230
        return fr
    return f


def _static_verdict(mode):
    return cr.mech_child_verdict(
        _title_child, [], 39, _provider_static_bg(mode),
        fps=30, shot_last_frame=200, env_w=640, env_h=360)


check("static bright region inside bbox PASSes "
      "child proof",
      _static_verdict("bright")[0] == "PASS",
      str(_static_verdict("bright")))
check("static photo texture inside bbox PASSes "
      "child proof",
      _static_verdict("texture")[0] == "PASS",
      str(_static_verdict("texture")))
check("faint ink over static bright region FAILs "
      "child proof",
      _static_verdict("faint-over-bright")[0] == "FAIL",
      str(_static_verdict("faint-over-bright")))

# CR PR #8 review 6430044715: later-painted ink must not
# cancel a premature component. The settled 120x12 title
# block at 230; before reveal only its two-pixel outline
# is painted at 110 over background 30 (512 connected
# early pixels, above the 72px floor) while the interior
# is still background. The region median shift is zero,
# so the old texture guard suppressed the failure and
# the child PASSed. Unpainted interior sits AT the
# background; texture stands off it in both directions.
def _provider_outline_title(i):
    fr = np.full((360, 640), 30.0)
    fr[132:134, 140:260] = 110
    fr[142:144, 140:260] = 110
    fr[132:144, 140:142] = 110
    fr[132:144, 258:260] = 110
    if i >= 30:
        fr[100:200, 100:300] = 150
    if i >= 35:
        fr[132:144, 140:260] = 230
    return fr


def _outline_verdict(provider):
    return cr.mech_child_verdict(
        _title_child, [], 39, provider,
        fps=30, shot_last_frame=200, env_w=640, env_h=360)


check("premature title outline, unpainted interior, "
      "FAILs child proof",
      _outline_verdict(_provider_outline_title)[0]
      == "FAIL",
      str(_outline_verdict(_provider_outline_title)))
# Same case through encoded-frame extraction: the outline
# survives the codec and still FAILs on extracted frames.
with tempfile.TemporaryDirectory() as _td:
    from PIL import Image as _Image
    _frames = Path(_td) / "outline"
    _frames.mkdir()
    for _i in range(201):
        _Image.fromarray(
            _provider_outline_title(_i).astype(
                np.uint8)).save(_frames / f"f{_i:03d}.png")
    _film = Path(_td) / "outline.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-framerate",
         "30", "-i", str(_frames / "f%03d.png"),
         "-c:v", "libx264", "-pix_fmt", "yuv420p",
         str(_film)], check=True, capture_output=True)
    _cache = {}

    def _extracted(i):
        if i not in _cache:
            _png = Path(_td) / f"probe-{i}.png"
            _cache[i] = np.asarray(
                _Image.open(_png).convert("L"),
                dtype=np.float64) if cr.extract_frame_png(
                    str(_film), i, 30, _png) else None
        return _cache[i]

    check("premature title outline FAILs on encoded, "
          "extracted frames",
          _outline_verdict(_extracted)[0] == "FAIL",
          str(_outline_verdict(_extracted)))

# CR PR #8 review 6426069946: plate settlement with no
# late child. A same-onset title does not extend the
# probe (post 39, settled 69); a plate band outside the
# title box changing at frames 45-55 and returning by 69
# must FAIL the region proof — comparing only the 39/69
# endpoints passed it. The static plate PASSes, and an
# unsamplable intervening frame INCOMPLETEs.
_rec_same = cr.diagram_mech_record([
    {"id": "S1:diagram-node-0", "kind": "diagram-node",
     "bbox": {"x": 100, "y": 100, "w": 200, "h": 100},
     "frames": {"from": 30, "to": 200}},
    {"id": "S1:diagram-node-0-title", "kind": "text",
     "role": "diagram-node-title",
     "parent": "S1:diagram-node-0",
     "bbox": {"x": 120, "y": 128, "w": 160, "h": 20},
     "frames": {"from": 30, "to": 200}}])


def _provider_same_onset(band=False, missing=None):
    def f(i):
        if i == missing:
            return None
        fr = np.full((360, 640), 30.0)
        if i >= 30:
            a = 1.0 if i >= 39 else (i - 30) / 9
            fr[100:200, 100:300] = 30 + a * 120
            a = 1.0 if i >= 35 else (i - 30) / 5
            fr[132:144, 140:260] = 150 + a * 80
        if band and 45 <= i <= 55:
            fr[100:128, 100:300] = 60  # above the title box
        return fr
    return f


check("static same-onset plate PASSes region+child",
      _statuses(_rec_same, _provider_same_onset())
      == [("region", "PASS"), ("progression", "PASS"),
          ("child", "PASS")],
      str(_statuses(_rec_same, _provider_same_onset())))
check("transient plate band 45-55, no late child, "
      "FAILs region, child PASSes",
      _statuses(_rec_same, _provider_same_onset(band=True))
      == [("region", "FAIL"), ("progression", "PASS"),
          ("child", "PASS")],
      str(_statuses(_rec_same,
                    _provider_same_onset(band=True))))
check("unsamplable intervening frame, no late child, "
      "INCOMPLETE region",
      ("region", "INCOMPLETE")
      in _statuses(_rec_same,
                   _provider_same_onset(missing=50)),
      str(_statuses(_rec_same,
                    _provider_same_onset(missing=50))))

# CR PR #8 review 6426069946 (additional): shared hold
# frames decoded once. The plate scan walks into the late
# sub's hold and each child walks its whole hold; no frame
# may be requested from the provider twice in one shot,
# however many proofs judge it.
def _counted(rec, prov):
    counts = {}

    def counting(i):
        counts[i] = counts.get(i, 0) + 1
        return prov(i)

    return _statuses(rec, counting), counts


_st, _counts = _counted(_rec_late, _provider_sub(False))
check("late-sub shot requests each frame at most once",
      _st == [("region", "PASS"), ("progression", "PASS"),
              ("child", "PASS")]
      and max(_counts.values()) == 1,
      f"{_st} repeats="
      f"{sorted(k for k, v in _counts.items() if v > 1)[:10]}")
_st, _counts = _counted(_rec_stack, _provider_stack(False))
check("icon+title+value stack requests each frame "
      "at most once",
      all(s == "PASS" for _, s in _st)
      and max(_counts.values()) == 1,
      f"{_st} repeats="
      f"{sorted(k for k, v in _counts.items() if v > 1)[:10]}")

# Rendered-frame evidence (CR finding 1): the same three
# plates encoded as real video files, frames extracted with
# cr.extract_frame_png exactly as section K's _frame_at does,
# judged by diagram_mech_record + evaluate_mech_shot — the
# mask's correspondence with rendered child ink is proven by
# behaviour on rendered frames, not by copied records.
def _rendered_statuses(name, paint):
    from PIL import Image
    with tempfile.TemporaryDirectory() as td:
        frames = Path(td) / name
        frames.mkdir()
        for i in range(201):
            Image.fromarray(
                paint(i).astype(np.uint8)).save(
                    frames / f"f{i:03d}.png")
        out = Path(td) / f"{name}.mp4"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-framerate", "30",
             "-i", str(frames / "f%03d.png"), "-c:v", "libx264",
             "-pix_fmt", "yuv420p", str(out)],
            check=True, capture_output=True)
        cache = {}

        def prov(i):
            if i not in cache:
                png = Path(td) / f"probe-{i}.png"
                cache[i] = np.asarray(
                    Image.open(png).convert("L"),
                    dtype=np.float64) if cr.extract_frame_png(
                        str(out), i, 30, png) else None
            return cache[i]

        return _statuses(cr.diagram_mech_record(_node_sub),
                         prov)


_rendered_honest = _rendered_statuses("honest",
                                      _provider_sub(False))
check("rendered fading plate + late sub PASSes all proofs",
      _rendered_honest
      == [("region", "PASS"), ("progression", "PASS"),
          ("child", "PASS")],
      str(_rendered_honest))
_rendered_early = _rendered_statuses("early",
                                     _provider_plate_early)
check("rendered already-visible plate FAILs despite late ink",
      ("region", "FAIL") in _rendered_early
      and ("child", "PASS") in _rendered_early,
      str(_rendered_early))
_rendered_changing = _rendered_statuses(
    "changing", _provider_sub_changing)
check("rendered sub changing after reveal FAILs child proof",
      _rendered_changing
      == [("region", "PASS"), ("progression", "PASS"),
          ("child", "FAIL")],
      str(_rendered_changing))

# ---------- 2. counter pre-onset ink proof ----------
def _font(size=130):
    from PIL import ImageFont
    for cand in ("/usr/share/fonts/truetype/dejavu/"
                 "DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/"
                 "DejaVuSans.ttf"):
        if Path(cand).exists():
            return ImageFont.truetype(cand, size)
    return ImageFont.load_default()


def _film(tmp, name, text_at):
    from PIL import Image, ImageDraw
    frames = Path(tmp) / name
    frames.mkdir()
    font = _font()
    for i in range(40):  # 4 s at 10 fps
        img = Image.new("RGB", (640, 360), "white")
        text = text_at(i / 10.0)
        if text:
            d = ImageDraw.Draw(img)
            box = d.textbbox((0, 0), text, font=font)
            d.text(((640 - (box[2] - box[0])) / 2,
                    (360 - (box[3] - box[1])) / 2),
                   text, fill="black", font=font)
        img.save(frames / f"f{i:03d}.png")
    out = Path(tmp) / f"{name}.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-framerate", "10",
         "-i", str(frames / "f%03d.png"), "-c:v", "libx264",
         "-pix_fmt", "yuv420p", str(out)],
        check=True, capture_output=True)
    return out


_BBOX = {"x": 64, "y": 90, "w": 512, "h": 180}
# OCR blind: returns nothing before, final at the landing
# deadline (onset+AFTER_OFFSET_S, 0.4 s) — only the ink
# proof can catch the planted zero.
_real_ocr = cf.ocr_numbers


def _judge(tmp, film, onset, final=6.0):
    cf.ocr_numbers = lambda f, t, td, bbox=None: \
        [final] if t >= onset + cf.AFTER_OFFSET_S else []
    try:
        fails = []
        cf._judge_reveal(film, tmp, "S1", "value reveal",
                         0.0, onset, final, _BBOX, fails, 0,
                         bbox_required=True)
        return fails
    finally:
        cf.ocr_numbers = _real_ocr


with tempfile.TemporaryDirectory() as tmp:
    bare0 = _film(tmp, "bare0",
                  lambda t: "6M" if t >= 2.0 else "0")
    fails = _judge(tmp, bare0, 2.0)
    check("planted bare 0 before reveal FAILs on ink "
          "(OCR blind)", any("digit-height ink" in f
                             for f in fails), str(fails))
    clean = _film(tmp, "clean",
                  lambda t: "6M" if t >= 2.0 else "")
    check("clean reveal PASSes ink proof",
          _judge(tmp, clean, 2.0) == [],
          str(_judge(tmp, clean, 2.0)))
    early0 = _film(tmp, "early0",
                   lambda t: "6M" if t >= 0.2 else "0")
    fails = _judge(tmp, early0, 0.2)
    check("early-onset held 0 FAILs (pre-sample runs)",
          bool(fails), str(fails))
    at0 = _film(tmp, "at0",
                lambda t: "6M" if t >= 0.6 else "0")
    fails = _judge(tmp, at0, 0.0)
    check("onset-at-start held 0 FAILs at-onset ink",
          bool(fails), str(fails))
    at_clean = _film(tmp, "atclean", lambda t: "6M")
    check("onset-at-start final present PASSes",
          _judge(tmp, at_clean, 0.0) == [],
          str(_judge(tmp, at_clean, 0.0)))
    # First-anchor leg: bare 0 held before the count.
    leg0 = _film(tmp, "leg0",
                 lambda t: "0" if t < 1.0 else
                 f"{2.90 + (11.65 - 2.90) * min(1, (t - 1) / 2):.2f}")
    cf.ocr_numbers = lambda f, t, td, bbox=None: \
        [2.90 + (11.65 - 2.90) * min(1, (t - 1) / 2)] \
        if t >= 1.0 else []
    try:
        fails = []
        cf._judge_leg(leg0, tmp, "S1", 0.0,
                      {"at": 1.0, "value": 2.90},
                      {"at": 3.0, "value": 11.65},
                      _BBOX, fails, 0, first=True,
                      bbox_required=True)
    finally:
        cf.ocr_numbers = _real_ocr
    check("planted bare 0 before first anchor FAILs on ink",
          any("digit-height ink" in f for f in fails),
          str(fails))
    # Missing bbox with a manifest supplied fails closed.
    fails = []
    cf._judge_reveal(clean, tmp, "S1", "value reveal", 0.0,
                     2.0, 6.0, None, fails, 0,
                     bbox_required=True)
    check("missing value bbox FAILs closed",
          any("no manifest value bbox" in f for f in fails),
          str(fails))
    # Pure ink: background small print is not digit ink.
    pre = [[255] * 200 for _ in range(100)]
    for y in range(40, 52):        # 12px small-print rows
        for x in range(20, 180, 4):
            pre[y][x] = 0
    post = [[255] * 200 for _ in range(100)]
    for y in range(20, 80):        # digit band 60px
        for x in range(80, 95):
            post[y][x] = 0
    ink = cf.ink_digit_presence(pre, post)
    check("background small print is not digit ink",
          ink is not None and not ink["present"], str(ink))
    # E21 r8 honest frames: background ink crossing the
    # value bbox (edge-touching building ink + a wide sign
    # fragment) is present ink but NOT digit-like, so the
    # ink-only leg must not call it a held bare 0.
    pre = [[255] * 480 for _ in range(190)]
    for y in range(0, 170):      # edge-touching outline
        for x in range(215, 282):
            if x < 225 or x > 271 or y > 159:
                pre[y][x] = 0
    for y in range(110, 178):    # wide outline w/h>1.6
        for x in range(300, 414):
            if x < 310 or x > 403 or y < 120 or y > 167:
                pre[y][x] = 0
    post = [[255] * 480 for _ in range(190)]
    for y in range(46, 141):     # digit band 95px
        for x in range(197, 265):
            if x in (197, 264) or y in (46, 140):
                post[y][x] = 0
    ink = cf.ink_digit_presence(pre, post)
    check("background edge/wide ink is not digit-like "
          "(E21 r8)", ink is not None and ink["present"]
          and ink["digit_like"] == [], str(ink))
    check("no post digit band -> inconclusive (None)",
          cf.ink_digit_presence(pre, [[255] * 200
                                      for _ in range(100)])
          is None)

# ---------- 3. final-film face occlusion ----------
_face = {"x": 200, "y": 40, "w": 200, "h": 220, "score": 0.9,
         "landmarks": [(240, 110), (320, 108), (280, 160),
                       (250, 215), (310, 215)]}
_mouth_plate = [{"id": "S1:quote-plate",
                 "bbox": {"x": 180, "y": 200, "w": 240,
                          "h": 60}}]
_eye_plate = [{"id": "S1:headline",
               "bbox": {"x": 180, "y": 90, "w": 240,
                        "h": 50}}]
_clear_plate = [{"id": "S1:caption",
                 "bbox": {"x": 180, "y": 300, "w": 240,
                          "h": 40}}]
check("plate over mouth hits mouth landmark",
      ("mouth", "S1:quote-plate")
      in fg.face_occlusion_hits(_face, _mouth_plate, 640))
check("plate over eyes hits eye landmark",
      any(w == "eye" for w, _ in
          fg.face_occlusion_hits(_face, _eye_plate, 640)))
check("clear plate hits nothing",
      fg.face_occlusion_hits(_face, _clear_plate, 640) == [])
_no_lm = dict(_face, landmarks=[])
check("missing landmarks -> mouth band fallback hits",
      any(w == "mouth-band" for w, _ in
          fg.face_occlusion_hits(_no_lm, _mouth_plate, 640)))
check("glance-size face not judged",
      fg.face_occlusion_hits(
          dict(_face, w=10), _mouth_plate, 640) == [])

with tempfile.TemporaryDirectory() as td:
    tmp = Path(td)
    film = tmp / "film.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f",
                    "lavfi", "-i",
                    "color=c=gray:s=640x360:d=3:r=10",
                    "-c:v", "libx264", str(film)], check=True)
    (tmp / "sl.json").write_text(json.dumps({"shots": [
        {"shot_id": "S1", "template": "PhotoCard",
         "asset_id": "p", "start": 0.0, "end": 3.0}]}))
    (tmp / "pool.json").write_text(json.dumps(
        {"p": {"file": "p.jpg",
               "face": {"x0": 0.3, "y0": 0.1, "x1": 0.62,
                        "y1": 0.72}}}))
    # Manifest env == film size; plate over the mouth,
    # visible the whole shot.
    (tmp / "mf.json").write_text(json.dumps({
        "env": {"width": 640, "height": 360, "fps": 10},
        "shots": [{"shot_id": "S1", "elements": [
            {"id": "S1:quote-plate", "kind": "plate",
             "bbox": {"x": 180, "y": 200, "w": 240, "h": 60},
             "frames": {"from": 0, "to": 30}}]}]}))
    fails, detail = fg.eye_framing_check(
        film, tmp / "sl.json", tmp / "pool.json",
        detector=lambda f: [_face],
        manifest_path=tmp / "mf.json")
    check("planted plate over mouth FAILs final_gates leg",
          any("face_occlusion" in f and "mouth" in f
              for f in fails), str(fails))
    (tmp / "mf.json").write_text(json.dumps({
        "env": {"width": 640, "height": 360, "fps": 10},
        "shots": [{"shot_id": "S1", "elements": [
            {"id": "S1:caption", "kind": "plate",
             "bbox": {"x": 180, "y": 300, "w": 240, "h": 40},
             "frames": {"from": 0, "to": 30}}]}]}))
    fails, _ = fg.eye_framing_check(
        film, tmp / "sl.json", tmp / "pool.json",
        detector=lambda f: [_face],
        manifest_path=tmp / "mf.json")
    check("clear plate PASSes final_gates leg", fails == [],
          str(fails))

# ---------- 4. unexpected-text triage ----------
_flags = [{"shot_id": "S1", "word": "HOUSEKEEPING"},
          {"shot_id": "S2", "word": "TICKETS"}]
_sha = hashlib.sha256(b"film").hexdigest()


def _triage(entries, sha=_sha):
    return {"film_sha256": sha, "entries": entries}


_period = [{"shot_id": "S1", "word": "HOUSEKEEPING",
            "classification": "period-signage",
            "reason": "running head printed on the "
                      "engraving itself"},
           {"shot_id": "S2", "word": "TICKETS",
            "classification": "period-signage",
            "reason": "sign in the period photograph"}]
# Source-photo evidence through the production OCR leg
# (uts.scan_still, the collector main() runs on each flagged
# shot's pool asset), on rendered source photographs — never
# manually populated word sets: matching fixture strings are
# not proof the words appear in a source photo (CR PR #8).
def _source_words_rendered(words_by_shot):
    from PIL import Image, ImageDraw, ImageFont
    out = {}
    with tempfile.TemporaryDirectory() as td:
        for sid, word in words_by_shot.items():
            img = Image.new("RGB", (900, 300), (235, 230, 220))
            d = ImageDraw.Draw(img)
            try:
                font = ImageFont.truetype(
                    "/usr/share/fonts/truetype/dejavu/"
                    "DejaVuSans-Bold.ttf", 72)
            except Exception:
                font = ImageFont.load_default()
            d.text((60, 110), word, fill=(20, 20, 20),
                   font=font)
            photo = Path(td) / (sid + ".png")
            img.save(photo)
            out[sid] = {w for w, c in
                        uts.scan_still(photo).items() if c >= 40.0}
    return out


_source = _source_words_rendered(
    {"S1": "HOUSEKEEPING", "S2": "TICKETS"})
check("source-photo OCR recovers the printed words",
      "HOUSEKEEPING" in _source.get("S1", set())
      and "TICKETS" in _source.get("S2", set()), str(_source))
check("period-signage triage bound to film hash PASSes "
      "with source-photo evidence",
      uts.triage_verdict(_flags, _triage(_period), _sha,
                         source_words=_source)[0]
      == "triaged")
check("period-signage without source evidence BLOCKs "
      "(CR PR #8: classification alone never clears)",
      uts.triage_verdict(_flags, _triage(_period), _sha)[0]
      == "blocked")
check("period-signage absent from source photo BLOCKs",
      uts.triage_verdict(
          _flags, _triage(_period), _sha,
          source_words=_source_words_rendered(
              {"S1": "HOUSEKEEPING", "S2": "PLATFORM"}))[0]
      == "blocked")
check("untriaged flags BLOCK",
      uts.triage_verdict(_flags, None, _sha)[0] == "blocked")
_undeclared = [dict(_period[0]),
               dict(_period[1],
                    classification="undeclared-overlay",
                    reason="our overlay, not declared")]
st, counts = uts.triage_verdict(_flags,
                                _triage(_undeclared), _sha,
                                source_words=_source)
check("undeclared-overlay classification BLOCKs",
      st == "blocked" and counts["undeclared_overlay"] == 1)
check("wrong film hash BLOCKs",
      uts.triage_verdict(_flags,
                         _triage(_period, sha="0" * 64),
                         _sha)[0] == "blocked")
check("stale triage entry BLOCKs",
      uts.triage_verdict(
          _flags,
          _triage(_period + [{"shot_id": "S9",
                              "word": "GHOST",
                              "classification":
                                  "period-signage",
                              "reason": "not a flag"}]),
          _sha)[0] == "blocked")
check("missing reason BLOCKs",
      uts.triage_verdict(
          _flags,
          _triage([dict(_period[0], reason=""),
                   _period[1]]), _sha)[0] == "blocked")
check("no flags triages clean without a record",
      uts.triage_verdict([], None, _sha)[0] == "triaged")

# final_gates mapping: rc4 -> blocking FAIL under require;
# rc0 + TRIAGE triaged -> PASS.
with tempfile.TemporaryDirectory() as td:
    tmp = Path(td)
    (tmp / "manifest.json").write_text(json.dumps(
        {"shots": [{"shot_id": "S1", "elements": []}]}))
    (tmp / "shotlist.json").write_text(
        json.dumps({"shots": []}))
    (tmp / "pool.json").write_text(
        json.dumps({"assets": {}}))
    stills = tmp / "stills"
    stills.mkdir()
    (stills / "S1.png").write_bytes(b"png")
    args = types.SimpleNamespace(
        narration_stem=None, bed_stem=None,
        text_scan_manifest=str(tmp / "manifest.json"),
        text_scan_shotlist=str(tmp / "shotlist.json"),
        text_scan_pool=str(tmp / "pool.json"),
        text_scan_stills_dir=str(stills),
        text_scan_max_stills=12,
        text_scan_triage=str(tmp / "text-triage.json"))
    seen = {}

    def runner_blocked(cmd):
        seen["cmd"] = cmd
        return 4, ("unexpected-text scan: 1 shots scanned, "
                   "2 undeclared words flagged\n"
                   "TRIAGE blocked: flags=2 untriaged=2\n")

    res = fg.run_advisory_checks(args, "spec.json",
                                 runner=runner_blocked,
                                 film="final.mp4",
                                 film_sha256=_sha)
    scan = res[1]
    check("scan invoked with require-triage + film hash",
          "--require-triage" in seen["cmd"]
          and _sha in seen["cmd"]
          and "--triage" in seen["cmd"], str(seen["cmd"]))
    check("triage-blocked scan is blocking FAIL",
          scan["verdict"] == "FAIL" and scan.get("blocking")
          and len(fg.advisory_blocking_fails(
              res, require=True)) >= 1, str(scan))
    check("blocking FAIL advisory without require",
          fg.advisory_blocking_fails(
              [scan], require=False) == [])

    def runner_triaged(cmd):
        return 0, ("unexpected-text scan: 1 shots scanned, "
                   "2 undeclared words flagged\n"
                   "TRIAGE triaged: flags=2 "
                   "period-signage=2\n")

    res = fg.run_advisory_checks(args, "spec.json",
                                 runner=runner_triaged,
                                 film="final.mp4",
                                 film_sha256=_sha)
    check("all-period-signage triage PASSes advisory leg",
          res[1]["verdict"] == "PASS", str(res[1]))

# CI wiring: absence in CI is a failure.
_ci = (HERE.parents[2] / ".github" / "workflows"
       / "ci.yml").read_text()
check("suite wired into CI",
      "audit_mech_negative_tests" in _ci)
# Render-path wiring is in the code, not just the tests.
_rc = (HERE / "render_chunks.py").read_text()
check("render path forwards eye-manifest + triage",
      "--eye-manifest" in _rc
      and "--text-scan-triage" in _rc)

print(f"\naudit_mech: {N[0] - len(FAILURES)}/{N[0]} PASS"
      + (f" FAILURES={FAILURES}" if FAILURES else ""))
raise SystemExit(1 if FAILURES else 0)
