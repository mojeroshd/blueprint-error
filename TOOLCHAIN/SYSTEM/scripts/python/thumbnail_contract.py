#!/usr/bin/env python3
"""Thumbnail contract checker (docs/thumbnail-policy.md).

Restored 2026-11-22 (audit item P): the policy file is the Gate-5
authority for thumbnails but declared its own checker missing.
This is the minimal checker the policy's contract needs — it
validates a thumbnails directory against the recorded contract:

- the directory holds exactly one file, all of them images
  (no extra files of any kind);
- each image is a genuine, decodable JPG or PNG;
- each is 16:9 within 1% and at least 1280x720;
- each is at most 2,000,000 bytes;
- one thumbnail ships by default (owner 2026-12-11);
  three only for Test & Compare at >=3,000 expected impressions.

The proof producer (`proof`) also binds the packaging rules
of docs/STAGE_RULES.md P4 (RULES K24 story-first, Phase 2
packaging order 2026-12-25; K24 amendment 2026-12-30): the
title is at most 55 chars, carries no dry textbook frame
("Explained", "What Was"), contains the recognizable
disaster/entity anchor given as --anchor and a specific
number or contrast (a digit, a spelled number or a contrast
marker such as "but"/"vs"/"until"/"never"); the focal
subject covers at least 40% of the frame (--focal-bbox,
normalized x0,y0,x1,y1); the thumbnail text is at most 3
words and shares
under 50% of its words with the title; and real downscaled
320x180 and 160x90 mobile previews are written beside the
proof and bound by SHA-256 (the former literal
"mobile_preview": "320x180" string proved nothing).

"No artificial enlargement" cannot be proven from pixels (the
same limit publication_step.validate_owner_image records); this
checker verifies the measurable contract and says so.

Usage: thumbnail_contract.py THUMBNAILS_DIR
Exit 0 and "THUMBNAIL CONTRACT: PASS" when the contract holds;
exit 1 with one line per violation otherwise.
"""
import hashlib
import sys
from pathlib import Path

MAX_BYTES = 2_000_000
MIN_WIDTH, MIN_HEIGHT = 1280, 720
EXPECTED_COUNT = 1


def validate_thumbnails(directory):
    """Return the list of contract violations for a directory."""
    from PIL import Image
    directory = Path(directory)
    if not directory.is_dir():
        return [f"not a directory: {directory}"]
    entries = sorted(directory.iterdir())
    files = [p for p in entries if p.is_file() and not p.is_symlink()]
    errors = []
    if len(entries) != EXPECTED_COUNT or len(files) != EXPECTED_COUNT:
        errors.append(
            f"thumbnails/ must contain exactly {EXPECTED_COUNT} image "
            f"files and nothing else (no extra files, subdirectories "
            f"or symlinks); found {len(entries)} entr(ies)")
    for path in entries:
        if path.is_symlink() or not path.is_file():
            errors.append(f"{path.name}: not a regular file — "
                          "thumbnails/ holds only the one image")
    digests = {}
    for path in files:
        name = path.name
        if path.stat().st_size > MAX_BYTES:
            errors.append(f"{name}: exceeds {MAX_BYTES} bytes")
        try:
            with Image.open(path) as image:
                fmt, width, height = image.format, image.width, image.height
                image.load()  # full decode: verify() passes truncated JPEGs
        except Exception:
            errors.append(f"{name}: not a decodable image")
            continue
        if fmt not in ("JPEG", "PNG"):
            errors.append(f"{name}: format {fmt}, must be JPG or PNG")
        if width < MIN_WIDTH or height < MIN_HEIGHT:
            errors.append(
                f"{name}: {width}x{height} is below "
                f"{MIN_WIDTH}x{MIN_HEIGHT}")
        if height and abs(width * 9 - height * 16) > height * 16 * 0.01:
            errors.append(f"{name}: {width}x{height} is not 16:9 "
                          "within 1%")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in digests:
            errors.append(
                f"{name}: byte-identical to {digests[digest]} — the "
                "duplicate thumbnail bytes")
        digests[digest] = name
    return errors


