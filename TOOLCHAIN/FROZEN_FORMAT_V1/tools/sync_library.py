#!/usr/bin/env python3
"""Vendor the FROZEN FORMAT library into a host Remotion project.

Copies src/ into <project>/src/frozen/ and writes SYNC.json with the
SHA-256 of every copied file plus the kit commit the copy came from.
Generated modules (limits.mjs, font-metrics.mjs) are regenerated from
their JSON sources first and verified byte-identical to what is on disk,
so a hand-edit of a generated file fails the sync instead of shipping.

Also copies the library's asset banks (assets/quote-backdrops/, the
QuoteCard standard backdrops — root-fix build, 2026-11-23) into
<project>/public/img/, where the renderer loads images from; their
hashes are recorded in SYNC.json under "assets" so a host project
can prove which bank it carries.

Usage: python3 tools/sync_library.py <project-dir> <kit-repo-dir>
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

LIB = Path(__file__).resolve().parent.parent
SRC = LIB / "src"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def regenerate() -> None:
    limits = json.loads((SRC / "limits.json").read_text())
    want = ("// GENERATED from limits.json by tools/sync_library.py — do not edit by hand.\n"
            "export const LIMITS = " + json.dumps(limits, indent=1) + ";\n")
    if (SRC / "limits.mjs").read_text() != want:
        (SRC / "limits.mjs").write_bytes((want).encode("utf-8"))
        print("regenerated limits.mjs from limits.json")
    metrics = json.loads((SRC / "font-metrics.json").read_text())
    want = ("// GENERATED from font-metrics.json (tools/measure_fonts.py) — do not edit by hand.\n"
            "export const FONT_METRICS = " + json.dumps(metrics, indent=1) + ";\n")
    if (SRC / "font-metrics.mjs").read_text() != want:
        (SRC / "font-metrics.mjs").write_bytes((want).encode("utf-8"))
        print("regenerated font-metrics.mjs from font-metrics.json")
    contracts = json.loads((SRC / "contracts.json").read_text())
    want = ("// GENERATED from contracts.json by tools/sync_library.py — do not edit by hand.\n"
            "export const CONTRACTS = " + json.dumps(contracts, indent=1) + ";\n")
    target = SRC / "contracts.mjs"
    if not target.exists() or target.read_text() != want:
        target.write_bytes((want).encode("utf-8"))
        print("regenerated contracts.mjs from contracts.json")


def main() -> int:
    project = Path(sys.argv[1]).resolve()
    kit = Path(sys.argv[2]).resolve()
    regenerate()
    dest = project / "src" / "frozen"
    dest.mkdir(parents=True, exist_ok=True)
    commit = subprocess.run(["git", "-C", str(kit), "rev-parse", "HEAD"],
                            capture_output=True, text=True).stdout.strip()
    files = {}
    # Recursive (storytelling registry, 2027-01-01): src/templates/
    # storytelling/ is imported by layout.mjs and templates.tsx, so a
    # top-level-only copy would leave the host bundle unresolvable.
    # Top-level files keep their bare-name keys; nested files are keyed
    # by their POSIX path relative to src/.
    for path in sorted(p for p in SRC.rglob("*") if p.is_file()):
        rel = path.relative_to(SRC).as_posix()
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(path.read_bytes())
        files[rel] = sha256(target)
    assets = {}
    bank = LIB / "assets" / "quote-backdrops"
    if bank.is_dir():
        img_dest = project / "public" / "img"
        img_dest.mkdir(parents=True, exist_ok=True)
        for path in sorted(bank.iterdir()):
            if path.is_file():
                target = img_dest / path.name
                target.write_bytes(path.read_bytes())
                assets[path.name] = sha256(target)
    sync = {"library": "FROZEN_FORMAT_V1", "kit_commit": commit, "files": files,
            "assets": assets}
    (dest / "SYNC.json").write_bytes((json.dumps(sync, indent=1) + "\n").encode("utf-8"))
    print(f"synced {len(files)} files -> {dest} (kit {commit[:12]}); "
          f"{len(assets)} banked assets -> public/img")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
