#!/usr/bin/env python3
"""event_overlap_negative_tests.py — the scene-as-event no-overlap rule,
both halves (motion prototype).

Render-time half (src/layout.mjs assertEventClearance /
validateTransitions, driven through node): every planted defect must
throw LimitError — the render cannot happen. Gate half
(tools/event_overlap.py): the same defects, planted directly into laid-out
element lists, must be found by the independent Python geometry; the
legal relations (text in its own plate, bar in its panel) must pass; the
end-to-end gate must FAIL a defective shotlist and PASS a clean one.

Optional: EVENT_OVERLAP_ASSETS=<dir holding volcker-hero.jpg> also runs
the --detect path (face_overlap.check_shot, YuNet on the raw backing) on
a planted face-covering card. Without it that one case prints NOT RUN —
never a silent pass.
"""
import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "src"
sys.path.insert(0, str(HERE))
import event_overlap as eo  # noqa: E402

FAILS = []
RAN = [0]


def check(name, ok, detail=""):
    RAN[0] += 1
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


NODE = r"""
const [src, file] = process.argv.slice(1);
const { layoutShot, validateTransitions } = await import(src + '/layout.mjs');
const fs = await import('node:fs');
const d = JSON.parse(fs.readFileSync(file, 'utf8'));
const env = { width: 1920, height: 1080, fps: 30 };
const out = [];
for (const c of d) {
  try {
    if (c.sequence) { validateTransitions(c.sequence, env); out.push({ ok: true }); }
    else out.push({ ok: true, layout: layoutShot(c.shot, env) });
  } catch (e) { out.push({ ok: false, error: String(e && e.message || e) }); }
}
process.stdout.write(JSON.stringify(out));
"""


def layout_many(cases):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(cases, fh)
    r = subprocess.run(["node", "--input-type=module", "-e", NODE, str(SRC), fh.name], capture_output=True, text=True)
    os.unlink(fh.name)
    if r.returncode:
        raise SystemExit("node bridge failed: " + r.stderr[-500:])
    return json.loads(r.stdout)


def photo(sid="T-1", **props):
    base = {"shot_id": sid, "template": "PhotoFull", "start": 0, "end": 6, "duration_s": 6.0,
            "narration": {"cue_id": "X"}, "asset": {"file": "x.jpg"}, "credit": "Credit · Public domain",
            "props": {"focal": {"x": 0.5, "y": 0.4},
                      "caption": {"text": "A CAPTION", "reveal": [0.3, 1.0], "out": 5.8}}}
    base["props"].update(props)
    return base


ICON_OK = {"name": "bank", "at": 0.5, "x": 0.3, "y": 0.35, "size": 140, "label": "THE FED"}
FACE = {"aspect": 1.5, "boxes": [{"x0": 0.6, "y0": 0.18, "x1": 0.86, "y1": 0.52}]}
CARD = {"title": "PAUL VOLCKER", "reveal": [0.8, 1.5], "out": 7.0, "subline": "FEDERAL RESERVE CHAIRMAN"}


def card_shot(sid, anchor="bottom", **props):
    s = {"shot_id": sid, "template": "PhotoCard", "start": 0, "end": 7.06, "duration_s": 7.06,
         "narration": {"cue_id": "X"}, "asset": {"file": "volcker-hero.jpg"}, "credit": "Edmond J. Safra Center for Ethics",
         "props": {"card": dict(CARD, anchor=anchor), "focal": {"x": 0.72, "y": 0.3}}}
    s["props"].update(props)
    return s



