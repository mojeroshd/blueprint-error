#!/usr/bin/env python3
"""lib-2.16 — acoustic-onset binding tests.

The defect (owner-found on E14): Whisper stamps a word
that follows a pause at the pause's start, so kinetic text
revealed on the stamp appeared up to ~0.95 s before the
word was spoken and waited on screen. The old audit could
not see it — it judged the shotlist against the same
stamps. These tests pin the fix at every layer:

  * silence measurement on a synthetic WAV (and refusal of
    an unsupported sample width);
  * refine_onset's rule, incl. the two guards (a pause
    INSIDE a word's span does not move its onset; a pause
    running far past the span does not either);
  * the E14 fixture: a real excerpt of E14's narration
    master (69.0–73.5 s) — "Start" (stamped 70.50, span to
    71.60) refines to the measured 71.44, and the genuinely
    spoken word before the pause keeps its stamp;
  * the audit: the same shotlist is CLEAN against the
    stamps alone (the old circular pass) and FAILS with
    the master's silences supplied, in words mode and in
    groups mode;
  * the assembly: with silences it emits the acoustic
    onset, and the corrected schedule audits clean.
"""
import array
import json
import math
import sys
import tempfile
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import acoustic_onsets as ao  # noqa: E402
import narration_assembly as na  # noqa: E402
import word_sync_audit as wsa  # noqa: E402

fails = []


def expect(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name +
          (f" — {detail}" if detail and not cond else ""))
    if not cond:
        fails.append(name)


def write_wav(path, segments, rate=16000):
    """segments: [(seconds, amplitude)] — amplitude 0 is
    silence, otherwise a 220 Hz tone at that fraction of
    full scale."""
    samples = array.array("h")
    for dur, amp in segments:
        n = int(dur * rate)
        for i in range(n):
            v = int(32767 * amp * math.sin(
                2 * math.pi * 220 * i / rate)) if amp else 0
            samples.append(v)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(samples.tobytes())


