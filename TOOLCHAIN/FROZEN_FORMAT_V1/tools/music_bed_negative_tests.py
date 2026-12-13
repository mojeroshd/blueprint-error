#!/usr/bin/env python3
"""MUSIC BED ROTATION (owner order 2026-12-06, from E16) —
the pick's standing proofs.

Episodes 1–15 all used EBB's "Density & Time" because the
bank's other eight tracks were never migrated; the owner
ordered the nine-track bank used at random per episode.
music_bed.py is the pick the mix step consumes. These are
its proofs:

  REAL BANK: the registry beside the tool names exactly
    the nine tracks the bank manifest records as music, and
    EBB's recorded hash still equals the value the
    2026-12-05 migration recorded. Tracks live in the
    repo's music-bank-v1 release; the pick fetches and
    hash-verifies the chosen track.
  DETERMINISM: the same episode id picks the same track on
    repeated calls — a rebuilt mix keeps its music.
  VARIANCE: different episode ids draw across the bank
    (E16..E40 cover at least six of the nine tracks), and
    every pick is a bank track.
  TAMPER REFUSAL: a bank whose bytes no longer match its
    SHA256SUMS is refused — no pick is made from it.
  MISSING REFUSAL: a bank missing a track its SHA256SUMS
    names is refused the same way.
  CLI: the module as the mix build runs it — exit 0 with a
    JSON pick for a good bank, exit 1 with music_bed FAIL
    for a tampered one.

Usage: python3 tools/music_bed_negative_tests.py
Exit 0 when every expectation holds.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import music_bed as mb  # noqa: E402

FAILURES = []

# The hash the 2026-12-05 migration recorded for EBB
# (assets/music/README.md; DECISIONS "EBB music bed
# migrated").
EBB_SHA256 = ("107b34b0728532172f1ea42dcb57aaff12f7e99322183"
              "dd6db7c41e001cf9135")


def expect(name, cond, detail=""):
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def _temp_bank(copy_tracks):
    """A scratch bank: the real SHA256SUMS + manifest, plus
    the named track files copied from the real bank."""
    td = Path(tempfile.mkdtemp(prefix="music-bed-test-"))
    for name in ("SHA256SUMS", "asset-bank-manifest.json"):
        shutil.copy2(mb.DEFAULT_BANK / name, td / name)
    for name in copy_tracks:
        if not (mb.DEFAULT_BANK / name).is_file():
            mb._fetch(name, mb.DEFAULT_BANK)
        shutil.copy2(mb.DEFAULT_BANK / name, td / name)
    return td


def main() -> int:
    # REAL BANK (registry; bytes fetched per pick)
    registry = mb._registry(mb.DEFAULT_BANK)
    tracks = [{"file": f, "sha256": registry[f]}
              for f in sorted(registry)]
    expect("real bank registry: 9 tracks",
           len(tracks) == 9, f"got {len(tracks)}")
    manifest = json.loads(
        (mb.DEFAULT_BANK
         / "asset-bank-manifest.json").read_text("utf-8"))
    manifest_music = sorted(
        a["filename"] for a in manifest["assets"]
        if a.get("kind") == "music")
    expect("bank tracks == the manifest's music set",
           [t["file"] for t in tracks] == manifest_music)
    ebb = [t for t in tracks
           if t["file"] == "EBB-Density-and-Time.mp3"]
    expect("EBB hash == the migration record",
           len(ebb) == 1 and ebb[0]["sha256"] == EBB_SHA256)

    # DETERMINISM
    first = mb.pick_track("E16")
    second = mb.pick_track("E16")
    expect("same episode, same pick (rebuild-stable)",
           first == second,
           f"{first['track_file']} vs {second['track_file']}")
    expect("pick names its track, hash and bank",
           first["track_name"] and first["track_sha256"]
           and first["bank"] == mb.BANK_REL
           and first["rotation_size"] == 9)

    # VARIANCE
    picks = {mb.pick_track(f"E{n}")["track_file"]
             for n in range(16, 41)}
    bank_files = {t["file"] for t in tracks}
    expect("picks stay inside the bank",
           picks <= bank_files)
    expect("episode draws spread across the bank "
           "(>= 6 of 9 over E16..E40)",
           len(picks) >= 6, f"got {len(picks)}: {sorted(picks)}")

    # TAMPER REFUSAL
    td = _temp_bank(["Rapid-Unscheduled-Disassembly-The-Grey"
                      "-Room-and-Density-Time.mp3"])
    victim = td / ("Rapid-Unscheduled-Disassembly-The-Grey"
                   "-Room-and-Density-Time.mp3")
    data = bytearray(victim.read_bytes())
    data[100] ^= 0xFF
    victim.write_bytes(bytes(data))
    try:
        mb.verified_tracks(td)
        expect("tampered bank refused", False,
               "verified_tracks returned without error")
    except mb.MusicBedError:
        expect("tampered bank refused", True)

    # MISSING REFUSAL (SHA256SUMS names nine, one present)
    td2 = _temp_bank(["AETHER-Density-and-Time.mp3"])
    try:
        mb.verified_tracks(td2)
        expect("incomplete bank refused", False,
               "verified_tracks returned without error")
    except mb.MusicBedError:
        expect("incomplete bank refused", True)

    # CLI
    proc = subprocess.run(
        [sys.executable, "-B", str(HERE / "music_bed.py"),
         "--episode", "E16"],
        capture_output=True, text=True)
    ok = proc.returncode == 0
    record = {}
    if ok:
        try:
            record = json.loads(proc.stdout)
        except json.JSONDecodeError:
            ok = False
    expect("CLI: exit 0 + JSON pick for E16",
           ok and record.get("track_file") in bank_files,
           proc.stderr[:200])
    td3 = _temp_bank(["Maestro-Tlakaelel-Jesse-Gallagher.mp3"])
    victim3 = td3 / "Maestro-Tlakaelel-Jesse-Gallagher.mp3"
    data3 = bytearray(victim3.read_bytes())
    data3[100] ^= 0xFF
    victim3.write_bytes(bytes(data3))
    proc = subprocess.run(
        [sys.executable, "-B", str(HERE / "music_bed.py"),
         "--episode", "E16", "--bank", str(td3), "--no-fetch"],
        capture_output=True, text=True)
    expect("CLI: tampered bank exits 1 with music_bed FAIL",
           proc.returncode == 1
           and "music_bed FAIL" in proc.stderr,
           proc.stderr[:200])

    print()
    if FAILURES:
        print(f"{len(FAILURES)} expectation(s) FAILED")
        return 1
    print("all music_bed expectations hold")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
