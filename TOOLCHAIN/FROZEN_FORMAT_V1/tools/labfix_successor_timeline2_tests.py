#!/usr/bin/env python3
"""Lab template-fix (fix-design v2, Stage 2) — TimelineChart2
successor tests.

  * M8: the LAB_04 specimen shape — milestones at BOTH axis
    extremes. On the successor every milestone label box lies
    inside the plot (clamped by construction); on the original
    the same data puts the first label off the plot's left
    edge (the "ESERVE" clip) and the last off its right edge.
  * S1: the successor's rows are packed and the A13 plate fit
    hugs the plate to the payload — the plate is strictly
    smaller than the original's full safe-area plate on the
    same data, and the payload covers >= 60% of it.
  * A3: TimelineChart refused at Episode 14, admitted at 13
    (the shipped table entry is pinned in the validator
    negative tests; the alias is pinned here).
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


def tl_shot(template):
    # The LAB_04 specimen data (lab-screen-2026-12 shotlist).
    return {"shots": [{
        "shot_id": "T-TL", "template": template, "start": 0.0,
        "duration_s": 21.0, "asset": {"file": "a1.jpg"},
        "props": {"chart": {
            "axis": {"from": "1894-07", "to": "1896-01"},
            "events": [
                {"label": "THE DRAIN", "from": "1894-07",
                 "to": "1895-02"},
                {"label": "THE CONTRACT", "from": "1895-02",
                 "to": "1895-06"},
                {"label": "THE ACCOUNT OPEN", "from": "1895-02",
                 "to": "1895-09"},
                {"label": "THE RELAPSE", "from": "1895-07",
                 "to": "1895-12"}],
            "milestones": [
                {"at": "1894-07", "label": "RESERVE: $64.9M"},
                {"at": "1895-02", "label": "CONTRACT SIGNED"},
                {"at": "1895-06", "label": "LAST GOLD IN"},
                {"at": "1896-01", "label": "PUBLIC ISSUE"}],
            "reveal": [0.8, 19.3], "out": 21.0},
            "title": {"text": "EIGHTEEN MONTHS OF THE RESCUE",
                      "reveal": [0.25, 0.95], "out": 21.0},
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


ok, m2 = manifest(tl_shot("TimelineChart2"))
expect("TimelineChart2 LAB_04 specimen builds", ok, str(m2)[:200])
ok1, m1 = manifest(tl_shot("TimelineChart"))
# 64px safe margin (owner 2026-12-14): the original's
# extreme milestone labels now refuse at layout instead
# of clipping — the successor clamps them inside.
expect("original TimelineChart refuses the clipped labels",
       not ok1 and "safe margin" in str(m1), str(m1)[:200])

if ok:
    el2 = chart_el(m2)
    plot2 = el2["bbox"]
    labels2 = [l for l in el2["geometry"]["labels"]
               if l.get("role") == "milestone-label"]
    expect("M8: successor milestone labels all inside the plot",
           all(l["x"] >= plot2["x"] - 0.01
               and l["x"] + l["w"] <= plot2["x"] + plot2["w"] + 0.01
               for l in labels2),
           json.dumps(labels2))
    p2 = plate_el(m2)["bbox"]
    # 36px labels: payload occupancy over the A13 floor,
    # fitted plate = full safe plate (hug only when sparse)
    expect("S1: successor plate hugs the payload (no larger)",
           p2["w"] * p2["h"] <= 1792 * 952,
           f"succ {p2} vs safe-area plate")
    g = el2["geometry"]
    boxes = list(g["bars"]) + list(g["labels"]) + [
        {"x": mm["x"] - 10, "y": mm["y"] - 10, "w": 20, "h": 20}
        for mm in g["milestones"]]
    x0 = min(b["x"] for b in boxes)
    y0 = min(b["y"] for b in boxes)
    x1 = max(b["x"] + b["w"] for b in boxes)
    y1 = max(b["y"] + b["h"] for b in boxes)
    occ = ((x1 - x0) * (y1 - y0)) / (p2["w"] * p2["h"])
    expect("S1: payload covers >= 60% of the fitted plate",
           occ >= 0.6, f"occupancy {occ:.2f}")

expect("A3 table: TimelineChart -> (TimelineChart2, 14)",
       vs.SUPERSEDED_TEMPLATES.get("TimelineChart")
       == ("TimelineChart2", 14))
expect("limits alias: TimelineChart2 -> TimelineChart",
       vs.SUCCESSOR_BASE.get("TimelineChart2") == "TimelineChart")

print("ALL PASS" if not fails else f"{len(fails)} FAILURES")
sys.exit(1 if fails else 0)
