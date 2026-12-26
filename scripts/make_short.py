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
hook sits at the top from t=0 and fades out by ~4 s, and the
narration captions -- from the episode cues, 2-4 word beats,
large type -- fill the lower canvas. The previous in-repo producer centre-cropped
9:16 with no hook and no narration text; that form is deleted,
not kept beside this one.

Phase 2 Shorts order (2026-12-25): the bottom channel-handle
overlay is deleted (the Shorts player already shows the
channel), captions keep a 170 px right margin clear of the
player's action rail, the hook is capped at 10 words and fades
out after ~3.5 s, captions are 2-4 word beats, and the type is
the channel's brand fonts (RULES S26: Playfair Display for the
hook, EB Garamond for the narration), shipped as woff2 in
TOOLCHAIN/FROZEN_FORMAT_V1/assets/fonts and decompressed to
TTF for libass with fontTools. Documented fallback: when
fontTools/brotli or the font files are unavailable, the
DejaVu faces (CI installs fonts-dejavu-core) are used and the
fallback is printed -- the Short is still built and probed.

Inputs are explicit: film, --start (hook offset), --duration
(25-40), --hook, --cues (episode cues.json: {"spans": [...]}
or a bare span list, each span {span_start, span_end, text}
in film seconds). The cues must cover the cut window -- a
Short whose narration text is missing refuses before ffmpeg
runs. The produced file is judged by the ONE probe
(TOOLCHAIN/SYSTEM/scripts/python/short_probe.py, shared with
the uploader: 1080x1920, 25-40s, audio, band seams at
y=300/908, hook + caption ink) and refused/deleted when it
does not match; requested parameters are never trusted as
the verdict.
"""
import argparse
import json
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]
                       / "TOOLCHAIN" / "SYSTEM" / "scripts"
                       / "python"))
from short_probe import (  # noqa: E402
    BAND_HEIGHT, BAND_TOP, HEIGHT, HOOK_END_S, HOOK_FADE_START_S,
    MAX_S, MIN_S, WIDTH, probe_short)

HOOK_MAX_WORDS = 10
BEAT_MAX_WORDS = 4      # caption beats are 2-4 words
CAPTION_MARGIN_R = 170  # clear of the Shorts action rail
# Blueprint Error amber accent #F59E0B (BRAND_DIRECTION.json
# palette.accent) in ASS &HAABBGGRR order: alpha 00, B 0B,
# G 9E, R F5. Never the predecessor channel's gold.
HOOK_COLOUR_ASS = "&H000B9EF5"
FONT_DIR = (Path(__file__).resolve().parents[1] / "TOOLCHAIN"
            / "FROZEN_FORMAT_V1" / "assets" / "fonts")
# role -> (brand family, shipped woff2, documented fallback)
BRAND_FONTS = {
    "hook": ("Playfair Display",
             "playfair-display-latin-700-normal.woff2",
             "DejaVu Serif"),
    "caption": ("EB Garamond",
                "eb-garamond-latin-700-normal.woff2",
                "DejaVu Sans"),
}


def prepare_fonts(workdir):
    """({role: family}, fontsdir or None, note). Decompresses
    the brand woff2 files to TTF in `workdir` for libass; on
    any failure every role falls back to its DejaVu face
    (never a mix), and the note says why."""
    families = {r: v[2] for r, v in BRAND_FONTS.items()}
    try:
        from fontTools.ttLib import TTFont
        workdir = Path(workdir)
        workdir.mkdir(parents=True, exist_ok=True)
        for role, (family, woff2, _fallback) in BRAND_FONTS.items():
            font = TTFont(str(FONT_DIR / woff2))
            font.flavor = None
            font.save(str(workdir / woff2.replace(".woff2", ".ttf")))
    except Exception as exc:  # ImportError, brotli, missing file
        return families, None, (
            f"brand fonts unavailable ({type(exc).__name__}: "
            f"{exc}); documented fallback to DejaVu")
    return ({r: v[0] for r, v in BRAND_FONTS.items()}, workdir,
            "brand fonts: Playfair Display (hook), "
            "EB Garamond (captions)")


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


def _beat_sizes(n):
    """Split n words into beats of 2-4 words (one beat of n
    when n <= 4): ceil(n/4) beats, sizes as even as possible,
    so no 1-word orphan beat (4k+1 words -> sizes >= 2)."""
    if n <= BEAT_MAX_WORDS:
        return [n] if n else []
    groups = -(-n // BEAT_MAX_WORDS)
    return [n // groups + (1 if i < n % groups else 0)
            for i in range(groups)]


def caption_pages(cues, start, duration):
    """[(beat_start, beat_end, text)] in Short-local seconds:
    the narration text of the cut window as 2-4 word beats.
    Each word gets a time slice of its cue proportional to its
    length; a cue straddling --start keeps only the words that
    end after the cut starts (and begin before it ends) -- the
    old form spread the whole cue over its visible remainder,
    so words spoken before the cut were captioned inside it.
    Raises when the window carries no narration text."""
    pages = []
    end_s = start + duration
    for cue in cues:
        if cue["end"] <= start or cue["start"] >= end_s:
            continue
        words = cue["text"].split()
        weights = [len(w) + 1 for w in words]
        total = float(sum(weights))
        span = cue["end"] - cue["start"]
        timed, t = [], cue["start"]
        for word, weight in zip(words, weights):
            t1 = t + span * weight / total
            # 1 ms tolerance: a word ending exactly at the
            # cut (float sums) was spoken before it.
            if t1 > start + 1e-3 and t < end_s - 1e-3:
                timed.append((t, t1, word))
            t = t1
        i = 0
        for size in _beat_sizes(len(timed)):
            beat = timed[i:i + size]
            i += size
            a = max(beat[0][0] - start, 0.0)
            b = min(beat[-1][1] - start, duration)
            if b > a:
                pages.append((a, b, " ".join(w for _a, _b, w
                                             in beat)))
    if not pages:
        raise ValueError(
            f"no narration cues inside the cut window "
            f"[{start}, {start + duration}]s -- a Short without "
            f"narration text refuses (owner rule 2026-12-13)")
    return pages


def build_ass(hook, pages, duration, fonts=None):
    fonts = fonts or {r: v[2] for r, v in BRAND_FONTS.items()}
    esc = lambda t: t.replace("{", "").replace("}", "")
    hook_end = min(HOOK_END_S, duration)
    fade_ms = int(round((HOOK_END_S - HOOK_FADE_START_S) * 1000))
    lines = ["[Script Info]", "ScriptType: v4.00+",
             f"PlayResX: {WIDTH}", f"PlayResY: {HEIGHT}", "",
             "[V4+ Styles]",
             "Format: Name,Fontname,Fontsize,PrimaryColour,"
             "SecondaryColour,OutlineColour,BackColour,Bold,Italic,"
             "Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,"
             "BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,"
             "MarginV,Encoding",
             f"Style: Cap,{fonts['caption']},84,&H00FFFFFF,"
             "&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,"
             f"0,0,1,5,2,8,70,{CAPTION_MARGIN_R},980,1",
             f"Style: Hook,{fonts['hook']},60,{HOOK_COLOUR_ASS},&H000000FF,"
             "&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,4,2,8,"
             "60,60,70,1",
             "", "[Events]",
             "Format: Layer,Start,End,Style,Name,MarginL,MarginR,"
             "MarginV,Effect,Text",
             # Hook: on screen from t=0, faded out by HOOK_END_S.
             f"Dialogue: 0,{_ts(0)},{_ts(hook_end)},Hook,,0,0,0,,"
             f"{{\\fad(0,{fade_ms})}}{esc(hook)}"]
    for a, b, text in pages:
        wrapped = "\\N".join(textwrap.wrap(text, 18))
        lines.append(
            f"Dialogue: 1,{_ts(a)},{_ts(b)},Cap,,0,0,0,,{esc(wrapped)}")
    return "\n".join(lines) + "\n"


def build_command(src, out, start, duration, ass_path,
                  fontsdir=None):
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
          f"[fg]scale={WIDTH}:{BAND_HEIGHT}[fg2];"
          f"[bg2][fg2]overlay=0:{BAND_TOP},ass={ass_path}"
          + (f":fontsdir={fontsdir}" if fontsdir else "") + "[v]")
    return ["ffmpeg", "-y", "-ss", str(start), "-i", str(src),
            "-t", str(duration), "-filter_complex", vf,
            "-map", "[v]", "-map", "0:a",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart", str(out)]


def make_short(film, out, start, duration, hook, cues_path):
    """Build + validate one hybrid Short. Returns the output
    Path; raises ValueError on any refusal (no file left)."""
    src, out = Path(film), Path(out)
    if not src.is_file():
        raise ValueError(f"film not found: {src}")
    if not isinstance(hook, str) or len(hook.strip()) < 8:
        raise ValueError("hook is missing or a shell -- the hook "
                         "is on screen from the first frame")
    if len(hook.split()) > HOOK_MAX_WORDS:
        raise ValueError(
            f"hook has {len(hook.split())} words, over "
            f"{HOOK_MAX_WORDS} -- a Shorts hook is read in the "
            f"first seconds before it fades")
    pages = caption_pages(load_cues(cues_path), start, duration)
    out.parent.mkdir(parents=True, exist_ok=True)
    ass_path = out.with_suffix(".ass")
    fonts_dir = out.with_suffix(".fonts")
    fonts, fontsdir, note = prepare_fonts(fonts_dir)
    print(note, file=sys.stderr)
    ass_path.write_text(build_ass(hook.strip(), pages, duration,
                                  fonts), encoding="utf-8")
    try:
        cmd = build_command(src, out, start, duration, ass_path,
                            fontsdir)
    except ValueError:
        ass_path.unlink(missing_ok=True)
        shutil.rmtree(fonts_dir, ignore_errors=True)
        raise
    proc = subprocess.run(cmd, capture_output=True, text=True)
    shutil.rmtree(fonts_dir, ignore_errors=True)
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
                    help="hook text (<= 10 words), on screen from "
                         "t=0, faded out by ~4 s")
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
