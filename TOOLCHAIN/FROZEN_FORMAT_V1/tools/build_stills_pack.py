#!/usr/bin/env python3
"""FROZEN FORMAT v1 — stills pack builder (early-detection layer,
owner decision 2026-11-23; stage rules D14/F8).

Assembles the cold stills-review pack: contact sheets of ALL
shots' probe stills (one row per shot, the shot's spoken lines
printed under its frames, in the contact_sheets.py visual
language) plus the muted-viewer probe questions. For each
key frame (a NumberCard's held final, a MapShot's completed
route, a chart's completed frame) the question asks what
figure/route/result the reviewer reads with the sound off, and
the expected reading is extracted from the manifest/shotlist
data, so a mismatch is a finding, not an opinion.

Reviewer handoff (CR, PR #8 review 6425046859): the questions
file is generation-specific (questions-<digest>.json), never a
fixed name a stale previous generation could answer to. The
reviewer resolves it from the SAME pack.json as the sheets —
pack.json's questions_file — and verifies its bytes against
pack.json's questions_sha256 before opening it
(resolve_questions_file below does exactly that and refuses a
missing, escaping or digest-mismatched file). Opening a
questions.json found beside the pack proves nothing about
which generation's questions were answered.

A shot with no still FAILS the build: a pack that silently omits
shots is worse than no pack, because the stills_review record
hashes this pack and the review is only as complete as it is.

The gate (episode_state.py) binds the record's pack_sha256 to
the pack.json file written here; pack.json in turn lists every
sheet's SHA-256 and the questions file's SHA-256, so a swapped
sheet or edited question breaks the chain.

Stills naming: files in --stills-dir named <shot_id>.<ext> or
<shot_id>__<label>.<ext> (the check_render.py probe convention);
the key still is the one whose label contains final/hold/end,
else the shot's last still in name order.

Usage:
  python3 tools/build_stills_pack.py --stills-dir DIR \
      --manifest M.json --shotlist S.json --cues C.json --out DIR
Exit 0 on success; 1 when any shot lacks a still or an input is
unreadable.
"""
import argparse
import contextlib
import fcntl
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple, Optional

from PIL import Image, ImageDraw, ImageFont

SHEET_W = 1920
MARGIN = 24
HEADER_H = 64

# Stills draw_sheet could not open (v2.11, Class M1, F-45);
# main() turns a non-empty list into an INCOMPLETE exit.
_UNOPENABLE = []
ROW_TITLE_H = 34
THUMB_W = 440
THUMB_H = 248
STRIP_H = 72
ROW_GAP = 24
BG = (16, 15, 13)
PANEL = (26, 24, 20)
INK = (232, 224, 205)
MUTED = (168, 158, 138)
GOLD = (201, 162, 75)
EXTS = (".png", ".jpg", ".jpeg", ".webp")
CHART_TEMPLATES = {
    "MoneyFlow", "WaterfallChart", "SlopeChart", "AreaCompare",
    "ShareDonut", "TimeBreakdown", "UnitGrid", "BarChart",
    "LineChart", "DualLineChart", "TimelineChart", "AnimatedLineChart",
}
# The NumberCard family (round-3 P11): the stills-pack
# probe dispatches on the family, as the validator does
# (validate_shotlist.NUMBERCARD_TEMPLATES) — the literal
# name let every NumberCard2 card skip the probe question
# that asks the cold reviewer what amount the card shows.
NUMBERCARD_TEMPLATES = frozenset({"NumberCard", "NumberCard2"})
KEY_LABEL_HINTS = ("final", "hold", "end")


class StillProbe(NamedTuple):
    """One probe still a consumer judges.

    label/path identify the image. timestamp_s and
    frame_in_shot are the extracted film frame's ACTUAL
    coordinate (film packs only; None for pre-render
    stills, whose frame is the caller's convention):
    timestamp_s is the frame's PTS in film seconds and
    frame_in_shot its shot-relative frame index. A
    consumer projecting geometry at the probe (the face
    layer's camera transform) must use frame_in_shot, not
    a fixed start/mid/last guess — the final probe sits
    13 frames before the shot end, a clamped start/mid
    probe wherever the clamp put it (CR, PR #8 review
    6425046859)."""
    label: str
    path: Path
    timestamp_s: Optional[float] = None
    frame_in_shot: Optional[int] = None


def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(
            f"/usr/share/fonts/truetype/dejavu/{name}", size)
    except OSError:
        return ImageFont.load_default(size=size)


