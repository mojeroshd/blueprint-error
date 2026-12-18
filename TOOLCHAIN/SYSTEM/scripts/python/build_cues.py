#!/usr/bin/env python3
"""build_cues — the toolchain cue builder (programme item (n),
2026-12-05): locked narration sentences -> final-master ASR spans.

Promoted from the per-episode make_cues.py copies (E12/E13/E14,
near-identical; ~90 changed lines across three episodes, every
one a path or an episode constant). The episode's differences
live in the packet as DATA — build/build-spec.json carries
{id_prefix, total_end, expect_words, expect_sentences} — never
as a forked copy of this file. The sealed episode copies stay
in their packets as the reproduction record.

Sentence list: derived mechanically from the packet's locked
narration.md. The eight story sections under their `## `
headings are the spoken body — the title/status block is not
spoken. The voice stage's extraction counts (spoken words,
sentences) are asserted against the build spec.

Timings: difflib token alignment against the voice stage's
final-master asr-words.json. That stream's SHA-256 is asserted
equal to the sealed narration alignment's asr_sha256 BEFORE
any timing is derived (v2.12 item 9 — the E11/E12 defect was a
preflight/cue stream silently differing from the stream the
voice stage sealed). Windows tile [0, total_end]. Cue schema
matches the episodes' cues.json spans.

Run: python3 -B build_cues.py --packet <packet dir>
     --scenes <runtime scenes dir> --voice <runtime voice dir>
     [--build-spec <packet>/build/build-spec.json]
"""
import argparse
import difflib
import hashlib
import json
import re
from pathlib import Path

SECTION_ORDER = ["Exhibit", "Question", "Rules", "Machine",
                 "Warning", "Break", "Ledger", "Echo"]


