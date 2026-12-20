#!/usr/bin/env python3
"""FROZEN FORMAT v1 — unexpected-text scan (early-detection layer,
owner-approved build, 2026-11-23; docs/DECISIONS.md).

OCR the probe stills of every NON-document shot and flag every
readable word that is neither (a) text the shot declares on screen
(the manifest's recorded strings, credit included) nor (b) text
recorded in the pool asset's audit fields (identity_as_read,
credit, narration_line). The E7 type case: a Harper's Weekly
running head — "HOUSEKEEPING." — sat at the top edge of a crowd
engraving backing a NumberCard; no record mentioned it, and it
reached the cold reviewers before any gate saw it. Text printed
on period images can be legitimate; this scan is a TRIAGE report,
not a gate — its job is that no visible word goes UNSEEN. The
coordinator adjudicates every flag (accept as period texture, or
fix the framing) in the stills triage.

Document shots are out of scope: a DocPage's page text is its
content and the band pipeline owns it. A shot is skipped when its
template is DocPage or its pool asset's content_class is
"document" — EXCEPT a diagram shot: painted diagram title/node
text is overlay text wherever it sits. A DocPage diagram (no
diagram.layout) is region-scanned over its manifest diagram-node
boxes only, so the archival page body is never treated as an
overlay and the shot is never dropped from the evidence
requirement (CR PR #8 review 6426069946).

Triage gate (audit 2026-12-15: advisory FAIL with 83 flags
blocked nothing): with --require-triage (final_gates passes
it on the render path) every flag must be classified in a
triage record bound to the film's sha256 —
{"film_sha256": ..., "entries": [{"shot_id", "word",
"classification": "period-signage"|"undeclared-overlay",
"reason"}]}. Period-signage (text printed on the period
image itself) triages clean; undeclared-overlay, an
untriaged flag, a stale entry naming no current flag, a
missing reason, or a hash mismatch BLOCKS (exit 4). The
record must cover exactly this run's flag set, so a triage
written for another film or another stills sample cannot
discharge these flags. A period-signage classification is
evidence, not declaration (CR, PR #8): it clears only when
the flagged word is OCR-readable on the shot's SOURCE
photograph (pool asset file, resolved under --assets-dir
or assets/ beside the pool/shotlist). No source photo, or
the word absent from it, fails closed — an undeclared
overlay cannot clear by being named signage.

Film binding (CR PR #8): a certifying run (--require-triage
or --triage) records film_sha256 only when the judged frames
were extracted here from --film itself. Supplied stills select
the shots and, when they carry a moment (explicit
timestamp_s/frame_in_shot map entry, pack probe coordinate, or
the conventional start/mid/final filename label), that moment
on the verified film is judged — never silently replaced by
standard probes. A shot whose supplied stills carry no
recognized moment fails closed INCOMPLETE naming the
shot (CR PR #8 review 6432180098): substituting standard
probes would leave the caller's selected moment
uninspected while reporting a clean scan — absence is
never a pass. Pass an explicit timestamp_s/frame_in_shot,
a start/mid/final label, or a pack probe coordinate.
Pack records alone are PREFLIGHT, never certification: a
--stills-pack can select moments and bind stills to its
recorded hashes, but a forged pack carrying the correct film
digest beside clean stills must not certify a film the scanner
never saw, so pack-only certifying runs BLOCK (exit 4) and
pack-only diagnostic runs record no film hash and
film_binding.verified=false. A bare declared --film-sha256
over unverified stills likewise certifies nothing.
Certification also requires the fixed detection policy
(--min-conf 40, --min-len 4): custom thresholds are diagnostic
only and BLOCK a certifying run, because a raised threshold
discards undeclared words before triage. Every report records
its terminal scan_status/scan_complete, detection_policy and
ocr_frames_scanned (frames actually OCR'd, also printed as
"OCR frames: N") in the artifact itself — the JSON consumer
never sees the exit code, and an incomplete scan's empty flag
list is not a clean film. Each shot record carries per-frame
usable_readings with film timestamps, and diagram shots carry
diagram_surfaces: readings matched to each title/node during
its visible interval (a caption is not diagram evidence).

OCR route: the system tesseract binary — the same route the
DocPage band pipelines use (episode builds' make_pool.py) — with
two corrections those pipelines never needed on clean scans:
  * options BEFORE the input (`tesseract --psm 11 img - tsv`);
    in the trailing position tesseract 5.3 silently treats them
    as config files and the page-segmentation mode never applies;
  * preprocessing: grayscale + autocontrast, because the series
    grade defeats raw OCR. Three passes per still: the whole
    frame at 2x (plate-scale text); a 3x2 grid of overlapping
    tiles upscaled to ~1200 px tall; and the frame's top and
    bottom edge strips at 4x, each read under PSM 11 and PSM 6 —
    page furniture (running heads, folios, column edges) lives
    at page edges and reads only at that scale, and the mode
    matters as much as the scale: the E7 running head garbles
    under PSM 11 (HOUCSEAEEPIANG, conf 30) and reads cleanly
    under PSM 6 (HOUSEKEEPING., conf 75).
Two tolerances keep OCR noise out of the flag list without
hiding real words: a crop pass drops words whose box touches an
interior crop edge (they are truncated by construction — the
whole word is read by the neighbouring crop or the whole-frame
pass), and a read within one letter of a declared word counts
as that word misread. What survives both is flagged, however
odd it looks; triage decides.
A scan that inspected nothing FAILS (exit 1): an empty scan must
never look like a clean one.

Usage:
  python3 tools/unexpected_text_scan.py --manifest M.json \
      --shotlist S.json --pool P.json \
      (--stills-map MAP.json | --stills-dir DIR) [--out REPORT.json]
      [--film FILM.mp4] [--stills-pack PACK.json|DIR]
MAP.json: {"SHOT_ID": ["still.png", {"path": "s.png",
  "timestamp_s": 12.5}, ...], ...} — entries may carry
  timestamp_s / frame_in_shot / label moments
--stills-dir: files named <shot_id>.<ext> or <shot_id><sep>*
Exit: 0 = scan ran (flags are data, printed and optionally
written; with --require-triage, 0 also means every flag
triaged period-signage under the film hash); 1 = the scan
inspected nothing or an input is broken; 3 = OCR incomplete
or film frames could not be extracted; 4 = triage blocked
(untriaged / undeclared-overlay / stale / hash mismatch)
or the judged stills are not verified against the film.
"""
import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageOps

# v2.11 (K1): csv_io (TOOLCHAIN/SYSTEM/scripts/python) is
# the ONE csv import in the first-party tree; this tool
# reads tesseract TSV through it. Loaded by file location
# — the number_normalizer pattern, reversed tree
# direction (Batch 9 ledger §1.5).
sys.path.insert(0, str(Path(__file__).resolve().parents[2]
                       / "SYSTEM" / "scripts" / "python"))
import csv_io  # noqa: E402


class OcrUnavailable(Exception):
    """An OCR pass could not run (v2.11, Class M1, F-44):
    the scan of that still is INCOMPLETE, never a clean
    zero-words read."""

WORD_RE = re.compile(r"[A-Za-z][A-Za-z'’\-]*[A-Za-z]|[A-Za-z]")
# Figures are painted text too (diagram valueText, card
# numbers): a token carrying a digit is recorded as a
# reading so diagram-surface evidence can match it.
# The decimal part may carry its magnitude letters
# glued (116.8B), so the figure token keeps them.
FIGURE_RE = re.compile(
    r"[A-Za-z0-9]+(?:\.[0-9]+[A-Za-z]*)?")

# Fixed certification detection policy (CR PR #8 review
# 6426069946): custom --min-conf/--min-len scans are
# diagnostic only; a certifying run (--require-triage /
# --triage) at any other threshold BLOCKS, and the
# report records the policy so the evidence consumer
# can reject custom-threshold evidence it is handed.
CERT_MIN_CONF = 40.0
CERT_MIN_LEN = 4


def tokens(text):
    """OCR-matchable tokens of a painted text (CR PR
    #8 review 6430401364, Major): single-character
    figures and letters are preserved — valueText
    "9" tokenised to nothing, so an unread surface
    was exempted while readable neighbours carried
    PASS — and a figure keeps its magnitude/unit
    tokens, so "$116.8B" and "$116.8M" no longer
    collapse to the same 116.8. The glued figure
    (116.8B) and its components (116.8, B) are all
    tokens: the same decomposition runs on the
    declared text and on each OCR word, so a glued
    OCR read matches every token and a film showing
    the wrong magnitude, or no value at all, leaves
    the surface unread. Currency/percent signs and
    a sign glued to a figure are tokens too. A
    non-empty text with no alphanumeric token (a
    painted dash) yields its compact form, never an
    empty set a caller could exempt."""
    text = str(text or "")
    out = set()
    for raw in WORD_RE.findall(text):
        w = raw.upper().replace("’", "'").strip("'-")
        if w:
            out.add(w)
    for raw in FIGURE_RE.findall(text):
        w = raw.upper().strip(".")
        if not any(c.isdigit() for c in w):
            continue
        out.add(w)
        out.update(re.findall(
            r"\d+(?:\.\d+)?|[A-Z]+", w))
    out.update(sym for sym in "$£€¥%" if sym in text)
    out.update(re.findall(
        r"([+\-])[$£€¥]?\d", text))
    if not out and text.strip():
        out.add(re.sub(r"\s+", "", text.strip())
                .replace("—", "-").replace("–", "-")
                .upper())
    return out


