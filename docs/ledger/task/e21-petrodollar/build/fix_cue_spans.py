#!/usr/bin/env python3
"""E20 cue-span repair, run after build_cues + build_corrected_asr,
before build_shotlist.

build_cues sets a sentence boundary at its first MATCHED raw ASR
atom. Two E20 sentences open with a digit-compressed atom
("About ninety-two million..." / "About forty-one million..."),
so their spans started 0.72 s / 0.80 s late, at "million" --
the shot cut landed mid-sentence and the NumberCard anchor word
"About" fell in the previous cue. The corrected stream carries
every locked token in order, so a cue's true start is its first
locked token's corrected start. Only spans that start later
than that token move -- including the sub-millisecond cases
where build_cues' 3-decimal rounding puts the boundary just
after the next sentence's first atom, which the assembly
layer then counts as speech the previous shot omits; the previous span's end follows, and
captions.srt is rewritten from the repaired spans.
"""
import json
import re
from pathlib import Path

SCENES = Path.home() / "workspace/studio-work/runtime/e21/scenes"
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())  # noqa: E731

cues = json.loads((SCENES / "cues.json").read_text())["spans"]
raw = json.loads((SCENES / "asr-corrected.json").read_text())
words = raw["words"] if isinstance(raw, dict) else raw
assert len(words) == sum(len([t for t in c["text"].split() if norm(t)])
                         for c in cues), "corrected stream != locked tokens"

idx, moved = 0, []
for i, cue in enumerate(cues):
    toks = [t for t in cue["text"].split() if norm(t)]
    first = words[idx]
    assert norm(first["word"]) == norm(toks[0]), (cue["id"], first, toks[0])
    if i and first["start"] < cue["span_start"]:
        moved.append((cue["id"], cue["span_start"], first["start"]))
        cue["span_start"] = first["start"]
        cues[i - 1]["span_end"] = cue["span_start"]
    idx += len(toks)

(SCENES / "cues.json").write_text(json.dumps({"spans": cues}, indent=1))


def ts(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    return f"{h:02d}:{m:02d}:{sec % 60:06.3f}".replace(".", ",")


srt = [f"{i}\n{ts(c['span_start'])} --> {ts(c['span_end'])}\n{c['text']}\n"
       for i, c in enumerate(cues, 1)]
(SCENES / "captions.srt").write_text("\n".join(srt))
print("cue spans repaired:", moved)