def hero(sid="T-H", layout="loop", template="PhotoFull", **dgkw):
    nodes = dgkw.pop("nodes", [{"text": "OIL", "sub": "PRICED IN DOLLARS", "icon": "barrel"},
                               {"text": "DOLLARS", "sub": "PAID OUT", "icon": "dollar"},
                               {"text": "U.S. BONDS", "sub": "SURPLUS PARKS", "icon": "bank"},
                               {"text": "SECURITY", "sub": "THE GUARANTEE", "icon": "gavel"}])
    words = dgkw.pop("words", None)
    dg = {"layout": layout, "title": "THE LOOP", "nodes": nodes,
          "steps": [0.3 + 0.8 * i for i in range(len(nodes))], "out": 9.0}
    dg.update(dgkw)
    if dg.get("title") is None:
        dg.pop("title", None)
    if template == "QuoteCard":
        return {"shot_id": sid, "template": template, "start": 0, "end": 10,
                "duration_s": 10.0, "narration": {"cue_id": "X"},
                "props": {"quote": {"text": "\"Pricing is a convention. Reserves are insurance.\"",
                                    "reveal": [0.05, 0.2], "out": 10.0},
                          "attribution": {"text": "THREE THINGS", "reveal": [0.15, 0.3], "out": 10.0},
                          "diagram": dg}}
    s = photo(sid)
    s["template"] = template
    s["duration_s"] = 10.0
    s["end"] = 10
    s["props"]["caption"]["out"] = 10.0
    s["props"]["diagram"] = dg
    if words is not None:
        s["props"]["words"] = words
    return s

def r32_shot(chain_nodes):
    s = hero(layout="chain",
             nodes=[dict(n, sub="ONE TWO THREE FOUR FIVE")
                    for n in chain_nodes],
             steps=[0.1, 0.6, 1.1], out=4.0,
             edges=[{"from": 0, "to": 1}, {"from": 1, "to": 2}])
    s["duration_s"] = 4.0
    s["end"] = 4
    s["props"]["caption"]["out"] = 4.0
    return s