F_TITLE = font(26, bold=True)
F_ROW = font(21, bold=True)
F_BODY = font(20)
F_SMALL = font(17)


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def wrap(draw, text, fnt, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


_LABEL_RANKS = (("start", 0), ("early", 1), ("mid", 2),
                ("band", 3), ("path", 3), ("draw", 3))


def _still_rank(label):
    """Chronological rank of a probe label (stability build,
    2026-11-24, hardening (d)): probes print in the order they
    happen in the shot — start, early, mid, band/path/draw —
    and the held-final probe (final/hold/end) always LAST, so a
    sheet reads as the shot's timeline, not as a name sort that
    put 'final' before 'mid' before 'start'."""
    low = label.lower()
    if any(h in low for h in KEY_LABEL_HINTS):
        return 9
    for name, rank in _LABEL_RANKS:
        if name in low:
            return rank
    return 4


def shot_stills(stills_dir: Path, shot_ids):
    """shot_id -> [StillProbe] using the probe naming rules,
    ordered chronologically (held-final last). Pre-render
    stills carry no film coordinate (timestamp_s and
    frame_in_shot are None)."""
    by_id = {}
    files = [p for p in sorted(stills_dir.iterdir())
             if p.is_file() and p.suffix.lower() in EXTS]
    # Opus PR8 dedupe: each file belongs to ONE shot, the
    # longest matching shot_id — a prefix shot must not also
    # claim another shot's still.
    for p in files:
        stem = p.name[: -len(p.suffix)]
        matches = [sid for sid in shot_ids
                   if stem == sid or (
                       stem.startswith(sid)
                       and len(stem) > len(sid)
                       and not stem[len(sid)].isalnum())]
        if not matches:
            continue
        sid = max(matches, key=len)
        label = "" if stem == sid else \
            stem[len(sid):].lstrip("_- ")
        by_id.setdefault(sid, []).append(StillProbe(label, p))
    for sid in by_id:
        by_id[sid].sort(
            key=lambda pr: (_still_rank(pr.label),
                            pr.path.name))
    return by_id


def key_still_entry(stills):
    """The key probe (final/hold/end label, else last)."""
    for hint in KEY_LABEL_HINTS:
        for probe in stills:
            if hint in probe.label.lower():
                return probe
    return stills[-1]


def key_still(stills):
    return key_still_entry(stills).path


def cue_texts(cues):
    """Cue id -> spoken text, in either cue-file dialect
    (stability build, hardening (d)): the validator dialect
    {spans: [{id, text}]} and the episode-build dialect
    {sentences: [{id, text}]}. The pack used to read only
    'sentences', so packs built from validator-dialect inputs
    printed an empty SAYS line under every row."""
    out = {}
    for s in cues.get("spans", []) or []:
        if s.get("id"):
            out[s["id"]] = s.get("text", "")
    for s in cues.get("sentences", []) or []:
        if s.get("id"):
            out.setdefault(s["id"], s.get("text", ""))
    return out


def shot_sentence_ids(shot):
    nar = shot.get("narration") or {}
    ids = nar.get("cue_ids") or ([nar["cue_id"]] if nar.get("cue_id")
                                 else [])
    return ids or shot.get("narration_sentence_ids", [])


def shot_window_s(shot, fps):
    """(start, end) in seconds, in either shotlist dialect:
    start/end seconds (validator dialect) or start_frame/
    end_frame (episode-build dialect). The pack used to read
    only frames, so validator-dialect packs printed 0.0s-0.0s
    over every row."""
    if shot.get("start") is not None and shot.get("end") is not None:
        return float(shot["start"]), float(shot["end"])
    if fps is None:
        raise ValueError(
            "frame-dialect shot window but manifest env.fps "
            "is missing or invalid; refusing to guess")
    return (shot.get("start_frame", 0) / fps,
            shot.get("end_frame", 0) / fps)


def manifest_fps(manifest):
    """The manifest's declared fps as a positive float, or
    None when absent/invalid. No silent default: the
    post-render pack converts shot frames to film seconds,
    so a missing value must stop the run, not become 30."""
    fps = (manifest.get("env") or {}).get("fps")
    if isinstance(fps, bool) or not isinstance(fps, (int, float)):
        return None
    fps = float(fps)
    return fps if math.isfinite(fps) and fps > 0 else None


def measured_film_fps(path):
    """The film file's own frame rate, or None when it
    cannot be measured. avg_frame_rate is the authority
    (as in final_gates); some muxes report it as 0/0 while
    r_frame_rate carries the rate, so fall back to that."""
    for field in ("avg_frame_rate", "r_frame_rate"):
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", f"stream={field}",
             "-of", "csv=p=0", str(path)],
            capture_output=True, text=True)
        if r.returncode != 0:
            continue
        try:
            num, _, den = (r.stdout or "").strip().partition("/")
            fps = float(num) / float(den or 1)
        except (TypeError, ValueError, ZeroDivisionError):
            continue
        if math.isfinite(fps) and fps > 0:
            return fps
    return None


def measured_film_timeline(path, fps):
    """Decoded-video coverage end (seconds) of the film's
    v:0 stream, verified frame by frame; raises
    ValueError when coverage cannot be established or the
    frame timing is off the constant grid probe
    coordinates assume (CR, PR #8 review 6426069946).

    probe_coordinate derives a probe's timestamp_s /
    frame_in_shot from the seek time and the average fps,
    never from the frame ffmpeg decoded: a film whose
    average rate matches but with a frame moved across a
    seek point would record coordinates naming different
    pixels than the PNG shows, and a shot window running
    past the decoded video (a 9.8 s film under a 10 s
    shot) satisfied all three probes while the sheet
    claimed the full window. final_gates' media leg
    rejects off-grid timestamps, but the standalone pack
    builder never invoked it.

    So measure the packet timestamps of the SAME stream
    extraction maps (v:0), sorted into presentation
    order, and require the constant grid the coordinates
    are computed on: frame i presents at i/fps (within a
    quarter period, final_gates' tolerance — mux
    timestamp quantization is far inside it) and, when
    the container reports a frame duration, lasts
    1/fps (within the same tolerance; a held or dropped
    frame is off-grid timing, not coverage). Coverage
    ends at the last frame's presentation time plus its
    duration (1/fps when unreported). Anything
    unmeasurable raises: absence of coverage evidence is
    a failure, never a pass."""
    period = 1.0 / fps
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "packet=pts_time,duration_time",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True)
    frames = []
    if r.returncode == 0:
        for line in (r.stdout or "").splitlines():
            parts = line.strip().split(",")
            try:
                pts = float(parts[0])
            except (IndexError, ValueError):
                continue
            if not math.isfinite(pts):
                continue
            dur = None
            if len(parts) > 1:
                try:
                    dur = float(parts[1])
                except ValueError:
                    dur = None
            if dur is not None and not (
                    math.isfinite(dur) and dur > 0):
                dur = None
            frames.append((pts, dur))
    if not frames:
        raise ValueError(
            "the decoded-video coverage of --film cannot "
            "be established (no v:0 frame timestamps "
            "probed); refusing to publish a pack whose "
            "shot windows are unverified against the film")
    frames.sort(key=lambda f: f[0])
    for i, (pts, dur) in enumerate(frames):
        if abs(pts - i * period) > period / 4:
            raise ValueError(
                f"film frame {i} presents at {pts:.6f}s, "
                f"off the constant {fps:g} fps frame grid "
                f"({i * period:.6f}s) by more than a "
                f"quarter period — probe coordinates "
                f"derived from seek time and average fps "
                f"would not name the decoded frames; "
                f"refusing to extract")
        if dur is not None and abs(dur - period) \
                > period / 4:
            raise ValueError(
                f"film frame {i} lasts {dur:.6f}s, off "
                f"the constant {fps:g} fps frame grid "
                f"({period:.6f}s) by more than a quarter "
                f"period — a held or dropped frame is "
                f"off-grid timing, not decoded coverage; "
                f"refusing to extract")
    last_pts, last_dur = frames[-1]
    return last_pts + (last_dur or period)