def _boxes_overlap(a, b):
    """True when boxes a/b overlap by >30% of the
    smaller box — the same-location test for repeated
    edge reads and edge-word vetoes."""
    ix = max(0.0, min(a[0] + a[2], b[0] + b[2])
             - max(a[0], b[0]))
    iy = max(0.0, min(a[1] + a[3], b[1] + b[3])
             - max(a[1], b[1]))
    return ix * iy > 0.3 * max(
        1.0, min(a[2] * a[3], b[2] * b[3]))


def ocr_words(img, region=None, scale=1.0, frame=None, psm=11,
              edge_words=None, word_boxes=None):
    """One tesseract pass over a prepared image -> {word: conf}.

    When the image is an upscaled crop (region = its box in the
    original frame, scale = the upscale factor), a word whose box
    touches an INTERIOR edge of the crop is truncated by
    construction — its garbled fragments are dropped here; the
    whole word is read by the neighbouring crop or the
    whole-frame pass instead. Edges that coincide with the frame
    edge do not truncate.
    """
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".png", delete=True) as tf:
        img.save(tf.name)
        try:
            r = subprocess.run(["tesseract", "--psm", str(psm),
                                tf.name, "-", "tsv"],
                               capture_output=True, text=True)
        except OSError as exc:
            # v2.11 (Class M1, F-44): tesseract cannot even
            # start — the pass did not run. That is not "no
            # words found"; it is an unavailable check.
            raise OcrUnavailable(
                f"tesseract could not run: {exc}") from exc
    words = {}
    if r.returncode != 0:
        raise OcrUnavailable(
            f"tesseract exited {r.returncode}: "
            f"{(r.stderr or '')[:200]}")
    for row in csv_io.dict_reader(io.StringIO(r.stdout),
                                  delimiter="\t",
                                  quoting=csv_io.QUOTE_NONE):
        text = (row.get("text") or "").strip()
        try:
            conf = float(row.get("conf") or -1)
        except ValueError:
            conf = -1
        if not text or conf < 0:
            continue
        if region is not None:
            try:
                bx = region[0] + float(row["left"]) / scale
                by = region[1] + float(row["top"]) / scale
                bw = float(row["width"]) / scale
                bh = float(row["height"]) / scale
            except (KeyError, TypeError, ValueError):
                bx = None
            if bx is not None:
                # The OCR box of a truncated word ends at the
                # last whole letter, up to a letter-width short
                # of the crop edge (HOUSEKEE's box ended 5 px
                # inside a tile that cut HOUSEKEEPING, PR #8
                # recheck) — a fixed 3 px tolerance lets that
                # fragment through as a second, untriaged flag.
                # Scale the tolerance to the word's height; the
                # overlapping neighbour tile and the whole-frame
                # pass read any complete word this drops.
                tol = max(3.0, 0.35 * bh)
                cut = (
                    (region[0] > 0 and bx <= region[0] + tol)
                    or (region[1] > 0 and by <= region[1] + tol)
                    or (region[2] < frame[0]
                        and bx + bw >= region[2] - tol)
                    or (region[3] < frame[1]
                        and by + bh >= region[3] - tol))
                if cut:
                    # Dropped here, but recorded: scan_still
                    # re-admits an edge word no other pass
                    # recovered whole, so a complete word
                    # straddling two tiles is not lost.
                    if edge_words is not None:
                        # Group by spelling AND location
                        # (CR PR #8): two occurrences of
                        # HOUSE at opposite frame edges are
                        # two sightings, never one repeated
                        # read. An occurrence merges only
                        # with an overlapping box; its
                        # confidence is its own strongest
                        # read, its regions its own crops.
                        box = (bx, by, bw, bh)
                        for w in tokens(text):
                            occs = edge_words.setdefault(
                                w, [])
                            occ = next(
                                (o for o in occs
                                 if _boxes_overlap(
                                     o["box"], box)),
                                None)
                            if occ is None:
                                occ = {"conf": conf,
                                       "regions": set(),
                                       "box": box}
                                occs.append(occ)
                            occ["regions"].add(region)
                            if conf > occ["conf"]:
                                occ["conf"] = conf
                                occ["box"] = box
                    continue
        for w in tokens(text):
            if conf > words.get(w, -1):
                words[w] = conf
            if word_boxes is not None and region is not None \
                    and bx is not None:
                # (box, conf): edge-word vetoes may only use
                # reads meeting --min-conf (CR PR #8).
                word_boxes.setdefault(w, []).append(
                    ((bx, by, bw, bh), conf))
    return words


def scan_still(path, min_conf=40.0):
    """All passes over one still -> {word: best_conf}.
    `min_conf` gates the edge-word vetoes below: only a
    recovered read meeting it may suppress an edge word."""
    src = Image.open(path).convert("L")
    frame = (src.width, src.height)
    found = {}
    big = ImageOps.autocontrast(src, cutoff=1)
    big = big.resize((big.width * 2, big.height * 2), Image.LANCZOS)
    found_boxes = {}
    for w, c in ocr_words(big, region=(0, 0, frame[0],
                                       frame[1]),
                          scale=2.0, frame=frame,
                          word_boxes=found_boxes).items():
        found[w] = max(c, found.get(w, -1))
    edge_found = {}
    cols, rows = 3, 2
    tw, th = src.width / cols, src.height / rows
    for r_ in range(rows):
        for c_ in range(cols):
            x0 = max(0, int(c_ * tw - tw * 0.12))
            y0 = max(0, int(r_ * th - th * 0.12))
            x1 = min(src.width, int((c_ + 1) * tw + tw * 0.12))
            y1 = min(src.height, int((r_ + 1) * th + th * 0.12))
            tile = src.crop((x0, y0, x1, y1))
            scale = max(1.0, 1200 / max(1, tile.height))
            tile = ImageOps.autocontrast(tile, cutoff=1).resize(
                (int(tile.width * scale), int(tile.height * scale)),
                Image.LANCZOS)
            for w, cf in ocr_words(tile, region=(x0, y0, x1, y1),
                                   scale=scale, frame=frame,
                                   edge_words=edge_found,
                                   word_boxes=found_boxes).items():
                found[w] = max(cf, found.get(w, -1))
    # Edge strips at 4x: running heads and folios sit at the page's
    # top and bottom edges, at a scale no wider pass reaches. Each
    # strip is read twice: PSM 11 (sparse) and PSM 6 (uniform
    # block) — the E7 running head garbles under PSM 11
    # (HOUCSEAEEPIANG, conf 30) and reads cleanly under PSM 6
    # (HOUSEKEEPING., conf 75); neither mode alone is reliable on
    # letterpress page furniture.
    for y0, y1 in ((0, int(src.height * 0.18)),
                   (int(src.height * 0.88), src.height)):
        strip = src.crop((0, y0, src.width, y1))
        strip = ImageOps.autocontrast(strip, cutoff=1).resize(
            (strip.width * 4, strip.height * 4), Image.LANCZOS)
        for psm in (11, 6):
            for w, cf in ocr_words(strip, region=(0, y0, src.width, y1),
                                   scale=4.0, frame=frame,
                                   psm=psm,
                                   edge_words=edge_found,
                                   word_boxes=found_boxes).items():
                found[w] = max(cf, found.get(w, -1))
    # Re-admit edge words no pass recovered whole: a fragment
    # (HOUSEKEE) is dropped only when a longer recovered word
    # contains it; a complete word both neighbouring tiles
    # edge-dropped stays evidence, never silently lost.
    # Each occurrence (spelling + overlapping coordinates)
    # is judged on its own distinct-crop count, confidence
    # and vetoes (CR PR #8): reads of the same spelling at
    # different locations never combine into one repeated,
    # high-confidence sighting.
    for w, occs in edge_found.items():
        # Tolerate the legacy single-occurrence tuple shape
        # (conf, regions, box) from injected collectors.
        if isinstance(occs, tuple):
            occs = [{"conf": occs[0], "regions": occs[1],
                     "box": occs[2]}]
        for occ in occs:
            cf, sightings, box = (occ["conf"],
                                  occ["regions"],
                                  occ["box"])
            if len(sightings) < 2:
                # One sighting is a tile-edge garble; a
                # complete word straddling a boundary is
                # read whole (and edge-dropped) by both
                # neighbouring tiles.
                continue

            def _overlaps(b, box=box):
                ix = max(0.0, min(box[0] + box[2],
                                  b[0] + b[2])
                         - max(box[0], b[0]))
                iy = max(0.0, min(box[1] + box[3],
                                  b[1] + b[3])
                         - max(box[1], b[1]))
                return ix * iy > 0.3 * max(
                    1.0, box[2] * box[3])

            # Containment veto (CR PR #8): a longer
            # recovered word suppresses this occurrence
            # only when that read meets --min-conf AND its
            # box overlaps this occurrence's box — a weak
            # read, or the same spelling elsewhere in the
            # frame (a separate HOUSE overlay beside
            # HOUSEKEEPING signage), must not remove the
            # word from triage. No box for the longer
            # word: no suppression.
            if any(w != other and w in other
                   and found.get(other, -1) >= min_conf
                   and any(conf >= min_conf and _overlaps(b)
                           for b, conf
                           in found_boxes.get(other, []))
                   for other in found):
                continue
            # Overlap veto: only boxes read at >= --min-conf
            # may suppress; a weak overlapping garble cannot.
            if any(_overlaps(b)
                   for other, boxes in found_boxes.items()
                   if other != w
                   for b, conf in boxes if conf >= min_conf):
                continue
            # Keep the strongest read: a weak whole-frame hit
            # must not suppress the tiles' whole-word
            # recovery.
            found[w] = max(cf, found.get(w, -1))
    return found


