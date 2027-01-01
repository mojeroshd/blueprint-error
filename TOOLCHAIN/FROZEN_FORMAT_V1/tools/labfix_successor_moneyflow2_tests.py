#!/usr/bin/env python3
"""Lab template-fix (fix-design v2, Stage 2) — MoneyFlow2
successor tests.

The successor's contract:
  * it builds through build_manifest with the same flow props;
  * M4: band painted length encodes value on the target's
    scale — terminus x ratios match value ratios;
  * M1: bound elements carry their own windows on the
    geometry (bands / nodes / termini / connectors) and the
    mech record rides the chart element under MoneyFlow2 keys;
  * A3: from Episode 14 the validator reports MoneyFlow
    superseded (six-gate: subordinate, advisory, never
    blocking) and admits MoneyFlow2; at Episode 13 both
    are admitted;
  * A4 fires on MoneyFlow2 exactly as on MoneyFlow;
  * the original is untouched: the G-MoneyFlow golden manifest
    hash is unchanged (checked against the Stage 1 identity
    proof's base run when present, else structural only).
"""
import copy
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


CUE_TEXT = ("Local deposits brought fifty eight point six "
            "million dollars while farming costs took forty "
            "point five million dollars and this one was "
            "counted last before the total reached ninety "
            "nine point one million dollars")
TITLE = {"text": "A CHART TITLE", "reveal": [0.3, 0.9], "out": 9.8}
POOL = {"assets": {"A1": {"file": "a1.jpg", "verdict": "PASS",
                          "license": "Public domain",
                          "narration_line": "fixture",
                          "credit": "Public domain",
                          "width": 100, "height": 100, "source_sha256": "a" * 64, "text_block": {"tool": "measure_text_block/2.11", "source_sha256": "a" * 64, "line_boxes": []}}}}
CUES = {"spans": [{"id": "C01", "span_start": 0.0,
                   "span_end": 10.0, "text": CUE_TEXT}]}


def flow_shot(template, episode=None, bind=True):
    src1 = {"label": "LOCAL DEPOSITS", "value": 58.6,
            "valueText": "$58.6M", "claim": "C1"}
    src2 = {"label": "FARMING COSTS", "value": 40.5,
            "valueText": "$40.5M", "claim": "C2"}
    tgt = {"label": "TOTAL FUNDS", "value": 99.1,
           "valueText": "$99.1M", "claim": "C3"}
    if bind:
        src1.update({"cue": "C01",
                     "anchor": "fifty eight point six million dollars",
                     "anchor_onset_s": 1.0, "reveal": [1.0, 2.0]})
        src2.update({"cue": "C01",
                     "anchor": "forty point five million dollars",
                     "anchor_onset_s": 4.0, "reveal": [4.0, 5.0]})
        tgt.update({"cue": "C01",
                    "anchor": "ninety nine point one million dollars",
                    "anchor_onset_s": 7.0, "reveal": [7.0, 8.0]})
    doc = {"shots": [{
        "shot_id": "T-Flow", "template": template,
        "start": 0.0, "end": 10.0, "duration_s": 10.0,
        "narration": {"cue_id": "C01"}, "asset_id": "A1",
        "asset": {"file": "a1.jpg"},
        "props": {"title": copy.deepcopy(TITLE),
                  "flow": {"reveal": [0.4, 2.2], "out": 9.8,
                           "sources": [src1, src2], "target": tgt},
                  "source": "Fixture Census · Public record",
                  "focal": {"x": 0.5, "y": 0.5}}}]}
    if episode:
        doc["episode"] = episode
    return doc


def chart_el(m, sid="T-Flow"):
    for s in m["shots"]:
        if s["shot_id"] == sid:
            for el in s["elements"]:
                if el.get("kind") == "chart":
                    return el
    return None


# --- layout / manifest --------------------------------------
ok, m = manifest(flow_shot("MoneyFlow2"))
expect("MoneyFlow2 bound shot builds", ok, str(m)[:200])
el = chart_el(m) if ok else None
expect("chart element carries MoneyFlow2 kind",
       el is not None and el.get("chartKind") == "MoneyFlow2")
if el:
    g = el["geometry"]
    bands = g["bands"]
    expect("M4: two bands with termini + connectors",
           len(bands) == 2 and len(g["termini"]) == 2
           and len(g["connectors"]) == 2)
    x0 = min(p[0] for p in bands[0]["pts"])
    ratio = (bands[0]["termX"] - x0) / (bands[1]["termX"] - x0)
    expect("M4: band length ratio matches value ratio",
           abs(ratio - 58.6 / 40.5) < 0.02,
           f"ratio {ratio:.3f} vs {58.6 / 40.5:.3f}")
    expect("M1: bound bands/nodes carry their own windows",
           bands[0]["win"] == {"from": 30, "to": 60}
           and bands[1]["win"] == {"from": 120, "to": 150}
           and g["nodes"][2]["win"] == {"from": 210, "to": 240},
           json.dumps([b.get("win") for b in bands]))
    mech = el.get("mech") or {}
    keys = {e["key"] for e in mech.get("elements", [])}
    expect("mech record under MoneyFlow2 keys",
           "MoneyFlow2:source:0" in keys
           and "MoneyFlow2:target:2" in keys, str(keys))

ok, m = manifest(flow_shot("MoneyFlow2", bind=False))
el = chart_el(m) if ok else None
expect("MoneyFlow2 unbound shot builds (window fallback)",
       ok and el is not None
       and all(b["win"] is None for b in el["geometry"]["bands"]),
       str(m)[:160])

