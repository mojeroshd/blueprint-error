"""HeroObject (owner order 2026-12-30): the reusable hero-object
template, proven against the real validator + layout path.

1. Both kinds are admitted: a well-formed cross_section (2.5D
   member, load -> stress -> crack -> failure) and a well-formed
   Living Ledger (accounts + claim-bound money-flow entries) pass
   the validator AND build a manifest whose chart element carries
   the hero geometry, registered and clear.
2. The progression is pure and deterministic: heroStateAt plays
   each beat on its own declared second (0 before, ramping, 1
   after), phases in canonical order; a skipped crack rides the
   failure beat; a ledger flow pulse runs from the paying account
   to the receiving one.
3. Negative controls fail with their named reasons at BOTH layers
   (validator mirror and layout): a phase out of canonical order,
   a beat outside the reveal, an entry from an account to itself,
   an unbound figure (value without claim), a running-balance key
   (strict grammar), an unknown kind, and a too-short final hold.

Run: python3 TOOLCHAIN/FROZEN_FORMAT_V1/tools/hero_object_tests.py
"""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "src"
FAILS = []
# The fixture shotlist's declared episode: a legacy-era episode
# (the repo's chart-admission precedent), so the one-shot fixture
# is judged on the template's own rules, not on episode-wide
# floors (diversity, EndCard, opening pacing).
EPISODE = "e1-hero-fixture"


