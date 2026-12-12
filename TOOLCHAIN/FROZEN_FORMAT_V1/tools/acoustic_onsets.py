#!/usr/bin/env python3
"""FROZEN FORMAT — acoustic onsets from the narration master
(lib-2.16).

Owner-found on E14: in many places a kinetic word appeared
well before the narration spoke it and waited on screen for
the voice. Measured root: Whisper stamps a word that
follows a pause at the PAUSE's start (its segment/atom
start), not at the word's acoustic onset — E14_13's "Start"
is stamped 70.50 s and actually spoken at 71.44 s; across
E14's 929 words-mode words, 45 lead their acoustic onset by
more than 0.10 s, 30 by more than 0.20 s, worst 0.95 s.
Every consumer treated the stamp as the onset —
narration_assembly emitted `at` from it and word_sync_audit
certified the shotlist against the SAME stream — so no gate
ever compared a reveal against the audio.

This module is the independent reference. It measures the
master WAV's own silence intervals (pure stdlib: wave +
array, 10 ms frames, peak amplitude against a dB threshold)
and refines a stamped onset that sits at the head of a
measured pause to the pause's END — the first moment speech
energy is actually present. Consumers: narration_assembly
(emitted `at` values derive from refined onsets when
silences are supplied) and word_sync_audit (a reveal earlier
than the acoustic onset, beyond the early tolerance, is a
violation). still_preflight locates the master by the
sealed TTS journal's accepted-take hash
(accepted_master_sha256) and supplies the intervals to
both; no matching WAV → the word-sync layer is INCOMPLETE
(the binding fails closed).

Calibration (E14's real master, 24 kHz mono): threshold
-42 dB, minimum silence 0.08 s reproduces the owner's
example exactly (silence 70.54–71.44 s before "Start") and
the ffmpeg silencedetect (-42 dB) interval set.
"""
from __future__ import annotations

import array
import wave
from pathlib import Path

DEFAULT_THRESHOLD_DB = -42.0
DEFAULT_MIN_SILENCE_S = 0.08
FRAME_S = 0.01

# A stamp may sit this far BEFORE the measured pause head
# and still be the pause's stamp (the ASR's own frame
# quantisation; E14's "Start" stamp sits 0.04 s before the
# measured silence start). A pause that begins later than
# this after the stamp is a pause INSIDE the word's span,
# not the word's missing onset — the stamp stands.
GUARD_S = 0.10
# The pause must end by the stamped span's end (+ this
# slack): a pause running far past the span means the span
# itself is not the word's energy, and refining to its end
# would move the onset past the word.
TAIL_SLACK_S = 0.25


