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


def build_proof(image_path, prompt, title):
    """Thumbnail proof producer: binds the produced image
    bytes to the Flow prompt and the title it complements.
    Refuses a prompt without "YouTube Thumbnail" (owner rule
    2026-11-30), a shell title, or an image outside the
    contract above. Provenance/CTR stay unclaimed."""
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
    raw = image_path.read_bytes()
    errors = validate_thumbnail_bytes(image_path.name, raw)
    if errors:
        raise ValueError("; ".join(errors))
    from PIL import Image
    import io
    with Image.open(io.BytesIO(raw)) as image:
        fmt, width, height = image.format, image.width, image.height
    return {
        "schema": PROOF_SCHEMA,
        "producer": "thumbnail_contract.py proof",
        "image_file": image_path.name,
        "image_sha256": hashlib.sha256(raw).hexdigest(),
        "format": fmt, "width": width, "height": height,
        "bytes": len(raw),
        "prompt": prompt.strip(),
        "title": title.strip(),
        "mobile_preview": "320x180",
    }


def validate_proof(doc, image_raw=None):
    """Problems list for a thumbnail proof (empty = valid).
    When image_raw is given, the proof must bind those bytes
    and they must pass the image contract."""
    if not isinstance(doc, dict) or doc.get("schema") != PROOF_SCHEMA:
        return ["not a " + PROOF_SCHEMA + " record"]
    problems = []
    if "youtube thumbnail" not in str(
            doc.get("prompt") or "").casefold():
        problems.append('prompt lacks "YouTube Thumbnail"')
    if not str(doc.get("title") or "").strip():
        problems.append("no title bound")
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
        ap.add_argument("--out", required=True)
        a = ap.parse_args(argv)
        try:
            proof = build_proof(a.image, a.prompt, a.title)
        except ValueError as exc:
            print(f"thumbnail proof refused: {exc}",
                  file=sys.stderr)
            return 2
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(proof, indent=1) + "\n",
                       encoding="utf-8")
        print(f"thumbnail proof -> {out}")
        return 0
    if len(argv) != 1:
        print("usage: thumbnail_contract.py THUMBNAILS_DIR | "
              "proof --image IMG --prompt P --title T --out F",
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