def expect(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name +
          (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILS.append(name)


CS = {"source": "Royal Commission report, 1971",
      "title": {"text": "WHY THE BOX GIRDER FAILED",
                "reveal": [0.3, 0.9], "out": 9},
      "chart": {"kind": "cross_section", "reveal": [0.5, 6.5], "out": 9,
                "member": {"label": "BOX GIRDER 10-11", "profile": "box"},
                "crack_at": 0.6,
                "stages": [
                    {"phase": "load", "at": 0.8, "label": "KENTLEDGE"},
                    {"phase": "stress", "at": 2.2, "label": "BUCKLED PLATE",
                     "value": 112, "valueText": "112", "claim": "C02"},
                    {"phase": "crack", "at": 3.8, "label": "BOLTS OUT"},
                    {"phase": "failure", "at": 5.4, "label": "COLLAPSE"}]}}
LD = {"source": "SEC complaint, 2008",
      "title": {"text": "WHERE THE MONEY WENT",
                "reveal": [0.3, 0.9], "out": 9},
      "chart": {"kind": "ledger", "reveal": [0.5, 6.5], "out": 9,
                "accounts": [{"label": "INVESTORS"}, {"label": "THE FUND"},
                             {"label": "OLD CLIENTS"}],
                "entries": [
                    {"at": 0.8, "from": 0, "to": 1, "label": "NEW DEPOSITS",
                     "value": 5, "valueText": "$5B", "claim": "C10"},
                    {"at": 2.6, "from": 1, "to": 2, "label": "PAID AS RETURNS",
                     "value": 3, "valueText": "$3B", "claim": "C11"}]}}

CLAIMS = ("claim_id,claim,source,status\n"
          "C02,\"The kentledge on the plate weighed 112 tonnes\",fixture,verified\n"
          "C10,\"Investors deposited $5B\",fixture,verified\n"
          "C11,\"The fund paid $3B as returns\",fixture,verified\n")


def shot(props, dur=9.0):
    return {"shot_id": "T-HeroObject", "template": "HeroObject",
            "start": 0.0, "end": dur, "duration_s": dur,
            "narration": {"cue_id": "C01"}, "props": props}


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

        def run_validator(props, dur=9.0):
            cues = {"spans": [{"id": "C01", "span_start": 0.0,
                               "span_end": dur}]}
            (td / "cues.json").write_text(json.dumps(cues))
            p = td / "shotlist.json"
            p.write_text(json.dumps({"fps": 30, "episode": EPISODE, "shots": [shot(props, dur)]}))
            r = subprocess.run(
                [sys.executable, str(HERE / "validate_shotlist.py"),
                 "--shotlist", str(p), "--pool", str(td / "pool.json"),
                 "--cues", str(td / "cues.json"),
                 "--narration", str(td / "narr.txt"),
                 "--claims", str(td / "claim-ledger.csv")],
                capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        def run_manifest(props, dur=9.0):
            p = td / "shotlist.json"
            p.write_text(json.dumps({"fps": 30, "episode": EPISODE, "shots": [shot(props, dur)]}))
            r = subprocess.run(
                ["node", str(HERE / "build_manifest.mjs"),
                 str(p), str(td / "manifest.json")],
                capture_output=True, text=True)
            man = None
            if r.returncode == 0:
                man = json.loads((td / "manifest.json").read_text())
            return r.returncode, r.stdout + r.stderr, man

        # ---- 1. admission ----
        for name, props in (("cross_section", CS), ("ledger", LD)):
            rc, out = run_validator(props)
            expect(f"{name}: well-formed shot passes the validator",
                   rc == 0, f"exit {rc}:\n{out[-1500:]}")
            rc, out, man = run_manifest(props)
            expect(f"{name}: well-formed shot builds a manifest",
                   rc == 0, out[-800:])
            if man:
                s0 = man["shots"][0]
                ch = [e for e in s0["elements"] if e["kind"] == "chart"]
                g = ch[0]["geometry"] if ch else {}
                expect(f"{name}: chart element carries the hero geometry",
                       ch and ch[0].get("chartKind") == "HeroObject"
                       and g.get("kind") == name)
                expect(f"{name}: hero body registered once as hero-body",
                       sum(1 for r in s0["registration"]
                           if r.get("role") == "hero-body") == 1)
                beats = g.get("beats", [])
                expect(f"{name}: one beat per stage/entry at its declared second",
                       [b["at"] for b in beats]
                       == [x["at"] for x in props["chart"].get(
                           "stages", props["chart"].get("entries"))])
                if name == "cross_section":
                    expect("cross_section: profile, crack and supports drawn",
                           len(g["profile"]["outline"]) >= 4
                           and g["profile"]["hole"] is not None
                           and len(g["crack"]) >= 3
                           and len(g["supports"]) == 2
                           and len(g["arrows"]) == 5)
                    expect("cross_section: the failure swing envelope stays "
                           "above the stage row",
                           g["body"]["y"] + g["body"]["h"] < g["dots"][0]["cy"])
                else:
                    expect("ledger: one flow per entry, from paying to "
                           "receiving column",
                           len(g["flows"]) == 2
                           and g["flows"][0]["p0"][0] == g["cols"][0]["cx"])
                    texts = [l["text"] for l in g["labels"]]
                    expect("ledger: only declared figures on screen "
                           "(no running balance)",
                           [t for t in texts if any(c.isdigit() for c in t)]
                           == ["$5B", "$3B"], str(texts))

        # ---- 2. the pure progression ----
        rc, out, man = run_manifest(CS)
        g = [e for e in man["shots"][0]["elements"] if e["kind"] == "chart"][0]["geometry"]
        code = ("import { heroStateAt } from './hero-object.mjs';"
                f"const g = {json.dumps(g)};"
                "const r = [0.5, 0.8, 1.2, 2.2, 3.0, 5.4, 6.2, 8.9].map((t) => heroStateAt(g, t));"
                "console.log(JSON.stringify(r));")
        rc, so, se = node_eval(code)
        st = json.loads(so) if rc == 0 else []
        expect("progression: nothing before the first beat",
               st and st[0]["beats"] == [0, 0, 0, 0], se)
        expect("progression: load ramps from its own second",
               st and 0 < st[2]["phase"]["load"] < 1
               and st[2]["phase"]["stress"] == 0)
        expect("progression: phases complete in canonical order",
               st and st[4]["phase"]["load"] == 1
               and st[4]["phase"]["stress"] == 1
               and st[4]["phase"]["crack"] == 0
               and st[5]["phase"]["failure"] == 0)
        expect("progression: the final state holds everything at 1",
               st and st[7]["beats"] == [1, 1, 1, 1])
        no_crack = copy.deepcopy(CS)
        no_crack["chart"]["stages"] = [no_crack["chart"]["stages"][0],
                                       no_crack["chart"]["stages"][3]]
        rc, out, man2 = run_manifest(no_crack)
        g2 = [e for e in man2["shots"][0]["elements"] if e["kind"] == "chart"][0]["geometry"] if man2 else {}
        rc, so, se = node_eval(
            "import { heroStateAt } from './hero-object.mjs';"
            f"const g = {json.dumps(g2)};"
            "console.log(JSON.stringify(heroStateAt(g, 8.9).phase));")
        ph = json.loads(so) if rc == 0 else {}
        expect("progression: a skipped crack rides the failure beat",
               ph.get("crack") == 1 and ph.get("stress") == 0, so + se)
        rc, out, man3 = run_manifest(LD)
        g3 = [e for e in man3["shots"][0]["elements"] if e["kind"] == "chart"][0]["geometry"]
        rc, so, se = node_eval(
            "import { flowPoint } from './hero-object.mjs';"
            f"const f = {json.dumps(g3['flows'][0])};"
            "console.log(JSON.stringify([flowPoint(f, 0), flowPoint(f, 1)]));")
        fp = json.loads(so) if rc == 0 else []
        expect("ledger: the pulse runs from the paying account to the "
               "landing figure", fp and fp[0] == g3["flows"][0]["p0"]
               and fp[1] == g3["flows"][0]["p1"], so + se)

        # ---- 3. negative controls, both layers ----
        def neg(name, props, fragment, layout_fragment=None):
            rc, out = run_validator(props)
            expect(f"validator refuses: {name}",
                   rc != 0 and fragment in out, f"exit {rc}:\n{out[-900:]}")
            rc, out, _m = run_manifest(props)
            expect(f"layout refuses: {name}",
                   rc != 0 and (layout_fragment or fragment) in out,
                   f"exit {rc}:\n{out[-600:]}")

        p = copy.deepcopy(CS)
        p["chart"]["stages"][1]["phase"], p["chart"]["stages"][2]["phase"] = "crack", "stress"
        neg("phase out of canonical order", p,
            "breaks the canonical progression")
        p = copy.deepcopy(CS)
        p["chart"]["stages"][3]["at"] = 7.0
        neg("beat outside the reveal", p, "outside the chart reveal")
        p = copy.deepcopy(LD)
        p["chart"]["entries"][0]["to"] = 0
        neg("entry from an account to itself", p,
            "moves money from an account to itself")
        p = copy.deepcopy(LD)
        del p["chart"]["entries"][1]["claim"]
        neg("unbound figure (value without claim)", p,
            "must carry value + valueText + claim together")
        p = copy.deepcopy(LD)
        p["chart"]["balance"] = "$2B"
        neg("running-balance key (strict grammar)", p,
            "undeclared chart key 'balance'",
            'undeclared chart key "balance"')
        p = copy.deepcopy(CS)
        p["chart"]["kind"] = "gauge"
        neg("unknown kind", p, "chart.kind must be")
        p = copy.deepcopy(CS)
        p["chart"]["out"] = 7.2
        p["title"]["out"] = 7.2
        neg("final hold under 1.5 s", p, "final state holds")

    print(f"\nhero_object_tests: {'ALL PASS' if not FAILS else 'FAIL ' + str(FAILS)}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
