#!/usr/bin/env python3
"""Two-part VO seam gate (port from Time And Ledger, owner 2027-01-01).

E11 Pass 2 reported an audible voice shift with the session seed locked,
and this repo had no measurement of the Part 1 / Part 2 join. These tests
pin the ported gate: voice_hygiene.seam_continuity (loudness, pitch,
timbre, rate over 15 s each side), seam_record_problems (PASS record,
parts bound to journal OK rows of one seed + temperature session, the
DISPATCH-row fallback for journals that log the session there), the
dispatcher's OK row carrying the session, and the validator from E11
(E10 and earlier never newly fail).

Usage: python3 tools/vo_seam_tests.py
"""
import hashlib
import io
import json
import math
import sys
import tempfile
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "TOOLCHAIN" / "SYSTEM" / "scripts" / "python"))

import numpy as np  # noqa: E402
import validate_shotlist as vs  # noqa: E402
import voice_hygiene as vh  # noqa: E402
import voice_dispatch  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)
        print("     " + str(detail)[:600])


class V:
    def __init__(self):
        self.problems = []

    def add(self, msg, *a, **k):
        self.problems.append(msg)

    def add_incomplete(self, msg, *a, **k):
        self.problems.append(msg)


def wav_bytes(f0=110.0, gain=1.0, secs=24.0, rate=16000, pause_every=3.0):
    t = np.arange(int(secs * rate)) / rate
    x = sum((0.5 / k) * np.sin(2 * math.pi * f0 * k * t) for k in range(1, 6))
    env = (np.mod(t, pause_every) < pause_every - 0.5).astype(float)
    x = 0.25 * gain * x * env
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate)
        w.writeframes(pcm)
    return buf.getvalue()


def words(secs=24.0, step=0.4):
    out, t = [], 0.2
    while t + 0.3 < secs:
        out.append({"word": "word", "start": round(t, 3),
                    "end": round(t + 0.3, 3)})
        t += step
    return out


P1 = wav_bytes(110.0)
same = vh.seam_continuity(P1, wav_bytes(110.5), words(), words())
check("seam: the same read on both sides passes", same["verdict"] == "PASS", same)
shift = vh.seam_continuity(P1, wav_bytes(126.0), words(), words())
check("seam: Part 2 ~2.3 semitones up FAILS on pitch",
      shift["verdict"] == "FAIL"
      and any("median pitch" in p for p in shift["problems"]), shift)
quiet = vh.seam_continuity(P1, wav_bytes(110.0, gain=0.5), words(), words())
check("seam: Part 2 6 dB quieter FAILS on loudness and names the gain",
      quiet["verdict"] == "FAIL" and abs(quiet["part2_gain_db"] - 6.02) < 0.3,
      quiet)
fast = vh.seam_continuity(P1, wav_bytes(110.0), words(), words(step=0.32))
check("seam: Part 2 read 25% faster FAILS on rate",
      fast["verdict"] == "FAIL"
      and any("speaking rate" in p for p in fast["problems"]), fast)
check("seam: record schema is the Time And Ledger schema (parity)",
      same["schema"] == vh.SCHEMA + ".vo-seam")

h1 = hashlib.sha256(P1).hexdigest()
h2 = same["parts"][1]["sha256"]
ok = [{"status": "OK", "part": 1, "take": "main", "sha256": h1,
       "seed": 1101, "temperature": 0.7},
      {"status": "OK", "part": 2, "take": "main", "sha256": h2,
       "seed": 1101, "temperature": 0.7}]
check("record: PASS bound to one-session OK rows passes",
      vh.seam_record_problems(same, ok) == [], vh.seam_record_problems(same, ok))
check("record: no record refuses", vh.seam_record_problems(None, ok) != [])
check("record: a FAIL record refuses",
      any("verdict" in p for p in vh.seam_record_problems(shift, ok)))
t = vh.seam_record_problems(same, ok[:1])
check("record: a part not in the journal refuses",
      any("another session" in p for p in t), t)
t = vh.seam_record_problems(same, [ok[0], dict(ok[1], seed=1102)])
check("record: different seeds refuse", any("different seeds" in p for p in t), t)
t = vh.seam_record_problems(same, [ok[0], dict(ok[1], temperature=1.0)])
check("record: different temperatures refuse",
      any("different temperatures" in p for p in t), t)
