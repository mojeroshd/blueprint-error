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
sound the same, and ordered them used at random. Four
tracks remain in the bank (owner order 2026-12-24 removed
CAVERNS and Hostile Planet). The tracks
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
    independently across the four. It is a recorded pick,
    not a dice roll at render time.
  * The mix build records the returned dict in its
    mix-record.json (the "music_pick" field, beside the
    human-readable "bed" line), so the sealed mix states
    which track it used and the bytes' hash.

This module PICKS and builds the bed stem. Levels are
untouched: the bed still runs at the approved REL -21.0 dB
recipe (src/deliverable-spec.json group `music`, owner order
2026-12-24, was -13.83; enforced by
tools/small_speaker_check.py). The built bed fades in over
14 frames, crossfades 0.75 s between rotation tracks and
fades out over 2.75 s; those windows are recorded on the
bed record and excluded from the level and balance
measurements (see build_bed).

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
DEFAULT_SPEC = Path(__file__).resolve().parents[1] / "src" \
    / "deliverable-spec.json"
RELEASE_TAG = "music-bank-v1"
RELEASE_BASE = ("https://github.com/mojeroshd/kit-builder"
                f"/releases/download/{RELEASE_TAG}")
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

# Bed edges (Phase 2 section 5, audio hygiene). The bed no
# longer starts and stops on a hard edge, and a rotation
# track no longer butts against the next with a click:
#   * fade IN over FADE_IN_FRAMES film frames (12-16 at the
#     deliverable's 30 fps) at the film's head;
#   * an equal-power CROSSFADE of CROSSFADE_S (0.5-1.0 s)
#     between consecutive rotation tracks;
#   * fade OUT over FADE_OUT_S (2.5-3.0 s) at the film's end.
# The music balance target (REL -21.0 dB +/- 1.0, owner
# order 2026-12-24; the one home is src/deliverable-spec.json group `music`) is NOT
# touched: these windows are recorded on the bed record
# (`fade_windows`) and excluded from the level measurement
# here (`bed_body_rms_db`) and from the balance measurement
# in small_speaker_check.py, so a fade can never pull the
# measured ratio. The bed level is measured on the body
# BEFORE the fade-out window opens.
FILM_FPS = 30
FADE_IN_FRAMES = 14
FADE_IN_FRAMES_RANGE = (12, 16)
FADE_IN_S = FADE_IN_FRAMES / FILM_FPS
CROSSFADE_S = 0.75
CROSSFADE_RANGE_S = (0.5, 1.0)
FADE_OUT_S = 2.75
FADE_OUT_RANGE_S = (2.5, 3.0)
# The pre-fade-out window that must carry signal: the bed
# covers the whole film, so the second BEFORE the fade-out
# opens is never silent (replaces the old final-second
# -60 dB rejection, which a correct fade-out would trip).
PRE_FADE_CHECK_S = 1.0
SILENCE_FLOOR_DB = -60.0
# The shortest take a crossfaded segment may carry: both
# sides of a crossfade must be longer than the crossfade.
MIN_SEGMENT_S = 2 * CROSSFADE_S + 0.1


def _check_edge_constants():
    lo, hi = FADE_IN_FRAMES_RANGE
    if not lo <= FADE_IN_FRAMES <= hi:
        raise MusicBedError(
            f"FADE_IN_FRAMES {FADE_IN_FRAMES} outside {lo}-{hi}")
    lo, hi = CROSSFADE_RANGE_S
    if not lo <= CROSSFADE_S <= hi:
        raise MusicBedError(
            f"CROSSFADE_S {CROSSFADE_S} outside {lo}-{hi} s")
    lo, hi = FADE_OUT_RANGE_S
    if not lo <= FADE_OUT_S <= hi:
        raise MusicBedError(
            f"FADE_OUT_S {FADE_OUT_S} outside {lo}-{hi} s")


def _verified_track_path(filename: str, bank: Path,
                         registry: dict, fetch: bool) -> tuple:
    """(path, sha256) of one registry track, fetched when
    missing (fetch=True) and hash-verified either way."""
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
    return path, digest


