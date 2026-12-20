#!/usr/bin/env python3
"""FROZEN FORMAT — the MUSIC BED PICK: which bank track an
episode's mix uses, chosen per episode from the channel bank
(owner order 2026-12-06, in force from Episode 16).

Episodes 1–15 all shipped with the same bed — EBB's "Density
& Time" — because the bank's other eight tracks were never
migrated out of the Studio release (the 2026-12-05 migration
brought only EBB into kit-builder; see assets/music/README.md
and DECISIONS 2026-12-07). The owner placed nine YouTube
Audio Library tracks in the bank so the videos would NOT all
sound the same, and ordered them used at random. One track,
"Maestro Tlakaelel - Jesse Gallagher", was removed from the
bank and banned permanently by owner order 2026-12-19
(«برای همیشه از دارایی‌هامون حذف کن دیگه نمیخوام هیچوقت
ازش استفاده کنیم»): six tracks remain (two more, the E22
bed, banned 2026-12-20), and this module refuses the
banned tracks by filename and hash even if a
registry ever names it again. The tracks
live in this repo's `music-bank-v1` release, outside the
main code tree (owner 2026-12-12); only the registry
(SHA256SUMS), manifest, terms and README stay in
TOOLCHAIN/FROZEN_FORMAT_V1/assets/music/. This module is
the pick the episode mix step consumes: it draws from the
registry, fetches the chosen track from the release when
it is not on disk, and hash-verifies it before any pick.

The contract:

  * The bank's own SHA256SUMS is the registry and the
    rotation set. The chosen track must hash to its recorded
    value before the pick is made; a missing chosen track is
    fetched from the release and then verified, and an
    altered track is a hard failure, never a silent drop
    from the rotation.
  * The pick is seeded by the episode id
    (random.Random("music-bed:<episode>")): the SAME episode
    always picks the SAME track, so a mix rebuilt in a fix
    round keeps its music, while different episodes draw
    independently across the six. It is a recorded pick,
    not a dice roll at render time.
  * The mix build records the returned dict in its
    mix-record.json (the "music_pick" field, beside the
    human-readable "bed" line), so the sealed mix states
    which track it used and the bytes' hash.

This module only PICKS. Levels are untouched: the bed still
runs at the approved REL -13.83 dB recipe (limits.json,
tools/small_speaker_check.py).

Usage:
  python3 tools/music_bed.py --episode E16 [--bank DIR]
                              [--out O]
Writes the pick record as JSON (to --out, else stdout).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import urllib.request
from pathlib import Path

BANK_REL = "TOOLCHAIN/FROZEN_FORMAT_V1/assets/music"
DEFAULT_BANK = Path(__file__).resolve().parents[1] / "assets" \
    / "music"
RELEASE_TAG = "music-bank-v1"
RELEASE_BASE = ("https://github.com/mojeroshd/kit-builder"
                f"/releases/download/{RELEASE_TAG}")
# Owner ban 2026-12-19: removed from the bank forever, never
# to be used again. Enforced here, in the pick itself, so a
# stale registry/release copy cannot reintroduce it.
BANNED_TRACKS = {
    "Maestro-Tlakaelel-Jesse-Gallagher.mp3":
        "8ffac6bfc44b60ef6198805eb938e27ae2af5b7900b0b8a5a2eb451078dda183",
    # Owner ban 2026-12-20: the E22 bed, removed forever,
    # never to be used in later projects («موزیکی که برای
    # این ویدیو استفاده شده هم برای همیشه حذف کن»).
    "Rapid-Unscheduled-Disassembly-The-Grey-Room-and-Density-Time.mp3":
        "799ae8fcec452cc856adca8d05bda72674f2644c86215a1db5c3ea3d109cddc5",
    "TORSION-Density-and-Time.mp3":
        "6e2d504c45d871ea6a97a5b892583abb389c90b3f8f2e1f4560ce5db000e5e84",
}


class MusicBedError(Exception):
    """The bank does not verify; no pick may be made."""


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _registry(bank: Path) -> dict:
    """{filename: sha256} for the .mp3 entries of the bank's
    own SHA256SUMS — the bank's record of what it holds."""
    sums = bank / "SHA256SUMS"
    if not sums.is_file():
        raise MusicBedError(f"bank has no SHA256SUMS: {bank}")
    out = {}
    for line in sums.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        sha, _, name = line.partition(" ")
        name = name.strip().lstrip("*")
        if name.endswith(".mp3"):
            if name in BANNED_TRACKS or \
                    sha.strip() in BANNED_TRACKS.values():
                raise MusicBedError(
                    f"banned track in bank registry: {name} "
                    f"(owner ban 2026-12-19; removed forever, "
                    f"never use again)")
            out[name] = sha.strip()
    if not out:
        raise MusicBedError(
            f"bank SHA256SUMS names no .mp3 tracks: {sums}")
    return out


