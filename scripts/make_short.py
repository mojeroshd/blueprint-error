#!/usr/bin/env python3
"""Cut one hybrid vertical Short (1080x1920, 25-40s) from a film.

Owner Shorts rules (2026-12-10/12/13): two different Shorts a
day, hook in the first two seconds, no CTA ending, vertical
full-screen canvas with the narration text large on the image,
never a centre-crop that cuts text. This is the in-repo home
of the runtime hybrid producer
(runtime/shorts/hybrid/build_hybrid.py, owner-approved
2026-12-12): the film frame stays whole and uncropped at full
1080 width on the 1080x1920 canvas (blurred fill behind), the
hook sits at the top from t=0, and the narration captions --
from the episode cues, 6-word pages, large type -- fill the
lower canvas. The previous in-repo producer centre-cropped
9:16 with no hook and no narration text; that form is deleted,
not kept beside this one.

Inputs are explicit: film, --start (hook offset), --duration
(25-40), --hook, --cues (episode cues.json: {"spans": [...]}
or a bare span list, each span {span_start, span_end, text}
in film seconds). The cues must cover the cut window -- a
Short whose narration text is missing refuses before ffmpeg
runs. The produced file is probed (1080x1920, 25-40s, audio)
and refused/deleted when it does not match; requested
parameters are never trusted as the verdict.
"""
import argparse
import json
import subprocess
import sys
import textwrap
from pathlib import Path

WIDTH, HEIGHT = 1080, 1920
MIN_S, MAX_S = 25.0, 40.0


