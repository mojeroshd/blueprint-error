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
"document".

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
or --triage) records film_sha256 only when the judged
images are verified against that film — either frames
extracted here from --film at each judged shot's probe
times (the supplied stills then only select the shots;
they are never OCR'd), or supplied stills whose SHA-256
each verify against a --stills-pack (build_stills_pack
pack.json, or its directory) whose inputs bind it to the
same film, shotlist and manifest hashes. A bare declared
--film-sha256 over unverified stills certifies nothing:
old clean stills beside a new film BLOCK (exit 4) and the
report records film_binding.verified=false with no
film_sha256 and no triaged status. Each shot record also
carries usable_readings — recovered words at or above
--min-conf with their confidences — because words_read
alone counts low-confidence tokens discarded from flags,
and diagram coverage (text_overlap_report) requires a
usable reading, not merely a token.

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
      [--film FILM.mp4 | --stills-pack PACK.json|DIR]
MAP.json: {"SHOT_ID": ["still.png", ...], ...}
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


def tokens(text):
    out = set()
    for raw in WORD_RE.findall(text or ""):
        w = raw.upper().replace("’", "'").strip("'-")
        if len(w) >= 2:
            out.add(w)
    return out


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
                        for w in tokens(text):
                            prev = edge_words.get(w)
                            regions = (prev[1] if prev
                                       else set())
                            regions.add(region)
                            edge_words[w] = (
                                max(conf, prev[0]) if prev
                                else conf, regions,
                                (bx, by, bw, bh))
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
    for w, (cf, sightings, box) in edge_found.items():
        if len(sightings) < 2:
            # One sighting is a tile-edge garble; a complete
            # word straddling a boundary is read whole (and
            # edge-dropped) by both neighbouring tiles.
            continue
        # A fragment/garble sits inside the box of the whole
        # word another pass recovered; a complete straddling
        # word overlaps no recovered box.
        def _overlaps(b):
            ix = max(0.0, min(box[0] + box[2], b[0] + b[2])
                     - max(box[0], b[0]))
            iy = max(0.0, min(box[1] + box[3], b[1] + b[3])
                     - max(box[1], b[1]))
            return ix * iy > 0.3 * max(1.0, box[2] * box[3])
        # Containment veto (CR PR #8): a longer recovered
        # word suppresses this edge word only when that
        # read meets --min-conf AND its box overlaps the
        # edge word's box — a weak read, or the same
        # spelling elsewhere in the frame (a separate
        # HOUSE overlay beside HOUSEKEEPING signage), must
        # not remove the word from triage. No box for the
        # longer word: no suppression.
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
        # must not suppress the tiles' whole-word recovery.
        found[w] = max(cf, found.get(w, -1))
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


def _verify_stills_pack(pack_arg, *, film_sha256,
                        shotlist_sha256, manifest_sha256,
                        stills, judged_sids):
    """Problems binding the judged stills to the film
    through a build_stills_pack pack (CR PR #8): the
    pack's inputs must name this film/shotlist/manifest,
    and every judged still's measured SHA-256 must be a
    stills_sha256 entry the pack recorded for that shot
    (a same-named still with other bytes is a mismatch,
    never a pass). [] means verified. The pack builder
    extracted those stills from the film it hashed into
    inputs.film_sha256, so hash equality here is what
    joins the OCR'd images to that film."""
    pack_path = Path(pack_arg)
    if pack_path.is_dir():
        pack_path = pack_path / "pack.json"
    try:
        pack = json.loads(pack_path.read_text())
    except (OSError, ValueError) as exc:
        return [f"stills pack {pack_path} unreadable: {exc}"]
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
        for p in stills.get(sid) or []:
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


def _extract_film_frames(film, manifest, shotlist,
                         judged_sids, workdir):
    """{shot_id: [frame paths]} extracted from --film at
    each judged shot's probe times (CR PR #8), reusing
    build_stills_pack's window/probe/seek logic so the
    judged frames are the pack's probes, never a second
    sampling rule. Raises ValueError naming why no
    verified frame exists — the caller fails closed."""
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
    out = {}
    for i, sid in enumerate(judged_sids):
        shot = shotlist.get(sid) or {}
        try:
            a0, b0 = bsp.shot_window_s(shot, fps)
            samples = bsp.sample_times(a0, b0, fps)
        except ValueError as exc:
            raise ValueError(f"{sid}: {exc}") from exc
        paths = []
        for label, t in samples:
            if not a0 <= t < b0:
                raise ValueError(
                    f"{sid} {label} sample {t:.3f}s "
                    f"outside shot [{a0:.3f}, {b0:.3f})")
            png = Path(workdir) / f"{i}-{label}.png"
            r = subprocess.run(
                ["ffmpeg", "-v", "error", "-y",
                 "-ss", bsp.seek_arg(t), "-i", str(film),
                 "-frames:v", "1", str(png)],
                capture_output=True, text=True)
            if r.returncode != 0 or not png.exists():
                raise ValueError(
                    f"no frame of --film at {t:.3f}s "
                    f"for {sid} {label}: "
                    f"{(r.stderr or '')[:200]}")
            paths.append(png)
        out[sid] = paths
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--shotlist", required=True)
    ap.add_argument("--pool", required=True)
    ap.add_argument("--stills-map")
    ap.add_argument("--stills-dir")
    ap.add_argument("--out")
    ap.add_argument("--min-conf", type=float, default=40.0)
    ap.add_argument("--min-len", type=int, default=4)
    ap.add_argument("--triage",
                    help="triage record JSON bound to the "
                         "film sha256 (see module docstring)")
    ap.add_argument("--film-sha256",
                    help="sha256 of the film the triage "
                         "record must be bound to")
    ap.add_argument("--film",
                    help="film file: hashed here, and the "
                         "judged frames are extracted "
                         "from it at each shot's probe "
                         "times (supplied stills only "
                         "select the shots)")
    ap.add_argument("--stills-pack",
                    help="build_stills_pack pack.json (or "
                         "its directory) bound to the "
                         "film: every judged still must "
                         "hash to a stills_sha256 entry "
                         "for its shot")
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
        stills = {k: [Path(p) for p in v] for k, v in raw.items()}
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
                    stills.setdefault(sid, []).append(f)
                    break
    if not stills:
        print("SCAN EMPTY: no stills were mapped to shots — "
              "an empty scan is not a clean scan")
        return 1

    man = {sh["shot_id"]: sh for sh in manifest["shots"]}
    # Bind the scan to the exact inputs it judged (CR
    # PR #8): text_overlap_report requires both hashes
    # before this report can certify rendered coverage,
    # so a scan of stale stills cannot certify a newer
    # film/shotlist/manifest.
    report = {"shots": {}, "flags": [],
              "inputs": {
                  "shotlist_sha256": hashlib.sha256(
                      Path(args.shotlist)
                      .read_bytes()).hexdigest(),
                  "manifest_sha256": hashlib.sha256(
                      Path(args.manifest)
                      .read_bytes()).hexdigest()}}
    # Film binding (CR PR #8): certifying runs, and any
    # run naming a film or pack, must verify the judged
    # images against that film before film_sha256 or a
    # triaged status is recorded. Unverified stills
    # BLOCK here, before OCR: no coverage record from
    # them can be misread as film evidence downstream.
    certifying = bool(args.require_triage or args.triage)
    film_sha = args.film_sha256
    judged_paths = dict(stills)
    if certifying or args.film or args.stills_pack:
        judged_sids = [
            sid for sid in sorted(stills)
            if sid in man and sid in shotlist
            and shotlist[sid]["template"] != "DocPage"
            and (pool.get(shotlist[sid].get("asset_id")
                          or "", {})
                 .get("content_class") != "document")]
        problems = []
        method = None
        extraction_error = None
        if args.film:
            try:
                measured = _sha256_file(args.film)
            except OSError as exc:
                measured = None
                problems.append(
                    f"--film unreadable: {exc}")
            if measured and film_sha \
                    and measured != film_sha:
                problems.append(
                    f"--film hashes {measured[:12]}…, "
                    f"--film-sha256 declares "
                    f"{film_sha[:12]}…")
            film_sha = measured or film_sha
        if not film_sha and args.stills_pack:
            _pp = Path(args.stills_pack)
            if _pp.is_dir():
                _pp = _pp / "pack.json"
            try:
                film_sha = (json.loads(_pp.read_text())
                            .get("inputs") or {}) \
                    .get("film_sha256")
            except (OSError, ValueError, AttributeError):
                film_sha = None
        if not problems and args.stills_pack:
            method = "stills-pack"
            problems += _verify_stills_pack(
                args.stills_pack, film_sha256=film_sha,
                shotlist_sha256=report["inputs"]
                ["shotlist_sha256"],
                manifest_sha256=report["inputs"]
                ["manifest_sha256"],
                stills=stills, judged_sids=judged_sids)
        elif not problems and args.film:
            method = "film-extracted-frames"
            try:
                extracted = _extract_film_frames(
                    args.film, manifest, shotlist,
                    judged_sids, workdir)
                if _sha256_file(args.film) != film_sha:
                    problems.append(
                        "--film changed while its frames "
                        "were extracted; the judged frames "
                        "do not bind to the recorded hash")
                else:
                    judged_paths.update(extracted)
            except (ValueError, OSError) as exc:
                extraction_error = str(exc)
        elif not problems and certifying:
            problems.append(
                "certifying run over unverified stills: "
                "pass --film (judged frames are "
                "extracted from it) or --stills-pack "
                "bound to the film; a declared "
                "--film-sha256 alone does not prove "
                "the stills came from that film")
        report["film_binding"] = {
            "verified": not problems
            and extraction_error is None,
            "method": method, "problems": problems}
        if extraction_error is not None:
            report["film_binding"]["problems"] = \
                [extraction_error]
            report["triage"] = {
                "status": "blocked", "film_sha256": None,
                "binding_problems": [extraction_error]}
            print(f"SCAN INCOMPLETE: film frames could "
                  f"not be extracted — {extraction_error}; "
                  f"unverified stills are not judged in "
                  f"their place")
            if args.out:
                Path(args.out).write_bytes(
                    json.dumps(report, indent=1)
                    .encode("utf-8"))
                print(f"wrote {args.out}")
            return 3
        if problems:
            report["triage"] = {
                "status": "blocked", "film_sha256": None,
                "binding_problems": problems}
            for p in problems:
                print(f"TRIAGE blocked: {p}")
            if args.out:
                Path(args.out).write_bytes(
                    json.dumps(report, indent=1)
                    .encode("utf-8"))
                print(f"wrote {args.out}")
            return 4
        # Verified: the hash recorded is the film whose
        # frames (or pack-bound stills) are judged below.
        report["film_sha256"] = film_sha
    scanned = 0
    incomplete = []
    for sid, paths in sorted(stills.items()):
        mshot = man.get(sid)
        shot = shotlist.get(sid)
        if mshot is None or shot is None:
            print(f"SCAN: stills named for unknown shot {sid} — skipped")
            continue
        asset = pool.get(shot.get("asset_id") or "", {})
        if shot["template"] == "DocPage" \
                or asset.get("content_class") == "document":
            report["shots"][sid] = {"skipped": "document shot"}
            continue
        # Film-extracted frames replace the supplied
        # stills when --film verified above (CR PR #8).
        paths = judged_paths.get(sid, paths)
        # Declared on-screen words (manifest elements)
        # vs pool metadata (identity/credit/narration):
        # only declared words earn substring/fuzzy OCR
        # tolerance below (CR PR #8).
        declared = set()
        for e in mshot["elements"]:
            if e.get("text"):
                declared |= tokens(e["text"])
        metadata = set()
        for field in ("identity_as_read", "credit", "narration_line"):
            metadata |= tokens(asset.get(field))
        expected = declared | metadata
        found = {}
        try:
            for p in paths:
                for w, c in scan_still(p, min_conf=args.min_conf).items():
                    found[w] = max(c, found.get(w, -1))
        except OcrUnavailable as exc:
            # v2.11 (Class M1, F-44): this shot's scan did
            # not run — recorded as scan-incomplete, and the
            # run exits INCOMPLETE below.
            report["shots"][sid] = {"scan_incomplete": str(exc)}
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
            report["flags"].append({"shot_id": sid, "word": w,
                                    "conf": round(c),
                                    "stills": [str(p) for p in paths]})
        # Usable readings (CR PR #8): words_read counts
        # every recovered token, including low-confidence
        # ones discarded from flags above; coverage
        # consumers require a reading at the scanner
        # threshold, recorded here with its confidence.
        usable = [{"word": w, "conf": round(c, 1)}
                  for w, c in sorted(found.items())
                  if c >= args.min_conf]
        report["shots"][sid] = {
            "words_read": len(found),
            "usable_words_read": len(usable),
            "usable_readings": usable,
            "ocr_min_conf": args.min_conf,
            "judged_stills_sha256": [
                _sha256_file(p) for p in paths],
            "flags": flags}
    if incomplete:
        # v2.11 (Class M1, F-44): at least one shot's scan
        # did not run — the scan is INCOMPLETE (exit 3),
        # however the scanned shots read.
        print(f"SCAN INCOMPLETE: OCR could not run for "
              f"{len(incomplete)} shot(s): "
              f"{', '.join(incomplete)} — an unscanned shot "
              f"is not a clean shot")
        if args.out:
            Path(args.out).write_bytes(
                json.dumps(report, indent=1).encode("utf-8"))
            print(f"wrote {args.out}")
        return 3
    if scanned == 0:
        print("SCAN EMPTY: every mapped shot was skipped or unknown — "
              "an empty scan is not a clean scan")
        return 1
    print(f"unexpected-text scan: {scanned} shots scanned, "
          f"{len(report['flags'])} undeclared words flagged")
    for f in report["flags"]:
        print(f"  FLAG {f['shot_id']}: {f['word']} (conf {f['conf']})")
    rc = 0
    if args.require_triage or args.triage:
        # film_sha is the verified binding hash from
        # above (measured --film, or the pack-bound
        # hash); unverified runs already returned 4.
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
    if args.out:
        # K2a (W-24): binary write of the canonical encoding.
        Path(args.out).write_bytes(
            json.dumps(report, indent=1).encode("utf-8"))
        print(f"wrote {args.out}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
