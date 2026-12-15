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
  its rows at y=300/908 are ordinary adjacent film rows and
  the step is ~0 while the rows themselves carry picture.
  The one honest absence: a near-black band edge, where the
  darkened fill and the band are both near black and no seam
  can show -- that edge passes only when both rows either
  side of it are near-black, never merely flat.
* hook ink above the band and caption ink below it: the fill
  is darkened by 0.35, so fill pixels stay below grey 180 by
  construction and bright pixels (>=180) in the hook zone
  (y<300) and the caption zone (908<=y<1700, above the
  channel tag) are burned text. A textless crop of a bright
  scene can carry bright pixels too -- it still fails the
  seam; a flat textless file fails the ink.

Frames are sampled at three points across the file and each
metric takes its best sample, so a fade, a dark opening shot
or a caption gap at one instant does not false-refuse a real
hybrid Short. ffprobe/ffmpeg absent or unreadable output is
a refusal, never a silent pass.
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

_SEAM_MIN = 3.0        # mean |grey step| across a band edge
_NEAR_BLACK = 28.0     # row mean at/below which no seam can show
_INK_GREY = 180        # above the darkened fill's ceiling
_HOOK_INK_MIN = 800    # bright px in y<300 (hook, 56pt bold)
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


def _ink(frame, y0, y1):
    return sum(1 for y in range(y0, y1)
               for v in _row(frame, y) if v >= _INK_GREY)


def probe_short(path):
    """None if path is a real hybrid Short (25-40s, 1080x1920,
    audio, sharp band seamed at y=300/908, hook + caption ink);
    else the refusal reason. Judges the produced file, never
    the request."""
    dur, err = _metadata_refusal(path)
    if err:
        return err
    frames = [f for f in (_grey_frame(path, t) for t in
                          (0.5, dur / 2, max(dur - 1.0, 0.5)))
              if f is not None]
    if not frames:
        return "ffmpeg cannot extract a frame to judge the picture"
    for edge_y in (BAND_TOP, BAND_BOTTOM):
        best_step, darkest = 0.0, None
        for frame in frames:
            step, mean_above, mean_below = _seam(frame, edge_y)
            best_step = max(best_step, step)
            edge_dark = max(mean_above, mean_below)
            darkest = edge_dark if darkest is None \
                else min(darkest, edge_dark)
        if best_step < _SEAM_MIN and darkest > _NEAR_BLACK:
            return (f"no hybrid band seam at y={edge_y} "
                    f"(grey step {best_step:.2f} < {_SEAM_MIN}, "
                    f"edge rows not near-black) -- a centre-crop "
                    f"or other non-hybrid picture, refused")
    hook_ink = max(_ink(f, 0, BAND_TOP) for f in frames)
    if hook_ink < _HOOK_INK_MIN:
        return (f"no hook ink above the band ({hook_ink} bright "
                f"px < {_HOOK_INK_MIN}) -- hook missing or "
                f"unreadable, refused")
    caption_ink = max(_ink(f, BAND_BOTTOM, _CAPTION_ZONE_BOTTOM)
                      for f in frames)
    if caption_ink < _CAPTION_INK_MIN:
        return (f"no caption ink below the band ({caption_ink} "
                f"bright px < {_CAPTION_INK_MIN}) -- narration "
                f"text missing, refused")
    return None
