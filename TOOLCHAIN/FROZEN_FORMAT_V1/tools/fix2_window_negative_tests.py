#!/usr/bin/env python3
"""Negative tests for fix round 2 (library v2.9) — the
window-gates items of the harvest-7 consolidated scope:

  item 15 (audit-5 B-F7): compute() judges the shots the
  manifest carries; a shotlist shot missing from the
  manifest (or an extra manifest shot) silently narrowed
  the judged set — E8 minus E8_09 flipped plate_lead to
  PASS. compute() now adds a manifest_parity violation to
  EVERY gate, in both directions.
  item 22 (audit-3 #9): gate_text_hold computed holds from
  the shotlist prop windows alone; a quote element present
  for 0.20 s in the manifest passed with a +3.9 s margin.
  The element's manifest presence is now cross-checked
  against the window it binds to.
  item 22 (audit-4): gate_band_draw silently skipped a
  banded DocPage with no manifest band element and no
  bandWindow; gate_count_window treated count == 0 as
  "no counter".
  item 22 (audit-5 D-6): the word-count rule exists in
  three copies (validate_shotlist.words, window_gates
  .word_count, layout.mjs wordCount); the Python copies
  now implement the JS semantics exactly (JS \\s set,
  UTF-16 length, \\p{L}\\p{N} classes), pinned by a parity
  probe against the layout engine itself.

Run: python3 tools/fix2_window_negative_tests.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import window_gates as wg  # noqa: E402
import validate_shotlist as vs  # noqa: E402

FAILS = []
LIMITS = {"global": {"hold_words_per_second": 2.5,
                     "min_hold_s": 1.2},
          "gates": {"plate_max_lead_s": 0.3,
                    "docpage_band_min_draw_s": 0.6,
                    "count_min_window_s": 1.2,
                    "first_reveal_max_offset_s": 0.5},
          "complexity": {"static_first_min_complete_s": 0.3}}


def expect(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILS.append(name)


def kinds(gate):
    return [v["kind"] for v in gate["violations"]]


# --- item 15: manifest parity --------------------------------
SL = {"shots": [
    {"shot_id": "S1", "start": 0, "end": 6, "duration_s": 6,
     "template": "EndCard", "props": {}},
    {"shot_id": "S2", "start": 6, "end": 12, "duration_s": 6,
     "template": "EndCard", "props": {}}]}
MF_ONE = {"env": {"fps": 30}, "shots": [
    {"shot_id": "S1", "elements": []}]}
rec = wg.compute(SL, MF_ONE, LIMITS)["window_gates"]
expect("fix2 B-F7 shot missing from manifest fails every gate",
       all(g["status"] == "fail"
           and "manifest_parity" in kinds(g)
           for g in rec.values()),
       str({k: kinds(v) for k, v in rec.items()}))
MF_EXTRA = {"env": {"fps": 30}, "shots": [
    {"shot_id": "S1", "elements": []},
    {"shot_id": "S2", "elements": []},
    {"shot_id": "SX", "elements": []}]}
rec = wg.compute(SL, MF_EXTRA, LIMITS)["window_gates"]
expect("fix2 B-F7 extra manifest shot fails every gate",
       all(g["status"] == "fail"
           and "manifest_parity" in kinds(g)
           for g in rec.values()),
       str({k: kinds(v) for k, v in rec.items()}))
MF_OK = {"env": {"fps": 30}, "shots": [
    {"shot_id": "S1", "elements": []},
    {"shot_id": "S2", "elements": []}]}
rec = wg.compute(SL, MF_OK, LIMITS)["window_gates"]
expect("fix2 B-F7 matched shot sets: no parity violations",
       all("manifest_parity" not in kinds(g) for g in rec.values()),
       str({k: kinds(v) for k, v in rec.items()}))

# --- item 22: text_hold manifest cross-check (audit-3 #9) ----
QSHOT = {"shot_id": "Q1", "start": 0, "end": 10,
         "duration_s": 10, "template": "QuoteCard",
         "props": {"quote": {"text": "The bank held the gold",
                             "reveal": [0.4, 1.75], "out": 9.9}}}


def qmanifest(frames):
    return {"env": {"fps": 30}, "shots": [{
        "shot_id": "Q1", "elements": [{
            "id": "Q1:quote", "kind": "text", "role": "quote",
            "text": "The bank held the gold",
            "frames": frames,
            "bbox": {"x": 10, "y": 10, "w": 100, "h": 20}}]}]}


rec = wg.compute({"shots": [QSHOT]}, qmanifest(
    {"from": 294, "to": 300}), LIMITS)["window_gates"]
expect("fix2 #9 quote present 0.20s in manifest fails text_hold",
       rec["text_hold"]["status"] == "fail"
       and "text_hold_manifest_mismatch" in kinds(rec["text_hold"]),
       str(rec["text_hold"])[:240])
rec = wg.compute({"shots": [QSHOT]}, qmanifest(
    {"from": 12, "to": 297}), LIMITS)["window_gates"]
expect("fix2 #9 quote present across its window passes",
       rec["text_hold"]["status"] == "pass",
       str(rec["text_hold"])[:240])

# Diagram sub_at (E21 visual round): the sub paints on its
# own spoken word (sub_at 3.88, frame 116), after its node
# step (2.8, frame 84). Its hold window must start at
# sub_at — binding it to the step failed 17 correctly
# painted subs as manifest mismatches. A sub absent long
# past sub_at still fails.
DGSHOT = {"shot_id": "DG1", "start": 0, "end": 12,
          "duration_s": 12, "template": "KineticStatement",
          "props": {"diagram": {
              "layout": "chain", "title": "FOLLOW THE PAYMENT",
              "titleAt": 0.1, "out": 12.0, "steps": [2.8],
              "nodes": [{"text": "DRIVERS", "sub": "$11.65",
                         "sub_at": 3.88}]}}}


def dgmanifest(sub_from):
    els = [
        {"id": "DG1:diagram-title", "kind": "text",
         "role": "diagram-title", "text": "FOLLOW THE PAYMENT",
         "frames": {"from": 3, "to": 360},
         "bbox": {"x": 0, "y": 0, "w": 100, "h": 20}},
        {"id": "DG1:diagram-node-0-title", "kind": "text",
         "role": "diagram-node-title", "text": "DRIVERS",
         "frames": {"from": 84, "to": 360},
         "bbox": {"x": 0, "y": 30, "w": 100, "h": 20}},
        {"id": "DG1:diagram-node-0-sub", "kind": "text",
         "role": "diagram-node-sub", "text": "$11.65",
         "frames": {"from": sub_from, "to": 360},
         "bbox": {"x": 0, "y": 60, "w": 100, "h": 20}}]
    return {"env": {"fps": 30},
            "shots": [{"shot_id": "DG1", "elements": els}]}


rec = wg.compute({"shots": [DGSHOT]}, dgmanifest(116),
                 LIMITS)["window_gates"]
expect("diagram sub present from sub_at passes text_hold",
       rec["text_hold"]["status"] == "pass",
       str(rec["text_hold"])[:240])
rec = wg.compute({"shots": [DGSHOT]}, dgmanifest(300),
                 LIMITS)["window_gates"]
expect("diagram sub absent past sub_at fails text_hold",
       rec["text_hold"]["status"] == "fail"
       and "text_hold_manifest_mismatch"
       in kinds(rec["text_hold"]),
       str(rec["text_hold"])[:240])

# --- item 22: band_draw missing + count == 0 ------------------
DSHOT = {"shot_id": "D1", "start": 0, "end": 8,
         "duration_s": 8, "template": "DocPage",
         # v2.11 Batch 8 (CE-B8-3): bandedness is keyed on
         # props.passage — the authored band rectangle is
         # deleted (Class I).
         "props": {"passage": {"lines": [0, 2]}}}
DMF = {"env": {"fps": 30}, "shots": [
    {"shot_id": "D1", "elements": []}]}
rec = wg.compute({"shots": [DSHOT]}, DMF, LIMITS)["window_gates"]
expect("fix2 band_draw: banded DocPage, no band element, fails",
       "band_draw_missing" in kinds(rec["band_draw"]),
       str(rec["band_draw"])[:240])
DMF2 = {"env": {"fps": 30}, "shots": [{"shot_id": "D1",
        "elements": [{"id": "D1:band", "kind": "band",
                      "draw": {"from": 1.0, "to": 2.0},
                      "frames": {"from": 0, "to": 240},
                      "bbox": {"x": 0, "y": 0, "w": 10, "h": 10}}]}]}
rec = wg.compute({"shots": [DSHOT]}, DMF2, LIMITS)["window_gates"]
expect("fix2 band_draw: band element with draw passes (control)",
       rec["band_draw"]["status"] == "pass"
       and rec["band_draw"]["checked"] == 1,
       str(rec["band_draw"])[:240])

NSHOT = {"shot_id": "N1", "start": 0, "end": 6,
         "duration_s": 6, "template": "NumberCard",
         "props": {"value": {"count": 0, "text": "0",
                             "reveal": [0.5, 2.5], "out": 5.0}}}
NMF = {"env": {"fps": 30}, "shots": [
    {"shot_id": "N1", "elements": []}]}
rec = wg.compute({"shots": [NSHOT]}, NMF, LIMITS)["window_gates"]
expect("fix2 count_window: count == 0 is a counter (checked)",
       rec["count_window"]["checked"] == 1
       and rec["count_window"]["status"] == "pass",
       str(rec["count_window"])[:240])

# --- item 22: word-count parity (D-6) -------------------------
PROBES = [
    "The vault was full of nails",
    "a\u0085b",            # NEL: JS \s does NOT split
    "a\u001fb",            # unit separator: JS \s does NOT split
    "\U00010348\U00010348\U00010348\U00010348"
    "\U00010348\U00010348\U00010348",  # non-BMP: UTF-16 len 14
    "\U0001F389\U0001F389\U0001F389 party time",
    "WALL STREET — THE BROKERS' GROUND",
    "one/two/three four",
    " x ",
    "supercalifragilisticexpialidocious word",
]
for text in PROBES:
    expect(f"fix2 D-6 python copies agree: {text[:24]!r}",
           wg.word_count(text) == vs.words(text),
           f"{wg.word_count(text)} vs {vs.words(text)}")
with tempfile.TemporaryDirectory() as td:
    probe = Path(td) / "probe.mjs"
    probe.write_text(
        "import { wordCount } from "
        + json.dumps(str(HERE.parent / "src" / "layout.mjs"))
        + ";\nconst cases = JSON.parse(process.argv[2]);\n"
          "console.log(JSON.stringify(cases.map(wordCount)));\n")
    r = subprocess.run(["node", str(probe), json.dumps(PROBES)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        expect("fix2 D-6 node parity probe runs", False,
               r.stderr[:200])
    else:
        js_counts = json.loads(r.stdout)
        for text, js_n in zip(PROBES, js_counts):
            expect(f"fix2 D-6 python == layout.mjs: {text[:24]!r}",
                   wg.word_count(text) == js_n,
                   f"{wg.word_count(text)} vs JS {js_n}")

# CR PR #8: compute() verdicts are record-derived
# (authored windows + manifest endpoints), stamped
# preflight-data so no consumer reads them as rendered
# evidence; statuses themselves are unchanged.
_full = wg.compute(SL, MF_OK, LIMITS)
expect("window gates stamped preflight-data scope/evidence",
       _full["scope"] == "preflight-data"
       and _full["evidence"] == "preflight-data"
       and all(g["scope"] == "preflight-data"
               and g["evidence"] == "preflight-data"
               for g in _full["window_gates"].values()),
       str({k: _full.get(k) for k in ("scope", "evidence")}))

print(f"fix2_window_negative_tests: "
      f"{'FAIL ' + str(len(FAILS)) if FAILS else 'PASS'}")
sys.exit(1 if FAILS else 0)