def validate_thumbnail_bytes(name, raw):
    """One-image contract over raw bytes — the seal's
    single validator (red-team 2026-12-11: the seal
    reimplemented a weaker check and oversize /
    wrong-ratio / truncated images passed)."""
    import io
    from PIL import Image
    errors = []
    if len(raw) > MAX_BYTES:
        errors.append(f"{name}: exceeds {MAX_BYTES} bytes")
    try:
        with Image.open(io.BytesIO(raw)) as image:
            fmt, width, height = (image.format,
                                  image.width,
                                  image.height)
            image.load()
    except Exception:
        return errors + [f"{name}: not a decodable image"]
    if fmt not in ("JPEG", "PNG"):
        errors.append(f"{name}: format {fmt}, must be JPG or PNG")
    if width < MIN_WIDTH or height < MIN_HEIGHT:
        errors.append(f"{name}: {width}x{height} is below "
                      f"{MIN_WIDTH}x{MIN_HEIGHT}")
    if height and abs(width * 9 - height * 16) > height * 16 * 0.01:
        errors.append(f"{name}: {width}x{height} is not 16:9 "
                      "within 1%")
    return errors


PROOF_SCHEMA = "timeledger.thumbnail-proof.v1"

# Packaging rules (docs/STAGE_RULES.md P4; RULES K24
# story-first). One home for the numbers: youtube_upload
# imports story_title_problems from here.
TITLE_MAX_CHARS = 55   # K24 amendment 2026-12-30 (was 60)
FOCAL_MIN_AREA = 0.40   # focal subject share of the frame
#: A specific number or contrast (K24 amendment 2026-12-30):
#: a digit, a spelled number, or one of these contrast markers.
TITLE_NUMBER_WORDS = frozenset((
    "one two three four five six seven eight nine ten eleven "
    "twelve thirteen fourteen fifteen sixteen seventeen eighteen "
    "nineteen twenty thirty forty fifty sixty seventy eighty "
    "ninety hundred hundreds thousand thousands million millions "
    "billion billions half twice double triple first last "
    "single").split())
TITLE_CONTRAST_MARKERS = frozenset((
    "but yet vs versus until instead despite never not only "
    "without no nobody nothing while still before after "
    "wrong").split())
BANNED_TITLE_FRAMES = ("explained", "what was")
THUMB_TEXT_MAX_WORDS = 3
THUMB_TITLE_OVERLAP_MAX = 0.5   # refused at >= 50%
MOBILE_PREVIEW_SIZES = ((320, 180), (160, 90))


def _words(text):
    import re
    return re.findall(r"[a-z0-9]+(?:'[a-z0-9]+)?",
                      str(text or "").casefold())


def story_title_problems(title):
    """Story-first title rule (RULES K24; STAGE_RULES P4):
    problems list, empty when the title fits. The recognizable
    anchor in the first ~40 chars plus a twist is editorial
    and stays with the reviewer; the length cap and the banned
    textbook frames are measurable and checked here."""
    problems = []
    title = str(title or "").strip()
    if len(title) > TITLE_MAX_CHARS:
        problems.append(
            f"title is {len(title)} chars, over the "
            f"{TITLE_MAX_CHARS}-char story-first cap "
            f"(docs/STAGE_RULES.md P4; RULES K24)")
    low = " ".join(_words(title))
    for frame in BANNED_TITLE_FRAMES:
        if f" {frame} " in f" {low} ":
            problems.append(
                f'title uses the banned textbook frame '
                f'"{frame.title()}" (RULES K24 story-first)')
    return problems


def anchor_title_problems(title, anchor):
    """K24 amendment (2026-12-30): the title carries the
    recognizable disaster/entity anchor (the --anchor text,
    matched case-insensitively on its words) and a specific
    number or contrast (a digit, a TITLE_NUMBER_WORDS word or
    a TITLE_CONTRAST_MARKERS word). Whether the anchor is
    recognizable and the contrast honest stays editorial."""
    problems = []
    words = _words(anchor)
    if not words:
        return ["title anchor is missing — name the recognizable "
                "disaster/entity (--anchor) the title must carry"]
    low = " " + " ".join(_words(title)) + " "
    if " " + " ".join(words) + " " not in low:
        problems.append(
            f"title does not contain its anchor {anchor.strip()!r} "
            f"(RULES K24: recognizable disaster/entity anchor)")
    toks = set(_words(title))
    import re
    if not re.search(r"\d", str(title or "")) \
            and not toks & TITLE_NUMBER_WORDS \
            and not toks & TITLE_CONTRAST_MARKERS:
        problems.append(
            "title carries no specific number or contrast (a "
            "digit, a spelled number, or a contrast marker such "
            "as but/vs/until/never — RULES K24)")
    return problems