def load_build_spec(packet, explicit):
    path = Path(explicit) if explicit else packet / "build" / "build-spec.json"
    if not path.exists():
        raise SystemExit(
            f"build spec not found: {path} — the packet must carry "
            "its episode constants as data (build/build-spec.json)")
    return json.loads(path.read_text())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--packet", required=True, type=Path)
    ap.add_argument("--scenes", required=True, type=Path,
                    help="runtime scenes dir (cues.json + captions.srt out)")
    ap.add_argument("--voice", required=True, type=Path,
                    help="runtime voice dir (asr-words.json in)")
    ap.add_argument("--build-spec", type=Path, default=None)
    a = ap.parse_args(argv)
    packet, scenes, voice = a.packet, a.scenes, a.voice
    spec = load_build_spec(packet, a.build_spec)
    prefix = spec["id_prefix"]
    total_end = float(spec["total_end"])
    expect_words = int(spec["expect_words"])
    expect_sentences = int(spec["expect_sentences"])

    # --- item-9 cross-check FIRST: the cue stream must be the sealed one
    alignment = json.loads((packet / "narration-alignment.json").read_text())
    asr_bytes = (voice / "asr-words.json").read_bytes()
    asr_sha = hashlib.sha256(asr_bytes).hexdigest()
    assert asr_sha == alignment["asr_sha256"], (
        f"ITEM-9 CROSS-CHECK FAILED: cue ASR stream sha {asr_sha} != "
        f"sealed alignment asr_sha256 {alignment['asr_sha256']}")
    nar_sha = hashlib.sha256((packet / "narration.md").read_bytes()).hexdigest()
    assert nar_sha == alignment["narration_sha256"], (
        f"narration.md sha {nar_sha} != sealed alignment narration_sha256 "
        f"{alignment['narration_sha256']}")
    print(f"item-9 cross-check PASS: asr stream sha256 {asr_sha} == sealed "
          f"alignment asr_sha256; narration sha {nar_sha[:12]}… == text lock")

    # --- locked body: story sections, in order (episode data) -----------
    section_order = spec.get("sections") or SECTION_ORDER
    raw = (packet / "narration.md").read_text()
    sections = {}
    current = None
    for line in raw.splitlines():
        if line.startswith("## ") or line.startswith("### "):
            name = line.lstrip("#").strip()
            current = name if name in section_order else None
            if current:
                sections[current] = []
            continue
        if current is not None and not line.startswith("[SEAM"):
            sections[current].append(line)
    assert list(sections) == section_order, list(sections)
    section_text = {}
    for name in section_order:
        text = re.sub(r"\s+", " ", " ".join(sections[name])).strip()
        section_text[name] = text
    total_words = sum(len(t.split()) for t in section_text.values())
    print("section words:", {n: len(t.split()) for n, t in section_text.items()})
    assert total_words == expect_words, (total_words, expect_words)
    print("section word counts OK; total", total_words)

    # --- sentence split: terminal [.!?] except pure-initials tokens -----
    initials = re.compile(r"^([A-Z]\.)+$")

    def split_sentences(text):
        out, cur = [], []
        for tok in text.split():
            cur.append(tok)
            if tok[-1] in ".!?" and not initials.match(tok):
                out.append(" ".join(cur))
                cur = []
        assert not cur, cur  # every section must end on a sentence boundary
        return out

    sentences = []  # (id, para, beat, locked_text)
    n = 0
    for name in section_order:
        ss = split_sentences(section_text[name])
        print(name, "sentences:", len(ss))
        for s in ss:
            n += 1
            sentences.append((f"{prefix}_{n:03d}", name, name, s))
    print("locked sentences recovered:", len(sentences))
    assert len(sentences) == expect_sentences, len(sentences)

    # --- timing alignment (the episodes' make_cues.py logic, unchanged) --
    def norm(w):
        return re.sub(r"[^a-z0-9]", "", w.lower())

    words = json.loads(asr_bytes)
    if isinstance(words, dict):
        words = words["words"]

    locked_tokens = []
    for si, (_, _, _, t) in enumerate(sentences):
        for tok in t.split():
            nn = norm(tok)
            if nn:
                locked_tokens.append((si, nn))
    asr_tokens = [norm(w["word"]) for w in words]
    print("locked tokens:", len(locked_tokens), "| asr tokens:", len(asr_tokens))

    sm = difflib.SequenceMatcher(a=[t for _, t in locked_tokens], b=asr_tokens,
                                 autojunk=False)
    asr_pos = [None] * len(locked_tokens)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                asr_pos[i1 + k] = j1 + k
    matched = sum(1 for x in asr_pos if x is not None)
    print(f"matched {matched}/{len(locked_tokens)} = {matched / len(locked_tokens):.1%}")

    ranges = []
    for si in range(len(sentences)):
        idx = [asr_pos[k] for k, (s2, _) in enumerate(locked_tokens)
               if s2 == si and asr_pos[k] is not None]
        ranges.append([min(idx), max(idx)] if idx else None)
    for si in range(len(ranges)):
        if ranges[si] is None:
            ranges[si] = [ranges[si - 1][1] if si else 0,
                          ranges[si - 1][1] if si else 0]
    starts = [0] * len(ranges)
    for si in range(1, len(ranges)):
        # Boundary = this sentence's first MATCHED atom (E12 rule: an
        # unmatched atom between sentences is the previous sentence's
        # spoken tail and stays in its span).
        starts[si] = ranges[si][0]
    for si in range(len(ranges)):
        lo = starts[si]
        hi = (starts[si + 1] - 1) if si + 1 < len(ranges) else len(words) - 1
        ranges[si] = [lo, max(lo, hi)]

    spans = []
    for (sid, para, beat, t), (a_lo, a_hi) in zip(sentences, ranges):
        spans.append({"id": sid, "para": para, "beat": beat, "text": t,
                      "span_start": round(words[a_lo]["start"], 3),
                      "span_end": round(words[a_hi]["end"], 3)})
    for p, q in zip(spans, spans[1:]):
        assert q["span_start"] >= p["span_start"] - 0.01, (p["id"], q["id"])
        p["span_end"] = q["span_start"]
    spans[0]["span_start"] = 0.0
    spans[-1]["span_end"] = total_end
    print("first:", spans[0]["id"], spans[0]["span_start"],
          "| last:", spans[-1]["id"], spans[-1]["span_end"])
    scenes.mkdir(parents=True, exist_ok=True)
    (scenes / "cues.json").write_text(json.dumps({"spans": spans}, indent=1))

    def ts(sec):
        h = int(sec // 3600); m = int((sec % 3600) // 60); s = sec % 60
        return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")

    srt = [f"{i}\n{ts(sp['span_start'])} --> {ts(sp['span_end'])}\n{sp['text']}\n"
           for i, sp in enumerate(spans, 1)]
    (scenes / "captions.srt").write_text("\n".join(srt))
    print("wrote cues.json + captions.srt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