def sample_times(a0, b0, fps):
    """(label, t) probe times for one shot, every t inside
    [a0, b0) and every extracted frame from inside the
    shot. The nominal probes (start+12f, mid, end-13f)
    fall outside a shot shorter than ~25 frames — its
    start probe lands in the NEXT shot and its final probe
    in the previous one — so clamp each probe into the
    shot. The clamp ceiling is b0 - 1/fps, not b0: ffmpeg
    input-seek returns the first frame starting at or
    after t, so a probe in the shot's last frame interval
    (b0 - 1/fps, b0) still grabs the next shot's first
    frame. A window shorter than one film frame has no
    probe that can guarantee an in-shot frame, so it
    raises instead of sampling a neighbour."""
    lo, hi = max(0.0, a0), b0 - 1 / fps
    # A one-frame window is valid: its sole frame is every
    # probe. Float subtraction can put hi a hair below lo
    # for frame-dialect bounds (f/fps vs (f+1)/fps - 1/fps),
    # so tolerate that epsilon; a truly shorter window
    # still raises.
    if hi < lo - 1e-9:
        raise ValueError(
            f"shot window [{a0}, {b0}) is shorter than one "
            f"film frame at {fps:g} fps")
    hi = max(hi, lo)
    probes = [(lab, min(max(t, lo), hi)) for lab, t in
              (("start", a0 + 12 / fps), ("mid", (a0 + b0) / 2),
               ("final", b0 - 13 / fps))]
    if not (probes[0][1] <= probes[1][1] <= probes[2][1]):
        # Short shot: the nominal start/final offsets cross.
        # Spread the probes chronologically over the frames
        # that exist, final on the latest eligible frame.
        probes = [("start", lo), ("mid", (lo + hi) / 2),
                  ("final", hi)]
    return probes


def seek_arg(t):
    """ffmpeg -ss argument for probe time t, floored to
    microseconds (CR8 one-frame probe): formatting t with
    %.6f ROUNDS, so a frame-boundary probe (2/30 s) became
    0.066667 — past frame 2's PTS, where at-or-after seek
    semantics would return frame 3 under frame 2's shot id.
    Flooring keeps seek <= the intended frame's PTS and
    still far past the previous frame's. A negative t
    (never produced by sample_times, which clamps probes
    to >= 0) clamps to 0 rather than handing ffmpeg a
    negative seek."""
    return f"{math.floor(max(0.0, t) * 1e6) / 1e6:.6f}"


def probe_coordinate(t, shot_start, fps):
    """(timestamp_s, frame_in_shot) of the film frame an
    extraction at probe time t actually returns.

    ffmpeg input-seek returns the first frame starting at
    or after the seek argument, and seek_arg floors t to
    microseconds, so the returned frame is the first film
    frame with PTS >= seek_arg(t) — frame index
    ceil(seek_arg(t) * fps), up to float noise at an exact
    frame boundary. timestamp_s is that frame's PTS;
    frame_in_shot is its shot-relative frame index (the
    frame interval containing it, counted from the shot
    start). A ten-second shot at 30 fps: the final probe
    (t = end - 13/30) is frame 287, not the last frame
    299 a fixed-coordinate consumer used to project."""
    seek = math.floor(max(0.0, t) * 1e6) / 1e6
    frame = math.ceil(seek * fps - 1e-6)
    timestamp_s = frame / fps
    frame_in_shot = math.floor(
        (timestamp_s - shot_start) * fps + 1e-6)
    return timestamp_s, frame_in_shot


def pack_stills_problems(pack, actual_by_name):
    """[] when the stills a consumer is about to judge are
    exactly the stills the pack recorded (CR8): every
    shots_detail stills_sha256 entry present with matching
    hash, no extra still the pack does not show. A pack
    without stills_sha256 is a problem, never a skip —
    absence is not a pass. actual_by_name: {name: sha256}
    of the files the consumer rescanned."""
    expected = {}
    for detail in (pack or {}).get("shots_detail") or []:
        hashes = detail.get("stills_sha256") \
            if isinstance(detail, dict) else None
        if not isinstance(hashes, dict) or not hashes:
            return [f"pack shot "
                    f"{(detail or {}).get('shot_id')!r} "
                    f"records no stills_sha256 — the pack "
                    f"cannot prove which stills it shows"]
        for name, digest in hashes.items():
            if name in expected \
                    and expected[name] != digest:
                return [f"pack records conflicting hashes "
                        f"for still {name}"]
            expected[name] = digest
    if not expected:
        return ["pack records no stills_sha256 entries"]
    problems = []
    for name in sorted(expected):
        if name not in actual_by_name:
            problems.append(
                f"still {name} in the pack is missing "
                f"from the judged stills")
        elif actual_by_name[name] != expected[name]:
            problems.append(
                f"still {name} changed after the pack "
                f"was built (pack hash "
                f"{expected[name][:12]}…, judged hash "
                f"{str(actual_by_name[name])[:12]}…)")
    for name in sorted(actual_by_name):
        if name not in expected:
            problems.append(
                f"still {name} would be judged but the "
                f"pack does not show it")
    return problems


