#!/usr/bin/env python3
"""Re-render guard (F4, owner order 2026-12-28).

A re-render after a failed run must change something the failure
could depend on. After a failed render the agent records the run:

    rerender_guard.py record --shotlist S --manifest M \
        --failing-shot E05_012 --failing-shot E05_040 \
        --run-id 51826445331 [--out <shotlist dir>/render-failed-run.json]

The record binds, for each failing shot_id, the sha256 of its
canonical record in shotlist.json and in manifest.json, plus the
sha256 of the TOOLCHAIN/ tree. Before packaging the next render,
package_render_inputs.py (and `rerender_guard.py check`) compare
the same values. When the TOOLCHAIN/ tree is byte-identical AND
every failing shot's shotlist + manifest records are
byte-identical, the re-render is an identical re-run of a failed
run and is REFUSED, naming the unchanged failing shot_ids. A
changed failing shot, or a changed toolchain, allows it.
`--allow-unchanged` is the explicit escape hatch for a transient
CI failure (runner loss, network), where re-running the same
inputs is the fix.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "rerender-guard-v1"
DEFAULT_RECORD_NAME = "render-failed-run.json"
TOOLCHAIN_DIR = Path(__file__).resolve().parents[2]
# Never part of the toolchain's identity: caches, installs, VCS.
_SKIP_DIRS = {"__pycache__", "node_modules", ".git", ".pytest_cache",
              ".mypy_cache"}


class UnchangedRerender(Exception):
    """An identical re-render of a failed run was refused."""

    def __init__(self, shot_ids, record_path=None):
        self.shot_ids = list(shot_ids)
        self.record_path = record_path
        where = f" (failed-run record {record_path})" if record_path else ""
        super().__init__(
            "refusing an identical re-render of a failed run"
            f"{where}: the TOOLCHAIN/ tree and the shotlist.json + "
            "manifest.json records of every failing shot are "
            "byte-identical to the failed run. Unchanged failing "
            f"shot_ids: {', '.join(self.shot_ids)}. Fix a failing "
            "shot or the toolchain first; for a transient CI "
            "failure only, pass --allow-unchanged.")


def _canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def _shots_by_id(doc) -> dict:
    shots = doc.get("shots") if isinstance(doc, dict) else doc
    out = {}
    for s in shots or []:
        if isinstance(s, dict) and isinstance(s.get("shot_id"), str):
            out[s["shot_id"]] = s
    return out


def shot_record_digests(shotlist_path, manifest_path, shot_ids) -> dict:
    """{shot_id: {"shotlist": sha|None, "manifest": sha|None}}."""
    sl = _shots_by_id(json.loads(Path(shotlist_path).read_text(
        encoding="utf-8")))
    mf = _shots_by_id(json.loads(Path(manifest_path).read_text(
        encoding="utf-8")))
    out = {}
    for sid in shot_ids:
        out[sid] = {
            "shotlist": (hashlib.sha256(_canon(sl[sid])).hexdigest()
                         if sid in sl else None),
            "manifest": (hashlib.sha256(_canon(mf[sid])).hexdigest()
                         if sid in mf else None),
        }
    return out


def _tree_files(root: Path):
    """Relative paths of the toolchain's files: git-tracked files
    when the tree sits in a git work tree (untracked scratch never
    counts), else every file outside the cache/install dirs."""
    try:
        r = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z", "--", "."],
            capture_output=True, check=True)
        names = [n for n in r.stdout.decode("utf-8").split("\0") if n]
        if names:
            return sorted(n for n in names if (root / n).is_file())
    except (OSError, subprocess.CalledProcessError):
        pass
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in _SKIP_DIRS)
        for fn in filenames:
            if fn.endswith(".pyc"):
                continue
            files.append(os.path.relpath(os.path.join(dirpath, fn), root))
    return sorted(f.replace(os.sep, "/") for f in files)


def toolchain_tree_sha256(root=TOOLCHAIN_DIR) -> str:
    root = Path(root)
    h = hashlib.sha256()
    for rel in _tree_files(root):
        fh = hashlib.sha256()
        with open(root / rel, "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                fh.update(block)
        h.update(rel.encode("utf-8") + b"\0" + fh.digest())
    return h.hexdigest()


def _episode_of(shotlist_path):
    try:
        doc = json.loads(Path(shotlist_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc.get("episode") if isinstance(doc, dict) else None


def build_record(shotlist, manifest, failing_shots, run_id=None,
                 toolchain=TOOLCHAIN_DIR) -> dict:
    failing = sorted(set(failing_shots))
    if not failing:
        raise ValueError("a failed-run record needs at least one "
                         "failing shot_id")
    digests = shot_record_digests(shotlist, manifest, failing)
    missing = [s for s, d in digests.items()
               if d["shotlist"] is None and d["manifest"] is None]
    if missing:
        raise ValueError("failing shot_id(s) in neither shotlist nor "
                         f"manifest: {', '.join(missing)}")
    return {
        "schema": SCHEMA,
        "episode": _episode_of(shotlist),
        "run_id": run_id,
        "recorded_at": datetime.now(timezone.utc).isoformat(
            timespec="seconds"),
        "failing_shot_ids": failing,
        "shots": digests,
        "toolchain_sha256": toolchain_tree_sha256(toolchain),
    }


def unchanged_failing_shots(record, shotlist, manifest,
                            toolchain=TOOLCHAIN_DIR):
    """The failing shot_ids an identical re-render would repeat:
    every one of them when the toolchain and all failing shot
    records are byte-identical to the failed run, else []."""
    if record.get("schema") != SCHEMA:
        raise ValueError(f"not a {SCHEMA} record")
    ep = _episode_of(shotlist)
    if record.get("episode") and ep and record["episode"] != ep:
        return []  # another episode's failure: not a re-render
    if toolchain_tree_sha256(toolchain) != record["toolchain_sha256"]:
        return []
    ids = record["failing_shot_ids"]
    now = shot_record_digests(shotlist, manifest, ids)
    if any(now[s] != record["shots"].get(s) for s in ids):
        return []
    return list(ids)


def guard(record_path, shotlist, manifest, allow_unchanged=False,
          toolchain=TOOLCHAIN_DIR, log=sys.stderr):
    """Raise UnchangedRerender for an identical re-render of the
    failed run recorded at record_path (absent record: no-op)."""
    record_path = Path(record_path)
    if not record_path.is_file():
        return []
    record = json.loads(record_path.read_text(encoding="utf-8"))
    unchanged = unchanged_failing_shots(record, shotlist, manifest,
                                        toolchain)
    if unchanged and allow_unchanged:
        print("rerender_guard: --allow-unchanged — re-running an "
              "unchanged failed run (transient CI retry); unchanged "
              f"failing shot_ids: {', '.join(unchanged)}", file=log)
        return unchanged
    if unchanged:
        raise UnchangedRerender(unchanged, record_path)
    return []


def default_record_path(shotlist) -> Path:
    return Path(shotlist).expanduser().resolve().parent / \
        DEFAULT_RECORD_NAME


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    rec = sub.add_parser("record", help="record a failed render run")
    chk = sub.add_parser("check", help="refuse an identical re-render")
    for p in (rec, chk):
        p.add_argument("--shotlist", required=True)
        p.add_argument("--manifest", required=True)
        p.add_argument("--record", help="failed-run record path "
                       f"(default: <shotlist dir>/{DEFAULT_RECORD_NAME})")
    rec.add_argument("--failing-shot", action="append", required=True)
    rec.add_argument("--run-id")
    chk.add_argument("--allow-unchanged", action="store_true")
    a = ap.parse_args(argv)
    path = Path(a.record) if a.record else default_record_path(a.shotlist)
    if a.cmd == "record":
        try:
            doc = build_record(a.shotlist, a.manifest, a.failing_shot,
                               a.run_id)
        except ValueError as exc:
            print(f"rerender_guard: {exc}", file=sys.stderr)
            return 2
        path.write_text(json.dumps(doc, indent=2) + "\n",
                        encoding="utf-8")
        print(f"rerender_guard: recorded failed run -> {path}")
        return 0
    try:
        guard(path, a.shotlist, a.manifest, a.allow_unchanged)
    except UnchangedRerender as exc:
        print(f"rerender_guard: {exc}", file=sys.stderr)
        return 1
    print("rerender_guard: re-render allowed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
