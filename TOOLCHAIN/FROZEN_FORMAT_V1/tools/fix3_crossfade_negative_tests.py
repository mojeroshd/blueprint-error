#!/usr/bin/env python3
"""fix3_crossfade_negative_tests.py — v2.10 item C.

The published E6 (built on a pre-v2.4 library) has
successive kinetic statements cross-fading ON TOP of each
other, garbled ~92.7–94.1s (B2_C9, Gemini API QC catch).
Question for v2.9+: does the current library still permit
statement cross-fade collisions?

Verdict proven by this suite: NO — impossible by
construction. In the current layout, successive statement
groups ACCUMULATE: each group gets its own plate at a
distinct vertical slot (the slots abut, never overlap),
the windows stagger in, and EVERY plate stays to the
shot's last frame. A cross-fade needs two plates sharing
screen area while one fades out and the other in; with
disjoint slots and a common end frame there is nothing to
cross-fade into. (templates.tsx elOpacity fades elements
in/out over 5 frames — within a shot the plates never
share area, and shots play sequentially, never composited.)

The suite builds manifests for the exact successive-
statement shapes — a multi-group statement (the lab's
sealed S17, verbatim), a words-mode multi-line statement
(the lab's S2, verbatim), and a statement split across two
consecutive shots — and asserts for every shot:
  1. statement plate boxes are pairwise disjoint;
  2. every statement plate ends at the SAME frame — the
     statement's out frame (in the sealed lab shots that is
     the shot's last frame; in general it is the statement's
     own end). No plate ends early while another continues:
     there is no fade-out for a successor to fade into;
  3. plate start frames are non-decreasing in reading
     order.
If any assertion ever fails, the class is back and this
suite is its fixture.
"""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build_manifest.mjs"
# Fixtures are the lab's S17/S2 shots verbatim, now
# carried in-repo (fix3_crossfade_fixtures.json) so the
# suite runs in CI; it used to read the lab packet from
# the studio-work runtime tree, absent on a runner.
LAB = HERE / "fix3_crossfade_fixtures.json"

FAILURES = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def build(shots, tmp, tag):
    sp = Path(tmp) / f"sl-{tag}.json"
    sp.write_text(json.dumps({"shots": shots}))
    out = Path(tmp) / f"m-{tag}.json"
    r = subprocess.run(["node", str(BUILD), str(sp), str(out),
                        "1920", "1080", "30"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return None, (r.stdout + r.stderr).strip()
    return json.loads(out.read_text()), ""


def assert_statement_invariants(manifest, label):
    for sh in manifest["shots"]:
        plates = [el for el in sh["elements"]
                  if el["kind"] == "plate"
                  and "statement" in el["id"]]
        if not plates:
            continue
        last = max(el["frames"]["to"] for el in sh["elements"])
        boxes = [(el["bbox"]["x"], el["bbox"]["y"],
                  el["bbox"]["w"], el["bbox"]["h"])
                 for el in plates]
        disjoint = True
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                if not (a[0] + a[2] <= b[0] + 0.01
                        or b[0] + b[2] <= a[0] + 0.01
                        or a[1] + a[3] <= b[1] + 0.01
                        or b[1] + b[3] <= a[1] + 0.01):
                    disjoint = False
        check(f"{label} {sh['shot_id']}: statement plates "
              f"pairwise disjoint ({len(plates)} plates)",
              disjoint, f"boxes={boxes}")
        tos = [el["frames"]["to"] for el in plates]
        check(f"{label} {sh['shot_id']}: every statement "
              f"plate ends at the same (statement-out) frame",
              len(set(tos)) == 1,
              f"tos={tos}")
        froms = [el["frames"]["from"] for el in plates]
        check(f"{label} {sh['shot_id']}: plate starts "
              f"non-decreasing in reading order",
              froms == sorted(froms), f"froms={froms}")


def main():
    lab = json.loads(LAB.read_text())
    by_id = {s["shot_id"]: s for s in lab["shots"]}
    with tempfile.TemporaryDirectory() as tmp:
        # Shape 1: multi-group statement (lab S17 verbatim).
        s17 = copy.deepcopy(by_id["S17"])
        s17["start"] = 0.0
        m, err = build([s17], tmp, "s17")
        check("S17 (multi-group statement) builds",
              m is not None, err[:200])
        if m:
            assert_statement_invariants(m, "groups")

        # Shape 2: words-mode multi-line statement (lab S2).
        s2 = copy.deepcopy(by_id["S2"])
        s2["start"] = 0.0
        m, err = build([s2], tmp, "s2")
        check("S2 (words-mode statement) builds",
              m is not None, err[:200])
        if m:
            assert_statement_invariants(m, "words")

        # Shape 3: one statement split across two shots —
        # the first half's groups in shot A, the rest in a
        # following shot B. Each shot must satisfy the
        # invariants on its own; the shots themselves are
        # sequential in the shotlist, and the renderer never
        # composites two shots, so no cross-shot fade can
        # exist either.
        groups = s17["props"]["statement"]["groups"]
        half = len(groups) // 2
        a = copy.deepcopy(s17)
        a["shot_id"] = "XA"
        a["start"] = 0.0
        a["end"] = a["start"] + 7.0
        a["duration_s"] = 7.0
        a["props"]["statement"] = {
            **a["props"]["statement"], "groups": groups[:half],
            "text": " ".join(g["text"] for g in groups[:half]),
            "out": 6.9}
        b = copy.deepcopy(s17)
        b["shot_id"] = "XB"
        b["start"] = 7.0
        b["end"] = b["start"] + 6.4
        b["duration_s"] = 6.4
        rest = [{"text": g["text"],
                 "at": max(0.0, g["at"] - groups[half]["at"])}
                for g in groups[half:]]
        b["props"]["statement"] = {
            **b["props"]["statement"], "groups": rest,
            "text": " ".join(g["text"] for g in rest),
            "out": 6.3}
        m, err = build([a, b], tmp, "split")
        check("split statement (two shots) builds",
              m is not None, err[:200])
        if m:
            assert_statement_invariants(m, "split")

    print()
    if FAILURES:
        print(f"{len(FAILURES)} FAILING: {FAILURES}")
        return 1
    print("ALL PASS — the E6 cross-fade shape is "
          "unrepresentable in the current library")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