def parse_focal_bbox(value):
    """(x0, y0, x1, y1) floats from 'x0,y0,x1,y1' or a 4-list;
    ValueError when malformed or outside 0..1 / not ordered."""
    if isinstance(value, str):
        parts = [p.strip() for p in value.split(",")]
    elif isinstance(value, (list, tuple)):
        parts = list(value)
    else:
        raise ValueError("focal bbox must be 'x0,y0,x1,y1'")
    if len(parts) != 4:
        raise ValueError("focal bbox must have 4 numbers x0,y0,x1,y1")
    try:
        x0, y0, x1, y1 = (float(p) for p in parts)
    except (TypeError, ValueError):
        raise ValueError("focal bbox values must be numbers")
    if not (0.0 <= x0 < x1 <= 1.0 and 0.0 <= y0 < y1 <= 1.0):
        raise ValueError("focal bbox must be normalized 0..1 with "
                         "x0 < x1 and y0 < y1")
    return x0, y0, x1, y1


def focal_bbox_problems(value):
    """K24 amendment (2026-12-30): the focal subject's
    normalized box covers at least FOCAL_MIN_AREA of the
    frame."""
    try:
        x0, y0, x1, y1 = parse_focal_bbox(value)
    except ValueError as exc:
        return [str(exc)]
    area = (x1 - x0) * (y1 - y0)
    if area < FOCAL_MIN_AREA - 1e-9:
        return [f"focal subject covers {area:.0%} of the frame, "
                f"under {FOCAL_MIN_AREA:.0%} (RULES K24)"]
    return []


def thumbnail_text_problems(thumbnail_text, title):
    """<=3 words of thumbnail text and <50% of those words
    repeated from the title (overlap = shared distinct words /
    distinct thumbnail-text words). Empty text is allowed —
    it means the image carries no text."""
    if not isinstance(thumbnail_text, str):
        return ["thumbnail text must be a string "
                "(empty means no text)"]
    words = _words(thumbnail_text)
    problems = []
    if len(words) > THUMB_TEXT_MAX_WORDS:
        problems.append(
            f"thumbnail text has {len(words)} words, over "
            f"{THUMB_TEXT_MAX_WORDS} (docs/STAGE_RULES.md P4)")
    distinct = set(words)
    if distinct:
        shared = distinct & set(_words(title))
        ratio = len(shared) / len(distinct)
        if ratio >= THUMB_TITLE_OVERLAP_MAX:
            problems.append(
                f"thumbnail text repeats {len(shared)} of "
                f"{len(distinct)} word(s) from the title "
                f"({ratio:.0%}, must be under "
                f"{THUMB_TITLE_OVERLAP_MAX:.0%}) — the "
                "thumbnail complements the title, never "
                "restates it")
    return problems


def write_mobile_previews(raw, directory, stem):
    """Real downscaled previews (Pillow LANCZOS) saved as PNG
    in `directory`; returns {"320x180": {file, sha256}, ...}.
    These are the files a reviewer inspects for legibility at
    phone size (docs/thumbnail-policy.md)."""
    import io
    from PIL import Image
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    out = {}
    with Image.open(io.BytesIO(raw)) as image:
        image = image.convert("RGB")
        for width, height in MOBILE_PREVIEW_SIZES:
            name = f"{stem}-preview-{width}x{height}.png"
            buf = io.BytesIO()
            image.resize((width, height),
                         Image.LANCZOS).save(buf, format="PNG")
            data = buf.getvalue()
            (directory / name).write_bytes(data)
            out[f"{width}x{height}"] = {
                "file": name,
                "sha256": hashlib.sha256(data).hexdigest()}
    return out


