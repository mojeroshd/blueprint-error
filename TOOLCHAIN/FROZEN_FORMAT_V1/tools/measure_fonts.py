#!/usr/bin/env python3
"""Measure per-character advance widths for the channel fonts and bake
them into src/font-metrics.json, consumed by src/layout.mjs (the
single layout engine used by the templates AND the manifest builder).

Deterministic text measurement is what lets the layout engine
auto-fit text and prove box geometry without a browser. Widths are
stored per 1000 units of font size. A safety factor is applied in
layout.mjs, not here.

LIBRARY v2.5 ROOT FIX (post-E9 fix build; shora 2026-11-24): through
v2.4 the garamond400 metrics came from EBGaramond400i.ttf — the
ITALIC cut — because no regular TTF copy existed in the runtime
dirs; the browser renders the Fontsource EB Garamond 400 NORMAL
woff2, which runs wider on real strings, so two E9 NumberCard
labels were sized into boxes their rendered text overflowed
(BLOCK-2). From v2.5 the measurement source is the EXACT production
font files themselves: the @fontsource woff2 subsets the host
projects import, vendored under assets/fonts/ and pinned by SHA-256
in src/fonts.json. This tool verifies every file's hash against
the manifest BEFORE measuring and refuses on any mismatch — the
measurement is hash-checked, so the metrics can never again drift
from the font the browser renders. If @fontsource is ever bumped,
re-vendor the files and re-pin the manifest in the same commit.

STORYTELLING MONO FACE (owner order 2027-01-01 07:36 EST): the
manifest's `plexmono400` face (IBM Plex Mono 400, SIL OFL 1.1) is the
one local font CodeSpecTerminal loads for its code rows. Its file sits
beside the component that loads it (the face's "dir", relative to the
library root, overrides --fonts-dir), so the host bundle carries it
with src/; it is hash-pinned and measured exactly like the @fontsource
faces. This tool also regenerates src/templates/storytelling/fonts/
mono-font-data.mjs — the same bytes as base64, which font-loader.ts
hands to a local FontFace (no URL, no static-file route, no package).

Run:  python3 tools/measure_fonts.py [--fonts-dir DIR]
Defaults measure the vendored assets/fonts against src/fonts.json
and write src/font-metrics.json (+ regenerate src/font-metrics.mjs
via the same transform tools/sync_library.py applies).
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
LIB = HERE.parent

# The measured character set — unchanged from the TTF era, so any
# coverage loss against the production font is visible in the diff.
# v2.6 (red-team F1): the general-punctuation block, the trade
# mark sign and the minus sign join the set — the production
# fonts carry most of them (™ • † ′ ″ − in all five faces) but
# they were never baked, so check_render section J could not
# judge any element touching them and silently skipped it.
# Glyphs the fonts genuinely lack (‡ ‰ in all five faces, all
# Greek in the Playfair faces) stay unmeasured ON PURPOSE:
# consumers must fail closed on them, never skip silently.
CHARS = ([chr(c) for c in range(32, 127)] + list("·—–‘’“”…×§©°")
         + [chr(c) for c in range(0xA0, 0x100)]
         + [chr(c) for c in range(0x100, 0x180)]
         + [chr(c) for c in range(0x370, 0x400)]
         + [chr(c) for c in range(0x400, 0x500)]
         + [chr(c) for c in range(0x2000, 0x2070)]
         + ["™", "−"])


MONO_KEY = "plexmono400"
MONO_DATA = LIB / "src" / "templates" / "storytelling" / "fonts" / "mono-font-data.mjs"


def mono_font_module(spec) -> str:
    """The generated base64 twin of the pinned mono face file."""
    import base64
    e = spec["files"][0]
    raw = (LIB / spec["dir"] / e["file"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != e["sha256"]:
        raise SystemExit(f"HASH MISMATCH: {e['file']} — refusing to "
                         f"embed an unpinned font file")
    b64 = base64.b64encode(raw).decode("ascii")
    return ("// GENERATED from src/fonts.json face " + MONO_KEY
            + " by tools/measure_fonts.py — do not edit by hand.\n"
            "// IBM Plex Mono 400 (SIL OFL 1.1, ./OFL.txt), the exact bytes of\n"
            "// ./" + e["file"] + " as base64, for the local FontFace in\n"
            "// ../font-loader.ts (CodeSpecTerminal only).\n"
            "export const MONO_FONT_FAMILY = " + json.dumps(spec["family"]) + ";\n"
            "export const MONO_FONT_SHA256 = " + json.dumps(e["sha256"]) + ";\n"
            "export const MONO_FONT_BASE64 =\n  " + json.dumps(b64) + ";\n")


def measure_face(font_dir: Path, entries):
    """Merge one face's subset files into {char: advance per 1000}.

    Subsets of one face are cut from the same source font, so a
    glyph present in two subsets must carry the same advance; a
    disagreement means the vendored files are not one font and the
    measurement refuses rather than picking a winner.
    """
    widths = {}
    ink = {}
    line_height = None
    upem = None
    for e in entries:
        path = font_dir / e["file"]
        raw = path.read_bytes()
        got = hashlib.sha256(raw).hexdigest()
        if got != e["sha256"]:
            print(f"HASH MISMATCH: {e['file']} measures {got}, "
                  f"manifest pins {e['sha256']} — refusing to "
                  f"measure an unpinned font file", file=sys.stderr)
            return None, None, None
        font = TTFont(path)
        if upem is None:
            upem = font["head"].unitsPerEm
            hhea = font["hhea"]
            line_height = round(
                (hhea.ascent - hhea.descent) / upem, 4)
        cmap = font.getBestCmap()
        hmtx = font["hmtx"]
        glyf = font["glyf"]
        for ch in CHARS:
            cp = ord(ch)
            if cp not in cmap:
                continue
            adv = round(hmtx[cmap[cp]][0] / upem * 1000, 2)
            if ch in widths and widths[ch] != adv:
                print(f"ADVANCE CONFLICT: {ch!r} is {widths[ch]} in "
                      f"one subset of {e['file']}'s face and {adv} "
                      f"in another — the vendored files are not one "
                      f"font; refusing", file=sys.stderr)
                return None, None, None
            widths[ch] = adv
            # Glyph ink bounds (xMin/xMax) — the render-level text
            # completeness check (check_render section J) compares
            # rendered ink spans against these, so a string of
            # wide-bearing glyphs ("11") is judged by the width its
            # ink actually occupies, not its advance.
            glyph = glyf[cmap[cp]]
            if glyph.numberOfContours == 0:
                bounds = [0, 0]
            else:
                bounds = [round(glyph.xMin / upem * 1000, 2),
                          round(glyph.xMax / upem * 1000, 2)]
            if ch in ink and ink[ch] != bounds:
                print(f"INK CONFLICT: {ch!r} bounds {ink[ch]} in "
                      f"one subset of {e['file']}'s face and "
                      f"{bounds} in another — refusing",
                      file=sys.stderr)
                return None, None, None
            ink[ch] = bounds
    return widths, ink, line_height


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts-dir", default=str(LIB / "assets" / "fonts"))
    ap.add_argument("--manifest", default=str(LIB / "src" / "fonts.json"))
    ap.add_argument("--out", default=str(LIB / "src" / "font-metrics.json"))
    args = ap.parse_args()
    font_dir = Path(args.fonts_dir)
    manifest = json.loads(Path(args.manifest).read_text())
    out = {}
    for key, spec in manifest["fonts"].items():
        face_dir = LIB / spec["dir"] if spec.get("dir") else font_dir
        widths, ink, line_height = measure_face(face_dir, spec["files"])
        if widths is None:
            return 1
        missing = [c for c in CHARS if c not in widths]
        out[key] = {
            "family": spec["family"],
            "weight": spec["weight"],
            "style": spec["style"],
            "source_files": [e["file"] for e in spec["files"]],
            "source_sha256": [e["sha256"] for e in spec["files"]],
            "provider": spec.get("provider") or (
                f"{manifest['provider']} "
                f"{manifest['package_versions']}"),
            "units_per_em": 1000,
            "line_height": line_height,
            "widths": {c: widths[c] for c in CHARS if c in widths},
            "ink": {c: ink[c] for c in CHARS if c in ink},
        }
        print(f"{key}: line_height={line_height} "
              f"chars={len(out[key]['widths'])} "
              f"missing={len(missing)}"
              + (f" ({' '.join(missing[:12])}…)" if missing else ""))
    dest = Path(args.out)
    dest.write_bytes((json.dumps(out, indent=1, sort_keys=True) + "\n").encode("utf-8"))
    print(f"wrote {dest}")
    # Regenerate the .mjs twin exactly as tools/sync_library.py does.
    if dest == LIB / "src" / "font-metrics.json":
        mjs = ("// GENERATED from font-metrics.json "
               "(tools/measure_fonts.py) — do not edit by hand.\n"
               "export const FONT_METRICS = "
               + json.dumps(out, indent=1, sort_keys=True) + ";\n")
        (LIB / "src" / "font-metrics.mjs").write_bytes((mjs).encode("utf-8"))
        print(f"wrote {LIB / 'src' / 'font-metrics.mjs'}")
        if MONO_KEY in manifest["fonts"]:
            MONO_DATA.write_bytes(mono_font_module(
                manifest["fonts"][MONO_KEY]).encode("utf-8"))
            print(f"wrote {MONO_DATA}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