def scan_still_boxes(path, boxes, env_size=None,
                     min_conf=40.0):
    """OCR only the given regions of one still (DocPage
    diagram node boxes, CR PR #8): the painted diagram
    is read without treating the archival page body as
    overlay text. boxes are {x,y,w,h} in manifest-env
    pixels (env_size) or frame pixels when env_size is
    None. No usable region is OcrUnavailable — the
    diagram surface was not read, never clean."""
    src = Image.open(path).convert("RGB")
    if not boxes:
        raise OcrUnavailable(
            "no diagram regions recorded in the manifest "
            "for this DocPage diagram shot; its painted "
            "node text cannot be read")
    found = {}
    with tempfile.TemporaryDirectory(
            prefix="diagram-region-") as td:
        for i, b in enumerate(boxes):
            box = _region_crop_box(src, b, env_size, i)
            crop = Path(td) / f"region-{i}.png"
            src.crop(box).save(crop)
            for w, c in scan_still(
                    crop, min_conf=min_conf).items():
                found[w] = max(c, found.get(w, -1))
    return found


def _region_crop_box(src, b, env_size, index=0):
    """Padded frame-pixel crop box for one manifest-env
    region; OcrUnavailable when it degenerates."""
    sx = src.width / env_size[0] if env_size else 1.0
    sy = src.height / env_size[1] if env_size else 1.0
    pad_x, pad_y = 16 * sx, 12 * sy
    x0 = max(0, int(b["x"] * sx - pad_x))
    y0 = max(0, int(b["y"] * sy - pad_y))
    x1 = min(src.width,
             int((b["x"] + b["w"]) * sx + pad_x))
    y1 = min(src.height,
             int((b["y"] + b["h"]) * sy + pad_y))
    if x1 - x0 < 8 or y1 - y0 < 8:
        raise OcrUnavailable(
            f"diagram region {index} degenerates to "
            f"{x1 - x0}x{y1 - y0}px in the judged "
            f"frame; its node text cannot be read")
    return (x0, y0, x1, y1)


def scan_region_words(path, bbox, env_size=None):
    """{word: conf} OCR'd from ONE surface's own region
    of one frame (CR PR #8 review 6429625073): a diagram
    title/node surface is certified only by text read
    inside its rendered region, never by a same-spelled
    caption elsewhere in the frame. The crop is upscaled
    and read at PSM 11 + 6 (sparse + uniform block, the
    scan_still strip modes); a degenerate region is
    OcrUnavailable, never an empty pass."""
    src = Image.open(path).convert("L")
    box = _region_crop_box(src, bbox, env_size)
    crop = src.crop(box)
    scale = max(1.0, 240 / max(1, crop.height))
    big = ImageOps.autocontrast(crop, cutoff=1).resize(
        (max(1, int(crop.width * scale)),
         max(1, int(crop.height * scale))),
        Image.LANCZOS)
    found = {}
    for psm in (11, 6):
        for w, c in ocr_words(big, psm=psm).items():
            found[w] = max(c, found.get(w, -1))
    return found


def _levenshtein(a, b):
    if abs(len(a) - len(b)) > 1:
        return 2
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                           prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


TRIAGE_CLASSES = ("period-signage", "undeclared-overlay")


def _in_source(word, words):
    # Exact normalized match only: one-edit tolerance
    # cannot tell an OCR garble from altered signage
    # (SAFE cleared by a source reading SALE).
    return word.upper() in {str(w).upper() for w in words}


def triage_verdict(flags, triage, film_sha256, source_words=None):
    """(status, counts) for one run's flags against a
    triage record. status 'triaged' only when the record
    is bound to this film hash, covers exactly the flag
    set with a reasoned classification per flag, and no
    flag is an undeclared overlay. Anything else is
    'blocked' with the counts naming why."""
    counts = {"flags": len(flags), "period_signage": 0,
              "undeclared_overlay": 0, "untriaged": 0,
              "stale": 0, "invalid": 0}
    flag_keys = {(f["shot_id"], f["word"].upper())
                 for f in flags}
    if not flags:
        return "triaged", counts
    if not isinstance(triage, dict):
        counts["untriaged"] = len(flags)
        return "blocked", counts
    if not film_sha256 \
            or triage.get("film_sha256") != film_sha256:
        counts["invalid"] += 1
        counts["untriaged"] = len(flags)
        return "blocked", counts
    entries = triage.get("entries")
    if not isinstance(entries, list):
        counts["invalid"] += 1
        counts["untriaged"] = len(flags)
        return "blocked", counts
    seen = {}
    for e in entries:
        if not isinstance(e, dict) \
                or not e.get("shot_id") or not e.get("word") \
                or e.get("classification") not in TRIAGE_CLASSES \
                or not str(e.get("reason") or "").strip():
            counts["invalid"] += 1
            continue
        key = (e["shot_id"], str(e["word"]).upper())
        if key in seen:
            counts["invalid"] += 1
            continue
        seen[key] = e["classification"]
    for key in flag_keys:
        cls = seen.get(key)
        if cls is None:
            counts["untriaged"] += 1
        elif cls == "period-signage" and source_words \
                and _in_source(key[1],
                               source_words.get(key[0], ())):
            # Evidence, not declaration: signage must be
            # readable on the source photograph itself
            # (source_words = shot -> words OCR'd from its
            # asset). Missing source evidence (None, or no
            # entry for the shot) fails closed below: the
            # classification alone never clears a flag.
            counts["period_signage"] += 1
        else:
            counts["undeclared_overlay"] += 1
    counts["stale"] = len(set(seen) - flag_keys)
    if counts["untriaged"] or counts["undeclared_overlay"] \
            or counts["stale"] or counts["invalid"]:
        return "blocked", counts
    return "triaged", counts


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_diagram_shot(shot):
    dg = (shot.get("props") or {}).get("diagram") \
        if isinstance(shot, dict) else None
    return isinstance(dg, dict) and bool(dg) \
        and shot.get("template") != "EndCard"


def _is_docpage_diagram(shot):
    """DocPage diagram without diagram.layout: node text
    painted over the archival page (layout.mjs
    diagramElements). Its rendered-evidence path scans
    the painted node regions only."""
    dg = (shot.get("props") or {}).get("diagram") \
        if isinstance(shot, dict) else None
    return shot.get("template") == "DocPage" \
        and isinstance(dg, dict) and bool(dg) \
        and dg.get("layout") is None


def _beat_s(shot, beat):
    """Shot-relative seconds for a diagram beat (number
    or {word: i}); None when unresolvable. Mirrors
    text_overlap_report.diagram_surfaces."""
    if isinstance(beat, dict) and isinstance(
            beat.get("word"), int) \
            and not isinstance(beat.get("word"), bool):
        props = shot.get("props") or {}
        words = props.get("words") or (
            (props.get("statement") or {}).get("words")
            if isinstance(props.get("statement"), dict)
            else None)
        if isinstance(words, list) \
                and 0 <= beat["word"] < len(words) \
                and isinstance(words[beat["word"]], dict):
            beat = words[beat["word"]].get("at")
        else:
            return None
    if isinstance(beat, bool) \
            or not isinstance(beat, (int, float)):
        return None
    import math
    return float(beat) if math.isfinite(beat) else None


def diagram_surfaces(shot, shot_start_s=None,
                     duration_s=None):
    """Painted diagram surfaces with visible intervals
    in film seconds — same derivation the evidence
    consumer re-checks (text_overlap_report)."""
    dg = (shot.get("props") or {}).get("diagram")
    if not isinstance(dg, dict) or not dg:
        return []
    if shot_start_s is None:
        start = shot.get("start")
        shot_start_s = float(start) if isinstance(
            start, (int, float)) \
            and not isinstance(start, bool) else None
    if duration_s is None:
        dur = shot.get("duration_s")
        if isinstance(dur, (int, float)) \
                and not isinstance(dur, bool) and dur > 0:
            duration_s = float(dur)
        elif isinstance(shot.get("start"), (int, float)) \
                and isinstance(shot.get("end"),
                               (int, float)) \
                and shot["end"] > shot["start"]:
            duration_s = float(shot["end"]) \
                - float(shot["start"])
    out_rel = _beat_s(shot, dg.get("out")) \
        if dg.get("out") is not None else duration_s
    steps = dg.get("steps") \
        if isinstance(dg.get("steps"), list) else []

    def film(rel):
        if rel is None or shot_start_s is None:
            return None
        return shot_start_s + rel

    surfaces = []
    hero = dg.get("layout") is not None
    if hero and dg.get("title"):
        # titleAt absent OR null paints at the
        # renderer default 0.1s (layout.mjs
        # dg.titleAt ?? 0.1); a {word: i} beat stays
        # _beat_s-resolved, unresolved stays None.
        surfaces.append({
            "surface": "diagram.title",
            "text": dg["title"],
            "visible_from_s": film(_beat_s(
                shot, dg.get("titleAt")
                if dg.get("titleAt") is not None
                else 0.1)),
            "visible_to_s": film(out_rel)})
    for i, node in enumerate(dg.get("nodes") or []):
        if not isinstance(node, dict):
            continue
        step = _beat_s(shot, steps[i]) \
            if i < len(steps) else None
        keys = ("text", "sub", "valueText") if hero \
            else ("text",)
        for key in keys:
            if not node.get(key):
                continue
            rel = step
            if key == "sub" and node.get("sub_at") \
                    is not None:
                rel = _beat_s(shot, node.get("sub_at"))
            surfaces.append({
                "surface": f"diagram.nodes[{i}].{key}",
                "text": node[key],
                "visible_from_s": film(rel),
                "visible_to_s": film(out_rel)})
    return surfaces


