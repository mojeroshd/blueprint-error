#!/usr/bin/env python3
"""FROZEN FORMAT v1 — appearance audit + deterministic text checks.

Two layers, both fail-closed:
  A) Manifest checks (no pixels): every text element named in the shot
     list exists in the render-log manifest with a valid frame window;
     text boxes never overlap another text box while both are visible;
     text sits inside the frame's safe margins; fonts are at or above
     the template minimums; text over a photo carries a plate where the
     template requires one. Early-detection additions (2026-11-23): a
     plate never covers text it does not back (the E7 caption plate on
     the credit's glyphs), and every plate carries identifiable
     content — paired by containment or by element id — whose onset
     the plate may not precede by more than gates.plate_max_lead_s
     (the E7 NumberCard empty plate).
  B) Pixel probe (rendered samples): for every element of every sampled
     shot, one frame at a RULE-CHOSEN timestamp is extracted from the
     rendered file and its box region must show real content (variance /
     brightness thresholds per kind). This proves the element actually
     reached the screen — the E6 -02 failure mode (designed elements
     that never appeared) cannot pass silently.
     Root-fix build (2026-11-23): the probe timestamp is chosen per
     element kind, replacing the universal mid-element sample that
     let E1's short empty-plate windows escape (the probe landed
     inside the plate's span but the emptiness was at its start):
     plates and texts probe at element START + gates.probe_start_
     offset_s (an empty plate is empty exactly there); a statement
     text probes at its completion (last word/group onset + the
     layout tail) — mid-reveal it is legitimately partial; a chart
     probes at its complete state (draw end); band and path keep a
     mid-window probe because sections D and I own their proofs and
     their designed start state is legitimately partial.
  C) Black-screen gate (iteration -02): for every sampled shot, the
     shot's MIDPOINT frame is measured whole-frame. A shot with no
     real-image element (photo/doc/map in the manifest) whose midpoint
     is near-black (mean luma < gates.blackscreen_mean_max AND stddev
     < gates.blackscreen_std_max) FAILS — the -01 samples carried a
     textured matte that blackdetect could not see (01:15-01:18 empty),
     and the owner reads every matte text shot as a black screen. The
     structural fix lives in the validator (real backings required);
     this gate is the pixel backstop and reports every shot's stats.
  D) Highlight proof (iteration -05; draw-on in -06): for every
     sampled DocPage shot with a band element, frames inside the band
     window are checked for pixel evidence of the band: the band's
     SCREEN rect at that frame (base rect scaled about the zoom
     centre by the baked spring's progress over the LANDING window)
     must be measurably WARMER (mean R-B) than the strips just above
     and below it — the gold tint's signature. The -04 samples
     carried no band on the focus shots at all and the owner saw no
     highlight anywhere; a designed-but-invisible band now fails
     closed. Iteration -06: the band DRAWS ON over its recorded
     window, so the proof is two-sided — EARLY in the draw the
     not-yet-drawn part of the rect must still be COLD (a complete
     rectangle appearing at once fails), and AFTER the draw
     completes the full rect must be WARM.
  F) Credit legibility at the end state (iteration -06): the -06
     trade-off lets the push-in end state pass beneath the credit's
     plate. For every sampled DocPage shot whose end-state footprint
     overlaps the credit rect, a frame inside the final hold is
     measured inside the credit box: the plate must still read as a
     dark plate carrying glyphs (mean luma at or below
     gates.credit_endstate_max_mean_luma, stddev at or above
     gates.credit_endstate_min_std). A washed-out credit fails
     closed — the -02 failure mode, now guarded on pixels instead
     of by shrinking the document.
  G) DocPage content floor (format v2.0): at the landed frame, the
     visible page region's ink fraction (dark-print coverage) must
     clear gates.docpage_min_ink_frac — a near-blank page (wrong
     crop, blank leaf, washed-out scan) fails closed.
  I) MapShot route registration + visibility (format v2.0): the
     travelling coin's measured gold centroid must sit within
     gates.map_registration_max_drift_px_at_1080 of the position
     the manifest's camera record predicts (an unglued route
     drifts by the camera travel and fails), and sampled points
     along the drawn route must show the line's warm signature on
     at least gates.map_line_min_on_line_frac of samples.
  J) Single-line text completeness (library v2.5): for every
     sampled single-line text element (labels, values, titles,
     credits — statement lines excluded: their words legitimately
     reveal over time and word-sync owns them), one frame inside
     the element's final hold is cropped to its box and the
     rendered ink's horizontal span is compared with the width
     the text's ink occupies: the manifest's measured width
     (bbox.w / width_safety_factor) minus the end glyphs' side
     bearings from the production fonts' own glyph bounds, so a
     wide-bearing string ("11") is judged by its ink, not its
     advance. A line whose last word
     wrapped onto a clipped second line — E9's "the Fed's gold
     count" rendering as "the Fed's gold" under v2.4 — shows an
     ink span far short of the text's width and FAILS. This is
     the render-level catch for the clipped-line class: it reads
     the rendered pixels against the source text, so it fires
     whatever the measurement chain believed.
     FAIL-CLOSED COVERAGE (v2.6, red-team F1/F4): an element is
     judged only when every glyph of its text has metrics in
     its face (the ink tables now bake the punctuation the
     production fonts carry — ™ • † ′ ″ − and kin). An element
     touching a glyph the pinned fonts do not carry (‡ ‰, or
     Greek in a Playfair face, whose metrics hold zero Greek
     glyphs) is UNJUDGEABLE: a failure line, exit 1 — never a
     silent skip. Before v2.6 such elements vanished from the
     count and a clipped line ending in ™ passed.
  A additions (format v2.0): the banded-landing test — a banded
     DocPage's band end rect, reconstructed with the renderer's
     exact formula, must sit fully inside the frame's safe
     margins; the plate-hug gate — every hug-class plate's
     padding around its text must sit inside
     [gates.plate_pad_min_px_at_1080, gates.plate_pad_max_px_at_1080]
     (the chart scaffold's data-panel plate is excluded by id);
     the MapShot glue record — a path element must carry
     map-space points and the map element a camera record.
  K) Mech proofs (lab template-fix programme, fix-design v2
     A8/A12/A1/A2): for every sampled chart element carrying a
     "mech" record, the element's registered bbox region must
     move from not-final to final between the last frame before
     its draw window and the first frame at/after its end
     (labels included), judged against a settled frame; an
     element opening at the shot's first frame, and an element
     whose final state is pixel-identical to its pre-state,
     discharge as named PROOF-BY-RECORD outcomes, never silent
     passes; non-separable elements are proven as their minimal
     overlapping group. An intermediate frame inside the window
     (one at anchor onset + 0.15 s when that falls inside) must
     show a strict intermediate state — an element already
     final there is a state dump and FAILs. The painted extent
     at the settled frame, converted through the axis scale,
     must match the recorded value (magnitude probe), and a
     label displaced from its element must carry a leader /
     colour match with no rival element inside the association
     tolerance. A proof whose frames cannot be sampled is
     INCOMPLETE, never a pass. Shots without mech records are
     untouched. Diagram nodes carry no mech record (audit
     2026-12-15: planted static nodes passed unseen), so
     section K synthesizes the same region/progression proof
     from each diagram-node element's own manifest frames +
     bbox (diagram_mech_record): the node region must be
     absent/static before its onset frame and change across
     its fade window; a node already final before its onset
     FAILs, an unsamplable frame is INCOMPLETE, and a node
     opening at frame 0 has no pre-frame to prove absence
     from — INCOMPLETE, never proof-by-record.
  E) Photo motion floor (iteration -05): for every sampled
     PhotoFull/PhotoCard shot, the photo element's recorded camera
     path must clear gates.photo_min_camera_path with at least
     gates.photo_min_scale_travel of scale travel. Pixel frame-diff
     was measured and rejected as the gate: on the -04 file the coin
     shot's diff measured HIGH (35) while reading as frozen — diff
     tracks texture, not the composition travel a viewer perceives.

Usage:
  python3 tools/check_render.py --shotlist S.json --manifest M.json \
      [--segments segments.json]   # enables the pixel probe
segments.json: [{"video": path, "fps": 30, "shots": [{"shot_id": ...,
"start_frame": int}, ...]}, ...]  (start_frame = shot start inside file)

Outcome model (post-E8 fix build, shora synthesis decision 2): every
run resolves to one of PASS / FAIL / ADJUDICATED / NOT_APPLICABLE /
BLOCKED (required evidence missing) / ERROR (the checker itself
malfunctioned — unreadable input, extraction failure; never reported
as a content FAIL). --adjudications FILE takes a JSON list of
pre-registered entries {check_id, artifact_sha256, episode, reason,
recorded_on}: a failing line whose check_id, artifact hash and
episode match an entry recorded on or before the run date reports as
ADJUDICATED — visible in the report, counted separately, never as
PASS, and it does not fail the run. An entry bound to a different
artifact does not apply (fail closed, with a loud note).
PRE-REGISTRATION IS PROVEN, NOT ASSERTED (v2.6, red-team B2): the
register must be a git-committed file, clean as run; and the
entry's introducing commit must be an ancestor-or-equal of the
artifact's first appearance (for a segment artifact: of the
artifact hash's first citation in the packet's own records).
Ordering is by commit ancestry only — neither wall-clock nor
git commit dates are proof inputs (v2.11 Batch 17, CP-2). A
register fabricated after a FAIL — uncommitted, or committed
afterwards — does not apply, however it is dated. See
adjudication_proof(). check_id
format: "<section>:<shot_id>:<metric>", e.g. "I:E8_52:map_visibility"
or "A:E8_09:plate_lead" — derived from the failure line's own
section, shot and metric (see derive_check_id). --outcomes-out FILE
writes the machine-readable outcomes JSON (per-section outcome +
counts + adjudicated lines with register ids) for the join path.
Exit code: 0 when no FAIL/BLOCKED/ERROR; 1 otherwise.

Plate-lead convention (post-E8 fix build, addendum part 2): a plate
fades in over PLATE_FADE_FRAMES (5) frames; an element's lead is
measured from the plate's FULL-OPACITY frame
(frames.from + PLATE_FADE_FRAMES) to the element's own onset —
per element, never to the minimum onset of the plate's elements.
The onsets are manifest-derived (frames / wordTimes / groupTimes);
the plate's full-opacity frame is a manifest fact too (the renderer
draws the recorded 5-frame fade deterministically). Section A's
pixel probes do not resolve per-element timing, so this gate is
honestly manifest-derived, not pixel-proven.
"""
import argparse
import datetime
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image

TEXT_KINDS = {"text", "credit"}
# The section-B probe criteria live ONLY in the
# deliverable spec's probe_rules group (Batch 15 H8(4)
# moved them there; v2.11 Batch 16, Class P, deleted the
# module-level PROBE_RULES copy this file used to fall
# back to — the mutation sweep proved a spec missing the
# group, or one kind of it, was silently judged by the
# code copy forever after. The shared loader now
# requires the group and every kind, so a spec reaching
# this file always carries the full rule set.)

CHART_TEMPLATES = {"MoneyFlow", "BarChart", "LineChart", "DualLineChart", "WaterfallChart",
                   "SlopeChart", "AreaCompare", "ShareDonut", "TimeBreakdown",
                   "UnitGrid", "TimelineChart", "AnimatedLineChart",
                   # Lab successors (layout.mjs CHART_TEMPLATES):
                   # missing here, TimelineChart2 fell through to
                   # the +0.5s centre probe and failed its designed
                   # pre-reveal state (E21 round 3).
                   "MoneyFlow2", "DualLineChart2", "TimelineChart2",
                   "ShareDonut2", "UnitGrid2", "SlopeChart2",
                   "TimeBreakdown2", "WaterfallChart2"}

# Plates fade in over this many frames (the renderer's only plate
# animation): templates.tsx elOpacity interpolates over
# [frames.from, frames.from + fadeIn] with fadeIn = 5, so a plate
# reaches full opacity at frames.from + PLATE_FADE_FRAMES. Plate
# lead is measured to that full-opacity frame — the same
# convention tools/window_gates.py applies (post-E8 fix build;
# see module docstring).
PLATE_FADE_FRAMES = 5

_SHOT_RE = re.compile(r"\b([A-Za-z]+\d+_\d+|B\d+_C\d+)\b")

_PIXEL_ORACLE = None


def _pixel_oracle():
    """Batch 5's pixel oracle, loaded by sibling path (the
    validator/word-sync precedent: the tools are standalone
    scripts, not a package). Section D measures through it —
    it is the only band measurement left in this checker
    (v2.11 Batch 7, Class H)."""
    global _PIXEL_ORACLE
    if _PIXEL_ORACLE is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "pixel_oracle", Path(__file__).with_name("pixel_oracle.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _PIXEL_ORACLE = mod
    return _PIXEL_ORACLE


def _eff_zoom(el):
    """The camera the RENDERER follows (Batch 15, H17/§H
    F8-extension): templates.tsx prefers doc.cam — when a
    cam record is present its `to` state and land_s ARE
    the end state, and the legacy zoom record is only the
    fallback. Sections A, F and G assert against this one
    effective value, so the gate and the renderer can no
    longer disagree about where the page lands."""
    if not isinstance(el, dict):
        return None
    zoom = el.get("zoom")
    cam = el.get("cam")
    if isinstance(cam, dict) \
            and isinstance(cam.get("to"), dict):
        to = cam["to"]
        eff = {"z": to.get("z"), "cx": to.get("cx"),
               "cy": to.get("cy"),
               "land_s": cam.get("land_s")}
        if eff["land_s"] is None and isinstance(zoom, dict):
            eff["land_s"] = zoom.get("land_s")
        if all(isinstance(eff[k], (int, float))
               for k in ("z", "cx", "cy")):
            return eff
    return zoom


def _metric_slug(line):
    words = re.sub(r"[^a-z0-9 ]", " ", line.lower()).split()
    return "_".join(words[:3]) or "check"


def derive_check_id(line):
    """The failure identity of one failure line:
    "<section>:<shot_id>:<metric>" — section letter, the shot the
    line names, and the metric, all taken from the line's own
    structure (every failure line names its section's subject and
    metric in its leading phrase)."""
    m = _SHOT_RE.search(line)
    shot = m.group(1) if m else "*"
    low = line.lower()
    if "map visibility" in low:
        return f"I:{shot}:map_visibility"
    if "map registration" in low:
        return f"I:{shot}:map_registration"
    if "plate-lead gate" in low:
        return f"A:{shot}:plate_lead"
    if "plate padding" in low:
        return f"A:{shot}:plate_hug"
    if "no identifiable content" in low:
        return f"A:{shot}:plate_content"
    if "plate covers foreign text" in low:
        return f"A:{shot}:plate_foreign_text"
    if "black-screen gate" in low:
        return f"C:{shot}:black_screen"
    if "highlight proof" in low:
        return f"D:{shot}:highlight"
    if "photo motion gate" in low:
        return f"E:{shot}:photo_motion"
    if "credit end-state proof" in low:
        return f"F:{shot}:credit_endstate"
    if "docpage content floor" in low:
        return f"G:{shot}:docpage_content_floor"
    if "text completeness" in low:
        return f"J:{shot}:text_completeness"
    if "mech region proof" in low:
        return f"K:{shot}:mech_region"
    if "mech progression proof" in low:
        return f"K:{shot}:mech_progression"
    if "mech magnitude probe" in low:
        return f"K:{shot}:mech_magnitude"
    if "mech label association" in low:
        return f"K:{shot}:mech_label_association"
    if "centre-content gate" in low:
        return f"H:{shot}:centre_content"
    if low.startswith("probe "):
        return f"B:{shot}:pixel_probe"
    if low.startswith("manifest shot set"):
        return "A:*:shot_set"
    # generic fallback: section A unless the line names a probe, the
    # metric is the slug of the line's leading phrase after the id.
    rest = line[m.end():] if m else line
    return f"A:{shot}:{_metric_slug(rest)}"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_frame_png(video, frame_no, fps, png):
    """Write exactly frame `frame_no` of `video` to `png`
    (one PNG), in ONE seeked pass (programme item a).

    The form this replaces decoded from frame 0 under
    select=eq(n\\,N) for every probe — O(N) per frame, the
    measured 0.689 s/frame against the render's own 0.130.
    Here ffmpeg input-seeks to half a frame before
    frame_no - 1 and decodes two frames: with accurate seek
    the decoder drops frames before the seek point, so the
    first emitted frame is frame_no - 1 and the second —
    the one kept — is frame_no itself. The half-frame
    offset keeps the seek point strictly inside frame
    frame_no - 2's interval, so float rounding of the
    timestamp can never push the first emitted frame to
    frame_no (an off-by-one the parity tests in
    gate5_speed_tests.py check on real film, frame by
    frame, against the select form). `-vsync 0` is load-
    bearing, not decorative: without it the image2 output
    applies CFR timestamp alignment and can DUPLICATE the
    first emitted frame to fill the gap between the seek
    point and that frame's pts — on E13's film (timescale
    90000, scenecut keyframes) the seek for frame 17000
    emitted frame 16999 twice and the kept "second" frame
    was 16999, proven by framemd5 pts; with `-vsync 0` the
    emission is the decoder's own 1:1 sequence (16999,
    17000, …) and the extraction is byte-identical to the
    select form at every probed depth. Returns True when
    the PNG exists and is non-empty; callers keep their
    own failure handling (raise vs UNDETERMINED),
    unchanged."""
    png = Path(png)
    if frame_no <= 0:
        proc = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(video),
             "-vsync", "0", "-frames:v", "1", str(png)],
            stdin=subprocess.DEVNULL, capture_output=True)
        return proc.returncode == 0 and png.is_file() \
            and png.stat().st_size > 0
    ss = max(0.0, (frame_no - 1.5) / float(fps))
    pat = png.with_name(png.stem + "-%d" + png.suffix)
    proc = subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-ss", f"{ss:.6f}",
         "-i", str(video), "-vsync", "0", "-frames:v", "2",
         str(pat)],
        stdin=subprocess.DEVNULL, capture_output=True)
    first = png.with_name(png.stem + "-1" + png.suffix)
    second = png.with_name(png.stem + "-2" + png.suffix)
    ok = proc.returncode == 0 and second.is_file() \
        and second.stat().st_size > 0
    if ok:
        os.replace(second, png)
    for extra in (first, second):
        try:
            extra.unlink()
        except OSError:
            pass
    return ok and png.is_file()


def probe_frame(el, fps, gates):
    """The rule-chosen probe timestamp for one element (shot-local
    frame). See the section B note in the module docstring."""
    fr, to = el["frames"]["from"], el["frames"]["to"]
    off = int(round(gates.get("probe_start_offset_s", 0.35) * fps))
    if el.get("role") == "statement" and (el.get("wordTimes") or el.get("groupTimes")):
        times = el.get("wordTimes") or el.get("groupTimes")
        done = int(round((max(w["at"] for w in times) + 0.25) * fps))
        return min(to - 1, max(fr, done + 3))
    if el["kind"] == "chart":
        return max(fr, to - 1 - off)
    if el["kind"] in ("band", "path"):
        return (fr + to) // 2
    if to - fr <= off:
        return (fr + to) // 2
    return min(to - 1, fr + off)