def accepted_master_sha256(journal_bytes):
    """The sealed narration master's SHA-256, read from
    the packet's TTS journal (JSONL bytes): the journal's
    OK entries bind each take's WAV by hash, and its
    ACCEPTED entry names the take the voice stage sealed.
    Returns that take's hash when the journal names
    exactly ONE accepted master hash; None otherwise
    (no journal, no ACCEPTED entry, an accepted take with
    no OK hash, or several different accepted hashes —
    a multi-master journal names no single master, and
    the caller fails closed).

    This — not the sealed alignment's narration_sha256 —
    is the master WAV's sealed identity: narration_sha256
    is the locked TEXT's hash (narration_alignment.py
    defines it so, and the episode seal binds text_lock
    to it), so no WAV can ever match it. The first full
    preflight to reach this layer on a real packet
    (E15, 2026-12-06) proved the text-hash locator
    unlocatable on every real packet; the journal chain
    verifies on both real packets to hand (E14: take r12
    → its master; E15: take r2 → its master)."""
    import json
    ok_by_take = {}
    accepted = []
    for line in journal_bytes.decode(
            "utf-8", "replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            return None
        if not isinstance(entry, dict):
            return None
        status = entry.get("status")
        if status == "OK":
            sha = entry.get("sha256")
            if isinstance(sha, str) and len(sha) == 64:
                ok_by_take[entry.get("take")] = sha
        elif status == "ACCEPTED":
            # Two-part narration (owner verdict 2026-12-12):
            # the accepted master is the JOINED file, whose
            # hash the ACCEPTED row names in master_sha256;
            # neither part's OK hash is the master.
            master = entry.get("master_sha256")
            if isinstance(master, str) and len(master) == 64:
                accepted.append(("master", master))
            else:
                accepted.append(entry.get("take"))
    if not accepted:
        return None
    if any(not isinstance(t, tuple) and t not in ok_by_take
           for t in accepted):
        return None
    hashes = {t[1] if isinstance(t, tuple) else ok_by_take[t]
              for t in accepted}
    return hashes.pop() if len(hashes) == 1 else None


def locate_master(journal_bytes, search_roots):
    """The narration master WAV file: the one file under
    `search_roots` (files or directories, searched
    recursively, symlinked directories followed) whose
    SHA-256 equals the journal's accepted-master hash
    (accepted_master_sha256). Returns the Path, or None
    when the journal names no single master or no file
    under the roots matches — the caller fails closed
    (INCOMPLETE), never passes unmeasured.

    The hash is the identity, so the search may be wide:
    any .wav/.wave file (suffix matched case-insensitively
    — a master saved as 'Master.Wav' is still the master)
    under the roots is a candidate, and only an exact
    hash match is accepted. Extracted from still_preflight
    at WS6 (2026-12-10) so the locator is testable on its
    own; still_preflight supplies the packet directory
    plus any --audio-file assets as roots (the E15 master
    lives in the episode runtime, not the packet, and is
    reached through --audio-file)."""
    import hashlib
    import os
    want = accepted_master_sha256(journal_bytes)
    if not want:
        return None
    candidates = []
    for root in search_roots:
        root = Path(root)
        if root.is_file():
            if root.suffix.lower() in (".wav", ".wave"):
                candidates.append(root)
        elif root.is_dir():
            for dirpath, _dirnames, filenames in os.walk(
                    root, followlinks=True):
                for name in filenames:
                    if Path(name).suffix.lower() in (
                            ".wav", ".wave"):
                        candidates.append(
                            Path(dirpath) / name)
    for cand in sorted(set(candidates)):
        try:
            digest = hashlib.sha256(
                cand.read_bytes()).hexdigest()
        except OSError:
            continue
        if digest == want:
            return cand
    return None


def silence_intervals_from_wav(path, threshold_db=DEFAULT_THRESHOLD_DB,
                               min_silence_s=DEFAULT_MIN_SILENCE_S):
    """[(start_s, end_s), ...] of measured silence in a PCM
    WAV, sorted, times rounded to 0.01 s. Raises ValueError
    on anything but 8/16/32-bit PCM WAV."""
    path = Path(path)
    with wave.open(str(path), "rb") as w:
        channels = w.getnchannels()
        width = w.getsampwidth()
        rate = w.getframerate()
        nframes = w.getnframes()
        if width == 1:
            code, full, centre = "B", 128.0, 128
        elif width == 2:
            code, full, centre = "h", 32768.0, 0
        elif width == 4:
            code, full, centre = "i", 2147483648.0, 0
        else:
            raise ValueError(
                f"{path.name}: unsupported WAV sample width "
                f"{width} bytes (8/16/32-bit PCM only)")
        thresh = full * (10.0 ** (threshold_db / 20.0))
        frame_len = max(1, int(rate * FRAME_S))
        intervals = []
        run_start = None
        t = 0.0
        done = 0
        while done < nframes:
            take = min(frame_len * 500, nframes - done)
            raw = w.readframes(take)
            samples = array.array(code)
            samples.frombytes(raw[:len(raw) - (len(raw) % width)])
            if width == 2 and _needs_swap(samples):
                samples.byteswap()
            total = len(samples)
            pos = 0
            step = frame_len * channels
            while pos < total:
                chunk = samples[pos:pos + step]
                if centre:
                    peak = max(abs(v - centre) for v in chunk) \
                        if chunk else 0
                else:
                    peak = max((abs(v) for v in chunk), default=0)
                if peak < thresh:
                    if run_start is None:
                        run_start = t
                else:
                    if run_start is not None:
                        if t - run_start >= min_silence_s:
                            intervals.append(
                                (round(run_start, 2), round(t, 2)))
                        run_start = None
                pos += step
                t += frame_len / rate
                done += frame_len
            # `done` advanced per frame above; the while
            # condition re-checks against nframes.
        if run_start is not None and t - run_start >= min_silence_s:
            intervals.append((round(run_start, 2), round(t, 2)))
    return intervals


def _needs_swap(samples):
    import sys
    return sys.byteorder != "little"


def refine_onset(stamped_onset, stamped_end, silences):
    """The acoustic onset of a word whose ASR stamp may sit
    at the head of the pause before it. Returns the stamped
    onset unchanged unless a measured silence begins at or
    within GUARD_S after the stamp, runs past the stamp, and
    ends by the stamped span's end (+ TAIL_SLACK_S) — then
    the speech starts when that silence ends."""
    if stamped_onset is None or not silences:
        return stamped_onset
    end = stamped_end if stamped_end is not None else stamped_onset
    for a, b in silences:
        if a > stamped_onset + GUARD_S:
            break
        if (b > stamped_onset + GUARD_S and a < end
                and b <= end + TAIL_SLACK_S):
            return max(stamped_onset, round(b, 3))
    return stamped_onset
