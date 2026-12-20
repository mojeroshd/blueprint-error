#!/usr/bin/env python3
"""Negative tests for check_render section J (single-line text
completeness, library v2.5; fail-closed coverage v2.6).

The fixture is E9_16's REAL shotlist shot + manifest shot (the
shot whose label "the Fed's gold count" lost its last word in
the v2.4 render). The segment video is synthetic: a static
960x540 frame carrying the label drawn in full (must PASS) or
cut after "the Fed's gold" — the v2.4 defect, simulated (must
FAIL section J, naming the element). The drawing font is any
system TTF: section J measures ink span against the manifest's
own recorded width, so the fixture self-calibrates the drawn
size to the manifest's expected ink width.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECK = HERE / "check_render.py"

SHOTLIST_SHOT = json.loads(r'''{"shot_id": "E9_16", "start": 185.43333333333334, "end": 198.43333333333334, "duration_s": 13.0, "narration": {"cue_ids": ["E9_041", "E9_042", "E9_043"]}, "template": "NumberCard", "props": {"value": {"text": "$10.2B", "count": true, "anchors": [{"at": 9.708, "value": 0}, {"at": 11.008, "value": 10.2}], "out": 13.0}, "label": {"text": "the Fed's gold count", "reveal": [9.708, 10.408], "out": 13.0}, "focal": {"x": 0.5, "y": 0.5}}, "asset_id": "vault", "asset": {"file": "vault.jpg"}, "credit": "A bank vault door \u2014 Carol M. Highsmith, Library of Congress"}''')
MANIFEST_SHOT = json.loads(r'''{"shot_id": "E9_16", "template": "NumberCard", "elements": [{"id": "E9_16:credit", "shot_id": "E9_16", "kind": "credit", "text": "A bank vault door \u2014 Carol M. Highsmith, Library of Congress", "fontKey": "garamond400", "fontSize": 26, "letterSpacing": 0.6, "plate": true, "rule": {"w": 3, "h": 33.93, "gap": 12, "padX": 18, "padY": 9, "side": "left"}, "bbox": {"x": 63.36, "y": 983.79, "w": 734.41, "h": 51.93}, "frames": {"from": 5, "to": 387}}, {"id": "E9_16:photo", "shot_id": "E9_16", "kind": "photo", "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080}, "frames": {"from": 0, "to": 390}, "plate": false, "camera": {"scaleFrom": 1.04, "scaleTo": 1.2, "txFrom": -1.2, "txTo": 1.2}, "focal": {"x": 0.5, "y": 0.5}}, {"id": "E9_16:value-plate", "shot_id": "E9_16", "kind": "plate", "plate": true, "frosted": true, "bbox": {"x": 682.9, "y": 361.23, "w": 554.21, "h": 227.95}, "frames": {"from": 287, "to": 390}}, {"id": "E9_16:value", "shot_id": "E9_16", "kind": "text", "role": "value", "text": "$10.2B", "fontKey": "playfair900", "fontSize": 150, "plate": true, "bbox": {"x": 706.9, "y": 375.23, "w": 506.21, "h": 199.95}, "frames": {"from": 291, "to": 390}, "anchors": [{"value": 0, "at": 9.708}, {"value": 10.2, "at": 11.008}]}, {"id": "E9_16:value-label-plate", "shot_id": "E9_16", "kind": "plate", "plate": true, "frosted": true, "bbox": {"x": 787.47, "y": 581.17, "w": 345.06, "h": 72.37}, "frames": {"from": 287, "to": 390}}, {"id": "E9_16:value-label", "shot_id": "E9_16", "kind": "text", "role": "value-label", "text": "the Fed's gold count", "fontKey": "garamond400", "fontSize": 34, "plate": true, "bbox": {"x": 811.47, "y": 595.17, "w": 297.06, "h": 44.37}, "frames": {"from": 291, "to": 390}}]}''')

LABEL = "the Fed's gold count"
PARTIAL = "the Fed's gold"
# label bbox at manifest scale (1920x1080); video is 960x540.
LB = MANIFEST_SHOT["elements"]
LABEL_EL = next(e for e in LB if e["id"].endswith(":value-label"))
VALUE_EL = next(e for e in LB if e["id"].endswith(":value"))
CREDIT_EL = next(e for e in LB if e["id"].endswith(":credit"))
B = LABEL_EL["bbox"]


def fit_font(text, el):
    """Largest DejaVu size whose ink span for `text` stays at or
    under the element's expected ink width at half scale — the
    fixture draws with a foreign font, so it calibrates against
    the manifest's own expectation, exactly as section J does."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    metrics = json.loads((HERE.parent / "src" / "font-metrics.json")
                         .read_text())
    face = metrics[el["fontKey"]]
    bearings = (face["ink"][text[0]][0]
                + (face["widths"][text[-1]]
                   - face["ink"][text[-1]][1]))
    # Calibrate to the text's OWN expected ink (section J's
    # text_ink_expected_px), not the element bbox: the F1 ™
    # case lengthens the manifest text without widening the
    # fixture bbox, so a bbox-derived target drew the full
    # label at 260px against a 296px expectation (0.878x,
    # under the 0.88 floor) and the complete line false-failed.
    # Real layout widens the box for the longer string; the
    # drawn ink must match what J expects for THIS text.
    expected_half = ((sum(face["widths"][ch] for ch in text)
                      - bearings)
                     / 1000.0 * el["fontSize"]) / 2
    font = None
    for size in range(8, 220):
        f = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size)
        probe = Image.new("L", (900, 300), 0)
        pd = ImageDraw.Draw(probe)
        pd.text((5, 5), text, fill=255, font=f)
        arr = np.asarray(probe)
        cols = np.nonzero((arr > 0).sum(axis=0) >= 2)[0]
        if len(cols) and (cols[-1] - cols[0] + 1) <= expected_half:
            font = f
        elif font is not None:
            break
    assert font is not None, f"no font size fits {text!r}"
    return font


