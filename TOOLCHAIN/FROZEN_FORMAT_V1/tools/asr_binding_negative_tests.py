#!/usr/bin/env python3
"""FROZEN FORMAT — negative tests for the v2.12 item-9
ASR-stream binding in still_preflight.py.

The binding layer runs before every other layer, so these
cases need only minimal fixture files: the verdicts are
decided by the stream/alignment/log bytes alone.

  GOOD master:     the consumed stream IS the sealed master
                   -> the binding layer passes (master mode)
  GOOD derivative: a corrected stream whose derivation log
                   names the sealed master with a PASS item-9
                   cross-check -> the binding layer passes
                   (derivative mode)
  BAD  no --alignment at all -> PREFLIGHT INCOMPLETE, exit 3,
                   no record (the layer cannot be skipped)
  BAD  swapped alignment (the alignment seals a DIFFERENT
                   master than the stream descends from)
                   -> FAIL at asr-binding, no record (the
                   spec's named negative control)
  BAD  derivative with NO derivation log -> FAIL
  BAD  derivative whose log names a different master -> FAIL
  BAD  derivative whose log carries no PASS cross-check
                   -> FAIL

Usage: python3 tools/asr_binding_negative_tests.py
Exit 0 when every expectation holds.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREFLIGHT = HERE / "still_preflight.py"

MASTER = [{"word": "the", "start": 0.0, "end": 0.2},
          {"word": "bankers", "start": 0.2, "end": 0.6}]
# A corrected derivative: same words, one onset repaired —
# different bytes, descended from the master.
DERIVATIVE = [{"word": "the", "start": 0.0, "end": 0.2},
              {"word": "bankers", "start": 0.21, "end": 0.6}]
OTHER = [{"word": "unrelated", "start": 0.0, "end": 0.5}]


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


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
        (td / "assets").mkdir()
        (td / "stills").mkdir()
        (td / "shotlist.json").write_text(json.dumps(
            {"shots": [{"shot_id": "T-END",
                        "template": "EndCard",
                        "start": 0.0, "end": 6.0,
                        "duration_s": 6.0,
                        "narration": {"cue_id": "C1"},
                        "props": {"card": {"title": "X",
                                           "subline": "Y",
                                           "reveal": [0.3, 0.9],
                                           "out": 5.8}}}]}))
        (td / "pool.json").write_text(json.dumps({}))
        (td / "cues.json").write_text(json.dumps(
            {"spans": [{"id": "C1", "span_start": 0.0,
                        "span_end": 6.0, "text": "the bankers"}]}))
        (td / "narration.txt").write_text("the bankers\n")

        master_p = td / "asr-words.json"
        master_p.write_bytes(json.dumps(MASTER).encode())
        master_sha = sha(master_p.read_bytes())
        deriv_p = td / "asr-corrected.json"
        deriv_p.write_bytes(json.dumps(DERIVATIVE).encode())
        other_sha = sha(json.dumps(OTHER).encode())

        def alignment(name, stream_sha):
            p = td / name
            p.write_text(json.dumps(
                {"schema": "narration-alignment.fixture",
                 "asr_sha256": stream_sha}))
            return p

        def log(name, raw_sha, sealed_sha, cross="PASS"):
            p = td / name
            p.write_text(json.dumps(
                {"raw_asr_sha256": raw_sha,
                 "sealed_alignment_asr_sha256": sealed_sha,
                 "item9_crosscheck": cross}))
            return p

        def invoke(stream, align=None, asr_log=None, tag="x"):
            cmd = [sys.executable, PREFLIGHT,
                   "--shotlist", td / "shotlist.json",
                   "--pool", td / "pool.json",
                   "--cues", td / "cues.json",
                   "--assets-dir", td / "assets",
                   "--stills-dir", td / "stills",
                   "--asr-words", stream,
                   "--narration", td / "narration.txt",
                   "--source", "replay",
                   "--out", td / f"record-{tag}.json"]
            if align is not None:
                cmd += ["--alignment", align]
            if asr_log is not None:
                cmd += ["--asr-log", asr_log]
            return run(cmd), td / f"record-{tag}.json"

        good_align = alignment("alignment.json", master_sha)

        # GOOD master: the binding layer passes; later layers
        # are out of scope for this minimal fixture, so the
        # expectation is the binding verdict itself.
        r, _ = invoke(master_p, good_align, tag="master")
        expect("GOOD master stream passes the binding layer",
               "asr-binding PASS (master" in r.stdout
               and "FAIL at asr-binding" not in r.stdout,
               r.stdout[-300:] + r.stderr[-300:])

        # GOOD derivative with its derivation log.
        good_log = log("asr-corrected-log.json",
                       master_sha, master_sha)
        r, _ = invoke(deriv_p, good_align, tag="deriv")
        expect("GOOD corrected derivative passes the binding "
               "layer through its derivation log",
               "asr-binding PASS (derivative" in r.stdout
               and "FAIL at asr-binding" not in r.stdout,
               r.stdout[-300:] + r.stderr[-300:])

        # BAD: no --alignment -> INCOMPLETE, exit 3, no record.
        r, rec = invoke(master_p, None, tag="noalign")
        expect("BAD missing --alignment is PREFLIGHT "
               "INCOMPLETE (exit 3), no record",
               r.returncode == 3
               and "PREFLIGHT INCOMPLETE" in r.stdout
               and "item 9" in r.stdout
               and not rec.exists(),
               f"rc={r.returncode} " + r.stdout[-300:])

        # BAD: swapped alignment — the spec's negative control.
        swapped = alignment("alignment-swapped.json", other_sha)
        r, rec = invoke(deriv_p, swapped, tag="swapped")
        expect("BAD swapped alignment FAILs at asr-binding, "
               "no record",
               r.returncode == 1
               and "FAIL at asr-binding" in r.stdout
               and not rec.exists(),
               f"rc={r.returncode} " + r.stdout[-300:])

        # BAD: derivative with no derivation log anywhere.
        bare = td / "bare"
        bare.mkdir()
        bare_deriv = bare / "asr-corrected.json"
        bare_deriv.write_bytes(deriv_p.read_bytes())
        r, rec = invoke(bare_deriv, good_align, tag="nolog")
        expect("BAD derivative without a derivation log "
               "FAILs at asr-binding, no record",
               r.returncode == 1
               and "FAIL at asr-binding" in r.stdout
               and not rec.exists(),
               f"rc={r.returncode} " + r.stdout[-300:])

        # BAD: log names a different master.
        wrong_log = log("wrong-log.json", other_sha, other_sha)
        r, rec = invoke(deriv_p, good_align, wrong_log,
                        tag="wronglog")
        expect("BAD derivation log naming a different master "
               "FAILs at asr-binding, no record",
               r.returncode == 1
               and "FAIL at asr-binding" in r.stdout
               and not rec.exists(),
               f"rc={r.returncode} " + r.stdout[-300:])

        # BAD: log's item-9 cross-check is not PASS.
        nocross_log = log("nocross-log.json", master_sha,
                          master_sha, cross="FAIL")
        r, rec = invoke(deriv_p, good_align, nocross_log,
                        tag="nocross")
        expect("BAD derivation log without a PASS item-9 "
               "cross-check FAILs at asr-binding, no record",
               r.returncode == 1
               and "FAIL at asr-binding" in r.stdout
               and not rec.exists(),
               f"rc={r.returncode} " + r.stdout[-300:])

    print()
    if fails:
        print(f"ASR-BINDING NEGATIVE TESTS: FAIL ({len(fails)})")
        for f in fails:
            print(" -", f)
        return 1
    print("ASR-BINDING NEGATIVE TESTS: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