def mobile_preview_problems(previews, directory=None):
    """Problems for the recorded previews; with `directory`,
    each file must exist there, hash to its record and decode
    at exactly its size."""
    import re
    problems = []
    if not isinstance(previews, dict):
        return ["mobile_previews missing — real 320x180 and "
                "160x90 preview files are required, not a "
                "size string"]
    for width, height in MOBILE_PREVIEW_SIZES:
        key = f"{width}x{height}"
        rec = previews.get(key)
        if not isinstance(rec, dict) \
                or not isinstance(rec.get("file"), str) \
                or not re.fullmatch(r"[0-9a-f]{64}",
                                    str(rec.get("sha256"))):
            problems.append(f"mobile preview {key} not recorded "
                            "as {file, sha256}")
            continue
        if directory is None:
            continue
        path = Path(directory) / Path(rec["file"]).name
        if not path.is_file():
            problems.append(f"mobile preview {key} file "
                            f"{path.name} is missing")
            continue
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != rec["sha256"]:
            problems.append(f"mobile preview {key} bytes do "
                            "not match the recorded sha256")
        try:
            import io
            from PIL import Image
            with Image.open(io.BytesIO(data)) as image:
                size = image.size
        except Exception:
            problems.append(f"mobile preview {key} is not a "
                            "decodable image")
            continue
        if size != (width, height):
            problems.append(f"mobile preview {key} is "
                            f"{size[0]}x{size[1]}")
    return problems


def build_proof(image_path, prompt, title, thumbnail_text="",
                preview_dir=None, anchor=None, focal_bbox=None):
    """Thumbnail proof producer: binds the produced image
    bytes to the Flow prompt, the title it complements and
    the thumbnail text typeset on it, and writes the real
    320x180 / 160x90 mobile previews into `preview_dir`
    (default: beside the image; the CLI writes them beside
    the proof). Refuses a prompt without "YouTube Thumbnail"
    (owner rule 2026-11-30), a shell title, a title over the
    55-char story-first cap or with a banned textbook frame,
    thumbnail text over 3 words or >=50% repeated from the
    title, or an image outside the contract above. With
    `anchor` (required by the CLI) the title must carry it and a
    specific number or contrast; with `focal_bbox` (required by
    the CLI) the focal subject must cover >= 40% of the frame —
    both are recorded in the proof and re-checked by
    validate_proof. Provenance/CTR stay unclaimed."""
    import json as _json
    image_path = Path(image_path)
    if not image_path.is_file():
        raise ValueError(f"thumbnail image not found: {image_path}")
    if not isinstance(prompt, str) \
            or "youtube thumbnail" not in prompt.casefold():
        raise ValueError(
            'prompt must contain "YouTube Thumbnail" '
            "(owner rule 2026-11-30)")
    if not isinstance(title, str) or not title.strip() \
            or len(title) > 100:
        raise ValueError("title is missing or over 100 chars")
    packaging = story_title_problems(title) \
        + thumbnail_text_problems(thumbnail_text, title)
    if anchor is not None:
        packaging += anchor_title_problems(title, anchor)
    if focal_bbox is not None:
        packaging += focal_bbox_problems(focal_bbox)
    if packaging:
        raise ValueError("; ".join(packaging))
    raw = image_path.read_bytes()
    errors = validate_thumbnail_bytes(image_path.name, raw)
    if errors:
        raise ValueError("; ".join(errors))
    previews = write_mobile_previews(
        raw, preview_dir if preview_dir is not None
        else image_path.parent, image_path.stem)
    from PIL import Image
    import io
    with Image.open(io.BytesIO(raw)) as image:
        fmt, width, height = image.format, image.width, image.height
    extra = {}
    if anchor is not None:
        extra["anchor"] = anchor.strip()
    if focal_bbox is not None:
        box = parse_focal_bbox(focal_bbox)
        extra["focal_bbox"] = list(box)
        extra["focal_area"] = round((box[2] - box[0])
                                    * (box[3] - box[1]), 4)
    return {
        **extra,
        "schema": PROOF_SCHEMA,
        "producer": "thumbnail_contract.py proof",
        "image_file": image_path.name,
        "image_sha256": hashlib.sha256(raw).hexdigest(),
        "format": fmt, "width": width, "height": height,
        "bytes": len(raw),
        "prompt": prompt.strip(),
        "title": title.strip(),
        "thumbnail_text": thumbnail_text.strip(),
        "mobile_previews": previews,
    }