def overlap(a, b):
    x = max(0.0, min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"]))
    y = max(0.0, min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"]))
    return x * y


# ---- K) mech proofs (lab template-fix programme, fix-design v2
# A8/A12/A1/A2) ----
# A chart element may carry a "mech" record (see build_manifest):
# per-element cue/anchor binding, draw window, final bbox, value +
# axis scale, and label placement. Section K proves on RENDERED
# PIXELS what the record claims: the element's region moves from
# not-final to final (A8), passes through a strict intermediate
# state (A12), paints an extent matching its value through the
# axis scale (A1 magnitude probe), and keeps any displaced label
# verifiably associated (A2). Records absent -> the section is a
# clean no-op, so pre-mechanism renders are unaffected.
#
# Threshold calibration (grayscale 0-255 mean-abs-diff over the
# element's bbox region): the spec's own pixel deltas are the
# band proof's highlight_min_warmth_delta = 6.0 (a real painted
# change must clear it) and section J's per-pixel ink threshold
# 22.0. A settled region re-extracted from the same encoded
# render differs by ~0 (identical frame) to ~1 (neighbouring
# encoded frame of a static state), so the settled ceiling sits
# well under the spec's 6.0 change floor; the arrived floor IS
# that 6.0 — a region change smaller than the smallest delta the
# spec elsewhere calls a painted change is not an arrival.
MECH_REGION_SETTLED_MAD = 2.0
MECH_REGION_ARRIVED_MAD = 6.0
MECH_MAGNITUDE_RTOL = 0.02   # of the axis range (A1)
MECH_INK_THRESHOLD = 22.0    # per-pixel |value - background| (section J's ink delta)
MECH_LABEL_ASSOC_TOL_PX = 24  # A2 association tolerance
MECH_LABEL_TOUCH_GAP_PX = 2   # gap at or under this still reads as touching
MECH_GROUP_OVERLAP_FRAC = 0.5  # of the smaller bbox area (A8 grouping)
# Diagram child ink (title/sub/value/icon) is masked out of the
# node region proof, so each child is proven separately on its
# own pixels: text fades in over 5 frames (templates.tsx TextEl
# elOpacity default), icon opacity over 3 with strokes drawing
# until el.draw.to. Settlement is sampled across the child's
# whole hold at this step (CR finding 4: masked ink that changed
# after its reveal passed every check).
MECH_CHILD_TEXT_FADE_FRAMES = 5
MECH_CHILD_ICON_FADE_FRAMES = 3
MECH_CHILD_SAMPLE_STEP_S = 0.5


def _bbox_gap(a, b):
    """Chebyshev gap between two bboxes in px: 0 when they
    intersect or touch."""
    dx = max(0.0, max(a["x"] - (b["x"] + b["w"]),
                      b["x"] - (a["x"] + a["w"])))
    dy = max(0.0, max(a["y"] - (b["y"] + b["h"]),
                      b["y"] - (a["y"] + a["h"])))
    return max(dx, dy)


def _union_bbox(boxes):
    x0 = min(b["x"] for b in boxes)
    y0 = min(b["y"] for b in boxes)
    x1 = max(b["x"] + b["w"] for b in boxes)
    y1 = max(b["y"] + b["h"] for b in boxes)
    return {"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0}


def mech_groups(elements):
    """A8 grouping: elements whose bboxes overlap another mech
    element's bbox by > MECH_GROUP_OVERLAP_FRAC of the smaller
    area are not separable on pixels and are proven as their
    minimal separable GROUP. Returns a list of element lists
    (singletons for separable elements), in input order."""
    n = len(elements)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(n):
        for j in range(i + 1, n):
            a, b = elements[i]["bbox"], elements[j]["bbox"]
            smaller = min(a["w"] * a["h"], b["w"] * b["h"])
            if smaller > 0 and overlap(a, b) > MECH_GROUP_OVERLAP_FRAC * smaller:
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[ri] = rj
    groups, order = {}, []
    for i in range(n):
        r = find(i)
        if r not in groups:
            groups[r] = []
            order.append(r)
        groups[r].append(elements[i])
    return [groups[r] for r in order]


def _region_crop(frame, bbox, env_w, env_h):
    """The bbox region of a frame (2D array), scaling manifest
    env pixels to the frame's own size as sections B-J do."""
    ih, iw = frame.shape[:2]
    kx, ky = iw / env_w, ih / env_h
    x0, y0 = int(bbox["x"] * kx), int(bbox["y"] * ky)
    x1 = max(x0 + 1, int((bbox["x"] + bbox["w"]) * kx))
    y1 = max(y0 + 1, int((bbox["y"] + bbox["h"]) * ky))
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(iw, x1), min(ih, y1)
    if x1 <= x0 or y1 <= y0:
        return None
    return frame[y0:y1, x0:x1]


def _sibling_keep_mask(shape, bbox, mask, frame_shape,
                       env_w, env_h):
    """Keep-mask over a bbox crop with sibling bboxes (env
    px) excluded: sibling ink inside the crop is not this
    element's evidence (CR28). Shared by region_mad and
    the mech-child early-ink proof."""
    keep = np.ones(shape[:2], bool)
    ih, iw = frame_shape[:2]
    kx, ky = iw / env_w, ih / env_h
    ox, oy = int(bbox["x"] * kx), int(bbox["y"] * ky)
    for m in mask or []:
        x0, y0 = int(m["x"] * kx) - ox, int(m["y"] * ky) - oy
        keep[max(0, y0):max(0, int((m["y"] + m["h"]) * ky) - oy),
             max(0, x0):max(0, int((m["x"] + m["w"]) * kx) - ox)] = False
    return keep


def _masked_crop_mad(crop_a, shape_a, crop_b, bbox, mask,
                     env_w, env_h):
    """region_mad over already-cropped regions: the shared
    single-pass proofs retain only these regional references,
    never whole decoded frames (CR PR #8 review 6426069946:
    decode shared hold frames once)."""
    if crop_a is None or crop_b is None \
            or crop_a.shape != crop_b.shape:
        return None
    d = np.abs(crop_a - crop_b)
    if mask:
        keep = _sibling_keep_mask(d.shape, bbox, mask,
                                  shape_a, env_w, env_h)
        if not keep.any():
            return None
        d = d[keep]
    return float(np.mean(d))


def _crop_ref(frame, bbox, env_w, env_h):
    """(regional crop copy, frame shape) or (None, shape):
    the only per-frame reference a proof retains."""
    if frame is None:
        return None, None
    crop = _region_crop(frame, bbox, env_w, env_h)
    return (None if crop is None else crop.copy()), frame.shape


def region_mad(frame_a, frame_b, bbox, env_w, env_h, mask=None):
    """Mean abs pixel difference between two frames inside a
    bbox region, or None when either frame/region is unusable.
    `mask` bboxes (env px) are excluded: a diagram node's own
    child ink is not node-onset evidence (CR28)."""
    if frame_a is None or frame_b is None:
        return None
    ra = _region_crop(frame_a, bbox, env_w, env_h)
    rb = _region_crop(frame_b, bbox, env_w, env_h)
    return _masked_crop_mad(ra, frame_a.shape, rb, bbox,
                            mask, env_w, env_h)


def _largest_component(ink, dilate_x=3):
    """(count, (y0, y1, x0, x1) bbox or None) of the
    largest connected component of a boolean ink mask,
    counted in original ink pixels. Horizontal dilation
    by `dilate_x` px first, so the letters of one painted
    word (glyph gaps of a few px) form one component
    while scattered noise pixels stay singletons. Pure
    numpy + union-find (no scipy/cv2)."""
    if ink is None or not ink.any():
        return 0, None
    dilated = ink.copy()
    for dx in range(1, dilate_x + 1):
        dilated[:, dx:] |= ink[:, :-dx]
        dilated[:, :-dx] |= ink[:, dx:]
    ys, xs = np.nonzero(dilated)
    index = {(int(y), int(x)): i
             for i, (y, x) in enumerate(zip(ys, xs))}
    parent = list(range(len(ys)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, (y, x) in enumerate(zip(ys, xs)):
        for dy, dx in ((0, 1), (1, -1), (1, 0), (1, 1)):
            j = index.get((int(y) + dy, int(x) + dx))
            if j is not None:
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[ri] = rj
    counts = {}
    boxes = {}
    iys, ixs = np.nonzero(ink)
    for y, x in zip(iys, ixs):
        root = find(index[(int(y), int(x))])
        counts[root] = counts.get(root, 0) + 1
        box = boxes.get(root)
        if box is None:
            boxes[root] = [int(y), int(y) + 1,
                           int(x), int(x) + 1]
        else:
            box[0] = min(box[0], int(y))
            box[1] = max(box[1], int(y) + 1)
            box[2] = min(box[2], int(x))
            box[3] = max(box[3], int(x) + 1)
    if not counts:
        return 0, None
    root = max(counts, key=counts.get)
    return counts[root], tuple(boxes[root])


def _largest_ink_component(ink, dilate_x=3):
    return _largest_component(ink, dilate_x)[0]


def edge_band_mean(frame, band_frac=0.04):
    """Mean luma of the frame's outer edge band (visual
    edge-flash defect measurement — NOT flash-safety, which
    the owner closed; a one-frame bright/dark edge spike is
    a rendering defect a PASS record hid)."""
    h, w = frame.shape[:2]
    by, bx = max(1, int(h * band_frac)), max(1, int(w * band_frac))
    band = np.concatenate([
        frame[:by].ravel(), frame[-by:].ravel(),
        frame[:, :bx].ravel(), frame[:, -bx:].ravel()])
    return float(band.mean())


def edge_flash_verdict(prev_mean, mid_mean, next_mean,
                       spike=25.0):
    """'flash' when the middle frame's edge band spikes
    away from BOTH neighbours by >= spike luma and returns
    (single-frame edge defect); 'ok' otherwise. A sustained
    change (cut/transition) is not a flash."""
    if abs(mid_mean - prev_mean) >= spike and \
            abs(mid_mean - next_mean) >= spike and \
            abs(next_mean - prev_mean) < spike:
        return "flash"
    return "ok"


def mech_settled_frame(post_f, shot_last_frame, fps):
    """Settled-sample frame for the A8 region proof: post + 1s,
    capped before the element's 5-frame fade-out
    (templates.tsx elOpacity) — sampling the shot's last frame
    measures the transition, not element motion (a milestone
    arriving 0.4s before the cut read post->settled MAD 70,
    E21 round 3). None when no frame remains after post: no
    settled hold exists to judge (INCOMPLETE, never a pass)."""
    settled = min(shot_last_frame - 6, post_f + int(round(fps)))
    return settled if settled > post_f else None

def mech_region_verdict(pre_post_mad, post_settled_mad,
                        delta_free_by_construction=False):
    """A8's region decision from the two measured MADs:
    'pass' (arrived and settled), 'no_delta', 'fail', or
    'incomplete' (a delta too small to call an arrival yet too
    large to call settled — the proof cannot judge it).
    A static region (pre == post == settled on pixels) is
    observably ONE thing with two opposite meanings: an element
    already final at its pre-sample (or one that never arrives)
    must FAIL, while an element whose final state is
    pixel-identical to its pre-state BY CONSTRUCTION must
    discharge by record (A8). Pixels cannot separate them, so
    the record must: delta-free construction is declared when
    every element of the group is in the A5 marker class
    (value == 0 — the absence marker, whose painted state does
    not change with its window) or carries a zero-length draw
    window (from == to — no draw animation exists). Any other
    static region FAILs."""
    if pre_post_mad is None or post_settled_mad is None:
        return "incomplete"
    if pre_post_mad <= MECH_REGION_SETTLED_MAD \
            and post_settled_mad <= MECH_REGION_SETTLED_MAD:
        return "no_delta" if delta_free_by_construction else "fail"
    if pre_post_mad >= MECH_REGION_ARRIVED_MAD:
        return "pass" if post_settled_mad <= MECH_REGION_SETTLED_MAD \
            else "fail"
    return "incomplete"


def mech_progression_verdict(mid_pre_mad, mid_post_mad):
    """A12: an intermediate frame is a strict intermediate state
    when it differs from BOTH the pre frame and the post frame
    by more than the settled threshold. mid_pre_mad may be None
    (shot-boundary start: no pre frame exists) — the post side
    alone then carries the judgement."""
    if mid_post_mad is None:
        return "incomplete"
    if mid_post_mad <= MECH_REGION_SETTLED_MAD:
        return "fail"  # already final inside the window: state dump
    if mid_pre_mad is not None \
            and mid_pre_mad <= MECH_REGION_SETTLED_MAD:
        return "fail"  # still absent inside the window
    return "pass"


def mech_magnitude_estimate(frame, bbox, axis, env_w, env_h):
    """A1 magnitude probe: (value_est, None) or (None, reason).
    The painted extent along the axis orientation inside the
    bbox — the span between the first and last ink rows/columns
    (ink = pixel differing from the region's border/background
    sample by > MECH_INK_THRESHOLD) — converted through the
    axis scale exactly as the design prescribes:
    value_est = min + (ink_span_px / (px_to - px_from)) *
    (max - min), with ink_span_px in manifest env pixels."""
    if frame is None or axis is None:
        return None, "no settled frame to measure"
    region = _region_crop(frame, bbox, env_w, env_h)
    if region is None:
        return None, "element bbox crops to no pixels"
    # Background sample: the ring of frame pixels just OUTSIDE
    # the bbox (the plate the element paints onto). A border
    # sample inside the bbox is unusable — a bar that touches
    # its bbox edge (the normal case) makes the border mostly
    # ink, and the "background" becomes the bar itself.
    ih_f, iw_f = frame.shape[:2]
    kx_f, ky_f = iw_f / env_w, ih_f / env_h
    rx0, ry0 = int(bbox["x"] * kx_f), int(bbox["y"] * ky_f)
    rx1 = max(rx0 + 1, int((bbox["x"] + bbox["w"]) * kx_f))
    ry1 = max(ry0 + 1, int((bbox["y"] + bbox["h"]) * ky_f))
    pad = 4
    ox0, oy0 = max(0, rx0 - pad), max(0, ry0 - pad)
    ox1, oy1 = min(iw_f, rx1 + pad), min(ih_f, ry1 + pad)
    outer = frame[oy0:oy1, ox0:ox1]
    ring_mask = np.ones(outer.shape, dtype=bool)
    ring_mask[ry0 - oy0:ry1 - oy0, rx0 - ox0:rx1 - ox0] = False
    if ring_mask.any():
        bg = float(np.median(outer[ring_mask]))
    else:
        border = np.concatenate([region[0, :], region[-1, :],
                                 region[:, 0], region[:, -1]])
        bg = float(np.median(border))
    ink = np.abs(region - bg) > MECH_INK_THRESHOLD
    if not ink.any():
        return None, "no ink found inside the element bbox"
    if float(ink.mean()) >= 0.99:
        return None, ("the bbox is inked edge-to-edge (solid fill) "
                      "— the ink span cannot encode a value")
    ih, iw = frame.shape[:2]
    if axis.get("orientation") == "y":
        rows = np.nonzero(ink.any(axis=1))[0]
        span_px = float(rows[-1] - rows[0] + 1) / (ih / env_h)
    else:
        cols = np.nonzero(ink.any(axis=0))[0]
        span_px = float(cols[-1] - cols[0] + 1) / (iw / env_w)
    scale_px = float(axis["px_to"]) - float(axis["px_from"])
    if scale_px == 0:
        return None, "axis pixel scale is degenerate (px_to == px_from)"
    est = float(axis["min"]) + (span_px / scale_px) * \
        (float(axis["max"]) - float(axis["min"]))
    return est, None


def mech_label_association(el, elements):
    """A2 displaced-label association: (status, reason) with
    status 'attached' (label touches its element — not
    displaced), 'pass' (displaced but leader-associated and
    unambiguous), or 'fail'."""
    lb = el.get("label_bbox")
    if not lb:
        return "attached", "no label recorded"
    if _bbox_gap(el["bbox"], lb) <= MECH_LABEL_TOUCH_GAP_PX:
        return "attached", "label touches its element"
    if not el.get("leader"):
        return "fail", ("label is displaced from its element and "
                        "carries no leader line / colour match")
    for other in elements:
        if other is el:
            continue
        if _bbox_gap(other["bbox"], lb) <= MECH_LABEL_ASSOC_TOL_PX:
            return "fail", (f"label is displaced and ambiguous: "
                            f"element {other.get('key')!r} lies within "
                            f"the {MECH_LABEL_ASSOC_TOL_PX}px association "
                            f"tolerance of the label")
    return "pass", "displaced label has a leader and no rival element"


def _mech_window(el):
    """(start_frame, end_frame) shot-relative: the draw window,
    extended to the label's last frame when the label lands
    later (A8: post-sample is at/after the element's end,
    labels included)."""
    df = el.get("draw_frames") or [0, 0]
    start, end = int(df[0]), int(df[1])
    lf = el.get("label_frames")
    if lf:
        end = max(end, int(lf[1]))
    return start, end


def text_ink_expected_px(text, face, font_size):
    """Section J's expected ink span for a displayed string:
    its advance width minus the first glyph's left bearing
    and the last glyph's right bearing, from the pinned
    font metrics — the string's OWN ink, never its element
    bbox. A count-up's box is sized to the count's widest
    enumerated string (NumberCard2, R8-F4), so its final
    value legitimately inks less than its box; judging the
    final value against the box width false-fails
    narrow-digit finals (lib-2.15: E14_04 "$41,340,181"
    inks 770px against an 886px box-derived expectation —
    86.9% < the 0.88 floor — on a frame-verified complete
    render). Pure: the caller has already failed closed on
    any glyph missing from the face's tables."""
    adv_total = sum(face["widths"][ch] for ch in text)
    adv_last = face["widths"][text[-1]]
    bearings = (face["ink"][text[0]][0]
                + (adv_last - face["ink"][text[-1]][1]))
    return (adv_total - bearings) / 1000.0 * font_size


def child_ink_fraction(frame, bbox, env_w, env_h, mask=None):
    """Share of the child bbox whose pixels differ from the
    surrounding plate colour (median of the ring just outside
    the bbox) by > 25 luma, sibling ink excluded. A missing
    child leaves the bbox at plate colour (~0); painted
    text/icon ink stands off the plate. This is what stops
    the parent plate's own arrival counting as child ink.
    None when the region/ring is unusable."""
    if frame is None:
        return None
    ih, iw = frame.shape[:2]
    kx, ky = iw / env_w, ih / env_h
    x0, y0 = int(bbox["x"] * kx), int(bbox["y"] * ky)
    x1 = max(x0 + 1, int((bbox["x"] + bbox["w"]) * kx))
    y1 = max(y0 + 1, int((bbox["y"] + bbox["h"]) * ky))
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(iw, x1), min(ih, y1)
    if x1 <= x0 or y1 <= y0:
        return None
    pad = max(2, int(round(4 * kx)))
    ox0, oy0 = max(0, x0 - pad), max(0, y0 - pad)
    ox1, oy1 = min(iw, x1 + pad), min(ih, y1 + pad)
    outer = frame[oy0:oy1, ox0:ox1]
    ring = np.ones(outer.shape[:2], bool)
    ring[y0 - oy0:y1 - oy0, x0 - ox0:x1 - ox0] = False
    if not ring.any():
        return None
    plate = float(np.median(outer[ring]))
    inside = frame[y0:y1, x0:x1]
    keep = np.ones(inside.shape[:2], bool)
    for m in mask or []:
        mx0 = int(m["x"] * kx) - x0
        my0 = int(m["y"] * ky) - y0
        keep[max(0, my0):max(0, int((m["y"] + m["h"]) * ky) - y0),
             max(0, mx0):max(0, int((m["x"] + m["w"]) * kx) - x0)] = False
    if not keep.any():
        return None
    return float(np.mean(np.abs(inside[keep] - plate) > 25))


def _local_bg(pre_crop, bg_mask, axis):
    """Background estimate along one axis: each line's
    known (non-ink) pre-reveal pixels linearly
    interpolated across the ink gaps, nearest value
    extrapolated at the ends. (estimate, available):
    lines with no known pixel are unavailable, never
    guessed. A static background — gradient, band, or a
    bright region whose edge crosses the bbox — is
    reproduced by the row or the column estimate; ink
    painted over it stands off both."""
    moved = np.moveaxis(pre_crop, axis, -1)
    known = np.moveaxis(bg_mask, axis, -1)
    est = np.zeros(moved.shape, dtype=np.float64)
    avail = np.zeros(moved.shape, bool)
    lines = moved.reshape(-1, moved.shape[-1])
    klines = known.reshape(-1, known.shape[-1])
    elines = est.reshape(-1, est.shape[-1])
    alines = avail.reshape(-1, avail.shape[-1])
    xs = np.arange(moved.shape[-1], dtype=np.float64)
    for i in range(lines.shape[0]):
        k = klines[i]
        if not k.any():
            continue
        elines[i] = np.interp(xs, xs[k], lines[i][k])
        alines[i] = True
    return (np.moveaxis(est, -1, axis),
            np.moveaxis(avail, -1, axis))


def _early_ink_mask(pre_crop, set_crop, ink_mask, keep_mask):
    """(mask, bg, settled_mask): settled-ink pixels
    already visible in the pre-reveal frame. Two ways
    ink can be early: already at its settled value
    (settled_mask), or already standing off the
    pre-reveal background in the settled glyph shape at
    partial opacity (CR PR #8 review 6426069946: title
    luma 110 against background 30 settling at 230 is
    visible ink the settled-value mask counted as
    absent).

    The background is estimated LOCALLY from the
    pre-reveal non-ink pixels — row-wise and column-wise
    interpolation across the glyph gaps — and contrast
    must stand off every available estimate, toward the
    settled value without overshooting it. The former
    per-row median flagged static background inside the
    bbox as premature ink (CR PR #8 review 6429625073):
    a bright region covering the left half of the bbox
    sits >25 luma from its row median in exactly the
    glyph shape, although nothing was painted. The
    column estimate reproduces that background, so it
    is not early ink; a uniform background change
    across the whole bbox is reproduced by both. `bg`
    (the mean of the available estimates) is returned
    for the caller's median-shift guard against
    high-frequency background texture, whose pixels
    stand off any smooth estimate in both directions
    with no net shift toward the settled value."""
    settled = ink_mask & (np.abs(pre_crop - set_crop) <= 25)
    bg_mask = keep_mask & ~ink_mask
    if bg_mask.any():
        fallback = float(np.median(pre_crop[bg_mask]))
    else:
        fallback = float(np.median(pre_crop))
    estimates = []
    contrast = np.ones(pre_crop.shape, bool)
    any_model = np.zeros(pre_crop.shape, bool)
    for axis in (1, 0):
        est, avail = _local_bg(pre_crop, bg_mask, axis)
        estimates.append((est, avail))
        any_model |= avail
        toward = (pre_crop - est) * (set_crop - est) > 0
        overshoot = np.abs(pre_crop - est) \
            > np.abs(set_crop - est) + 25
        contrast &= ~avail | (
            (np.abs(pre_crop - est) > 25)
            & toward & ~overshoot)
    bg_sum = np.zeros(pre_crop.shape, dtype=np.float64)
    bg_n = np.zeros(pre_crop.shape, dtype=np.float64)
    for est, avail in estimates:
        bg_sum += np.where(avail, est, 0.0)
        bg_n += avail
    bg = np.where(bg_n > 0, bg_sum / np.maximum(bg_n, 1),
                  fallback)
    if not any_model.all():
        # No local estimate at all (ink covers every row
        # and column of the crop): fall back to the
        # global non-ink median for those pixels.
        toward = (pre_crop - fallback) \
            * (set_crop - fallback) > 0
        contrast &= any_model | (
            (np.abs(pre_crop - fallback) > 25) & toward)
    return settled | (ink_mask & contrast), bg, settled


class _MechChildProof:
    """Reveal + settlement proof for one masked diagram child
    (title/sub/value/icon), on the child's own bbox pixels with
    sibling ink excluded, fed frame by frame so a shot's
    decoded frames are shared by every active proof and only
    regional crops are retained (CR PR #8 review 6426069946).

    Arrival: the pre-reveal frame must differ from the first
    settled-hold frame — ink already final before its window,
    or never painted, FAILs. Settlement: every frame of the
    hold is judged against the previous frame and the settled
    reference — ink that changes after its reveal FAILs.
    Sampling starts only once BOTH the child's own paint
    (fade / icon draw) and the node plate/dial animation have
    completed, so neither the child's reveal nor the node's
    settle is measured as motion (the false-fail the mask
    fixed). No samplable hold, no pre-reveal frame, or an
    unsamplable frame is INCOMPLETE, never a pass: absence
    of the check is a failure."""

    def __init__(self, child, sibling_bboxes, node_end, *,
                 fps, shot_last_frame, env_w, env_h):
        self.siblings = sibling_bboxes
        self.env_w, self.env_h = env_w, env_h
        self.result = None
        self.decision_frames = set()
        self.bbox = child.get("bbox")
        fr = child.get("frames") or {}
        if not self.bbox or fr.get("from") is None \
                or fr.get("to") is None:
            self.result = ("INCOMPLETE",
                           "child carries no bbox/frame "
                           "window in the manifest; its ink "
                           "cannot be proven on pixels")
            return
        self.start = int(fr["from"])
        if self.start <= 0:
            self.result = ("INCOMPLETE",
                           f"child window opens at frame "
                           f"{self.start}; no pre-reveal frame "
                           f"exists to prove its ink absent "
                           f"before its reveal")
            return
        if child.get("kind") == "icon":
            reveal_end = self.start + MECH_CHILD_ICON_FADE_FRAMES
            if child.get("draw_to_s") is not None:
                reveal_end = max(
                    reveal_end,
                    math.ceil(float(child["draw_to_s"]) * fps))
        else:
            reveal_end = self.start + MECH_CHILD_TEXT_FADE_FRAMES
        self.hold_start = max(reveal_end, node_end)
        child_to = int(fr["to"])
        # Cap before the 5-frame fade-out (elOpacity), as the
        # node settled sample caps before the shot's fade-out.
        self.hold_end = min(child_to, shot_last_frame + 1) - 6
        if self.hold_end <= self.hold_start:
            self.result = ("INCOMPLETE",
                           f"no settled hold to sample "
                           f"(child reveal completes "
                           f"{reveal_end}, node settles "
                           f"{node_end}, hold ends "
                           f"{self.hold_end} before fade-out)")
            return
        self.decision_frames = {self.start - 1, self.hold_start}
        self._pre = (None, None)    # (crop, frame shape)
        self._first = (None, None)
        self._pre_missing = self._first_missing = False
        self._ink = None
        self._prev = (None, None)
        self._prev_f = None
        self._worst = 0.0
        self._arrival = None
        # Decision frames of other proofs that fall inside
        # this hold: buffered as regional crops when decoded,
        # judged in frame order, never decoded twice.
        self._buffer = {}

    @property
    def _potential_range(self):
        if not self.decision_frames:
            return range(0)
        return range(self.hold_start + 1, self.hold_end + 1)

    @property
    def buffered_frames(self):
        if self.result is not None:
            return set()
        return set(self._buffer)

    @property
    def range_frames(self):
        """Hold frames still to decode after the decision
        frames; empty once the proof has a result. Buffered
        frames are judged from their crops, not re-decoded."""
        if self.result is not None:
            return range(0)
        return [f for f in self._potential_range
                if f not in self._buffer]

    def feed_decision(self, frame_no, frame):
        if frame_no in self._potential_range:
            crop, shape = _crop_ref(frame, self.bbox,
                                    self.env_w, self.env_h)
            self._buffer[frame_no] = (crop, shape,
                                      frame is None)
        if frame_no not in self.decision_frames:
            return
        if frame_no == self.start - 1:
            self._pre_missing = frame is None
            self._pre = _crop_ref(frame, self.bbox,
                                  self.env_w, self.env_h)
        elif frame_no == self.hold_start:
            self._first_missing = frame is None
            self._first = _crop_ref(frame, self.bbox,
                                    self.env_w, self.env_h)
            if frame is not None:
                self._ink = child_ink_fraction(
                    frame, self.bbox, self.env_w, self.env_h,
                    self.siblings)

    def decide(self):
        """Judge arrival / early ink / ink presence from the
        decision crops; a result here means the hold range
        never needs decoding for this child."""
        if self.result is not None or not self.decision_frames:
            return
        if self._pre_missing or self._first_missing:
            bad = self.start - 1 if self._pre_missing \
                else self.hold_start
            self.result = ("INCOMPLETE",
                           f"frame {bad} could not be sampled")
            return
        pre_crop, pre_shape = self._pre
        set_crop, set_shape = self._first
        arrival = _masked_crop_mad(
            pre_crop, pre_shape, set_crop, self.bbox,
            self.siblings, self.env_w, self.env_h)
        if arrival is None:
            self.result = ("INCOMPLETE",
                           "child region unusable "
                           "(degenerate bbox or fully "
                           "covered by sibling ink)")
            return
        self._arrival = arrival
        if arrival <= MECH_REGION_SETTLED_MAD:
            self.result = ("FAIL",
                           f"child ink did not arrive inside "
                           f"its window: pre-reveal frame "
                           f"{self.start - 1} -> settled frame "
                           f"{self.hold_start} "
                           f"MAD={arrival:.1f} "
                           f"(<= {MECH_REGION_SETTLED_MAD}); "
                           f"already final before its reveal, "
                           f"or never painted")
            return
        # Early ink: settled ink already visible in the
        # pre-reveal frame was painted before the window,
        # however much the plate then changed around it
        # (arrival MAD alone cannot see that), and however
        # far from its settled opacity it still was.
        if pre_crop is not None and set_crop is not None \
                and pre_crop.shape == set_crop.shape:
            # ink mask via deviation from the settled crop's
            # border median (plate colour proxy)
            border = np.concatenate([
                set_crop[0].ravel(), set_crop[-1].ravel(),
                set_crop[:, 0].ravel(), set_crop[:, -1].ravel()])
            ink_mask = np.abs(set_crop - float(
                np.median(border))) > 25
            keep = _sibling_keep_mask(
                set_crop.shape, self.bbox, self.siblings,
                set_shape, self.env_w, self.env_h) \
                if self.siblings else np.ones(
                    set_crop.shape[:2], bool)
            ink_mask &= keep
            if ink_mask.any():
                early_mask, bg, settled_mask = \
                    _early_ink_mask(
                        pre_crop, set_crop, ink_mask, keep)
                early = float(np.mean(early_mask[ink_mask]))
                # A meaningful premature word/glyph is an
                # early reveal even when it is a minority of
                # the settled ink (CR PR #8: first word =
                # 40% of title ink passed the >0.5 share
                # guard). Judge the largest connected
                # early-ink component (letters joined by
                # ~3px horizontal dilation); scattered noise
                # stays below the floor and does not fail an
                # honest reveal.
                component, comp_box = _largest_component(
                    early_mask)
                floor = max(20.0, 0.05 * int(ink_mask.sum()))
                # Static-texture guard (CR PR #8 review
                # 6429625073): high-frequency background
                # inside the bbox stands off any smooth
                # local estimate in both directions, and
                # the toward-settled half can connect into
                # a component. Painted partial-opacity ink
                # shifts the component region's ink pixels
                # as a whole toward the settled value;
                # texture does not. Settled-value ink needs
                # no such guard — it is already final.
                # The median alone let later-painted ink
                # cancel a premature component (review
                # 6430044715): a two-pixel outline of the
                # settled block at 110 over background 30
                # is a 512px early component, but the
                # unpainted interior's zero shift dragged
                # the region median to zero and the child
                # PASSed. Unpainted pixels sit AT the
                # background (shift ~0); texture pixels
                # stand off it in the OPPOSITE direction
                # too. Texture therefore requires both a
                # near-zero median AND a substantial
                # opposite-shift share of the region ink —
                # background-level interior pixels can no
                # longer veto a detected early component.
                settled_component = _largest_ink_component(
                    settled_mask)
                texture_only = False
                if component >= floor \
                        and settled_component < floor \
                        and comp_box is not None:
                    y0, y1, x0, x1 = comp_box
                    region_ink = ink_mask[y0:y1, x0:x1]
                    if region_ink.any():
                        shift = (
                            pre_crop[y0:y1, x0:x1]
                            - bg[y0:y1, x0:x1]) * np.sign(
                                set_crop[y0:y1, x0:x1]
                                - bg[y0:y1, x0:x1])
                        _shifts = shift[region_ink]
                        texture_only = (
                            float(np.median(_shifts))
                            <= 12.5
                            and float(np.mean(
                                _shifts < -25)) >= 0.10)
                if (early > 0.5 or component >= floor) \
                        and not texture_only:
                    self.result = ("FAIL",
                                   f"child ink already painted "
                                   f"before its window: "
                                   f"{early:.2f} of settled ink "
                                   f"pixels are already visible "
                                   f"against the pre-reveal "
                                   f"background in frame "
                                   f"{self.start - 1} (largest "
                                   f"early-ink component "
                                   f"{component}px, floor "
                                   f"{floor:.0f}px)")
                    return
        if self._ink is None:
            self.result = ("INCOMPLETE",
                           "child ink cannot be measured "
                           "against the plate colour")
            return
        if self._ink < 0.01:
            self.result = ("FAIL",
                           f"no child ink stands off the plate "
                           f"in its bbox at settled frame "
                           f"{self.hold_start} (ink share "
                           f"{self._ink:.3f}); the parent plate "
                           f"arriving is not child evidence — "
                           f"the child never painted")
            return
        self._prev = self._first
        self._prev_f = self.hold_start

    def feed(self, frame_no, frame):
        """One hold frame: judged against the previous frame
        (step) and the settled reference (drift), so a change
        between sparse samples, or slow cumulative drift each
        step under the ceiling, cannot pass."""
        if frame_no not in self._potential_range:
            return
        crop, shape = _crop_ref(frame, self.bbox,
                                self.env_w, self.env_h)
        self._feed_crop(frame_no, crop, shape, frame is None)

    def feed_buffered(self, frame_no):
        crop, shape, missing = self._buffer.pop(frame_no)
        self._feed_crop(frame_no, crop, shape, missing)

    def _feed_crop(self, frame_no, crop, shape, missing):
        if self.result is not None:
            return
        if missing:
            self.result = ("INCOMPLETE",
                           f"frame {frame_no} could not be "
                           f"sampled")
            return
        for (ref_crop, ref_shape), f0, what in (
                (self._prev, self._prev_f, "step"),
                (self._first, self.hold_start,
                 "drift from settled")):
            mad = _masked_crop_mad(
                ref_crop, ref_shape, crop, self.bbox,
                self.siblings, self.env_w, self.env_h)
            if mad is None:
                self.result = ("INCOMPLETE",
                               f"child region unusable "
                               f"between frames "
                               f"{f0}/{frame_no}")
                return
            self._worst = max(self._worst, mad)
            if mad > MECH_REGION_SETTLED_MAD:
                self.result = ("FAIL",
                               f"child ink changed after its "
                               f"reveal ({what}): frames "
                               f"{f0}->{frame_no} "
                               f"MAD={mad:.1f} "
                               f"(> {MECH_REGION_SETTLED_MAD}) "
                               f"inside its hold "
                               f"[{self.hold_start}, "
                               f"{self.hold_end}]")
                return
        self._prev = (crop, shape)
        self._prev_f = frame_no

    def finish(self):
        if self.result is not None:
            return self.result
        return ("PASS",
                f"arrival pre-reveal {self.start - 1} -> "
                f"settled {self.hold_start} "
                f"MAD={self._arrival:.1f}, ink share "
                f"{self._ink:.3f} off the plate; settled "
                f"across every hold frame [{self.hold_start}, "
                f"{self.hold_end}] (worst "
                f"MAD={self._worst:.1f} "
                f"<= {MECH_REGION_SETTLED_MAD})")


def mech_child_verdict(child, sibling_bboxes, node_end,
                       frame_provider, *, fps, shot_last_frame,
                       env_w, env_h):
    """Reveal + settlement proof for one masked diagram child;
    see _MechChildProof. Returns (status, detail)."""
    proof = _MechChildProof(
        child, sibling_bboxes, node_end, fps=fps,
        shot_last_frame=shot_last_frame,
        env_w=env_w, env_h=env_h)
    if proof.result is None:
        for frame_no in (proof.start - 1, proof.hold_start):
            proof.feed_decision(frame_no,
                                frame_provider(frame_no))
        proof.decide()
        for frame_no in proof.range_frames:
            if proof.result is not None:
                break
            proof.feed(frame_no, frame_provider(frame_no))
    return proof.finish()

def _last_child_paint_frame(elements, fps):
    """Last frame at which any masked diagram child finishes
    painting (text fade, icon fade/draw), or None. The node
    settle probe is based at this frame (CR PR #8): masking
    child ink out of the node proof must not move the probe
    before the last child paint, or a node layout shift
    triggered by that paint (outside the child bbox) settles
    unjudged. The settlement scan judges every frame from
    the post frame through the settled frame (child masks
    applied) whether or not the probe was extended, so a
    temporary plate change outside the child bbox that
    returns before the settled probe still FAILs, while the
    honest late subtitle (masked ink) passes."""
    last = None
    for el in elements or []:
        for child in el.get("children") or []:
            fr = child.get("frames") or {}
            if fr.get("from") is None:
                continue
            if child.get("kind") == "icon":
                paint = int(fr["from"]) + MECH_CHILD_ICON_FADE_FRAMES
                if child.get("draw_to_s") is not None:
                    paint = max(paint, math.ceil(
                        float(child["draw_to_s"]) * fps))
            else:
                paint = int(fr["from"]) + MECH_CHILD_TEXT_FADE_FRAMES
            last = paint if last is None else max(last, paint)
    return last


class _MechGroupProof:
    """A8 region + A12 progression proofs for one mech group,
    fed frame by frame (see _MechChildProof for the shared
    single-pass contract). The masked plate comparison runs
    through EVERY frame from the post frame to the settled
    frame, whether or not a late child extended the probe
    (CR PR #8 review 6426069946: a same-onset title left the
    intervening frames unjudged, so a plate band that changed
    at frames 45-55 and returned by the settled frame 69
    passed on the endpoints alone)."""

    def __init__(self, shot_id, group, *, fps,
                 shot_last_frame, env_w, env_h):
        self.shot_id, self.group = shot_id, group
        self.fps, self.shot_last_frame = fps, shot_last_frame
        self.env_w, self.env_h = env_w, env_h
        self.keys = "+".join(str(e.get("key")) for e in group)
        grouped = len(group) > 1
        self.gname = f"group [{self.keys}]" if grouped \
            else f"element {self.keys}"
        self.bbox = _union_bbox([e["bbox"] for e in group]) \
            if grouped else group[0]["bbox"]
        self.mask = [m for e in group
                     for m in (e.get("mask") or [])]
        self.start = min(_mech_window(e)[0] for e in group)
        self.end = max(_mech_window(e)[1] for e in group)
        self.base = f"K:{shot_id}:{self.keys}"
        self.region_state = None
        self.region_outcome = None
        self.progression_outcome = None
        self.decision_frames = set()
        self._crops = {}
        self._missing = set()
        self._alive = False
        self._finished = False
        self._buffer = {}
        self.samples = self._progression_samples()
        if self.start <= 0 and any(e.get("require_pre")
                                   for e in group):
            # Diagram nodes (audit 2026-12-15): absence before
            # onset is the claim under proof, and no pre-frame
            # exists inside the shot — INCOMPLETE fail-closed,
            # never proof-by-record (a planted static node at
            # frame 0 is exactly the defect).
            self.region_outcome = self._outcome(
                "region", "INCOMPLETE",
                f"mech region proof {shot_id} {self.gname}: "
                f"INCOMPLETE — draw window opens at frame "
                f"{self.start}, the shot's first frame; no "
                f"pre-onset frame exists to prove the element "
                f"absent before its reveal [{self.base}]")
            self.region_state = "incomplete"
        elif self.start <= 0:
            # Shot-boundary case (A8): no in-shot pre-frame
            # exists; the manifest record itself discharges
            # the pre-state.
            self.region_outcome = self._outcome(
                "region", "PROOF-BY-RECORD",
                f"mech region proof {shot_id} {self.gname}: "
                f"PROOF-BY-RECORD (shot-boundary start: draw "
                f"window opens at frame {self.start}, the "
                f"shot's first frame — absent before its "
                f"window by manifest construction) "
                f"[{self.base}]")
            self.region_state = "record"
            if self.end - self.start >= 3:
                self.decision_frames = set(self.samples)
                if self.end <= shot_last_frame:
                    self.decision_frames.add(self.end)
        elif self.end > shot_last_frame:
            self.region_outcome = self._outcome(
                "region", "INCOMPLETE",
                f"mech region proof {shot_id} {self.gname}: "
                f"INCOMPLETE — post frame {self.end} is beyond "
                f"the shot's last frame {shot_last_frame}; no "
                f"samplable post frame [{self.base}]")
            self.region_state = "incomplete"
        else:
            self.pre_f = self.start - 1
            self.post_f = self.end
            # Settle probe based at the last child paint when
            # children paint after the node window (CR PR #8);
            # child ink stays masked, so only the node's own
            # post-paint movement is judged.
            probe_base = self.post_f
            last_paint = _last_child_paint_frame(group, fps)
            if last_paint is not None:
                probe_base = max(probe_base, last_paint)
            self._extended = probe_base > self.post_f
            self.early_settled_f = mech_settled_frame(
                self.post_f, shot_last_frame, fps)
            self.settled_f = mech_settled_frame(
                probe_base, shot_last_frame, fps)
            if self.settled_f is None:
                self.region_outcome = self._outcome(
                    "region", "INCOMPLETE",
                    f"mech region proof {shot_id} {self.gname}: "
                    f"INCOMPLETE — a required frame "
                    f"(pre {self.pre_f} / post {self.post_f} / "
                    f"settled {self.settled_f}) could not be "
                    f"sampled [{self.base}]")
                self.region_state = "incomplete"
            else:
                self.decision_frames = {
                    self.pre_f, self.post_f, self.settled_f}
                if self.end - self.start >= 3:
                    self.decision_frames.update(self.samples)

    def _outcome(self, check, status, line):
        return {"check": check, "status": status,
                "key": self.keys, "line": line}

    def _progression_samples(self):
        samples = []
        onsets = [e.get("anchor_onset_s") for e in self.group
                  if isinstance(e.get("anchor_onset_s"),
                                (int, float))]
        if onsets:
            af = int(round((min(onsets) + 0.15) * self.fps))
            if self.start < af < self.end:
                samples.append(af)
        mid = (self.start + self.end) // 2
        pf = [e.get("progression_frame") for e in self.group
              if isinstance(e.get("progression_frame"), int)]
        if pf:
            mid = pf[0]
        if self.start < mid < self.end and mid not in samples:
            samples.append(mid)
        return samples

    @property
    def _potential_range(self):
        if not self.decision_frames \
                or getattr(self, "settled_f", None) is None:
            return range(0)
        return range(self.post_f + 1, self.settled_f)

    @property
    def buffered_frames(self):
        return set(self._buffer) if self._alive else set()

    @property
    def range_frames(self):
        if not self._alive:
            return range(0)
        return [f for f in self._potential_range
                if f not in self._buffer]

    def feed_decision(self, frame_no, frame):
        if frame_no in self._potential_range:
            crop, shape = _crop_ref(frame, self.bbox,
                                    self.env_w, self.env_h)
            self._buffer[frame_no] = (crop, shape,
                                      frame is None)
        if frame_no not in self.decision_frames:
            return
        if frame is None:
            self._missing.add(frame_no)
        self._crops[frame_no] = _crop_ref(
            frame, self.bbox, self.env_w, self.env_h)

    def decide(self):
        if self.region_outcome is not None \
                or not self.decision_frames:
            return
        if any(f in self._missing for f in
               (self.pre_f, self.post_f, self.settled_f)):
            self.region_outcome = self._outcome(
                "region", "INCOMPLETE",
                f"mech region proof {self.shot_id} "
                f"{self.gname}: INCOMPLETE — a required frame "
                f"(pre {self.pre_f} / post {self.post_f} / "
                f"settled {self.settled_f}) could not be "
                f"sampled [{self.base}]")
            self.region_state = "incomplete"
            return
        pre_crop, pre_shape = self._crops[self.pre_f]
        post_crop, post_shape = self._crops[self.post_f]
        settled_crop, _ = self._crops[self.settled_f]
        self._mad_pp = _masked_crop_mad(
            pre_crop, pre_shape, post_crop, self.bbox,
            self.mask, self.env_w, self.env_h)
        self._mad_ps = _masked_crop_mad(
            post_crop, post_shape, settled_crop, self.bbox,
            self.mask, self.env_w, self.env_h)
        if self._mad_pp is None or self._mad_ps is None:
            self.region_outcome = self._outcome(
                "region", "INCOMPLETE",
                f"mech region proof {self.shot_id} "
                f"{self.gname}: INCOMPLETE — region MAD "
                f"unavailable (masked region has no usable "
                f"pixels) @frames {self.pre_f}/{self.post_f}/"
                f"{self.settled_f} [{self.base}]")
            self.region_state = "incomplete"
            return
        self._hold_bad = None
        self._hold_worst = self._mad_ps
        self._hold_worst_f = self.settled_f
        self._early_mad = self._mad_ps \
            if self.early_settled_f == self.settled_f else None
        self._alive = True

    def feed(self, frame_no, frame):
        if frame_no not in self._potential_range:
            return
        crop, shape = _crop_ref(frame, self.bbox,
                                self.env_w, self.env_h)
        self._feed_crop(frame_no, crop, shape, frame is None)

    def feed_buffered(self, frame_no):
        crop, shape, missing = self._buffer.pop(frame_no)
        self._feed_crop(frame_no, crop, shape, missing)

    def _feed_crop(self, frame_no, crop, shape, missing):
        if not self._alive or self._hold_bad is not None:
            return
        post_crop, post_shape = self._crops[self.post_f]
        if missing:
            crop = None
        mad = _masked_crop_mad(
            post_crop, post_shape, crop, self.bbox, self.mask,
            self.env_w, self.env_h)
        if mad is None:
            self._hold_bad = frame_no
            return
        if frame_no == self.early_settled_f:
            self._early_mad = mad
        if mad > self._hold_worst:
            self._hold_worst_f, self._hold_worst = frame_no, mad

    def finish(self):
        if self._finished:
            return
        self._finished = True
        if self.region_outcome is None:
            self._finish_region()
        self.progression_outcome = self._finish_progression()

    def _finish_region(self):
        mad_pp, mad_ps = self._mad_pp, self._mad_ps
        hold_note = ""
        if self._hold_bad is None:
            earlier = (
                f", earlier settled frame "
                f"{self.early_settled_f} "
                f"MAD={self._early_mad:.1f}"
                if self._extended
                and self._early_mad is not None else "")
            hold_note = (
                f"{earlier}, intervening frames "
                f"{self.post_f + 1}..{self.settled_f} worst "
                f"MAD={self._hold_worst:.1f} "
                f"@frame {self._hold_worst_f} "
                f"(child masks applied)")
        delta_free = all(
            e.get("value") == 0
            or _mech_window(e)[0] == _mech_window(e)[1]
            for e in self.group)
        verdict = mech_region_verdict(mad_pp, mad_ps,
                                      delta_free)
        if self._hold_bad is not None:
            verdict = "hold_incomplete"
        elif self._hold_worst > MECH_REGION_SETTLED_MAD:
            # Changed after the post frame outside the child
            # masks, however the two probes compare: not
            # settled. This overrides pass / no-delta / an
            # ambiguous arrival alike.
            verdict = "fail"
        self.region_state = {"pass": "framed", "fail": "framed",
                             "no_delta": "no_delta",
                             "incomplete": "incomplete",
                             "hold_incomplete":
                                 "incomplete"}[verdict]
        head = (f"mech region proof {self.shot_id} "
                f"{self.gname}: ")
        if verdict == "hold_incomplete":
            line = (f"{head}INCOMPLETE — intervening frame "
                    f"{self._hold_bad} between post frame "
                    f"{self.post_f} and settled frame "
                    f"{self.settled_f} could not be sampled / "
                    f"judged (earlier settled frame "
                    f"{self.early_settled_f}); absence of the "
                    f"check is a failure, never a pass "
                    f"[{self.base}]")
            status = "INCOMPLETE"
        elif verdict == "pass":
            line = (f"{head}PASS pre->post MAD={mad_pp:.1f} "
                    f"(>= {MECH_REGION_ARRIVED_MAD}), "
                    f"post->settled MAD={mad_ps:.1f} "
                    f"(<= {MECH_REGION_SETTLED_MAD}) @frames "
                    f"{self.pre_f}/{self.post_f}/"
                    f"{self.settled_f}{hold_note} "
                    f"[{self.base}]")
            status = "PASS"
        elif verdict == "no_delta":
            line = (f"{head}PROOF-BY-RECORD (no-delta "
                    f"element: pre->post MAD={mad_pp:.1f} and "
                    f"post->settled MAD={mad_ps:.1f} — the "
                    f"final state is pixel-identical to the "
                    f"pre-state by construction; discharged "
                    f"via the geometry record, final bbox in "
                    f"the manifest){hold_note} [{self.base}]")
            status = "PROOF-BY-RECORD"
        elif verdict == "fail":
            if self._hold_worst > MECH_REGION_SETTLED_MAD:
                why = ("region changed after its post frame "
                       "outside the child masks (temporary "
                       "plate change between the post and "
                       "settled probes is not settled)")
            elif mad_pp < MECH_REGION_ARRIVED_MAD:
                why = ("region is static across its draw "
                       "window (already final at the "
                       "pre-sample, or never arrives)")
            else:
                why = ("region arrived but is not settled at "
                       "the post frame")
            line = (f"{head}FAIL — {why} (pre->post "
                    f"MAD={mad_pp:.1f}, post->settled "
                    f"MAD={mad_ps:.1f}{hold_note}) "
                    f"[{self.base}]")
            status = "FAIL"
        else:
            line = (f"{head}INCOMPLETE — pre->post "
                    f"MAD={mad_pp:.1f} is between the settled "
                    f"ceiling ({MECH_REGION_SETTLED_MAD}) and "
                    f"the arrived floor "
                    f"({MECH_REGION_ARRIVED_MAD}); the proof "
                    f"cannot judge it{hold_note} [{self.base}]")
            status = "INCOMPLETE"
        self.region_outcome = self._outcome("region", status,
                                            line)

    def _finish_progression(self):
        win = self.end - self.start
        head = (f"mech progression proof {self.shot_id} "
                f"{self.gname}: ")
        if self.region_state == "no_delta":
            return self._outcome(
                "progression", "PROOF-BY-RECORD",
                f"{head}PROOF-BY-RECORD (no-delta element: "
                f"no intermediate state exists by "
                f"construction) [{self.base}]")
        if win < 3:
            return self._outcome(
                "progression", "EXEMPT",
                f"{head}EXEMPT — draw window is {win} "
                f"frame(s) (< 3); no intermediate frame "
                f"exists to sample (MIN_REVEAL is the "
                f"validator's gate) [{self.base}]")
        if self.region_state == "incomplete":
            return None
        if not self.samples:
            return self._outcome(
                "progression", "INCOMPLETE",
                f"{head}INCOMPLETE — no samplable "
                f"intermediate frame inside window "
                f"[{self.start}, {self.end}] [{self.base}]")
        prog_fail = prog_inc = None
        for sf in self.samples:
            if sf in self._missing:
                prog_inc = sf
                continue
            mid_crop, mid_shape = self._crops[sf]
            if self.region_state == "record":
                # No pre frame: judge against post only.
                if self.end <= self.shot_last_frame \
                        and self.end not in self._missing:
                    end_crop, _ = self._crops[self.end]
                    m_post = _masked_crop_mad(
                        mid_crop, mid_shape, end_crop,
                        self.bbox, self.mask,
                        self.env_w, self.env_h)
                else:
                    m_post = None
                verdict = mech_progression_verdict(None, m_post)
                m_pre = None
            else:
                pre_crop, _ = self._crops[self.pre_f]
                post_crop, _ = self._crops[self.post_f]
                m_pre = _masked_crop_mad(
                    mid_crop, mid_shape, pre_crop, self.bbox,
                    self.mask, self.env_w, self.env_h)
                m_post = _masked_crop_mad(
                    mid_crop, mid_shape, post_crop, self.bbox,
                    self.mask, self.env_w, self.env_h)
                verdict = mech_progression_verdict(m_pre,
                                                   m_post)
            if verdict == "fail":
                prog_fail = (sf, m_pre, m_post)
                break
            if verdict == "incomplete":
                prog_inc = sf
        if prog_fail:
            sf, m_pre, m_post = prog_fail
            return self._outcome(
                "progression", "FAIL",
                f"{head}FAIL — state dump / no progression at "
                f"intermediate frame {sf}: diff vs pre="
                f"{m_pre if m_pre is not None else 'n/a'} "
                f"vs post={m_post:.1f} (both must exceed "
                f"{MECH_REGION_SETTLED_MAD}) [{self.base}]")
        if prog_inc is not None:
            return self._outcome(
                "progression", "INCOMPLETE",
                f"{head}INCOMPLETE — intermediate frame "
                f"{prog_inc} could not be sampled "
                f"[{self.base}]")
        return self._outcome(
            "progression", "PASS",
            f"{head}PASS strict intermediate state at "
            f"frame(s) {self.samples} [{self.base}]")


class _MechMagnitudeProof:
    """A1 magnitude probe, fed its one settled frame."""

    def __init__(self, shot_id, el, *, fps, shot_last_frame,
                 env_w, env_h):
        self.shot_id, self.el = shot_id, el
        self.env_w, self.env_h = env_w, env_h
        self.key = str(el.get("key"))
        self.outcome = None
        self.decision_frames = set()
        axis = el["axis"]
        _, e_end = _mech_window(el)
        s_f = mech_settled_frame(e_end, shot_last_frame, fps)
        head = (f"mech magnitude probe {shot_id} element "
                f"{self.key}: ")
        base = f"K:{shot_id}:{self.key}"
        if s_f is None and e_end <= shot_last_frame:
            # No settled hold exists before fade-out: the
            # magnitude cannot be judged. INCOMPLETE
            # fail-closed — never sample e_end itself
            # (audit 2026-12-15: `or e_end` fail-open).
            self.outcome = {
                "check": "magnitude", "status": "INCOMPLETE",
                "key": self.key,
                "line": f"{head}INCOMPLETE — no settled frame "
                        f"exists after element end {e_end} "
                        f"before fade-out (shot last frame "
                        f"{shot_last_frame}) [{base}]"}
        elif e_end > shot_last_frame:
            self.outcome = {
                "check": "magnitude", "status": "INCOMPLETE",
                "key": self.key,
                "line": f"{head}INCOMPLETE — element end frame "
                        f"{e_end} is beyond the shot's last "
                        f"frame {shot_last_frame} [{base}]"}
        else:
            self.s_f, self.axis, self.base = s_f, axis, base
            self.head = head
            self.decision_frames = {s_f}

    @property
    def range_frames(self):
        return range(0)

    @property
    def buffered_frames(self):
        return set()

    def feed_buffered(self, frame_no):
        pass

    def feed_decision(self, frame_no, frame):
        if frame_no not in self.decision_frames:
            return
        est, why = mech_magnitude_estimate(
            frame, self.el["bbox"], self.axis,
            self.env_w, self.env_h)
        if est is None:
            status = "INCOMPLETE"
            line = f"{self.head}INCOMPLETE — {why} [{self.base}]"
        else:
            tol = MECH_MAGNITUDE_RTOL * abs(
                float(self.axis["max"])
                - float(self.axis["min"]))
            if abs(est - float(self.el["value"])) > tol:
                status = "FAIL"
                line = (f"{self.head}FAIL — painted extent "
                        f"converts to {est:.2f} but the "
                        f"recorded value is {self.el['value']} "
                        f"(tolerance {tol:.2f} = "
                        f"{MECH_MAGNITUDE_RTOL} of axis range) "
                        f"[{self.base}]")
            else:
                status = "PASS"
                line = (f"{self.head}PASS painted extent "
                        f"converts to {est:.2f}, recorded "
                        f"value {self.el['value']} [{self.base}]")
        self.outcome = {"check": "magnitude", "status": status,
                        "key": self.key, "line": line}

    def decide(self):
        pass

    def feed(self, frame_no, frame):
        pass


def evaluate_mech_shot(shot_id, mech, frame_provider, *, fps,
                       shot_last_frame, env_w, env_h):
    """All section-K proofs for one shot. `frame_provider`
    maps a shot-relative frame index to a 2D float array (or
    None when the frame cannot be sampled). Returns outcome
    dicts {check, status, key, line} with status in PASS /
    FAIL / INCOMPLETE / PROOF-BY-RECORD / EXEMPT. Pure over
    the provider, so the negative tests drive it with fake
    frames.

    Each frame is requested from the provider at most once,
    however many proofs judge it (CR PR #8 review
    6426069946): decision frames first (arrival / settled /
    progression / magnitude), so a proof that already failed
    never decodes its hold, then one pass over the union of
    the surviving proofs' hold ranges, feeding each decoded
    frame to every active proof. Proofs retain only regional
    crops, never whole frames."""
    elements = list((mech or {}).get("elements") or [])
    if not elements:
        return []
    proofs = []
    slots = []  # outcome thunks, in emission order
    for group in mech_groups(elements):
        proof = _MechGroupProof(
            shot_id, group, fps=fps,
            shot_last_frame=shot_last_frame,
            env_w=env_w, env_h=env_h)
        proofs.append(proof)
        slots.append(lambda p=proof: p.region_outcome)
        slots.append(lambda p=proof: p.progression_outcome)
    for el in elements:
        key = str(el.get("key"))
        base = f"K:{shot_id}:{key}"
        if el.get("value") is not None and el.get("axis"):
            proof = _MechMagnitudeProof(
                shot_id, el, fps=fps,
                shot_last_frame=shot_last_frame,
                env_w=env_w, env_h=env_h)
            proofs.append(proof)
            slots.append(lambda p=proof: p.outcome)
        if el.get("label_bbox"):
            status, why = mech_label_association(el, elements)
            if status == "fail":
                outcome = {
                    "check": "label", "status": "FAIL",
                    "key": key,
                    "line": f"mech label association {shot_id} "
                            f"element {key}: FAIL — {why} "
                            f"[{base}]"}
            else:
                outcome = {
                    "check": "label", "status": "PASS",
                    "key": key,
                    "line": f"mech label association {shot_id} "
                            f"element {key}: PASS ({status}: "
                            f"{why}) [{base}]"}
            slots.append(lambda o=outcome: o)
        # Masked diagram children: each child's ink is excluded
        # from the node region proof, so it carries its own
        # reveal + settlement proof across its hold.
        children = el.get("children") or []
        for child in children:
            ckey = str(child.get("key"))
            proof = _MechChildProof(
                child,
                [c["bbox"] for c in children
                 if c is not child and c.get("bbox")],
                _mech_window(el)[1], fps=fps,
                shot_last_frame=shot_last_frame,
                env_w=env_w, env_h=env_h)
            proofs.append(proof)

            def child_outcome(p=proof, ckey=ckey):
                status, detail = p.finish()
                return {"check": "child", "status": status,
                        "key": ckey,
                        "line": f"mech child proof {shot_id} "
                                f"element {ckey}: {status}: "
                                f"{detail} [K:{shot_id}:{ckey}]"}

            slots.append(child_outcome)
    decision = sorted({f for p in proofs
                       for f in p.decision_frames})
    for frame_no in decision:
        frame = frame_provider(frame_no)
        for proof in proofs:
            # Every proof sees the decoded frame: its own
            # decision frame, or a buffered regional crop
            # when the frame falls inside its hold range.
            proof.feed_decision(frame_no, frame)
    for proof in proofs:
        proof.decide()
    active = {}
    for proof in proofs:
        for frame_no in proof.range_frames:
            active.setdefault(frame_no, []).append(
                (proof, False))
        for frame_no in proof.buffered_frames:
            active.setdefault(frame_no, []).append(
                (proof, True))
    for frame_no in sorted(active):
        # A proof that already failed / hit an unsamplable
        # frame judges nothing further; do not decode frames
        # only it wanted.
        entries = [(proof, buffered)
                   for proof, buffered in active[frame_no]
                   if getattr(proof, "result", None) is None
                   and getattr(proof, "_hold_bad", None) is None]
        if not entries:
            continue
        # Buffered-only frames were already decoded as
        # decision frames; decoding them again is the
        # repeated seek this pass exists to remove.
        frame = frame_provider(frame_no) if any(
            not buffered for _, buffered in entries) else None
        for proof, buffered in entries:
            if buffered:
                proof.feed_buffered(frame_no)
            else:
                proof.feed(frame_no, frame)
    for proof in proofs:
        finish = getattr(proof, "finish", None)
        if finish is not None and isinstance(
                proof, _MechGroupProof):
            finish()
    return [outcome for slot in slots
            if (outcome := slot()) is not None]

DIAGRAM_NODE_FADE_FRAMES = 9  # templates.tsx DiagramNodeEl/HeroNodeEl elOpacity fade (8/9 frames); 5 left the node mid-fade at the post frame and every honest diagram failed settled-MAD (E21 r4)


def diagram_mech_record(elements):
    """Synthesize a mech record for a shot's diagram nodes
    (audit 2026-12-15). Diagram elements carry manifest
    frames {from: onset, to: hold end} and a bbox but no
    mech record, so section K never judged them on pixels
    and a planted static node (already final before its
    step beat) passed. Each diagram-node becomes one mech
    element whose draw window is its fade-in
    [from, from + DIAGRAM_NODE_FADE_FRAMES] (hero: the 1.1 s
    dial spring). Child ink painting inside the node bbox
    (title/sub/value/icon; the sub on its own later window,
    bound to its spoken word by sub_at/sub_sync — E21 r9:
    six honest nodes failed settled-MAD because the post
    frame sat at step+33 while their subs painted at
    step+34..57, so the settled sample measured the sub
    arriving, not the node still moving) is masked out of
    the node region proof and carried as `children`, each
    with its own reveal + settlement proof across its hold
    (mech_child_verdict) — masked ink is judged, not
    ignored. The region proof then requires the node's own
    pixels to change across its window against a settled
    frame, the progression proof requires a strict
    intermediate fade state, and require_pre makes a
    frame-0 onset INCOMPLETE instead of proof-by-record.
    Edges are excluded: a thin stroke's
    MAD over its whole bbox sits under the arrived floor
    by construction, so judging edges here would
    INCOMPLETE honest films — nodes are the audit's case.
    Returns None when the shot has no diagram nodes."""
    els = []
    for e in elements or []:
        if e.get("kind") != "diagram-node":
            continue
        fr = e.get("frames") or {}
        bbox = e.get("bbox")
        # Every child painting inside the node (parent == node
        # id), with its own paint window: masked out of the
        # node proof below, judged separately per child. A
        # child without bbox/frames is carried too, so its
        # proof reports INCOMPLETE instead of silently
        # dropping the check.
        children = []
        for c in elements or []:
            if c.get("parent") != e.get("id"):
                continue
            cfr = c.get("frames") or {}
            children.append({
                "key": str(c.get("id", "diagram-child")),
                "kind": c.get("kind"), "role": c.get("role"),
                "bbox": c.get("bbox"),
                "frames": {"from": cfr.get("from"),
                           "to": cfr.get("to")},
                "draw_to_s": (c.get("draw") or {}).get("to")})
        mask = [c["bbox"] for c in children if c["bbox"]]
        if not bbox or fr.get("from") is None:
            # A node without frames/bbox cannot be proven on
            # pixels: synthesize a degenerate element so the
            # proof reports INCOMPLETE, never a silent skip.
            els.append({"key": str(e.get("id", "diagram-node")),
                        "draw_frames": [0, 0],
                        "bbox": bbox or {"x": 0, "y": 0,
                                         "w": 1, "h": 1},
                        "mask": mask, "children": children,
                        "value": None, "axis": None,
                        "require_pre": True})
            continue
        start = int(fr["from"])
        # Hero nodes carry a 1.1 s dial spring and the edge
        # pulse traverses the node bbox (templates.tsx
        # HeroNodeEl/HeroEdgeEl): their draw window is that
        # animation, not the fade alone (E21_08 settled-MAD
        # 12-17 under the fade-only window).
        fade = 33 if e.get("hero") else DIAGRAM_NODE_FADE_FRAMES
        end = start + fade
        # Node onset is proven on the node's own pixels: child
        # ink (title/sub/value/icon) is masked out, so a late
        # sub neither breaks the settled proof nor hides an
        # already-visible plate (CR28; replaces extending the
        # window to the last child paint). The masked ink
        # itself is proven per child (mech_child_verdict).
        els.append({
            "key": str(e.get("id", "diagram-node")),
            "draw_frames": [start, end], "mask": mask,
            "children": children,
            # Progression is the fade itself: sample mid-fade,
            # not the midpoint of the hero settle window (node
            # already final there, E21 r5 32 progression FAILs).
            "progression_frame": start + 4,
            "bbox": bbox, "value": None, "axis": None,
            "require_pre": True})
    return {"elements": els} if els else None


# ---- adjudication pre-registration proof (v2.6, red-team B2) ----
# Before v2.6 an adjudication applied when check_id, episode and
# artifact hash matched and the entry's free-text recorded_on was
# not after the run date: a register fabricated AFTER seeing a
# FAIL — dated "today", bound to the hash the FAIL itself
# reported — turned the run ADJUDICATED (exit 0), and
# render_chunks treats ADJUDICATED as non-blocking at the
# full-render join. Pre-registration is PROVEN from git history:
#   1. the register file must be tracked by git and CLEAN against
#      HEAD exactly as run (an uncommitted or edited register
#      proves nothing);
#   2. the entry must appear in the register's git history
#      (pickaxe on its id, else its artifact hash); its
#      registration commit is the pickaxe candidate that is an
#      ancestor of every other candidate — its first appearance
#      in the history's own order;
#   3. the entry's commit must be an ancestor-or-equal of the
#      artifact's first appearance: for a manifest artifact, the
#      first commit holding the manifest's current content (the
#      entry may share that commit — the register rides with the
#      artifact's first record, as E9's does — or precede it);
#      for a segment artifact (a git-external video), the first
#      commit OUTSIDE the register that cites the artifact's
#      hash in the register's packet directory (the episode's
#      own records).
# v2.11 Batch 17 (CP-2): ordering is by commit ANCESTRY only.
# The v2.6 proof also compared commit TIMES (recorded_on
# agreement; entry-time vs artifact-time) — CONTROL-PLAN row
# DATE rules that neither wall-clock nor git commit dates are
# verdict inputs (a history-rewritten packet's verdict must
# not depend on the clone's clock), so every time comparison
# is deleted; recorded_on is no longer a proof input at all
# (the caller's own recorded_on-vs-run-date sanity check in
# main() is a separate, caller-side rule and stays).
# Any missing link fails closed: the entry does not apply and the
# line stays FAIL, with a loud note. Known residual, recorded in
# docs/DECISIONS.md: a fabricator who re-commits the artifact
# itself together with a fabricated register in ONE commit is
# indistinguishable from the legitimate ride-along — but doing so
# rewrites a sealed packet's history, which the episode-state
# hash chain detects independently.

def _git_out(cwd, *argv, binary=False):
    try:
        r = subprocess.run(["git", "-C", str(cwd), *argv],
                           capture_output=True, text=not binary,
                           timeout=120)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def _is_ancestor(repo_top, anc, desc):
    """True when commit `anc` is an ancestor-or-equal of `desc`
    (git merge-base --is-ancestor; a commit is its own
    ancestor). Ordering by ancestry only — commit dates are
    never consulted (v2.11 Batch 17, CP-2)."""
    if anc == desc:
        return True
    try:
        r = subprocess.run(
            ["git", "-C", str(repo_top), "merge-base",
             "--is-ancestor", anc, desc],
            capture_output=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0


def _ancestry_first(repo_top, commits):
    """The candidate that is an ancestor of every other
    candidate — the first appearance in the history's own
    order — or None when the candidates diverge (no unique
    first: a rewritten history fails closed)."""
    uniq = list(dict.fromkeys(commits))
    for cand in uniq:
        if all(_is_ancestor(repo_top, cand, other)
               for other in uniq):
            return cand
    return None


def _pickaxe_first(repo_top, scope_args, marker):
    """The registration commit for `marker`: among the commits
    whose diff under scope_args changes the marker's occurrence
    count, the ancestry-first one (see _ancestry_first)."""
    out = _git_out(repo_top, "log", "--format=%H", "-S", marker,
                   "--", *scope_args)
    if not out:
        return None
    commits = [ln.strip() for ln in out.splitlines() if ln.strip()]
    if not commits:
        return None
    return _ancestry_first(repo_top, commits)


def _committed_clean(path):
    """(repo_top, relpath) when path is tracked and clean against
    HEAD exactly as it stands, else (None, why)."""
    top = _git_out(path.parent, "rev-parse", "--show-toplevel")
    if top is None:
        return None, "not inside a git work tree"
    top = Path(top.strip())
    rel = Path(path).resolve().relative_to(top.resolve()).as_posix()
    status = _git_out(top, "status", "--porcelain", "--", rel)
    if status is None:
        return None, "git status failed"
    if status.strip():
        return None, ("the file as run is not the committed file "
                      "(uncommitted changes or untracked)")
    return (top, rel), None


def adjudication_proof(reg_path, entry, artifact_sha, manifest_path,
                       segments_given, rec_on):
    """(ok, why_not) — the git proof of pre-registration for one
    candidate entry, per the rules above. `rec_on` is accepted
    for signature compatibility and deliberately NOT consulted:
    recorded_on is not a proof input (v2.11 Batch 17, CP-2)."""
    committed, why = _committed_clean(Path(reg_path))
    if committed is None:
        return False, f"register {why}"
    top, rel = committed
    marker = entry.get("id") or entry.get("artifact_sha256")
    if not marker:
        return False, "entry carries neither an id nor an artifact hash"
    entry_commit = _pickaxe_first(top, [rel], str(marker))
    if entry_commit is None:
        return False, ("entry is absent from the register's git "
                       "history (never committed), or its "
                       "introducing commits diverge")
    if not segments_given:
        # The artifact is the manifest file itself.
        mcommitted, mwhy = _committed_clean(Path(manifest_path))
        if mcommitted is None:
            return False, f"artifact (manifest) {mwhy}"
        mtop, mrel = mcommitted
        log = _git_out(mtop, "log", "--format=%H", "--", mrel)
        matching = []
        for line in (log or "").splitlines():
            cand = line.strip()
            if not cand:
                continue
            # K2a (W-09): the blob is hashed — capture it as
            # bytes and hash the blob itself. At v2.10 the
            # text-mode capture decoded the blob and
            # re-encoded it, so a blob whose bytes are not
            # clean UTF-8 (or carry CRLF) hashed to a digest
            # of different bytes than git holds.
            blob = _git_out(mtop, "show", f"{cand}:{mrel}",
                            binary=True)
            if blob is None:
                continue
            if hashlib.sha256(blob).hexdigest() == artifact_sha:
                matching.append(cand)
        if not matching:
            return False, ("the manifest's current content is absent "
                           "from its git history (never committed)")
        art_commit = _ancestry_first(mtop, matching)
        if art_commit is None:
            return False, ("the manifest's git history diverges "
                           "— its first appearance is unprovable")
        if not _is_ancestor(top, entry_commit, art_commit):
            return False, ("entry was committed after the "
                           "artifact it excuses entered history "
                           "(commit ancestry) — not pre-registered")
        return True, None
    # Segment artifact: a git-external video; its hash must be
    # cited by the episode's own records (any file in the
    # register's packet directory except the register itself) in
    # a commit the entry's commit precedes or equals.
    packet_dir = Path(rel).parent.as_posix()
    scope = [packet_dir if packet_dir != "." else ".",
             f":(exclude){rel}"]
    cited_commit = _pickaxe_first(top, scope, artifact_sha)
    if cited_commit is None:
        return False, ("the segment artifact's hash is cited "
                       "nowhere in the packet's git history outside "
                       "the register — pre-registration unprovable")
    if not _is_ancestor(top, entry_commit, cited_commit):
        return False, ("entry was committed after the "
                       "artifact's first record (commit "
                       "ancestry) — not pre-registered")
    return True, None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shotlist", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--segments")
    ap.add_argument("--band-off-segments",
                    help="JSON segments file of BAND-OFF renders (the same shots "
                         "rendered from a variant project whose band paint is "
                         "suppressed, layout identical) — section D's highlight "
                         "oracle measures against these frames, never against a "
                         "neighbouring shot's frame; a banded shot with no usable "
                         "band-off reference is UNDETERMINED (INCOMPLETE)")
    ap.add_argument("--adjudications", help="JSON list of pre-registered adjudication entries")
    ap.add_argument("--outcomes-out", help="write the machine-readable outcomes JSON here")
    ap.add_argument("--shot-digests",
                    help="JSON {shot_id: render digest} from the driver (programme item a): "
                         "with --outcomes-cache-in, a shot whose digest matches its cache "
                         "entry is replayed from the cache instead of re-measured")
    ap.add_argument("--outcomes-cache-in",
                    help="a previous run's per-shot outcome cache (written by "
                         "--outcomes-cache-out); honoured only when its header (checker, "
                         "spec, limits, shotlist, manifest, band-off, adjudications hashes) "
                         "matches this run exactly")
    ap.add_argument("--outcomes-cache-out",
                    help="write this run's per-shot outcome cache here (atomically), for "
                         "the next run's --outcomes-cache-in")
    ap.add_argument("--episode", help="episode id for adjudication matching (default: derived from the first shot id)")
    ap.add_argument("--limits", default=str(Path(__file__).resolve().parent.parent / "src" / "limits.json"))
    ap.add_argument("--spec", default=str(Path(__file__).resolve().parent.parent / "src" / "deliverable-spec.json"))
    args = ap.parse_args()
    try:
        return _run(args)
    except Exception as exc:  # checker malfunction: ERROR, never a content FAIL
        print(f"CHECK ERROR: the checker itself malfunctioned: {exc!r}")
        if args.outcomes_out:
            # K2a (W-16): outcomes files are read back by
            # hash-bound consumers — canonical bytes only.
            Path(args.outcomes_out).write_bytes(json.dumps({
                "tool": "check_render", "overall": "ERROR", "exit_code": 1,
                "error": repr(exc), "sections": {}, "adjudicated": [],
                "failures": [], "incomplete": [],
                "notes": []}, indent=1).encode("utf-8")
                + b"\n")
        return 1


def resolve_outcomes(adjudicated, unadjudicated, *,
                     blocked_sections, segments_given,
                     sections_run, incomplete=()):
    """Per-section outcomes + overall + exit code (v2.11,
    Class M1, F-43). A section that did not run — segments
    were given, it is not BLOCKED, and its block never marked
    itself in sections_run — is INCOMPLETE, never the PASS a
    zero-record section used to read as. NOT_APPLICABLE
    remains what it was: derived from the invocation (no
    segments), never declared by a section.

    v2.12 item 6 (remainder): a check that RAN but could
    not be measured (the highlight oracle without a usable
    band-off reference — UNDETERMINED) is reported through
    the `incomplete` channel: its section reads INCOMPLETE,
    never PASS and never FAIL — the checker found no
    defect; it could not judge, and the run escalates
    instead of passing or failing the film."""
    sections = {}
    for sec in "ABCDEFGHIJK":
        sec_fails = [r for r in unadjudicated
                     if r["check_id"].startswith(sec + ":")]
        sec_adj = [r for r in adjudicated
                   if r["check_id"].startswith(sec + ":")]
        sec_inc = [r for r in incomplete
                   if r["check_id"].startswith(sec + ":")]
        if sec in blocked_sections:
            outcome = "BLOCKED"
        elif sec != "A" and not segments_given:
            outcome = "NOT_APPLICABLE"
        elif sec not in sections_run:
            outcome = "INCOMPLETE"
        elif sec_fails:
            outcome = "FAIL"
        elif sec_inc:
            outcome = "INCOMPLETE"
        elif sec_adj:
            outcome = "ADJUDICATED"
        else:
            outcome = "PASS"
        sections[sec] = {"outcome": outcome,
                         "fail": len(sec_fails),
                         "adjudicated": len(sec_adj)}
    if unadjudicated:
        overall = "FAIL"
    elif blocked_sections:
        overall = "BLOCKED"
    elif any(s["outcome"] == "INCOMPLETE"
             for s in sections.values()):
        overall = "INCOMPLETE"
    elif adjudicated:
        overall = "ADJUDICATED"
    else:
        overall = "PASS"
    exit_code = 1 if (unadjudicated or blocked_sections
                      or overall == "INCOMPLETE") else 0
    return sections, overall, exit_code


def _run(args) -> int:
    _t0 = time.monotonic()
    shotlist = json.loads(Path(args.shotlist).read_text())
    manifest = json.loads(Path(args.manifest).read_text())
    limits = json.loads(Path(args.limits).read_text())
    # v2.11 Batch 13 (W5): every verdict value this checker
    # asserts against rendered output lives in the ONE
    # deliverable spec — the migrated .get(key, DEFAULT)
    # shadow copies are deleted; a spec that cannot load or
    # lacks a required key fails the run closed (CHECK ERROR
    # via main's handler), never a silent default.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import deliverable_spec
    _spec_doc = deliverable_spec.load_spec(args.spec)
    # Batch 16 (Class A, C2): the run names the spec it
    # judged against (the final_gates discipline) — the
    # driver forwards --spec and cross-checks this line
    # against the spec it bound.
    import hashlib as _hl
    _spec_sha = _hl.sha256(
        Path(args.spec).read_bytes()).hexdigest()
    print(f"spec_sha256={_spec_sha}")
    spec_rc = _spec_doc.get("render_checks") or {}
    # H8(4): the section-B probe criteria are verdict
    # values — they live in the spec's probe_rules group.
    # Batch 16 (Class P): the shared loader requires the
    # group and every kind, so this read is direct; there
    # is no code copy to fall back to.
    probe_rules = {k: (v[0], v[1]) for k, v in
                   _spec_doc["probe_rules"].items()}
    _required_rc = ("blackscreen_mean_max", "blackscreen_std_max",
                    "highlight_min_warmth_delta",
                    "photo_min_camera_path",
                    "photo_min_scale_travel",
                    "credit_endstate_max_mean_luma",
                    "credit_endstate_min_std",
                    "docpage_min_ink_frac",
                    "text_completeness_min_span_frac",
                    "plate_pad_min_px_at_1080",
                    "plate_pad_max_px_at_1080",
                    "plate_max_lead_s",
                    "centre_content_mean_max",
                    "centre_content_std_max",
                    "centre_content_chart_mean_max",
                    "centre_content_chart_std_max",
                    "map_registration_max_drift_px_at_1080",
                    "map_line_min_on_line_frac",
                    "map_line_min_warmth_delta")
    _missing_rc = [k for k in _required_rc if k not in spec_rc]
    if _missing_rc:
        raise ValueError(f"deliverable spec render_checks "
                         f"missing keys: {_missing_rc}")
    env = manifest["env"]
    W, H = env["width"], env["height"]
    s = H / 1080.0
    fails = []
    # v2.11 (Class M1, F-43): section A runs unconditionally;
    # each B–J block marks itself in sections_run as it
    # starts. The outcome builder reads a section that never
    # ran as INCOMPLETE — at v2.10 sections recorded only
    # FAILs, so a section that produced no records (because
    # it never ran) read as PASS.
    sections_run = {"A"}
    # BLOCKED pre-check (outcome model, post-E8 fix build): pixel
    # sections B–I require the segment videos as evidence. A listed
    # video that does not exist is missing evidence — those sections
    # report BLOCKED (not FAIL, not a crash), section A still runs.
    blocked_sections = []
    segments_given = bool(args.segments)
    if args.segments:
        _segs = json.loads(Path(args.segments).read_text())
        _missing = [sg["video"] for sg in _segs if not Path(sg["video"]).exists()]
        if _missing:
            blocked_sections = list("BCDEFGHIJK")
            print(f"BLOCKED: segment video(s) missing, pixel sections "
                  f"B-J cannot run: {_missing}")
            args.segments = None

    # Programme item a: every record is stamped with the
    # section that produced it (the per-shot outcome cache
    # groups by the PRODUCING section, never by the derived
    # check_id's letter — a line whose derivation falls back
    # to "A" still belongs to the section that measured it).
    cur_sec = {"sec": "A"}

    def F(line):
        fails.append({"line": line,
                      "check_id": derive_check_id(line),
                      "sec": cur_sec["sec"]})

    incompletes = []

    def INC(line):
        # A check that ran but could not be measured
        # (UNDETERMINED): escalates as INCOMPLETE — it is
        # not a defect finding and must never read as one,
        # and it must never read as a pass either.
        incompletes.append(
            {"line": line, "check_id": derive_check_id(line),
             "sec": cur_sec["sec"]})

    man_shots = {sh["shot_id"]: sh for sh in manifest["shots"]}
    if set(man_shots) != {s_["shot_id"] for s_ in shotlist["shots"]}:
        F("manifest shot set != shot list shot set")

    # ---- per-shot outcome cache (programme item a) ----
    # A fix round re-renders only the chunks whose inputs
    # moved; re-measuring every shot of the film anyway was
    # the terminal checkers' 3–6.5 h/episode. The driver
    # hands this run a render digest per shot (derived from
    # the chunk files that fed the join) and the previous
    # run's cache: a shot whose digest still matches its
    # cache entry is REPLAYED — its recorded failure and
    # incomplete lines re-enter the run at the same loop
    # position a fresh measurement would have produced
    # them, and pass through this run's own adjudication
    # resolution — instead of being re-measured. The cache
    # is honoured only under an exact header match
    # (checker, spec, limits, shotlist, manifest, band-off
    # and adjudications hashes): any judging input that
    # changed invalidates every entry at once. Whole-film
    # questions (section A, the join/seam/audio gates in
    # the driver) are never cached.
    cache_header = {
        "checker_sha256": sha256_file(
            Path(__file__).resolve()),
        "spec_sha256": _spec_sha,
        "limits_sha256": sha256_file(args.limits),
        "shotlist_sha256": sha256_file(args.shotlist),
        "manifest_sha256": sha256_file(args.manifest),
        "band_off_sha256": sha256_file(args.band_off_segments)
        if args.band_off_segments else None,
        "adjudications_sha256": sha256_file(args.adjudications)
        if args.adjudications else None,
    }
    cache_in = None
    if args.outcomes_cache_in:
        try:
            _cache_doc = json.loads(
                Path(args.outcomes_cache_in).read_text())
            if _cache_doc.get("format") == \
                    "check_render-outcomes-cache-v1" \
                    and _cache_doc.get("header") == cache_header:
                cache_in = _cache_doc
            else:
                print("outcomes cache: header mismatch — "
                      "ignoring the cache (full re-check)")
        except (OSError, ValueError) as exc:
            print(f"outcomes cache: unreadable ({exc}) — "
                  f"ignoring the cache (full re-check)")
    shot_digests = {}
    if args.shot_digests:
        try:
            _dig = json.loads(
                Path(args.shot_digests).read_text())
            if isinstance(_dig, dict):
                shot_digests = _dig
        except (OSError, ValueError) as exc:
            print(f"shot digests: unreadable ({exc}) — "
                  f"no shot is replayed")
    skip_shots = set()
    if cache_in is not None and segments_given \
            and not blocked_sections:
        for _sid, _dg in shot_digests.items():
            _ent = (cache_in.get("shots") or {}).get(_sid)
            if _ent is not None \
                    and _ent.get("digest") == _dg:
                skip_shots.add(_sid)
    if skip_shots:
        print(f"outcomes cache: {len(skip_shots)} shot(s) "
              f"replayed from the previous run's cache "
              f"(digests unchanged); the rest are measured")

    def _replay(sec, sid):
        _ent = (cache_in.get("shots") or {}).get(sid) \
            if cache_in else None
        if not _ent:
            return
        _blk = (_ent.get("sections") or {}).get(sec) or {}
        for _line in _blk.get("fails", []):
            F(_line)
        for _line in _blk.get("incompletes", []):
            INC(_line)
        if sec == "B":
            _po = _ent.get("probe_ok")
            if _po is not None:
                probe_ok_by_shot[sid] = _po

    # ---- A) manifest checks ----
    min_font = {}
    for tpl, L in limits["templates"].items():
        for k, val in L.items():
            if "min_font" in k:
                min_font[k] = val
    for shot in shotlist["shots"]:
        sid = shot["shot_id"]
        mshot = man_shots.get(sid)
        if not mshot:
            continue
        els = mshot["elements"]
        texts = [e for e in els if e["kind"] in TEXT_KINDS]
        # complexity budgets on the rendered manifest (same caps the
        # validator enforces on the shot list — defense in depth).
        # A KineticStatement's per-line plates/texts are ONE statement
        # for budget purposes (library fix, 2026-11-23): the budgets
        # cap how many DISTINCT texts compete for the viewer at once,
        # and the statement's lines were always one text — the old
        # single element record merely counted it as one. Collapse
        # the line group to one plate + one text before counting; the
        # hug / foreign-text / plate-lead gates below still verify
        # every line element individually.
        def _collapse(es):
            # Hero diagram = one composition (panel/nodes/edges/
            # labels are one mechanism, judged by event_overlap
            # clearance + label holds).
            out, seen = [], set()
            for e in es:
                grp = None
                if ":statement-plate" in e["id"]:
                    grp = "stmt-plate"
                elif e.get("role") == "statement":
                    grp = "stmt-text"
                elif ":diagram-" in e["id"] or e["id"].endswith(":diagram-panel"):
                    grp = "diagram"
                elif ":compare-" in e["id"]:
                    grp = "compare"
                if grp:
                    if grp in seen:
                        continue
                    seen.add(grp)
                    if grp == "diagram":
                        e = {**e, "kind": "diagram-node", "role": "diagram"}
                    elif grp == "compare":
                        e = {**e, "kind": "compare-bar", "role": "compare"}
                out.append(e)
            return out
        cx = limits.get("complexity") or {}
        if cx:
            c_els = _collapse(els)
            c_texts = [e for e in c_els if e["kind"] in TEXT_KINDS]
            if len(c_els) > cx["max_elements_per_shot"]:
                F(f"{sid}: {len(c_els)} rendered elements over budget {cx['max_elements_per_shot']}")
            if len(c_texts) > cx["max_text_elements_per_shot"]:
                F(f"{sid}: {len(c_texts)} rendered text elements over budget {cx['max_text_elements_per_shot']}")
            focal = [e for e in c_texts if e["kind"] == "text" and e.get("role") != "kicker"]
            if len(focal) > cx["max_focal_text_per_shot"]:
                F(f"{sid}: {len(focal)} rendered focal text elements over budget {cx['max_focal_text_per_shot']}")
        # safe margins (§H F9): the shared geometry from
        # limits.json `global` — the same values the doc
        # branch below applies to the band. The old
        # literals (20/44/40 px) were WEAKER than the
        # shared values, so text could pass here while
        # violating the library's own margins; the credit
        # bottom exception is not preserved as a weaker
        # literal (the credit-zone reservation is the
        # separate rect test below).
        _glob_t = limits.get("global") or {}
        _mx_t = _glob_t.get("safe_margin_x_frac", 0.033) * W
        _mt_t = _glob_t.get("safe_margin_top_frac", 0.044) * H
        _mb_t = _glob_t.get("safe_margin_bottom_frac", 0.052) * H
        # Batch 16 (Class G, report #4): the credit's
        # bottom gap is judged against the LAYOUT'S OWN
        # constant (global.credit_bottom_frac — the gap
        # the layout itself places, 44 px at 1080p), not
        # the general bottom margin (56 px): the shared
        # margin judged the credit by a value its own
        # builder never used, and every honest credited
        # shot failed.
        _credit_gap_t = _glob_t.get(
            "credit_bottom_frac", 0.041) * H
        for e in texts:
            b = e["bbox"]
            if b["x"] < _mx_t or b["y"] < _mt_t or b["x"] + b["w"] > W - _mx_t:
                F(f"{e['id']}: text escapes side/top safe margin")
            bottom_gap = H - (b["y"] + b["h"])
            _mb_e = _credit_gap_t if e["kind"] == "credit" \
                else _mb_t
            _mb_tol = 0.6 if e["kind"] == "credit" else 0.0
            if bottom_gap < _mb_e - _mb_tol:
                F(f"{e['id']}: text bottom gap {bottom_gap:.0f}px < {_mb_e:.0f}px (credit-bar zone)")
            if e.get("fontSize") and e["fontSize"] < 24 * s:
                F(f"{e['id']}: font {e['fontSize']}px below absolute floor")
        # pairwise overlap among simultaneously visible text elements
        for i, a in enumerate(texts):
            for b in texts[i + 1:]:
                if a["frames"]["from"] < b["frames"]["to"] and b["frames"]["from"] < a["frames"]["to"]:
                    if overlap(a["bbox"], b["bbox"]) > 0.5:
                        F(f"{a['id']} overlaps {b['id']} while both visible")
        # plate-required roles over photos
        if shot.get("asset_id"):
            for e in texts:
                if e["kind"] == "text" and e.get("role") in {"caption", "card-title", "card-subline", "label", "quote", "attribution", "statement", "chart-title", "chart-caption"}:
                    if not e.get("plate"):
                        F(f"{e['id']}: text over photo without a plate")
        # credit-zone reservation (iterations -03/-04; end-state half
        # REPLACED in -06): a DocPage image's BASE box may never enter
        # the credit rect (inflated). The layout engine enforces this
        # at build time; this is the manifest-level mirror. Since -04
        # the push-in footprint is centred on the doc box centre (the
        # zoom never re-aims at a focus rect or shifts right). The
        # -03/-04 rule also barred the END STATE from the credit
        # rect; iteration -06 replaced it — it was satisfiable only
        # by shrinking the view (B6_C2 viewScale 0.44, page starting
        # at 18.6% of frame width). The end state may now pass
        # beneath the credit's 0.92-opaque plate, and section F below
        # proves the credit still reads on the end-state pixels.
        credit_el = next((e for e in els if e["kind"] == "credit"), None)
        doc_el = next((e for e in els if e["kind"] == "doc"), None)
        infl = None
        if credit_el and doc_el:
            cb = credit_el["bbox"]
            infl = {"x": cb["x"] - 8 * s, "y": cb["y"] - 8 * s,
                    "w": cb["w"] + 16 * s, "h": cb["h"] + 16 * s}
            if overlap(doc_el["bbox"], infl) > 0:
                F(f"{sid}: doc base box enters the credit zone")
        if doc_el:
            zoom = _eff_zoom(doc_el)
            if shot["template"] == "DocPage" and not zoom:
                F(f"{sid}: DocPage carries no push-in zoom (visible-zoom rule, iteration -05)")
            if zoom:
                db = doc_el["bbox"]
                gates = limits.get("gates") or {}

                def _req(group, key):
                    # Batch 17 (B17-6): fail-closed limits
                    # resolution. The docpage/band rules
                    # below used to read their values with
                    # literal fallbacks (gates.get(key,
                    # 1.5)) — a limits file that lost a
                    # key silently re-judged every shot by
                    # a number buried in this code. The
                    # checker carries NO fallback now: an
                    # absent value is an F line naming the
                    # key, and the judgement that needed
                    # it does not run. Production limits
                    # carry every key (verified against
                    # this file's old literals in the
                    # Batch 17 ledger), so no production
                    # verdict moves.
                    v = (limits.get(group) or {}).get(key)
                    if v is None:
                        F(f"{sid}: limits {group}.{key} is "
                          f"absent — the rule it feeds "
                          f"cannot be judged (fail closed, "
                          f"no literal fallback)")
                    return v

                band_els_a = [e for e in els
                              if e["kind"] == "band"]
                band_el_a = band_els_a[0] \
                    if band_els_a else None
                # v2.12 item 6 (remainder): the camera checks
                # are scoped by the manifest-DECLARED move
                # (doc.cam.move — the declaration the layout
                # itself wrote). The -04 centre test below
                # judged every move by the push-in rule: for
                # a pan, _eff_zoom returns the pan's END
                # centre, which deliberately does NOT equal
                # the document centre — E12's five honest
                # pan-v shots (constant zoom, centre
                # travelling on the vertical axis) all
                # false-failed doc_zoom_centre. A declared
                # pan is now judged as a pan: its zoom must
                # NOT change (the anti-relabelling control —
                # a "pan-v" whose zoom changes is a zoom
                # wearing a pan's name, and the layout's
                # pan fitting was never applied to it), and
                # its centre must travel on the declared
                # axis only.
                _cam_a = doc_el.get("cam") \
                    if isinstance(doc_el.get("cam"), dict) \
                    else None
                _move_a = (_cam_a or {}).get("move") \
                    or "push-in"

                def _pan_scoping_fail():
                    """True when a FAIL was recorded. Judges
                    a declared pan's camera record: both
                    end states present, zoom constant,
                    travel on the declared axis only."""
                    fr = (_cam_a or {}).get("from")
                    to = (_cam_a or {}).get("to")
                    if not (isinstance(fr, dict)
                            and isinstance(to, dict)
                            and all(isinstance(fr.get(k),
                                               (int, float))
                                    and isinstance(to.get(k),
                                                   (int, float))
                                    for k in ("z", "cx",
                                              "cy"))):
                        F(f"{sid}: doc zoom centre: declared "
                          f"{_move_a} carries no usable "
                          f"from/to camera states — the move "
                          f"cannot be verified")
                        return True
                    if abs(fr["z"] - to["z"]) > 0.01:
                        F(f"{sid}: doc zoom centre: declared "
                          f"{_move_a} but the zoom changes "
                          f"from z={fr['z']} to z={to['z']} "
                          f"— a pan does not zoom; the move "
                          f"is mislabelled "
                          f"(anti-relabelling control)")
                        return True
                    _off = "cx" if _move_a == "pan-v" \
                        else "cy"
                    if abs(fr[_off] - to[_off]) > 0.51:
                        F(f"{sid}: doc zoom centre: declared "
                          f"{_move_a} but the centre travels "
                          f"on the {_off} axis "
                          f"({fr[_off]} -> {to[_off]}) — a "
                          f"{_move_a} moves on one axis only")
                        return True
                    return False

                def _pan_zoom_scoping_fail():
                    """True when a FAIL was recorded. Judges
                    a declared pan-zoom's camera record
                    (programme item (b), 2026-12-05): the
                    layout's pan-zoom lands on the LAST
                    spoken region, whose centre is by
                    construction NOT the document centre,
                    so the -04 centre test false-fails
                    every honest band-less pan-zoom whose
                    last region sits off-centre (E12's
                    three band-less pan-zooms passed only
                    because their last region happened to
                    be the page centre). What remains
                    checkable at the manifest level is the
                    record's own consistency: both end
                    states present, and the move actually
                    travels or actually zooms — a record
                    with neither is not the declared move
                    (the >= 0.25 zoom-change rule itself
                    is enforced by the visible-zoom test
                    below, which reads the same states)."""
                    fr = (_cam_a or {}).get("from")
                    to = (_cam_a or {}).get("to")
                    if not (isinstance(fr, dict)
                            and isinstance(to, dict)
                            and all(isinstance(fr.get(k),
                                               (int, float))
                                    and isinstance(to.get(k),
                                                   (int, float))
                                    for k in ("z", "cx",
                                              "cy"))):
                        F(f"{sid}: doc zoom centre: declared "
                          f"pan-zoom carries no usable "
                          f"from/to camera states — the move "
                          f"cannot be verified")
                        return True
                    _travel = max(abs(fr["cx"] - to["cx"]),
                                  abs(fr["cy"] - to["cy"]))
                    if abs(fr["z"] - to["z"]) < 0.25 - 0.011 \
                            and _travel <= 0.51:
                        F(f"{sid}: doc zoom centre: declared "
                          f"pan-zoom neither travels "
                          f"(centre moves {_travel:.2f}px) "
                          f"nor zooms (z {fr['z']} -> "
                          f"{to['z']}) — the move is "
                          f"mislabelled (anti-relabelling "
                          f"control)")
                        return True
                    return False

                if band_el_a is None:
                    # LAYOUT TEST (iteration -04): for a BAND-LESS
                    # DocPage the push-in's landing is the document's
                    # own centre. The layout engine records where the
                    # doc centre lands as (zoom.cx, zoom.cy); it must
                    # equal the doc box centre (0.51 px = manifest
                    # rounding). v2.12: scoped by the declared
                    # move — a pull-out ends on the full view
                    # (the same centred end state), a pan is
                    # judged by the pan rules above.
                    if _move_a in ("pan-h", "pan-v"):
                        _pan_scoping_fail()
                    elif _move_a == "pan-zoom":
                        _pan_zoom_scoping_fail()
                    elif (abs(zoom["cx"] - (db["x"] + db["w"] / 2)) > 0.51
                            or abs(zoom["cy"] - (db["y"] + db["h"] / 2)) > 0.51):
                        F(f"{sid}: doc zoom centre is not the document centre")
                else:
                    # BANDED LANDING TEST (format v2.0, flaw F1):
                    # reconstruct the band's end rect with the
                    # renderer's exact formula — screen(p) =
                    # C + z*(p - F) with C = (zoom.cx, zoom.cy) the
                    # landed doc centre and F the base doc centre —
                    # and require the FULL band inside the frame's
                    # safe margins. On the shipped E6 this test fails
                    # for 8 of 9 banded shots (76–98% of the band
                    # visible); the -04 centre test it replaces could
                    # not see the defect at all.
                    #
                    # Batch 16 (Class G, report #4): the test is
                    # MOVE-AWARE, mirroring the layout's own rules
                    # (src/contracts.mjs camera_move): a PAN's band
                    # is deliberately NOT required to fit at once —
                    # the layout fits each end framing to its own
                    # HALF of the band inside the safe frame, so
                    # the checker judges the first half at the
                    # from-state and the last half at the to-state;
                    # a PULL-OUT ends on the full view, whose band
                    # is judged against the FRAME (the layout's
                    # containsAt), not the safe margins. Judging
                    # every move by the push-in rule false-failed
                    # honest pans and pull-outs.
                    fx = db["x"] + db["w"] / 2
                    fy = db["y"] + db["h"] / 2
                    _smx = _req("global", "safe_margin_x_frac")
                    _smt = _req("global", "safe_margin_top_frac")
                    _smb = _req("global", "safe_margin_bottom_frac")
                    _band_ok = None not in (_smx, _smt, _smb)
                    if _band_ok:
                        mx, mt, mb = _smx * W, _smt * H, _smb * H
                    # (_cam_a / _move_a are computed once,
                    # above the band-less/banded split.)
                    # A banded pan carries the same
                    # anti-relabelling control as a band-less
                    # one: a "pan" whose zoom changes was
                    # never fitted by the layout's pan rules,
                    # so the half-band judgements below would
                    # be judging a move that does not exist.
                    if _move_a in ("pan-h", "pan-v"):
                        _pan_scoping_fail()
                    elif _move_a == "pan-zoom":
                        _pan_zoom_scoping_fail()

                    def _rect_at_state(state, rect):
                        zz = state["z"]
                        return (
                            state["cx"] + zz * (rect["x"] - fx),
                            state["cx"] + zz * (rect["x"]
                                                 + rect["w"] - fx),
                            state["cy"] + zz * (rect["y"] - fy),
                            state["cy"] + zz * (rect["y"]
                                                 + rect["h"] - fy))

                    def _band_fail(what, rect_scr, bounds):
                        F(
                            f"{sid}: highlight band leaves the "
                            f"frame at the end of the zoom "
                            f"({what} rect x {rect_scr[0]:.0f}.."
                            f"{rect_scr[1]:.0f}, y "
                            f"{rect_scr[2]:.0f}..{rect_scr[3]:.0f}; "
                            f"allowed x {bounds[0]:.0f}.."
                            f"{bounds[1]:.0f}, y {bounds[2]:.0f}.."
                            f"{bounds[3]:.0f}) "
                            f"(band-in-frame rule, format v2.0)")

                    # Batch 17 (B17-6): EVERY band is judged,
                    # not only the first — a second band
                    # leaving the frame passed when the
                    # first was clean (Hark G medium).
                    for _band_el in band_els_a:
                        bb = _band_el["bbox"]
                        # Programme item (b): a pan-zoom's band
                        # is fitted by the layout exactly like a
                        # pan's — first region inside the
                        # from-framing, last lines inside the
                        # to-framing (contracts.mjs camera_move)
                        # — so it takes the same half-and-half
                        # judgement, on the axis the declared
                        # states actually travel.
                        _travelling = _move_a in (
                            "pan-h", "pan-v", "pan-zoom")
                        if _band_ok and _travelling \
                                and _cam_a is not None \
                                and isinstance(
                                    _cam_a.get("from"), dict):
                            if _move_a == "pan-h":
                                _axis = "x"
                            elif _move_a == "pan-v":
                                _axis = "y"
                            else:
                                _fr0 = _cam_a["from"]
                                _to0 = _cam_a.get("to") or {}
                                _axis = "x" if abs(
                                    (_to0.get("cx") or 0)
                                    - (_fr0.get("cx") or 0)) \
                                    >= abs((_to0.get("cy") or 0)
                                           - (_fr0.get("cy")
                                              or 0)) else "y"
                            _half = dict(bb)
                            _first = dict(bb)
                            if _axis == "x":
                                _half["x"] = bb["x"] + bb["w"] / 2
                                _half["w"] = bb["w"] / 2
                                _first["w"] = bb["w"] / 2
                            else:
                                _half["y"] = bb["y"] + bb["h"] / 2
                                _half["h"] = bb["h"] / 2
                                _first["h"] = bb["h"] / 2
                            _safe = (mx, W - mx, mt, H - mb)
                            _r_to = _rect_at_state(zoom, _half)
                            if _r_to[0] < _safe[0] - 2 \
                                    or _r_to[1] > _safe[1] + 2 \
                                    or _r_to[2] < _safe[2] - 2 \
                                    or _r_to[3] > _safe[3] + 2:
                                _band_fail("band last-half end",
                                           _r_to, _safe)
                            _r_from = _rect_at_state(
                                _cam_a["from"], _first)
                            if _r_from[0] < _safe[0] - 2 \
                                    or _r_from[1] > _safe[1] + 2 \
                                    or _r_from[2] < _safe[2] - 2 \
                                    or _r_from[3] > _safe[3] + 2:
                                _band_fail("band first-half start",
                                           _r_from, _safe)
                        elif _band_ok and _move_a == "pull-out":
                            _r_full = _rect_at_state(zoom, bb)
                            _frame = (0, W, 0, H)
                            if _r_full[0] < _frame[0] - 2 \
                                    or _r_full[1] > _frame[1] + 2 \
                                    or _r_full[2] < _frame[2] - 2 \
                                    or _r_full[3] > _frame[3] + 2:
                                _band_fail("band end", _r_full,
                                           _frame)
                        elif _band_ok:
                            _r_full = _rect_at_state(zoom, bb)
                            _safe = (mx, W - mx, mt, H - mb)
                            if _r_full[0] < _safe[0] - 2 \
                                    or _r_full[1] > _safe[1] + 2 \
                                    or _r_full[2] < _safe[2] - 2 \
                                    or _r_full[3] > _safe[3] + 2:
                                _band_fail("band end", _r_full,
                                           _safe)
                # LAYOUT TEST (iteration -05): the end zoom must sit
                # inside the visible band — the -04 samples shipped
                # z = 1.00–1.10 and the pages read as static. Format
                # v2.0: a BANDED shot whose band cannot fit at 1.5
                # may land lower, but never below
                # gates.docpage_band_fit_min_zoom.
                zmin = _req("gates", "docpage_min_end_zoom")
                if band_el_a is not None:
                    zmin = _req("gates",
                                "docpage_band_fit_min_zoom")
                zmax = _req("gates", "docpage_max_end_zoom")
                _z_ok = zmin is not None and zmax is not None
                # Batch 16 (Class G, report #4): the end-zoom
                # range is the PUSH-IN's rule. The layout's
                # other moves have their own end states
                # (contracts.mjs camera_move): a pull-out
                # ENDS at z = 1 by construction, a pan holds
                # a constant band-fit z, a pan-zoom's ends
                # sit in the band-fit range with a >= 0.25
                # change. Judging them by [1.15, 2.0]
                # false-failed every honest pull-out.
                _cam_z = doc_el.get("cam") \
                    if isinstance(doc_el.get("cam"), dict) \
                    else None
                _move_z = (_cam_z or {}).get("move") \
                    or "push-in"
                _from_z = ((_cam_z or {}).get("from") or {}) \
                    .get("z")
                if _z_ok and _move_z == "pull-out":
                    if abs(zoom["z"] - 1.0) > 0.011:
                        F(f"{sid}: pull-out end zoom "
                          f"{zoom['z']} is not the full "
                          f"view (z = 1) (visible-zoom rule)")
                elif _z_ok and _move_z in ("pan-h", "pan-v"):
                    if not (zmin - 0.011 <= zoom["z"]
                            <= zmax + 0.011):
                        F(f"{sid}: pan end zoom {zoom['z']} "
                          f"outside [{zmin}, {zmax}] "
                          f"(visible-zoom rule)")
                    elif _from_z is not None \
                            and abs(zoom["z"] - _from_z) \
                            > 0.011:
                        F(f"{sid}: pan zoom changes "
                          f"({_from_z} -> {zoom['z']}) — a "
                          f"pan holds a constant z "
                          f"(visible-zoom rule)")
                elif _z_ok and _move_z == "pan-zoom":
                    if not (zmin - 0.011 <= zoom["z"]
                            <= zmax + 0.011):
                        F(f"{sid}: pan-zoom end zoom "
                          f"{zoom['z']} outside [{zmin}, "
                          f"{zmax}] (visible-zoom rule)")
                    elif _from_z is not None \
                            and abs(zoom["z"] - _from_z) \
                            < 0.25 - 0.011:
                        F(f"{sid}: pan-zoom zoom change "
                          f"{abs(zoom['z'] - _from_z):.2f} "
                          f"below the 0.25 minimum "
                          f"(visible-zoom rule)")
                elif _z_ok and not (zmin - 0.011 <= zoom["z"] <= zmax + 0.011):
                    F(f"{sid}: doc end zoom {zoom['z']} outside [{zmin}, {zmax}] (visible-zoom rule)")
                # LAND + HOLD + SIZE FLOORS (iteration -06): the
                # layout records the landing time as zoom.land_s; the
                # final state must then hold for the D6 reading time
                # of the shot's caption (floored), and the document
                # must start readable and land big (either dimension
                # may satisfy a floor).
                if shot["template"] == "DocPage":
                    cap_t = ((shot.get("props") or {}).get("caption") or {}).get("text", "")
                    cap_words = sum(1 for t in cap_t.split() if any(c.isalnum() for c in t))
                    _mh = _req("global", "min_hold_s")
                    _hw = _req("global", "hold_words_per_second")
                    land = zoom.get("land_s")
                    if land is None:
                        F(f"{sid}: DocPage zoom carries no land_s — the push-in would "
                                     f"run the whole shot and leave no reading hold (iteration -06)")
                    elif _mh is not None and _hw is not None:
                        need = max(_mh,
                                   cap_words / _hw if cap_t else 0)
                        if shot["duration_s"] - land < need - 0.011:
                            F(f"{sid}: DocPage final state holds "
                                         f"{shot['duration_s'] - land:.2f}s < required {need:.2f}s (land-and-hold, iteration -06)")
                    sw, sh_ = db["w"] / W * 100, db["h"] / H * 100
                    ew, eh = sw * zoom["z"], sh_ * zoom["z"]
                    _swf = _req("gates", "docpage_min_start_width_frac")
                    _shf = _req("gates", "docpage_min_start_height_frac")
                    _ewf = _req("gates", "docpage_min_end_width_frac")
                    _ehf = _req("gates", "docpage_min_end_height_frac")
                    if None not in (_swf, _shf) and (
                            sw < _swf * 100
                            and sh_ < _shf * 100):
                        F(f"{sid}: DocPage starts too small ({sw:.1f}%W / {sh_:.1f}%H) (iteration -06)")
                    if None not in (_ewf, _ehf) and (
                            ew < _ewf * 100
                            and eh < _ehf * 100):
                        F(f"{sid}: DocPage end state too small ({ew:.1f}%W / {eh:.1f}%H) (iteration -06)")
                    # Batch 17 (B17-6): the draw-window rule
                    # judges EVERY band, as the landing test
                    # above now does — the first-band-only
                    # form let a later band snap on whole.
                    _draw_min = _req("gates",
                                     "docpage_band_min_draw_s")
                    for band_el in band_els_a:
                        draw = band_el.get("draw")
                        if not draw:
                            F(f"{sid}: DocPage band carries no draw window — the highlight "
                                         f"would appear as a complete rectangle (iteration -06)")
                        elif _draw_min is not None and draw["to"] - draw["from"] < _draw_min - 0.011:
                            F(f"{sid}: DocPage band draw window "
                                         f"{draw['to'] - draw['from']:.2f}s below the minimum (iteration -06)")
        # statement token integrity (iteration -03 mirror of the
        # layout/validator rule): one data word per rendered token.
        for e in els:
            if e["kind"] == "text" and e.get("role") == "statement" and e.get("words"):
                tokens = (e.get("text") or "").split()
                wlist = e["words"]
                if len(wlist) != len(tokens) or any(w["text"] != t for w, t in zip(wlist, tokens)):
                    F(f"{e['id']}: statement words do not pair 1:1 with rendered tokens")
        # PLATE-HUG GATE (format v2.0, flaw F2): every hug-class
        # plate's padding around the text it carries must sit
        # inside [gates.plate_pad_min_px_at_1080,
        # gates.plate_pad_max_px_at_1080] on every side. On the
        # shipped E6 the PhotoCard card plate was a fixed-width
        # slab: right padding up to 514 px, plate up to 3.7x the
        # text area. The chart scaffold's plate is excluded by id:
        # it is a full-safe-area DATA panel (the chart, its axis
        # and its caption are the content), not a text plate — the
        # distinction is recorded in docs/FROZEN_FORMAT_V1.md.
        gates_a = limits.get("gates") or {}
        pad_min = spec_rc["plate_pad_min_px_at_1080"] * s
        pad_max = spec_rc["plate_pad_max_px_at_1080"] * s
        for e in els:
            if e["kind"] == "credit" and e.get("rule"):
                r = e["rule"]
                if not (pad_min - 0.6 <= r["padX"] <= pad_max + 0.6
                        and pad_min - 0.6 <= r["padY"] <= pad_max + 0.6):
                    F(f"{e['id']}: credit plate padding ({r['padX']}/{r['padY']}px) "
                                 f"outside [{pad_min:.0f}, {pad_max:.0f}]px (plate-hug rule, format v2.0)")
                continue
            if e["kind"] != "plate" or e["id"].endswith((":chart-plate", ":diagram-panel", ":compare-plate")):
                continue
            pb = e["bbox"]
            kids = [t for t in els
                    if t["kind"] in TEXT_KINDS and t.get("plate")
                    and t["bbox"]["x"] >= pb["x"] - 1 and t["bbox"]["y"] >= pb["y"] - 1
                    and t["bbox"]["x"] + t["bbox"]["w"] <= pb["x"] + pb["w"] + 1
                    and t["bbox"]["y"] + t["bbox"]["h"] <= pb["y"] + pb["h"] + 1]
            if not kids:
                continue
            ux0 = min(t["bbox"]["x"] for t in kids)
            uy0 = min(t["bbox"]["y"] for t in kids)
            ux1 = max(t["bbox"]["x"] + t["bbox"]["w"] for t in kids)
            uy1 = max(t["bbox"]["y"] + t["bbox"]["h"] for t in kids)
            pads = (ux0 - pb["x"], (pb["x"] + pb["w"]) - ux1,
                    uy0 - pb["y"], (pb["y"] + pb["h"]) - uy1)
            if min(pads) < pad_min - 0.6 or max(pads) > pad_max + 0.6:
                F(f"{e['id']}: plate padding L{pads[0]:.0f} "
                             f"R{pads[1]:.0f} T{pads[2]:.0f} B{pads[3]:.0f}px outside "
                             f"[{pad_min:.0f}, {pad_max:.0f}]px — the plate must hug "
                             f"its text (plate-hug rule, format v2.0)")
            # The PLATE-LEAD gate itself runs ONCE, in the unified
            # pass below (early-detection block): per element over
            # the union of contained and id-paired kids — the
            # window_gates pairing, so the two tools cannot
            # disagree (v2.6 red-team A4).
        # EARLY-DETECTION additions (owner-approved build, 2026-11-23;
        # docs/DECISIONS.md): two manifest checks that need no pixels.
        # (1) PLATE vs FOREIGN TEXT — a plate may cover only the text
        # it backs. The E7 court DocPage's caption plate sat on the
        # credit's glyphs while the two text boxes never overlapped
        # in the manifest, so the text-vs-text check above could not
        # see it: the covering element was the plate itself.
        # (2) ORPHAN PLATE + PLATE-LEAD — a plate whose content the
        # layout placed outside its box (or that carries nothing at
        # all) escapes a containment-only pairing. Pair by element
        # id as well (X:value-plate backs X:value and X:value-*),
        # fail a plate with no identifiable content, and apply the
        # plate_max_lead_s lead gate PER ELEMENT to the union of
        # contained and id-paired content — the one pairing, shared
        # with tools/window_gates.py (v2.6 red-team A4).
        fps_e = env.get("fps", 30)
        lead_e = int(round(spec_rc["plate_max_lead_s"] * fps_e))

        def _onset_of(kid, _shot=shot, _fps=fps_e):
            if kid.get("role") == "statement":
                for key in ("wordTimes", "groupTimes"):
                    times = kid.get(key)
                    if times:
                        return int(round(times[0]["at"] * _fps))
                st = ((_shot.get("props") or {}).get("statement") or {})
                for key in ("words", "groups"):
                    times = st.get(key)
                    if times:
                        return int(round(times[0]["at"] * _fps))
            return kid["frames"]["from"]

        for e in els:
            if e["kind"] != "plate" or e["id"].endswith((":chart-plate", ":diagram-panel", ":compare-plate")):
                continue
            pb = e["bbox"]
            for t in texts:
                if not (e["frames"]["from"] < t["frames"]["to"]
                        and t["frames"]["from"] < e["frames"]["to"]):
                    continue
                ov = overlap(pb, t["bbox"])
                if ov <= 0.5:
                    continue
                tarea = t["bbox"]["w"] * t["bbox"]["h"]
                if tarea and ov / tarea >= 0.9:
                    continue  # the plate's own text, sitting inside it
                F(f"{e['id']}: plate covers foreign text "
                             f"{t['id']} ({ov:.0f}px^2 while both are "
                             f"visible) — a plate may back only its own "
                             f"text (early-detection layer, 2026-11-23)")
            # PLATE-LEAD, THE ONE PASS (v2.6 red-team A4): the
            # plate's kids are the UNION of the geometrically
            # contained text elements and the id-paired ones —
            # exactly tools/window_gates.py's pairing (the shared
            # data-level contract), with the stem derived the same
            # way (first "-plate" removed). The v2.5 form ran the
            # contained pairing inside the hug loop and SKIPPED
            # this id-paired pass entirely for any plate that had
            # a contained kid, so a late id-paired element outside
            # the bbox passed here while window_gates failed the
            # same files. Per-element, from the plate's
            # FULL-OPACITY frame — never the minimum onset of the
            # group (post-E8 fix build rule, unchanged).
            stem = (e["id"].replace("-plate", "", 1)
                    if "-plate" in e["id"] else e["id"])
            kids = {}
            for t in els:
                if t["kind"] not in ("text", "icon"):
                    continue
                tb = t["bbox"]
                contained = (
                    tb["x"] >= pb["x"] - 1 and tb["y"] >= pb["y"] - 1
                    and tb["x"] + tb["w"] <= pb["x"] + pb["w"] + 1
                    and tb["y"] + tb["h"] <= pb["y"] + pb["h"] + 1)
                # A kid carrying its OWN plate (value-label
                # under value-label-plate) is not this plate's
                # kid: own-word label timing (tenth audit)
                # lands the label seconds after the value, and
                # pairing it to value-plate made plate_lead
                # contradict own-word sync (E21 r4, 8 shots).
                own_plate = any(
                    o["kind"] == "plate"
                    and o["id"] == t["id"] + "-plate"
                    for o in els)
                paired = (t["id"] == stem
                          or (t["id"].startswith(stem + "-")
                              and not own_plate))
                if contained and paired:
                    kids[t["id"]] = (t, "contained + id-paired")
                elif contained:
                    kids[t["id"]] = (t, "contained")
                elif paired:
                    kids[t["id"]] = (t, "id-paired")
            if not kids:
                F(f"{e['id']}: plate carries no identifiable "
                             f"content — no text element is contained in "
                             f"it or paired with it by id "
                             f"(early-detection layer, 2026-11-23)")
                continue
            full_opacity_e = e["frames"]["from"] + PLATE_FADE_FRAMES
            for kid, origin in kids.values():
                onset_k = _onset_of(kid)
                if full_opacity_e < onset_k - lead_e:
                    F(f"{sid}: plate {e['id']} reaches full opacity at frame "
                      f"{full_opacity_e} but element {kid['id']} it backs "
                      f"({origin}) lands at frame {onset_k} — the plate "
                      f"leads this "
                      f"element by {(onset_k - full_opacity_e) / fps_e:.2f}s, "
                      f"over plate_max_lead_s "
                      f"{spec_rc['plate_max_lead_s']} "
                      f"(plate-lead gate, per-element; "
                      f"post-E8 fix build)")
        # MAPSHOT GLUE RECORD (format v2.0, flaw F5): a path element
        # must record its points in MAP space and the map element
        # must carry the camera the renderer drives both layers
        # with. Before v2.0 the manifest recorded neither, and the
        # route was drawn in screen space over a moving map.
        if shot["template"] == "MapShot":
            path_el_a = next((e for e in els if e["kind"] == "path"), None)
            map_el_a = next((e for e in els if e["kind"] == "map"), None)
            if path_el_a is not None:
                if path_el_a.get("space") != "map" or not path_el_a.get("points"):
                    F(f"{sid}: route path carries no map-space points — the route "
                                 f"must be recorded in the map's coordinate space so it can be "
                                 f"drawn inside the map's transformed layer (format v2.0)")
                if not (map_el_a or {}).get("camera"):
                    F(f"{sid}: map element carries no camera record — the route "
                                 f"and the map must share one recorded camera (format v2.0)")
    print(f"manifest checks: {sum(len(sh['elements']) for sh in manifest['shots'])} elements across {len(man_shots)} shots")

    # ---- B) pixel probe ----
    probed = 0
    probe_ok_by_shot = {}
    if args.segments:
        sections_run.add("B")
        cur_sec["sec"] = "B"
        segments = json.loads(Path(args.segments).read_text())
        gates_b = limits.get("gates") or {}
        with tempfile.TemporaryDirectory() as td:
            for seg in segments:
                video = seg["video"]
                starts = {sh["shot_id"]: sh["start_frame"] for sh in seg["shots"]}
                for sh in seg["shots"]:
                    sid = sh["shot_id"]
                    if sid in skip_shots:
                        _replay("B", sid)
                        continue
                    mshot = man_shots.get(sid)
                    if not mshot:
                        F(f"probe: {sid} not in manifest")
                        continue
                    probe_ok_by_shot.setdefault(sid, True)
                    for el in mshot["elements"]:
                        # Rule-chosen timestamp (root-fix build):
                        # start +ε for plates/texts, completion for
                        # statements and charts — see probe_frame.
                        mid = probe_frame(el, seg.get("fps", 30), gates_b)
                        gframe = starts[sid] + mid
                        png = Path(td) / f"{sid}-{el['id'].split(':')[-1]}.png"
                        if not extract_frame_png(
                                video, gframe, seg.get("fps", 30),
                                png):
                            raise subprocess.CalledProcessError(
                                1, "ffmpeg")
                        img = np.asarray(Image.open(png).convert("L"), dtype=np.float64)
                        ih, iw = img.shape
                        kx, ky = iw / W, ih / H
                        b = el["bbox"]
                        x0, y0 = int(b["x"] * kx), int(b["y"] * ky)
                        x1, y1 = max(x0 + 2, int((b["x"] + b["w"]) * kx)), max(y0 + 2, int((b["y"] + b["h"]) * ky))
                        region = img[y0:y1, x0:x1]
                        std, mean = float(region.std()), float(region.mean())
                        if el["kind"] not in probe_rules:
                            raise ValueError(
                                f"manifest element kind "
                                f"{el['kind']!r} has no "
                                "probe rule in the "
                                "deliverable spec — the "
                                "spec governs every probed "
                                "kind (v2.11 Batch 16, "
                                "Class P)")
                        min_std, min_mean = probe_rules[
                            el["kind"]]
                        ok = std >= min_std and (min_mean is None or mean >= min_mean)
                        probed += 1
                        if not ok:
                            probe_ok_by_shot[sid] = False
                            F(
                                f"probe {el['id']} @frame {gframe}: std={std:.1f} mean={mean:.1f} "
                                f"(needs std>={min_std}" + (f", mean>={min_mean}" if min_mean else "") + ")")
        print(f"pixel probe: {probed} elements probed on rendered files")

    # ---- C) black-screen gate (per-shot midpoint, text-only shots) ----
    if args.segments:
        sections_run.add("C")
        cur_sec["sec"] = "C"
        segments = json.loads(Path(args.segments).read_text())
        gates = limits.get("gates") or {}
        mean_max = spec_rc["blackscreen_mean_max"]
        std_max = spec_rc["blackscreen_std_max"]
        shotlist_by_id = {s_["shot_id"]: s_ for s_ in shotlist["shots"]}
        with tempfile.TemporaryDirectory() as td:
            for seg in segments:
                starts = {sh["shot_id"]: sh["start_frame"] for sh in seg["shots"]}
                for sh in seg["shots"]:
                    sid = sh["shot_id"]
                    if sid in skip_shots:
                        _replay("C", sid)
                        continue
                    mshot = man_shots.get(sid)
                    srec = shotlist_by_id.get(sid)
                    if not mshot or not srec:
                        continue
                    dur_frames = round(srec["duration_s"] * seg.get("fps", 30))
                    mid = starts[sid] + dur_frames // 2
                    png = Path(td) / f"bs-{sid}.png"
                    if not extract_frame_png(
                            seg["video"], mid, seg.get("fps", 30),
                            png):
                        raise subprocess.CalledProcessError(
                            1, "ffmpeg")
                    img = np.asarray(Image.open(png).convert("L"), dtype=np.float64)
                    mean, std = float(img.mean()), float(img.std())
                    # Edge-flash defect: midpoint neighbours'
                    # edge bands vs the midpoint's — a
                    # single-frame edge spike fails even
                    # when every other gate passed.
                    _edge = [edge_band_mean(img)]
                    for _df in (-1, 1):
                        _png = Path(td) / f"ef-{sid}-{_df}.png"
                        if extract_frame_png(
                                seg["video"], mid + _df,
                                seg.get("fps", 30), _png):
                            _edge.append(edge_band_mean(
                                np.asarray(
                                    Image.open(_png).convert("L"),
                                    dtype=np.float64)))
                    if len(_edge) == 3 and edge_flash_verdict(
                            _edge[1], _edge[0], _edge[2]) == "flash":
                        F(f"edge-flash gate {sid}: single-frame "
                          f"edge-band spike at midpoint "
                          f"(prev={_edge[1]:.1f} mid={_edge[0]:.1f} "
                          f"next={_edge[2]:.1f}) — visual edge "
                          f"defect, not a designed transition")
                    has_image = any(e["kind"] in ("photo", "doc", "map") for e in mshot["elements"])
                    tag = "image" if has_image else "TEXT-ONLY"
                    print(f"black-screen gate: {sid} midpoint mean={mean:.1f} std={std:.1f} [{tag}]")
                    # RECALIBRATION (root-fix build, 2026-11-23): a
                    # dark midpoint is a designed state when every
                    # element of the shot passed its own section B
                    # probe in this run — the designed content
                    # provably reached the screen (E1 calibration:
                    # two bare QuoteCards measured 21.5/11.1 and
                    # 21.7/12.2 at midpoint with the quote fully
                    # legible; the statistic alone cannot tell a
                    # quiet designed frame from an empty one). When
                    # any element probe failed, or the shot was not
                    # probed, the statistic still fails the shot.
                    if (not has_image and mean < mean_max and std < std_max
                            and probe_ok_by_shot.get(sid)):
                        print(f"black-screen gate: {sid} dark midpoint accepted — every "
                              f"element passed its section B probe (designed frame, "
                              f"root-fix recalibration)")
                        continue
                    if not has_image and mean < mean_max and std < std_max:
                        F(
                            f"black-screen gate {sid}: midpoint frame near-black "
                            f"(mean={mean:.1f} < {mean_max}, std={std:.1f} < {std_max}) on a text-only shot")

    # ---- D) highlight proof (iteration -05; draw-on proof -06) ----
    if args.segments:
        sections_run.add("D")
        cur_sec["sec"] = "D"
        import math

        def spring_progress(u):
            u = min(1.0, max(0.0, u))
            raw = 1.0 - (1.0 + 6.0 * u) * math.exp(-6.0 * u)
            return raw / (1.0 - 7.0 * math.exp(-6.0))

        def _draw_early_bounds(doc_el, bounds_px, kx, ky,
                               t_s, duration_s):
            """The band's bounds at an EARLY frame, from
            its measured end-state bounds (Batch 17,
            B17-6): invert the measured bounds through
            the END camera state (the landed state the
            containment proof assumes) to the band's
            base rect, then map that rect through the
            camera state at t_s, reconstructed with the
            renderer's spring — the same reconstruction
            face_overlap.doc_chain performs (cam record:
            from->to over land_s; legacy zoom: 1->z with
            the centre travelling doc-centre->(cx, cy)).
            Returns pixel bounds, or None when the
            camera record cannot be reconstructed (the
            proof is then INCOMPLETE, never judged on
            the end-state rect). With no camera record
            at all, the renderer's <= 1.05 drift is
            inside the zones' own slack (drawn factor
            0.85, undrawn offset +0.18) and the measured
            bounds stand."""
            if doc_el is None:
                return bounds_px
            db = doc_el.get("bbox") or {}
            if not all(isinstance(db.get(k), (int, float))
                       for k in ("x", "y", "w", "h")):
                return None
            fx = db["x"] + db["w"] / 2
            fy = db["y"] + db["h"] / 2
            cam = doc_el.get("cam") \
                if isinstance(doc_el.get("cam"), dict) \
                else None
            zoom_rec = doc_el.get("zoom") \
                if isinstance(doc_el.get("zoom"), dict) \
                else None
            zend = _eff_zoom(doc_el)
            if zend is None:
                if cam is None and zoom_rec is None:
                    return bounds_px
                return None
            if not all(isinstance(zend.get(k), (int, float))
                       for k in ("z", "cx", "cy")) \
                    or zend["z"] == 0:
                return None
            bx, by, bw, bh = bounds_px
            gx0 = fx + (bx / kx - zend["cx"]) / zend["z"]
            gx1 = fx + ((bx + bw) / kx
                        - zend["cx"]) / zend["z"]
            gy0 = fy + (by / ky - zend["cy"]) / zend["z"]
            gy1 = fy + ((by + bh) / ky
                        - zend["cy"]) / zend["z"]
            if cam is not None:
                fr, to = cam.get("from"), cam.get("to")
                if not (isinstance(fr, dict)
                        and isinstance(to, dict)) \
                        or not all(
                        isinstance(fr.get(k), (int, float))
                        and isinstance(to.get(k),
                                       (int, float))
                        for k in ("z", "cx", "cy")):
                    return None
                win = cam.get("land_s") \
                    or zend.get("land_s") or duration_s
                p = spring_progress(t_s / win) \
                    if win else 1.0
                zs = fr["z"] + (to["z"] - fr["z"]) * p
                cxs = fr["cx"] + (to["cx"] - fr["cx"]) * p
                cys = fr["cy"] + (to["cy"] - fr["cy"]) * p
            elif zoom_rec is not None:
                if not all(isinstance(zoom_rec.get(k),
                                       (int, float))
                           for k in ("z", "cx", "cy")):
                    return None
                win = zoom_rec.get("land_s") or duration_s
                p = spring_progress(t_s / win) \
                    if win else 1.0
                zs = 1.0 + (zoom_rec["z"] - 1.0) * p
                cxs = fx + (zoom_rec["cx"] - fx) * p
                cys = fy + (zoom_rec["cy"] - fy) * p
            else:
                return None
            ex0 = cxs + zs * (gx0 - fx)
            ex1 = cxs + zs * (gx1 - fx)
            ey0 = cys + zs * (gy0 - fy)
            ey1 = cys + zs * (gy1 - fy)
            return (int(round(min(ex0, ex1) * kx)),
                    int(round(min(ey0, ey1) * ky)),
                    int(round(abs(ex1 - ex0) * kx)),
                    int(round(abs(ey1 - ey0) * ky)))

        segments = json.loads(Path(args.segments).read_text())
        # v2.12 item 6 (remainder): the highlight oracle's
        # reference frames come from BAND-OFF renders of
        # the same shots (render_chunks --band-off): a
        # variant project whose band PAINT is suppressed
        # with the layout — camera included — identical,
        # so the differential isolates exactly the painted
        # band. The map is shot_id -> {video, first_frame,
        # start_frame}: the frame for a shot-local frame L
        # sits at index start_frame + L - first_frame in
        # the band-off video (first_frame is the main
        # composition frame the band-off video starts at —
        # 0 for a whole-segment render, the with-frame
        # itself for a single-frame render). A supplied but
        # unreadable file leaves the map empty: every
        # banded shot then reports UNDETERMINED rather
        # than borrowing a neighbour's frame.
        band_off = {}
        if args.band_off_segments:
            try:
                _bo = json.loads(
                    Path(args.band_off_segments).read_text())
                for _sg in _bo.get("segments", []):
                    for _sh in _sg.get("shots", []):
                        band_off[_sh["shot_id"]] = {
                            "video": _sg["video"],
                            "first_frame": int(
                                _sg.get("first_frame", 0)),
                            "start_frame": int(
                                _sh["start_frame"])}
            except (OSError, ValueError, KeyError,
                    TypeError) as exc:
                print(f"highlight proof: band-off segments "
                      f"file unreadable ({exc}) — every "
                      f"banded shot is UNDETERMINED")
                band_off = {}
        gates = limits.get("gates") or {}
        warm_min = spec_rc["highlight_min_warmth_delta"]
        shotlist_by_id = {s_["shot_id"]: s_ for s_ in shotlist["shots"]}
        with tempfile.TemporaryDirectory() as td:
            for seg in segments:
                fps = seg.get("fps", 30)
                starts = {sh["shot_id"]: sh["start_frame"] for sh in seg["shots"]}
                for sh in seg["shots"]:
                    sid = sh["shot_id"]
                    if sid in skip_shots:
                        _replay("D", sid)
                        continue
                    mshot = man_shots.get(sid)
                    srec = shotlist_by_id.get(sid)
                    if not mshot or not srec or srec["template"] != "DocPage":
                        continue
                    bands = [e for e in mshot["elements"]
                             if e["kind"] == "band"]
                    if not bands:
                        # A DocPage may legitimately carry NO band:
                        # a document shown as evidence while the
                        # narration names it but quotes no line (a
                        # band would highlight unspoken lines). That
                        # must be DECLARED in the data as
                        # props.band_none (validator-enforced); an
                        # undeclared absence still fails — a silently
                        # dropped band is the -04 defect. (v1.9, E6
                        # full-render gate catch: B2_C9 statute title
                        # page, B8_C1 report page.)
                        if (srec.get("props") or {}).get("band_none"):
                            print(f"highlight proof: {sid} declared band_none "
                                  f"(document-as-evidence) — proof skipped")
                            continue
                        F(f"highlight proof {sid}: DocPage shot carries no highlight band")
                        continue
                    # Batch 16 (Class G): EVERY band
                    # element is proven, not only the
                    # first — the single-band pick this
                    # replaces left later bands unproven.
                    for band in bands:
                        # v2.11 Batch 7 (Class H, H-1/H-4): the band
                        # is measured on PIXELS ONLY, through Batch
                        # 5's oracle. The analytic camera
                        # reconstruction that used to stand here —
                        # a spring-eased rect rebuilt from the
                        # manifest's camera record — is DELETED: it
                        # measured the record, not the render, and
                        # on E10_37 it read a phantom rect (the
                        # painted band sat somewhere else entirely:
                        # pan moves, banded landings), diluting the
                        # warmth below the gate and demanding the
                        # band be repainted brighter instead of
                        # seeing it.
                        #
                        # v2.12 item 6 (remainder): the oracle's
                        # REFERENCE is a band-off render of the
                        # SAME shot and frame (the with-frame is
                        # frames.to - 5, the band's last
                        # full-opacity frame). The fade-pair this
                        # replaces differenced against
                        # frames.to + 1 — for a full-lifetime
                        # band that is the NEXT SHOT's first
                        # frame, and when that page carries ink
                        # in the band's rect the differential
                        # collapses (E12: 14 highlight FAILs on
                        # honest bands, deltas 0.0-4.5 against
                        # the 6.0 gate — a checker false
                        # positive, proven and adjudicated).
                        # The cross-shot fallback is DELETED,
                        # together with the frames.to - 1
                        # partial-opacity stand-in: with no
                        # usable band-off reference the proof
                        # is UNDETERMINED (INCOMPLETE — it
                        # escalates), never a borrowed frame
                        # and never a verdict on the film.
                        oracle = _pixel_oracle()
                        draw = band.get("draw")
                        band_from = band["frames"]["from"]
                        band_to = band["frames"]["to"]

                        def extract(local_frame):
                            gframe = starts[sid] + int(round(local_frame))
                            png = Path(td) / f"hl-{sid}-{int(round(local_frame))}.png"
                            if not extract_frame_png(
                                    seg["video"], gframe, fps, png):
                                return None
                            return png

                        def extract_ref(local_frame):
                            bo = band_off.get(sid)
                            if bo is None:
                                return None
                            idx = bo["start_frame"] \
                                + int(round(local_frame)) \
                                - bo["first_frame"]
                            if idx < 0:
                                return None
                            png = Path(td) / f"hlref-{sid}-{int(round(local_frame))}.png"
                            if not extract_frame_png(
                                    bo["video"], idx, fps, png):
                                return None
                            return png

                        full_local = band_to - 5
                        if full_local < band_from:
                            # The segment-boundary case, handled
                            # explicitly: the band's window is
                            # shorter than the fade — no
                            # full-opacity frame of this band
                            # exists inside its own shot, so
                            # there is nothing to measure.
                            INC(f"highlight proof {sid}: band window ({band_from}..{band_to}) is shorter than the band fade — no full-opacity frame exists inside the shot: UNDETERMINED (oracle)")
                            continue
                        full_png = extract(full_local)
                        if full_png is None:
                            F(f"highlight proof {sid}: band frames unreadable for the oracle measurement")
                            continue
                        if sid not in band_off:
                            INC(f"highlight proof {sid}: no band-off reference for this shot — the oracle measures a band only against a band-off render of the same shot and frame, never against a neighbouring shot: UNDETERMINED (oracle)")
                            continue
                        ref_png = extract_ref(full_local)
                        if ref_png is None:
                            INC(f"highlight proof {sid}: the band-off reference frame is unusable: UNDETERMINED (oracle)")
                            continue
                        m = oracle.measure_band(str(full_png), str(ref_png))
                        if m["status"] != "PASS":
                            INC(f"highlight proof {sid}: band measurement could not be taken (oracle: {m['reason']}): UNDETERMINED (oracle)")
                            continue
                        bx, by, bw, bh = m["bounds"]
                        delta = m["delta"]
                        print(f"highlight proof (oracle): {sid} @frame {starts[sid] + full_local} "
                              f"bounds=({bx},{by},{bw}x{bh}) warmth delta={delta:.1f} (needs >= {warm_min})")
                        if delta < warm_min:
                            F(f"highlight proof {sid}: band not visible at frame {starts[sid] + full_local} "
                              f"(oracle delta {delta:.1f} < {warm_min})")
                            continue
                        # §H (F11): containment, asserted on
                        # pixels — the painted band must
                        # CONTAIN the spoken lines' ink bounds
                        # (measured on the band-free reference
                        # frame, inside the doc's view) expanded
                        # by the oracle margin. band_verdict
                        # existed since Batch 5 with no
                        # production consumer; this is its
                        # consumer. Unmeasurable ink is an
                        # INCOMPLETE proof, never a silent pass.
                        doc_d = next((e for e in mshot["elements"]
                                      if e["kind"] == "doc"), None)
                        ink_lines = None
                        if doc_d is not None:
                            try:
                                _rimg = Image.open(ref_png)
                                _kx = _rimg.size[0] / W
                                _ky = _rimg.size[1] / H
                                _db = doc_d["bbox"]
                                _x0 = int(_db["x"] * _kx)
                                _y0 = int(_db["y"] * _ky)
                                _x1 = int((_db["x"] + _db["w"])
                                          * _kx)
                                _y1 = int((_db["y"] + _db["h"])
                                          * _ky)
                                # The ink mask is computed
                                # on the PAGE region itself,
                                # so its dominant tone is
                                # the page's paper (Batch
                                # 16, Class G — a light
                                # page in a dark surround
                                # otherwise reads as one
                                # page-sized ink block).
                                _sub = oracle.ink_mask(
                                    _rimg.crop((_x0, _y0,
                                                _x1, _y1)))
                                _rows = np.nonzero(
                                    _sub.any(axis=1))[0]
                                if len(_rows):
                                    ink_lines = []
                                    _g0 = _prev = int(_rows[0])
                                    for _r in _rows[1:]:
                                        _r = int(_r)
                                        if _r - _prev > 3:
                                            _g = _sub[_g0:_prev + 1]
                                            _cols = np.nonzero(
                                                _g.any(axis=0))[0]
                                            ink_lines.append(
                                                (_x0 + int(_cols[0]),
                                                 _y0 + _g0,
                                                 int(_cols[-1]
                                                     - _cols[0] + 1),
                                                 _prev - _g0 + 1))
                                            _g0 = _r
                                        _prev = _r
                                    _g = _sub[_g0:_prev + 1]
                                    _cols = np.nonzero(
                                        _g.any(axis=0))[0]
                                    ink_lines.append(
                                        (_x0 + int(_cols[0]),
                                         _y0 + _g0,
                                         int(_cols[-1]
                                             - _cols[0] + 1),
                                         _prev - _g0 + 1))
                            except Exception:
                                ink_lines = None
                        if not ink_lines:
                            # v2.12 item 6 (remainder): an
                            # INCOMPLETE proof is reported
                            # through the incomplete channel
                            # it names — it used to be a FAIL
                            # line, so a proof the checker
                            # could not take read as a defect
                            # of the film.
                            INC(f"highlight proof {sid}: spoken-line "
                                f"ink unmeasurable on the reference "
                                f"frame — containment proof "
                                f"INCOMPLETE (oracle)")
                            continue
                        # Batch 16 (Class G, report #4): the
                        # spoken lines come from the RECORD —
                        # the band element's own `lines` (the
                        # lines the layout derived the band
                        # from), mapped through the effective
                        # end camera. The PM-B15-11 rule this
                        # replaces defined "spoken" as
                        # "whatever the band touches", which
                        # is blind in both directions: a band
                        # over ONE of six spoken lines, or
                        # over two UNSPOKEN lines, raised no
                        # FAIL (the E10_37 class). Now: every
                        # spoken line must carry ink and be
                        # contained; every ink line the
                        # painted band touches must be a
                        # spoken line, and contained too.
                        _spoken = band.get("lines") or []
                        _zoom_d = _eff_zoom(doc_d) \
                            if doc_d is not None else None
                        if _spoken and _zoom_d:
                            _dbb2 = doc_d["bbox"]
                            _fx2 = _dbb2["x"] + _dbb2["w"] / 2
                            _fy2 = _dbb2["y"] + _dbb2["h"] / 2
                            _zz2 = _zoom_d["z"]

                            def _map_spoken(r):
                                ex0 = _zoom_d["cx"] + _zz2 * (
                                    r["x"] - _fx2)
                                ex1 = _zoom_d["cx"] + _zz2 * (
                                    r["x"] + r["w"] - _fx2)
                                ey0 = _zoom_d["cy"] + _zz2 * (
                                    r["y"] - _fy2)
                                ey1 = _zoom_d["cy"] + _zz2 * (
                                    r["y"] + r["h"] - _fy2)
                                return (ex0 * _kx, ey0 * _ky,
                                        (ex1 - ex0) * _kx,
                                        (ey1 - ey0) * _ky)

                            def _intersects(a, b, pad=0):
                                return (a[0] - pad < b[0] + b[2]
                                        and b[0] - pad
                                        < a[0] + a[2]
                                        and a[1] - pad
                                        < b[1] + b[3]
                                        and b[1] - pad
                                        < a[1] + a[3])

                            _spoken_px = [_map_spoken(r)
                                          for r in _spoken]
                            _spoken_ink = []
                            _unmarked = 0
                            for _sp in _spoken_px:
                                _hit = [r for r in ink_lines
                                        if _intersects(
                                            r, _sp, pad=5)]
                                if _hit:
                                    for _h in _hit:
                                        if _h not in _spoken_ink:
                                            _spoken_ink.append(_h)
                                else:
                                    _unmarked += 1
                            if _unmarked:
                                F(f"highlight proof {sid}: "
                                  f"{_unmarked} spoken line(s) "
                                  f"from the record carry no "
                                  f"ink on the reference frame "
                                  f"— the band cannot be "
                                  f"marking the spoken passage "
                                  f"(oracle)")
                                continue
                            _touched = [r for r in ink_lines
                                        if _intersects(
                                            r, (bx, by, bw, bh))]
                            _stray = [r for r in _touched
                                      if r not in _spoken_ink]
                            if _stray:
                                F(f"highlight proof {sid}: "
                                  f"the painted band covers "
                                  f"{len(_stray)} ink line(s) "
                                  f"that are NOT among the "
                                  f"record's spoken lines — "
                                  f"containment FAIL (oracle)")
                                continue
                            _marked = list(_spoken_ink)
                            for _t in _touched:
                                if _t not in _marked:
                                    _marked.append(_t)
                        else:
                            # Legacy shape (no recorded lines
                            # or no camera record): the
                            # PM-B15-11 touched-set semantics
                            # are all that can be derived.
                            _marked = [r for r in ink_lines
                                       if r[1] < by + bh
                                       and by < r[1] + r[3]]
                        if not _marked:
                            F(f"highlight proof {sid}: the "
                              f"painted band at {(bx, by, bw, bh)} "
                              f"covers no ink line on the "
                              f"reference frame — containment "
                              f"FAIL (oracle)")
                            continue
                        _page_x = None
                        if doc_d is not None:
                            _dbb = doc_d["bbox"]
                            _page_x = (_dbb["x"],
                                       _dbb["x"] + _dbb["w"])
                        _bv = oracle.band_verdict(
                            str(full_png), str(ref_png),
                            ink_lines=_marked, margin=5,
                            spec_path=args.spec,
                            page_x_range=_page_x)
                        if _bv["status"] == "INCOMPLETE":
                            INC(f"highlight proof {sid}: band "
                                f"containment INCOMPLETE "
                                f"(oracle: {_bv.get('reason')})")
                            continue
                        if _bv["status"] != "PASS":
                            F(f"highlight proof {sid}: band "
                              f"containment {_bv['status']} "
                              f"(oracle: "
                              f"{'; '.join(_bv['problems']) or _bv.get('reason')})")
                            continue
                        # Draw-on proof over the MEASURED bounds:
                        # part-way through the draw window, the
                        # not-yet-drawn right end of the band must
                        # still be cold and the drawn left part
                        # warm — a band that pops in as a complete
                        # rectangle fails here. The zones are
                        # fractions of the pixel-measured bounds;
                        # the draw fraction is the band's own
                        # spring (its animation, not the camera's).
                        # Batch 16 (Class G, C8): the proof
                        # applies at EVERY duration Section A
                        # permits — the >= 1.0 s condition
                        # this replaces left a dead zone
                        # ([0.589, 1.0) s) in which a band
                        # could pop in whole, unproven.
                        if draw and draw["to"] - draw["from"] > 0:
                            span = draw["to"] - draw["from"]
                            early_local = int(round((draw["from"] + 0.3 * span) * fps))
                            early_png = extract(early_local)
                            if early_png is None:
                                F(f"highlight proof {sid}: draw frame unreadable for the oracle proof")
                                continue
                            eimg = Image.open(early_png)
                            dp = spring_progress(0.3)
                            # Batch 17 (B17-6): the zones are
                            # the band's bounds AT THE EARLY
                            # FRAME — the measured bounds
                            # above live at the end camera
                            # state, and sampling them on the
                            # early frame judges pixels the
                            # band only reaches later (a
                            # push-in that moves its centre
                            # fooled the proof — Hark G
                            # medium). Unreconstructable
                            # camera data makes the proof
                            # INCOMPLETE, never approximated.
                            _eb = _draw_early_bounds(
                                doc_d, (bx, by, bw, bh),
                                _kx, _ky, early_local / fps,
                                srec["duration_s"])
                            if _eb is None:
                                INC(f"highlight proof {sid}: the band's position at the draw frame cannot be reconstructed from the camera record — draw-on proof INCOMPLETE (oracle)")
                                continue
                            bx, by, bw, bh = _eb
                            drawn = (bx, by, max(2, int(bw * dp * 0.85)), bh)
                            ux = bx + int(bw * min(0.92, dp + 0.18))
                            undrawn = (ux, by, max(2, bx + bw - ux), bh)
                            udelta = oracle.warmth(eimg, undrawn)
                            ddelta = oracle.warmth(eimg, drawn)
                            print(f"highlight proof (oracle early): {sid} @frame {starts[sid] + early_local} "
                                  f"undrawn-zone delta={udelta:.1f} (needs < {warm_min}), "
                                  f"drawn-zone delta={ddelta:.1f} (needs >= {warm_min})")
                            if udelta >= warm_min:
                                F(f"highlight proof {sid}: band already present in the "
                                  f"not-yet-drawn zone at frame {starts[sid] + early_local} "
                                  f"(oracle undrawn delta {udelta:.1f} >= {warm_min}) — the highlight "
                                  f"appears all at once instead of drawing on")
                                continue
                            if ddelta < warm_min:
                                F(f"highlight proof {sid}: band not yet drawn at its draw "
                                  f"window at frame {starts[sid] + early_local} "
                                  f"(oracle drawn delta {ddelta:.1f} < {warm_min})")
                                continue

    # ---- E) photo motion floor (iteration -05) ----
    if args.segments:
        sections_run.add("E")
        cur_sec["sec"] = "E"
        segments = json.loads(Path(args.segments).read_text())
        gates = limits.get("gates") or {}
        path_min = spec_rc["photo_min_camera_path"]
        scale_min = spec_rc["photo_min_scale_travel"]
        shotlist_by_id = {s_["shot_id"]: s_ for s_ in shotlist["shots"]}
        for seg in segments:
            for sh in seg["shots"]:
                sid = sh["shot_id"]
                if sid in skip_shots:
                    _replay("E", sid)
                    continue
                srec = shotlist_by_id.get(sid)
                mshot = man_shots.get(sid)
                if not srec or not mshot or srec["template"] not in ("PhotoFull", "PhotoCard"):
                    continue
                photo = next((e for e in mshot["elements"] if e["kind"] == "photo"), None)
                cam = (photo or {}).get("camera")
                if not cam:
                    F(f"photo motion gate {sid}: photo element carries no camera path")
                    continue
                path = (abs(cam["scaleTo"] - cam["scaleFrom"])
                        + abs(cam["txTo"] - cam["txFrom"]) / 100.0
                        + abs(cam.get("tyTo", 0)
                              - cam.get("tyFrom", 0)) / 100.0)
                travel = abs(cam["scaleTo"] - cam["scaleFrom"])
                print(f"photo motion gate: {sid} path={path:.3f} scale_travel={travel:.3f} "
                      f"(needs path >= {path_min}, travel >= {scale_min})")
                if path < path_min or travel < scale_min:
                    F(
                        f"photo motion gate {sid}: camera path {path:.3f} / scale travel {travel:.3f} "
                        f"below the floor ({path_min} / {scale_min}) — the shot reads as frozen")

    # ---- F) credit legibility at the DocPage end state (-06) ----
    if args.segments:
        sections_run.add("F")
        cur_sec["sec"] = "F"
        segments = json.loads(Path(args.segments).read_text())
        gates = limits.get("gates") or {}
        max_mean = spec_rc["credit_endstate_max_mean_luma"]
        min_std = spec_rc["credit_endstate_min_std"]
        shotlist_by_id = {s_["shot_id"]: s_ for s_ in shotlist["shots"]}
        with tempfile.TemporaryDirectory() as td:
            for seg in segments:
                fps = seg.get("fps", 30)
                starts = {sh["shot_id"]: sh["start_frame"] for sh in seg["shots"]}
                for sh in seg["shots"]:
                    sid = sh["shot_id"]
                    if sid in skip_shots:
                        _replay("F", sid)
                        continue
                    mshot = man_shots.get(sid)
                    srec = shotlist_by_id.get(sid)
                    if not mshot or not srec or srec["template"] != "DocPage":
                        continue
                    doc = next((e for e in mshot["elements"] if e["kind"] == "doc"), None)
                    cred = next((e for e in mshot["elements"] if e["kind"] == "credit"), None)
                    zoom = _eff_zoom(doc)
                    if not doc or not cred or not zoom:
                        continue
                    cb = cred["bbox"]
                    infl = {"x": cb["x"] - 8 * s, "y": cb["y"] - 8 * s,
                            "w": cb["w"] + 16 * s, "h": cb["h"] + 16 * s}
                    db = doc["bbox"]
                    foot = {"x": zoom["cx"] - db["w"] * zoom["z"] / 2,
                            "y": zoom["cy"] - db["h"] * zoom["z"] / 2,
                            "w": db["w"] * zoom["z"], "h": db["h"] * zoom["z"]}
                    if overlap(foot, infl) <= 0:
                        print(f"credit end-state proof: {sid} end state does not reach "
                              f"the credit zone — n/a")
                        continue
                    dur_frames = round(srec["duration_s"] * fps)
                    local = min(int(0.92 * dur_frames), cred["frames"]["to"] - 1)
                    gframe = starts[sid] + local
                    png = Path(td) / f"cr-{sid}.png"
                    if not extract_frame_png(
                            seg["video"], gframe, fps, png):
                        raise subprocess.CalledProcessError(
                            1, "ffmpeg")
                    img = np.asarray(Image.open(png).convert("L"), dtype=np.float64)
                    ih, iw = img.shape
                    kx, ky = iw / W, ih / H
                    x0, y0 = int(cb["x"] * kx), int(cb["y"] * ky)
                    x1 = max(x0 + 2, int((cb["x"] + cb["w"]) * kx))
                    y1 = max(y0 + 2, int((cb["y"] + cb["h"]) * ky))
                    region = img[y0:y1, x0:x1]
                    mean, std = float(region.mean()), float(region.std())
                    print(f"credit end-state proof: {sid} @frame {gframe} credit box "
                          f"mean={mean:.1f} (needs <= {max_mean}) std={std:.1f} "
                          f"(needs >= {min_std}) — page passes beneath the plate")
                    if mean > max_mean or std < min_std:
                        F(
                            f"credit end-state proof {sid}: credit washed out by the "
                            f"page beneath its plate at frame {gframe} (mean={mean:.1f}, "
                            f"std={std:.1f}) (iteration -06)")

    # ---- G) DocPage content floor (format v2.0, flaw F3) ----
    # A DocPage must show a real, readable page: at the landed
    # frame, the fraction of the visible page region covered by
    # dark print ("ink") must clear gates.docpage_min_ink_frac.
    # A near-blank page — wrong crop onto a blank leaf, a blank
    # verso, content washed out by the grade — measures ~0 and
    # fails closed. Calibrated on E6's eleven DocPages (real text
    # pages measure 0.10–0.28 at the land frame; a blank region
    # measures < 0.01).
    if args.segments:
        sections_run.add("G")
        cur_sec["sec"] = "G"
        segments = json.loads(Path(args.segments).read_text())
        gates = limits.get("gates") or {}
        ink_min = spec_rc["docpage_min_ink_frac"]
        shotlist_by_id = {s_["shot_id"]: s_ for s_ in shotlist["shots"]}
        with tempfile.TemporaryDirectory() as td:
            for seg in segments:
                fps = seg.get("fps", 30)
                starts = {sh["shot_id"]: sh["start_frame"] for sh in seg["shots"]}
                for sh in seg["shots"]:
                    sid = sh["shot_id"]
                    if sid in skip_shots:
                        _replay("G", sid)
                        continue
                    mshot = man_shots.get(sid)
                    srec = shotlist_by_id.get(sid)
                    if not mshot or not srec or srec["template"] != "DocPage":
                        continue
                    doc = next((e for e in mshot["elements"] if e["kind"] == "doc"), None)
                    zoom = _eff_zoom(doc)
                    if not doc or not zoom:
                        continue
                    dur_frames = round(srec["duration_s"] * fps)
                    land_s = zoom.get("land_s") or 0.7 * srec["duration_s"]
                    local = max(0, min(dur_frames - 2, int(round((land_s + 0.3) * fps))))
                    gframe = starts[sid] + local
                    png = Path(td) / f"ink-{sid}.png"
                    if not extract_frame_png(
                            seg["video"], gframe, fps, png):
                        raise subprocess.CalledProcessError(
                            1, "ffmpeg")
                    img = np.asarray(Image.open(png).convert("L"), dtype=np.float64)
                    rgb = np.asarray(Image.open(png).convert("RGB"), dtype=np.int16)
                    ih, iw = img.shape
                    kx, ky = iw / W, ih / H
                    db = doc["bbox"]
                    fx0 = int(max(0.0, (zoom["cx"] - db["w"] * zoom["z"] / 2)) * kx)
                    fy0 = int(max(0.0, (zoom["cy"] - db["h"] * zoom["z"] / 2)) * ky)
                    fx1 = int(min(W, zoom["cx"] + db["w"] * zoom["z"] / 2) * kx)
                    fy1 = int(min(H, zoom["cy"] + db["h"] * zoom["z"] / 2) * ky)
                    region = img[fy0:fy1, fx0:fx1]
                    if region.size == 0:
                        F(f"docpage content floor {sid}: page end state is off-frame at frame {gframe}")
                        continue
                    # H18: the matte/plate colour (#0e0d0b)
                    # is NOT ink — pixels within Chebyshev
                    # distance 8 of it leave both the ink
                    # count and the measured area, so a
                    # blank page floating on the matte can
                    # no longer read as content (the 0.528
                    # repro: the matte surround WAS the
                    # "ink").
                    region_rgb = rgb[fy0:fy1, fx0:fx1]
                    matte = np.abs(region_rgb
                                   - np.array([14, 13, 11])
                                   ).max(axis=2) <= 8
                    denom = int((~matte).sum())
                    ink = float(((region < 110) & ~matte).sum()
                                / denom) if denom else 0.0
                    print(f"docpage content floor: {sid} @frame {gframe} ink fraction={ink:.3f} "
                          f"(needs >= {ink_min})")
                    if ink < ink_min:
                        F(
                            f"docpage content floor {sid}: landed page is near-blank "
                            f"(ink fraction {ink:.3f} < {ink_min}) at frame {gframe} — "
                            f"wrong crop, blank leaf or washed-out scan (format v2.0)")

    # ---- H) Centre-content backstop (format v2.0, flaw F3) ----
    # For EVERY sampled shot (image-backed included — section C
    # covers only text-only shots, at the midpoint), the frame's
    # centre region (middle 50% x 44%) at +0.5 s and at the
    # midpoint must not be near-black AND flat. This is the
    # backstop for a genuinely empty frame (failed asset, wrong
    # render) on any template. Calibrated on the delivered E6:
    # all 92 shots pass with margin (the emptiest centre, the
    # EndCard's matte at +0.5 s, measures mean 31.9 / std 35.3
    # against the 26 / 14 thresholds shared with section C).
    # Honest scope note: the owner's F3 instance (B4_C5, the
    # "$4 million" NumberCard) is NOT caught by this or any
    # pixel statistic measured — its centre is a dark composition
    # void between two coin faces (mean 73.7, std 41.6), a
    # composition/asset-fit judgment, not an empty frame. The
    # DocPage half of F3 is section G above.
    # RECALIBRATION for chart templates (root-fix build,
    # 2026-11-23): the v2.0 calibration set was E6-only, and E6
    # used none of the Remocn-port chart templates. On E1 the
    # +0.5 s probe lands in the charts' designed pre-reveal state
    # (plate up, nothing drawn yet) and the fixed centre box can
    # sit in the empty plot area under a drawn line — seven false
    # findings, all frame-adjudicated as designed states. A chart
    # shot is therefore probed ONCE, at its complete state (chart
    # draw end), over the chart-plate region, against chart floors
    # (gates.centre_content_chart_*): measured on the delivered
    # E1, the emptiest legitimate chart plate at completion is
    # mean 19.6 / std 12.0 (a thin gold line on the dark plate),
    # against floors of 8 / 6 — a genuinely empty frame still
    # measures ~0 / ~0 and fails.
    if args.segments:
        sections_run.add("H")
        cur_sec["sec"] = "H"
        segments = json.loads(Path(args.segments).read_text())
        gates = limits.get("gates") or {}
        c_mean_max = spec_rc["centre_content_mean_max"]
        c_std_max = spec_rc["centre_content_std_max"]
        ch_mean_max = spec_rc["centre_content_chart_mean_max"]
        ch_std_max = spec_rc["centre_content_chart_std_max"]
        shotlist_by_id = {s_["shot_id"]: s_ for s_ in shotlist["shots"]}
        with tempfile.TemporaryDirectory() as td:
            for seg in segments:
                fps = seg.get("fps", 30)
                starts = {sh["shot_id"]: sh["start_frame"] for sh in seg["shots"]}
                for sh in seg["shots"]:
                    sid = sh["shot_id"]
                    if sid in skip_shots:
                        _replay("H", sid)
                        continue
                    srec = shotlist_by_id.get(sid)
                    if not srec:
                        continue
                    mshot_h = man_shots.get(sid)
                    if srec["template"] in CHART_TEMPLATES and mshot_h:
                        chart_el = next((e for e in mshot_h["elements"] if e["kind"] == "chart"), None)
                        plate_el = next((e for e in mshot_h["elements"]
                                         if e["id"].endswith(":chart-plate")), None)
                        if chart_el is not None and plate_el is not None:
                            local = max(0, chart_el["frames"]["to"] - 1
                                        - int(round(gates.get("probe_start_offset_s", 0.35) * fps)))
                            gframe = starts[sid] + local
                            png = Path(td) / f"cc-{sid}-chart-done.png"
                            if not extract_frame_png(
                                    seg["video"], gframe, fps, png):
                                raise subprocess.CalledProcessError(
                                    1, "ffmpeg")
                            img = np.asarray(Image.open(png).convert("L"), dtype=np.float64)
                            ih, iw = img.shape
                            kx, ky = iw / W, ih / H
                            b = plate_el["bbox"]
                            reg = img[int(b["y"] * ky):int((b["y"] + b["h"]) * ky),
                                      int(b["x"] * kx):int((b["x"] + b["w"]) * kx)]
                            mean, std = float(reg.mean()), float(reg.std())
                            print(f"centre-content gate: {sid} @chart-done plate mean={mean:.1f} std={std:.1f}")
                            if mean < ch_mean_max and std < ch_std_max:
                                F(
                                    f"centre-content gate {sid} @chart-done: chart plate is "
                                    f"near-black and flat (mean={mean:.1f} < {ch_mean_max}, "
                                    f"std={std:.1f} < {ch_std_max}) at the chart's complete "
                                    f"state — an empty frame (root-fix recalibration)")
                            continue
                    # Hero diagram shots: like charts, probe the
                    # complete state over the panel (designed
                    # dark stage, nodes land on beats).
                    dg_h = (srec.get("props") or {}).get("diagram") or {}
                    if dg_h.get("layout") and mshot_h:
                        panel_el = next((e for e in mshot_h["elements"]
                                         if e["id"].endswith(":diagram-panel")), None)
                        if panel_el is not None:
                            local = max(0, panel_el["frames"]["to"] - 1
                                        - int(round(gates.get("probe_start_offset_s", 0.35) * fps)))
                            gframe = starts[sid] + local
                            png = Path(td) / f"cc-{sid}-diagram-done.png"
                            if not extract_frame_png(seg["video"], gframe, fps, png):
                                raise subprocess.CalledProcessError(1, "ffmpeg")
                            img = np.asarray(Image.open(png).convert("L"), dtype=np.float64)
                            ih, iw = img.shape
                            kx, ky = iw / W, ih / H
                            b = panel_el["bbox"]
                            reg = img[int(b["y"] * ky):int((b["y"] + b["h"]) * ky),
                                      int(b["x"] * kx):int((b["x"] + b["w"]) * kx)]
                            mean, std = float(reg.mean()), float(reg.std())
                            print(f"centre-content gate: {sid} @diagram-done panel mean={mean:.1f} std={std:.1f}")
                            if mean < ch_mean_max and std < ch_std_max:
                                F(f"centre-content gate {sid} @diagram-done: diagram panel is "
                                  f"near-black and flat (mean={mean:.1f} < {ch_mean_max}, "
                                  f"std={std:.1f} < {ch_std_max}) at the diagram's complete "
                                  f"state — an empty frame")
                            continue
                    cmp_h = (srec.get("props") or {}).get("compare") or {}
                    if cmp_h.get("items") and mshot_h:
                        panel_el = next((e for e in mshot_h["elements"]
                                         if e["id"].endswith(":compare-plate")), None)
                        if panel_el is not None:
                            local = max(0, panel_el["frames"]["to"] - 1
                                        - int(round(gates.get("probe_start_offset_s", 0.35) * fps)))
                            gframe = starts[sid] + local
                            png = Path(td) / f"cc-{sid}-compare-done.png"
                            if not extract_frame_png(seg["video"], gframe, fps, png):
                                raise subprocess.CalledProcessError(1, "ffmpeg")
                            img = np.asarray(Image.open(png).convert("L"), dtype=np.float64)
                            ih, iw = img.shape
                            kx, ky = iw / W, ih / H
                            b = panel_el["bbox"]
                            reg = img[int(b["y"] * ky):int((b["y"] + b["h"]) * ky),
                                      int(b["x"] * kx):int((b["x"] + b["w"]) * kx)]
                            mean, std = float(reg.mean()), float(reg.std())
                            print(f"centre-content gate: {sid} @compare-done panel mean={mean:.1f} std={std:.1f}")
                            if mean < ch_mean_max and std < ch_std_max:
                                F(f"centre-content gate {sid} @compare-done: compare panel is "
                                  f"near-black and flat (mean={mean:.1f} < {ch_mean_max}, "
                                  f"std={std:.1f} < {ch_std_max}) at the compare's complete "
                                  f"state — an empty frame")
                            continue
                    dur_frames = round(srec["duration_s"] * fps)
                    for tag, local in (("+0.5s", int(0.5 * fps)),
                                       ("mid", dur_frames // 2)):
                        gframe = starts[sid] + local
                        png = Path(td) / f"cc-{sid}-{tag}.png"
                        if not extract_frame_png(
                                seg["video"], gframe, fps, png):
                            raise subprocess.CalledProcessError(
                                1, "ffmpeg")
                        img = np.asarray(Image.open(png).convert("L"), dtype=np.float64)
                        ih, iw = img.shape
                        c = img[int(ih * 0.28):int(ih * 0.72), int(iw * 0.25):int(iw * 0.75)]
                        mean, std = float(c.mean()), float(c.std())
                        print(f"centre-content gate: {sid} @{tag} centre mean={mean:.1f} std={std:.1f}")
                        if mean < c_mean_max and std < c_std_max:
                            F(
                                f"centre-content gate {sid} @{tag}: frame centre is near-black "
                                f"and flat (mean={mean:.1f} < {c_mean_max}, std={std:.1f} < "
                                f"{c_std_max}) — an empty frame on an image-backed shot "
                                f"(format v2.0)")

    # ---- I) MapShot route registration + visibility (v2.0, F5) ----
    # Registration: the travelling coin's measured gold centroid
    # must sit within gates.map_registration_max_drift_px_at_1080
    # of the position the manifest's camera record predicts for
    # it — the prediction assumes the route is glued to the map,
    # so an unglued (screen-space) route drifts by the camera's
    # travel (tens to hundreds of px) and fails. Visibility: along
    # the drawn route, sample points must show the line's warm
    # signature against their local surround.
    if args.segments:
        sections_run.add("I")
        cur_sec["sec"] = "I"
        import math

        def spring_progress_i(u):
            u = min(1.0, max(0.0, u))
            raw = 1.0 - (1.0 + 6.0 * u) * math.exp(-6.0 * u)
            return raw / (1.0 - 7.0 * math.exp(-6.0))

        segments = json.loads(Path(args.segments).read_text())
        gates = limits.get("gates") or {}
        drift_max = spec_rc["map_registration_max_drift_px_at_1080"] * s
        vis_min = spec_rc["map_line_min_on_line_frac"]
        warm_min_i = spec_rc["map_line_min_warmth_delta"]
        shotlist_by_id = {s_["shot_id"]: s_ for s_ in shotlist["shots"]}
        with tempfile.TemporaryDirectory() as td:
            for seg in segments:
                fps = seg.get("fps", 30)
                starts = {sh["shot_id"]: sh["start_frame"] for sh in seg["shots"]}
                for sh in seg["shots"]:
                    sid = sh["shot_id"]
                    if sid in skip_shots:
                        _replay("I", sid)
                        continue
                    mshot = man_shots.get(sid)
                    srec = shotlist_by_id.get(sid)
                    if not mshot or not srec or srec["template"] != "MapShot":
                        continue
                    path_el = next((e for e in mshot["elements"] if e["kind"] == "path"), None)
                    map_el = next((e for e in mshot["elements"] if e["kind"] == "map"), None)
                    if not path_el or path_el.get("space") != "map" or not path_el.get("points"):
                        continue  # the manifest half of this gate already failed it in section A
                    cam = (map_el or {}).get("camera")
                    if not cam:
                        continue
                    pts = [(x * W, y * H) for x, y in path_el["points"]]
                    segs_len = [math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
                                for i in range(1, len(pts))]
                    total = sum(segs_len)

                    def walk(dist):
                        acc = 0.0
                        for i, sg in enumerate(segs_len):
                            if acc + sg >= dist:
                                t = 0.0 if sg == 0 else (dist - acc) / sg
                                return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t,
                                        pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t)
                            acc += sg
                        return pts[-1]

                    def to_screen(q, local_frame):
                        p = spring_progress_i((local_frame / fps) / srec["duration_s"]) \
                            if srec["duration_s"] > 0 else 1.0
                        scale = cam["scaleFrom"] + (cam["scaleTo"] - cam["scaleFrom"]) * p
                        tx = cam["txFrom"] + (cam["txTo"] - cam["txFrom"]) * p
                        ty = cam.get("tyFrom", 0) + (cam.get("tyTo", 0) - cam.get("tyFrom", 0)) * p
                        return (W / 2 + scale * (q[0] - W / 2) + tx / 100.0 * W,
                                H / 2 + scale * (q[1] - H / 2) + ty / 100.0 * H)

                    pf, pt = path_el["frames"]["from"], path_el["frames"]["to"]
                    probes = [pf + (pt - pf) * f for f in (0.3, 0.65, 0.95)]
                    last_img = None
                    last_local = None
                    for local in probes:
                        local_i = int(round(local))
                        prog = spring_progress_i(((local_i - pf) / fps) / max(0.1, (pt - pf) / fps))
                        coin = walk(prog * total)
                        pred = to_screen(coin, local_i)
                        gframe = starts[sid] + local_i
                        png = Path(td) / f"map-{sid}-{local_i}.png"
                        if not extract_frame_png(
                                seg["video"], gframe, fps, png):
                            raise subprocess.CalledProcessError(
                                1, "ffmpeg")
                        img = np.asarray(Image.open(png).convert("RGB"), dtype=np.float64)
                        ih, iw = img.shape[:2]
                        kx, ky = iw / W, ih / H
                        px, py = pred[0] * kx, pred[1] * ky
                        win = 45 * s * kx
                        x0, x1 = max(0, int(px - win)), min(iw, int(px + win))
                        y0, y1 = max(0, int(py - win)), min(ih, int(py + win))
                        sub = img[y0:y1, x0:x1]
                        gold = (sub[:, :, 0] > 140) & (sub[:, :, 1] > 95) & \
                               (sub[:, :, 2] < 130) & ((sub[:, :, 0] - sub[:, :, 2]) > 55)
                        if gold.sum() < 12:
                            F(f"map registration {sid}: travelling coin not found near "
                                         f"its predicted position at frame {gframe}")
                            continue
                        ys, xs = np.nonzero(gold)
                        cxm, cym = xs.mean() + x0, ys.mean() + y0
                        drift = math.hypot(cxm - px, cym - py) / kx
                        print(f"map registration: {sid} @frame {gframe} drift={drift:.1f}px "
                              f"(needs <= {drift_max:.0f}px at 1080 scale)")
                        if drift > drift_max:
                            F(f"map registration {sid}: route drifts {drift:.0f}px from "
                                         f"the map at frame {gframe} — the route is not glued "
                                         f"to the map layer (format v2.0)")
                        last_img, last_local = img, local_i
                    # visibility along the drawn route at the last probe
                    if last_img is not None:
                        img = last_img
                        ih, iw = img.shape[:2]
                        kx, ky = iw / W, ih / H
                        prog = spring_progress_i(((last_local - pf) / fps) / max(0.1, (pt - pf) / fps))
                        rb = img[:, :, 0] - img[:, :, 2]
                        on = 0
                        n = 14
                        ring_r = max(6, int(16 * s * kx))
                        for k in range(n):
                            q = walk(prog * total * (k + 0.5) / n)
                            sx, sy = to_screen(q, last_local)
                            cxp, cyp = int(sx * kx), int(sy * ky)
                            if not (2 <= cxp < iw - 2 and 2 <= cyp < ih - 2):
                                continue
                            centre = float(rb[cyp - 1:cyp + 2, cxp - 1:cxp + 2].mean())
                            ring = []
                            for dx, dy in ((ring_r, 0), (-ring_r, 0), (0, ring_r), (0, -ring_r)):
                                rx, ry = cxp + dx, cyp + dy
                                if 0 <= rx < iw and 0 <= ry < ih:
                                    ring.append(float(rb[ry, rx]))
                            if not ring:
                                continue
                            if centre - sum(ring) / len(ring) >= warm_min_i:
                                on += 1
                        frac = on / n
                        print(f"map visibility: {sid} on-line fraction={frac:.2f} (needs >= {vis_min})")
                        if frac < vis_min:
                            F(f"map visibility {sid}: route reads on only "
                                         f"{frac:.2f} of sampled points (< {vis_min}) — the line "
                                         f"is too faint against the map (format v2.0)")

    # ---- J) single-line text completeness (library v2.5) ----
    # Rendered ink span vs the width the source text measures, for
    # every sampled single-line text element. The probe sits inside
    # the element's final hold (a counter's final value rests
    # there; a label is fully revealed there), clear of both fades.
    # The expected span is the displayed string's own measured
    # ink (text_ink_expected_px), NOT the element bbox width:
    # since NumberCard2 (lib-2.14) a count-up's box is sized to
    # the count's widest enumerated string, so a narrow-digit
    # final value inks less than its box by design (lib-2.15).
    if args.segments:
        sections_run.add("J")
        cur_sec["sec"] = "J"
        segments = json.loads(Path(args.segments).read_text())
        gates_j = limits.get("gates") or {}
        min_frac = spec_rc["text_completeness_min_span_frac"]
        # Glyph ink bounds from the hash-pinned production fonts
        # (src/font-metrics.json, baked by tools/measure_fonts.py):
        # the expected ink span of a string is its advance width
        # minus the first glyph's left bearing and the last glyph's
        # right bearing — a string of wide-bearing glyphs ("11" in
        # Playfair) inks far less than its advance and must be
        # judged against its ink, not its advance.
        metrics_j = json.loads(
            (Path(args.limits).parent / "font-metrics.json").read_text())
        checked_j = 0
        unjudged_j = 0
        with tempfile.TemporaryDirectory() as td:
            for seg in segments:
                video = seg["video"]
                starts = {sh["shot_id"]: sh["start_frame"]
                          for sh in seg["shots"]}
                for sh in seg["shots"]:
                    sid = sh["shot_id"]
                    if sid in skip_shots:
                        _replay("J", sid)
                        continue
                    mshot = man_shots.get(sid)
                    if not mshot:
                        continue
                    for el in mshot["elements"]:
                        if el["kind"] not in TEXT_KINDS:
                            continue
                        if el.get("role") == "statement" or \
                                el.get("wordTimes") or \
                                el.get("groupTimes"):
                            continue  # progressive reveals: not J's
                        fs = el.get("fontSize")
                        b = el["bbox"]
                        if not fs or b["h"] > fs * 1.5:
                            continue  # not a single-line element
                        fr, to = el["frames"]["from"], el["frames"]["to"]
                        pf = (fr + to) // 2 if to - fr < 12 \
                            else max(fr + 5, to - 6)
                        gframe = starts[sid] + pf
                        png = Path(td) / f"tc-{sid}-{el['id'].split(':')[-1]}.png"
                        if not extract_frame_png(
                                video, gframe, seg.get("fps", 30),
                                png):
                            raise subprocess.CalledProcessError(
                                1, "ffmpeg")
                        img = np.asarray(Image.open(png).convert("L"),
                                         dtype=np.float64)
                        ih, iw = img.shape
                        kx, ky = iw / W, ih / H
                        x0, y0 = int(b["x"] * kx), int(b["y"] * ky)
                        x1 = max(x0 + 2, int((b["x"] + b["w"]) * kx))
                        y1 = max(y0 + 2, int((b["y"] + b["h"]) * ky))
                        region = img[y0:y1, x0:x1]
                        med = float(np.median(region))
                        ink = np.abs(region - med) > 22.0
                        col = ink.sum(axis=0)
                        cols = np.nonzero(col >= 2)[0]
                        span = (float(cols[-1] - cols[0] + 1) / kx) \
                            if len(cols) else 0.0
                        face = metrics_j.get(el.get("fontKey") or "")
                        text_j = el["text"]
                        # Fail closed on unmeasurable text (v2.6,
                        # red-team F1/F4): before v2.6 an element
                        # whose first/last glyph was missing from
                        # the face's ink table was SKIPPED silently
                        # — a clipped line ending in ™ passed with
                        # the element never counted. An element is
                        # judgeable only when its face exists and
                        # EVERY glyph of its text has metrics
                        # (widths for all, ink bounds for the ends);
                        # anything else is UNJUDGEABLE and fails
                        # the run, naming the glyph. Glyphs the
                        # production fonts genuinely lack (‡ ‰;
                        # Greek in the Playfair faces) stay
                        # unmeasurable by design — layout's
                        # measureText throws on them too.
                        unmeasurable = None
                        if face is None:
                            unmeasurable = (f"no metrics for font key "
                                            f"{el.get('fontKey')!r}")
                        else:
                            for ch in text_j:
                                if ch not in face["widths"]:
                                    unmeasurable = (
                                        f"glyph {ch!r} "
                                        f"(U+{ord(ch):04X}) has no "
                                        f"metrics in face "
                                        f"{el.get('fontKey')}")
                                    break
                            if unmeasurable is None and (
                                    text_j[0] not in face["ink"]
                                    or text_j[-1] not in face["ink"]):
                                edge = text_j[0] \
                                    if text_j[0] not in face["ink"] \
                                    else text_j[-1]
                                unmeasurable = (
                                    f"edge glyph {edge!r} "
                                    f"(U+{ord(edge):04X}) has no ink "
                                    f"bounds in face "
                                    f"{el.get('fontKey')}")
                        if unmeasurable is not None:
                            unjudged_j += 1
                            F(
                                f"text completeness {el['id']}: "
                                f"UNJUDGEABLE — {unmeasurable}; the "
                                f"element cannot be verified against "
                                f"the pinned fonts and is failed "
                                f"closed, never skipped")
                            continue
                        expected = text_ink_expected_px(
                            text_j, face, fs)
                        checked_j += 1
                        if span < min_frac * expected:
                            F(
                                f"text completeness {el['id']}: rendered "
                                f"ink spans {span:.0f}px of the "
                                f"{expected:.0f}px the text's ink measures "
                                f"(< {min_frac:.2f}x) — the line's end is "
                                f"missing from the render (clipped or "
                                f"wrapped out of its box)")
        print(f"text completeness: {checked_j} single-line elements "
              f"checked on rendered files"
              + (f"; {unjudged_j} UNJUDGEABLE (failed closed)"
                 if unjudged_j else ""))

    # ---- K) mech proofs (fix-design v2 A8/A12/A1/A2) ----
    # No-op cleanly when no chart element carries a mech record.
    if args.segments:
        sections_run.add("K")
        cur_sec["sec"] = "K"
        segments = json.loads(Path(args.segments).read_text())
        shotlist_by_id_k = {s_["shot_id"]: s_
                            for s_ in shotlist["shots"]}
        mech_checked = 0
        with tempfile.TemporaryDirectory() as td:
            for seg in segments:
                video = seg["video"]
                fps_k = seg.get("fps", 30)
                starts = {sh["shot_id"]: sh["start_frame"]
                          for sh in seg["shots"]}
                frame_cache = {}

                def _frame_at(sid, local, _video=video,
                                _starts=starts, _cache=frame_cache,
                                _td=td, _fps=fps_k):
                    if local < 0:
                        return None
                    gframe = _starts[sid] + local
                    if gframe in _cache:
                        _cache[gframe] = _cache.pop(gframe)
                        return _cache[gframe]
                    png = Path(_td) / f"mech-{sid}-{local}.png"
                    if not extract_frame_png(
                            _video, gframe, _fps, png):
                        _cache[gframe] = None
                    else:
                        with Image.open(png) as _im:
                            _cache[gframe] = np.asarray(
                                _im.convert("L"),
                                dtype=np.float64)
                        png.unlink(missing_ok=True)
                    # Bounded LRU: every-frame hold checks
                    # must not retain a whole segment of
                    # decoded float64 frames in memory.
                    while len(_cache) > 8:
                        _cache.pop(next(iter(_cache)))
                    return _cache[gframe]

                for sh in seg["shots"]:
                    sid = sh["shot_id"]
                    if sid in skip_shots:
                        _replay("K", sid)
                        continue
                    mshot = man_shots.get(sid)
                    if not mshot:
                        continue
                    mechs = [e.get("mech") for e in mshot["elements"]
                             if e.get("kind") == "chart"
                             and isinstance(e.get("mech"), dict)]
                    # Diagram nodes: same pixel proof, record
                    # synthesized from manifest frames/bbox
                    # (audit 2026-12-15 — static planted nodes
                    # passed because only chart mech ran).
                    _dg = diagram_mech_record(mshot["elements"])
                    if _dg:
                        mechs.append(_dg)
                    if not mechs:
                        continue
                    srec = shotlist_by_id_k.get(sid) or {}
                    if srec.get("duration_s"):
                        shot_last = int(round(
                            srec["duration_s"] * fps_k)) - 1
                    else:
                        shot_last = max(
                            (e["frames"]["to"] for e in mshot["elements"]),
                            default=0)
                    for mech in mechs:
                        mech_checked += 1
                        for oc in evaluate_mech_shot(
                                sid, mech,
                                lambda local, _sid=sid:
                                    _frame_at(_sid, local),
                                fps=fps_k, shot_last_frame=shot_last,
                                env_w=W, env_h=H):
                            print(oc["line"])
                            if oc["status"] == "FAIL":
                                F(oc["line"])
                            elif oc["status"] == "INCOMPLETE":
                                INC(oc["line"])
        print(f"mech proofs: {mech_checked} mech record(s) "
              f"(chart + synthesized diagram-node) "
              f"checked on rendered files")

    # ---- outcome resolution (post-E8 fix build, synthesis dec. 2) ----
    # Artifact binding: with segments, the file under check for a
    # shot is its segment video; without segments it is the manifest.
    run_date = datetime.date.today()
    artifact_by_shot = {}
    artifact_hashes = {}
    if segments_given and not blocked_sections:
        for sg in json.loads(Path(args.segments).read_text()) if args.segments else []:
            h = sha256_file(sg["video"])
            artifact_hashes[sg["video"]] = h
            for sh_ in sg["shots"]:
                artifact_by_shot[sh_["shot_id"]] = h
    manifest_hash = sha256_file(args.manifest)
    episode = args.episode
    if not episode and shotlist["shots"]:
        episode = shotlist["shots"][0]["shot_id"].split("_")[0].lower()
    entries = []
    if args.adjudications:
        entries = json.loads(Path(args.adjudications).read_text())
        if not isinstance(entries, list):
            raise ValueError("adjudications file must be a JSON list")
    notes = []
    proof_cache = {}
    adjudicated, unadjudicated = [], []
    for rec in fails:
        line, cid = rec["line"], rec["check_id"]
        mshot_id = cid.split(":")[1]
        art = artifact_by_shot.get(mshot_id, manifest_hash)
        cands = [e for e in entries if e.get("check_id") == cid]
        applied = None
        for e in cands:
            if str(e.get("episode", "")).lower() != str(episode).lower():
                continue
            if e.get("artifact_sha256") != art:
                notes.append(
                    f"ADJUDICATION NOTE: entry for {cid} (recorded_on "
                    f"{e.get('recorded_on')}) is bound to artifact "
                    f"{e.get('artifact_sha256')} but the file under check "
                    f"hashes to {art} — entry NOT applied, line still FAILs")
                continue
            try:
                rec_on = datetime.date.fromisoformat(str(e.get("recorded_on")))
            except ValueError:
                notes.append(f"ADJUDICATION NOTE: entry for {cid} carries an "
                             f"unparseable recorded_on {e.get('recorded_on')!r} — NOT applied")
                continue
            if rec_on > run_date:
                notes.append(f"ADJUDICATION NOTE: entry for {cid} was recorded "
                             f"{rec_on} AFTER this run ({run_date}) — not "
                             f"pre-registered, NOT applied")
                continue
            proof = proof_cache.get(id(e))
            if proof is None:
                proof = adjudication_proof(args.adjudications, e, art,
                                           args.manifest,
                                           bool(segments_given), rec_on)
                proof_cache[id(e)] = proof
            if not proof[0]:
                notes.append(f"ADJUDICATION NOTE: entry for {cid} "
                             f"(recorded_on {e.get('recorded_on')}) claims "
                             f"pre-registration but the git proof fails: "
                             f"{proof[1]} — NOT applied, line still FAILs")
                continue
            applied = e
            break
        if applied is not None:
            rid = applied.get("id") or f"{cid}@{applied.get('recorded_on')}"
            adjudicated.append({**rec, "register_id": rid,
                                "reason": applied.get("reason", "")})
        else:
            unadjudicated.append(rec)
    for n in notes:
        print(n)
    sections, overall, exit_code = resolve_outcomes(
        adjudicated, unadjudicated,
        blocked_sections=blocked_sections,
        segments_given=segments_given,
        sections_run=sections_run,
        incomplete=incompletes)
    if args.outcomes_out:
        Path(args.outcomes_out).write_bytes(json.dumps({
            "tool": "check_render", "episode": episode,
            "run_date": run_date.isoformat(), "overall": overall,
            "exit_code": exit_code,
            "artifact_sha256": artifact_hashes or {"manifest": manifest_hash},
            "sections": sections,
            "adjudicated": [{"check_id": r["check_id"], "line": r["line"],
                             "register_id": r["register_id"],
                             "reason": r["reason"]} for r in adjudicated],
            "failures": [{"check_id": r["check_id"], "line": r["line"]}
                         for r in unadjudicated],
            "incomplete": [{"check_id": r["check_id"],
                            "line": r["line"]}
                           for r in incompletes],
            "notes": notes}, indent=1).encode("utf-8") + b"\n")
    # ---- per-shot outcome cache write (programme item a) ----
    # This run's measured shots become cache entries under
    # the digests the driver supplied; shots replayed from
    # the incoming cache carry their entries forward
    # untouched. Section A lines are never cached (section A
    # re-runs from the manifest on every invocation), and a
    # shot the driver gave no digest for gets no entry — it
    # cannot be replayed later, so it is not recorded as if
    # it could.
    if args.outcomes_cache_out:
        _grouped = {}
        for _rec in fails:
            _parts = _rec["check_id"].split(":")
            if len(_parts) < 3 or _parts[1] == "*" \
                    or _rec.get("sec", "A") == "A":
                continue
            _grouped.setdefault(_parts[1], {}).setdefault(
                _rec["sec"], {"fails": [], "incompletes": []})
            _grouped[_parts[1]][_rec["sec"]]["fails"].append(
                _rec["line"])
        for _rec in incompletes:
            _parts = _rec["check_id"].split(":")
            if len(_parts) < 3 or _parts[1] == "*" \
                    or _rec.get("sec", "A") == "A":
                continue
            _grouped.setdefault(_parts[1], {}).setdefault(
                _rec["sec"], {"fails": [], "incompletes": []})
            _grouped[_parts[1]][_rec["sec"]][
                "incompletes"].append(_rec["line"])
        _shots_out = {}
        if cache_in is not None:
            for _sid in skip_shots:
                _ent = (cache_in.get("shots") or {}).get(_sid)
                if _ent is not None:
                    _shots_out[_sid] = _ent
        if segments_given and not blocked_sections:
            for _sg in json.loads(
                    Path(args.segments).read_text()):
                for _sh in _sg["shots"]:
                    _sid = _sh["shot_id"]
                    if _sid in skip_shots \
                            or _sid not in shot_digests:
                        continue
                    _shots_out[_sid] = {
                        "digest": shot_digests[_sid],
                        "probe_ok": probe_ok_by_shot.get(_sid),
                        "sections": _grouped.get(_sid, {})}
        _cache_doc = {"format":
                      "check_render-outcomes-cache-v1",
                      "header": cache_header,
                      "shots": _shots_out}
        _out_p = Path(args.outcomes_cache_out)
        _tmp_p = _out_p.with_name(_out_p.name + ".tmp")
        _tmp_p.write_bytes(
            (json.dumps(_cache_doc, indent=1)
             + "\n").encode("utf-8"))
        os.replace(_tmp_p, _out_p)
        print(f"outcomes cache: wrote {len(_shots_out)} shot "
              f"entries to {_out_p}")
    if incompletes:
        print(f"CHECK INCOMPLETE ({len(incompletes)}):")
        for r in incompletes:
            print(f"  - [UNDETERMINED] {r['line']}")
    if adjudicated:
        print(f"CHECK ADJUDICATED ({len(adjudicated)}):")
        for r in adjudicated:
            print(f"  - [ADJUDICATED] {r['line']} (register: {r['register_id']})")
    if unadjudicated:
        print(f"CHECK FAIL ({len(unadjudicated)}):")
        for r in unadjudicated:
            print(f"  - {r['line']}")
        print(f"elapsed: {time.monotonic() - _t0:.1f}s")
        return 1
    if blocked_sections:
        print(f"CHECK BLOCKED: sections {','.join(blocked_sections)} lacked "
              f"required evidence (see above)")
        print(f"elapsed: {time.monotonic() - _t0:.1f}s")
        return 1
    if overall == "INCOMPLETE":
        # v2.11 (Class M1, F-43): a section did not run — the
        # run is INCOMPLETE, and the printed verdict agrees
        # with the outcomes file.
        _inc = [sec for sec, s in sections.items()
                if s["outcome"] == "INCOMPLETE"]
        print(f"CHECK INCOMPLETE: section(s) {','.join(_inc)} "
              f"did not run — a section that never ran is not "
              f"a pass (v2.11, Class M1, F-43)")
        print(f"elapsed: {time.monotonic() - _t0:.1f}s")
        return 1
    if adjudicated:
        print("CHECK ADJUDICATED: every failing line is covered by a "
              "pre-registered adjudication (not a PASS)")
    else:
        print("CHECK PASS: appearance audit clean (manifest + probe)")
    print(f"elapsed: {time.monotonic() - _t0:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