def plan_segments(order: list, duration_of,
                  duration_s: float) -> list:
    """The bed timeline: rotation tracks in `order` (cycled)
    until `duration_s` is covered, each segment after the
    first starting CROSSFADE_S before the previous one ends
    (the crossfade overlap). A final segment that would be
    shorter than MIN_SEGMENT_S is avoided by shortening the
    previous take. `duration_of(track_file)` returns a
track's duration in seconds (a dict's .get works).
Returns [{track_file, start_s, take_s}]
    with segments[-1].start_s + take_s == duration_s."""
    segments = []
    end = 0.0
    index = 0
    while end < duration_s - 1e-6:
        filename = order[index % len(order)]
        index += 1
        track_dur = duration_of(filename)
        if not track_dur or track_dur < MIN_SEGMENT_S:
            raise MusicBedError(
                f"bank track too short for a {CROSSFADE_S}s "
                f"crossfade: {filename} ({track_dur}s)")
        start = 0.0 if not segments else end - CROSSFADE_S
        take = min(track_dur, duration_s - start)
        rest = duration_s - (start + take)
        # the next segment's take would be rest + CROSSFADE_S
        if 1e-6 < rest and rest + CROSSFADE_S < MIN_SEGMENT_S:
            take -= MIN_SEGMENT_S - (rest + CROSSFADE_S)
        segments.append({"track_file": filename,
                         "start_s": round(start, 6),
                         "take_s": round(take, 6)})
        end = start + take
    return segments


def fade_windows(segments: list, duration_s: float) -> list:
    """Every window where the bed is not at its body level:
    the head fade-in, each crossfade, the tail fade-out —
    [start_s, end_s] pairs, the windows the level and the
    balance measurements exclude."""
    wins = [[0.0, round(FADE_IN_S, 6)]]
    for seg in segments[1:]:
        wins.append([round(seg["start_s"], 6),
                     round(seg["start_s"] + CROSSFADE_S, 6)])
    wins.append([round(duration_s - FADE_OUT_S, 6),
                 round(duration_s, 6)])
    return wins


def _body_windows(windows: list, duration_s: float) -> list:
    """The complement of the fade windows inside the film:
    the stretches where the bed plays at its body level."""
    out = []
    cursor = 0.0
    for a, b in sorted(windows):
        if a > cursor:
            out.append((cursor, a))
        cursor = max(cursor, b)
    if cursor < duration_s:
        out.append((cursor, duration_s))
    return [(a, b) for a, b in out if b - a > 1e-6]


