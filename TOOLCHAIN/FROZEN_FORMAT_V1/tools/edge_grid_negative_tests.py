#!/usr/bin/env python3
"""FROZEN FORMAT — negative tests for the generated edge grid
(stability build, 2026-11-24; shora #4 item 2).

  COVERAGE  the generator emits at least one case for every
            template in src/contracts.json
  RED       a case mutated OUT of its envelope (asset aspect
            beyond the contract range) is rejected by the
            validator
  RED       a case mutated out of its envelope (focal removed
            from a photo-subject template) is reported by the
            validator as an advisory FAIL naming the focal
            (six-gate rule: it does not block, exit 0) — the
            red half of the grid's red->green rule (the green
            half is tools/run_edge_grid.py passing)

Usage: python3 tools/edge_grid_negative_tests.py
Exit 0 when every expectation holds.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
GENERATOR = HERE / "edge_grid.mjs"
RUNNER = HERE / "run_edge_grid.py"


def run(cmd):
    return subprocess.run([str(c) for c in cmd],
                          capture_output=True, text=True)


def main() -> int:
    fails = []

    def expect(name, cond, detail=""):
        print(f"{'PASS' if cond else 'FAIL'}: {name}"
              + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            fails.append(f"{name}: {detail}")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        r = run(["python3", RUNNER, "--out", td / "grid"])
        expect("the grid itself passes tier 1 (green)",
               r.returncode == 0, (r.stdout + r.stderr)[-500:])
        grid = json.loads((td / "grid" / "grid.json").read_text())
        contracts = json.loads(
            (ROOT / "src" / "contracts.json").read_text())
        covered = {c["template"] for c in grid["cases"]}
        expect("the generator covers every contract template",
               covered == set(contracts["templates"]),
               f"missing: {set(contracts['templates']) - covered}")

        cases_dir = td / "grid" / "cases"
        # RED 1: aspect out of envelope — widen the PhotoFull
        # base case's pool record to a 1:20 image.
        d = cases_dir / "EG-PhotoFull-base"
        pool = json.loads((d / "pool.json").read_text())
        key = next(iter(pool["assets"]))
        pool["assets"][key]["width"] = 100
        pool["assets"][key]["height"] = 2000
        bad_pool = td / "bad-pool.json"
        bad_pool.write_text(json.dumps(pool))
        r = run([sys.executable, HERE / "validate_shotlist.py",
                 "--shotlist", d / "shotlist.json",
                 "--pool", bad_pool, "--cues", d / "cues.json",
                 "--narration", d / "narration.txt",
                 "--assets-dir", td / "grid" / "assets"])
        expect("RED: an out-of-envelope aspect is rejected",
               r.returncode != 0 and "aspect" in (r.stdout + r.stderr),
               (r.stdout + r.stderr)[-300:])

        # RED 2: focal removed from a photo-subject case.
        # Advisory under the six-gate rule: reported naming
        # the focal, exit 0, never a silent pass.
        d = cases_dir / "EG-PhotoFull-portrait-focal"
        shotlist = json.loads((d / "shotlist.json").read_text())
        shotlist["shots"][0]["props"].pop("focal", None)
        bad = td / "bad-shotlist.json"
        bad.write_text(json.dumps(shotlist))
        r = run([sys.executable, HERE / "validate_shotlist.py",
                 "--shotlist", bad,
                 "--pool", d / "pool.json", "--cues", d / "cues.json",
                 "--narration", d / "narration.txt",
                 "--assets-dir", td / "grid" / "assets"])
        expect("RED: a removed focal is reported advisory",
               r.returncode == 0
               and "VALIDATOR ADVISORY FAIL" in (r.stdout + r.stderr)
               and "focal" in (r.stdout + r.stderr),
               (r.stdout + r.stderr)[-300:])

    print()
    if fails:
        print(f"EDGE GRID NEGATIVE TESTS: FAIL ({len(fails)})")
        for f in fails:
            print(" -", f)
        return 1
    print("EDGE GRID NEGATIVE TESTS: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