def _display_names(bank: Path) -> dict:
    """{filename: "Artist - Title"} from the bank manifest's
    original filenames (the upload-safe bank names flatten
    the spaces); falls back to the filename stem."""
    manifest = bank / "asset-bank-manifest.json"
    names = {}
    if manifest.is_file():
        data = json.loads(manifest.read_text(encoding="utf-8"))
        for asset in data.get("assets", []):
            if asset.get("kind") == "music":
                original = asset.get("original_filename") or ""
                if original.endswith(".mp3"):
                    original = original[:-4]
                if original:
                    names[asset["filename"]] = original
    return names


def verified_tracks(bank: Path, fetch: bool = True) -> list:
    """Every track the bank's SHA256SUMS names, verified
    against its recorded hash, sorted by filename. A track
    missing on disk is fetched from the music-bank release
    first (fetch=True, the default — a fresh clone holds no
    tracks, so refusing on absence broke every mix build
    that asked for the whole bank); with fetch=False a
    missing track raises. An altered track always raises:
    fetched or present, bytes that do not hash to the
    registry value are never returned."""
    registry = _registry(bank)
    names = _display_names(bank)
    tracks = []
    for filename in sorted(registry):
        path = bank / filename
        if not path.is_file():
            if not fetch:
                raise MusicBedError(
                    f"bank track missing: {filename} (named "
                    f"by SHA256SUMS in {bank}; fetch disabled)")
            path = _fetch(filename, bank)
        digest = _sha256(path)
        if digest != registry[filename]:
            raise MusicBedError(
                f"bank track hash mismatch: {filename} — "
                f"SHA256SUMS records {registry[filename]}, "
                f"the bytes hash to {digest}; refusing to "
                f"pick from an unverified bank")
        tracks.append({"file": filename,
                       "name": names.get(
                           filename,
                           filename[:-4].replace("-", " ")),
                       "sha256": digest,
                       "path": str(path)})
    return tracks


def _fetch(filename: str, bank: Path) -> Path:
    """Download one track from the music-bank release into
    the bank dir (untracked cache; .gitignore covers it)."""
    if filename in BANNED_TRACKS:
        raise MusicBedError(
            f"banned track refused: {filename} "
            f"(owner ban 2026-12-19; never use again)")
    url = f"{RELEASE_BASE}/{filename}"
    dest = bank / filename
    tmp = bank / (filename + ".part")
    try:
        with urllib.request.urlopen(url, timeout=120) as resp, \
                tmp.open("wb") as fh:
            for chunk in iter(lambda: resp.read(1 << 20), b""):
                fh.write(chunk)
    except Exception as exc:
        tmp.unlink(missing_ok=True)
        raise MusicBedError(
            f"bank track fetch failed: {filename} from "
            f"{url}: {exc}") from exc
    tmp.replace(dest)
    return dest


