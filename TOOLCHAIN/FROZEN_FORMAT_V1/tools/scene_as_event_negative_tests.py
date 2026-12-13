#!/usr/bin/env python3
"""Negative tests for the scene-as-event layer.

Each case must be REFUSED (a named code), never silently repaired: that is the
whole point of the layer's guard. Run:  python3 tools/scene_as_event_negative_tests.py
"""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE = (ROOT / "src" / "scene-as-event.mjs").as_uri()

CASES = [
    (
        "overlap.title_overflow",
        """
const s = SE.planScene({shot_id:'x',template:'BarChart',start:0,end:4,props:{chart:{},source:{},
  title:'A headline that keeps going far past any reasonable length so that two lines at the minimum size cannot hold it and the layout has to refuse instead of shrinking into illegibility'}});
console.log('NONE');
""",
        "E_TITLE_OVERFLOW",
    ),
    (
        "overlap.icon_rail_cap",
        """
const s = SE.planScene({shot_id:'x',template:'PhotoFull',start:0,end:4,
  props:{icons:['document','money','network','clock','scale','camera','arrow_up']}});
console.log('NONE');
""",
        "E_ICON_COUNT",
    ),
    (
        "text_depth.audit_catches_moved_text",
        """
const s = SE.planScene({shot_id:'x',template:'PhotoFull',start:0,end:4,props:{title:'A',depth_layers:2}});
s.layers.find(l => l.role === 'text').depth = 0.5;
const a = SE.auditScene(s);
console.log(a.violations.map(v => v.code).join(','));
""",
        "E_TEXT_DEPTH",
    ),
    (
        "camera.adjacent_doc_moves",
        """
SE.planSequence({shots:[
 {shot_id:'a',template:'DocPage',start:0,end:4,props:{docAspect:0.6}},
 {shot_id:'b',template:'DocPage',start:4,end:8,props:{docAspect:0.6}}]});
console.log('NONE');
""",
        "E_ADJACENT_MOVE",
    ),
    (
        "transition.unmotivated_match_cut",
        """
SE.planSequence({shots:[
 {shot_id:'a',template:'PhotoFull',start:0,end:3,props:{depth_layers:1}},
 {shot_id:'b',template:'BarChart',start:3,end:6,props:{chart:{},source:{},transition:'match-cut'}}]});
console.log('NONE');
""",
        "E_MATCHCUT_UNMOTIVATED",
    ),
    (
        "diagram.no_relations",
        """
SE.parseDocument('- one\\n- two\\n- three');
console.log('NONE');
""",
        "E_DIAGRAM_NO_RELATIONS",
    ),
    (
        "diagram.wrong_vehicle",
        """
SE.planScene({shot_id:'x',template:'BarChart',start:0,end:4,
  props:{chart:{},source:{},document:'a -> b'}});
console.log('NONE');
""",
        "E_DIAGRAM_VEHICLE",
    ),
    (
        "numbers.unit_mismatch",
        """
SE.compareNumbers({a:1,b:2,unit:'USD',unit_b:'PCT'});
console.log('NONE');
""",
        "E_UNIT_MISMATCH",
    ),
    (
        "icons.unknown",
        """
SE.planScene({shot_id:'x',template:'PhotoFull',start:0,end:4,props:{icons:['spaceship']}});
console.log('NONE');
""",
        "E_ICON_UNKNOWN",
    ),
    (
        "camera.unknown_move",
        """
SE.cameraPlan('dolly-zoom', 5);
console.log('NONE');
""",
        "E_CAMERA_MOVE",
    ),
    (
        "contract.missing_prop",
        """
SE.planScene({shot_id:'x',template:'NumberCard2',start:0,end:4,props:{}});
console.log('NONE');
""",
        "E_CONTRACT_PROPS",
    ),
    (
        "sequence.too_short",
        """
SE.planScene({shot_id:'x',template:'PhotoFull',start:0,end:1,props:{depth_layers:1}});
console.log('NONE');
""",
        "E_DURATION",
    ),
]


def run(case_id, body, expected):
    script = (
        'import * as SE from "' + MODULE + '";\n'
        "try {\n" + body + "\n} catch (e) {\n  console.log(e.code || e.name);\n}\n"
    )
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        capture_output=True, text=True, timeout=60,
    )
    out = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
    ok = expected in out
    return ok, expected, out, proc.stderr.strip()[:400]


def main():
    results = []
    for case_id, body, expected in CASES:
        ok, expected, out, err = run(case_id, body, expected)
        results.append({"case": case_id, "expected": expected, "got": out, "ok": ok, "stderr": err})
        print(f"{'PASS' if ok else 'FAIL'}  {case_id}  expected={expected} got={out or '(empty)'}")
    passed = sum(1 for r in results if r["ok"])
    report = {"suite": "scene-as-event negative tests", "passed": passed, "total": len(results), "results": results}
    (ROOT / "out").mkdir(exist_ok=True)
    (ROOT / "out" / "negative-tests.json").write_text(json.dumps(report, indent=2))
    print(f"\n{passed}/{len(results)} cases refused as required")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