def draw_frame(text, path, calib_text=None, value_text=None,
               value_calib=None):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (960, 540), (24, 24, 26))
    d = ImageDraw.Draw(img)
    # the label's plate, at half scale
    d.rectangle([B["x"] / 2 - 12, B["y"] / 2 - 7,
                 B["x"] / 2 + B["w"] / 2 + 12, B["y"] / 2 + B["h"] / 2 + 7],
                fill=(36, 36, 38))
    vb = VALUE_EL["bbox"]
    d.rectangle([vb["x"] / 2 - 12, vb["y"] / 2 - 7,
                 vb["x"] / 2 + vb["w"] / 2 + 12,
                 vb["y"] / 2 + vb["h"] / 2 + 7], fill=(36, 36, 38))
    d.text((vb["x"] / 2, vb["y"] / 2 + 2),
           VALUE_EL["text"] if value_text is None else value_text,
           fill=(232, 213, 163),
           font=fit_font(VALUE_EL["text"] if value_calib is None
                         else value_calib, VALUE_EL))
    d.text((B["x"] / 2, B["y"] / 2 + 2), text, fill=(232, 213, 163),
           font=fit_font(LABEL if calib_text is None else calib_text,
                         LABEL_EL))
    cb = CREDIT_EL["bbox"]
    d.text((cb["x"] / 2, cb["y"] / 2 + 2), CREDIT_EL["text"],
           fill=(232, 213, 163),
           font=fit_font(CREDIT_EL["text"], CREDIT_EL))
    img.save(path)