def pick_track(episode: str, bank: Path = DEFAULT_BANK,
               fetch: bool = True) -> dict:
    """The episode's bed: a seeded draw over the registry.
    Same episode -> same track, always. The chosen track is
    fetched from the release when missing (fetch=True) and
    hash-verified either way; a mismatch refuses."""
    if not episode or not episode.strip():
        raise MusicBedError("an episode id is required")
    episode = episode.strip()
    registry = _registry(bank)
    names = _display_names(bank)
    filename = random.Random(
        f"music-bed:{episode}").choice(sorted(registry))
    path = bank / filename
    if not path.is_file():
        if not fetch:
            raise MusicBedError(
                f"bank track missing: {filename} (named by "
                f"SHA256SUMS in {bank}; fetch disabled)")
        path = _fetch(filename, bank)
    digest = _sha256(path)
    if digest != registry[filename]:
        raise MusicBedError(
            f"bank track hash mismatch: {filename} — "
            f"SHA256SUMS records {registry[filename]}, "
            f"the bytes hash to {digest}; refusing to "
            f"pick from an unverified bank")
    return {"episode": episode,
            "track_file": filename,
            "track_name": names.get(
                filename, filename[:-4].replace("-", " ")),
            "track_sha256": digest,
            "bank": BANK_REL,
            "path": str(path),
            "seed": f"music-bed:{episode}",
            "rotation_size": len(registry)}


def rotation_order(episode: str, bank: Path = DEFAULT_BANK) -> list:
    """The episode's deterministic rotation: the seeded pick
    first, then the remaining bank tracks in seeded order.
    When a track ends the NEXT rotation track goes on the
    timeline (owner rule 2026-12-10: the bed covers the whole
    film; E17's silent EndCard tail is the defect class)."""
    registry = _registry(bank)
    names = sorted(registry)
    rng = random.Random(f"music-bed:{episode.strip()}")
    first = rng.choice(names)
    rest = [n for n in names if n != first]
    rng.shuffle(rest)
    return [first] + rest


def _probe_duration(path: Path):
    import subprocess
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "quiet", "-print_format", "json",
             "-show_format", str(path)],
            capture_output=True, text=True)
        return float(json.loads(r.stdout)["format"]["duration"])
    except Exception:
        return None