def _surface_element(surface, shot, manifest_shot):
    """The manifest element that paints one diagram
    surface, or None. Hero diagram (layout.mjs
    heroDiagramElements): diagram.title is the
    diagram-title element; nodes[i].text/sub/valueText
    are the diagram-node-{title,sub,value} children of
    diagram-node-i. DocPage diagram (diagramElements):
    nodes[i].text is the diagram-node-i element itself.
    The element's recorded text must match the surface
    text and it must carry a usable bbox/textBox —
    a surface with no rendered region in the manifest
    cannot be region-measured and stays unread, never
    certified from full-frame words (CR PR #8 review
    6429625073)."""
    sid = shot.get("shot_id")
    dg = (shot.get("props") or {}).get("diagram") or {}
    hero = dg.get("layout") is not None
    name = surface.get("surface") or ""
    if name == "diagram.title":
        want_id = f"{sid}:diagram-title"
        want_role = "diagram-title"
    else:
        m = re.fullmatch(
            r"diagram\.nodes\[(\d+)\]\.(text|sub|valueText)",
            name)
        if not m:
            return None
        i, key = m.group(1), m.group(2)
        if hero:
            role = {"text": "title", "sub": "sub",
                    "valueText": "value"}[key]
            want_id = f"{sid}:diagram-node-{i}-{role}"
            want_role = f"diagram-node-{role}"
        else:
            want_id = f"{sid}:diagram-node-{i}"
            want_role = None
    for e in (manifest_shot or {}).get("elements") or []:
        if not isinstance(e, dict):
            continue
        if e.get("id") != want_id and not (
                want_role and e.get("role") == want_role
                and (name == "diagram.title"
                     or str(e.get("parent") or "").endswith(
                         want_id.rsplit("-", 1)[0]))):
            continue
        if str(e.get("text") or "").strip() != str(
                surface.get("text") or "").strip():
            return None
        for box_key in ("textBox", "bbox"):
            box = e.get(box_key)
            if isinstance(box, dict) and all(
                    isinstance(box.get(k), (int, float))
                    and not isinstance(box.get(k), bool)
                    for k in ("x", "y", "w", "h")) \
                    and box["w"] > 0 and box["h"] > 0:
                return {"element_id": e.get("id") or want_id,
                        "region": {k: box[k] for k in
                                   ("x", "y", "w", "h")}}
        return None
    return None


def _surface_readings(surface, frame_records):
    """Readings matching one diagram surface's tokens
    during its visible interval, from the surface's OWN
    region readings in the per-frame records (CR PR #8
    review 6429625073). Every matchable token must be
    read at the certification floor inside the interval
    from that region: a caption that says BANK cannot
    certify a missing BANK node, because full-frame
    usable_readings are never consulted here — only
    surface_readings entries carrying this surface's
    identity (and its element/region, when recorded)."""
    lo, hi = surface.get("visible_from_s"), \
        surface.get("visible_to_s")
    wanted = tokens(surface.get("text"))
    readings = []
    for fr in frame_records:
        ts = fr.get("timestamp_s")
        for r in fr.get("surface_readings") or []:
            if not isinstance(r, dict) \
                    or r.get("surface") \
                    != surface.get("surface") \
                    or r.get("word") not in wanted:
                continue
            if surface.get("element_id") is not None \
                    and r.get("element_id") \
                    != surface.get("element_id"):
                continue
            if surface.get("region") is not None \
                    and r.get("region") \
                    != surface.get("region"):
                continue
            if lo is not None and hi is not None \
                    and isinstance(ts, (int, float)) \
                    and not (lo - 0.05 <= ts <= hi + 0.05):
                continue
            readings.append({
                "word": r["word"], "conf": r["conf"],
                "timestamp_s": ts,
                "surface": r.get("surface"),
                "element_id": r.get("element_id"),
                "region": r.get("region")})
    read = bool(wanted) and lo is not None \
        and hi is not None and hi > lo and all(
            any(r["word"] == tok
                and r["conf"] >= CERT_MIN_CONF
                and isinstance(r["timestamp_s"],
                               (int, float))
                for r in readings)
            for tok in wanted)
    return readings, read


_PROBE_LABELS = {"start": "start", "mid": "mid",
                 "final": "final", "hold": "final",
                 "end": "final"}


def _still_entry(sid, entry):
    """Normalise one stills-map entry: a path string, or
    {path|file, timestamp_s?, frame_in_shot?, label?}.
    The label is also read from the conventional
    <shot_id>__<label> filename (start/mid/final/hold/
    end), so a supplied still's intended moment governs
    film extraction; a still with no recognized moment
    fails the film scan closed (CR PR #8)."""
    if isinstance(entry, dict):
        path = Path(entry.get("path") or entry.get("file")
                    or "")
        out = {"path": path,
               "timestamp_s": entry.get("timestamp_s"),
               "frame_in_shot": entry.get("frame_in_shot"),
               "label": entry.get("label")}
    else:
        out = {"path": Path(entry), "timestamp_s": None,
               "frame_in_shot": None, "label": None}
    if not out["label"]:
        stem = out["path"].stem
        if stem.startswith(sid) and len(stem) > len(sid) \
                and not stem[len(sid)].isalnum():
            label = stem[len(sid):].lstrip("_- ").lower()
            # Pack stills carry a content-hash suffix:
            # <sid>__final-<12 hex>.png
            label = re.sub(r"-[0-9a-f]{12}$", "", label)
            out["label"] = label or None
    return out


def _pack_coordinates(pack_arg, stills, judged_sids,
                      pack=None):
    """{shot_id: [coordinate entries]} from a stills
    pack's recorded probes, matched to the supplied
    stills by filename or measured hash. Used only to
    select moments on the film when --film is also
    given; pack records alone never certify. ``pack``
    is the caller's already-read snapshot (see
    _resolve_stills_pack): coordinates are selected
    from the same generation that was validated,
    never from a second read of a mutable pack.json
    (CR PR #8 review 6431004957, architecture)."""
    if pack is None:
        pack_path = Path(pack_arg)
        if pack_path.is_dir():
            pack_path = pack_path / "pack.json"
        try:
            pack = json.loads(pack_path.read_text())
        except (OSError, ValueError):
            return {}
    if not isinstance(pack, dict):
        return {}
    by_shot = {}
    for detail in pack.get("shots_detail") or []:
        if isinstance(detail, dict) \
                and detail.get("shot_id"):
            by_shot[detail["shot_id"]] = detail
    out = {}
    for sid in judged_sids:
        detail = by_shot.get(sid) or {}
        probes = detail.get("probes") or []
        hashes = detail.get("stills_sha256") or {}
        supplied = stills.get(sid) or []
        supplied_names = {e["path"].name for e in supplied}
        supplied_hashes = set()
        for e in supplied:
            try:
                supplied_hashes.add(_sha256_file(e["path"]))
            except OSError:
                pass
        entries = []
        for probe in probes:
            if not isinstance(probe, dict):
                continue
            name = probe.get("file")
            if name not in supplied_names \
                    and hashes.get(name) \
                    not in supplied_hashes:
                continue
            entries.append({
                "label": probe.get("label"),
                "file": name,
                "timestamp_s": probe.get("timestamp_s"),
                "frame_in_shot": probe.get("frame_in_shot"),
                "source": "pack-probe-coordinates"})
        if entries:
            out[sid] = entries
    return out


def _merge_coordinates(pack_coordinates,
                       explicit_coordinates):
    """Combine pack-probe and supplied-still moments per
    shot (CR PR #8 review 6429625073): a pack match must
    not discard the shot's explicit timestamps/frame
    indices — a transient overlay at a supplied moment
    the pack's probe moments miss would escape
    inspection entirely. Explicit numeric coordinates
    override their own matching still (same file
    name); label matching is reserved for unnamed
    pack probes (CR PR #8 review 6430401364,
    architecture minor): a named pack probe whose
    label merely matches an explicit entry naming a
    different file is a separately selected,
    pack-bound moment and is kept — dropping it
    silently removed that moment from extraction.
    A label-only entry never overrides its own file
    either (CR PR #8 review 6431424242, architecture):
    the still-map can name a verified still with a
    label and no numeric coordinate, and that label
    can map to a different moment than the pack's
    recorded probe for the same file — the hash check
    proves file membership, not that the label
    identifies the recorded frame. Both moments are
    kept; only an explicit numeric coordinate
    replaces the exact same-file pack coordinate.
    Every other pack probe is kept, and
    _extract_film_frames deduplicates the resulting
    film frames."""
    merged = {}
    for sid in set(pack_coordinates) \
            | set(explicit_coordinates):
        explicit = explicit_coordinates.get(sid) or []
        explicit_files = {
            e.get("file") for e in explicit
            if e.get("file")
            and (e.get("timestamp_s") is not None
                 or e.get("frame_in_shot") is not None)}
        explicit_labels = {
            str(e.get("label")).lower() for e in explicit
            if e.get("label")
            and (e.get("timestamp_s") is not None
                 or e.get("frame_in_shot") is not None)}
        kept_pack = [
            e for e in pack_coordinates.get(sid) or []
            if e.get("file") not in explicit_files
            and (e.get("file")
                 or str(e.get("label") or "").lower()
                 not in explicit_labels)]
        entries = explicit + kept_pack
        if entries:
            merged[sid] = entries
    return merged


