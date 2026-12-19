#!/usr/bin/env python3
"""MUSIC BED ROTATION (owner order 2026-12-06, from E16) —
the pick's standing proofs, offline.

Tracks live in the repo's music-bank-v1 release; only the
registry stays in the tree. These proofs therefore run on a
fake eight-track bank (tiny bytes, real hashes) plus the real
registry: no download, so CI runs this suite on every push
(audit 2026-12-12: it ran nowhere, and verified_tracks()
refused a fresh clone instead of fetching).

  REAL REGISTRY: SHA256SUMS names exactly the eight tracks
    the manifest records, EBB's hash equals the 2026-12-05
    migration record.
  DETERMINISM / VARIANCE: same episode, same pick; draws
    spread across the bank.
  FETCH: verified_tracks() on a bank missing tracks fetches
    each missing track (stubbed download) and hash-verifies
    it; fetch=False refuses; fetched bytes that hash wrong
    refuse.
  TAMPER / MISSING REFUSAL: altered bytes refuse, always.
  CLI: exit 0 + JSON pick on a good bank, exit 1 with
    music_bed FAIL on a tampered one.

Usage: python3 tools/music_bed_negative_tests.py
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import music_bed as mb  # noqa: E402

FAILURES = []
EBB_SHA256 = ("107b34b0728532172f1ea42dcb57aaff12f7e99322183"
              "dd6db7c41e001cf9135")


def expect(name, cond, detail=""):
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def _fake_bank(names, present):
    """Scratch bank: SHA256SUMS over tiny fake tracks; only
    `present` files on disk. Returns (dir, {name: bytes})."""
    td = Path(tempfile.mkdtemp(prefix="music-bed-test-"))
    blobs = {n: f"fake-track:{n}".encode() * 64 for n in names}
    sums = "".join(
        f"{hashlib.sha256(blobs[n]).hexdigest()}  {n}\n"
        for n in names)
    (td / "SHA256SUMS").write_text(sums, encoding="utf-8")
    (td / "asset-bank-manifest.json").write_text(
        json.dumps({"assets": [
            {"kind": "music", "filename": n,
             "original_filename": n} for n in names]}),
        encoding="utf-8")
    for n in present:
        (td / n).write_bytes(blobs[n])
    return td, blobs


def main() -> int:
    registry = mb._registry(mb.DEFAULT_BANK)
    names = sorted(registry)
    expect("real bank registry: 8 tracks", len(names) == 8,
           f"got {len(names)}")
    manifest = json.loads(
        (mb.DEFAULT_BANK
         / "asset-bank-manifest.json").read_text("utf-8"))
    manifest_music = sorted(
        a["filename"] for a in manifest["assets"]
        if a.get("kind") == "music")
    expect("bank tracks == the manifest's music set",
           names == manifest_music)
    expect("EBB hash == the migration record",
           registry.get("EBB-Density-and-Time.mp3")
           == EBB_SHA256)

    expect("banned track absent from registry",
           not (set(names) & set(mb.BANNED_TRACKS)))
    # BANNED REFUSAL: a registry naming the banned track
    # (owner ban 2026-12-19) refuses before any pick.
    banned_name = next(iter(mb.BANNED_TRACKS))
    banned_bank, _ = _fake_bank(names + [banned_name],
                                names + [banned_name])
    try:
        mb.pick_track("E22", banned_bank)
        expect("banned track in registry refused", False,
               "pick_track returned without error")
    except mb.MusicBedError:
        expect("banned track in registry refused", True)

    bank, blobs = _fake_bank(names, names)
    first = mb.pick_track("E16", bank)
    second = mb.pick_track("E16", bank)
    expect("same episode, same pick (rebuild-stable)",
           first == second)
    expect("pick names its track, hash and bank",
           first["track_name"] and first["track_sha256"]
           and first["bank"] == mb.BANK_REL
           and first["rotation_size"] == 8)
    picks = {mb.pick_track(f"E{n}", bank)["track_file"]
             for n in range(16, 41)}
    expect("picks stay inside the bank", picks <= set(names))
    expect("episode draws spread across the bank "
           "(>= 6 of 8 over E16..E40)", len(picks) >= 6,
           f"got {len(picks)}")

    # FETCH: missing tracks are fetched then hash-verified.
    sparse, _ = _fake_bank(names, names[:1])
    real_fetch = mb._fetch
    fetched = []

    def stub_fetch(filename, dest_bank):
        fetched.append(filename)
        path = dest_bank / filename
        path.write_bytes(blobs[filename])
        return path

    mb._fetch = stub_fetch
    try:
        tracks = mb.verified_tracks(sparse)
    finally:
        mb._fetch = real_fetch
    expect("verified_tracks fetches every missing track",
           [t["file"] for t in tracks] == names
           and sorted(fetched) == names[1:],
           f"fetched={fetched}")
    expect("fetched tracks hash-verify",
           all(t["sha256"] == hashlib.sha256(
               blobs[t["file"]]).hexdigest() for t in tracks))

    # Fetched bytes that hash wrong refuse.
    sparse2, _ = _fake_bank(names, names[:1])

    def bad_fetch(filename, dest_bank):
        path = dest_bank / filename
        path.write_bytes(b"wrong bytes")
        return path

    mb._fetch = bad_fetch
    try:
        mb.verified_tracks(sparse2)
        expect("wrong fetched bytes refused", False,
               "verified_tracks returned without error")
    except mb.MusicBedError:
        expect("wrong fetched bytes refused", True)
    finally:
        mb._fetch = real_fetch

    # MISSING REFUSAL with fetch disabled.
    sparse3, _ = _fake_bank(names, names[:1])
    try:
        mb.verified_tracks(sparse3, fetch=False)
        expect("incomplete bank refused (fetch=False)", False,
               "verified_tracks returned without error")
    except mb.MusicBedError:
        expect("incomplete bank refused (fetch=False)", True)

    # TAMPER REFUSAL (present but altered; never overwritten).
    tampered, _ = _fake_bank(names, names)
    victim = tampered / names[0]
    data = bytearray(victim.read_bytes())
    data[10] ^= 0xFF
    victim.write_bytes(bytes(data))
    try:
        mb.verified_tracks(tampered)
        expect("tampered bank refused", False,
               "verified_tracks returned without error")
    except mb.MusicBedError:
        expect("tampered bank refused", True)

    # CLI on the fake bank.
    proc = subprocess.run(
        [sys.executable, "-B", str(HERE / "music_bed.py"),
         "--episode", "E16", "--bank", str(bank), "--no-fetch"],
        capture_output=True, text=True)
    record = {}
    if proc.returncode == 0:
        try:
            record = json.loads(proc.stdout)
        except json.JSONDecodeError:
            pass
    expect("CLI: exit 0 + JSON pick for E16",
           record.get("track_file") in names,
           proc.stderr[:200])
    proc = subprocess.run(
        [sys.executable, "-B", str(HERE / "music_bed.py"),
         "--episode", "E16", "--bank", str(sparse3),
         "--no-fetch"],
        capture_output=True, text=True)
    expect("CLI: missing chosen track + --no-fetch exits 1",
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