def validate_proof(doc, image_raw=None, preview_dir=None):
    """Problems list for a thumbnail proof (empty = valid).
    When image_raw is given, the proof must bind those bytes
    and they must pass the image contract. The packaging
    rules (title cap/frames, thumbnail-text words/overlap)
    and the recorded mobile previews are re-checked; with
    `preview_dir` the preview files themselves are verified."""
    if not isinstance(doc, dict) or doc.get("schema") != PROOF_SCHEMA:
        return ["not a " + PROOF_SCHEMA + " record"]
    problems = []
    if "youtube thumbnail" not in str(
            doc.get("prompt") or "").casefold():
        problems.append('prompt lacks "YouTube Thumbnail"')
    if not str(doc.get("title") or "").strip():
        problems.append("no title bound")
    problems.extend(story_title_problems(doc.get("title")))
    problems.extend(thumbnail_text_problems(
        doc.get("thumbnail_text"), doc.get("title")))
    if "anchor" in doc:
        problems.extend(anchor_title_problems(
            doc.get("title"), str(doc.get("anchor") or "")))
    if "focal_bbox" in doc:
        problems.extend(focal_bbox_problems(doc.get("focal_bbox")))
    problems.extend(mobile_preview_problems(
        doc.get("mobile_previews"), preview_dir))
    width, height = doc.get("width"), doc.get("height")
    if not isinstance(width, int) or not isinstance(height, int) \
            or width < MIN_WIDTH or height < MIN_HEIGHT \
            or abs(width * 9 - height * 16) > height * 16 * 0.01:
        problems.append(
            f"recorded dimensions {width}x{height} outside "
            f"the 16:9 >=1280x720 contract")
    if image_raw is not None:
        if hashlib.sha256(image_raw).hexdigest() \
                != doc.get("image_sha256"):
            problems.append(
                "proof does not bind the thumbnail image bytes")
        problems.extend(validate_thumbnail_bytes(
            str(doc.get("image_file") or "thumbnail"), image_raw))
    return problems


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "proof":
        import argparse
        import json
        ap = argparse.ArgumentParser(
            description="produce a thumbnail proof record")
        ap.add_argument("proof")
        ap.add_argument("--image", required=True)
        ap.add_argument("--prompt", required=True)
        ap.add_argument("--title", required=True)
        ap.add_argument("--thumbnail-text", required=True,
                        help='the words typeset on the image '
                             '(<=3; "" when none)')
        ap.add_argument("--anchor", required=True,
                        help="the recognizable disaster/entity "
                             "the title must contain (RULES K24)")
        ap.add_argument("--focal-bbox", required=True,
                        help="focal subject box x0,y0,x1,y1 "
                             "normalized 0..1; area >= 0.40")
        ap.add_argument("--out", required=True)
        a = ap.parse_args(argv)
        try:
            proof = build_proof(a.image, a.prompt, a.title,
                                a.thumbnail_text,
                                preview_dir=Path(a.out).parent,
                                anchor=a.anchor,
                                focal_bbox=a.focal_bbox)
        except ValueError as exc:
            print(f"thumbnail proof refused: {exc}",
                  file=sys.stderr)
            return 2
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(proof, indent=1) + "\n",
                       encoding="utf-8")
        print(f"thumbnail proof -> {out} (mobile previews: "
              + ", ".join(v["file"] for v in
                          proof["mobile_previews"].values())
              + ")")
        return 0
    if len(argv) != 1:
        print("usage: thumbnail_contract.py THUMBNAILS_DIR | "
              "proof --image IMG --prompt P --title T "
              "--thumbnail-text W --anchor A "
              "--focal-bbox x0,y0,x1,y1 --out F",
              file=sys.stderr)
        return 2
    errors = validate_thumbnails(argv[0])
    if errors:
        print("THUMBNAIL CONTRACT: FAIL")
        for error in errors:
            print("  - " + error)
        return 1
    print("THUMBNAIL CONTRACT: PASS (1 image, JPG/PNG, "
          "16:9 within 1%, >=1280x720, <=2,000,000 bytes each; "
          "no-artificial-enlargement is not pixel-provable and "
          "remains an attestation)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
