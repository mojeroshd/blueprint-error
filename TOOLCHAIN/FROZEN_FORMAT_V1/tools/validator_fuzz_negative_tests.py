#!/usr/bin/env python3
"""Negative tests from the red-team fuzzer's bundle (v2.6,
G1-G6). Fixtures: tools/fuzz_fixtures/<name>.{shotlist,pool,
cues}.json — the fuzzer's own focused repros (single real E8
shots, one mutation each), copied verbatim from the verified
bundle (runtime/red-team/verify4-20261124).

  G1 the validator PASSed empty/missing required text that
     the manifest builder then rejected. Every case below
     must be named in the VALIDATOR as the builder names it:
     core cases FAIL (exit 1); advisory cases (six-gate rule:
     empty map label, empty chart title) are reported as
     VALIDATOR ADVISORY FAIL and do not block (exit 0).
     missing_quote must also fail in the BUILDER with the
     named violation, not a JS TypeError.
  G2 the EndCard hold check bound only the title; the
     subline (4.40 s needed, 2.80 s held) must FAIL here.
  G3 chart value/valueText mismatch (2.7 vs "$2.8M") must
     FAIL via the ported formatter binding.
  G4 a counting value whose text carries no number is
     reported advisory (six-gate rule), naming the defect,
     and does not block.
  G5 window_gates' word count is covered in
     window_gates_negative_tests.py; here the fuzzer's own
     fixture runs end to end (build + window gates) and
     text_hold must PASS.
  G6 malformed input (missing start; quote.text = 42) must
     produce structured violations — exit 1, no traceback.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "fuzz_fixtures"
VALIDATOR = HERE / "validate_shotlist.py"
BUILDER = HERE / "build_manifest.mjs"
WINDOW_GATES = HERE / "window_gates.py"


def run(cmd):
    return subprocess.run([str(c) for c in cmd],
                          capture_output=True, text=True)


def validate(name):
    # v2.11 (CE-2): the narration is derived from the
    # fixture's own cue texts, so the validator's narration
    # binding (F-31: no PASS without --narration) runs
    # without becoming the variable under test — the fuzz
    # variable stays the mutation each fixture carries.
    cues = FIX / f"{name}.cues.json"
    spans = json.loads(cues.read_text()).get("spans", [])
    lines = [s.get("text", "") for s in spans if s.get("text")]
    fd, narr = tempfile.mkstemp(prefix="narr-", suffix=".txt")
    with os.fdopen(fd, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    # Fixture claim ledger: claim-bound elements (the
    # width_baseline control's $100/$75) bind to real
    # rows; no ledger would read INCOMPLETE, never pass.
    fd, ledger = tempfile.mkstemp(prefix="claims-",
                                   suffix=".csv")
    with os.fdopen(fd, "w") as fh:
        fh.write("claim_id,claim,source,status\n"
                 "C1,\"Face value was $100\",fixture,verified\n"
                 "C2,\"Paid in specie $75\",fixture,verified\n")
    # Round 3 #17: S6 core evidence — a backing with
    # no measured text_block is INCOMPLETE and blocks.
    # Supply measured-empty backing evidence in a temp
    # pool copy (like the narration/ledger above) so
    # the fuzz mutation stays the variable under test.
    pool = json.loads(
        (FIX / f"{name}.pool.json").read_text())
    for entry in (pool.get("assets") or {}).values():
        if isinstance(entry, dict) \
                and "text_block" not in entry:
            entry["source_sha256"] = "a" * 64
            entry["text_block"] = {"tool": "measure_text_block/2.11",
                                   "source_sha256": "a" * 64,
                                   "line_boxes": []}
    fd, pool_path = tempfile.mkstemp(
        prefix="pool-", suffix=".json")
    with os.fdopen(fd, "w") as fh:
        json.dump(pool, fh)
    # Era skips removed 2026-12-25: every quality check binds
    # from E2, so a sealed-E8 fixture would now meet the E2+
    # director/provenance/banned/alignment gates and the fuzz
    # mutation would stop being the variable under test. The
    # fixture is rebased to the sealed E1 floor (episode field
    # and shot ids) in a temp copy; the mutation is unchanged.
    sl_text = (FIX / f"{name}.shotlist.json").read_text()
    sl_text = sl_text.replace('"E8_', '"E1_').replace(
        '"e8-panic-1792"', '"e1-panic-1792"')
    fd, sl_path = tempfile.mkstemp(prefix="sl-", suffix=".json")
    with os.fdopen(fd, "w") as fh:
        fh.write(sl_text)
    return run([sys.executable, VALIDATOR,
                "--shotlist", sl_path,
                "--pool", pool_path,
                "--cues", cues,
                "--claims", ledger,
                "--narration", narr])


def main() -> int:
    fails = 0

    def expect(name, cond, detail=""):
        nonlocal fails
        print(("PASS " if cond else "FAIL ") + name
              + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            fails += 1

    # ---- G1: required-text presence -------------------------
    # (needle, advisory): advisory cases report under the
    # six-gate rule and exit 0; core cases block at exit 1.
    g1 = {
        "empty_quote": ("quote missing text", False),
        "missing_quote": ("quote missing text", False),
        "empty_attribution": ("attribution missing text", False),
        "empty_map_label": ("label missing text", True),
        "empty_endcard_title": ("endcard missing text", False),
        "empty_chart_title": ("chart-title missing text", True),
    }
    for fixture, (needle, advisory) in g1.items():
        r = validate(fixture)
        if advisory:
            expect(f"G1 {fixture}: validator reports advisory "
                   f"naming {needle!r}, exit 0",
                   r.returncode == 0
                   and "VALIDATOR ADVISORY FAIL" in r.stdout
                   and needle in r.stdout
                   and "Traceback" not in r.stderr,
                   (r.stdout + r.stderr)[-300:])
        else:
            expect(f"G1 {fixture}: validator FAILs naming "
                   f"{needle!r}",
                   r.returncode == 1 and needle in r.stdout
                   and "VALIDATOR ADVISORY FAIL" not in r.stdout
                   and "Traceback" not in r.stderr,
                   (r.stdout + r.stderr)[-300:])

    # missing_quote in the builder: named violation, no crash
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "man.json"
        r = run(["node", BUILDER,
                 FIX / "missing_quote.shotlist.json", out])
        expect("G1 missing_quote: builder FAILs with the named "
               "'quote missing text' violation (not a TypeError)",
               r.returncode != 0
               and "quote missing text" in (r.stdout + r.stderr)
               and "Cannot read properties" not in
               (r.stdout + r.stderr),
               (r.stdout + r.stderr)[-300:])

    # ---- G2: EndCard subline hold ---------------------------
    r = validate("endcard_subline")
    expect("G2 endcard_subline: validator FAILs the subline "
           "hold (needs 4.40 s, holds 2.80 s)",
           r.returncode == 1 and "endcard-subline" in r.stdout
           and "4.40" in r.stdout,
           (r.stdout + r.stderr)[-300:])

    # ---- G3: value <-> valueText binding --------------------
    r = validate("bar_value_mismatch")
    expect("G3 bar_value_mismatch: validator FAILs the "
           "formatter binding",
           r.returncode == 1
           and "does not render its value" in r.stdout,
           (r.stdout + r.stderr)[-300:])

    # ---- G4: numberless counting text -----------------------
    r = validate("bad_counter_text")
    expect("G4 bad_counter_text: validator reports advisory "
           "'carries no number', exit 0",
           r.returncode == 0
           and "VALIDATOR ADVISORY FAIL" in r.stdout
           and "carries no number" in r.stdout,
           (r.stdout + r.stderr)[-300:])

    # ---- G6: structured failures, no tracebacks -------------
    r = validate("missing_start")
    expect("G6 missing_start: validator FAILs naming the "
           "timing field, no traceback",
           r.returncode == 1 and "timing field" in r.stdout
           and "Traceback" not in r.stderr
           and "Traceback" not in r.stdout,
           (r.stdout + r.stderr)[-300:])
    r = validate("wrong_title")
    expect("G6 wrong_title (quote.text = 42): validator FAILs "
           "with 'quote missing text', no traceback",
           r.returncode == 1 and "quote missing text" in r.stdout
           and "Traceback" not in r.stderr
           and "Traceback" not in r.stdout,
           (r.stdout + r.stderr)[-300:])

    # ---- G5: the fuzzer's word_count fixture end to end -----
    with tempfile.TemporaryDirectory() as td:
        man = Path(td) / "man.json"
        r = run(["node", BUILDER,
                 FIX / "word_count.shotlist.json", man])
        expect("G5 word_count: manifest builds",
               r.returncode == 0 and man.exists(),
               (r.stdout + r.stderr)[-300:])
        if man.exists():
            r = run([sys.executable, WINDOW_GATES,
                     "--shotlist", FIX / "word_count.shotlist.json",
                     "--manifest", man])
            gates = {}
            try:
                gates = json.loads(r.stdout[r.stdout.index("{"):])
            except (ValueError, TypeError):
                pass
            expect("G5 word_count: text_hold PASSes under the "
                   "documented word count",
                   ((gates.get("window_gates") or {})
                    .get("text_hold") or {}).get("status")
                   == "pass",
                   (r.stdout + r.stderr)[-300:])

    # ---- control: the unmutated shot -----------------------
    # E8_47 no longer PASSes the validator either: the
    # A7 dual-resolution envelope catches at validation
    # the same caption-fit retro-break G7 pins at the
    # builder. Expecting a PASS here contradicted G7;
    # the control now pins the named validator failure.
    r = validate("width_baseline")
    expect("control: width_baseline (unmutated E8_47) FAILs "
           "the validator naming dual-resolution (G7 class)",
           r.returncode == 1
           and "LABFIX-A7 dual-resolution" in r.stdout,
           (r.stdout + r.stderr)[-300:])

    # ---- G7: the E8_47 retro-break stays fail-closed --------
    # The unmutated sealed E8 shot cannot rebuild its manifest
    # under the corrected (v2.5+) metrics: E8_47's long credit
    # re-measures +31.6 px wider, the credit-avoidance caption
    # zone shrinks 276 -> 213 px, and the caption no longer
    # fits at the 24 px floor. Root cause is the metrics
    # correction itself (the zone formula and the fit check
    # are byte-identical at the v2.2 bump); the resolution is
    # to KEEP failing closed — no legacy tolerance. This pins
    # that verdict so it cannot be loosened silently.
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "man.json"
        r = run(["node", BUILDER,
                 FIX / "width_baseline.shotlist.json", out])
        expect("G7 width_baseline: builder still FAILs "
               "fail-closed on E8_47's caption fit (no legacy "
               "tolerance)",
               r.returncode != 0
               and ("does not fit" in (r.stdout + r.stderr)
                    or "credit leaves no room"
                    in (r.stdout + r.stderr)),
               (r.stdout + r.stderr)[-300:])

    print("VALIDATOR FUZZ TESTS: "
          + ("PASS" if fails == 0 else f"{fails} FAILURES"))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