def run_case(text, manifest_label=None, manifest_value=None,
             drawn_value=None, calib_label=None, calib_value=None):
    man = json.loads(json.dumps(MANIFEST_SHOT))
    if manifest_label is not None:
        next(e for e in man["elements"]
             if e["id"].endswith(":value-label"))["text"] = \
            manifest_label
    if manifest_value is not None:
        next(e for e in man["elements"]
             if e["id"].endswith(":value"))["text"] = manifest_value
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        frame = td / "frame.png"
        draw_frame(text, frame,
                   calib_text=(manifest_label if calib_label is None
                               else calib_label),
                   value_text=drawn_value,
                   value_calib=(manifest_value if calib_value is None
                                else calib_value))
        video = td / "seg.mp4"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i",
             str(frame), "-frames:v", "420", "-pix_fmt", "yuv420p",
             str(video)], check=True, stdin=subprocess.DEVNULL)
        (td / "shotlist.json").write_text(json.dumps(
            {"episode": "FIXTURE", "shots": [SHOTLIST_SHOT]}))
        (td / "manifest.json").write_text(json.dumps(
            {"env": {"width": 1920, "height": 1080, "fps": 30},
             "shots": [man]}))
        (td / "segments.json").write_text(json.dumps(
            [{"video": str(video),
              "shots": [{"shot_id": "E9_16", "start_frame": 0}]}]))
        out = td / "outcomes.json"
        r = subprocess.run(
            [sys.executable, str(CHECK),
             "--shotlist", str(td / "shotlist.json"),
             "--manifest", str(td / "manifest.json"),
             "--segments", str(td / "segments.json"),
             "--outcomes-out", str(out)],
            capture_output=True, text=True)
        oc = json.loads(out.read_text())
        j_lines = [f["line"] for f in oc["failures"]
                   if "text completeness" in f["line"]]
        return oc["sections"]["J"]["outcome"], j_lines


def run_custom(mutate, draw_lines):
    """Section J case with a mutated label element and
    explicitly drawn lines [(text, calib_text, y_offset_half)].
    L3 (2026-12-20): statement/timed and multi-line elements
    were skipped by J entirely."""
    from PIL import Image, ImageDraw
    man = json.loads(json.dumps(MANIFEST_SHOT))
    el = next(e for e in man["elements"]
              if e["id"].endswith(":value-label"))
    mutate(el)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        img = Image.new("RGB", (960, 540), (24, 24, 26))
        d = ImageDraw.Draw(img)
        vb = VALUE_EL["bbox"]
        d.rectangle([vb["x"] / 2 - 12, vb["y"] / 2 - 7,
                     vb["x"] / 2 + vb["w"] / 2 + 12,
                     vb["y"] / 2 + vb["h"] / 2 + 7],
                    fill=(36, 36, 38))
        d.text((vb["x"] / 2, vb["y"] / 2 + 2), VALUE_EL["text"],
               fill=(232, 213, 163),
               font=fit_font(VALUE_EL["text"], VALUE_EL))
        for text, calib, dy in draw_lines:
            d.text((B["x"] / 2, B["y"] / 2 + 2 + dy), text,
                   fill=(232, 213, 163),
                   font=fit_font(calib, LABEL_EL))
        cb = CREDIT_EL["bbox"]
        d.text((cb["x"] / 2, cb["y"] / 2 + 2),
               CREDIT_EL["text"], fill=(232, 213, 163),
               font=fit_font(CREDIT_EL["text"], CREDIT_EL))
        frame = td / "frame.png"
        img.save(frame)
        video = td / "seg.mp4"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i",
             str(frame), "-frames:v", "420", "-pix_fmt", "yuv420p",
             str(video)], check=True, stdin=subprocess.DEVNULL)
        (td / "shotlist.json").write_text(json.dumps(
            {"episode": "FIXTURE", "shots": [SHOTLIST_SHOT]}))
        (td / "manifest.json").write_text(json.dumps(
            {"env": {"width": 1920, "height": 1080, "fps": 30},
             "shots": [man]}))
        (td / "segments.json").write_text(json.dumps(
            [{"video": str(video),
              "shots": [{"shot_id": "E9_16", "start_frame": 0}]}]))
        out = td / "outcomes.json"
        subprocess.run(
            [sys.executable, str(CHECK),
             "--shotlist", str(td / "shotlist.json"),
             "--manifest", str(td / "manifest.json"),
             "--segments", str(td / "segments.json"),
             "--outcomes-out", str(out)],
            capture_output=True, text=True)
        oc = json.loads(out.read_text())
        j_lines = [f["line"] for f in oc["failures"]
                   if "text completeness" in f["line"]]
        return oc["sections"]["J"]["outcome"], j_lines