def _verify_stills_pack(pack_arg, *, film_sha256,
                        shotlist_sha256, manifest_sha256,
                        stills, judged_sids, pack=None):
    """Problems binding the judged stills to the film
    through a build_stills_pack pack (CR PR #8): the
    pack's inputs must name this film/shotlist/manifest,
    and every judged still's measured SHA-256 must be a
    stills_sha256 entry the pack recorded for that shot
    (a same-named still with other bytes is a mismatch,
    never a pass). [] means the pack records match.
    That is PREFLIGHT evidence only (CR PR #8 review
    6426069946): pack records cannot prove the stills
    came from the film — a forged pack can carry the
    correct film digest beside clean stills — so
    certification always extracts the judged frames
    from --film; the pack then only selects moments."""
    pack_path = Path(pack_arg)
    if pack_path.is_dir():
        pack_path = pack_path / "pack.json"
    if pack is None:
        try:
            pack = json.loads(pack_path.read_text())
        except (OSError, ValueError) as exc:
            return [f"stills pack {pack_path} "
                    f"unreadable: {exc}"]
    if not isinstance(pack, dict):
        return [f"stills pack {pack_path} is not an object"]
    problems = []
    inputs = pack.get("inputs") \
        if isinstance(pack.get("inputs"), dict) else {}
    for key, want in (("film_sha256", film_sha256),
                      ("shotlist_sha256", shotlist_sha256),
                      ("manifest_sha256", manifest_sha256)):
        if not want or inputs.get(key) != want:
            problems.append(
                f"stills pack inputs.{key} "
                f"{inputs.get(key)!r} != {want!r} — the "
                f"pack is not bound to this film/inputs")
    by_shot = {}
    for detail in pack.get("shots_detail") or []:
        if isinstance(detail, dict) and detail.get("shot_id"):
            by_shot[detail["shot_id"]] = detail
    for sid in judged_sids:
        hashes = (by_shot.get(sid) or {}).get("stills_sha256")
        if not isinstance(hashes, dict) or not hashes:
            problems.append(
                f"stills pack records no stills_sha256 "
                f"for judged shot {sid} — its stills "
                f"cannot verify against the film")
            continue
        for entry in stills.get(sid) or []:
            p = entry["path"] if isinstance(entry, dict) \
                else entry
            try:
                digest = _sha256_file(p)
            except OSError as exc:
                problems.append(
                    f"judged still {p} unreadable: {exc}")
                continue
            if p.name in hashes and hashes[p.name] != digest:
                problems.append(
                    f"judged still {p.name} for {sid} "
                    f"hashes {digest[:12]}…, pack records "
                    f"{str(hashes[p.name])[:12]}… — not "
                    f"the film frame the pack shows")
            elif digest not in hashes.values():
                problems.append(
                    f"judged still {p} for {sid} is not "
                    f"among the pack's film stills for "
                    f"that shot — unverified against the "
                    f"film")
    return problems


def _resolve_stills_pack(pack_arg, *, film_sha256,
                         shotlist_sha256,
                         manifest_sha256, stills,
                         judged_sids):
    """(problems, coordinates, pack snapshot): validate
    a stills pack and select its probe coordinates
    from ONE read of pack.json, taken under the pack
    reader lock (CR PR #8 review 6431004957,
    architecture). The mutable pack directory could
    be rebuilt between the old validation read and
    the coordinate-selection read, so the scan
    certified moments from a successor generation
    that may no longer record the accepted still's
    digest — rehashing the film cannot detect a pack
    generation change. The reader lock (the shared
    lock publish() excludes with its writer lock)
    is held from before the snapshot read until
    validation and coordinate selection have hashed
    the referenced stills, so the generation and
    its files stay stable while they resolve. When
    film_sha256 is None it is taken from the same
    snapshot's inputs. An unreadable pack is a
    problem, never an empty pass."""
    pack_path = Path(pack_arg)
    if pack_path.is_dir():
        pack_path = pack_path / "pack.json"
    pack_dir = pack_path.parent
    sys.path.insert(
        0, str(Path(__file__).resolve().parent))
    import build_stills_pack as bsp  # noqa: E402
    lock_fd = None
    try:
        try:
            lock_fd = bsp.acquire_pack_reader_lock(
                pack_dir)
        except OSError as exc:
            # No lock, no stable generation: fail
            # closed rather than resolve lockless
            # against a mutable pack directory.
            return ([f"stills pack reader lock on "
                     f"{pack_dir} could not be taken: "
                     f"{exc} — the pack generation "
                     f"cannot be held stable while it "
                     f"resolves"], {}, None)
        try:
            pack = json.loads(pack_path.read_text())
        except (OSError, ValueError) as exc:
            return ([f"stills pack {pack_path} "
                     f"unreadable: {exc}"], {}, None)
        if not isinstance(pack, dict):
            return ([f"stills pack {pack_path} is "
                     f"not an object"], {}, None)
        if not film_sha256:
            film_sha256 = (pack.get("inputs")
                           or {}).get("film_sha256") \
                if isinstance(pack.get("inputs"), dict) \
                else None
        problems = _verify_stills_pack(
            pack_arg, film_sha256=film_sha256,
            shotlist_sha256=shotlist_sha256,
            manifest_sha256=manifest_sha256,
            stills=stills, judged_sids=judged_sids,
            pack=pack)
        if problems:
            # Coordinate selection stops when pack
            # validation fails (CR PR #8 review
            # 6431424242): no moments are selected from
            # a pack that did not verify, so no caller
            # can extract from them beside the blocked
            # report.
            return problems, {}, pack
        coordinates = _pack_coordinates(
            pack_arg, stills, judged_sids, pack=pack)
        return problems, coordinates, pack
    finally:
        if lock_fd is not None:
            bsp.release_pack_reader_lock(lock_fd)