def film_stills_by_shot(pack, pack_dir):
    """shot_id -> [StillProbe] for a film pack, built from
    the pack's own shots_detail (CR8 review): the frames a
    consumer judges in film mode are the film frames the
    pack references under pack_dir/film-stills, never a
    rescan of the caller's --stills-dir (which can hold
    pre-render stills that differ from the film). Entry
    order is the pack's (start, mid, final); each entry
    carries the extracted frame's actual timestamp_s and
    shot-relative frame_in_shot from the pack's recorded
    probes (probe_coordinate at extraction) — consumers
    project geometry at that coordinate, never at a fixed
    start/mid/last guess. A pack that records no probes,
    probes that do not name exactly the stills it shows,
    a non-plain file name, a duplicated shot, or a
    malformed coordinate raises ValueError: the pack
    cannot prove what it shows or when in the shot."""
    by_shot = {}
    for detail in (pack or {}).get("shots_detail") or []:
        if not isinstance(detail, dict):
            continue
        sid = detail.get("shot_id")
        names = detail.get("stills") or []
        if not sid or not names:
            continue
        if sid in by_shot:
            raise ValueError(
                f"pack records shot {sid!r} twice")
        probes = detail.get("probes")
        if not isinstance(probes, list) \
                or len(probes) != len(names):
            raise ValueError(
                f"pack shot {sid!r} records no probe "
                f"coordinates for its film stills — the "
                f"frame each still shows is unproven")
        entries = []
        for name, probe in zip(names, probes):
            if not isinstance(name, str) or not name \
                    or Path(name).name != name:
                raise ValueError(
                    f"pack still name {name!r} for shot "
                    f"{sid!r} is not a plain file name")
            stem = name[: -len(Path(name).suffix)] \
                if Path(name).suffix else name
            label = stem
            prefix = f"{sid}__"
            if stem.startswith(prefix):
                label = re.sub(r"-[0-9a-f]{12}$", "",
                               stem[len(prefix):])
            if not isinstance(probe, dict) \
                    or probe.get("file") != name \
                    or probe.get("label") != label:
                raise ValueError(
                    f"pack probe record {probe!r} for shot "
                    f"{sid!r} does not name still {name!r}")
            timestamp_s = probe.get("timestamp_s")
            frame_in_shot = probe.get("frame_in_shot")
            if isinstance(timestamp_s, bool) \
                    or not isinstance(timestamp_s,
                                      (int, float)) \
                    or not math.isfinite(timestamp_s) \
                    or timestamp_s < 0 \
                    or isinstance(frame_in_shot, bool) \
                    or not isinstance(frame_in_shot, int) \
                    or frame_in_shot < 0:
                raise ValueError(
                    f"pack probe for shot {sid!r} still "
                    f"{name!r} carries no usable frame "
                    f"coordinate (timestamp_s="
                    f"{timestamp_s!r}, frame_in_shot="
                    f"{frame_in_shot!r})")
            entries.append(StillProbe(
                label,
                Path(pack_dir) / "film-stills" / name,
                float(timestamp_s), frame_in_shot))
        by_shot[sid] = entries
    return by_shot


def resolve_questions_file(pack, pack_dir):
    """The muted-probe questions file a reviewer must open
    for this pack, digest-verified.

    The generation-specific name comes from the pack's own
    questions_file (the same pack.json that names the
    sheets), never from a fixed questions.json beside the
    pack — a fresh output directory has no such file and
    an upgraded one may retain the previous generation's.
    The file must be a plain basename inside pack_dir,
    exist, and hash to the pack's questions_sha256;
    anything else raises ValueError, so a reviewer cannot
    silently answer a stale or swapped question set."""
    name = (pack or {}).get("questions_file")
    digest = (pack or {}).get("questions_sha256")
    if not isinstance(name, str) or not name \
            or Path(name).name != name:
        raise ValueError(
            f"pack questions_file {name!r} is not a plain "
            f"file name — cannot resolve the muted-probe "
            f"questions for this generation")
    if not isinstance(digest, str) \
            or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError(
            "pack records no questions_sha256 — the "
            "questions file cannot be verified")
    path = Path(pack_dir) / name
    if not path.is_file():
        raise ValueError(
            f"pack questions file {name} is missing from "
            f"{pack_dir}")
    actual = sha256_bytes(path.read_bytes())
    if actual != digest:
        raise ValueError(
            f"pack questions file {name} hashes to "
            f"{actual[:12]}…, not the pack's recorded "
            f"questions_sha256 {digest[:12]}… — a stale "
            f"or swapped question set")
    return path

def acquire_pack_reader_lock(pack_dir):
    """Shared reader lock on a published pack directory
    (CR8 review): publish() holds the exclusive lock on
    the same directory for its whole commit+prune, so a
    reader holding this lock from before it reads
    pack.json until it has finished judging the
    referenced files cannot lose them to a later publish
    — however many generations publish meanwhile, they
    wait. Returns the fd; release with
    release_pack_reader_lock. The two-generation prune
    retention remains as grace for lockless readers."""
    fd = os.open(pack_dir, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_SH)
    except BaseException:
        os.close(fd)
        raise
    return fd


def release_pack_reader_lock(fd):
    if fd is not None:
        os.close(fd)


@contextlib.contextmanager
def pack_reader_lock(pack_dir):
    fd = acquire_pack_reader_lock(pack_dir)
    try:
        yield fd
    finally:
        release_pack_reader_lock(fd)


def _pack_referenced_names(pack):
    """(sheet/questions names, film-still names) a pack
    references — the files a reader holding that pack.json
    must still find on disk."""
    top, stills = set(), set()
    if not isinstance(pack, dict):
        return top, stills
    for rec in pack.get("sheets") or []:
        if isinstance(rec, dict) \
                and isinstance(rec.get("file"), str):
            top.add(rec["file"])
    if isinstance(pack.get("questions_file"), str):
        top.add(pack["questions_file"])
    for detail in pack.get("shots_detail") or []:
        if isinstance(detail, dict):
            for name in detail.get("stills") or []:
                if isinstance(name, str):
                    stills.add(name)
    return top, stills