with tempfile.TemporaryDirectory() as td:
    p = Path(td) / "synth.wav"
    write_wav(p, [(0.5, 0.5), (1.0, 0.0), (0.5, 0.5),
                  (0.05, 0.0), (0.5, 0.5)])
    iv = ao.silence_intervals_from_wav(str(p))
    expect("synthetic WAV: the 1.0 s pause is measured",
           len(iv) == 1 and abs(iv[0][0] - 0.5) <= 0.02
           and abs(iv[0][1] - 1.5) <= 0.02, f"got {iv}")
    expect("synthetic WAV: the 0.05 s gap is below the "
           "minimum silence and not an interval",
           all(b - a >= 0.08 for a, b in iv), f"got {iv}")

    p3 = Path(td) / "w24.wav"
    with wave.open(str(p3), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(3)
        w.setframerate(16000)
        w.writeframes(b"\x00\x00\x00" * 1600)
    try:
        ao.silence_intervals_from_wav(str(p3))
        expect("24-bit WAV refused (fail closed)", False)
    except ValueError:
        expect("24-bit WAV refused (fail closed)", True)

# --- refine_onset's rule ---------------------------------
SIL = [(1.50, 2.44)]
expect("stamp at the pause head refines to its end",
       ao.refine_onset(1.50, 2.60, SIL) == 2.44)
expect("stamp 0.04 s before the pause head still refines "
       "(the E14 'Start' shape)",
       ao.refine_onset(1.46, 2.60, SIL) == 2.44)
expect("a pause starting inside the span does not move a "
       "genuine onset",
       ao.refine_onset(1.36, 2.08, SIL) == 1.36)
expect("a pause running far past the span does not move "
       "the onset",
       ao.refine_onset(1.46, 1.60, SIL) == 1.46)
expect("no silences -> stamp stands",
       ao.refine_onset(1.46, 2.60, []) == 1.46
       and ao.refine_onset(1.46, 2.60, None) == 1.46)
expect("no onset -> no onset",
       ao.refine_onset(None, 2.60, SIL) is None)

# --- the E14 fixture (real master excerpt) ---------------
fx = HERE / "acoustic_fixtures" / "e14-start-excerpt.wav"
iv = ao.silence_intervals_from_wav(str(fx))
near = [x for x in iv if abs(x[0] - 1.55) <= 0.03]
expect("E14 excerpt: the pause before 'Start' is measured "
       "at 1.55-2.44 s (master 70.55-71.44)",
       len(near) == 1 and abs(near[0][1] - 2.44) <= 0.03,
       f"got {iv}")
expect("E14 excerpt: 'Start' (stamp 1.50, span to 2.60) "
       "refines to 2.44",
       abs(ao.refine_onset(1.50, 2.60, iv) - 2.44) <= 0.03)
expect("E14 excerpt: the spoken word before the pause "
       "keeps its stamp (1.36)",
       ao.refine_onset(1.36, 2.08, iv) == 1.36)

# --- audit + assembly, words mode and groups mode --------
ASR = [{"word": "Start", "start": 100.0, "end": 100.9},
       {"word": "with", "start": 100.95, "end": 101.2},
       {"word": "the", "start": 101.25, "end": 101.45},
       {"word": "rules", "start": 101.5, "end": 101.9}]
PAUSE = [(100.0, 100.9)]


def words_shotlist():
    return {"shots": [{
        "shot_id": "T-01", "template": "KineticStatement",
        "start": 100.0, "end": 102.5,
        "props": {"statement": {
            "text": "Start with the rules",
            "words": [{"text": "Start", "at": 0.0},
                      {"text": "with", "at": 0.95},
                      {"text": "the", "at": 1.25},
                      {"text": "rules", "at": 1.5}]}}}]}


v, s = wsa.audit(words_shotlist(), ASR, 0.05, 0.20)
expect("words mode: the stamped schedule passes against "
       "the stamps alone (the old circular pass)",
       v == [] and s["words_checked"] == 4, f"got {v}")
v, s = wsa.audit(words_shotlist(), ASR, 0.05, 0.20,
                 silences=PAUSE)
expect("words mode: with the master's silences the same "
       "schedule FAILS on 'Start' alone",
       len(v) == 1 and "'Start'" in v[0]
       and "acoustic onset" in v[0], f"got {v}")
expect("words mode: acoustic_checked counts the judged "
       "reveals", s["acoustic_checked"] == 4,
       f"got {s['acoustic_checked']}")

out = na.assemble_words("Start with the rules", 100.0, 102.5,
                        ASR, silences=PAUSE)
expect("assembly with silences emits the acoustic onset "
       "for the post-pause word",
       abs(out[0]["at"] - 0.9) <= 0.011
       and abs(out[1]["at"] - 0.95) <= 0.011, f"got {out}")
fixed = words_shotlist()
for w_, a_ in zip(fixed["shots"][0]["props"]["statement"]
                  ["words"], out):
    w_["at"] = a_["at"]
v, s = wsa.audit(fixed, ASR, 0.05, 0.20, silences=PAUSE)
expect("the corrected schedule audits clean with silences",
       v == [], f"got {v}")


def groups_shotlist(at=0.0):
    return {"shots": [{
        "shot_id": "T-02", "template": "KineticStatement",
        "start": 100.0, "end": 102.5,
        "props": {"statement": {
            "text": "Start with the rules",
            "groups": [{"text": "Start with the rules",
                        "at": at}]}}}]}


v, s = wsa.audit(groups_shotlist(), ASR, 0.05, 0.20,
                 silences=PAUSE)
expect("groups mode: a group revealed at the stamp FAILS "
       "against the acoustic onset",
       len(v) == 1 and "acoustic onset" in v[0], f"got {v}")
gout = na.assemble_groups(
    "Start with the rules",
    [{"text": "Start with the rules", "at": 0.0}],
    100.0, 102.5, ASR, silences=PAUSE)
expect("groups assembly emits the acoustic onset",
       abs(gout[0]["at"] - 0.9) <= 0.011, f"got {gout}")
v, s = wsa.audit(groups_shotlist(at=gout[0]["at"]), ASR,
                 0.05, 0.20, silences=PAUSE)
expect("the corrected group audits clean", v == [],
       f"got {v}")

# --- the master locator (E15 real-packet fix, 2026-12-06):
# the sealed alignment's narration_sha256 is the locked
# TEXT's hash, so no WAV can match it; the master WAV's
# sealed identity is the TTS journal's ACCEPTED take's OK
# hash. These cases pin accepted_master_sha256 both ways.
import json as _json

_H1 = "a" * 64
_H2 = "b" * 64


def _journal(rows):
    return ("\n".join(_json.dumps(r) for r in rows)
            + "\n").encode()


expect("locator: the accepted take's OK hash is the "
       "master",
       ao.accepted_master_sha256(_journal([
           {"take": "main", "status": "OK", "sha256": _H2},
           {"take": "r2", "status": "OK", "sha256": _H1},
           {"take": "main", "status":
            "DEFECTIVE-DISCARDED"},
           {"take": "r2", "status": "ACCEPTED"}])) == _H1)
expect("locator: no ACCEPTED entry names no master",
       ao.accepted_master_sha256(_journal([
           {"take": "r2", "status": "OK",
            "sha256": _H1}])) is None)
expect("locator: an accepted take with no OK hash names "
       "no master",
       ao.accepted_master_sha256(_journal([
           {"take": "r2", "status": "ACCEPTED"}])) is None)
expect("locator: a re-acceptance supersedes the earlier "
       "master (append-only journal, latest ACCEPTED wins)",
       ao.accepted_master_sha256(_journal([
           {"take": "r1", "status": "OK", "sha256": _H1},
           {"take": "r2", "status": "OK", "sha256": _H2},
           {"take": "r1", "status": "ACCEPTED"},
           {"take": "r2", "status": "ACCEPTED"}])) == _H2)
expect("locator: a malformed journal line names no master",
       ao.accepted_master_sha256(
           b'{"take": "r2", "status": "ACCEPTED"}\n'
           b'not json\n') is None)
expect("locator: an empty journal names no master",
       ao.accepted_master_sha256(b"") is None)
expect("locator: two-part ACCEPTED master_sha256 is the "
       "joined master, not a part hash",
       ao.accepted_master_sha256(_journal([
           {"part": 1, "take": "main", "status": "OK",
            "sha256": _H1},
           {"part": 2, "take": "main", "status": "OK",
            "sha256": _H2},
           {"part": 2, "take": "main", "status": "ACCEPTED",
            "master_sha256": "c" * 64}])) == "c" * 64)
# --- headline + element reveals are acoustic-checked ---
# E21 visual round: the headline branch skipped acoustic
# judging and element_binding_problems never received the
# silences, so stamp-in-pause headline/diagram reveals
# passed unmeasured.
def headline_shotlist(at=0.0):
    return {"shots": [{
        "shot_id": "E21_01", "template": "KineticStatement",
        "start": 100.0, "end": 102.5, "duration_s": 2.5,
        "props": {"statement": {
            "text": "START WITH RULES", "headline": True,
            "groups": [{"text": "START WITH RULES",
                        "at": at}]}}}]}


v, s = wsa.audit(headline_shotlist(), ASR, 0.05, 0.20,
                 silences=PAUSE)
expect("headline group at the stamp FAILS against the "
       "acoustic onset",
       any("headline group" in x and "acoustic onset" in x
           for x in v), f"got {v}")
expect("headline reveal counted acoustic_checked",
       s["acoustic_checked"] >= 1
       and s["headline_reveals"] == 1, f"got {s}")
v, s = wsa.audit(headline_shotlist(at=0.9), ASR, 0.05,
                 0.20, silences=PAUSE)
expect("headline group at the acoustic onset passes, "
       "measured (checked, not skipped)",
       v == [] and s["headline_reveals"] == 1
       and s["acoustic_checked"] >= 1, f"got {v} {s}")
v, s = wsa.audit(headline_shotlist(at=0.5), ASR, 0.05,
                 0.20, silences=PAUSE)
expect("headline group between stamp and acoustic onset "
       "FAILS (checked, 0.40s early)",
       s["headline_reveals"] == 1
       and any("acoustic onset" in x for x in v),
       f"got {v} {s}")
# CR PR #8 review 6431424242: the authored reveal was
# judged only on the early side, so a group revealing
# past the late tolerance still counted acoustic_checked.
# Both sides bind to the measured onset; without measured
# silences the stamp bounds both sides and nothing counts
# as acoustically checked.
v, s = wsa.audit(headline_shotlist(at=1.15), ASR, 0.05,
                 0.20, silences=PAUSE)
expect("headline group past late tolerance FAILS against "
       "the acoustic onset",
       s["headline_reveals"] == 1
       and any("headline group" in x and "AFTER" in x
               for x in v), f"got {v} {s}")
v, s = wsa.audit(headline_shotlist(at=0.25), ASR, 0.05,
                 0.20)
expect("headline group late against the stamp FAILS "
       "unmeasured, never acoustic_checked",
       s["acoustic_checked"] == 0
       and any("headline group" in x and "AFTER" in x
               for x in v), f"got {v} {s}")

_el_sl = {"shots": [{
    "shot_id": "E21_01", "template": "KineticStatement",
    "start": 100.0, "end": 104.0, "duration_s": 4.0,
    "narration": {"cue_id": "C1"},
    "props": {"diagram": {
        "layout": "chain",
        "nodes": [{"text": "START"},
                  {"text": "RULES"}],
        "steps": [0.0, 1.5],
        "step_anchors": [
            {"cue": "C1", "word": "start",
             "onset_s": 0.0},
            {"cue": "C1", "word": "rules",
             "onset_s": 1.5}]}}}]}
_el_al = {"tokens": [
    {"token": "start", "words": ["Start"], "onset": 100.0,
     "end": 100.9},
    {"token": "rules", "words": ["rules"], "onset": 101.5,
     "end": 101.9}]}
v, s = wsa.audit(_el_sl, ASR, 0.05, 0.20,
                 cue_ends={"C1": 104.0},
                 alignment=_el_al, silences=PAUSE)
expect("diagram step at the stamp FAILS against the "
       "acoustic onset",
       any("diagram node 0" in x
           and "acoustic onset" in x for x in v),
       f"got {v}")
expect("element reveals counted acoustic_checked",
       s["element_reveals"] == 2
       and s["acoustic_checked"] == 2, f"got {s}")
_el_fixed = json.loads(json.dumps(_el_sl))
_el_fixed["shots"][0]["props"]["diagram"]["steps"][0] = 0.9
v, s = wsa.audit(_el_fixed, ASR, 0.05, 0.20,
                 cue_ends={"C1": 104.0},
                 alignment=_el_al, silences=PAUSE)
expect("diagram step at the acoustic onset passes",
       v == [], f"got {v}")

# still_preflight fail-closed: silences measured +
# bindable reveals + acoustic_checked == 0 is INCOMPLETE.
import still_preflight as _sp  # noqa: E402
expect("preflight acoustic unchecked is INCOMPLETE",
       _sp._acoustic_unchecked([(0.0, 0.9)], 3, 0)
       and _sp._acoustic_unchecked([(0.0, 0.9)], 3, 1)
       and not _sp._acoustic_unchecked([(0.0, 0.9)], 3, 3)
       and not _sp._acoustic_unchecked(None, 3, 0)
       and not _sp._acoustic_unchecked([(0.0, 0.9)], 0, 0))
expect("bindable reveal count covers elements",
       _sp._bindable_reveal_count(_el_sl) == 2)
# CR8: UnitGrid2 single-state highlighted is judged by
# element_binding_problems, so it is bindable too — its
# acoustic check must not offset an unchecked reveal.
expect("bindable count covers UnitGrid2 highlighted",
       _sp._bindable_reveal_count({"shots": [{
           "shot_id": "E22_01", "template": "UnitGrid2",
           "props": {"chart": {"highlighted": 3}}}]}) == 1
       and _sp._bindable_reveal_count({"shots": [{
           "shot_id": "E22_01", "template": "UnitGrid2",
           "props": {"chart": {"states": [{}, {}],
                                "highlighted": 3}}}]}) == 2)

# CR8: a judged painted diagram title increments
# acoustic_checked, so it must be in the bindable total —
# otherwise its measured check offsets an unchecked
# headline group and coverage passes. The exempt
# headline-first title (explicit titleAt, anchor 0) is
# neither judged nor counted.
_title_sl = {"shots": [{
    "shot_id": "E22_02", "template": "KineticStatement",
    "start": 0.0, "end": 10.0, "duration_s": 10.0,
    "props": {"statement": {
        "text": "UNRELATED WORDS", "headline": True,
        "groups": [{"text": "UNRELATED WORDS", "at": 0.0}],
        "out": 10.0},
        "diagram": {"title": "FOLLOW PAYMENT"}}}]}
_title_asr = [{"word": "follow", "start": 0.0, "end": 0.3},
              {"word": "payment", "start": 0.4, "end": 0.8}]
_v, _s = wsa.audit(_title_sl, _title_asr, 0.05, 0.20,
                   silences=[(5.0, 5.5)])
expect("judged diagram title is bindable, cannot offset "
       "an unchecked group",
       _sp._bindable_reveal_count(_title_sl) == 2
       and _s["acoustic_checked"] == 1
       and _sp._acoustic_unchecked(
           [(5.0, 5.5)],
           _sp._bindable_reveal_count(_title_sl),
           _s["acoustic_checked"]),
       f"bindable={_sp._bindable_reveal_count(_title_sl)} "
       f"stats={_s}")
_exempt_sl = json.loads(json.dumps(_title_sl))
_exempt_sl["shots"][0]["props"]["diagram"]["titleAt"] = 0.1
expect("exempt headline-first title not counted bindable",
       _sp._bindable_reveal_count(_exempt_sl) == 1)
# CR PR #8 review 6431424242: a painted diagram title on
# a non-KineticStatement hero host is judged, so it is
# bindable too; the headline-first explicit shape stays
# exempt on that host as well.
_host_title_sl = {"shots": [{
    "shot_id": "E22_03", "template": "PhotoFull",
    "start": 0.0, "end": 10.0, "duration_s": 10.0,
    "props": {"diagram": {"title": "FOLLOW PAYMENT",
                          "layout": "chain"}}}]}
_host_exempt_sl = json.loads(json.dumps(_host_title_sl))
_host_exempt_sl["shots"][0]["props"]["diagram"][
    "titleAt"] = 0.1
expect("judged diagram title on PhotoFull host is "
       "bindable, headline-first shape exempt",
       _sp._bindable_reveal_count(_host_title_sl) == 1
       and _sp._bindable_reveal_count(_host_exempt_sl) == 0,
       f"bindable={_sp._bindable_reveal_count(_host_title_sl)}"
       f" exempt={_sp._bindable_reveal_count(_host_exempt_sl)}")

# --- build_shotlist W_at refines (index-as-end bug) -----
# word_onset returned (onset, index); W_at passed the
# index as stamped_end to refine_onset, so no reveal ever
# refined out of a measured pause. Synthetic packet: word
# 'start' stamped 0.0 with span to 1.4, master silent
# 0-0.9s; W_at must emit 0.9, not 0.0.
import importlib.util as _ilu  # noqa: E402
_bs_path = (HERE.parents[2] / "TOOLCHAIN" / "SYSTEM"
            / "scripts" / "python" / "build_shotlist.py")
_bs_spec = _ilu.spec_from_file_location(
    "build_shotlist_under_test", _bs_path)
_bs = _ilu.module_from_spec(_bs_spec)
sys.modules["build_shotlist_under_test"] = _bs
_bs_spec.loader.exec_module(_bs)
with tempfile.TemporaryDirectory() as td:
    root = Path(td)
    packet = root / "packet"; packet.mkdir()
    scenes = root / "scenes"; scenes.mkdir()
    voice = root / "voice"; voice.mkdir()
    write_wav(voice / "narration-master.wav",
              [(0.9, 0.0), (2.1, 0.5)])
    (scenes / "cues.json").write_text(json.dumps(
        {"spans": [{"id": "C1", "span_start": 0.0,
                    "span_end": 3.0,
                    "text": "start with rules"}]}))
    (scenes / "asr-corrected.json").write_text(json.dumps(
        {"words": [
            {"word": "start", "start": 0.0, "end": 1.4},
            {"word": "with", "start": 1.45, "end": 1.7},
            {"word": "rules", "start": 1.75,
             "end": 2.2}]}))
    (scenes / "pool-src.json").write_text(json.dumps(
        {"assets": []}))
    spec_p = root / "spec.py"
    spec_p.write_text(
        "DESIGN = [('S1', [('C1', 'tok', 0)]),"
        " ('S2', [])]\n"
        "def build_spec(H):\n"
        "    def s1(s, e):\n"
        "        return {'template': 'KineticStatement',"
        " 'props': {'statement': {'text': 'START',"
        " 'groups': [{'text': 'START',"
        " 'at': H.W_at('C1', 'start', s)}]}}}\n"
        "    def s2(s, e):\n"
        "        return {'template': 'EndCard',"
        " 'props': {}}\n"
        "    return {'S1': s1, 'S2': s2}\n")
    _bs.build(packet, scenes, spec_p,
              {"episode": 21, "id_prefix": "E21",
               "total_end": 3.0, "endcard_hold": 1.0,
               "master_sha256": "x" * 64},
              HERE.parents[2])
    _built = json.loads(
        (packet / "shotlist.json").read_text())
    _at = _built["shots"][0]["props"]["statement"][
        "groups"][0]["at"]
    expect("build_shotlist W_at emits the acoustic onset "
           "(0.9), not the stamp (0.0)",
           abs(_at - 0.9) <= 0.02, f"got {_at}")

print()
if fails:
    print(f"acoustic_onset_negative_tests: {len(fails)} "
          f"FAILURE(S): {fails}")
    sys.exit(1)
print("acoustic_onset_negative_tests: ALL PASS")