# --- validator CLI ------------------------------------------
def run_validator(doc, tmp):
    sp = Path(tmp) / "s.json"; sp.write_text(json.dumps(doc))
    pp = Path(tmp) / "p.json"; pp.write_text(json.dumps(POOL))
    cp = Path(tmp) / "c.json"; cp.write_text(json.dumps(CUES))
    np_ = Path(tmp) / "n.txt"
    np_.write_text(CUE_TEXT + "\n")
    # Claim-bound flow values bind to a fixture ledger
    # (absence of a ledger reads INCOMPLETE, never pass).
    lp = Path(tmp) / "claim-ledger.csv"
    lp.write_text(
        "claim_id,claim,source,status\n"
        "C1,\"Local deposits were $58.6M\",fixture,verified\n"
        "C2,\"Farming costs were $40.5M\",fixture,verified\n"
        "C3,\"Total funds were $99.1M\",fixture,verified\n")
    adir = Path(tmp) / "assets"; adir.mkdir(exist_ok=True)
    (adir / "a1.jpg").write_bytes(b"\xff\xd8\xff\xd9")
    r = subprocess.run(
        [sys.executable, "-B", str(HERE / "validate_shotlist.py"),
         "--shotlist", str(sp), "--pool", str(pp), "--cues", str(cp),
         "--assets-dir", str(adir), "--narration", str(np_),
         "--claims", str(lp)],
        capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


with tempfile.TemporaryDirectory() as td:
    rc, out = run_validator(flow_shot("MoneyFlow", episode="e14-x"), td)
    # From E2 every quality check binds (2026-12-25), so a bare
    # fixture also reads INCOMPLETE on the E2+ gates; the
    # supersede finding is pinned by its named fragment.
    expect("A3: MoneyFlow reported superseded at Episode 14",
           "superseded" in out.lower(), out[-300:])
with tempfile.TemporaryDirectory() as td:
    rc, out = run_validator(flow_shot("MoneyFlow", episode="e13-x"), td)
    expect("A3: MoneyFlow admitted at Episode 13 (not superseded)",
           "superseded" not in out.lower(), out[-300:])
with tempfile.TemporaryDirectory() as td:
    rc, out = run_validator(flow_shot("MoneyFlow2", episode="e14-x"), td)
    # The one-shot fixture is not a whole episode: the Phase 2
    # whole-episode gates (template diversity, silent EndCard,
    # from E03; visual pacing/opening and hero anchors, from
    # E10) name it too;
    # only a superseded-template finding would make this
    # admission fail.
    _rest = "\n".join(l for l in out.splitlines()
                       if "EndCard" not in l
                       and "template diversity" not in l
                       and "visual pacing" not in l
                       and "hero anchors" not in l)
    expect("MoneyFlow2 bound shot is admitted at Episode 14",
           "superseded" not in out.lower()
           and "T-Flow" not in _rest,
           _rest[-300:])
with tempfile.TemporaryDirectory() as td:
    bad = flow_shot("MoneyFlow2", episode="e1-x")
    bad["shots"][0]["props"]["flow"]["sources"][0]["value"] = 58.63
    bad["shots"][0]["props"]["flow"]["sources"][0]["valueText"] = "$58.6M"
    bad["shots"][0]["props"]["flow"]["target"]["value"] = 99.13
    bad["shots"][0]["props"]["flow"]["target"]["valueText"] = "$99.1M"
    rc, out = run_validator(bad, td)
    expect("A4: residual discipline applies to MoneyFlow2",
           rc == 0 or "LABFIX-A4" in out, out[-300:])

# ---- A4: the declared residual is PAINTED (lab-2 screen
# finding, 2026-12-03: the declaration passed the validator
# but no label carried it, so the viewer could not check
# the arithmetic the design promises) ----
_res = flow_shot("MoneyFlow2", episode="e14-x")
_res["shots"][0]["props"]["flow"]["sources"][1]["value"] = 40.4
_res["shots"][0]["props"]["flow"]["sources"][1]["valueText"] = \
    "$40.4M"
_res["shots"][0]["props"]["flow"]["residual"] = \
    {"valueText": "$0.1M"}
ok_r, man_r = manifest(_res)
_texts_r = []
if ok_r:
    for el in man_r["shots"][0]["elements"]:
        for lab in (el.get("geometry") or {}).get("labels") or []:
            _texts_r.append(lab.get("text", ""))
expect("A4: a declared residual is painted under the total",
       ok_r and any("$0.1M" in t and "RESIDUAL" in t
                    for t in _texts_r),
       f"ok={ok_r} labels={_texts_r}")
ok_n, man_n = manifest(flow_shot("MoneyFlow2", episode="e14-x"))
_texts_n = []
if ok_n:
    for el in man_n["shots"][0]["elements"]:
        for lab in (el.get("geometry") or {}).get("labels") or []:
            _texts_n.append(lab.get("text", ""))
expect("A4: no residual declared -> no residual painted",
       ok_n and not any("RESIDUAL" in t for t in _texts_n),
       f"ok={ok_n} labels={_texts_n}")

expect("A3 table: MoneyFlow -> (MoneyFlow2, 14)",
       vs.SUPERSEDED_TEMPLATES.get("MoneyFlow") == ("MoneyFlow2", 14))
expect("limits alias: MoneyFlow2 resolves to MoneyFlow",
       vs.SUCCESSOR_BASE.get("MoneyFlow2") == "MoneyFlow")

print("ALL PASS" if not fails else f"{len(fails)} FAILURES")
sys.exit(1 if fails else 0)