def publish(staging, out_dir, sheet_names, film_mode,
            questions_name, on_commit=None):
    """Move one invocation's staged pack into out_dir as
    one generation (CR8). Content files carry their hash
    in their name (sheet-00-<sha>.jpg, questions-<sha>
    .json, <sid>__<lab>-<sha>.png), so a new generation
    never overwrites a file the previous pack.json
    references; pack.json — replaced last, atomically —
    is the single commit point. A crash before it leaves
    the previous generation fully coherent; a crash after
    it leaves the new one coherent. Pruning runs only
    after the commit and keeps files referenced by the
    new pack OR the previous pack — regardless of the
    new build's film_mode, so a pre-render publish never
    deletes the previous film pack's frames out from
    under its readers — so retention is bounded at two
    generations for lockless readers. The writer lock
    serializes publishers and excludes readers holding
    acquire_pack_reader_lock, who keep their generation
    for their whole read window.

    Commit acknowledgment (CR, PR #8 review 6425046859):
    the generation digest is computed from the staged
    pack.json bytes and handed to on_commit immediately
    after the commit rename, BEFORE pruning — a caller
    waiting on that digest (still_preflight's exact-
    generation check) is never stranded by cleanup. A
    prune failure after the commit likewise cannot
    unpublish or strand the committed pack: it is
    collected into the returned prune_errors and the
    stale files simply survive to the next publish's
    prune. An acknowledgment failure is likewise not a
    publication failure (CR, PR #8 review 6426069946):
    the callback runs after pack.json has been replaced,
    so its flushed write raising (BrokenPipeError when
    the reader closed the pipe) must not skip pruning
    or raise as if nothing committed — it is collected
    into the returned notification_error, pruning still
    runs, and the committed digest is still returned.
    Returns {"pack_sha256", "committed": True,
    "prune_errors": [...], "notification_error": None
    or str} — committed-but-uncleaned/unacknowledged is
    a reported state, distinct from unpublished (which
    raises before the rename and acknowledges nothing).
    questions_name is required: the generation-specific
    name, never a fixed questions.json default."""
    fd = os.open(out_dir, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            old_pack = json.loads(
                (out_dir / "pack.json").read_bytes())
        except (OSError, ValueError):
            old_pack = None
        old_top, old_stills = _pack_referenced_names(
            old_pack)
        pack_bytes = (staging / "pack.json").read_bytes()
        new_pack = json.loads(pack_bytes)
        pack_sha256 = sha256_bytes(pack_bytes)
        new_top, new_stills = _pack_referenced_names(
            new_pack)
        if film_mode:
            dest = out_dir / "film-stills"
            dest.mkdir(exist_ok=True)
            for p in sorted((staging / "film-stills").iterdir()):
                os.replace(p, dest / p.name)
        for name in sheet_names:
            os.replace(staging / name, out_dir / name)
        os.replace(staging / questions_name,
                   out_dir / questions_name)
        # Commit point: everything the new pack references
        # is already in place under immutable names.
        os.replace(staging / "pack.json", out_dir / "pack.json")
        # Acknowledge the committed generation before any
        # cleanup runs (see docstring). The pack is
        # already committed at this point: a notification
        # failure is recorded, never raised as a failed
        # publication, and pruning still runs.
        notification_error = None
        if on_commit is not None:
            try:
                on_commit(pack_sha256)
            except Exception as exc:
                notification_error = \
                    f"{type(exc).__name__}: {exc}"
        # Prune only after the commit, keeping the previous
        # generation's referenced files for in-flight
        # readers (CR8 review): keep is new | previous
        # whatever the new build's film_mode — a pre-render
        # publish must not delete the previous film pack's
        # frames. Only frames referenced by neither pack
        # (stale leftovers) are removed. Failures here are
        # cleanup debt, not a failed publish.
        prune_errors = []
        try:
            dest = out_dir / "film-stills"
            if dest.is_dir():
                keep = new_stills | old_stills
                for p in dest.iterdir():
                    if p.name not in keep and (p.is_file()
                                               or p.is_symlink()):
                        try:
                            p.unlink()
                        except OSError as exc:
                            prune_errors.append(
                                f"{p.name}: {exc}")
            keep_top = new_top | old_top
            for p in out_dir.iterdir():
                if p.name in keep_top or not p.is_file():
                    continue
                if re.fullmatch(
                        r"sheet-\d+(?:-[0-9a-f]+)?\.jpg",
                        p.name) \
                        or re.fullmatch(
                            r"questions(?:-[0-9a-f]+)?\.json",
                            p.name):
                    try:
                        p.unlink()
                    except OSError as exc:
                        prune_errors.append(
                            f"{p.name}: {exc}")
        except OSError as exc:
            prune_errors.append(str(exc))
        return {"pack_sha256": pack_sha256,
                "committed": True,
                "prune_errors": prune_errors,
                "notification_error": notification_error}
    finally:
        os.close(fd)

def texts_of(manifest_shot):
    return {el["id"]: el.get("text", "")
            for el in manifest_shot.get("elements", [])
            if el.get("kind") in ("text", "credit")}


def build_questions(manifest, shotlist, cues, stills_by_shot):
    sentences = cue_texts(cues)
    man = {s["shot_id"]: s for s in manifest.get("shots", [])}
    questions = []
    for shot in shotlist.get("shots", []):
        sid = shot["shot_id"]
        template = shot.get("template", "")
        mshot = man.get(sid, {})
        texts = texts_of(mshot)
        key = key_still(stills_by_shot[sid]).name
        if template in NUMBERCARD_TEMPLATES:
            amount = next((t for i, t in texts.items()
                           if i.endswith(":value")), "")
            line = next((t for i, t in texts.items()
                         if i.endswith(":value-label")), "")
            questions.append({
                "qid": f"Q-{sid}", "shot_id": sid,
                "template": template, "key_still": key,
                "question": (
                    "The number card has finished counting. What "
                    "amount does the card show, and what does the "
                    "line under the amount say?"),
                "expected": {"amount": amount, "line": line}})
        elif template == "MapShot":
            title = next((t for i, t in texts.items()
                          if i.endswith(":label")), "")
            lines = [sentences.get(i, "") for i in
                     shot_sentence_ids(shot)]
            questions.append({
                "qid": f"Q-{sid}", "shot_id": sid,
                "template": template, "key_still": key,
                "question": (
                    "The map's line has finished drawing. "
                    "Describe the route it draws: where does it "
                    "start, where does it end, and does it travel "
                    "over land or by sea? What does the map's "
                    "title say?"),
                "expected": {"title": title,
                             "narration": [t for t in lines if t]}})
        elif template in CHART_TEMPLATES:
            title = next((t for i, t in texts.items()
                          if i.endswith(":title")), "")
            if not title:
                title = ((shot.get("props") or {}).get("title")
                         or {}).get("text", "")
            values = [t for i, t in texts.items()
                      if ":seg-" in i or i.endswith(":total")]
            expected = {"title": title, "values": values}
            if template == "ShareDonut":
                # Stability build, hardening (d): the donut's
                # readings live in its legend + centre total,
                # whose manifest elements carry neither ':seg-'
                # nor ':total' ids — the extractor read nothing
                # and E7's Q-E7_48 expected came out EMPTY. The
                # shotlist props are the data of record: segment
                # label + valueText pairs and the centre total.
                chart = (shot.get("props") or {}).get("chart") or {}
                segs = chart.get("segments") or []
                if segs:
                    expected["values"] = [
                        f"{sg.get('label', '')} "
                        f"{sg.get('valueText', '')}".strip()
                        for sg in segs]
                total = chart.get("total") or {}
                if total:
                    expected["total"] = (
                        f"{total.get('label', '')} "
                        f"{total.get('valueText', '')}".strip())
            questions.append({
                "qid": f"Q-{sid}", "shot_id": sid,
                "template": template, "key_still": key,
                "question": (
                    "The chart is complete. What does its title "
                    "say, and what values does it show?"),
                "expected": expected})
    return questions


def draw_sheet(rows, out_path, header):
    height = HEADER_H + sum(r[3] for r in rows) + MARGIN
    img = Image.new("RGB", (SHEET_W, height), BG)
    d = ImageDraw.Draw(img)
    d.text((MARGIN, 18), header, font=F_TITLE, fill=GOLD)
    y = HEADER_H
    for sid, template, span, row_h, stills, says in rows:
        d.rectangle([MARGIN, y, SHEET_W - MARGIN, y + row_h - 8],
                    fill=PANEL)
        d.text((MARGIN + 14, y + 6),
               f"{sid} — {template} — {span}",
               font=F_ROW, fill=INK)
        x = MARGIN + 14
        ty = y + ROW_TITLE_H
        for probe in stills:
            p = probe.path
            try:
                im = Image.open(p).convert("RGB")
            except Exception:
                # v2.11 (Class M1, F-45): a still that cannot
                # be opened used to vanish from the sheet
                # silently — the pack then bound a review of
                # fewer frames than the episode has. Record
                # it; main() reports the build INCOMPLETE.
                _UNOPENABLE.append(str(p))
                continue
            im.thumbnail((THUMB_W, THUMB_H))
            img.paste(im, (x, ty))
            x += THUMB_W + 14
            if x + THUMB_W > SHEET_W - MARGIN:
                break
        sy = ty + THUMB_H + 6
        for line in wrap(d, "SAYS: " + says, F_BODY,
                         SHEET_W - 2 * MARGIN - 28)[:3]:
            d.text((MARGIN + 14, sy), line, font=F_BODY, fill=MUTED)
            sy += 24
        y += row_h
    img.save(out_path, quality=90)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills-dir", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--shotlist", required=True)
    ap.add_argument("--cues", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--film", default=None,
                    help="final film file (post-render pack): its "
                         "bytes are hashed here into "
                         "inputs.film_sha256, never declared")
    args = ap.parse_args()

    stills_dir = Path(args.stills_dir)
    out_dir = Path(args.out)
    try:
        manifest_raw = Path(args.manifest).read_bytes()
        shotlist_raw = Path(args.shotlist).read_bytes()
        manifest = json.loads(manifest_raw)
        shotlist = json.loads(shotlist_raw)
        cues_raw = Path(args.cues).read_bytes()
        cues = json.loads(cues_raw)
        film_sha256 = None  # hashed from the snapshot below
    except (OSError, ValueError) as exc:
        print(f"build_stills_pack: cannot read inputs: {exc}")
        return 1
    if not stills_dir.is_dir():
        print(f"build_stills_pack: stills dir missing: {stills_dir}")
        return 1

    shots = shotlist.get("shots", [])
    ids = [s["shot_id"] for s in shots]
    if len(set(ids)) != len(ids):
        dup = sorted({i for i in ids if ids.count(i) > 1})
        print("build_stills_pack: FAIL — duplicate "
              f"shot_id(s) in shotlist: {', '.join(dup)}")
        return 1
    if args.film:
        # Post-render pack (CR27): the reviewed stills ARE
        # frames of --film, extracted here (start+12f, mid,
        # end-13f, clamped inside the shot); --stills-dir is
        # not trusted to match it. Shot frames become film
        # seconds at the film's MEASURED rate: the manifest
        # must declare an fps and the film must agree with
        # it (final_gates' 0.01 tolerance), else the probes
        # would silently land in neighbouring shots.
        declared = manifest_fps(manifest)
        if declared is None:
            print("build_stills_pack: FAIL — manifest env.fps "
                  "is missing or invalid; refusing to guess "
                  "the film frame rate")
            return 1
        fps = measured_film_fps(args.film)
        if fps is None:
            print("build_stills_pack: FAIL — cannot measure "
                  "the frame rate of --film")
            return 1
        if abs(fps - declared) > 0.01:
            print(f"build_stills_pack: FAIL — film fps "
                  f"{fps:.3f} != manifest fps {declared:g}; "
                  f"refusing to extract at either rate")
            return 1
    else:
        # Pre-render pack: fps only labels frame-dialect
        # shot windows; no film exists to measure yet.
        # Never guess it: seconds-dialect windows need no
        # fps, frame-dialect windows fail in shot_window_s.
        fps = manifest_fps(manifest)

    # Per-invocation staging inside out_dir (same
    # filesystem, so publish is rename-only): concurrent
    # builds sharing out_dir extract and assemble apart,
    # and a failed build leaves the published pack intact.
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        staging = Path(tempfile.mkdtemp(
            prefix=".build-stills-pack-", dir=out_dir))
    except OSError as exc:
        print(f"build_stills_pack: cannot create staging "
              f"in {out_dir}: {exc}")
        return 1
    _UNOPENABLE.clear()
    try:
        film_path = args.film
        if args.film:
            # One stable film instance: snapshot the bytes
            # first, then hash, probe and extract from the
            # snapshot only. A re-render replacing --film
            # mid-run can no longer put replacement frames
            # under the original digest (or vice versa).
            snap = staging / ("film-snapshot"
                              + Path(args.film).suffix)
            try:
                shutil.copyfile(args.film, snap)
            except OSError as exc:
                print(f"build_stills_pack: FAIL — cannot "
                      f"snapshot --film: {exc}")
                return 1
            film_path = str(snap)
            h = hashlib.sha256()
            with open(snap, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(chunk)
            film_sha256 = h.hexdigest()
            fps = measured_film_fps(film_path)
            if fps is None or abs(fps - declared) > 0.01:
                print("build_stills_pack: FAIL — snapshot "
                      "frame rate does not match the "
                      "manifest; refusing to extract")
                return 1
            # Frame timing + decoded coverage, measured
            # on the snapshot before any extraction (CR
            # 6426069946): off-grid timestamps would make
            # the recorded probe coordinates name frames
            # other than the PNGs, and a shot window past
            # the decoded video would publish a sheet
            # claiming frames the film does not contain.
            # Coverage that cannot be established fails
            # the same way — never a pass.
            try:
                coverage_end = measured_film_timeline(
                    film_path, fps)
            except ValueError as exc:
                print(f"build_stills_pack: FAIL — {exc}")
                return 1
            extract_dir = staging / "film-stills"
            extract_dir.mkdir()
            # by_shot comes from the paths extracted by THIS
            # invocation, never from rescanning a retained
            # directory: a stale still from another film
            # (e.g. N1__final-old.png) must not be admitted.
            by_shot = {}
            for s in shots:
                sid = s["shot_id"]
                try:
                    a0, b0 = shot_window_s(s, fps)
                except ValueError as exc:
                    print(f"build_stills_pack: FAIL — {sid}: "
                          f"{exc}")
                    return 1
                # The whole requested window must lie
                # inside the decoded video (1 ms tolerance
                # for mux timestamp quantization, far
                # inside one frame): three probes landing
                # inside a shortened film do not prove the
                # shot's tail exists.
                if a0 < -0.001 or b0 > coverage_end + 0.001:
                    print(f"build_stills_pack: FAIL — {sid} "
                          f"shot window [{a0:.3f}s, "
                          f"{b0:.3f}s) extends past the "
                          f"decoded video coverage "
                          f"[0.000s, {coverage_end:.3f}s); "
                          f"refusing to publish a pack "
                          f"claiming frames the film does "
                          f"not contain")
                    return 1
                try:
                    samples = sample_times(a0, b0, fps)
                except ValueError as exc:
                    print(f"build_stills_pack: FAIL — {sid}: "
                          f"{exc}")
                    return 1
                entries = []
                for lab, t in samples:
                    if not a0 <= t < b0:
                        print(f"build_stills_pack: FAIL — "
                              f"{sid} {lab} sample {t:.3f}s "
                              f"outside shot [{a0:.3f}, "
                              f"{b0:.3f})")
                        return 1
                    # Shot ids are shotlist data, never a
                    # filesystem path: reject separators /
                    # traversal and enforce containment at
                    # the write boundary.
                    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", sid) \
                            or ".." in sid:
                        print(f"build_stills_pack: FAIL — "
                              f"unsafe shot_id {sid!r}")
                        return 1
                    png = extract_dir / f"{sid}__{lab}.png"
                    if png.resolve().parent != extract_dir.resolve():
                        print(f"build_stills_pack: FAIL — "
                              f"shot_id {sid!r} escapes the "
                              f"pack tree")
                        return 1
                    r = subprocess.run(
                        ["ffmpeg", "-v", "error", "-y",
                         "-ss", seek_arg(t), "-i", film_path,
                         # The measured stream, explicitly:
                         # automatic selection could decode
                         # a different (larger) video stream
                         # than the v:0 timeline verified.
                         "-map", "0:v:0",
                         "-frames:v", "1", str(png)],
                        capture_output=True)
                    if r.returncode != 0 or not png.exists():
                        print(f"build_stills_pack: FAIL — no "
                              f"frame of --film at {t:.3f}s "
                              f"for {sid} {lab}")
                        return 1
                    # Content-addressed name (CR8 publish
                    # as one generation): a later pack can
                    # never overwrite this frame under a
                    # pack.json that references it.
                    digest = sha256_bytes(png.read_bytes())
                    named = extract_dir / (
                        f"{sid}__{lab}-{digest[:12]}.png")
                    os.replace(png, named)
                    # The extracted frame's actual
                    # coordinate, recorded in pack.json
                    # (shots_detail.probes) so consumers
                    # project geometry at the frame shown,
                    # not a fixed start/mid/last guess.
                    _ts, _frame = probe_coordinate(
                        t, a0, fps)
                    if _frame < 0 or not a0 <= _ts < b0:
                        print(f"build_stills_pack: FAIL — "
                              f"{sid} {lab} probe frame at "
                              f"{_ts:.3f}s lies outside the "
                              f"shot [{a0:.3f}s, {b0:.3f}s)")
                        return 1
                    entries.append(StillProbe(
                        lab, named, _ts, _frame))
                by_shot[sid] = entries
        else:
            # Snapshot pre-render stills into staging: hash
            # and sheet must read the same bytes, even if
            # the caller replaces a still mid-build.
            snap_dir = staging / "stills-snapshot"
            snap_dir.mkdir()
            by_shot = {}
            for sid, entries in shot_stills(
                    stills_dir, ids).items():
                staged = []
                for probe in entries:
                    dest = snap_dir / probe.path.name
                    if not dest.exists():
                        shutil.copyfile(probe.path, dest)
                    staged.append(StillProbe(
                        probe.label, dest))
                by_shot[sid] = staged
        missing = [sid for sid in ids if sid not in by_shot]
        if missing:
            print("build_stills_pack: FAIL — shots without "
                  "stills: " + ", ".join(missing))
            return 1

        sentences = cue_texts(cues)
        rows = []
        shots_detail = []
        for shot in shots:
            sid = shot["shot_id"]
            try:
                start, end = shot_window_s(shot, fps)
            except ValueError as exc:
                print(f"build_stills_pack: FAIL — {sid}: {exc}")
                return 1
            says = " ".join(sentences.get(i, "") for i in
                            shot_sentence_ids(shot))
            row_h = ROW_TITLE_H + THUMB_H + 6 + STRIP_H + ROW_GAP
            rows.append((sid, shot.get("template", ""),
                         f"{start:.1f}s–{end:.1f}s", row_h,
                         by_shot[sid], says.strip()))
            detail = {
                "shot_id": sid,
                "template": shot.get("template", ""),
                "span": f"{start:.1f}s–{end:.1f}s",
                "says": says.strip(),
                "stills": [probe.path.name
                           for probe in by_shot[sid]],
                # Frame bytes bound into pack.json: a mixed
                # or interrupted publish is detectable by
                # hash, never silently coherent.
                "stills_sha256": {
                    probe.path.name: sha256_bytes(
                        probe.path.read_bytes())
                    for probe in by_shot[sid]}}
            if args.film:
                # Each film still's actual frame
                # coordinate (probe_coordinate), aligned
                # with "stills" — film_stills_by_shot
                # refuses a film pack without it.
                detail["probes"] = [{
                    "label": probe.label,
                    "file": probe.path.name,
                    "timestamp_s": probe.timestamp_s,
                    "frame_in_shot": probe.frame_in_shot,
                } for probe in by_shot[sid]]
            shots_detail.append(detail)

        per_sheet = 3
        sheet_records = []
        for i in range(0, len(rows), per_sheet):
            chunk = rows[i:i + per_sheet]
            header = (f"STILLS PACK — shots "
                      f"{chunk[0][0]} … {chunk[-1][0]} "
                      f"({len(rows)} shots total)")
            tmp_sheet = staging / f".sheet-{i // per_sheet:02d}.jpg"
            draw_sheet(chunk, tmp_sheet, header)
            digest = sha256_bytes(tmp_sheet.read_bytes())
            # Content-addressed (CR8): see publish().
            name = (f"sheet-{i // per_sheet:02d}"
                    f"-{digest[:12]}.jpg")
            os.replace(tmp_sheet, staging / name)
            sheet_records.append({
                "file": name, "sha256": digest})

        questions = build_questions(manifest, shotlist, cues,
                                    by_shot)
        q_bytes = (json.dumps({"questions": questions},
                              indent=1, ensure_ascii=False)
                   + "\n").encode()
        q_digest = sha256_bytes(q_bytes)
        questions_name = f"questions-{q_digest[:12]}.json"
        (staging / questions_name).write_bytes(q_bytes)

        pack = {
            "tool": "build_stills_pack.py",
            "inputs": {
                "manifest_sha256": sha256_bytes(manifest_raw),
                "shotlist_sha256": sha256_bytes(shotlist_raw),
                "cues_sha256": sha256_bytes(cues_raw),
                # Pre-render pack: no film exists yet,
                # explicit null. Post-render pack (--film):
                # the exact film bytes hashed above;
                # scripts/release_evidence_gate.py refuses
                # null/other-film at release (2026-12-16).
                "film_sha256": film_sha256},
            "shots": len(rows),
            "shots_detail": shots_detail,
            "sheets": sheet_records,
            "questions_file": questions_name,
            "questions_sha256": q_digest,
            "questions": len(questions),
        }
        pack_bytes = (json.dumps(pack, indent=1)
                      + "\n").encode()
        (staging / "pack.json").write_bytes(pack_bytes)
        if _UNOPENABLE:
            # Incomplete sheets never publish: the previous
            # pack stays untouched (exit 3, INCOMPLETE).
            print(f"INCOMPLETE: {len(_UNOPENABLE)} still(s) "
                  f"could not be opened and are missing from "
                  f"the sheets: {', '.join(_UNOPENABLE)}; "
                  f"existing pack left untouched")
            return 3
        # The digest is acknowledged at the commit point,
        # before pruning (publish docstring): a prune
        # failure after the commit is reported as cleanup
        # debt on a committed pack, never as a failed
        # build stranding the new generation.
        def _ack(digest):
            print(f"stills pack committed: "
                  f"pack_sha256 {digest}", flush=True)
        published = publish(
            staging, out_dir,
            [r["file"] for r in sheet_records],
            bool(args.film), questions_name,
            on_commit=_ack)
        # The pack IS committed from here on: reporting
        # must never raise or read as a failed build when
        # a stream is gone (CR 6426069946). Report on
        # stdout (still_preflight binds the generation
        # from the pack_sha256 line there); if that
        # stream is unavailable, fall back to stderr —
        # a consumer that needed the stdout digest then
        # fails closed on its absence, while the
        # committed pack and this exit code stay truthful.
        _broken_streams = set()

        def _report(line):
            for stream in (sys.stdout, sys.stderr):
                if id(stream) in _broken_streams:
                    continue
                try:
                    print(line, file=stream, flush=True)
                    return
                except (OSError, ValueError):
                    _broken_streams.add(id(stream))
                    # Silence the broken stream at the fd
                    # level: its buffered remainder would
                    # otherwise fail the interpreter's
                    # shutdown flush and turn this
                    # committed build's exit code into a
                    # failure (120) after the fact.
                    try:
                        devnull = os.open(
                            os.devnull, os.O_WRONLY)
                        try:
                            os.dup2(devnull,
                                    stream.fileno())
                        finally:
                            os.close(devnull)
                    except (OSError, ValueError):
                        pass
                    continue
        if published["notification_error"]:
            _report("stills pack committed: "
                    f"pack_sha256 "
                    f"{published['pack_sha256']} "
                    f"(commit acknowledgment failed: "
                    f"{published['notification_error']}; "
                    f"the pack is committed, only the "
                    f"notification was lost)")
        _report(f"stills pack: {len(rows)} shots, "
                f"{len(sheet_records)} sheets, "
                f"{len(questions)} muted-probe questions "
                f"(questions_file {questions_name}); "
                f"pack_sha256 {published['pack_sha256']}")
        if published["prune_errors"]:
            _report("stills pack: WARNING committed pack "
                    "with unfinished cleanup (stale files "
                    "survive to the next publish): "
                    + "; ".join(published["prune_errors"]))
        return 0
    finally:
        shutil.rmtree(staging, ignore_errors=True)

if __name__ == "__main__":
    raise SystemExit(main())
