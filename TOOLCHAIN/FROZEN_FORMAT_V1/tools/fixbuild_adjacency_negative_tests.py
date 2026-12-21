#!/usr/bin/env python3
"""FROZEN FORMAT — negative tests for the DocPage camera-move
adjacency rule (post-E8 fix build; owner amendment 2026-11-24).

The owner, watching E7 and E8: every document page only zooms in
and out; the eye tires; several document shots in a row repeat the
same move. The validator now reports two ADJACENT DocPage shots that
declare the same camera move (six-gate 2026-12-19: this
style rule is advisory — ADVISORY FAIL, exit 0, never
blocking) (an undeclared camera_move IS the
library default, push-in). Any other shot between two pages breaks
adjacency, and non-adjacent repeats are legal.

Pairs:
  BAD  two adjacent DocPages, neither declaring a move
       (both default push-in)                 -> validator advisory
  BAD  two adjacent DocPages, both declaring
       push-in explicitly                     -> validator advisory
  BAD  two adjacent DocPages, both pan-v      -> validator advisory
  GOOD push-in then pan-v                     -> validator exit 0
  GOOD pan-v, pan-h, pan-v (the repeat is
       not adjacent)                          -> validator exit 0
  GOOD a single DocPage                       -> validator exit 0

Usage: python3 tools/fixbuild_adjacency_negative_tests.py
Exit 0 when every expectation holds.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
VALIDATOR = HERE / "validate_shotlist.py"

CREDIT = "Gazette of the United States · Public domain"


# v2.11 Batch 8 (CE-B8-1): the band surface converts to
# Class I — main() measures the drawn page and derives
# the band for the passage the old authored band covered
# (full-image (0.1087, 0.4075)-(0.8913, 0.5925)); the
# derived props live here and doc_props merges them.
_DERIVED = {}


def doc_props(move=None):
    props = {
        "docAspect": 0.632,
        **_DERIVED,
        "caption": {"text": "THE ACT OF MARCH 15, 1837",
                    "reveal": [0.4, 1.0], "out": 5.8},
        "focus": {"x0": 0.06, "y0": 0.34, "x1": 0.94, "y1": 0.66},
        "crop": {"x0": 0.0, "y0": 0.30, "x1": 0.9272, "y1": 0.70},
    }
    if move is not None:
        props["camera_move"] = move
    return props


def doc_shot(idx, move, start):
    return {
        "shot_id": f"ADJ_{idx}",
        "template": "DocPage",
        "start": start, "end": start + 6.0, "duration_s": 6.0,
        "narration": {"cue_id": f"C{idx}"},
        "asset_id": f"page-{idx}",
        "asset": {"file": f"page-{idx}.jpg"},
        "credit": CREDIT,
        "props": doc_props(move),
    }


def main() -> int:
    fails = []

    def expect(name, cond, detail=""):
        print(f"{'PASS' if cond else 'FAIL'}: {name}"
              + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            fails.append(f"{name}: {detail}")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        assets = td / "assets"
        assets.mkdir()
        pool_assets = {}
        for i in (1, 2, 3):
            # v2.9: the page carries drawn text lines inside
            # the text_block — a solid-colour stand-in is not
            # a measurement of anything (B-F2 ink check).
            from PIL import ImageDraw
            # v2.12 (edge-grid P0): document recipe
            # (warm paper / dark ink) — the old
            # dark-on-dark page deviates 0.078 in linear
            # light, under B17-6's 0.09 ink floor, and
            # the shared measurer read it as inkless.
            img = Image.new("RGB", (632, 1000),
                            (232, 224, 205))
            dr = ImageDraw.Draw(img)
            for row in range(6):
                y = 420 + row * 28
                # v2.11 Batch 8 (CE-B8-1): word-bar
                # segments, not single strokes — a solid
                # 470 px stroke is furniture to the shared
                # measurer and the page would measure as
                # inkless; the bars are the text the band
                # derivation grounds on.
                x = 80
                while x < 550:
                    seg = min(x + 70, 550)
                    dr.rectangle([x, y, seg, y + 7],
                                 fill=(40, 36, 30))
                    x = seg + 10
            img.save(assets / f"page-{i}.jpg")
            # v2.11 Batch 8 (CE-B8-1): the pool block is
            # the page's real measurement (the L418
            # fixture-correction pattern, completed): the
            # hand-shaped block cannot ground a derivation.
            import measure_text_block as _mtb
            _tb = _mtb.measure(assets / f"page-{i}.jpg")
            if i == 1:
                _rows = [j for j, b in
                         enumerate(_tb["line_boxes"])
                         if min(b[3], 0.5925)
                         - max(b[1], 0.4075)
                         >= 0.4 * (b[3] - b[1])]
                _span = [_rows[0], _rows[-1]]
                _rec = _mtb.derive_band(
                    assets / "page-1.jpg", _tb,
                    {"lines": _span},
                    view={"x0": 0.0, "y0": 0.30,
                          "x1": 0.9272, "y1": 0.70})
                _DERIVED.update({
                    "passage": {"lines": _span},
                    "band_derived": _rec})
            pool_assets[f"page-{i}"] = {
                "file": f"page-{i}.jpg", "verdict": "PASS",
                "audit_verdict": "PASS",
                "identity_as_read": "A newspaper page of the Gazette "
                                    "of the United States, 1792.",
                "narration_line": "the bankers met at noon",
                "credit": CREDIT, "content_class": "document",
                "text_block": _tb,
            }
        (td / "pool.json").write_text(json.dumps(
            {"synthetic": True, "assets": pool_assets}))

        def validate(shots):
            (td / "cues.json").write_text(json.dumps({"spans": [
                {"id": f"C{i}", "span_start": 6.0 * (i - 1),
                 "span_end": 6.0 * i, "text": "the bankers met at noon"}
                for i in range(1, len(shots) + 1)]}))
            # v2.11 (CE-2): narration matching the cues, so
            # the F-31 narration binding runs without
            # becoming the variable under test.
            (td / "narr.txt").write_text(
                "the bankers met at noon\n" * len(shots))
            (td / "shotlist.json").write_text(json.dumps(
                {"episode": "ADJ-TEST", "fps": 30, "shots": shots}))
            r = subprocess.run(
                [sys.executable, str(VALIDATOR),
                 "--shotlist", str(td / "shotlist.json"),
                 "--pool", str(td / "pool.json"),
                 "--cues", str(td / "cues.json"),
                 "--narration", str(td / "narr.txt"),
                 "--assets-dir", str(assets)],
                capture_output=True, text=True)
            return r.returncode, (r.stdout or "") + (r.stderr or "")

        def case(name, shots, want_rc, want_fragment=None):
            rc, out = validate(shots)
            ok = rc == want_rc and (
                want_fragment is None
                or (want_fragment in out
                    and "VALIDATOR ADVISORY FAIL" in out))
            expect(name, ok,
                   f"exit {rc} (want {want_rc}); fragment "
                   f"{want_fragment!r} present: "
                   f"{want_fragment in out if want_fragment else '-'}; "
                   f"out: {out[-400:]}")

        case("BAD adjacent DocPages, both undeclared (default push-in)",
             [doc_shot(1, None, 0.0), doc_shot(2, None, 6.0)],
             0, "camera move 'push-in' repeats the adjacent")
        case("BAD adjacent DocPages, both declared push-in",
             [doc_shot(1, "push-in", 0.0), doc_shot(2, "push-in", 6.0)],
             0, "camera move 'push-in' repeats the adjacent")
        case("BAD adjacent DocPages, both pan-v",
             [doc_shot(1, "pan-v", 0.0), doc_shot(2, "pan-v", 6.0)],
             0, "camera move 'pan-v' repeats the adjacent")
        case("GOOD adjacent DocPages, push-in then pan-v",
             [doc_shot(1, "push-in", 0.0), doc_shot(2, "pan-v", 6.0)], 0)
        case("GOOD pan-v, pan-h, pan-v (repeat not adjacent)",
             [doc_shot(1, "pan-v", 0.0), doc_shot(2, "pan-h", 6.0),
              doc_shot(3, "pan-v", 12.0)], 0)
        case("GOOD a single DocPage",
             [doc_shot(1, "push-in", 0.0)], 0)

    if fails:
        print(f"\nADJACENCY TESTS FAIL ({len(fails)}):")
        for f in fails:
            print(f"  - {f}")
        return 1
    print("\nADJACENCY TESTS PASS: adjacent same-move DocPages "
          "reported advisory; "
          "varied or non-adjacent moves pass")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
