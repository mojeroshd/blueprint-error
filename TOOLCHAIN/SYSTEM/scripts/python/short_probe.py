#!/usr/bin/env python3
"""The ONE probe of a produced Short file.

Both consumers import this module and nothing else judges a
Short file: the producer (scripts/make_short.py, which
re-exports probe_short) and the uploader
(youtube_upload._probe_short_file is this function). Before
this module each carried its own copy and both copies only
read container metadata (1080x1920, 25-40s, audio) -- a
centre-cropped 1080x1920 file with the film's on-screen text
cut off passed both (owner-caught defect class, 2026-12-12).

The hybrid form (owner-approved 2026-12-12) is judged on the
produced pixels, never the request:

* the whole 16:9 film frame sits uncropped at full width as a
  sharp band, y=300..908 (1080x608), bounded above and below
  by blurred, darkened fill -- so each band edge (the row
  boundary at y=300 and at y=908) is a seam: the mean
  per-column grey step across the boundary is large (the fill
  is the film blurred and darkened by eq brightness=-0.35,
  the band is the film sharp). A centre-crop has no band, so
  its rows at y=300/908 are ordinary adjacent film rows: the
  step there is no larger than the neighbouring row steps
  inside the picture (measured: hybrid seam 50-118 against
  neighbour steps <=17 on a noise film; a detailed/noise
  centre-crop seam ~24 against neighbour steps ~20, which
  the old absolute step >= 3 accepted). Each edge must show
  a seam that is large absolutely AND against its own
  neighbourhood, in at least 4 of 5 sampled frames. There
  is NO near-black exemption (tenth audit, 2026-12-15): a
  dark-matte centre-crop with hook/caption burned over it
  passed through that exemption; a film so dark that no
  seam shows in 4 of 5 frames is refused fail-closed --
  pick a cut whose band edge can be proven.
* hook ink above the band and caption ink below it: the fill
  is darkened by 0.35, so fill pixels stay below grey 180 by
  construction and bright pixels (>=180) in the hook zone
  (y<300) and the caption zone (908<=y<1700) are burned
  text (the bottom channel-handle tag is deleted, Phase 2
  Shorts order 2026-12-25: redundant beside the channel name
  the Shorts player already shows). A textless crop of a bright
  scene can carry bright pixels too -- it still fails the
  seam; a flat textless file fails the ink.

Frames are sampled at five points across the file. No metric
takes its best sample (a hybrid first half concatenated with
a centre-crop second half passed on best-of-three): seams
and caption ink must hold in at least 4 of 5 frames, hook
ink in every frame sampled inside the hook window (t=0.5 and
t=2.0 s: the hook is on screen from t=0 and fades out by
HOOK_END_S, Phase 2 Shorts order 2026-12-25), and the fill
zones must stay blurred-fill-like in at least 4 of 5 --
bright-pixel fraction and horizontal high-frequency energy
capped, because the darkened blurred fill cannot carry a
bright sharp picture (a bright centre-crop's hook zone is
~50% bright pixels; a hybrid's is its hook text, ~2%).
ffprobe/ffmpeg absent or unreadable output is a refusal,
never a silent pass.
"""
import json
import subprocess

WIDTH, HEIGHT = 1080, 1920
MIN_S, MAX_S = 25.0, 40.0
# Hybrid geometry: the one home. make_short builds to these
# numbers; the probe judges the produced file against them.
BAND_TOP = 300
BAND_HEIGHT = 608
BAND_BOTTOM = BAND_TOP + BAND_HEIGHT  # 908
# Hook timing: the one home. On screen from t=0, fade-out
# starts at HOOK_FADE_START_S and is gone by HOOK_END_S
# (owner order: hook fades out after ~3-4 s). The probe
# requires hook ink at HOOK_PROBE_TIMES, all inside it.
HOOK_FADE_START_S = 3.5
HOOK_END_S = 4.0
HOOK_PROBE_TIMES = (0.5, 2.0)

