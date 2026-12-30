"""HeroObject cross_section across the episode (owner order
2026-12-30, Hero Object PR #2), proven against the real validator
and layout path.

The 2.5D structural cross-section is one recurring hero object:
each appearance declares chart.section_id + chart.stage; the
stages reached earlier are carried (carried: true, no at) and
stand complete from the first frame; each appearance adds at
least one new stage on its own beat.

1. Admission: a three-appearance section (load+stress -> +crack
   -> +failure) passes the validator, and every appearance builds
   a manifest whose carried stages are complete at frame 0 while
   the new stage animates in on its beat.
2. Negative controls at the validator (cross-shot) layer: a
   skipped stage number, a dropped or changed carried stage, a
   carried stage no earlier appearance reached, a regression
   (load replayed after stress), anything after failure, a changed
   member/crack position, ids declared alone.
3. Negative controls at both layers (per shot): every stage
   carried, a carried stage with a beat, a carried stage after a
   new one, carried without section_id.
4. Pacing: carried stages are not events; new stages are.
5. Wiring: _main_inner runs the check; CI runs this suite.

Run: python3 TOOLCHAIN/FROZEN_FORMAT_V1/tools/hero_section_stages_tests.py
"""
import copy
import inspect
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "src"
REPO = HERE.parent.parent.parent
sys.path.insert(0, str(HERE))
import validate_shotlist as vs  # noqa: E402

FAILS = []
RAN = [0]
EPISODE = "e1-hero-fixture"   # legacy era: template rules only
DUR = 9.0


