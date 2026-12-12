#!/usr/bin/env python3
"""v2.7 consolidated regression suite.

One command that re-verifies every v2.7 verdict:

 1. The harvest-5 word-sync fixture corpus, run through the
    current audit, pinned to the verdict table verified
    during the build (each fixture's count is exact).
 2. The harvest-6 publication SRT fixtures through
    validate_srt, pinned to their verified verdicts.
 3. Group A direct cases: A5 stamp sanity (a rotated stream
    fails), A1 assembly (the scramble is unrepresentable —
    assembly from a rotated ASR raises; aligned ASR returns
    the locked order), A4 proofing (the one recorded British
    spelling is flagged; clean text passes; a doubled word
    fails).
 4. The owning suites, run as subprocesses: the frozen-format
    negative battery's v2.7-touched suites, the publication
    tests and
    the episode-state suite. Their exit codes are verdicts
    here, so a regression anywhere turns this suite red.

Run: python3 tools/v27_negative_tests.py  (exit 0 = green)
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(KIT / "TOOLCHAIN" / "SYSTEM" / "scripts"
                       / "python"))

import word_sync_audit as wsa  # noqa: E402
import narration_assembly as na  # noqa: E402
import proof_narration as pn  # noqa: E402

sys.path.insert(0, str(KIT / "scripts"))
import publication_step as pub  # noqa: E402

RESULTS = []


def case(name, cond, detail=""):
    RESULTS.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name
          + ((" — " + str(detail)[:140]) if detail and not cond
             else ""))


# --- 1. harvest-5 word-sync verdict table -------------------
H5 = {  # fixture dir -> exact violation count (verified at
        # build time against the harvest-5 report's verdicts)
    "F10a": 0, "F10a-alt": 0, "F10b": 0, "F11a": 0, "F11b": 0,
    "F12a": 0, "F12b": 1, "F12ctl": 1, "F13": 0, "F14a": 0,
    "F14b": 0, "F15": 1, "F15ctl": 1, "F16a": 0, "F16b": 0,
    "F4": 0, "F5": 1, "F6a": 0, "F6b": 0, "F7a": 0, "F7b": 0,
    "F8": 1, "F8b": 1, "F9": 0, "Wbase": 0,
}
base = HERE / "redteam_fixtures" / "harvest5"
for name, want in sorted(H5.items()):
    d = base / name
    asr = json.loads((d / "a.json").read_text())
    sl = json.loads((d / "s.json").read_text())
    atoms = asr if isinstance(asr, list) else asr.get("words", [])
    # v2.9 (item 18; harvest-7 audit-5 D-5): production
    # tolerances — v2.7 ran this table at 0.35/0.6, so the
    # suite certified verdicts the production gate (0.05/0.20,
    # limits.json) would not produce.
    violations, _stats = wsa.audit(sl, atoms, 0.05, 0.20)
    case("harvest5 word-sync " + name, len(violations) == want,
         f"got {len(violations)}, want {want}")

# --- 2. harvest-6 SRT fixture verdicts ----------------------
SRT = HERE / "redteam_fixtures" / "harvest6" / "srt"


def _word_times_from_srt(path, narration):
    """(start_ms, end_ms) per narration word, spread evenly
    over the matching cue spans of a synced SRT — the timing
    record the C-F3 check compares candidate SRTs against."""
    import re as _re
    text = path.read_bytes().decode("utf-8-sig")
    times = []
    words = narration.split()
    wi = 0
    for block in _re.split(r"\n\s*\n", text.strip()):
        lines = block.split("\n")
        m = _re.match(r"(\d+):(\d+):(\d+),(\d+) --> "
                      r"(\d+):(\d+):(\d+),(\d+)", lines[1])
        to_ms = lambda h, mnt, s, ms: ((h * 60 + mnt) * 60 + s) * 1000 + ms
        start = to_ms(*(int(x) for x in m.groups()[:4]))
        end = to_ms(*(int(x) for x in m.groups()[4:]))
        cue_words = " ".join(lines[2:]).split()
        step = (end - start) / max(1, len(cue_words))
        for k in range(len(cue_words)):
            times.append((round(start + k * step),
                          round(start + (k + 1) * step)))
            wi += 1
    assert wi == len(words), (path, wi, len(words))
    return times


SRT_CASES = {  # srt -> (narration, timing source srt, passes?)
    "f3_synced.srt": ("f3_narration.txt", "f3_synced.srt", True),
    "f3_shifted8s.srt": ("f3_narration.txt", "f3_synced.srt",
                         False),
    "rt_shift.srt": ("rt_narration.txt", "rt_base.srt", False),
    "rt_rebalance.srt": ("rt_narration.txt", "rt_base.srt",
                         False),
    "rt_bom.srt": ("rt_narration.txt", "rt_base.srt", True),
    "rt_base.srt": ("rt_narration.txt", "rt_base.srt", True),
    "b867.srt": ("rt_narration.txt", None, False),
    "b868.srt": ("rt_narration.txt", None, True),
}
for name, (narr_name, timing_name, passes) in sorted(
        SRT_CASES.items()):
    data = (SRT / name).read_bytes()
    narr = (SRT / narr_name).read_text(encoding="utf-8")
    wt = (_word_times_from_srt(SRT / timing_name, narr)
          if timing_name else None)
    try:
        pub.validate_srt(data, narr, [], word_times=wt)
        got = True
    except ValueError:
        got = False
    case("harvest6 srt " + name, got == passes,
         f"validate_srt passed={got}, want {passes}")

# --- 3. Group A direct cases --------------------------------
rotated = [{"word": "the", "start": 0.0, "end": 0.2},
           {"word": "bank", "start": 0.5, "end": 0.7},
           {"word": "gold", "start": 0.3, "end": 0.45}]
errs = wsa.check_asr_stamps(rotated)
case("A5 rotated ASR stream fails stamp sanity", len(errs) > 0)
clean = [{"word": "the", "start": 0.0, "end": 0.2},
         {"word": "bank", "start": 0.3, "end": 0.5}]
case("A5 clean stream passes stamp sanity",
     wsa.check_asr_stamps(clean) == [])

locked = "The bank held the gold"
aligned = [{"word": w, "start": 0.3 * i, "end": 0.3 * i + 0.2}
           for i, w in enumerate(
               ["The", "bank", "held", "the", "gold"])]
words = na.assemble_words(locked, 0.0, 2.0, aligned)
case("A1 aligned assembly returns the locked order",
     [w["text"] for w in words] == locked.split())
scrambled = [{"word": "held", "start": 0.0, "end": 0.2},
             {"word": "The", "start": 0.3, "end": 0.5},
             {"word": "bank", "start": 0.6, "end": 0.8},
             {"word": "the", "start": 0.9, "end": 1.1},
             {"word": "gold", "start": 1.2, "end": 1.4}]
try:
    na.assemble_words(locked, 0.0, 2.0, scrambled)
    raised = False
except Exception:
    raised = True
case("A1 scrambled ASR cannot assemble the locked text", raised)

v, _notes = pn.proof("The defences held through the winter.",
                     set())
case("A4 British spelling flagged",
     any("defences" in x for x in v), v)
v2, _ = pn.proof("The defenses held through the winter.", set())
case("A4 clean narration passes", v2 == [], v2)
v3, _ = pn.proof("The the bank held.", set())
case("A4 doubled word flagged", len(v3) > 0, v3)

# --- 4. owning suites ---------------------------------------
SUITES = [
    ("frozen battery: negative_tests",
     [sys.executable, "negative_tests.py"], HERE),
    ("frozen battery: word_sync",
     [sys.executable, "word_sync_negative_tests.py"], HERE),
    ("frozen battery: window_gates",
     [sys.executable, "window_gates_negative_tests.py"], HERE),
    ("frozen battery: preflight",
     [sys.executable, "preflight_negative_tests.py"], HERE),
    ("frozen battery: edge_grid",
     [sys.executable, "edge_grid_negative_tests.py"], HERE),
    ("frozen battery: contracts",
     [sys.executable, "contracts_negative_tests.py"], HERE),
    ("publication tests",
     [sys.executable, "scripts/test_publication_step.py"], KIT),
    ("episode-state suite",
     [sys.executable, "scripts/test_episode_state.py"], KIT),
]
for name, cmd, cwd in SUITES:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True,
                       text=True, timeout=1200)
    case("suite: " + name, r.returncode == 0,
         (r.stdout + r.stderr)[-300:])

failed = [n for n, ok in RESULTS if not ok]
print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} "
      "v2.7 consolidated cases pass")
sys.exit(1 if failed else 0)