def _ts(seconds):
    h = int(seconds // 3600)
    m = int(seconds % 3600 // 60)
    return f"{h}:{m:02d}:{seconds % 60:05.2f}"


def load_cues(path):
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    spans = doc.get("spans") if isinstance(doc, dict) else doc
    if not isinstance(spans, list) or not spans:
        raise ValueError(f"cues {path}: no spans list")
    out = []
    for span in spans:
        if not isinstance(span, dict):
            raise ValueError(f"cues {path}: a span is not a record")
        start = span.get("span_start", span.get("start"))
        end = span.get("span_end", span.get("end"))
        text = span.get("text")
        if not isinstance(start, (int, float)) \
                or not isinstance(end, (int, float)) \
                or not isinstance(text, str) or not text.strip():
            raise ValueError(
                f"cues {path}: span lacks numeric bounds or text: {span!r}")
        out.append({"start": float(start), "end": float(end),
                    "text": text.strip()})
    return out


def caption_pages(cues, start, duration):
    """[(page_start, page_end, text)] in Short-local seconds:
    the narration text of the cut window, 6-word pages. Raises
    when the window carries no narration text."""
    pages = []
    for cue in cues:
        a, b = cue["start"] - start, cue["end"] - start
        if b <= 0 or a >= duration:
            continue
        a, b = max(a, 0.0), min(b, duration)
        words = cue["text"].split()
        groups = [words[i:i + 6] for i in range(0, len(words), 6)]
        span = (b - a) / len(groups)
        for i, group in enumerate(groups):
            pages.append((a + i * span, a + (i + 1) * span,
                          " ".join(group)))
    if not pages:
        raise ValueError(
            f"no narration cues inside the cut window "
            f"[{start}, {start + duration}]s -- a Short without "
            f"narration text refuses (owner rule 2026-12-13)")
    return pages


def build_ass(hook, pages, duration):
    esc = lambda t: t.replace("{", "").replace("}", "")
    lines = ["[Script Info]", "ScriptType: v4.00+",
             f"PlayResX: {WIDTH}", f"PlayResY: {HEIGHT}", "",
             "[V4+ Styles]",
             "Format: Name,Fontname,Fontsize,PrimaryColour,"
             "SecondaryColour,OutlineColour,BackColour,Bold,Italic,"
             "Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,"
             "BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,"
             "MarginV,Encoding",
             "Style: Cap,DejaVu Sans,72,&H00FFFFFF,&H000000FF,"
             "&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,5,2,8,"
             "70,70,980,1",
             "Style: Hook,DejaVu Serif,56,&H0042C5F5,&H000000FF,"
             "&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,4,2,8,"
             "60,60,70,1",
             "Style: Chan,DejaVu Sans,36,&H00CCCCCC,&H000000FF,"
             "&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,3,1,2,"
             "60,60,60,1",
             "", "[Events]",
             "Format: Layer,Start,End,Style,Name,MarginL,MarginR,"
             "MarginV,Effect,Text",
             f"Dialogue: 0,{_ts(0)},{_ts(duration)},Hook,,0,0,0,,"
             f"{esc(hook)}",
             f"Dialogue: 0,{_ts(0)},{_ts(duration)},Chan,,0,0,0,,"
             f"@TimeAndLedger"]
    for a, b, text in pages:
        wrapped = "\\N".join(textwrap.wrap(text, 22))
        lines.append(
            f"Dialogue: 1,{_ts(a)},{_ts(b)},Cap,,0,0,0,,{esc(wrapped)}")
    return "\n".join(lines) + "\n"


def build_command(src, out, start, duration, ass_path):
    if not MIN_S <= duration <= MAX_S:
        raise ValueError(
            f"Short duration {duration}s outside 25-40s "
            f"(owner Shorts rule)")
    if start < 0:
        raise ValueError("start offset must be >= 0")
    # Hybrid layout (runtime producer, owner-approved
    # 2026-12-12): blurred full-canvas fill, the whole film
    # frame uncropped at full width, hook + large narration
    # captions burned from the ASS. No centre-crop: on-screen
    # text in the film is never cut.
    vf = ("[0:v]split=2[bg][fg];"
          "[bg]scale=1080:1920:force_original_aspect_ratio=increase,"
          "crop=1080:1920,boxblur=40:5,eq=brightness=-0.35[bg2];"
          "[fg]scale=1080:608[fg2];"
          f"[bg2][fg2]overlay=0:300,ass={ass_path}[v]")
    return ["ffmpeg", "-y", "-ss", str(start), "-i", str(src),
            "-t", str(duration), "-filter_complex", vf,
            "-map", "[v]", "-map", "0:a",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart", str(out)]


def probe_short(path):
    """None if path is a real 25-40s 1080x1920 Short with
    audio; else the refusal reason. Judges the produced file,
    never the request."""
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "quiet", "-print_format", "json",
             "-show_format", "-show_streams", str(path)],
            capture_output=True, text=True)
    except OSError as exc:
        return f"ffprobe unavailable: {exc}"
    if r.returncode != 0:
        return "ffprobe cannot read output"
    try:
        doc = json.loads(r.stdout)
    except ValueError:
        return "ffprobe output unreadable"
    streams = doc.get("streams") or []
    video = [s for s in streams if s.get("codec_type") == "video"]
    audio = [s for s in streams if s.get("codec_type") == "audio"]
    if not video:
        return "no video stream (empty output)"
    if not audio:
        return "no audio stream"
    v = video[0]
    if (v.get("width"), v.get("height")) != (WIDTH, HEIGHT):
        return (f"dimensions {v.get('width')}x{v.get('height')}, "
                f"not {WIDTH}x{HEIGHT}")
    try:
        dur = float((doc.get("format") or {}).get("duration"))
    except (TypeError, ValueError):
        return "no duration in output"
    if not MIN_S <= dur <= MAX_S + 0.5:
        return f"output duration {dur:.1f}s outside 25-40s"
    return None


def make_short(film, out, start, duration, hook, cues_path):
    """Build + validate one hybrid Short. Returns the output
    Path; raises ValueError on any refusal (no file left)."""
    src, out = Path(film), Path(out)
    if not src.is_file():
        raise ValueError(f"film not found: {src}")
    if not isinstance(hook, str) or len(hook.strip()) < 8:
        raise ValueError("hook is missing or a shell -- the hook "
                         "is on screen from the first frame")
    pages = caption_pages(load_cues(cues_path), start, duration)
    out.parent.mkdir(parents=True, exist_ok=True)
    ass_path = out.with_suffix(".ass")
    ass_path.write_text(build_ass(hook.strip(), pages, duration),
                        encoding="utf-8")
    try:
        cmd = build_command(src, out, start, duration, ass_path)
    except ValueError:
        ass_path.unlink(missing_ok=True)
        raise
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        out.unlink(missing_ok=True)
        raise ValueError(f"ffmpeg failed: {proc.stderr[-2000:]}")
    err = probe_short(out)
    if err:
        out.unlink(missing_ok=True)
        raise ValueError(f"produced Short refused: {err}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("film", help="source film (exact bytes)")
    ap.add_argument("out", help="output Short .mp4")
    ap.add_argument("--start", type=float, required=True,
                    help="hook start offset in seconds")
    ap.add_argument("--duration", type=float, default=35.0,
                    help="25-40 seconds (default 35)")
    ap.add_argument("--hook", required=True,
                    help="hook text, on screen from t=0")
    ap.add_argument("--cues", required=True,
                    help="episode cues.json (narration spans)")
    a = ap.parse_args(argv)
    try:
        out = make_short(a.film, a.out, a.start, a.duration,
                         a.hook, a.cues)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(f"short -> {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
