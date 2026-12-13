#!/usr/bin/env python3
"""beats_from_alignment.py — narration word timestamps -> shot-local beats.

Scene-as-event shots time every event (icon draw, diagram node, compare
bar, camera key) on a narration beat. The beat source is the episode's
ASR word list (build/voice/asr-words-main.json: [{word, start, end}] in
master seconds) — the same alignment the packet's narration-alignment.json
binds. This tool cuts the words of one shot window and emits them in the
shot-local {text, at} shape the format already uses for
props.statement.words, so a shotlist can say {"word": i} for "on the i-th
spoken word of this shot".

Usage:
  beats_from_alignment.py WORDS.json --start S --end E          # window
  beats_from_alignment.py WORDS.json --phrase "shifted the emphasis" [--pad 0.3]
Prints {"start", "end", "words": [{text, at}], "index": {word: [i...]}}.
"""
import argparse
import json
import re
import sys


def norm(w):
    return re.sub(r"[^a-z0-9%$.]", "", w.lower()).strip(".")


def window(words, start, end):
    out = [w for w in words if w["start"] >= start - 1e-6 and w["start"] < end - 1e-6]
    return [{"text": w["word"], "at": round(w["start"] - start, 3)} for w in out]


def find_phrase(words, phrase):
    toks = [norm(t) for t in phrase.split()]
    seq = [norm(w["word"]) for w in words]
    for i in range(len(seq) - len(toks) + 1):
        if seq[i:i + len(toks)] == toks:
            return i, i + len(toks) - 1
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("words")
    ap.add_argument("--start", type=float)
    ap.add_argument("--end", type=float)
    ap.add_argument("--phrase")
    ap.add_argument("--pad", type=float, default=0.3)
    a = ap.parse_args(argv)
    words = json.load(open(a.words))
    if a.phrase:
        hit = find_phrase(words, a.phrase)
        if not hit:
            print(f"phrase not found: {a.phrase!r}", file=sys.stderr)
            return 2
        i, j = hit
        start = max(0.0, words[i]["start"] - a.pad)
        end = words[j]["end"] + a.pad
    else:
        if a.start is None or a.end is None or not a.end > a.start:
            print("need --start < --end or --phrase", file=sys.stderr)
            return 2
        start, end = a.start, a.end
    ws = window(words, start, end)
    index = {}
    for k, w in enumerate(ws):
        index.setdefault(norm(w["text"]), []).append(k)
    print(json.dumps({"start": round(start, 3), "end": round(end, 3), "words": ws, "index": index}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