def expect(name, cond, detail=""):
    RAN[0] += 1
    print(("PASS " if cond else "FAIL ") + name +
          (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILS.append(name)


def chart(stage, stages):
    return {"kind": "cross_section", "reveal": [0.5, 6.5], "out": DUR,
            "member": {"label": "BOX GIRDER 10-11", "profile": "box"},
            "crack_at": 0.6, "section_id": "girder", "stage": stage,
            "stages": stages}


def props(stage, stages):
    return {"source": "Royal Commission report, 1971",
            "title": {"text": "WHY THE BOX GIRDER FAILED",
                      "reveal": [0.3, 0.9], "out": DUR},
            "chart": chart(stage, stages)}


LOAD = {"phase": "load", "label": "KENTLEDGE", "value": 112,
        "valueText": "112", "claim": "C02"}
STRESS = {"phase": "stress", "label": "BUCKLED PLATE"}
CRACK = {"phase": "crack", "label": "BOLTS OUT"}
FAIL = {"phase": "failure", "label": "COLLAPSE"}


def new(st, at):
    return dict(st, at=at)


def carried(st):
    return dict(st, carried=True)


A1 = props(1, [new(LOAD, 1.0), new(STRESS, 3.0)])
A2 = props(2, [carried(LOAD), carried(STRESS), new(CRACK, 2.0)])
A3 = props(3, [carried(LOAD), carried(STRESS), carried(CRACK),
               new(FAIL, 2.0)])

CLAIMS = ("claim_id,claim,source,status\n"
          "C02,\"The kentledge on the plate weighed 112 tonnes\","
          "fixture,verified\n")


def shots_of(*appearances):
    out = []
    for i, p in enumerate(appearances):
        out.append({"shot_id": f"T-Hero{i + 1}", "template": "HeroObject",
                    "start": i * DUR, "end": (i + 1) * DUR,
                    "duration_s": DUR,
                    "narration": {"cue_id": f"C{i + 1:02d}"},
                    "props": copy.deepcopy(p)})
    return out


def node_eval(code):
    r = subprocess.run(["node", "--input-type=module", "-e", code],
                       capture_output=True, text=True, cwd=str(SRC))
    return r.returncode, r.stdout, r.stderr


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "pool.json").write_text(json.dumps({"assets": {}}))
        (td / "narr.txt").write_text("fixture\n")
        (td / "claim-ledger.csv").write_text(CLAIMS)

        def run_validator(*appearances):
            shots = shots_of(*appearances)
            cues = {"spans": [{"id": s["narration"]["cue_id"],
                               "span_start": s["start"],
                               "span_end": s["end"]} for s in shots]}
            (td / "cues.json").write_text(json.dumps(cues))
            p = td / "shotlist.json"
            p.write_text(json.dumps({"fps": 30, "episode": EPISODE,
                                     "shots": shots}))
            r = subprocess.run(
                [sys.executable, str(HERE / "validate_shotlist.py"),
                 "--shotlist", str(p), "--pool", str(td / "pool.json"),
                 "--cues", str(td / "cues.json"),
                 "--narration", str(td / "narr.txt"),
                 "--claims", str(td / "claim-ledger.csv")],
                capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        def run_manifest(p):
            shot = shots_of(p)[0]
            f = td / "one.json"
            f.write_text(json.dumps({"fps": 30, "episode": EPISODE,
                                     "shots": [shot]}))
            r = subprocess.run(
                ["node", str(HERE / "build_manifest.mjs"), str(f),
                 str(td / "manifest.json")],
                capture_output=True, text=True)
            man = None
            if r.returncode == 0:
                man = json.loads((td / "manifest.json").read_text())
            return r.returncode, r.stdout + r.stderr, man

        def cross(name, appearances, fragment):
            rc, out = run_validator(*appearances)
            expect(f"validator refuses: {name}",
                   rc != 0 and fragment in out,
                   f"exit {rc}:\n{out[-900:]}")

        # ---- 1. admission ----
        rc, out = run_validator(A1, A2, A3)
        expect("three cumulative appearances pass the validator",
               rc == 0, f"exit {rc}:\n{out[-1500:]}")
        geoms = []
        for i, p in enumerate((A1, A2, A3)):
            rc, out, man = run_manifest(p)
            expect(f"appearance {i + 1} builds a manifest", rc == 0,
                   out[-800:])
            if man:
                ch = [e for e in man["shots"][0]["elements"]
                      if e["kind"] == "chart"]
                geoms.append(ch[0]["geometry"] if ch else {})
        if len(geoms) == 3:
            g2 = geoms[1]
            expect("geometry names the section and its stage",
                   g2.get("sectionId") == "girder" and g2.get("stage") == 2)
            expect("carried stages are flagged zero-ramp beats",
                   [b.get("carried") is True for b in g2["beats"]]
                   == [True, True, False])
            rc, so, se = node_eval(
                "import { heroStateAt } from './hero-object.mjs';"
                f"const g = {json.dumps(g2)};"
                "console.log(JSON.stringify([heroStateAt(g, 0), "
                "heroStateAt(g, 1.9), heroStateAt(g, 6.5)]));")
            st = json.loads(so) if rc == 0 else []
            expect("frame 0: carried load + stress stand complete, the "
                   "crack has not started",
                   st and st[0]["phase"]["load"] == 1
                   and st[0]["phase"]["stress"] == 1
                   and st[0]["phase"]["crack"] == 0, so + se)
            expect("the new crack animates in on its own beat",
                   st and st[1]["phase"]["crack"] == 0
                   and st[2]["phase"]["crack"] == 1, so + se)
            g3 = geoms[2]
            rc, so, se = node_eval(
                "import { heroStateAt } from './hero-object.mjs';"
                f"const g = {json.dumps(g3)};"
                "console.log(JSON.stringify(heroStateAt(g, 0)));")
            s0 = json.loads(so) if rc == 0 else {}
            expect("appearance 3 opens with the crack already at full "
                   "length (never shortens)",
                   s0 and s0["phase"]["crack"] == 1
                   and s0["phase"]["failure"] == 0, so + se)
        unstaged = props(1, [new(LOAD, 1.0), new(STRESS, 3.0)])
        del unstaged["chart"]["section_id"], unstaged["chart"]["stage"]
        rc, out = run_validator(unstaged)
        expect("an unstaged cross_section is unchanged (#27 shape)",
               rc == 0, out[-800:])

        # ---- 2. cross-shot negative controls ----
        skip = copy.deepcopy(A3)
        cross("stage number skipped (1, 3)", (A1, skip),
              "this one is stage 2")
        drop = copy.deepcopy(A2)
        drop["chart"]["stages"] = [carried(LOAD), new(CRACK, 2.0)]
        cross("earlier stage dropped", (A1, drop),
              "drops or changes the stress stage")
        chg = copy.deepcopy(A2)
        chg["chart"]["stages"][0]["label"] = "DEAD LOAD"
        cross("carried stage changed", (A1, chg),
              "drops or changes the load stage")
        ghost = copy.deepcopy(A2)
        ghost["chart"]["stages"] = [carried(LOAD), carried(STRESS),
                                    carried(CRACK), new(FAIL, 2.0)]
        cross("carried stage no earlier appearance reached", (A1, ghost),
              "but no earlier appearance reached it")
        regress = props(2, [new(LOAD, 1.0), new(CRACK, 3.0)])
        cross("load replayed after stress (regression)", (A1, regress),
              "plays load again")
        final = props(1, [new(LOAD, 1.0), new(FAIL, 3.0)])
        after = props(2, [carried(LOAD), carried(FAIL),
                          new(CRACK, 2.0)])
        cross("an appearance after failure", (final, after),
              "failure is terminal")
        mem = copy.deepcopy(A2)
        mem["chart"]["crack_at"] = 0.4
        cross("member / crack position changed", (A1, mem),
              "changes the member / crack position")
        alone = copy.deepcopy(A1)
        del alone["chart"]["stage"]
        cross("section_id without stage", (alone,),
              "are declared together")

        # ---- 3. per-shot controls, both layers ----
        def both(name, p, fragment):
            rc, out = run_validator(p)
            expect(f"validator refuses: {name}",
                   rc != 0 and fragment in out, f"exit {rc}:\n{out[-900:]}")
            rc, out, _m = run_manifest(p)
            expect(f"layout refuses: {name}",
                   rc != 0 and fragment in out, f"exit {rc}:\n{out[-600:]}")

        allc = props(2, [carried(LOAD), carried(STRESS)])
        both("every stage carried", allc, "every")
        beat = copy.deepcopy(A2)
        beat["chart"]["stages"][0]["at"] = 0.6
        both("carried stage with a beat", beat, "carries no at")
        order = props(2, [new(LOAD, 1.0), carried(STRESS)])
        both("carried stage after a new one", order,
             "carried stages come first")
        loose = copy.deepcopy(A2)
        del loose["chart"]["section_id"], loose["chart"]["stage"]
        both("carried without section_id", loose,
             "declares no section_id/stage")

    # ---- 4. pacing ----
    s2 = shots_of(A2)[0]
    expect("pacing: carried stages are not events, the new stage is",
           vs.in_shot_event_beats(s2) == [2.0],
           str(vs.in_shot_event_beats(s2)))

    # ---- 5. wiring ----
    expect("wiring: _main_inner runs check_hero_section_stages",
           "check_hero_section_stages(v, shots)"
           in inspect.getsource(vs._main_inner))
    ci = (REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    expect("wiring: CI runs this suite", "hero_section_stages_tests" in ci)

    print(f"\nhero_section_stages_tests: {RAN[0] - len(FAILS)}/{RAN[0]} "
          f"{'ALL PASS' if not FAILS else 'FAIL ' + str(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
