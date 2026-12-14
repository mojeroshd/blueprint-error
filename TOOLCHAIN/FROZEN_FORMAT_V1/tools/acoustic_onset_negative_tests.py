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
print()
if fails:
    print(f"acoustic_onset_negative_tests: {len(fails)} "
          f"FAILURE(S): {fails}")
    sys.exit(1)
print("acoustic_onset_negative_tests: ALL PASS")
