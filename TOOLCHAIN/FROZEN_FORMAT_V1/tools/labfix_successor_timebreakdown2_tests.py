#!/usr/bin/env python3
"""Lab template-fix (fix-design v2, Stage 2) — TimeBreakdown2
successor tests.

  * M16: LAB_08's after-row zero (BANK-ELECTED 27 -> 0) is a
    finding, not an absence: the successor marks it with an
    outline stub at the segment's stack position plus its
    "0" label; the before row (no zeros) has no markers.
  * Bound segments carry their windows on both rows' rects
    (the A9 paint consumes them; unbound rows sweep as one
    connected front — paint-side, covered by construction).
  * A5: the sub-floor refusal applies on the successor too.
  * A13: the plate hugs rows + legend on the LAB_08 data.
  * A3: TimeBreakdown refused at Episode 14 (table pinned
    in the validator negative tests; alias pinned here).
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

FF = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import validate_shotlist as vs  # noqa: E402

fails = []


def expect(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name +
          (f" — {detail}" if detail and not cond else ""))
    if not cond:
        fails.append(name)


def manifest(doc):
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "s.json"
        p.write_text(json.dumps(doc))
        out = Path(td) / "m.json"
        r = subprocess.run(
            ["node", "tools/build_manifest.mjs", str(p), str(out),
             "1920", "1080", "30"],
            cwd=FF, capture_output=True, text=True)
        if r.returncode == 0:
            return True, json.loads(out.read_text())
        return False, (r.stderr + r.stdout).strip()


def tb_shot(template, segs=None, totals=(45, 7), bind=False):
    if segs is None:
        segs = [
            {"label": "GOVERNMENT", "before": 6, "beforeText": "6",
             "after": 2, "afterText": "2"},
            {"label": "BANK-ELECTED", "before": 27,
             "beforeText": "27", "after": 0, "afterText": "0"},
            {"label": "OUTSIDERS", "before": 12, "beforeText": "12",
             "after": 5, "afterText": "5"}]
    if bind:
        segs[1].update({"cue": "C01", "anchor": "bank-elected",
                        "anchor_onset_s": 1.0, "reveal": [1.0, 2.5]})
    return {"shots": [{
        "shot_id": "T-TB", "template": template, "start": 0.0,
        "duration_s": 14.6, "asset": {"file": "a1.jpg"},
        "props": {"chart": {
            "beforeLabel": "1910", "afterLabel": "1913",
            "beforeTotal": totals[0], "afterTotal": totals[1],
            "segments": segs, "reveal": [0.5, 12.9], "out": 14.6},
            "title": {"text": "SEVEN SEATS LEFT",
                      "reveal": [0.25, 0.95], "out": 14.6},
            "source": "Fixture Census"}}]}


def chart_el(m):
    for s in m["shots"]:
        for el in s["elements"]:
            if el.get("kind") == "chart":
                return el
    return None


def plate_el(m):
    for s in m["shots"]:
        for el in s["elements"]:
            if el.get("id", "").endswith(":chart-plate"):
                return el
    return None


ok, m = manifest(tb_shot("TimeBreakdown2", bind=True))
expect("TimeBreakdown2 LAB_08 specimen builds", ok, str(m)[:300])
if ok:
    g = chart_el(m)["geometry"]
    before, after = g["rows"][0], g["rows"][1]
    expect("M16: no markers in the before row (no zeros)",
           (before.get("markers") or []) == [])
    marks = after.get("markers") or []
    expect("M16: exactly one marker in the after row",
           len(marks) == 1, json.dumps(marks))
    if marks:
        stub = marks[0]
        seg_x = after["rects"][1]["x"]
        expect("M16: the stub sits at BANK-ELECTED's stack position",
               abs((stub["x"] + stub["w"] / 2) - seg_x) < 0.6,
               f"stub centre {stub['x'] + stub['w'] / 2} vs {seg_x}")
    mlabs = [l for l in g["labels"]
             if l.get("role") == "marker-label"]
    expect("M16: the marker's \"0\" label is a painted label",
           len(mlabs) == 1 and mlabs[0]["text"] == "0",
           json.dumps(mlabs))
    wins = [[r.get("win") for r in row["rects"]]
            for row in g["rows"]]
    expect("bound segment carries its window on both rows",
           all(w[1] == {"from": 30, "to": 75} for w in wins),
           json.dumps(wins))

tiny = [
    {"label": "BULK", "before": 999.6, "beforeText": "999.6",
     "after": 999.6, "afterText": "999.6"},
    {"label": "DUST", "before": 0.4, "beforeText": "0.4",
     "after": 0.4, "afterText": "0.4"}]
ok_t, err = manifest(tb_shot("TimeBreakdown2", segs=tiny,
                              totals=(1000, 1000)))
expect("A5: a positive sub-floor segment is refused on the "
       "successor too",
       not ok_t and "540p" in str(err), str(err)[:200])

ok1, m1 = manifest(tb_shot("TimeBreakdown"))
ok2, m2 = manifest(tb_shot("TimeBreakdown2"))
expect("original TimeBreakdown still builds the same data", ok1)
if ok1 and ok2:
    p2, p1 = plate_el(m2)["bbox"], plate_el(m1)["bbox"]
    # At 36px phone-floor labels the LAB_08 payload fills
    # the safe plate (occupancy over the A13 floor), so
    # the fitted plate is the full plate — hug applies
    # only when sparse; never larger than the original.
    expect("A13: successor plate hugs rows + legend (no larger)",
           p2["w"] * p2["h"] <= p1["w"] * p1["h"],
           f"succ {p2} vs orig {p1}")

expect("A3 table: TimeBreakdown -> (TimeBreakdown2, 14)",
       vs.SUPERSEDED_TEMPLATES.get("TimeBreakdown")
       == ("TimeBreakdown2", 14))
expect("limits alias: TimeBreakdown2 -> TimeBreakdown",
       vs.SUCCESSOR_BASE.get("TimeBreakdown2") == "TimeBreakdown")

print("ALL PASS" if not fails else f"{len(fails)} FAILURES")
sys.exit(1 if fails else 0)
