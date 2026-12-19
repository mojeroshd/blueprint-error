#!/usr/bin/env python3
"""Negative tests for check_render section K — the lab
template-fix programme's rendered mech proofs (fix-design v2
A8 region proof, A12 progression proof, A1 magnitude probe,
A2 displaced-label association) — plus section J's expected-
span cases (lib-2.15: the string's own ink, not its bbox;
the E14_04 NumberCard2 false positive and its tampered
over-long control, at the end of main()).

The decision logic in check_render.evaluate_mech_shot is pure
over a frame-provider callable, so these tests drive it with
FAKE frames: numpy arrays synthesized per scenario (blank
plate, partial bar, full bar). No real render is involved;
each case asserts the exact outcome status the implementation
emits for the relevant check/key.

Scenarios:
  * absent -> present element ......... region PASS, progression PASS
  * element already final at pre ...... region FAIL
  * element never arrives ............. region FAIL
  * shot-boundary element ............. region PROOF-BY-RECORD
  * overlapping pair .................. proven as one GROUP (PASS)
  * no-delta element .................. PROOF-BY-RECORD (no-delta)
  * state dump at intermediate sample . progression FAIL
  * magnitude: correct value PASS; a bar painted to the OTHER
    element's length (swapped value) ... magnitude FAIL
  * displaced label + leader, unambiguous ... label PASS
  * displaced label without leader .... label FAIL
  * displaced label, rival in tolerance label FAIL
  * draw window < 3 frames ............ progression EXEMPT

Usage: python3 tools/labfix_check_render_negative_tests.py
(exit 0 = all pass). Needs numpy + PIL on the path (the same
deps check_render itself imports).
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "check_render", HERE / "check_render.py")
cr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cr)

W = H = 200
FPS = 10
BG = 100.0
INK = 220.0


def frame_with_bar(bbox, length_px):
    """A 200x200 plate (BG) with a horizontal bar of INK painted
    inside bbox from its left edge for length_px (0 = absent)."""
    img = np.full((H, W), BG, dtype=np.float64)
    if length_px > 0:
        x0, y0 = int(bbox["x"]), int(bbox["y"])
        img[y0:int(bbox["y"] + bbox["h"]),
            x0:x0 + int(length_px)] = INK
    return img


def provider(frames):
    return lambda local: frames.get(local)


def el(key, bbox, draw, *, anchor=1.0, value=None, axis=None,
       label_bbox=None, label_frames=None, leader=False):
    return {"key": key, "role": "bar", "cue": "c1", "anchor": "x",
            "anchor_onset_s": anchor, "reveal": [draw[0] / FPS, draw[1] / FPS],
            "draw_frames": list(draw), "bbox": bbox, "value": value,
            "axis": axis, "label_bbox": label_bbox,
            "label_frames": label_frames, "leader": leader}


def outcome(outcomes, check, key=None):
    hits = [o for o in outcomes if o["check"] == check
            and (key is None or o["key"] == key)]
    return hits[0] if hits else None


def main() -> int:
    failures = []

    def expect(name, cond, detail=""):
        print(("PASS " if cond else "FAIL ") + name
              + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            failures.append(name)

    bbox = {"x": 20, "y": 80, "w": 100, "h": 40}
    axis_x = {"min": 0.0, "max": 100.0, "px_from": 20.0,
              "px_to": 120.0, "orientation": "x"}

    # --- absent -> present, proper progression, correct magnitude
    e = el("a", bbox, [10, 30], value=50.0, axis=axis_x)
    frames = {9: frame_with_bar(bbox, 0),
              12: frame_with_bar(bbox, 25),
              20: frame_with_bar(bbox, 25),
              30: frame_with_bar(bbox, 50),
              # every intervening frame post->settled is
              # judged (CR PR #8 review 6426069946)
              31: frame_with_bar(bbox, 50),
              32: frame_with_bar(bbox, 50),
              33: frame_with_bar(bbox, 50),
              34: frame_with_bar(bbox, 50),
              40: frame_with_bar(bbox, 0)}
    ocs = cr.evaluate_mech_shot("LAB1_01", {"elements": [e]},
                                provider(frames), fps=FPS,
                                shot_last_frame=40, env_w=W, env_h=H)
    r = outcome(ocs, "region", "a")
    expect("region: absent->present PASSes",
           r and r["status"] == "PASS", str(ocs))
    p = outcome(ocs, "progression", "a")
    expect("progression: strict intermediate at anchor+0.15s PASSes",
           p and p["status"] == "PASS", str(ocs))
    m = outcome(ocs, "magnitude", "a")
    expect("magnitude: painted extent == recorded value PASSes",
           m and m["status"] == "PASS", str(ocs))

    # --- already final at the pre-sample -> region FAIL
    frames_full = {f: frame_with_bar(bbox, 50)
                   for f in (9, 12, 20, 30, 31, 32, 33, 34)}
    frames_full[40] = frame_with_bar(bbox, 0)  # faded end frame
    ocs = cr.evaluate_mech_shot("LAB1_01", {"elements": [e]},
                                provider(frames_full), fps=FPS,
                                shot_last_frame=40, env_w=W, env_h=H)
    r = outcome(ocs, "region", "a")
    expect("region: element already final at pre FAILs",
           r and r["status"] == "FAIL", str(ocs))

    # --- never arrives -> region FAIL
    frames_blank = {f: frame_with_bar(bbox, 0)
                    for f in (9, 12, 20, 30, 31, 32, 33, 34)}
    frames_blank[40] = frame_with_bar(bbox, 50)  # end frame differs
    ocs = cr.evaluate_mech_shot("LAB1_01", {"elements": [e]},
                                provider(frames_blank), fps=FPS,
                                shot_last_frame=40, env_w=W, env_h=H)
    r = outcome(ocs, "region", "a")
    expect("region: element that never arrives FAILs",
           r and r["status"] == "FAIL", str(ocs))

    # --- shot-boundary element -> PROOF-BY-RECORD
    e_b = el("b", bbox, [0, 20], anchor=0.0)
    frames_b = {10: frame_with_bar(bbox, 25),
                20: frame_with_bar(bbox, 50),
                30: frame_with_bar(bbox, 50)}
    ocs = cr.evaluate_mech_shot("LAB1_01", {"elements": [e_b]},
                                provider(frames_b), fps=FPS,
                                shot_last_frame=30, env_w=W, env_h=H)
    r = outcome(ocs, "region", "b")
    expect("region: shot-boundary element is PROOF-BY-RECORD",
           r and r["status"] == "PROOF-BY-RECORD"
           and "shot-boundary" in r["line"], str(ocs))

    # --- overlapping pair proven as a group
    b1 = {"x": 20, "y": 80, "w": 100, "h": 40}
    b2 = {"x": 30, "y": 85, "w": 100, "h": 40}
    g1 = el("g1", b1, [10, 30])
    g2 = el("g2", b2, [10, 30])

    def group_frame(painted):
        img = np.full((H, W), BG, dtype=np.float64)
        if painted:
            for b in (b1, b2):
                img[int(b["y"]):int(b["y"] + b["h"]),
                    int(b["x"]):int(b["x"] + 50)] = INK
        return img

    def group_frame_partial():
        img = np.full((H, W), BG, dtype=np.float64)
        for b in (b1, b2):
            img[int(b["y"]):int(b["y"] + b["h"]),
                int(b["x"]):int(b["x"] + 25)] = INK
        return img

    frames_g = {9: group_frame(False), 12: group_frame_partial(),
                20: group_frame_partial(), 30: group_frame(True),
                31: group_frame(True), 32: group_frame(True),
                33: group_frame(True), 34: group_frame(True),
                40: group_frame(False)}
    ocs = cr.evaluate_mech_shot("LAB1_01", {"elements": [g1, g2]},
                                provider(frames_g), fps=FPS,
                                shot_last_frame=40, env_w=W, env_h=H)
    regions = [o for o in ocs if o["check"] == "region"]
    expect("group: overlapping pair proven as ONE group, PASS",
           len(regions) == 1 and regions[0]["status"] == "PASS"
           and "group [g1+g2]" in regions[0]["line"], str(ocs))

    # --- no-delta element -> PROOF-BY-RECORD (no-delta)
    # A static region is observably identical to "already final
    # at pre"; the record separates them — this element is in
    # the A5 marker class (value == 0), whose painted state is
    # delta-free by construction, so it discharges by record
    # where the value-carrying static bar above FAILs.
    e_nd = el("nd", bbox, [10, 30], value=0.0)
    uni = np.full((H, W), BG, dtype=np.float64)
    frames_uni = {f: uni.copy() for f in (9, 12, 20, 30, 31, 32, 33, 34)}
    frames_uni[40] = frame_with_bar(bbox, 50)  # end frame differs
    ocs = cr.evaluate_mech_shot("LAB1_01", {"elements": [e_nd]},
                                provider(frames_uni), fps=FPS,
                                shot_last_frame=40, env_w=W, env_h=H)
    r = outcome(ocs, "region", "nd")
    expect("region: no-delta element is PROOF-BY-RECORD (no-delta)",
           r and r["status"] == "PROOF-BY-RECORD"
           and "no-delta" in r["line"], str(ocs))
    p = outcome(ocs, "progression", "nd")
    expect("progression: no-delta element discharged by record",
           p and p["status"] == "PROOF-BY-RECORD", str(ocs))

    # --- state dump: full state at the intermediate sample
    e_d = el("d", bbox, [10, 40], anchor=1.0)
    frames_d = {9: frame_with_bar(bbox, 0),
                12: frame_with_bar(bbox, 50),
                25: frame_with_bar(bbox, 50),
                40: frame_with_bar(bbox, 50),
                41: frame_with_bar(bbox, 50),
                42: frame_with_bar(bbox, 50),
                43: frame_with_bar(bbox, 50),
                44: frame_with_bar(bbox, 50),
                50: frame_with_bar(bbox, 0)}
    ocs = cr.evaluate_mech_shot("LAB1_01", {"elements": [e_d]},
                                provider(frames_d), fps=FPS,
                                shot_last_frame=50, env_w=W, env_h=H)
    r = outcome(ocs, "region", "d")
    p = outcome(ocs, "progression", "d")
    expect("progression: state dump FAILs (region itself PASSes)",
           r and r["status"] == "PASS"
           and p and p["status"] == "FAIL", str(ocs))

    # --- magnitude: bar painted to the OTHER element's length
    e_s = el("s", bbox, [10, 30], value=25.0, axis=axis_x)
    frames_s = {9: frame_with_bar(bbox, 0),
                12: frame_with_bar(bbox, 40),
                20: frame_with_bar(bbox, 40),
                30: frame_with_bar(bbox, 75),
                31: frame_with_bar(bbox, 75),
                32: frame_with_bar(bbox, 75),
                33: frame_with_bar(bbox, 75),
                34: frame_with_bar(bbox, 75),
                40: frame_with_bar(bbox, 25)}
    ocs = cr.evaluate_mech_shot("LAB1_01", {"elements": [e_s]},
                                provider(frames_s), fps=FPS,
                                shot_last_frame=40, env_w=W, env_h=H)
    m = outcome(ocs, "magnitude", "s")
    expect("magnitude: swapped value (bar at 75, record 25) FAILs",
           m and m["status"] == "FAIL", str(ocs))

    # --- settled/moving boundary: element ends 1 frame before
    # the cut -> no settled hold -> magnitude INCOMPLETE
    # (fail-closed; the old `or e_end` sampled the fade).
    e_late = el("late", bbox, [10, 39], value=50.0, axis=axis_x)
    frames_late = {9: frame_with_bar(bbox, 0),
                   12: frame_with_bar(bbox, 25),
                   39: frame_with_bar(bbox, 50),
                   40: frame_with_bar(bbox, 50)}
    ocs = cr.evaluate_mech_shot("LAB1_01", {"elements": [e_late]},
                                provider(frames_late), fps=FPS,
                                shot_last_frame=40, env_w=W, env_h=H)
    m = outcome(ocs, "magnitude", "late")
    expect("magnitude: no settled hold before fade INCOMPLETEs",
           m and m["status"] == "INCOMPLETE", str(ocs))
    # boundary pass: ends exactly 7 frames before cut -> settled
    # frame exists (last-6) and magnitude judges it.
    e_edge = el("edge", bbox, [10, 33], value=50.0, axis=axis_x)
    frames_edge = {9: frame_with_bar(bbox, 0),
                   12: frame_with_bar(bbox, 25),
                   33: frame_with_bar(bbox, 50),
                   34: frame_with_bar(bbox, 50),
                   40: frame_with_bar(bbox, 0)}
    ocs = cr.evaluate_mech_shot("LAB1_01", {"elements": [e_edge]},
                                provider(frames_edge), fps=FPS,
                                shot_last_frame=40, env_w=W, env_h=H)
    m = outcome(ocs, "magnitude", "edge")
    expect("magnitude: settled frame at boundary PASSes",
           m and m["status"] == "PASS", str(ocs))

    # --- displaced labels
    lb = {"x": 120, "y": 80, "w": 50, "h": 20}
    eb = {"x": 20, "y": 80, "w": 60, "h": 40}
    e_ok = el("ok", eb, [10, 30], label_bbox=lb, leader=True)
    ocs = cr.evaluate_mech_shot("LAB1_01", {"elements": [e_ok]},
                                provider(frames), fps=FPS,
                                shot_last_frame=40, env_w=W, env_h=H)
    lab = outcome(ocs, "label", "ok")
    expect("label: displaced + leader + unambiguous PASSes",
           lab and lab["status"] == "PASS", str(ocs))

    e_nl = el("nl", eb, [10, 30], label_bbox=lb, leader=False)
    ocs = cr.evaluate_mech_shot("LAB1_01", {"elements": [e_nl]},
                                provider(frames), fps=FPS,
                                shot_last_frame=40, env_w=W, env_h=H)
    lab = outcome(ocs, "label", "nl")
    expect("label: displaced without leader FAILs",
           lab and lab["status"] == "FAIL", str(ocs))

    rival = el("rv", {"x": 150, "y": 85, "w": 40, "h": 30}, [10, 30])
    e_am = el("am", eb, [10, 30], label_bbox=lb, leader=True)
    ocs = cr.evaluate_mech_shot("LAB1_01", {"elements": [e_am, rival]},
                                provider(frames), fps=FPS,
                                shot_last_frame=40, env_w=W, env_h=H)
    lab = outcome(ocs, "label", "am")
    expect("label: displaced + rival within tolerance FAILs (ambiguous)",
           lab and lab["status"] == "FAIL"
           and "ambiguous" in lab["line"], str(ocs))

    # --- window < 3 frames: progression EXEMPT
    e_w = el("w", bbox, [10, 11])
    frames_w = {9: frame_with_bar(bbox, 0),
                11: frame_with_bar(bbox, 50),
                12: frame_with_bar(bbox, 50),
                13: frame_with_bar(bbox, 50),
                14: frame_with_bar(bbox, 50),
                15: frame_with_bar(bbox, 50),
                21: frame_with_bar(bbox, 50)}
    ocs = cr.evaluate_mech_shot("LAB1_01", {"elements": [e_w]},
                                provider(frames_w), fps=FPS,
                                shot_last_frame=21, env_w=W, env_h=H)
    p = outcome(ocs, "progression", "w")
    expect("progression: window < 3 frames is EXEMPT",
           p and p["status"] == "EXEMPT", str(ocs))

    # --- missing frames: INCOMPLETE, never a pass
    ocs = cr.evaluate_mech_shot("LAB1_01", {"elements": [e]},
                                provider({}), fps=FPS,
                                shot_last_frame=40, env_w=W, env_h=H)
    r = outcome(ocs, "region", "a")
    expect("region: unsamplable frames are INCOMPLETE",
           r and r["status"] == "INCOMPLETE", str(ocs))

    # --- check_id derivation carries section K
    cid = cr.derive_check_id(
        "mech region proof LAB1_01 element a: FAIL — x")
    expect("derive_check_id: mech region line maps to K",
           cid == "K:LAB1_01:mech_region", cid)

    # --- section J: expected span is the string's own ink
    # (lib-2.15; the E14 Gate 5 smoke false positive, proven
    # both directions on the real smoke segment SegA.mp4,
    # sha b8efc209…). NumberCard2 sizes a count-up's value
    # box to the count's WIDEST enumerated string, so the
    # final value can ink far less than its box. The cases
    # below use the real E14_04 element (playfair900, 150px,
    # bbox w 942.79) and the checker's real rendered span
    # (762px) from that segment.
    import json as _json
    _metrics = _json.loads(
        (HERE.parent / "src" / "font-metrics.json").read_text())
    _face = _metrics["playfair900"]
    _fs = 150
    _min_frac = 0.88
    _rendered = 762.0
    _bbox_w = 942.79

    def _box_derived(text):
        adv_last = _face["widths"][text[-1]]
        bearings = (_face["ink"][text[0]][0]
                    + (adv_last - _face["ink"][text[-1]][1]))
        return _bbox_w / 1.05 - bearings / 1000.0 * _fs

    _final = "$41,340,181"
    _exp = cr.text_ink_expected_px(_final, _face, _fs)
    expect("J ink: E14_04 final string's own ink is ~770px, "
           "not the ~886px its box derives",
           abs(_exp - 770.1) < 1.0
           and abs(_box_derived(_final) - 885.7) < 1.0,
           f"own={_exp:.1f} box={_box_derived(_final):.1f}")
    expect("J ink: NumberCard2 narrow-digit final inks < 0.88 "
           "of its widest-string box yet PASSes (E14_04)",
           _rendered < _min_frac * _box_derived(_final)
           and _rendered >= _min_frac * _exp,
           f"rendered={_rendered:.0f} own={_exp:.1f} "
           f"box={_box_derived(_final):.1f}")
    _wide = cr.text_ink_expected_px("$88,888,888", _face, _fs)
    expect("J ink: the count's widest enumerated string inks "
           "wider than the final value (why the box is wider)",
           _wide > _exp, f"wide={_wide:.1f} final={_exp:.1f}")
    _long = cr.text_ink_expected_px("$41,340,181,000",
                                    _face, _fs)
    expect("J ink: over-long line still FAILs (tampered "
           "E14_04 value $41,340,181,000)",
           abs(_long - 1114.7) < 1.0
           and _rendered < _min_frac * _long,
           f"long={_long:.1f} rendered={_rendered:.0f}")

    print(f"{'ALL PASS' if not failures else 'FAILURES: ' + ', '.join(failures)}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