def main():
    # ---------------- render-time half (layout.mjs) ----------------
    cases = [
        ("R1 clean photo + caption lays out", {"shot": photo()}, None),
        # Floating icons are a DELETED class (owner 2026-12-14):
        # any props.icons, however clean, is refused.
        ("R2 props.icons is refused (deleted class)", {"shot": photo(icons=[ICON_OK])}, "props.icons is deleted"),
        ("R3 props.icons empty list is refused", {"shot": photo(icons=[])}, "props.icons is deleted"),
        ("R6 declared face guards pre-existing text: top card over the face is refused",
         {"shot": card_shot("T-6", anchor="top", faces=FACE)}, "protected face"),
        ("R7 same card at the bottom clears the face", {"shot": card_shot("T-7", anchor="bottom", faces=FACE)}, None),
        ("R8 camera_path pan past its overscan is refused (frame edge would show)",
         {"shot": photo(camera_path={"keys": [{"at": 0, "scale": 1.04, "x": 0}, {"at": 6, "scale": 1.04, "x": 5}]})}, "overscan"),
        ("R9 diagram step naming a missing word is refused",
         {"shot": hero(words=[{"text": "a", "at": 0.2}],
                       steps=[{"word": 5}, 1.7, 2.9, 4.1])}, "names word 5"),
        ("R10 parallax with a non-PNG layer is refused",
         {"shot": photo(parallax={"layers": [{"file": "a.jpg", "depth": 0}, {"file": "b.png", "depth": 1}]})}, "PNG"),
        ("R11 unknown diagram node icon name is refused",
         {"shot": hero(nodes=[{"text": "OIL", "icon": "skull"},
                              {"text": "DOLLARS"}, {"text": "BONDS"}])},
         "built-in set"),
        ("R12 diagram first node after 0.6s is refused (empty opening)",
         {"shot": hero(layout="chain",
                       nodes=[{"text": "A"}, {"text": "B"}, {"text": "C"}],
                       steps=[1.5, 2.5, 3.5], title=None,
                       edges=[{"from": 0, "to": 1}, {"from": 1, "to": 2}])},
         "empty opening"),
    ]
    chain_nodes = [{"text": "EXPORTERS", "icon": "barrel"},
                   {"text": "LONDON BANKS", "icon": "bank"},
                   {"text": "IMPORTERS", "icon": "factory"}]
    cases += [
        ("R16 hero loop on PhotoFull lays out", {"shot": hero()}, None),
        ("R17 hero chain + borrow-back edge lays out",
         {"shot": hero(layout="chain", nodes=chain_nodes,
                       edges=[{"from": 0, "to": 1}, {"from": 1, "to": 2},
                              {"from": 2, "to": 0, "at": 6.5}])}, None),
        ("R18 hero dials is refused (deleted class)",
         {"shot": hero(layout="dials", template="QuoteCard",
                       nodes=[{"text": "PRICING", "sub": "A CONVENTION"},
                              {"text": "RESERVES", "sub": "INSURANCE"},
                              {"text": "TREASURIES", "sub": "AN INVESTMENT"}],
                       edges=[])}, "dials' is deleted"),
        ("R19 hero web with a fraying edge lays out",
         {"shot": hero(layout="web", template="QuoteCard",
                       nodes=[{"text": n} for n in
                              ("EXPORTERS", "TREASURY", "BANKS", "IMPORTERS", "DRIVERS")],
                       edges=[{"from": 0, "to": 2, "at": 1.1}, {"from": 1, "to": 2},
                              {"from": 2, "to": 3}, {"from": 4, "to": 3},
                              {"from": 3, "to": 0, "at": 5.0, "fray": 7.0}])}, None),
        ("R20 hero diagram on a non-painting template is refused",
         {"shot": hero(template="MapShot")}, "does not paint the event layer"),
        ("R21 icons on EndCard are refused (deleted class)",
         {"shot": {"shot_id": "T-E1", "template": "EndCard", "start": 0, "end": 6,
                   "duration_s": 6.0, "narration": {"cue_id": "X"},
                   "props": {"card": {"kicker": "NEXT", "title": "GOLD",
                                      "reveal": [0.05, 0.2], "out": 6.0},
                             "icons": [ICON_OK]}}},
         "props.icons is deleted"),
        ("R22 diagram value without a claim is refused",
         {"shot": hero(nodes=[{"text": "OIL", "value": 95, "valueText": "$95B"},
                              {"text": "DOLLARS"}, {"text": "BONDS"}])},
         "claim-bound only"),
        ("R23 claim-bound diagram value lays out",
         {"shot": hero(nodes=[{"text": "OIL", "value": 95, "valueText": "$95B",
                               "claim": "C04"},
                              {"text": "DOLLARS"}, {"text": "BONDS"}])}, None),
        ("R24 an edge whose sampled path crosses a node is refused",
         {"shot": hero(layout="chain", nodes=chain_nodes,
                       edges=[{"from": 0, "to": 1}, {"from": 1, "to": 2},
                              {"from": 0, "to": 2, "bow": 0}])},
         "sampled path crosses"),
        ("R25 a fray before the edge has drawn is refused",
         {"shot": hero(layout="chain", nodes=chain_nodes,
                       edges=[{"from": 0, "to": 1, "at": 4.0, "fray": 4.2},
                              {"from": 1, "to": 2, "at": 1.1}])},
         "fray"),
        # Owner-found E21_02/E21_08/E21_10: partial edge list left a
        # node unconnected; late beats flashed at the cut.
        ("R27 chain missing its second connector is refused",
         {"shot": hero(layout="chain", nodes=chain_nodes,
                       edges=[{"from": 0, "to": 1}])},
         "missing connector 1->2"),
        ("R28 loop missing its return connector is refused",
         {"shot": hero(edges=[{"from": 0, "to": 1}, {"from": 1, "to": 2},
                              {"from": 2, "to": 3}])},
         "missing connector 3->0"),
        ("R29 edge drawing too late to complete + hold is refused",
         {"shot": hero(layout="chain", nodes=chain_nodes,
                       edges=[{"from": 0, "to": 1, "at": 8.0},
                              {"from": 1, "to": 2, "at": 1.1}])},
         "cannot complete with 1.2s hold"),
        ("R30 last node landing too late to complete + hold is refused",
         {"shot": hero(layout="chain", nodes=chain_nodes,
                       steps=[0.3, 1.1, 8.0],
                       edges=[{"from": 0, "to": 1}, {"from": 1, "to": 2}])},
         "last node animation cannot complete"),
        ("R32 diagram reading load over budget is refused",
         {"shot": r32_shot(chain_nodes)},
         "reading load"),
        ("R33 diagram reveals closer than 0.4s are refused",
         {"shot": hero(layout="chain", nodes=chain_nodes,
                       steps=[0.5, 0.7, 2.0],
                       edges=[{"from": 0, "to": 1}, {"from": 1, "to": 2}])},
         "one element at a time"),
        ("R31 short 2-node chain is refused (two boxes, not a mechanism)",
         {"shot": hero(layout="chain", nodes=chain_nodes[:2],
                       steps=[0.05, 0.5], out=2.16,
                       edges=[{"from": 0, "to": 1, "at": 0.5}])},
         "2-node chain"),
        ("R26 unknown hero layout is refused",
         {"shot": hero(layout="spiral")}, "diagram.layout must be"),
    ]
    seq_a = card_shot("S-a")
    seq_b = card_shot("S-b")
    seq_b["transition_in"] = {"kind": "wipe", "dur_s": 0.6}
    seq_b_bad = copy.deepcopy(seq_b)
    seq_b_bad["props"]["card"]["reveal"] = [0.05, 0.75]
    cases += [
        ("R13 transition with text after its window passes", {"sequence": [seq_a, seq_b]}, None),
        ("R14 incoming text inside a wipe window is refused", {"sequence": [seq_a, seq_b_bad]}, "TRANSITION-OVERLAP"),
        ("R15 transition kind outside the set is refused",
         {"sequence": [seq_a, dict(seq_b, transition_in={"kind": "spin", "dur_s": 0.6})]}, "dissolve | push | wipe"),
    ]
    res = layout_many([c for _, c, _ in cases])
    layouts = {}
    for (name, c, want), r in zip(cases, res):
        if want is None:
            check(name, r["ok"], r.get("error", ""))
            if r.get("layout"):
                layouts[name] = r["layout"]
        else:
            check(name, (not r["ok"]) and want in r["error"], r.get("error", "laid out without error"))

    # Diagram completion/geometry invariants on laid-out elements:
    # every edge draw ends >=1.2s before out; chain neighbours keep
    # a visible connector run; loop boxes never overlap.
    r17 = layouts["R17 hero chain + borrow-back edge lays out"]["elements"]
    r17_edges = [e for e in r17 if e["kind"] == "diagram-edge"]
    check("R31b chain edges complete >=1.2s before out",
          len(r17_edges) == 3 and all(e["draw"]["to"] <= 9.0 - 1.2 + 0.011 for e in r17_edges),
          [e["draw"] for e in r17_edges])
    r17_nodes = sorted((e for e in r17 if e["kind"] == "diagram-node"),
                       key=lambda e: e["bbox"]["x"])
    gaps = [r17_nodes[i + 1]["bbox"]["x"] - (r17_nodes[i]["bbox"]["x"] + r17_nodes[i]["bbox"]["w"])
            for i in range(len(r17_nodes) - 1)]
    check("R31c chain connector run between boxes >= 95px",
          all(g >= 95 for g in gaps), gaps)
    loop_nodes = [e["bbox"] for e in layouts["R16 hero loop on PhotoFull lays out"]["elements"]
                  if e["kind"] == "diagram-node"]
    overlaps = [(i, j) for i in range(len(loop_nodes)) for j in range(i + 1, len(loop_nodes))
                if loop_nodes[i]["x"] < loop_nodes[j]["x"] + loop_nodes[j]["w"]
                and loop_nodes[j]["x"] < loop_nodes[i]["x"] + loop_nodes[i]["w"]
                and loop_nodes[i]["y"] < loop_nodes[j]["y"] + loop_nodes[j]["h"]
                and loop_nodes[j]["y"] < loop_nodes[i]["y"] + loop_nodes[i]["h"]]
    check("R16b loop node boxes do not overlap (connectors stay visible)",
          overlaps == [], overlaps)

    # ---------------- gate half (independent Python geometry) ----------------
    els = layouts["R16 hero loop on PhotoFull lays out"]["elements"]
    check("G1 clean layout has no findings", eo.geometry_findings("T-1", els, 1920, 1080) == [],
          eo.geometry_findings("T-1", els, 1920, 1080))
    bad = copy.deepcopy(els)
    ic = next(e for e in bad if e["kind"] == "icon")
    cap = next(e for e in bad if e.get("role") == "caption")
    ic["bbox"]["x"], ic["bbox"]["y"] = cap["bbox"]["x"], cap["bbox"]["y"] - 10
    f = eo.geometry_findings("T-1", bad, 1920, 1080)
    check("G2 node icon moved onto the caption text is found", any("OVERLAP" in x for x in f), f)
    bad = copy.deepcopy(els)
    lab = next(e for e in bad if e.get("role") == "diagram-node-title")
    lab["bbox"]["x"] = 5
    f = eo.geometry_findings("T-1", bad, 1920, 1080)
    check("G3 node title pushed out of the safe area is found", any("SAFE" in x for x in f), f)
    zone = {"id": "T-1:face-0", "frames": ic["frames"], "bbox": dict(ic["bbox"])}
    f = eo.geometry_findings("T-1", els, 1920, 1080, [zone])
    check("G4 face zone under a node icon is found", any("FACE" in x for x in f), f)
    hero_els = layouts["R16 hero loop on PhotoFull lays out"]["elements"]
    check("G11 clean hero diagram has no geometry findings",
          eo.geometry_findings("T-H", hero_els, 1920, 1080) == [],
          eo.geometry_findings("T-H", hero_els, 1920, 1080))
    bad = copy.deepcopy(hero_els)
    node = next(e for e in bad if e["kind"] == "diagram-node")
    cap = next(e for e in bad if e.get("role") == "caption")
    node["bbox"]["x"], node["bbox"]["y"] = cap["bbox"]["x"], cap["bbox"]["y"]
    f = eo.geometry_findings("T-H", bad, 1920, 1080)
    check("G12 a hero node dropped onto the caption is found",
          any("OVERLAP" in x for x in f), f)
    bad = copy.deepcopy(hero_els)
    edge = next(e for e in bad if e["kind"] == "diagram-edge")
    edge["pathPts"] = [[cap["bbox"]["x"] + 5, cap["bbox"]["y"] + 5]]
    f = eo.geometry_findings("T-H", bad, 1920, 1080)
    check("G13 a hero edge path planted on the caption is found",
          any("sampled path crosses" in x for x in f), f)
    # Bounding-box overlap with a clear sampled path is NOT a finding:
    # the curve, not its rectangle, is what paints.
    bad = copy.deepcopy(hero_els)
    edge = next(e for e in bad if e["kind"] == "diagram-edge")
    edge["bbox"] = dict(cap["bbox"])
    f = eo.geometry_findings("T-H", bad, 1920, 1080)
    check("G14 edge bbox overlap with a clear path passes",
          not any("sampled path" in x for x in f), f)
    demo = Path(os.environ.get("EVENT_OVERLAP_DEMO", "")) if os.environ.get("EVENT_OVERLAP_DEMO") else None
    # compare + diagram planted defects use laid-out compare / diagram shots
    cmp_shot = {"shot_id": "T-C", "template": "NumberCard2", "start": 0, "end": 6, "duration_s": 6.0, "narration": {"cue_id": "X"},
                "asset": {"file": "x.jpg"}, "credit": "Credit · Public domain",
                "props": {"focal": {"x": 0.5, "y": 0.4}, "compare": {"items": [
                    {"label": "1981", "value": 1559, "text": "$1,559", "at": 0.5},
                    {"label": "TODAY", "value": 681, "text": "$681", "at": 1.5}], "delta": {"text": "$878 LESS", "at": 2.6}}}}
    r = layout_many([{"shot": cmp_shot}])[0]
    check("G5 compare shot lays out clean", r["ok"] and eo.geometry_findings("T-C", r["layout"]["elements"], 1920, 1080) == [], r.get("error"))
    if r["ok"]:
        bad = copy.deepcopy(r["layout"]["elements"])
        v = next(e for e in bad if e.get("role") == "compare-value")
        lb = next(e for e in bad if e.get("role") == "compare-label")
        v["bbox"]["y"] = lb["bbox"]["y"]
        f = eo.geometry_findings("T-C", bad, 1920, 1080)
        check("G6 compare value dropped onto its label is found", any("OVERLAP" in x for x in f), f)
        bad = copy.deepcopy(r["layout"]["elements"])
        d = next(e for e in bad if e.get("role") == "compare-delta")
        cr = next(e for e in bad if e["kind"] == "credit")
        d["bbox"].update({"x": cr["bbox"]["x"], "y": cr["bbox"]["y"]})
        f = eo.geometry_findings("T-C", bad, 1920, 1080)
        check("G7 delta callout moved onto the credit is found", any("OVERLAP" in x for x in f), f)
    # diagram defect: a node dropped onto the caption
    if demo and demo.is_file():
        dd = json.loads(demo.read_text())
        m1 = next(s for s in dd["shots"] if s["shot_id"] == "M1-DocDiagram")
        r = layout_many([{"shot": m1}])[0]
        check("G8 the E20 FOMC diagram shot lays out clean", r["ok"] and eo.geometry_findings("M1", r["layout"]["elements"], 1920, 1080) == [], r.get("error"))
        bad = copy.deepcopy(r["layout"]["elements"])
        node = next(e for e in bad if e["kind"] == "diagram-node")
        cap = next(e for e in bad if e.get("role") == "caption")
        node["bbox"]["y"] = cap["bbox"]["y"]
        node["bbox"]["x"] = cap["bbox"]["x"]
        f = eo.geometry_findings("M1", bad, 1920, 1080)
        check("G9 a diagram node dropped onto the caption is found", any("OVERLAP" in x for x in f), f)
        m1b = copy.deepcopy(m1)
        m1b["props"]["diagram"]["at"] = 0.5
        r = layout_many([{"shot": m1b}])[0]
        check("G10 a diagram lifting before the camera lands is refused", (not r["ok"]) and "precedes the camera landing" in r["error"], r.get("error"))
    else:
        print("NOT RUN  G8-G10 (set EVENT_OVERLAP_DEMO to the demo shotlist with the E20 FOMC diagram shot)")

    # ---------------- end to end ----------------
    with tempfile.TemporaryDirectory() as td:
        good = Path(td) / "good.json"
        good.write_text(json.dumps({"shots": [hero(), card_shot("T-7", faces=FACE)],
                                    "sequences": [{"id": "Q", "shots": [seq_a, seq_b]}]}))
        rc, rep = eo.run(good)
        check("E1 gate PASSes a clean shotlist (exit 0)", rc == 0, rep.get("findings"))
        badf = Path(td) / "bad.json"
        badf.write_text(json.dumps({"shots": [photo(icons=[ICON_OK]), card_shot("T-6", anchor="top", faces=FACE)],
                                    "sequences": [{"id": "Q", "shots": [seq_a, seq_b_bad]}]}))
        rc, rep = eo.run(badf)
        kinds = " ".join(rep.get("findings", []))
        check("E2 gate FAILs the defective shotlist (exit 1) with all three findings",
              rc == 1 and "props.icons is deleted" in kinds and "protected face" in kinds and "TRANSITION" in kinds, kinds)
        gp = HERE.parent / "goldens" / "golden-props.json"
        rc, rep = eo.run(gp)
        check("E3 backward compatibility: no golden shot carries an event prop, gate PASS on all",
              rc == 0 and not any(s["events"] for s in rep["shots"].values()), rep.get("findings"))
        assets = os.environ.get("EVENT_OVERLAP_ASSETS")
        if assets and (Path(assets) / "volcker-hero.jpg").is_file():
            # A top card planted on Volcker's face, NO props.faces declared: only
            # the detector path (raw-backing enumeration) can know the face.
            top = card_shot("T-D")
            fil = Path(td) / "det.json"
            top = card_shot("T-D", anchor="top")
            fil.write_text(json.dumps({"shots": [dict(top, props=dict(top["props"], camera_path={"keys": [{"at": 0, "scale": 1.02}, {"at": 7.06, "scale": 1.1}]}))]}))
            rc, rep = eo.run(fil, assets=assets, detect=True)
            st = rep["shots"]["T-D"].get("face_overlap_state")
            check("E4 --detect: face_overlap.check_shot (YuNet, raw backing) FAILs a top card on Volcker's face (no declared face)",
                  rc == 1 and st == "FAIL", (st, rep.get("findings")))
            ok = card_shot("T-E")
            fil.write_text(json.dumps({"shots": [dict(ok, props=dict(ok["props"], camera_path={"keys": [{"at": 0, "scale": 1.02}, {"at": 7.06, "scale": 1.1}]}))]}))
            rc, rep = eo.run(fil, assets=assets, detect=True)
            st = rep["shots"]["T-E"].get("face_overlap_state")
            check("E5 --detect: the bottom card PASSes the face gate", rc == 0 and st == "PASS", (st, rep.get("findings")))
        else:
            print("NOT RUN  E4-E5 (set EVENT_OVERLAP_ASSETS to a dir holding volcker-hero.jpg)")
    print()
    if FAILS:
        print(f"event_overlap_negative_tests: FAIL ({len(FAILS)} of {RAN[0]})")
        for n in FAILS:
            print(" -", n)
        return 1
    print(f"event_overlap_negative_tests: ALL PASS ({RAN[0]} cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
