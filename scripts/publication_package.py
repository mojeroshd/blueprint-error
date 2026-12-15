#!/usr/bin/env python3
"""Build publication-package.md from structured inputs.

The upload lane parses the package
(youtube_upload.parse_publication_package) and the gating
producer verdicts it, but nothing built it: the markdown was
hand-assembled per episode, so a missing tags line or a
second title died at upload time. This producer writes the
exact shape the parser consumes and round-trips its own
output through that parser before writing — a package the
upload lane would refuse is never produced.

One title by default (owner 2026-12-11); three titles only
for Test & Compare at >=3,000 expected impressions, which
the caller must state. Inputs: --spec JSON with
{titles: [..] or title, description, chapters: [{time,
title}], sources: [url], tags: [..], pinned_comment,
expected_impressions (only for 3 titles)}.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]
                       / "TOOLCHAIN" / "SYSTEM" / "scripts" / "python"))
import youtube_upload as Y  # noqa: E402


class PackageError(ValueError):
    pass


def build_package(spec):
    if not isinstance(spec, dict):
        raise PackageError("spec is not a JSON object")
    titles = spec.get("titles")
    if titles is None and spec.get("title"):
        titles = [spec["title"]]
    if not isinstance(titles, list) or not titles or not all(
            isinstance(t, str) and t.strip() for t in titles):
        raise PackageError("spec needs a title (or titles list)")
    titles = [t.strip() for t in titles]
    if len(titles) not in (1, 3):
        raise PackageError(
            f"{len(titles)} titles: one ships by default, "
            f"three only for Test & Compare (owner 2026-12-11)")
    if len(titles) == 3:
        expected = spec.get("expected_impressions")
        if not isinstance(expected, (int, float)) \
                or isinstance(expected, bool) or expected < 3000:
            raise PackageError(
                "three titles require expected_impressions "
                ">= 3000 (Test & Compare threshold, RULES K24)")
    description = spec.get("description")
    if not isinstance(description, str) or not description.strip():
        raise PackageError("description is missing")
    tags = spec.get("tags")
    if not isinstance(tags, list) or not tags or not all(
            isinstance(t, str) and t.strip() and "·" not in t
            for t in tags):
        raise PackageError("tags must be a non-empty list of strings")
    lines = ["# Episode — Publication Package", "",
             "## 1. Title options", ""]
    for i, title in enumerate(titles, 1):
        mark = "★ Recommended — " if i == 1 and len(titles) > 1 else ""
        lines.append(f'{i}. **{mark}"{title}"**')
    lines += ["", "---", "", "## 2. Thumbnail concepts", "",
              "One thumbnail (Google Flow, prompt contains "
              "\"YouTube Thumbnail\"); proof via "
              "thumbnail_contract.py proof.", "",
              "---", "", "## 3. Video description (ready to paste)",
              "", description.strip(), ""]
    chapters = spec.get("chapters") or []
    if chapters:
        lines += ["**Chapters**"]
        for chapter in chapters:
            if not isinstance(chapter, dict) \
                    or not chapter.get("time") \
                    or not chapter.get("title"):
                raise PackageError(
                    f"chapter lacks time/title: {chapter!r}")
            lines.append(f"{chapter['time']} {chapter['title']}")
        lines.append("")
    sources = spec.get("sources") or []
    if sources:
        lines += ["**Sources**"]
        for source in sources:
            if not isinstance(source, str) \
                    or not source.startswith("https://"):
                raise PackageError(f"source is not an https URL: {source!r}")
            lines.append(f"- {source}")
        lines.append("")
    lines.append("**Suggested tags:** " + " · ".join(tags))
    pinned = spec.get("pinned_comment")
    if pinned:
        if not isinstance(pinned, str) or not pinned.strip():
            raise PackageError("pinned_comment is a shell")
        lines += ["", f"**Suggested pinned comment:** {pinned.strip()}"]
    lines += ["", "---", "", "## 4. Package notes", "",
              "Built by scripts/publication_package.py; "
              "round-tripped through "
              "youtube_upload.parse_publication_package.", ""]
    text = "\n".join(lines)
    # Round-trip through the real consumer: a package the
    # upload lane refuses is never written.
    try:
        meta = Y.parse_publication_package(text)
    except Y.UploadError as exc:
        raise PackageError(f"built package does not parse: {exc}")
    if meta["title"] != titles[0]:
        raise PackageError(
            f"round-trip title {meta['title']!r} != {titles[0]!r}")
    return text


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--spec", required=True, help="spec JSON file")
    ap.add_argument("--out", required=True,
                    help="publication-package.md to write")
    a = ap.parse_args(argv)
    try:
        spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
        text = build_package(spec)
    except (PackageError, ValueError, OSError) as exc:
        print(f"publication package refused: {exc}", file=sys.stderr)
        return 2
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"publication package -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
