#!/usr/bin/env python3
"""Text-locked highlighting — the Python twin of
src/templates/storytelling/text-lock.mjs (owner order 2027-01-01,
mirror of Time And Ledger E38 Render #3 fix a).

A highlight is locked to TEXT, never to pixels. The data names the exact
quoted substring and the derivation says where it is:

  excerpt_spans(lines, quote)  typeset QuoteCard source_excerpt: the
      character spans of the ONE exact occurrence of the quote in the
      excerpt lines (a line break reads as one space). Zero or several
      occurrences refuse.

  derive_band(words, quote, occurrence=None)  scanned DocPage: the union
      box of the OCR words whose texts spell the quote exactly, one box
      per printed line. No OCR word boxes, no match, or an ambiguous
      match refuse; there is no fallback to authored pixels.

The validator re-derives with these functions and refuses any record
that differs (validate_shotlist.check_text_locked_highlights). CLI:

  text_lock.py band --words OCR.json --quote "exact words" [--occurrence N]
      prints the props.band_derived record an episode build writes.
"""
import argparse
import json
import re
import sys
import unicodedata

METHOD = "ocr-text-lock"


class TextLockError(ValueError):
    """The text lock cannot be derived; the highlight is refused."""


def _collapse(s):
    return re.sub(r"\s+", " ", str(s)).strip()


def normalize_quote(quote):
    if not isinstance(quote, str):
        raise TextLockError("text lock: the quote must be a string")
    q = _collapse(unicodedata.normalize("NFC", quote))
    if not q:
        raise TextLockError("text lock: the quote is empty")
    return q


def excerpt_spans(lines, quote):
    """[{line, start, end}] for the one exact occurrence of quote."""
    if not isinstance(lines, list) or not lines \
            or not all(isinstance(t, str) for t in lines):
        raise TextLockError("text lock: excerpt lines must be a non-empty "
                            "list of strings")
    q = normalize_quote(quote)
    norm = [unicodedata.normalize("NFC", t) for t in lines]
    starts, joined = [], ""
    for i, t in enumerate(norm):
        if i:
            joined += " "
        starts.append(len(joined))
        joined += t
    hits, at = [], joined.find(q)
    while at != -1:
        hits.append(at)
        at = joined.find(q, at + 1)
    if not hits:
        raise TextLockError(
            f"text lock: the quoted substring {json.dumps(q)} does not "
            f"appear verbatim in the excerpt lines — highlight only words "
            f"the source prints")
    if len(hits) > 1:
        raise TextLockError(
            f"text lock: the quoted substring {json.dumps(q)} appears "
            f"{len(hits)} times in the excerpt — quote enough words to name "
            f"one passage")
    a, b = hits[0], hits[0] + len(q)
    spans = []
    for i, t in enumerate(norm):
        s0, s1 = starts[i], starts[i] + len(t)
        lo, hi = max(a, s0), min(b, s1)
        if hi > lo:
            spans.append({"line": i, "start": lo - s0, "end": hi - s0})
    return spans


def _finite(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) \
        and x == x and x not in (float("inf"), float("-inf"))


def _r6(x):
    # JS Math.round(v * 1e6) / 1e6 (half up), not Python's banker's round
    import math
    return math.floor(x * 1e6 + 0.5) / 1e6


def derive_band(words, quote, occurrence=None):
    """The props.band_derived record for a text-locked DocPage band."""
    if not isinstance(words, list) or not words:
        raise TextLockError(
            "text lock: no OCR word boxes — a highlight on a scan derives "
            "from OCR words matching the quote; without them it is refused")
    for i, w in enumerate(words):
        bb = w.get("bbox") if isinstance(w, dict) else None
        if not isinstance(w, dict) or not isinstance(w.get("text"), str) \
                or not isinstance(bb, list) or len(bb) != 4 \
                or not all(_finite(x) for x in bb) \
                or not (bb[2] > bb[0] and bb[3] > bb[1]):
            raise TextLockError(
                f"text lock: OCR word {i} is malformed (needs text + bbox "
                f"[x0, y0, x1, y1])")
    q = normalize_quote(quote).split(" ")
    toks = [_collapse(unicodedata.normalize("NFC", w["text"])) for w in words]
    hits = [i for i in range(len(toks) - len(q) + 1)
            if toks[i:i + len(q)] == q]
    if not hits:
        raise TextLockError(f"text lock: no run of OCR words spells "
                            f"{json.dumps(' '.join(q))} exactly")
    if occurrence is None:
        if len(hits) > 1:
            raise TextLockError(
                f"text lock: {json.dumps(' '.join(q))} matches {len(hits)} "
                f"OCR runs — name text_lock.occurrence")
        first = hits[0]
    else:
        if not isinstance(occurrence, int) or isinstance(occurrence, bool) \
                or not 0 <= occurrence < len(hits):
            raise TextLockError(f"text lock: occurrence {occurrence} out of "
                                f"range ({len(hits)} matches)")
        first = hits[occurrence]
    run = words[first:first + len(q)]
    groups = []
    for k, w in enumerate(run):
        prev = run[k - 1] if k else None
        if prev is None:
            new = True
        elif isinstance(w.get("line"), int) and isinstance(prev.get("line"), int):
            new = w["line"] != prev["line"]
        else:
            new = w["bbox"][0] < prev["bbox"][0]
        if new:
            groups.append([])
        groups[-1].append(w["bbox"])

    def union(bbs):
        return [min(b[0] for b in bbs), min(b[1] for b in bbs),
                max(b[2] for b in bbs), max(b[3] for b in bbs)]

    lines = [[_r6(x) for x in union(g)] for g in groups]
    return {"method": METHOD, "quote": " ".join(q),
            "words": [first, first + len(q) - 1],
            "rect": [_r6(x) for x in union(lines)], "lines": lines}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="text_lock")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("band", help="derive a DocPage band from OCR words")
    b.add_argument("--words", required=True,
                   help="JSON list of {text, bbox:[x0,y0,x1,y1], line?} "
                        "(image fractions)")
    b.add_argument("--quote", required=True)
    b.add_argument("--occurrence", type=int)
    a = ap.parse_args(argv)
    try:
        with open(a.words, encoding="utf-8") as f:
            words = json.load(f)
        if isinstance(words, dict):
            words = words.get("words")
        rec = derive_band(words, a.quote, a.occurrence)
    except (OSError, ValueError) as exc:
        print("REFUSED: " + str(exc))
        return 3
    print(json.dumps(rec, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