_SEAM_MIN = 8.0  # blue-film hybrid seam measures ~10       # mean |grey step| across a band edge
_SEAM_RATIO = 2.5      # seam vs neighbouring row steps
_FILL_BRIGHT_MAX = 0.15  # bright fraction of a fill zone
_FILL_HF_MAX = 5.0     # mean |horizontal neighbour diff|, fill
_INK_GREY = 180        # above the darkened fill's ceiling
_HOOK_INK_MIN = 800    # bright px in y<300 (hook, 56pt bold)
# Hook ink level (Phase 2B, 2026-12-26): the hook is set in the
# Blueprint Error amber #F59E0B, whose grey is ~167 — under the
# white-caption level 180 but above the darkened fill's ceiling
# (eq=brightness=-0.35 caps the fill's grey at ~151 by
# construction), so the hook zone counts pixels >= 160.
_HOOK_INK_GREY = 160
_CAPTION_INK_MIN = 3000  # bright px in 908<=y<1700 (72pt pages)
_CAPTION_ZONE_BOTTOM = 1700


def _metadata_refusal(path):
    """(duration, None) or (None, refusal reason)."""
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "quiet", "-print_format", "json",
             "-show_format", "-show_streams", str(path)],
            capture_output=True, text=True)
    except OSError as exc:
        return None, f"ffprobe unavailable: {exc}"
    if r.returncode != 0:
        return None, "ffprobe cannot read file"
    try:
        doc = json.loads(r.stdout)
    except ValueError:
        return None, "ffprobe output unreadable"
    streams = doc.get("streams") or []
    video = [s for s in streams if s.get("codec_type") == "video"]
    audio = [s for s in streams if s.get("codec_type") == "audio"]
    if not video:
        return None, "no video stream (empty output)"
    if not audio:
        return None, "no audio stream"
    v = video[0]
    if (v.get("width"), v.get("height")) != (WIDTH, HEIGHT):
        return None, (f"dimensions {v.get('width')}x"
                      f"{v.get('height')}, not {WIDTH}x{HEIGHT}")
    try:
        dur = float((doc.get("format") or {}).get("duration"))
    except (TypeError, ValueError):
        return None, "no duration in output"
    if not MIN_S <= dur <= MAX_S + 0.5:
        return None, f"output duration {dur:.1f}s outside 25-40s"
    return dur, None


def _grey_frame(path, at_s):
    """One 1080x1920 grey frame as bytes, or None."""
    try:
        r = subprocess.run(
            ["ffmpeg", "-v", "quiet", "-ss", f"{at_s:.2f}",
             "-i", str(path), "-frames:v", "1", "-f", "rawvideo",
             "-pix_fmt", "gray", "-"],
            capture_output=True)
    except OSError:
        return None
    if r.returncode != 0 or len(r.stdout) != WIDTH * HEIGHT:
        return None
    return r.stdout


def _row(frame, y):
    return frame[y * WIDTH:(y + 1) * WIDTH]


def _seam(frame, edge_y):
    """Mean per-column |grey step| across the boundary above
    edge_y, and the mean grey of the two rows either side."""
    above, below = _row(frame, edge_y - 1), _row(frame, edge_y)
    step = sum(abs(a - b) for a, b in zip(above, below)) / WIDTH
    return step, sum(above) / WIDTH, sum(below) / WIDTH


_INK_TABLE = bytes(1 if v >= _INK_GREY else 0
                   for v in range(256))


_HOOK_INK_TABLE = bytes(1 if v >= _HOOK_INK_GREY else 0
                        for v in range(256))


def _ink(frame, y0, y1, table=None):
    return sum(frame[y0 * WIDTH:y1 * WIDTH]
               .translate(table or _INK_TABLE))


def _neighbour_step(frame, y0, y1):
    """Mean row-to-row |grey step| over boundaries in
    [y0, y1): how much adjacent picture rows differ here."""
    steps = [_seam(frame, y)[0] for y in range(y0, y1, 3)]
    return sum(steps) / len(steps) if steps else 0.0