def _extract_film_frames(film, manifest, shotlist,
                         judged_sids, workdir,
                         coordinates=None):
    """{shot_id: [frame records]} extracted from --film
    (CR PR #8). Supplied stills select the shots AND,
    when they carry a moment — an explicit timestamp_s /
    frame_in_shot map entry, a pack probe coordinate, or
    the conventional start/mid/final filename label —
    that verified moment on the film is the frame
    judged; the scanner never silently substitutes its
    own probes for a supplied moment (a transient
    overlay readable in the supplied still must stay
    judgeable). A shot whose supplied stills carry no
    recognized moment at all fails closed (CR PR #8
    review 6432180098, architecture Minor): standard
    probes are not the caller's selected moment, and
    undeclared text visible only there would go
    untriaged behind a clean scan. Raises ValueError
    naming every such shot — the caller records
    INCOMPLETE, never a pass."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import build_stills_pack as bsp  # noqa: E402
    declared = bsp.manifest_fps(manifest)
    if declared is None:
        raise ValueError(
            "manifest env.fps is missing or invalid; "
            "refusing to guess the film frame rate")
    fps = bsp.measured_film_fps(film)
    if fps is None:
        raise ValueError(
            "cannot measure the frame rate of --film")
    if abs(fps - declared) > 0.01:
        raise ValueError(
            f"film fps {fps:.3f} != manifest fps "
            f"{declared:g}; refusing to extract at "
            f"either rate")
    coordinates = coordinates or {}
    # Fail closed before extracting anything when a
    # judged shot's supplied stills carry no recognized
    # moment (explicit timestamp/frame, pack probe, or
    # start/mid/final label): no standard-probe
    # substitution for the selected moment.
    def _has_moment(sid):
        for coord in coordinates.get(sid) or []:
            ts = coord.get("timestamp_s")
            frame_in_shot = coord.get("frame_in_shot")
            if (isinstance(ts, (int, float))
                    and not isinstance(ts, bool)) \
                    or (isinstance(frame_in_shot, int)
                        and not isinstance(
                            frame_in_shot, bool)) \
                    or str(coord.get("label")
                           or "").lower() in _PROBE_LABELS:
                return True
        return False

    no_moment = [sid for sid in judged_sids
                 if not _has_moment(sid)]
    if no_moment:
        raise ValueError(
            ", ".join(no_moment)
            + ": supplied still(s) carry no recognized "
              "moment (explicit timestamp_s/"
              "frame_in_shot, start/mid/final label, "
              "or pack probe coordinate), so the "
              "selected moment cannot be inspected on "
              "the film — INCOMPLETE, never a clean "
              "scan on substituted standard probes")
    out = {}
    for i, sid in enumerate(judged_sids):
        shot = shotlist.get(sid) or {}
        try:
            a0, b0 = bsp.shot_window_s(shot, fps)
            probes = dict(bsp.sample_times(a0, b0, fps))
        except ValueError as exc:
            raise ValueError(f"{sid}: {exc}") from exc
        wanted = []
        for coord in coordinates.get(sid) or []:
            label = coord.get("label") or "supplied"
            ts = coord.get("timestamp_s")
            frame_in_shot = coord.get("frame_in_shot")
            if isinstance(ts, (int, float)) \
                    and not isinstance(ts, bool):
                t = float(ts)
            elif isinstance(frame_in_shot, int) \
                    and not isinstance(frame_in_shot, bool):
                t = a0 + frame_in_shot / fps
            elif str(label).lower() in _PROBE_LABELS:
                t = probes[_PROBE_LABELS[str(label).lower()]]
            else:
                continue
            wanted.append((str(label), t,
                           coord.get("source")
                           or "supplied-still-coordinates"))
        # wanted is non-empty: the no-moment pre-check
        # above refused every shot without a recognized
        # moment, and each such coordinate resolves here.
        records = []
        seen_frames = set()
        for label, t, source in wanted:
            if not a0 <= t < b0:
                raise ValueError(
                    f"{sid} {label} sample {t:.3f}s "
                    f"outside shot [{a0:.3f}, {b0:.3f}) — "
                    f"the supplied moment is not in this "
                    f"shot of the film")
            timestamp_s, frame_in_shot = \
                bsp.probe_coordinate(t, a0, fps)
            # The converted frame coordinate must still
            # lie in the shot (CR PR #8 review
            # 6429625073): a supplied 1.99 s in a 30 fps
            # [0, 2) shot passes the guard above but
            # converts to the 2.0 s frame — the next
            # shot's first frame, not this shot's last
            # (59/30). Assigning it here would judge
            # another shot's frame as this shot's moment.
            if not a0 <= timestamp_s < b0:
                raise ValueError(
                    f"{sid} {label} sample {t:.3f}s "
                    f"converts to frame {timestamp_s:.3f}s "
                    f"outside shot [{a0:.3f}, {b0:.3f}) — "
                    f"the supplied moment is not in this "
                    f"shot of the film")
            if timestamp_s in seen_frames:
                continue
            seen_frames.add(timestamp_s)
            png = Path(workdir) / \
                f"{i}-{len(records)}-{label}.png"
            # -map 0:v:0: judge the stream whose fps was
            # measured, never ffmpeg's highest-resolution
            # automatic pick from a multi-stream film.
            r = subprocess.run(
                ["ffmpeg", "-v", "error", "-y",
                 "-ss", bsp.seek_arg(t), "-i", str(film),
                 "-map", "0:v:0",
                 "-frames:v", "1", str(png)],
                capture_output=True, text=True)
            if r.returncode != 0 or not png.exists():
                raise ValueError(
                    f"no frame of --film at {t:.3f}s "
                    f"for {sid} {label}: "
                    f"{(r.stderr or '')[:200]}")
            records.append({
                "path": png, "label": label,
                "timestamp_s": timestamp_s,
                "frame_in_shot": frame_in_shot,
                "source": source})
        out[sid] = records
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--shotlist", required=True)
    ap.add_argument("--pool", required=True)
    ap.add_argument("--stills-map")
    ap.add_argument("--stills-dir")
    ap.add_argument("--out")
    ap.add_argument("--min-conf", type=float,
                    default=CERT_MIN_CONF,
                    help="OCR confidence floor; custom "
                         "values are diagnostic only — "
                         "certifying runs require the "
                         "fixed policy (40/4) and BLOCK "
                         "otherwise")
    ap.add_argument("--min-len", type=int,
                    default=CERT_MIN_LEN,
                    help="minimum flagged word length; "
                         "see --min-conf")
    ap.add_argument("--triage",
                    help="triage record JSON bound to the "
                         "film sha256 (see module docstring)")
    ap.add_argument("--film-sha256",
                    help="sha256 of the film the triage "
                         "record must be bound to")
    ap.add_argument("--film",
                    help="film file: hashed here, and the "
                         "judged frames are extracted "
                         "from it at the supplied "
                         "stills' moments (explicit "
                         "timestamp/frame, pack probe, "
                         "or start/mid/final label; a "
                         "shot whose stills carry no "
                         "recognized moment is "
                         "INCOMPLETE, never substituted "
                         "probes)")
    ap.add_argument("--stills-pack",
                    help="build_stills_pack pack.json (or "
                         "its directory) bound to the "
                         "film: preflight binding and "
                         "moment selection only — pack "
                         "records alone never certify; "
                         "certification also needs "
                         "--film, from which the judged "
                         "frames are extracted")
    ap.add_argument("--require-triage", action="store_true",
                    help="flags without a complete, "
                         "hash-bound period-signage triage "
                         "BLOCK (exit 4)")
    ap.add_argument("--assets-dir",
                    help="directory holding the pool assets' "
                         "source photographs (default: "
                         "assets/ beside the pool or "
                         "shotlist); a period-signage "
                         "classification clears only when "
                         "the word OCRs from that source")
    args = ap.parse_args()
    with tempfile.TemporaryDirectory(
            prefix="unexpected-text-scan-") as td:
        return _run(args, Path(td))


def _run(args, workdir) -> int:
    manifest = json.loads(Path(args.manifest).read_text())
    shotlist = {s["shot_id"]: s
                for s in json.loads(Path(args.shotlist).read_text())["shots"]}
    pool = json.loads(Path(args.pool).read_text())["assets"]

    stills = {}
    if args.stills_map:
        raw = json.loads(Path(args.stills_map).read_text())
        stills = {k: [_still_entry(k, e) for e in v]
                  for k, v in raw.items()}
    elif args.stills_dir:
        d = Path(args.stills_dir)
        ids = sorted((s["shot_id"] for s in manifest["shots"]),
                     key=len, reverse=True)
        for f in sorted(d.iterdir()):
            if f.suffix.lower() not in (".png", ".jpg", ".jpeg"):
                continue
            for sid in ids:
                if f.name == f"{sid}{f.suffix}" or (
                        f.name.startswith(sid)
                        and not f.name[len(sid)].isalnum()):
                    stills.setdefault(sid, []).append(
                        _still_entry(sid, f))
                    break
    certifying = bool(args.require_triage or args.triage)
    fixed_policy = args.min_conf == CERT_MIN_CONF \
        and args.min_len == CERT_MIN_LEN
    # Bind the scan to the exact inputs it judged (CR
    # PR #8): text_overlap_report requires both hashes
    # before this report can certify rendered coverage,
    # so a scan of stale stills cannot certify a newer
    # film/shotlist/manifest. The terminal scan outcome
    # and detection policy are recorded in the artifact
    # itself (CR PR #8 review 6426069946): the JSON
    # consumer never sees this process's exit code, so
    # an incomplete or custom-threshold scan must say so
    # where it will be read.
    report = {"shots": {}, "flags": [],
              "scan_status": "incomplete",
              "scan_complete": False,
              "incomplete_shots": [],
              "ocr_frames_scanned": 0,
              "detection_policy": {
                  "min_conf": args.min_conf,
                  "min_len": args.min_len,
                  "fixed": fixed_policy,
                  "certifying": bool(
                      certifying and fixed_policy)},
              "inputs": {
                  "shotlist_sha256": hashlib.sha256(
                      Path(args.shotlist)
                      .read_bytes()).hexdigest(),
                  "manifest_sha256": hashlib.sha256(
                      Path(args.manifest)
                      .read_bytes()).hexdigest()}}

    def finish(status, rc):
        report["scan_status"] = status
        report["scan_complete"] = status == "complete"
        sources = sorted({
            fr.get("source")
            for rec in report["shots"].values()
            if isinstance(rec, dict)
            for fr in rec.get("frames") or []
            if fr.get("source")})
        mode = sources[0] if len(sources) == 1 else \
            "mixed" if sources else "none"
        print(f"OCR frames: "
              f"{report['ocr_frames_scanned']} frame(s) "
              f"OCR'd (coordinate source: {mode})")
        if args.out:
            # K2a (W-24): binary write of the canonical
            # encoding.
            Path(args.out).write_bytes(
                json.dumps(report, indent=1)
                .encode("utf-8"))
            print(f"wrote {args.out}")
        return rc

    if not stills:
        print("SCAN EMPTY: no stills were mapped to shots — "
              "an empty scan is not a clean scan")
        return finish("empty", 1)

    man = {sh["shot_id"]: sh for sh in manifest["shots"]}

    def judged(sid):
        shot = shotlist.get(sid)
        if sid not in man or shot is None:
            return False
        if _is_diagram_shot(shot):
            # Diagram text is painted overlay text even
            # on a DocPage / document asset: it stays in
            # scope (region-scanned for DocPage).
            return True
        asset = pool.get(shot.get("asset_id") or "", {})
        return shot["template"] != "DocPage" \
            and asset.get("content_class") != "document"

    judged_sids = [sid for sid in sorted(stills)
                   if judged(sid)]
    # Film binding (CR PR #8): certification extracts
    # the judged frames from --film itself, at the
    # supplied stills' moments. Pack records alone are
    # preflight: a forged pack with the correct film
    # digest beside clean stills must not yield a
    # verified binding. Unverified stills BLOCK before
    # OCR, so no coverage record from them can be
    # misread as film evidence downstream.
    film_sha = args.film_sha256
    judged_frames = {}
    if certifying and not fixed_policy:
        problem = (
            f"certifying scan at custom detection policy "
            f"--min-conf {args.min_conf:g} --min-len "
            f"{args.min_len}: certification requires the "
            f"fixed policy (min_conf={CERT_MIN_CONF:g}, "
            f"min_len={CERT_MIN_LEN}); custom thresholds "
            f"are diagnostic only and may discard "
            f"undeclared words before triage")
        report["film_binding"] = {
            "verified": False, "method": None,
            "problems": [problem]}
        report["triage"] = {
            "status": "blocked", "film_sha256": None,
            "binding_problems": [problem]}
        print(f"TRIAGE blocked: {problem}")
        return finish("blocked", 4)
    if certifying or args.film or args.stills_pack:
        problems = []
        method = None
        extraction_error = None
        measured = None
        if args.film:
            try:
                measured = _sha256_file(args.film)
            except OSError as exc:
                problems.append(
                    f"--film unreadable: {exc}")
            if measured and film_sha \
                    and measured != film_sha:
                problems.append(
                    f"--film hashes {measured[:12]}…, "
                    f"--film-sha256 declares "
                    f"{film_sha[:12]}…")
            film_sha = measured or film_sha
        pack_problems = []
        pack_coordinates = {}
        if args.stills_pack:
            # One locked snapshot for validation AND
            # coordinate selection (review 6431004957):
            # a concurrent rebuild must not swap the
            # pack generation between the two.
            pack_problems, pack_coordinates, _pack = \
                _resolve_stills_pack(
                    args.stills_pack,
                    film_sha256=film_sha,
                    shotlist_sha256=report["inputs"]
                    ["shotlist_sha256"],
                    manifest_sha256=report["inputs"]
                    ["manifest_sha256"],
                    stills=stills,
                    judged_sids=judged_sids)
        if not problems and args.film:
            method = "film-extracted-frames"
            problems += pack_problems
            if not problems:
                # Moments: pack probe coordinates where
                # the pack names the supplied stills,
                # COMBINED with the stills' own
                # explicit/label moments (CR PR #8 review
                # 6429625073: a pack match discarded every
                # supplied timestamp for the shot, so a
                # transient overlay at the supplied moment
                # escaped inspection). A shot carrying
                # no moment at all fails closed in
                # _extract_film_frames.
                explicit_coordinates = {}
                for sid in judged_sids:
                    entries = []
                    for e in stills.get(sid) or []:
                        if e.get("timestamp_s") is not None \
                                or e.get("frame_in_shot") \
                                is not None \
                                or str(e.get("label")
                                       or "").lower() \
                                in _PROBE_LABELS:
                            entries.append({
                                "label": e.get("label"),
                                "file": e["path"].name,
                                "timestamp_s":
                                    e.get("timestamp_s"),
                                "frame_in_shot":
                                    e.get("frame_in_shot"),
                                "source":
                                    "supplied-still-"
                                    "coordinates"})
                    if entries:
                        explicit_coordinates[sid] = entries
                coordinates = _merge_coordinates(
                    pack_coordinates, explicit_coordinates)
                try:
                    extracted = _extract_film_frames(
                        args.film, manifest, shotlist,
                        judged_sids, workdir,
                        coordinates=coordinates)
                    if _sha256_file(args.film) != film_sha:
                        problems.append(
                            "--film changed while its "
                            "frames were extracted; the "
                            "judged frames do not bind to "
                            "the recorded hash")
                    else:
                        judged_frames.update(extracted)
                except (ValueError, OSError) as exc:
                    extraction_error = str(exc)
        elif not problems and args.stills_pack \
                and certifying:
            method = "stills-pack-preflight"
            problems += pack_problems
            problems.append(
                "certifying run over pack records alone: "
                "a stills pack cannot prove its stills "
                "came from the film it names (a forged "
                "pack can carry the correct digest "
                "beside clean stills); pass --film so "
                "the judged frames are extracted from "
                "the film itself — pack matching stays "
                "preflight")
        elif not problems and certifying:
            problems.append(
                "certifying run over unverified stills: "
                "pass --film (judged frames are "
                "extracted from it at the supplied "
                "stills' moments); a declared "
                "--film-sha256 alone does not prove "
                "the stills came from that film")
        if args.stills_pack and not args.film \
                and not certifying:
            # Preflight pack scan: supplied stills are
            # OCR'd as data, but nothing certifies —
            # no film hash, no verified binding.
            report["film_binding"] = {
                "verified": False,
                "method": "stills-pack-preflight",
                "preflight_only": True,
                "problems": pack_problems}
            print("SCAN preflight: stills-pack records "
                  "alone do not certify film provenance; "
                  "this scan is not film evidence")
        else:
            binding = {
                "verified": not problems
                and extraction_error is None
                and method == "film-extracted-frames",
                "method": method, "problems": problems}
            if args.stills_pack and args.film \
                    and not pack_problems:
                binding["pack_verified"] = True
            report["film_binding"] = binding
        if extraction_error is not None:
            report["film_binding"]["problems"] = \
                [extraction_error]
            report["film_binding"]["verified"] = False
            report["triage"] = {
                "status": "blocked", "film_sha256": None,
                "binding_problems": [extraction_error]}
            print(f"SCAN INCOMPLETE: film frames could "
                  f"not be extracted — {extraction_error}; "
                  f"unverified stills are not judged in "
                  f"their place")
            return finish("incomplete", 3)
        if problems:
            report["triage"] = {
                "status": "blocked", "film_sha256": None,
                "binding_problems": problems}
            for p in problems:
                print(f"TRIAGE blocked: {p}")
            return finish("blocked", 4)
        if args.film:
            # Verified: the hash recorded is the film
            # whose extracted frames are judged below.
            report["film_sha256"] = film_sha
    else:
        report["film_binding"] = {
            "verified": False,
            "method": "supplied-stills-preflight",
            "preflight_only": True, "problems": []}
    env = manifest.get("env") or {}
    env_size = (env.get("width"), env.get("height")) \
        if isinstance(env.get("width"), (int, float)) \
        and isinstance(env.get("height"), (int, float)) \
        else None
    scanned = 0
    incomplete = []
    for sid, entries in sorted(stills.items()):
        mshot = man.get(sid)
        shot = shotlist.get(sid)
        if mshot is None or shot is None:
            # A mapped shot the inputs do not know was
            # not judged; absence is never a pass.
            print(f"SCAN: stills named for unknown shot "
                  f"{sid} — not judged")
            report["shots"][sid] = {
                "scan_incomplete":
                    "stills mapped to a shot absent from "
                    "the manifest/shotlist"}
            incomplete.append(sid)
            continue
        asset = pool.get(shot.get("asset_id") or "", {})
        if not judged(sid):
            report["shots"][sid] = {"skipped": "document shot"}
            continue
        # Judged frames: film-extracted records when
        # --film verified above, else the supplied
        # stills themselves (preflight/diagnostic).
        if sid in judged_frames:
            frames = judged_frames[sid]
        else:
            frames = [{
                "path": e["path"],
                "label": e.get("label"),
                "timestamp_s": e.get("timestamp_s"),
                "frame_in_shot": e.get("frame_in_shot"),
                "source": "supplied-still"}
                for e in entries]
        # Declared on-screen words (manifest elements)
        # vs pool metadata (identity/credit/narration):
        # only declared words earn substring/fuzzy OCR
        # tolerance below (CR PR #8).
        declared = set()
        for e in mshot["elements"]:
            if e.get("text"):
                declared |= tokens(e["text"])
        if _is_diagram_shot(shot):
            for surf in diagram_surfaces(shot):
                declared |= tokens(surf["text"])
        metadata = set()
        for field in ("identity_as_read", "credit", "narration_line"):
            metadata |= tokens(asset.get(field))
        expected = declared | metadata
        # DocPage diagram: OCR the painted node regions
        # only, never the archival page body.
        regions = None
        if _is_docpage_diagram(shot):
            regions = [
                e["bbox"] for e in mshot["elements"]
                if e.get("kind") == "diagram-node"
                and isinstance(e.get("bbox"), dict)
                and all(isinstance(e["bbox"].get(k),
                                   (int, float))
                        for k in ("x", "y", "w", "h"))]
        # Per-surface rendered regions (CR PR #8 review
        # 6429625073): each diagram title/node surface is
        # measured in its own manifest element region and
        # the reading keeps that surface identity — a
        # same-spelled caption elsewhere in the frame
        # cannot certify a missing node, and DocPage node
        # crops are never merged into one word set.
        surface_regions = []
        if _is_diagram_shot(shot):
            for surf in diagram_surfaces(shot):
                element = _surface_element(
                    surf, shot, mshot)
                surface_regions.append((surf, element))
        found = {}
        frame_records = []
        try:
            for fr in frames:
                if regions is not None:
                    frame_found = scan_still_boxes(
                        fr["path"], regions,
                        env_size=env_size,
                        min_conf=args.min_conf)
                else:
                    frame_found = scan_still(
                        fr["path"],
                        min_conf=args.min_conf)
                report["ocr_frames_scanned"] += 1
                surface_readings = []
                for surf, element in surface_regions:
                    if element is None:
                        continue
                    region_found = scan_region_words(
                        fr["path"], element["region"],
                        env_size=env_size)
                    for w, c in sorted(
                            region_found.items()):
                        # Region-only words join the
                        # frame's found set (CR PR #8
                        # review 6430401364, Major):
                        # stored only in surface_readings
                        # — whose filter discards words
                        # outside the surface's own token
                        # set — an undeclared word read
                        # inside a node region never
                        # reached the flag loop below, and
                        # a certifying scan returned clean
                        # over viewer-visible text. Merged
                        # here, the declared-word and
                        # tolerance checks judge it like
                        # any whole-frame read, and it is
                        # recorded in usable_readings.
                        frame_found[w] = max(
                            c, frame_found.get(w, -1))
                        if c >= args.min_conf:
                            surface_readings.append({
                                "surface":
                                    surf["surface"],
                                "element_id":
                                    element["element_id"],
                                "region":
                                    element["region"],
                                "word": w,
                                "conf": round(c, 1)})
                usable = [{"word": w, "conf": round(c, 1)}
                          for w, c in sorted(
                              frame_found.items())
                          if c >= args.min_conf]
                frame_records.append({
                    "label": fr.get("label"),
                    "timestamp_s": fr.get("timestamp_s"),
                    "frame_in_shot":
                        fr.get("frame_in_shot"),
                    "source": fr.get("source"),
                    "words_read": len(frame_found),
                    "usable_readings": usable,
                    "surface_readings": surface_readings,
                    "judged_still_sha256":
                        _sha256_file(fr["path"])})
                for w, c in frame_found.items():
                    found[w] = max(c, found.get(w, -1))
        except (OcrUnavailable, OSError, ValueError) as exc:
            # v2.11 (Class M1, F-44): this shot's scan did
            # not run — recorded as scan-incomplete, and
            # the run exits INCOMPLETE below.
            report["shots"][sid] = {
                "scan_incomplete": str(exc),
                "frames": frame_records}
            incomplete.append(sid)
            continue
        scanned += 1
        flags = []
        for w, c in sorted(found.items()):
            if c < args.min_conf or len(w) < args.min_len:
                continue
            if w in expected:
                continue  # exact declared/metadata word
            # Substring/fuzzy tolerance is declared-only
            # (CR PR #8): a metadata word that merely
            # contains, or sits one edit from, a separate
            # recovered word is not measured evidence the
            # recovered word is that metadata text — e.g.
            # a HOUSE overlay beside HOUSEKEEPING in
            # identity_as_read. Without measured evidence
            # the recovered word stays flagged for triage.
            if any(w in e or e in w for e in declared if len(e) >= 4):
                continue  # OCR split/merge of a declared word
            if any(_levenshtein(w, e) <= 1 for e in declared
                   if len(e) >= 4 and abs(len(e) - len(w)) <= 1):
                continue  # one-letter OCR misread of a declared word
            flags.append({"word": w, "conf": round(c)})
            report["flags"].append({
                "shot_id": sid, "word": w,
                "conf": round(c),
                "stills": [str(fr["path"])
                           for fr in frames]})
        # Usable readings (CR PR #8): words_read counts
        # every recovered token, including low-confidence
        # ones discarded from flags above; coverage
        # consumers require a reading at the scanner
        # threshold, recorded here with its confidence
        # and the film timestamp it was read at.
        usable_by_word = {}
        for fr in frame_records:
            for r in fr["usable_readings"]:
                prev = usable_by_word.get(r["word"])
                if prev is None or r["conf"] > prev["conf"]:
                    usable_by_word[r["word"]] = {
                        "word": r["word"],
                        "conf": r["conf"],
                        "timestamp_s": fr["timestamp_s"]}
        usable = [usable_by_word[w]
                  for w in sorted(usable_by_word)]
        record = {
            "words_read": len(found),
            "usable_words_read": len(usable),
            "usable_readings": usable,
            "ocr_min_conf": args.min_conf,
            "frames": frame_records,
            "judged_stills_sha256": [
                fr["judged_still_sha256"]
                for fr in frame_records],
            "flags": flags}
        if _is_diagram_shot(shot):
            # Per-surface evidence: readings from each
            # diagram title/node's OWN rendered region
            # during its visible interval, carrying the
            # surface/element/region identity the
            # consumer re-checks. A caption read in the
            # same shot does not certify the diagram; a
            # surface with no manifest region stays
            # unread with the reason recorded.
            surfaces = []
            for surf, element in surface_regions:
                bound = {**surf, **(element or {})}
                readings, read = _surface_readings(
                    bound, frame_records)
                entry = {**bound,
                         "readings": readings,
                         "read": read}
                if element is None:
                    entry["region_missing"] = (
                        "no manifest element with matching "
                        "text and a usable bbox/textBox "
                        "paints this surface; it cannot be "
                        "region-measured")
                surfaces.append(entry)
            record["diagram_surfaces"] = surfaces
            # An unread required surface fails a
            # CERTIFYING scan here, at the producer (CR
            # PR #8 review 6430044715): blank DocPage node
            # regions recorded read=False yet the scan
            # returned scan_status=complete / exit 0 and
            # final_gates reported PASS — the consumer
            # rejecting the evidence later does not correct
            # the scanner's false success. No surface is
            # exempt because tokenisation discards its
            # text (CR PR #8 review 6430401364): "9" and
            # magnitude letters are tokens now, and any
            # unread painted surface blocks. Diagnostic
            # (non-certifying) scans stay available and
            # record the unread surfaces without claiming
            # certification.
            _unread = [s["surface"] for s in surfaces
                       if not s["read"]]
            if _unread:
                record["unread_diagram_surfaces"] = _unread
                if certifying:
                    record["scan_incomplete"] = (
                        "diagram surface(s) "
                        + ", ".join(
                            record[
                                "unread_diagram_surfaces"])
                        + " were not read from their own "
                          "rendered regions during their "
                          "visible interval — a certifying "
                          "scan cannot complete over unread "
                          "painted text")
                    if sid not in incomplete:
                        incomplete.append(sid)
        report["shots"][sid] = record
    report["incomplete_shots"] = sorted(incomplete)
    if incomplete:
        # v2.11 (Class M1, F-44): at least one shot's scan
        # did not run — the scan is INCOMPLETE (exit 3),
        # however the scanned shots read. The artifact
        # records that terminal outcome; its flag list
        # must never be read as clean.
        print(f"SCAN INCOMPLETE: scan did not complete "
              f"for {len(incomplete)} shot(s): "
              f"{', '.join(sorted(set(incomplete)))} — an "
              f"unscanned or unread shot is not a clean "
              f"shot")
        return finish("incomplete", 3)
    if scanned == 0:
        print("SCAN EMPTY: every mapped shot was skipped or unknown — "
              "an empty scan is not a clean scan")
        return finish("empty", 1)
    print(f"unexpected-text scan: {scanned} shots scanned, "
          f"{len(report['flags'])} undeclared words flagged")
    for f in report["flags"]:
        print(f"  FLAG {f['shot_id']}: {f['word']} (conf {f['conf']})")
    rc = 0
    if certifying:
        # film_sha is the verified binding hash from
        # above (measured --film; judged frames were
        # extracted from it); unverified runs already
        # returned 4.
        triage = None
        if args.triage:
            try:
                triage = json.loads(
                    Path(args.triage).read_text())
            except Exception as e:
                print(f"TRIAGE blocked: triage record "
                      f"unreadable ({e})")
                triage = None
        # Period-signage evidence: OCR each flagged shot's
        # source photograph (pool asset file) and pass the
        # measured words in. Only flagged shots are scanned.
        # A source that cannot be resolved or OCR'd leaves
        # the shot absent from source_words, and
        # triage_verdict fails that flag closed.
        source_words = {}
        _dirs = [Path(args.assets_dir)] if args.assets_dir \
            else []
        for _base in (Path(args.pool).parent,
                      Path(args.shotlist).parent):
            _dirs += [_base / "assets", _base]
        for sid in sorted({f["shot_id"]
                           for f in report["flags"]}):
            _shot = shotlist.get(sid) or {}
            _file = (pool.get(_shot.get("asset_id") or "")
                     or {}).get("file")
            _src = next((d / _file for d in _dirs
                         if _file and (d / _file).is_file()),
                        None)
            if _src is None:
                print(f"TRIAGE source photo for {sid} "
                      f"unresolved (asset file {_file!r}) "
                      f"— period-signage cannot clear "
                      f"without source evidence")
                continue
            try:
                _found = scan_still(_src, min_conf=args.min_conf)
            except (OcrUnavailable, OSError) as exc:
                print(f"TRIAGE source photo for {sid} "
                      f"unreadable ({exc}) — period-"
                      f"signage cannot clear without "
                      f"source evidence")
                continue
            source_words[sid] = {
                w for w, c in _found.items()
                if c >= args.min_conf}
        status, counts = triage_verdict(
            report["flags"], triage, film_sha,
            source_words=source_words)
        report["film_sha256"] = film_sha
        report["triage"] = {"status": status,
                            "film_sha256": film_sha,
                            **counts}
        print(f"TRIAGE {status}: flags={counts['flags']} "
              f"period-signage={counts['period_signage']} "
              f"undeclared-overlay="
              f"{counts['undeclared_overlay']} "
              f"untriaged={counts['untriaged']} "
              f"stale={counts['stale']} "
              f"invalid={counts['invalid']} "
              f"film_sha256={film_sha}")
        if status != "triaged":
            rc = 4
    return finish("complete", rc)


if __name__ == "__main__":
    raise SystemExit(main())