def main() -> int:
    fails = 0

    def expect(name, cond, detail=""):
        nonlocal fails
        print(("PASS " if cond else "FAIL ") + name
              + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            fails += 1

    outcome, lines = run_case(LABEL)
    expect("full label: section J passes", outcome == "PASS",
           f"J={outcome} lines={lines}")
    outcome, lines = run_case(PARTIAL)
    expect("clipped label: section J fails", outcome == "FAIL",
           f"J={outcome}")
    expect("clipped label: failure names the element",
           any("E9_16:value-label" in ln for ln in lines),
           f"lines={lines}")

    # --- F1 (v2.6): the ™ cases. Before v2.6 the trailing ™ made
    # section J skip the element silently (1 checked instead of
    # 2) and the clipped variant PASSED. ™ is baked into the ink
    # tables since v2.6, so the element is judged on its span.
    tm_label = LABEL + "™"
    outcome, lines = run_case(tm_label, manifest_label=tm_label)
    expect("F1: full label + trailing ™ is JUDGED and passes",
           outcome == "PASS", f"J={outcome} lines={lines}")
    outcome, lines = run_case(PARTIAL + "™", manifest_label=tm_label)
    expect("F1: clipped label + trailing ™ FAILS section J",
           outcome == "FAIL"
           and any("E9_16:value-label" in ln for ln in lines),
           f"J={outcome} lines={lines}")

    # --- F1/F4 (v2.6): glyphs the production fonts do not carry
    # at all (‡ in every face; Greek in the Playfair faces) are
    # UNJUDGEABLE — a failure line, never a silent skip.
    outcome, lines = run_case(LABEL + "‡",
                              manifest_label=LABEL + "‡",
                              calib_label=LABEL)
    expect("F1: label ending in ‡ (absent from all faces) FAILS "
           "as UNJUDGEABLE naming U+2021",
           outcome == "FAIL"
           and any("UNJUDGEABLE" in ln and "U+2021" in ln
                   for ln in lines),
           f"J={outcome} lines={lines}")
    greek = "χρυσός"
    outcome, lines = run_case(LABEL, manifest_value=greek,
                              drawn_value=greek,
                              calib_value=VALUE_EL["text"])
    expect("F4: Greek value in a Playfair face (zero Greek "
           "metrics) FAILS as UNJUDGEABLE",
           outcome == "FAIL"
           and any("UNJUDGEABLE" in ln and "playfair900" in ln
                   for ln in lines),
           f"J={outcome} lines={lines}")
    # --- L3 (2026-12-20): statement (kinetic, word-timed)
    # elements were skipped by J; judged at the completion
    # probe frame, a clipped statement must FAIL and a
    # complete one PASS.
    def _statement(el):
        el["role"] = "statement"
        el["wordTimes"] = [{"text": w, "at": 9.8}
                           for w in LABEL.split()]
    outcome, lines = run_custom(
        _statement, [(LABEL, LABEL, 0)])
    expect("L3: complete statement passes section J",
           outcome == "PASS", f"J={outcome} lines={lines}")
    outcome, lines = run_custom(
        _statement, [(PARTIAL, LABEL, 0)])
    expect("L3: clipped statement FAILS section J naming it",
           outcome == "FAIL"
           and any("E9_16:value-label" in ln for ln in lines),
           f"J={outcome} lines={lines}")

    # --- L3: explicit two-line element judged on its final
    # line's band; final line clipped must FAIL.
    def _two_line(el):
        el["text"] = PARTIAL + "\ncount"
        el["bbox"] = dict(el["bbox"], h=el["bbox"]["h"] * 2)
    outcome, lines = run_custom(
        _two_line, [(PARTIAL, PARTIAL, 0),
                    ("count", "count", B["h"] / 2)])
    expect("L3: complete two-line element passes section J",
           outcome == "PASS", f"J={outcome} lines={lines}")
    outcome, lines = run_custom(
        _two_line, [(PARTIAL, PARTIAL, 0),
                    ("cou", "count", B["h"] / 2)])
    expect("L3: two-line final line clipped FAILS section J",
           outcome == "FAIL"
           and any("E9_16:value-label" in ln for ln in lines),
           f"J={outcome} lines={lines}")
    print("TEXT COMPLETENESS TESTS: "
          + ("PASS" if fails == 0 else f"{fails} FAILURES"))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