def _read_wav_mono(path: Path):
    """(samples as float32 mono in [-1, 1], sample rate)."""
    import wave
    import numpy as np
    with wave.open(str(path), "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        width = w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if width != 2:
        raise MusicBedError(f"bed is not 16-bit PCM: {path}")
    x = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    return x, sr


def body_level_db(path: Path, windows: list,
                  duration_s: float) -> float:
    """Pooled RMS (dBFS) of the bed over its BODY: every
    sample outside the fade windows, all of it before the
    fade-out window opens. This is the bed level the mix
    sets the ratio from — a fade never enters it."""
    import numpy as np
    x, sr = _read_wav_mono(path)
    parts = []
    for a, b in _body_windows(windows, duration_s):
        seg = x[int(round(a * sr)):int(round(b * sr))]
        if seg.size:
            parts.append(seg)
    if not parts:
        raise MusicBedError(
            "the bed has no body outside its fade windows")
    body = np.concatenate(parts)
    power = float(np.mean(body.astype(np.float64) ** 2))
    if power <= 0.0:
        return float("-inf")
    return 10.0 * float(np.log10(power))


def approved_ratio(spec_path=None) -> tuple:
    """(approved_gap_rel_db, ratio_tolerance_db) from the ONE
    home of the music balance target, the deliverable spec's
    `music` group (src/deliverable-spec.json). Never a code
    copy: a spec that cannot be read raises."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import deliverable_spec
    spec = deliverable_spec.load_spec(
        spec_path or DEFAULT_SPEC)
    return (float(spec["music"]["approved_gap_rel_db"]),
            float(spec["music"]["ratio_tolerance_db"]))


def gain_for_ratio(bed_body_rms_db: float,
                   narration_active_db: float,
                   spec_path=None) -> float:
    """The one constant bed gain (dB) that puts the bed's
    BODY level (bed_body_rms_db, measured outside the fade
    windows) at the approved ratio below the narration's
    pooled active level. The fades ride on top of this gain
    and never enter the level it is computed from."""
    target, _tol = approved_ratio(spec_path)
    return target + narration_active_db - bed_body_rms_db


# MUSIC ACTS (broadcast standard, owner order 2026-12-31; from
# ACTS_FROM_EPISODE = 10). The bed is scored in 3-4 acts that follow
# the story: `hook` (the cold open), `build` (the analytical middle,
# optional), `tension` (the approach to the failure) and `breath` (a
# deliberate low or silent bed under the casualties and the closing).
# Acts tile the film in that order; the last act is a breath covering
# the closing, and every casualty window the episode declares lies
# inside a breath (the closing act or a `breaths` window). The
# non-breath acts ride within +/- ACT_BODY_SPREAD_DB of the body gain,
# so the REL -21.0 dB +/- 1.0 balance holds; a breath sits at
# BREATH_MAX_DB or lower (or silent) and, with each act ramp, joins the
# fade windows the level and balance measurements exclude.
ACTS_FROM_EPISODE = 10
ACT_ROLES = ("hook", "build", "tension", "breath")
ACT_BODY_SPREAD_DB = 1.0
BREATH_MAX_DB = -12.0
ACT_RAMP_S = 1.5
MIN_ACT_S = 8.0


def _episode_number(episode: str):
    import re as _re
    m = _re.match(r"[eE](\d+)", str(episode or "").strip())
    return int(m.group(1)) if m else None


def require_act_plan(episode: str, acts) -> None:
    """The episode mix (the CLI bed build) refuses a bed with no act
    plan from ACTS_FROM_EPISODE; sealed episodes keep their bed."""
    ep_num = _episode_number(episode)
    if ep_num is not None and ep_num >= ACTS_FROM_EPISODE and acts is None:
        raise MusicBedError(
            f"episode {episode} needs a music act plan (hook -> build "
            f"-> tension -> breath; --acts) from E{ACTS_FROM_EPISODE}")


def check_acts(acts: dict, duration_s: float) -> list:
    """Problems with an act plan {acts: [{role, start_s, end_s,
    gain_db}], breaths: [{start_s, end_s, gain_db}], casualties:
    [[start_s, end_s]]}; [] when the plan is sound."""
    out = []
    if not isinstance(acts, dict) or not isinstance(acts.get("acts"), list):
        return ["the act plan needs an acts list"]
    seq = acts["acts"]
    if not 3 <= len(seq) <= 4:
        out.append(f"the bed needs 3-4 acts (got {len(seq)})")
    roles = [a.get("role") if isinstance(a, dict) else None for a in seq]
    expect = ["hook", "build", "tension", "breath"] if len(seq) == 4 \
        else ["hook", "tension", "breath"]
    if roles != expect:
        out.append(f"acts must run {' -> '.join(expect)} (got "
                   f"{' -> '.join(str(r) for r in roles)})")
    cursor = 0.0
    for i, a in enumerate(seq):
        if not isinstance(a, dict):
            continue
        st, en = a.get("start_s"), a.get("end_s")
        if not all(isinstance(x, (int, float)) for x in (st, en)) \
                or en - st < MIN_ACT_S - 1e-6:
            out.append(f"act {i} ({a.get('role')}) needs start_s/end_s "
                       f"spanning >= {MIN_ACT_S}s")
            continue
        if abs(st - cursor) > 1e-3:
            out.append(f"act {i} ({a.get('role')}) starts at {st}s — "
                       f"acts tile the film from 0 with no gap")
        cursor = en
        g = a.get("gain_db", 0.0)
        if not isinstance(g, (int, float)):
            out.append(f"act {i} gain_db must be a number")
        elif a.get("role") == "breath":
            if a.get("silent") is not True and g > BREATH_MAX_DB + 1e-9:
                out.append(f"breath act {i} at {g} dB — a breath sits "
                           f"at <= {BREATH_MAX_DB} dB or silent")
        elif abs(g) > ACT_BODY_SPREAD_DB + 1e-9:
            out.append(f"act {i} ({a.get('role')}) gain {g} dB is "
                       f"outside +/- {ACT_BODY_SPREAD_DB} dB of the body "
                       f"(the REL balance would drift)")
    if abs(cursor - duration_s) > 0.05:
        out.append(f"acts end at {cursor}s, the film at {duration_s}s")
    breaths = [(a["start_s"], a["end_s"]) for a in seq
               if isinstance(a, dict) and a.get("role") == "breath"
               and isinstance(a.get("start_s"), (int, float))
               and isinstance(a.get("end_s"), (int, float))]
    for j, b in enumerate(acts.get("breaths") or []):
        if not isinstance(b, dict) or not all(
                isinstance(b.get(k), (int, float))
                for k in ("start_s", "end_s")):
            out.append(f"breath window {j} needs start_s/end_s")
            continue
        g = b.get("gain_db", BREATH_MAX_DB)
        if b.get("silent") is not True and (not isinstance(
                g, (int, float)) or g > BREATH_MAX_DB + 1e-9):
            out.append(f"breath window {j} at {g} dB — <= "
                       f"{BREATH_MAX_DB} dB or silent")
        breaths.append((b["start_s"], b["end_s"]))
    cas = acts.get("casualties")
    if not isinstance(cas, list) or not cas:
        out.append("the act plan declares no casualty window — name "
                   "the casualty line(s) the breath falls under")
        cas = []
    for c in cas:
        if not (isinstance(c, (list, tuple)) and len(c) == 2):
            out.append(f"casualty window {c!r} must be [start_s, end_s]")
            continue
        if not any(b0 - 1e-6 <= c[0] and c[1] <= b1 + 1e-6
                   for b0, b1 in breaths):
            out.append(f"casualty window {list(c)} is not under a "
                       f"breath — the bed drops low or silent there")
    return out


def act_segments(acts: dict) -> list:
    """[(start_s, end_s, gain_db)] tiling the film: the acts, with
    each breath window cut in over them (a silent act or window is
    -120 dB)."""
    segs = [(float(a["start_s"]), float(a["end_s"]),
             -120.0 if a.get("silent") else float(a.get("gain_db", 0.0)))
            for a in acts["acts"]]
    for b in acts.get("breaths") or []:
        b0, b1 = float(b["start_s"]), float(b["end_s"])
        g = -120.0 if b.get("silent") else float(
            b.get("gain_db", BREATH_MAX_DB))
        cut = []
        for st, en, gg in segs:
            if en <= b0 or st >= b1:
                cut.append((st, en, gg))
                continue
            if st < b0:
                cut.append((st, b0, gg))
            if en > b1:
                cut.append((b1, en, gg))
        cut.append((b0, b1, g))
        segs = sorted(cut)
    return segs


def act_envelope(acts: dict) -> list:
    """Piecewise-linear gain breakpoints [(t, linear gain)]: each
    segment holds its gain, and every change ramps linearly over
    ACT_RAMP_S centred on the boundary."""
    segs = act_segments(acts)
    half = ACT_RAMP_S / 2.0
    pts = [(segs[0][0], 10 ** (segs[0][2] / 20.0))]
    for (s0, e0, g0), (s1, _e1, g1) in zip(segs, segs[1:]):
        if abs(g0 - g1) < 1e-9:
            continue
        a = max(s0, e0 - half)
        b = min(s1 + half, _e1)
        pts.append((a, 10 ** (g0 / 20.0)))
        pts.append((b, 10 ** (g1 / 20.0)))
    pts.append((segs[-1][1], 10 ** (segs[-1][2] / 20.0)))
    return pts


def act_gain_filter(acts: dict) -> tuple:
    """(ffmpeg volume filter, extra windows the level/balance
    measurements exclude: every breath and every act ramp)."""
    pts = act_envelope(acts)
    terms = []
    for (t0, l0), (t1, l1) in zip(pts, pts[1:]):
        if t1 - t0 <= 1e-9:
            continue
        slope = (l1 - l0) / (t1 - t0)
        terms.append(f"gte(t,{t0:.3f})*lt(t,{t1:.3f})*"
                     f"({l0:.6f}+{slope:.6f}*(t-{t0:.3f}))")
    terms.append(f"gte(t,{pts[-1][0]:.3f})*{pts[-1][1]:.6f}")
    expr = "+".join(terms)
    windows = []
    for st, en, g in act_segments(acts):
        if g <= BREATH_MAX_DB + 1e-9:
            windows.append([round(st, 6), round(en, 6)])
    for (t0, l0), (t1, l1) in zip(pts, pts[1:]):
        if abs(l1 - l0) > 1e-9:
            windows.append([round(t0, 6), round(t1, 6)])
    return f"volume='{expr}':eval=frame", windows


def closing_breath_start(acts: dict):
    """Start of the closing breath act (the bed is low or silent
    from there by design), or None."""
    seq = (acts or {}).get("acts") or []
    if seq and seq[-1].get("role") == "breath":
        return float(seq[-1]["start_s"])
    return None


# SFX (broadcast standard, owner order 2026-12-31): the chapter-cut
# slap/shutter is gone from the format; a sound effect is allowed only
# as a subtle, motivated UI or scene cue declared on the mix record:
# {at_s, kind, motivation: ui|scene, reason, level_db_under_narration}.
SFX_MOTIVATIONS = ("ui", "scene")
SFX_MIN_UNDER_NARRATION_DB = 12.0
SFX_CUT_CLEARANCE_S = 0.5
#: Kinds that are never a motivated cue (the repetitive chapter-cut
#: slap/shutter class and the banned horn).
SFX_REFUSED_KINDS = ("slap", "shutter", "whoosh", "swoosh", "impact",
                     "hit", "riser", "stinger", "sting", "horn",
                     "boom", "braam")


def check_sfx_cues(cues, chapter_cuts=()) -> list:
    """Problems with declared SFX cues; [] when every cue is a subtle,
    motivated UI/scene sound away from the chapter cuts."""
    out = []
    for i, c in enumerate(cues or []):
        if not isinstance(c, dict):
            out.append(f"sfx cue {i} must be an object")
            continue
        kind = str(c.get("kind") or "").lower()
        if not kind or any(k in kind for k in SFX_REFUSED_KINDS):
            out.append(f"sfx cue {i} kind {kind!r} is the chapter-cut "
                       f"slap/shutter class — not a motivated cue")
        if c.get("motivation") not in SFX_MOTIVATIONS:
            out.append(f"sfx cue {i} needs motivation ui | scene")
        if not str(c.get("reason") or "").strip():
            out.append(f"sfx cue {i} needs the on-screen action it "
                       f"follows (reason)")
        lvl = c.get("level_db_under_narration")
        if not isinstance(lvl, (int, float)) \
                or lvl < SFX_MIN_UNDER_NARRATION_DB:
            out.append(f"sfx cue {i} sits {lvl} dB under the narration "
                       f"— subtle is >= {SFX_MIN_UNDER_NARRATION_DB} dB")
        at = c.get("at_s")
        if not isinstance(at, (int, float)):
            out.append(f"sfx cue {i} needs at_s")
        elif any(abs(at - t) < SFX_CUT_CLEARANCE_S for t in chapter_cuts):
            out.append(f"sfx cue {i} at {at}s lands on a chapter cut — "
                       f"no sound marks a chapter cut")
    return out


def build_bed(episode: str, duration_s: float, out,
              bank: Path = DEFAULT_BANK, fetch: bool = True,
              acts: dict = None, require_acts: bool = False) -> dict:
    """Produce the bed stem covering the WHOLE film: rotation
    tracks (each hash-verified) laid end to end with an
    equal-power crossfade between them until the film
    duration is covered, faded in at the head and out at
    the tail. The produced file is probed; a bed shorter
    than the film, or silent in the second before its
    fade-out opens (a silent tail that is not the fade),
    refuses and is deleted. Levels are untouched — the mix
    sets the REL -21.0 dB recipe (deliverable-spec
    music.approved_gap_rel_db) from `bed_body_rms_db`,
    measured outside every fade window."""
    import re as _re
    import subprocess
    _check_edge_constants()
    if not episode or not episode.strip():
        raise MusicBedError("an episode id is required")
    if not isinstance(duration_s, (int, float)) or duration_s <= 0:
        raise MusicBedError(f"film duration {duration_s!r} is not positive")
    shortest = FADE_IN_S + PRE_FADE_CHECK_S + FADE_OUT_S
    if duration_s <= shortest:
        raise MusicBedError(
            f"film duration {duration_s}s is too short for the "
            f"bed edges (fade-in {FADE_IN_S:.3f}s + "
            f"{PRE_FADE_CHECK_S}s body + fade-out {FADE_OUT_S}s)")
    if require_acts:
        require_act_plan(episode, acts)
    if acts is not None:
        problems = check_acts(acts, duration_s)
        if problems:
            raise MusicBedError("music act plan refused: "
                                + "; ".join(problems))
    out = Path(out)
    registry = _registry(bank)
    order = rotation_order(episode, bank)
    # the seeded pick goes through pick_track (its own
    # verification + record); every rotation track after it
    # is verified the same way before it is used
    pick_track(episode, bank, fetch=fetch)
    paths, digests, durations = {}, {}, {}

    def duration_of(name):
        """Verify a track the first time the timeline uses
        it, then probe its duration."""
        if name not in paths:
            paths[name], digests[name] = _verified_track_path(
                name, bank, registry, fetch)
            durations[name] = _probe_duration(paths[name])
        dur = durations[name]
        if not dur or dur <= 0:
            raise MusicBedError(
                f"bank track duration unreadable: {name}")
        return dur

    segments = plan_segments(order, duration_of, duration_s)
    for seg in segments:
        seg["track_sha256"] = digests[seg["track_file"]]
        seg["path"] = str(paths[seg["track_file"]])
    windows = fade_windows(segments, duration_s)
    out.parent.mkdir(parents=True, exist_ok=True)
    inputs, filters = [], []
    for k, seg in enumerate(segments):
        inputs += ["-i", seg["path"]]
        filters.append(
            f"[{k}:a]atrim=0:{seg['take_s']},asetpts=PTS-STARTPTS,"
            f"aformat=sample_fmts=fltp:sample_rates=48000:"
            f"channel_layouts=stereo[a{k}]")
    current = "[a0]"
    for k in range(1, len(segments)):
        filters.append(
            f"{current}[a{k}]acrossfade=d={CROSSFADE_S}:"
            f"c1=qsin:c2=qsin[x{k}]")
        current = f"[x{k}]"
    fade_out_start = duration_s - FADE_OUT_S
    act_chain = ""
    if acts is not None:
        act_filter, act_windows = act_gain_filter(acts)
        act_chain = act_filter + ","
        windows = windows + act_windows
    filters.append(
        f"{current}{act_chain}afade=t=in:st=0:d={FADE_IN_S:.6f},"
        f"afade=t=out:st={fade_out_start:.6f}:d={FADE_OUT_S},"
        # mp3 decoders deliver a few ms less than the probed
        # duration per track; the pad lands inside the
        # completed fade-out, so the stem is exactly the film
        f"apad=whole_dur={duration_s:.6f}[bed]")
    cmd = ["ffmpeg", "-y", *inputs, "-filter_complex",
           ";".join(filters), "-map", "[bed]",
           "-t", str(duration_s), "-ar", "48000",
           "-c:a", "pcm_s16le", str(out)]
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
    # Silent-tail check on the produced bytes, moved off the
    # fade: the second BEFORE the fade-out window opens must
    # carry signal (the fade-out itself decays by design).
    check_start = max(0.0, fade_out_start - PRE_FADE_CHECK_S)
    breath0 = closing_breath_start(acts)
    if breath0 is not None:
        # The closing breath is low or silent by design: the bed's
        # coverage is proven in the second before the breath opens.
        check_start = max(0.0, min(check_start,
                                   breath0 - ACT_RAMP_S / 2.0
                                   - PRE_FADE_CHECK_S))
    tail = subprocess.run(
        ["ffmpeg", "-ss", f"{check_start:.6f}",
         "-t", f"{PRE_FADE_CHECK_S:.6f}",
         "-i", str(out), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True)
    peak = _re.search(r"max_volume:\s*(-?[\d.]+|-inf) dB",
                      tail.stderr)
    if peak is None or peak.group(1) == "-inf" \
            or float(peak.group(1)) < SILENCE_FLOOR_DB:
        out.unlink(missing_ok=True)
        raise MusicBedError(
            "produced bed is silent in the second before its "
            "fade-out — the bed must cover the whole film")
    level = body_level_db(out, windows, duration_s)
    return {"episode": episode.strip(),
            "film_duration_s": duration_s,
            "bed_path": str(out),
            "bed_sha256": _sha256(out),
            "bed_duration_s": produced,
            "edges": {"fade_in_frames": FADE_IN_FRAMES,
                      "film_fps": FILM_FPS,
                      "fade_in_s": round(FADE_IN_S, 6),
                      "crossfade_s": CROSSFADE_S,
                      "crossfade_curve": "qsin (equal power)",
                      "fade_out_s": FADE_OUT_S},
            "fade_windows": windows,
            "acts": acts,
            "bed_body_rms_db": round(level, 2),
            "level_window": ("pooled RMS outside fade_windows "
                             "(head fade-in, crossfades, tail "
                             "fade-out); measured before the "
                             "fade-out window opens"),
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
    ap.add_argument("--acts", default=None,
                    help="music act plan JSON (hook/build/tension/"
                         "breath + casualty windows; required from "
                         f"E{ACTS_FROM_EPISODE})")
    args = ap.parse_args()
    bank = Path(args.bank) if args.bank else DEFAULT_BANK
    try:
        if args.build_bed:
            if not args.duration:
                print("music_bed FAIL: --build-bed needs --duration",
                      file=sys.stderr)
                return 2
            acts = json.loads(Path(args.acts).read_text(
                encoding="utf-8")) if args.acts else None
            record = build_bed(args.episode, args.duration,
                               args.build_bed, bank,
                               fetch=not args.no_fetch, acts=acts,
                               require_acts=True)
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
