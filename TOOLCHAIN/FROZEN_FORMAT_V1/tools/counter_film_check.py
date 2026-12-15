#!/usr/bin/env python3
"""Counter/reveal animation proven on rendered film frames
(owner 2026-12-15: prior fixes checked code/shotlist, not
the film, and a held 0 jumping to final shipped repeatedly;
correction round 2 extends the proof to reveal counters).

Judged on the FILM (OCR of extracted frames inside the
manifest value bbox when present, else the centre crop):

  * Anchored count leg (real-to-real): sampled at five
    points across the leg. The displayed value must move
    monotonically in the leg's direction (OCR noise within
    2% of the range forgiven), show an intermediate value,
    and never jump more than STEP_CEILING_FRAC of the whole
    range between consecutive samples — a held value that
    jumps to final fails the step ceiling and the
    intermediate check; a smooth count passes.
  * Reveal counter (value.reveal, no anchors): before the
    reveal onset the final value must NOT be on screen and
    no bare 0 may sit in its place; after onset (+0.75 s,
    past the fade) the final value MUST be on screen. A
    0-then-final film fails the before frame; an early
    final fails it too; a number that never appears fails
    the after frame (absence is never a pass).
  * Compare item: same before/after discipline at the
    item's `at` (final not before, final present after
    its count-up).

Exit 1 on any failure, including OCR finding nothing where
a number must be. Usage:
  counter_film_check.py FILM SHOTLIST [MANIFEST]
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

STEP_CEILING_FRAC = 0.60
BEFORE_OFFSET_S = 0.35
AFTER_OFFSET_S = 0.75


def _parse_ocr_numbers(text):
    """Numbers as whole tokens: a thousands group is ONE
    number ('32,500,000' -> 32500000, never a bare 0 from its
    last group — the E21_51 background-document false zero,
    round 3). Letter-o is not a digit here: the bbox OCR
    whitelist below makes tesseract read the glyph as 9/8/0
    itself ('$95B', '800M'); mapping o->0 turned '$o5B' into
    a held 5 and 'SSooM' into 0 (E21_17/52)."""
    nums = []
    for tok in re.findall(
            r"[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?", text):
        try:
            nums.append(float(tok.replace(",", "")))
        except ValueError:
            pass
    return nums


def ocr_numbers(film, t, tmp, bbox=None):
    """OCR one frame. With a manifest bbox the crop is the
    number plate region ONLY and tesseract reads it as the
    single display line it is (psm 7 + digit whitelist):
    background document/photo texture inside the plate area
    is multi-line small print, which psm 7 does not read as
    a held number, while the plate's own large display line
    reads exactly (measured on the E21 round-2 film:
    $2.90/$11.65/$95B/800M correct, before-reveal frames
    empty; psm 11 sparse text read the background and
    garbled the display). Without a bbox (legacy manifest)
    the centre crop keeps psm 11 — absence of the plate
    record is not silently upgraded."""
    png = Path(tmp) / "f.png"
    if bbox:
        crop = (f"crop={int(bbox['w'])}:{int(bbox['h'])}:"
                f"{int(bbox['x'])}:{int(bbox['y'])},scale=960:-1")
        # Two single-line modes, unioned: psm 7 reads
        # $95B where psm 8 reads $05B; psm 8 reads $800M
        # where psm 7 drops a zero at some crop offsets
        # (both measured on the round-2 film). Before-reveal
        # background reads empty under both.
        ocr = [["tesseract", str(png), "stdout", "--psm", m,
                "-c", "tessedit_char_whitelist="
                      "0123456789.,$MB%-"]
               for m in ("7", "8")]
    else:
        crop = "crop=iw*0.6:ih*0.5:iw*0.2:ih*0.25,scale=1152:-1"
        ocr = [["tesseract", str(png), "stdout",
                "--psm", "11"]]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss",
                    f"{max(0.0, t):.3f}", "-i", str(film),
                    "-frames:v", "1", "-vf", crop, str(png)],
                   check=True, capture_output=True)
    nums = []
    for cmd in ocr:
        r = subprocess.run(cmd, capture_output=True,
                           text=True)
        nums += _parse_ocr_numbers(r.stdout)
    return nums


def _display_core(text, value=None):
    """The number as displayed ('$11.65' -> 11.65, '6M' -> 6,
    '$2-3B' -> 3): OCR reads display cores, not base values."""
    if isinstance(text, str):
        m = re.search(r"([\d,]+(?:\.\d+)?)\s*$",
                      text.strip().rstrip("%MkKBxX"))
        if m:
            return float(m.group(1).replace(",", ""))
        m = re.search(r"([\d,]+(?:\.\d+)?)", text)
        if m:
            return float(m.group(1).replace(",", ""))
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _near(nums, target, tol):
    return any(abs(n - target) <= tol for n in nums)


def _judge_reveal(film, tmp, sid, what, shot_start, onset_rel,
                  final_core, bbox, fails, checked):
    """Before/after OCR discipline for one reveal."""
    if final_core is None:
        fails.append(f"{sid}: {what} has no readable final "
                     f"value — cannot prove on film")
        return checked
    tol = max(0.51, abs(final_core) * 0.02)
    onset = shot_start + onset_rel
    if onset_rel - BEFORE_OFFSET_S >= 0.05:
        checked += 1
        before = ocr_numbers(film, onset - BEFORE_OFFSET_S,
                             tmp, bbox)
        if _near(before, final_core, tol) \
                and abs(final_core) > tol:
            fails.append(
                f"{sid}: {what} final value {final_core:g} "
                f"already on film {BEFORE_OFFSET_S}s before "
                f"its reveal onset {onset_rel:.2f}s "
                f"(OCR {before}) — early reveal")
        elif _near(before, 0.0, 0.01) \
                and abs(final_core) > tol:
            fails.append(
                f"{sid}: {what} shows 0 before its reveal "
                f"onset {onset_rel:.2f}s (OCR {before}) — "
                f"fabricated zero held, then jump")
    checked += 1
    after = ocr_numbers(film, onset + AFTER_OFFSET_S, tmp,
                        bbox)
    if not _near(after, final_core, tol):
        fails.append(
            f"{sid}: {what} final value {final_core:g} not "
            f"on film by onset+{AFTER_OFFSET_S}s "
            f"(OCR {after}) — reveal never lands")
    return checked


def _judge_leg(film, tmp, sid, shot_start, a0, a1, bbox,
               fails, checked):
    lo, hi = sorted((a0["value"], a1["value"]))
    span = a1["at"] - a0["at"]
    if span <= 0:
        fails.append(f"{sid}: counter leg "
                     f"{a0['value']}->{a1['value']} has "
                     f"non-positive span {span:.2f}s")
        return checked
    checked += 1
    samples = []
    for f in (0.15, 0.35, 0.55, 0.75, 0.95):
        t = shot_start + a0["at"] + span * f
        nums = ocr_numbers(film, t, tmp, bbox)
        expected = a0["value"] + (a1["value"] - a0["value"]) * f
        cands = [n for n in nums
                 if lo - 0.05 * (hi - lo) <= n
                 <= hi + 0.05 * (hi - lo)]
        pick = min(cands, key=lambda n: abs(n - expected)) \
            if cands else None
        samples.append(pick)
    seen = [n for n in samples if n is not None]
    between = [n for n in seen
               if lo + 0.02 * (hi - lo) < n
               < hi - 0.02 * (hi - lo)]
    if not between:
        fails.append(
            f"{sid}: counter {a0['value']}->{a1['value']} "
            f"shows no intermediate value on film "
            f"(samples {samples}) — held then jumps")
        return checked
    direction = 1 if a1["value"] > a0["value"] else -1
    noise = 0.02 * (hi - lo)
    for x, y in zip(samples, samples[1:]):
        if x is None or y is None:
            continue
        if direction * (y - x) < -noise:
            fails.append(
                f"{sid}: counter {a0['value']}->"
                f"{a1['value']} is not monotonic on film "
                f"(samples {samples})")
            return checked
        if abs(y - x) > STEP_CEILING_FRAC * (hi - lo):
            fails.append(
                f"{sid}: counter {a0['value']}->"
                f"{a1['value']} jumps {x:g}->{y:g} between "
                f"samples (step ceiling "
                f"{STEP_CEILING_FRAC:.0%} of range; samples "
                f"{samples}) — held-jump, not a smooth count")
            return checked
    print(f"OK {sid} {a0['value']}->{a1['value']} "
          f"samples {samples}")
    return checked


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) < 2:
        print("usage: counter_film_check.py FILM SHOTLIST "
              "[MANIFEST]", file=sys.stderr)
        return 2
    film = argv[0]
    shotlist = json.loads(Path(argv[1]).read_text())
    manifest = json.loads(Path(argv[2]).read_text()) \
        if len(argv) > 2 else {"shots": []}
    bboxes = {}
    compare_bboxes = {}
    for ms in manifest.get("shots", []):
        for e in ms.get("elements", []):
            eid = str(e.get("id", ""))
            if eid.endswith(":value"):
                bboxes[ms["shot_id"]] = e.get("bbox")
            m = re.search(r":compare-value-(\d+)$", eid)
            if m:
                # A compare item is judged inside its OWN
                # value box, never the centre crop (round 3:
                # the centre crop read both bars, labels and
                # delta as a held 0 and missed $2.90/$11.65
                # entirely on E21_06).
                compare_bboxes[(ms["shot_id"],
                                int(m.group(1)))] = \
                    e.get("bbox")
    fails, checked = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        for s in shotlist["shots"]:
            props = s.get("props") or {}
            v = props.get("value") or {}
            bbox = bboxes.get(s["shot_id"])
            anchors = v.get("anchors") or []
            if anchors:
                for i in range(1, len(anchors)):
                    a0, a1 = anchors[i - 1], anchors[i]
                    if a0["value"] == a1["value"]:
                        continue
                    checked = _judge_leg(
                        film, tmp, s["shot_id"], s["start"],
                        a0, a1, bbox, fails, checked)
            elif v.get("reveal"):
                checked = _judge_reveal(
                    film, tmp, s["shot_id"], "value reveal",
                    s["start"], float(v["reveal"][0]),
                    _display_core(v.get("text"),
                                  v.get("value")),
                    bbox, fails, checked)
            compare = props.get("compare") or {}
            for i, item in enumerate(
                    compare.get("items") or []):
                checked = _judge_reveal(
                    film, tmp, s["shot_id"],
                    f"compare item {i} "
                    f"({item.get('label')!r})",
                    s["start"], float(item.get("at") or 0),
                    _display_core(item.get("text"),
                                  item.get("value")),
                    compare_bboxes.get((s["shot_id"], i)),
                    fails, checked)
    print(f"counter_film_check: {checked} film checks, "
          f"{len(fails)} failed")
    for f in fails:
        print("FAIL", f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