def _seam_shows(frame, edge_y):
    step, _a, _b = _seam(frame, edge_y)
    neigh = max(_neighbour_step(frame, edge_y - 30, edge_y),
                _neighbour_step(frame, edge_y + 1,
                                edge_y + 31))
    return step >= _SEAM_MIN and step >= _SEAM_RATIO * neigh, step


def _fill_hf(frame, y0, y1):
    tot = n = 0
    for y in range(y0, y1, 8):
        row = _row(frame, y)[::2]
        tot += sum(abs(a - b) for a, b in zip(row, row[1:]))
        n += len(row) - 1
    return tot / n if n else 0.0


def probe_short(path):
    """None if path is a real hybrid Short (25-40s, 1080x1920,
    audio, sharp band seamed at y=300/908 in >=4 of 5 sampled
    frames, hook ink in every hook-window frame, caption ink
    in >=4 of 5, fill
    zones blurred/darkened in >=4 of 5); else the refusal
    reason. Judges the produced file, never the request."""
    dur, err = _metadata_refusal(path)
    if err:
        return err
    times = (0.5, dur * 0.25, dur / 2, dur * 0.75,
             max(dur - 1.0, 0.5))
    frames = [_grey_frame(path, t) for t in times]
    if any(f is None for f in frames):
        return "ffmpeg cannot extract a frame to judge the picture"
    need = len(frames) - 1  # 4 of 5
    for edge_y in (BAND_TOP, BAND_BOTTOM):
        shown = [_seam_shows(f, edge_y) for f in frames]
        if sum(1 for ok, _s in shown if ok) < need:
            steps = ", ".join(f"{s:.2f}" for _o, s in shown)
            return (f"no hybrid band seam at y={edge_y} "
                    f"(grey steps [{steps}] across 5 sampled "
                    f"frames; a seam >= {_SEAM_MIN} and >= "
                    f"{_SEAM_RATIO}x its neighbouring row "
                    f"steps must show in 4 of 5, no near-black "
                    f"exemption) -- a centre-crop or other "
                    f"non-hybrid picture, refused")
    hook_frames = [_grey_frame(path, t) for t in HOOK_PROBE_TIMES]
    if any(f is None for f in hook_frames):
        return "ffmpeg cannot extract a hook-window frame"
    hook_inks = [_ink(f, 0, BAND_TOP, _HOOK_INK_TABLE)
                 for f in hook_frames]
    if min(hook_inks) < _HOOK_INK_MIN:
        return (f"no hook ink above the band (bright px per "
                f"hook-window frame at {HOOK_PROBE_TIMES}s "
                f"{hook_inks}, each must be >= "
                f"{_HOOK_INK_MIN}) -- hook missing or "
                f"unreadable, refused")
    caption_inks = [_ink(f, BAND_BOTTOM, _CAPTION_ZONE_BOTTOM)
                    for f in frames]
    if sum(1 for n in caption_inks
           if n >= _CAPTION_INK_MIN) < need:
        return (f"no caption ink below the band (bright px "
                f"per sampled frame {caption_inks}, >= "
                f"{_CAPTION_INK_MIN} in 4 of 5 required) -- "
                f"narration text missing, refused")
    for zone, (y0, y1) in (("hook", (0, BAND_TOP)),
                           ("caption",
                            (BAND_BOTTOM,
                             _CAPTION_ZONE_BOTTOM))):
        ok = 0
        for f in frames:
            bright = _ink(f, y0, y1) / ((y1 - y0) * WIDTH)
            if bright <= _FILL_BRIGHT_MAX \
                    and _fill_hf(f, y0, y1) <= _FILL_HF_MAX:
                ok += 1
        if ok < need:
            return (f"{zone} zone is not blurred darkened "
                    f"fill in 4 of 5 sampled frames (bright "
                    f"fraction / sharpness over the fill "
                    f"ceiling) -- a centre-crop picture "
                    f"filling the canvas, refused")
    return None
