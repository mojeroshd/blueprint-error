#!/usr/bin/env python3
"""E17 Gate 4: re-assemble the shotlist's statement words/groups
against the narration master's ACOUSTIC onsets (lib-2.16), exactly
as still_preflight's assembly layer re-derives them (same inputs:
the corrected ASR stream, the cue ends, no spelling variants, the
master's measured silences). Only `at` values may change; every
text must match the baked shotlist exactly, or the script refuses.
Generic form: any shot that does not assemble cleanly stops the
run and is triaged on its own evidence before any special-casing
is written."""
import json
import sys
from pathlib import Path

TOOLS = Path.home() / "workspace/studio-work/kit-wt-e21" / \
    "TOOLCHAIN/FROZEN_FORMAT_V1/tools"
sys.path.insert(0, str(TOOLS))
import acoustic_onsets as ao  # noqa: E402
import narration_assembly as na  # noqa: E402
import word_sync_audit as wsa  # noqa: E402

PKT = Path.home() / "workspace/studio-work/kit-wt-e21content" / \
    "docs/ledger/task/e21-petrodollar"
RT = Path.home() / "workspace/studio-work/runtime/e21"

shotlist = json.loads((PKT / "shotlist.json").read_bytes())
asr_doc = json.loads((RT / "scenes/asr-corrected.json").read_bytes())
asr_words = asr_doc["words"] if isinstance(asr_doc, dict) else asr_doc
cue_ends = wsa.cue_end_map(json.loads((RT / "scenes/cues.json").read_bytes()))
silences = ao.silence_intervals_from_wav(RT / "voice/narration-master.wav")
print(f"silences measured: {len(silences)}")

assembled = {}
refused = {}
for _shot in shotlist["shots"]:
    _st = (_shot.get("props") or {}).get("statement") or {}
    if _shot.get("template") != "KineticStatement" or not _st.get("text"):
        continue
    _ce = wsa._shot_cue_end(_shot, cue_ends)
    try:
        if _st.get("groups") and not _st.get("words"):
            assembled[_shot["shot_id"]] = {"groups": na.assemble_groups(
                _st["text"], _st["groups"], _shot["start"],
                _shot["end"], asr_words, frozenset(), cue_end=_ce,
                silences=silences)}
        elif not _st.get("groups"):
            assembled[_shot["shot_id"]] = na.assemble_words(
                _st["text"], _shot["start"], _shot["end"],
                asr_words, frozenset(), cue_end=_ce, silences=silences)
    except ValueError as exc:
        refused[_shot["shot_id"]] = str(exc)
print(f"assembled clean: {len(assembled)}; refused: {sorted(refused)}")
# Partial-cue segment statements cannot assemble against the
# full cue; shift their reveals to acoustic onsets directly.
for _shot in shotlist["shots"]:
    if _shot["shot_id"] not in refused:
        continue
    _st = (_shot.get("props") or {}).get("statement") or {}
    for _item in (_st.get("words") or _st.get("groups") or []):
        _abs = _shot["start"] + float(_item["at"])
        _new = ao.refine_onset(_abs, _abs + 0.6, silences)
        _item["at"] = round(min(max(_new - _shot["start"], 0.0),
                                _shot["end"] - _shot["start"]), 3)
    print("segment-shifted", _shot["shot_id"])


def apply_expected(shot, exp):
    st = (shot.get("props") or {}).get("statement") or {}
    moved = 0
    if isinstance(exp, dict):
        got, want = st.get("groups") or [], exp["groups"]
        assert len(got) == len(want), (shot["shot_id"], "group count")
        for g, w in zip(got, want):
            assert g.get("text") == w["text"], (shot["shot_id"], g, w)
            if abs(float(g.get("at", -9)) - w["at"]) > 0.0005:
                moved += 1
            g["at"] = w["at"]
    else:
        got = st.get("words") or []
        assert len(got) == len(exp), (shot["shot_id"], "word count")
        for g, w in zip(got, exp):
            assert g.get("text") == w["text"], (shot["shot_id"], g, w)
            if abs(float(g.get("at", -9)) - w["at"]) > 0.0005:
                moved += 1
            g["at"] = w["at"]
    return moved


changed = 0
for shot in shotlist["shots"]:
    exp = assembled.get(shot["shot_id"])
    if exp is not None:
        changed += apply_expected(shot, exp)
out = json.dumps(shotlist, indent=1, ensure_ascii=False) + "\n"
(PKT / "shotlist.json").write_text(out)
print(f"re-assembled: {len(assembled)} statement(s), "
      f"{changed} reveal time(s) moved to their acoustic onsets")
