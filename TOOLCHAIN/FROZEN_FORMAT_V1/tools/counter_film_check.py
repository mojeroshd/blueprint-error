#!/usr/bin/env python3
"""Counter/reveal animation proven on rendered film frames
(owner 2026-12-15: prior fixes checked code/shotlist, not
the film, and a held 0 jumping to final shipped repeatedly;
correction round 2 extends the proof to reveal counters).

Judged on the FILM (OCR of extracted frames inside the
manifest value bbox; a missing bbox FAILs closed):

  * Anchored count leg (real-to-real): sampled at five
    points across the leg plus both anchor landings. Every
    sample must OCR a value tracking the renderer's
    smoothstep count within 12% of the range, move
    monotonically (2% noise forgiven), show an intermediate
    value, and never jump more than STEP_CEILING_FRAC of
    the range between samples — held-then-jump, two-step
    jumps and wrong-endpoint counts fail (all three passed
    the old intermediate+60%-step test, 2026-12-15 plants).
  * Reveal counter (value.reveal, no anchors): before the
    reveal onset the final value must NOT be on screen and
    no zero-ish value may sit in its place (sampled even
    for onsets under 0.4 s — the old code skipped the
    before frame there and an early/zero plant passed);
    by onset+0.4 s the final value MUST be on screen
    (opacity lands in 5 frames; the old +0.75 s let a
    0.6 s-late reveal pass) and must still be there at a
    persistence sample (a final shown only around the
    after instant fails).
  * Compare item: same discipline at the item's `at`,
    after sample past its 0.8 s count-up.
  * Pre-onset INK proof (audit 2026-12-15): OCR alone is
    blind to a bare 0 glyph, so every reveal/compare/
    first-anchor leg also samples the plate region BEFORE
    its onset (or, for an onset at the shot's start, just
    after it, where the final ink must already match) and
    judges digit-height ink components against the
    post-onset digit band — small background print does
    not count, a bare 0 does.
  * Absence is never a pass: a value element with no
    reveal and no two distinct anchors, a missing manifest
    value/compare bbox (the old centre-crop OCR fallback
    accepted a 0-then-final plant, and without a bbox the
    ink proof cannot run), an empty shotlist, or zero
    film checks all FAIL.

Exit 1 on any failure, including OCR finding nothing where
a number must be. Usage:
  counter_film_check.py FILM SHOTLIST [MANIFEST]
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

STEP_CEILING_FRAC = 0.45
BEFORE_OFFSET_S = 0.15
AFTER_OFFSET_S = 0.4
COMPARE_AFTER_OFFSET_S = 0.95
TRACK_TOL_FRAC = 0.12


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
        try:
            r = subprocess.run(cmd, capture_output=True,
                               text=True)
        except OSError as exc:
            # Fail closed: main() refuses up front when
            # tesseract is absent; a direct caller must not
            # read empty OCR as "value absent".
            raise RuntimeError(
                f"tesseract unavailable: {exc}") from exc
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


# ---- pre-onset ink proof (audit 2026-12-15) ----
INK_DELTA = 48          # luma distance from crop median = ink
INK_MIN_BAND_FRAC = 0.5  # component height vs post digit band


def _crop_gray(film, t, tmp, bbox, name):
    """Native-bbox grayscale crop as rows of ints (downscaled
    to <=480 px wide; ratios are what the ink proof judges),
    or None when extraction fails."""
    png = Path(tmp) / name
    crop = (f"crop={int(bbox['w'])}:{int(bbox['h'])}:"
            f"{int(bbox['x'])}:{int(bbox['y'])}")
    r = subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-ss",
         f"{max(0.0, t):.3f}", "-i", str(film),
         "-frames:v", "1", "-vf", crop, str(png)],
        capture_output=True)
    if r.returncode != 0 or not png.exists():
        return None
    try:
        from PIL import Image
        img = Image.open(png).convert("L")
    except Exception:
        return None
    if img.width > 480:
        img = img.resize(
            (480, max(1, round(img.height * 480 / img.width))))
    w, h = img.size
    px = list(img.getdata())
    return [px[i * w:(i + 1) * w] for i in range(h)]


def _ink_mask(arr):
    flat = sorted(v for row in arr for v in row)
    med = flat[len(flat) // 2] if flat else 0
    return [[abs(v - med) > INK_DELTA for v in row]
            for row in arr]


def _components(mask):
    """4-connected ink components: [{x,y,w,h,area,fill}]."""
    h = len(mask)
    w = len(mask[0]) if h else 0
    seen = [[False] * w for _ in range(h)]
    out = []
    for y in range(h):
        for x in range(w):
            if not mask[y][x] or seen[y][x]:
                continue
            stack, area = [(x, y)], 0
            x0 = x1 = x
            y0 = y1 = y
            seen[y][x] = True
            while stack:
                cx, cy = stack.pop()
                area += 1
                x0, x1 = min(x0, cx), max(x1, cx)
                y0, y1 = min(y0, cy), max(y1, cy)
                for nx, ny in ((cx + 1, cy), (cx - 1, cy),
                               (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < w and 0 <= ny < h \
                            and mask[ny][nx] \
                            and not seen[ny][nx]:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            cw, ch = x1 - x0 + 1, y1 - y0 + 1
            out.append({"x": x0, "y": y0, "w": cw, "h": ch,
                        "area": area,
                        "fill": area / max(1, cw * ch)})
    return out


def ink_digit_presence(pre, post):
    """Digit-height ink in the pre-onset crop, judged
    against the post-onset crop's digit band. Returns
    {present, components, iou, band_h} or None when the
    post crop carries no digit band to judge against
    (inconclusive — the caller fails closed). A component
    counts as digit ink when its height reaches half the
    post digit band (background small print sits far
    below), it is not a solid blob or a hairline, and its
    centre lies in/near the band. A bare 0 at display size
    counts; OCR never has to read it."""
    if not pre or not post or len(pre) != len(post) \
            or len(pre[0]) != len(post[0]):
        return None
    h, w = len(post), len(post[0])
    post_mask = _ink_mask(post)
    rows = [y for y in range(h)
            if sum(post_mask[y]) > max(2, 0.02 * w)]
    if not rows:
        return None
    band_y0, band_y1 = rows[0], rows[-1]
    band_h = band_y1 - band_y0 + 1
    if band_h < 8:
        return None
    pre_mask = _ink_mask(pre)
    comps = []
    for c in _components(pre_mask):
        cy = c["y"] + c["h"] / 2
        if c["h"] >= INK_MIN_BAND_FRAC * band_h \
                and c["h"] >= 0.22 * h \
                and c["w"] >= 0.04 * w \
                and 0.12 <= c["fill"] <= 0.80 \
                and band_y0 - 0.3 * band_h <= cy \
                <= band_y1 + 0.3 * band_h:
            comps.append(c)
    inter = union = 0
    for y in range(h):
        for x in range(w):
            a, b = pre_mask[y][x], post_mask[y][x]
            inter += a and b
            union += a or b
    # Digit-like interior components: a held bare 0 sits
    # inside the value bbox at digit height, digit aspect,
    # clear of the crop border. Period background ink that
    # merely crosses the bbox (E21 r8 honest frames:
    # E21_15 wide sign fragment w/h 1.68 h/band 0.55;
    # E21_47/51/52 building/window ink touching the crop
    # edge, h/band up to 1.79) is not a held number.
    digit_like = [
        c for c in comps
        if 0.75 <= c["h"] / band_h <= 1.35
        and 0.35 <= c["w"] / c["h"] <= 1.0
        and c["x"] > 2 and c["y"] > 2
        and c["x"] + c["w"] < w - 2
        and c["y"] + c["h"] < h - 2
        and abs(c["y"] + c["h"] / 2
                - (band_y0 + band_y1) / 2) <= 0.25 * band_h]
    return {"present": bool(comps), "components": comps,
            "digit_like": digit_like,
            "iou": inter / union if union else 0.0,
            "band_h": band_h}


def _pre_onset_sample(shot_start, onset_rel):
    """(time, mode) for the pre-onset proof. mode 'before':
    sample strictly before the onset (the plate region must
    carry no digit ink). An onset at the shot's start has
    no before-frame: mode 'at' samples just after onset,
    past the fade, where the FINAL ink must already be the
    ink on screen — a held 0 there fails the IoU/OCR test
    instead of passing unsampled (the old skip)."""
    if onset_rel >= 0.45:
        return shot_start + onset_rel - BEFORE_OFFSET_S, "before"
    if onset_rel >= 0.15:
        return shot_start + onset_rel - 0.10, "before"
    return shot_start + onset_rel + 0.15, "at"


def _judge_reveal(film, tmp, sid, what, shot_start, onset_rel,
                  final_core, bbox, fails, checked,
                  after_offset=AFTER_OFFSET_S, hold_until=None,
                  bbox_required=False):
    """Before/after/persistence OCR + ink discipline for one
    reveal. The before sample always runs (audit
    2026-12-15): OCR for the value (tight tol, zero-ish
    held value), ink components for the bare 0 OCR cannot
    read, and an at-onset sample when the onset sits at
    the shot's start. A missing bbox FAILs closed
    unconditionally (absence is never a pass);
    bbox_required is kept for existing callers."""
    if final_core is None:
        fails.append(f"{sid}: {what} has no readable final "
                     f"value — cannot prove on film")
        return checked
    if not bbox:
        fails.append(f"{sid}: {what} has no manifest value "
                     f"bbox — number unproven on film "
                     f"(absence is never a pass)")
        return checked + 1
    tol = max(0.051, abs(final_core) * 0.01)
    onset = shot_start + onset_rel
    checked += 1
    # Pre-onset sample always runs: _pre_onset_sample keeps
    # it strictly before the onset (0.15 s before for a
    # normal onset, 0.10 s for an early one) or, for an
    # onset at the shot's start, just after it in 'at'
    # mode where the final ink must already match.
    t_pre, mode = _pre_onset_sample(shot_start, onset_rel)
    before = ocr_numbers(film, t_pre, tmp, bbox)
    # Ink reference: sampled at/after the landing deadline
    # (max(after_offset, 0.75) past onset, bounded by the
    # hold) so a late-landing plant is still judged
    # against the final digit band; the landing deadline
    # itself is judged by the OCR after-sample below.
    post_t = onset + max(after_offset, 0.75)
    if hold_until is not None \
            and onset + after_offset < hold_until - 0.1 < post_t:
        post_t = hold_until - 0.1
    pre_arr = _crop_gray(film, t_pre, tmp, bbox, "pre.png")
    post_arr = _crop_gray(film, post_t, tmp, bbox, "post.png")
    ink = ink_digit_presence(pre_arr, post_arr) \
        if pre_arr and post_arr else None
    if ink is None:
        fails.append(
            f"{sid}: {what} pre-onset ink proof "
            f"inconclusive (plate crop unsamplable or no "
            f"post-onset digit band) — absence of proof "
            f"is not a pass")
    if mode == "before":
        # OCR alone reads period signage inside the value bbox
        # before the plate lands (E21_51 clock "11 57" read as
        # final 3; E21_15 "310" sign read as 0): an OCR hit
        # only fails when digit-height ink corroborates it.
        # A held bare 0 / early final has that ink AND its mask
        # overlaps the post-onset plate/digit mask (IoU >= 0.2);
        # period signage/building ink inside the bbox measured
        # IoU 0.03-0.11 on E21 r4 honest frames.
        if ink and ink["present"] and ink["iou"] >= 0.2 and _near(before, final_core, tol) \
                and abs(final_core) > tol:
            fails.append(
                f"{sid}: {what} final value {final_core:g} "
                f"already on film before its reveal onset "
                f"{onset_rel:.2f}s (OCR {before} at "
                f"{t_pre - shot_start:.2f}s) — early reveal")
        elif ink and ink["present"] and ink["iou"] >= 0.2 and any(abs(n) <= 0.51 for n in before) \
                and abs(final_core) > 0.51:
            fails.append(
                f"{sid}: {what} shows a zero-ish value "
                f"before its reveal onset {onset_rel:.2f}s "
                f"(OCR {before}) — fabricated zero held, "
                f"then jump")
        elif ink and ink["present"] and (
                ink["iou"] >= 0.2
                or 1 <= len(ink.get("digit_like", [])) <= 4):
            # Ink-only: a held bare 0 is 1-4 digit-like
            # interior components; period signage/building
            # ink inside the bbox is wide, edge-touching or
            # off-band-height (E21 r4/r8 honest frames,
            # IoU 0.03-0.11).
            fails.append(
                f"{sid}: {what} carries digit-height ink "
                f"({len(ink['components'])} component(s), "
                f"band {ink['band_h']}px) in the plate "
                f"region before its reveal onset "
                f"{onset_rel:.2f}s (OCR {before}) — a bare "
                f"0 / other number held before the reveal, "
                f"then jump")
    else:  # onset at shot start: final ink must be there
        if any(abs(n) <= 0.51 for n in before) \
                and not _near(before, final_core, tol) \
                and abs(final_core) > 0.51:
            fails.append(
                f"{sid}: {what} shows a zero-ish value at "
                f"its reveal onset {onset_rel:.2f}s "
                f"(OCR {before}) — fabricated zero held, "
                f"then jump")
        elif ink is not None and not ink["present"]:
            fails.append(
                f"{sid}: {what} final value {final_core:g} "
                f"absent at its declared onset "
                f"{onset_rel:.2f}s (no digit ink just after "
                f"onset) — it jumps in later than declared")
        elif ink and ink["iou"] < 0.35:
            fails.append(
                f"{sid}: {what} ink at its declared onset "
                f"{onset_rel:.2f}s does not match the final "
                f"value's ink (IoU {ink['iou']:.2f}) — "
                f"something else (held zero) sat there first")
    checked += 1
    after = ocr_numbers(film, onset + after_offset, tmp,
                        bbox)
    if not _near(after, final_core, tol):
        fails.append(
            f"{sid}: {what} final value {final_core:g} not "
            f"on film by onset+{after_offset}s "
            f"(OCR {after}) — reveal never lands / late")
        return checked
    if hold_until is not None:
        persist_t = min(hold_until - 0.2, onset + 2.0)
        if persist_t > onset + after_offset + 0.3:
            checked += 1
            persist = ocr_numbers(film, persist_t, tmp, bbox)
            if not _near(persist, final_core, tol):
                fails.append(
                    f"{sid}: {what} final value "
                    f"{final_core:g} gone by "
                    f"{persist_t - shot_start:.2f}s "
                    f"(OCR {persist}) — shown only around "
                    f"the landing instant, not held")
    return checked


def _judge_leg(film, tmp, sid, shot_start, a0, a1, bbox,
               fails, checked, first=False,
               bbox_required=False):
    # Missing bbox FAILs closed unconditionally (absence
    # is never a pass; the ink proof cannot run without
    # it). bbox_required kept for existing callers.
    if not bbox:
        fails.append(f"{sid}: counter "
                     f"{a0['value']}->{a1['value']} has no "
                     f"manifest value bbox — count unproven "
                     f"on film (absence is never a pass)")
        return checked + 1
    lo, hi = sorted((a0["value"], a1["value"]))
    span = a1["at"] - a0["at"]
    if span <= 0:
        fails.append(f"{sid}: counter leg "
                     f"{a0['value']}->{a1['value']} has "
                     f"non-positive span {span:.2f}s")
        return checked
    if first:
        # Pre-onset proof for the count's first anchor
        # (audit 2026-12-15): the value element fades in AT
        # anchors[0].at (layout win.rs), so before it the
        # plate region must carry no digit ink — a planted
        # held 0 fails on ink even when OCR cannot read it.
        checked += 1
        t_pre, mode = _pre_onset_sample(shot_start,
                                        float(a0["at"]))
        before = ocr_numbers(film, t_pre, tmp, bbox)
        pre_arr = _crop_gray(film, t_pre, tmp, bbox,
                             "leg-pre.png")
        post_arr = _crop_gray(
            film, shot_start + float(a1["at"]) + 0.15,
            tmp, bbox, "leg-post.png")
        ink = ink_digit_presence(pre_arr, post_arr) \
            if pre_arr and post_arr else None
        if ink is None:
            fails.append(
                f"{sid}: counter pre-onset ink proof "
                f"inconclusive (plate crop unsamplable "
                f"or no post-onset digit band) — absence "
                f"of proof is not a pass")
        if mode == "before":
            if ink and ink["present"] and ink["iou"] >= 0.2 and any(abs(n) <= 0.51 for n in before) \
                    and abs(a0["value"]) > 0.51:
                fails.append(
                    f"{sid}: counter shows a zero-ish "
                    f"value before its first anchor {a0['value']} at "
                    f"{a0['at']:.2f}s (OCR {before}) — "
                    f"fabricated zero held, then jump")
            elif ink and ink["present"] and (
                    ink["iou"] >= 0.2
                    or 1 <= len(ink.get("digit_like", [])) <= 4):
                fails.append(
                    f"{sid}: counter carries digit-height "
                    f"ink ({len(ink['components'])} "
                    f"component(s)) in the plate region "
                    f"before its first anchor "
                    f"{a0['value']} at {a0['at']:.2f}s "
                    f"(OCR {before}) — a bare 0 / other "
                    f"number held before the count")
        else:
            if any(abs(n) <= 0.51 for n in before) \
                    and abs(a0["value"]) > 0.51:
                fails.append(
                    f"{sid}: counter shows a zero-ish "
                    f"value at its first anchor {a0['value']} "
                    f"({a0['at']:.2f}s, OCR {before}) — "
                    f"fabricated zero held, then jump")
            elif ink is not None and not ink["present"]:
                fails.append(
                    f"{sid}: counter value absent at its "
                    f"declared first anchor {a0['value']} "
                    f"({a0['at']:.2f}s) — it jumps in later "
                    f"than declared")
    checked += 1
    samples = []
    for f in (0.15, 0.35, 0.55, 0.75, 0.95):
        t = shot_start + a0["at"] + span * f
        nums = ocr_numbers(film, t, tmp, bbox)
        # Renderer counts by smoothstep between anchors
        # (templates.tsx anchored count); a linear count is
        # within the tracking tolerance of it.
        e = f * f * (3 - 2 * f)
        expected = a0["value"] + (a1["value"] - a0["value"]) * e
        cands = [n for n in nums
                 if lo - 0.05 * (hi - lo) <= n
                 <= hi + 0.05 * (hi - lo)]
        pick = min(cands, key=lambda n: abs(n - expected)) \
            if cands else None
        samples.append(pick)
    if any(n is None for n in samples):
        fails.append(
            f"{sid}: counter {a0['value']}->{a1['value']} "
            f"unreadable at a leg sample (samples {samples})"
            f" — absence is never a pass")
        return checked
    rng = hi - lo
    for f, n in zip((0.15, 0.35, 0.55, 0.75, 0.95), samples):
        e = f * f * (3 - 2 * f)
        expected = a0["value"] + (a1["value"] - a0["value"]) * e
        if abs(n - expected) > TRACK_TOL_FRAC * rng:
            fails.append(
                f"{sid}: counter {a0['value']}->"
                f"{a1['value']} off the count at leg "
                f"fraction {f}: film shows {n:g}, count "
                f"expects {expected:.2f} (samples {samples})"
                f" — held/stepped/wrong-endpoint count")
            return checked
    # Anchor landings: start value at the first anchor,
    # final value just past the last.
    # First anchor sampled past the 5-frame fade-in, like the
    # last: at the exact anchor frame opacity is 0 and OCR
    # reads nothing on an honest film (E21_15).
    _f = min(1.0, 0.15 / span) if span else 1.0
    _e = _f * _f * (3 - 2 * _f)
    for at_rel, want in ((a0["at"] + 0.15,
                          a0["value"] + (a1["value"] - a0["value"]) * _e),
                         (a1["at"] + 0.15, a1["value"])):
        nums = ocr_numbers(film, shot_start + at_rel, tmp,
                           bbox)
        if not _near(nums, want,
                     max(0.051, abs(want) * 0.01,
                         0.02 * rng)):
            fails.append(
                f"{sid}: counter anchor value {want:g} not "
                f"on film at {at_rel:.2f}s (OCR {nums})")
            return checked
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
    if not shutil.which("tesseract"):
        # OCR unavailable is INCOMPLETE, never a clean read:
        # name it instead of letting empty OCR masquerade as
        # "value absent" on every shot.
        print("FAIL counter_film_check: tesseract OCR "
              "unavailable — number proof cannot run")
        return 1
    if not shotlist.get("shots"):
        print("counter_film_check: 0 film checks, 1 failed")
        print("FAIL shotlist carries no shots — number "
              "reveals/counts unproven on film")
        return 1
    bbox_required = len(argv) > 2
    with tempfile.TemporaryDirectory() as tmp:
        for s in shotlist["shots"]:
            props = s.get("props") or {}
            v = props.get("value") or {}
            bbox = bboxes.get(s["shot_id"])
            anchors = v.get("anchors") or []
            distinct = {a.get("value") for a in anchors
                        if isinstance(a, dict)}
            if v and not v.get("reveal") and len(distinct) < 2:
                checked += 1
                fails.append(
                    f"{s['shot_id']}: value "
                    f"{v.get('text')!r} carries no reveal "
                    f"and no two distinct anchors — number "
                    f"unproven on film (absence is never "
                    f"a pass)")
            if anchors:
                for i in range(1, len(anchors)):
                    a0, a1 = anchors[i - 1], anchors[i]
                    if a0["value"] == a1["value"]:
                        continue
                    checked = _judge_leg(
                        film, tmp, s["shot_id"], s["start"],
                        a0, a1, bbox, fails, checked,
                        first=(i == 1),
                        bbox_required=bbox_required)
            elif v.get("reveal"):
                hold = s["start"] + float(
                    v.get("out") or s.get("duration_s")
                    or (float(v["reveal"][0]) + 2.0))
                checked = _judge_reveal(
                    film, tmp, s["shot_id"], "value reveal",
                    s["start"], float(v["reveal"][0]),
                    _display_core(v.get("text"),
                                  v.get("value")),
                    bbox, fails, checked, hold_until=hold,
                    bbox_required=bbox_required)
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
                    fails, checked,
                    after_offset=COMPARE_AFTER_OFFSET_S,
                    hold_until=s["start"] + float(
                        compare.get("out")
                        or s.get("duration_s") or 0),
                    bbox_required=bbox_required)
    if checked == 0 and not fails:
        fails.append("no counter/reveal/compare checks ran "
                     "— numbers unproven on film (absence "
                     "is never a pass)")
    print(f"counter_film_check: {checked} film checks, "
          f"{len(fails)} failed")
    for f in fails:
        print("FAIL", f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