def build_bed(episode: str, duration_s: float, out,
              bank: Path = DEFAULT_BANK, fetch: bool = True) -> dict:
    """Produce the bed stem covering the WHOLE film: rotation
    tracks concatenated (each hash-verified) until the film
    duration is covered, trimmed to it. The produced file is
    probed; a bed shorter than the film (silent tail) or with
    a silent final second refuses and is deleted. Levels are
    untouched — the mix sets the REL -13.83 dB recipe."""
    import subprocess
    if not episode or not episode.strip():
        raise MusicBedError("an episode id is required")
    if not isinstance(duration_s, (int, float)) or duration_s <= 0:
        raise MusicBedError(f"film duration {duration_s!r} is not positive")
    out = Path(out)
    segments = []
    covered = 0.0
    order = rotation_order(episode, bank)
    index = 0
    while covered < duration_s:
        filename = order[index % len(order)]
        index += 1
        track = pick_track(episode, bank, fetch=fetch) \
            if filename == order[0] and index == 1 else None
        if track is None:
            registry = _registry(bank)
            path = bank / filename
            if not path.is_file():
                if not fetch:
                    raise MusicBedError(
                        f"bank track missing: {filename} "
                        f"(fetch disabled)")
                path = _fetch(filename, bank)
            digest = _sha256(path)
            if digest != registry[filename]:
                raise MusicBedError(
                    f"bank track hash mismatch: {filename}")
            track = {"track_file": filename,
                     "track_sha256": digest, "path": str(path)}
        track_dur = _probe_duration(Path(track["path"]))
        if not track_dur or track_dur <= 0:
            raise MusicBedError(
                f"bank track duration unreadable: {filename}")
        take = min(track_dur, duration_s - covered)
        segments.append({"track_file": filename,
                         "track_sha256": track["track_sha256"],
                         "path": track["path"],
                         "start_s": round(covered, 3),
                         "take_s": round(take, 3)})
        covered += take
    out.parent.mkdir(parents=True, exist_ok=True)
    inputs, filters = [], []
    for i, seg in enumerate(segments):
        inputs += ["-i", seg["path"]]
        filters.append(
            f"[{i}:a]atrim=0:{seg['take_s']},asetpts=N/SR/TB[a{i}]")
    concat = "".join(f"[a{i}]" for i in range(len(segments)))
    filters.append(
        f"{concat}concat=n={len(segments)}:v=0:a=1[bed]")
    cmd = ["ffmpeg", "-y", *inputs, "-filter_complex",
           ";".join(filters), "-map", "[bed]",
           "-t", str(duration_s), "-c:a", "pcm_s16le", str(out)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        out.unlink(missing_ok=True)
        raise MusicBedError(
            f"bed build failed: {proc.stderr[-1500:]}")
    produced = _probe_duration(out)
    if produced is None or produced < duration_s - 0.25:
        out.unlink(missing_ok=True)
        raise MusicBedError(
            f"produced bed is {produced}s for a {duration_s}s "
            f"film — a silent tail refuses")
    # Silent-tail check on the produced bytes: the final
    # second must carry signal.
    tail = subprocess.run(
        ["ffmpeg", "-ss", str(max(0.0, duration_s - 1.0)),
         "-i", str(out), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True)
    import re as _re
    peak = _re.search(r"max_volume:\s*(-?[\d.]+) dB", tail.stderr)
    if peak is None or float(peak.group(1)) < -60.0:
        out.unlink(missing_ok=True)
        raise MusicBedError(
            "produced bed's final second is silent — the bed "
            "must cover the whole film")
    return {"episode": episode.strip(),
            "film_duration_s": duration_s,
            "bed_path": str(out),
            "bed_sha256": _sha256(out),
            "bed_duration_s": produced,
            "segments": [{k: s[k] for k in
                          ("track_file", "track_sha256",
                           "start_s", "take_s")}
                         for s in segments]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", required=True,
                    help="episode id the pick is for, e.g. E16")
    ap.add_argument("--bank", default=None,
                    help="bank directory (default: the "
                         "toolchain's assets/music)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-fetch", action="store_true",
                    help="refuse instead of fetching a missing "
                         "chosen track from the release")
    ap.add_argument("--build-bed", metavar="OUT_WAV",
                    help="produce the bed stem covering the "
                         "whole film (rotation tracks until "
                         "--duration is covered)")
    ap.add_argument("--duration", type=float,
                    help="film duration in seconds (with --build-bed)")
    args = ap.parse_args()
    bank = Path(args.bank) if args.bank else DEFAULT_BANK
    try:
        if args.build_bed:
            if not args.duration:
                print("music_bed FAIL: --build-bed needs --duration",
                      file=sys.stderr)
                return 2
            record = build_bed(args.episode, args.duration,
                               args.build_bed, bank,
                               fetch=not args.no_fetch)
        else:
            record = pick_track(args.episode, bank,
                                fetch=not args.no_fetch)
    except MusicBedError as exc:
        print(f"music_bed FAIL: {exc}", file=sys.stderr)
        return 1
    text = json.dumps(record, indent=1) + "\n"
    if args.out:
        Path(args.out).write_bytes(text.encode("utf-8"))
    else:
        sys.stdout.write(text)
    if "segments" in record:
        print(f"music bed for {record['episode']}: "
              f"{len(record['segments'])} segment(s) covering "
              f"{record['film_duration_s']}s -> "
              f"{record['bed_path']}", file=sys.stderr)
    else:
        print(f"music bed for {record['episode']}: "
              f"{record['track_name']} ({record['track_file']})",
              file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
