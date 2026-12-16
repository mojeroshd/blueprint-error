#!/usr/bin/env python3
"""Deliberate bad cases for text_overlap_report (audit
2026-12-15): transcript headline, transcript moved to
caption, missing cues INCOMPLETE, legit headline PASS."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import text_overlap_report as tor  # noqa: E402

FAIL = []
NARR = ("the treasury certified a surplus and the deposit "
        "banks lost their coin within four months")


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAIL.append(name)


def shot(sid, surface, text):
    return {"shot_id": sid, "template": "KineticStatement",
            "narration": {"cue_ids": ["C1"]},
            "props": {surface: {"text": text}}}


cues = {"C1": {"id": "C1", "text": NARR}}
bad = {"shots": [shot("X_01", "statement",
                      "THE TREASURY CERTIFIED A SURPLUS AND "
                      "THE DEPOSIT BANKS")]}
r = tor.build_report(bad, cues, episode=21)
check("8-word verbatim headline FAILs",
      r["verdict"] == "FAIL", str(r["film"]))
bad2 = {"shots": [shot("X_01", "caption",
                       "the treasury certified a surplus and "
                       "the deposit banks lost their coin")]}
r = tor.build_report(bad2, cues, episode=21)
check("transcript moved to caption FAILs",
      r["verdict"] == "FAIL", str(r["film"]))
r = tor.build_report(bad, {}, episode=21)
check("missing cues INCOMPLETE, never PASS",
      r["verdict"] == "INCOMPLETE", str(r["film"]))
good = {"shots": [shot("X_01", "statement",
                       "A SURPLUS THAT BROKE BANKS")]}
r = tor.build_report(good, cues, episode=21,
                     film_sha256="a" * 64)
check("legit headline PASSes, bound to film hash",
      r["verdict"] == "PASS"
      and r["film_sha256"] == "a" * 64, str(r["film"]))
print(f"\ntext_overlap_negative_tests: "
      f"{'ALL PASS' if not FAIL else FAIL}")
sys.exit(1 if FAIL else 0)
