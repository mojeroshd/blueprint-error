#!/usr/bin/env python3
"""Render the probe stills for E26 from the frozen pilot: for
every shot, three frames (start +12f, mid, final -13f) via the
Remotion CLI's still command on the segment compositions.
Resumable: existing stills are skipped — DELETE a shot's stills
before re-rendering it, and the whole set after any
renumber/re-time.
Output: kit-wt-e26/runtime/e26/scenes/stills/<shot_id>__<label>.png
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path.home() / "workspace/studio-work"
PILOT = ROOT / "front-projects/e26-marshall-plan/06_FROZEN_PILOT"
OUT = ROOT / "kit-wt-e26/runtime/e26/scenes/stills"
REMOTION = PILOT / "node_modules/.bin/remotion"


def run(job):
    seg_id, frame, dst = job
    r = subprocess.run(
        [str(REMOTION), "still", seg_id, "--frame", str(frame),
         "--output", str(dst), "--log", "error"],
        cwd=PILOT, capture_output=True, text=True)
    if r.returncode != 0 or not dst.exists():
        return f"FAIL {dst.name}: {r.stderr[-400:]}"
    return None


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    data = json.loads((PILOT / "src/data.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = []
    for seg in data["segments"]:
        for w in seg["shots"]:
            sid = w["shot"]["shot_id"]
            dur = w["durFrames"]
            probes = {"start": w["from"] + 12,
                      "mid": w["from"] + dur // 2,
                      "final": w["from"] + dur - 13}
            for label, frame in probes.items():
                dst = OUT / f"{sid}__{label}.jpg"
                if dst.exists() or dst.with_suffix(".jpg").exists() or (only and sid != only):
                    continue
                jobs.append((seg["id"], frame, dst))
    print(f"{len(jobs)} stills to render", flush=True)
    fails = []
    with ThreadPoolExecutor(max_workers=2) as ex:
        for i, err in enumerate(ex.map(run, jobs), 1):
            if err:
                fails.append(err)
                print(err, flush=True)
            if i % 25 == 0:
                print(f"{i}/{len(jobs)}", flush=True)
    if fails:
        print(f"{len(fails)} stills FAILED")
        return 1
    print(f"done: {len(jobs)} stills in {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