legacy = [{"status": "DISPATCH", "part": 1, "take": "main", "seed": 1101,
           "temperature": 0.7},
          {"status": "OK", "part": 1, "take": "main", "sha256": h1},
          {"status": "DISPATCH", "part": 2, "take": "main", "seed": 1101,
           "temperature": 0.7},
          {"status": "OK", "part": 2, "take": "main", "sha256": h2}]
check("record: an OK row inherits the session from its DISPATCH row",
      vh.seam_record_problems(same, legacy) == [],
      vh.seam_record_problems(same, legacy))
legacy[0] = dict(legacy[0], seed=None)
t = vh.seam_record_problems(same, legacy)
check("record: a part dispatched with no seed refuses",
      any("no decoding seed" in p for p in t), t)

v = V()
vs.check_voice_seam(v, 11, ok, None, False)
check("validator: from E11 a packet with no vo-seam.json refuses",
      any("voice seam: no seam record" in p for p in v.problems), v.problems)
v = V()
vs.check_voice_seam(v, 11, ok, same, True)
check("validator: E11 with a PASS one-session record passes", v.problems == [],
      v.problems)
v = V()
vs.check_voice_seam(v, 10, ok, None, False)
check("validator: E10 is never re-judged", v.problems == [], v.problems)

# the dispatcher's OK row carries the sampling session
if True:
    disp = Path(voice_dispatch.__file__).read_text(encoding="utf-8")
    check("dispatch: the OK row logs the sampling session",
          "**session})" in disp)

with tempfile.TemporaryDirectory() as td:
    d = Path(td)
    (d / "p1.wav").write_bytes(P1)
    (d / "p2.wav").write_bytes(wav_bytes(126.0))
    (d / "w.json").write_text(json.dumps(words()))
    rc = vh.main(["seam", "--part1-wav", str(d / "p1.wav"),
                  "--part2-wav", str(d / "p2.wav"),
                  "--part1-words", str(d / "w.json"),
                  "--part2-words", str(d / "w.json"),
                  "--record", str(d / "vo-seam.json")])
    rec = json.loads((d / "vo-seam.json").read_text())
    check("cli: seam exits 1 on a shifted seam and writes vo-seam.json",
          rc == 1 and rec["verdict"] == "FAIL", (rc, rec.get("verdict")))


# ---- live seed probe (tts_seed_probe.py), exercised with a fake provider ----
import base64 as _b64  # noqa: E402
import tts_seed_probe as probe  # noqa: E402


def _fake_provider(waves):
    it = iter(waves)

    def send(url, headers, body):
        data = _b64.b64encode(next(it)).decode()
        return json.dumps({"steps": [{"type": "model_output", "content": [
            {"type": "audio", "data": data}]}]}).encode()
    return send


_pspec = {"model": "gemini-tts", "voice": "Charon", "seed": 11,
          "temperature": 0.7, "parts": [{"part": 1, "style": "calm"}]}
_r = probe.run(_pspec, "hello", 2, "FAKE",
               _fake_provider([wav_bytes(110.0)] * 2 + [wav_bytes(140.0)]))
check("probe: identical same-seed takes read BYTE_IDENTICAL",
      _r["verdict"] == "BYTE_IDENTICAL" and _r["temperature"] == 0.7, _r)
_r = probe.run(_pspec, "hello", 2, "FAKE",
               _fake_provider([wav_bytes(110.0), wav_bytes(110.4),
                               wav_bytes(140.0)]))
check("probe: near-identical takes read ACOUSTIC_MATCH",
      _r["verdict"] == "ACOUSTIC_MATCH", _r)
_r = probe.run(_pspec, "hello", 2, "FAKE",
               _fake_provider([wav_bytes(110.0), wav_bytes(126.0),
                               wav_bytes(140.0)]))
check("probe: a same-seed pitch drift reads SEED_NOT_HONOURED",
      _r["verdict"] == "SEED_NOT_HONOURED", _r)

print("\n%d failed" % len(FAILS))
sys.exit(1 if FAILS else 0)
