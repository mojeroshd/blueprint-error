#!/usr/bin/env python3
"""Collect-all preflight reporting (perf pass 2026-12-23).

On the preflight_negative_tests fixture, two INDEPENDENT layers are
made to fail (a planted word-sync violation and a planted
chart-plate-margin error). Proves:
  * default run: BOTH failures are reported in one run, later
    layers (face_overlap, zoom_framing, ...) still run, the exit
    code is the first failure's (1), no preflight record is
    written, and the run log names word_sync as failed_layer;
  * KB_PREFLIGHT_FAIL_FAST=1: the old stop-at-first behaviour
    (only word-sync reported, later layers not run, same exit 1,
    no record);
  * the unplanted fixture still passes and writes its record."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import preflight_negative_tests as pnt  # noqa: E402

LAUNCH = r'''
import sys
sys.path.insert(0, sys.argv[1])
import still_preflight as sp
if sys.argv[2] == "plant":
    _audit = sp.wsa.audit
    def audit(*a, **k):
        v, stats = _audit(*a, **k)
        return list(v) + ["T-PHOTO: PLANTED word-sync violation"], stats
    sp.wsa.audit = audit
    _cpm = sp.cpm.check_with_stats
    def cpm(*a, **k):
        e, n, o = _cpm(*a, **k)
        return list(e) + ["T-PHOTO: PLANTED chart label inside reserve"], n, o
    sp.cpm.check_with_stats = cpm
sys.argv = ["still_preflight.py"] + sys.argv[3:]
raise SystemExit(sp.main())
'''
FAILURES = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def main():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        assets, stills = pnt.make_episode(td)
        catalogue = td / "series-catalogue.json"
        catalogue.write_text(json.dumps(
            {"published": [],
             "queue": [{"topic": "The Ledger",
                        "card_title": "THE LEDGER"}]}))
        face_adj = td / "face-adjudications.json"
        face_adj.write_text(json.dumps(
            [{"shot_id": "T-PHOTO", "kind": "no_face",
              "by": "preflight_collect_all_tests fixture",
              "note": "fixture backing is a solid colour "
                      "field with no face",
              "expires": "2099-12-31"}]))

        def run(mode, out_name, env_extra=None):
            out = td / out_name / "preflight-record.json"
            out.parent.mkdir()
            args = ["--shotlist", td / "shotlist.json",
                    "--pool", td / "pool.json",
                    "--cues", td / "cues.json",
                    "--assets-dir", assets,
                    "--stills-dir", stills,
                    "--asr-words", td / "asr-words.json",
                    "--alignment",
                    td / "narration-alignment.json",
                    "--narration", td / "narration.txt",
                    "--series-catalogue", catalogue,
                    "--face-adjudications", face_adj,
                    "--source", "replay", "--out", out]
            env = {**os.environ, **(env_extra or {})}
            r = subprocess.run(
                [sys.executable, "-B", "-c", LAUNCH, str(HERE),
                 mode, *[str(x) for x in args]],
                capture_output=True, text=True, env=env)
            log = out.parent / "preflight-runs.jsonl"
            rec = (json.loads(log.read_text().splitlines()[-1])
                   if log.is_file() else {})
            return r, out, rec

        r, out, rec = run("clean", "clean")
        check("unplanted fixture still passes and writes its "
              "record", r.returncode == 0 and out.exists(),
              r.stdout[-600:] + r.stderr[-600:])

        r, out, rec = run("plant", "collect")
        txt = r.stdout
        check("collect-all: exit code is the first failure's (1)",
              r.returncode == 1, str(r.returncode))
        check("collect-all: no preflight record written",
              not out.exists())
        check("collect-all: word-sync failure reported",
              "PREFLIGHT FAIL at word-sync" in txt
              and "PLANTED word-sync" in txt)
        check("collect-all: chart-plate-margin failure ALSO "
              "reported in the same run",
              "PREFLIGHT FAIL at chart-plate-margin" in txt
              and "PLANTED chart label" in txt, txt[-1500:])
        check("collect-all: one combined summary names both "
              "layers",
              "PREFLIGHT SUMMARY (collect-all): 2 layer(s)" in txt
              and "  - word_sync: FAIL" in txt
              and "  - chart_plate_margin: FAIL" in txt,
              txt[-800:])
        check("collect-all: later independent layers still ran",
              all(k in (rec.get("checks") or {}) for k in
                  ("face_overlap", "zoom_framing", "endcard",
                   "audio_denylist")),
              str(rec.get("not_run")))
        check("collect-all: run log FAIL, failed_layer word_sync",
              rec.get("exit_status") == "FAIL"
              and rec.get("failed_layer") == "word_sync"
              and rec["checks"]["word_sync"]["verdict"] == "FAIL"
              and rec["checks"]["chart_plate_margin"]["verdict"]
              == "FAIL", json.dumps(rec.get("checks"))[:600])

        r, out, rec = run("plant", "failfast",
                          {"KB_PREFLIGHT_FAIL_FAST": "1"})
        check("fail-fast mode: same exit 1, no record, stops at "
              "word-sync",
              r.returncode == 1 and not out.exists()
              and "PREFLIGHT FAIL at word-sync" in r.stdout
              and "chart-plate-margin" not in r.stdout
              and "face_overlap" in (rec.get("not_run") or []),
              r.stdout[-600:])
    print()
    if FAILURES:
        print(f"preflight_collect_all_tests: {len(FAILURES)} "
              f"FAILURES")
        return 1
    print("preflight_collect_all_tests: all checks pass")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
