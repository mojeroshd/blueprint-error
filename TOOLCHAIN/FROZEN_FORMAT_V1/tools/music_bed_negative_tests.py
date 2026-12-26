#!/usr/bin/env python3
"""MUSIC BED ROTATION (owner order 2026-12-06, from E16) —
the pick's standing proofs, offline.

Tracks live in the repo's music-bank-v1 release; only the
registry stays in the tree. These proofs therefore run on a
fake eight-track bank (tiny bytes, real hashes) plus the real
registry: no download, so CI runs this suite on every push
(audit 2026-12-12: it ran nowhere, and verified_tracks()
refused a fresh clone instead of fetching).

  REAL REGISTRY: SHA256SUMS names exactly the four tracks
    the manifest records, EBB's hash equals the 2026-12-05
    migration record.
  DETERMINISM / VARIANCE: same episode, same pick; draws
    spread across the bank.
  FETCH: verified_tracks() on a bank missing tracks fetches
    each missing track (stubbed download) and hash-verifies
    it; fetch=False refuses; fetched bytes that hash wrong
    refuse.
  TAMPER / MISSING REFUSAL: altered bytes refuse, always.
  CLI: exit 0 + JSON pick on a good bank, exit 1 with
    music_bed FAIL on a tampered one.
  BED EDGES (Phase 2 section 5; real ffmpeg on generated
    tracks, no download): 14-frame fade-in at the head,
    0.75 s equal-power crossfade between rotation tracks
    (no dip, no gap), 2.75 s fade-out at the tail; the old
    final-second -60 dB rejection is replaced by a
    pre-fade-out silence refusal; the bed level is measured
    outside every fade window; the balance target stays
    REL -21.0 dB +/- 1.0 from the spec and the fade
    windows are excluded from small_speaker_check's ratio.

Usage: python3 tools/music_bed_negative_tests.py
"""
import hashlib
import json
import math
import shutil
import subprocess
import wave
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import music_bed as mb  # noqa: E402

FAILURES = []
EBB_SHA256 = ("107b34b0728532172f1ea42dcb57aaff12f7e99322183"
              "dd6db7c41e001cf9135")

def expect(name, cond, detail=""):
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)

def _fake_bank(names, present):
    """Scratch bank: SHA256SUMS over tiny fake tracks; only
    `present` files on disk. Returns (dir, {name: bytes})."""
    td = Path(tempfile.mkdtemp(prefix="music-bed-test-"))
    blobs = {n: f"fake-track:{n}".encode() * 64 for n in names}
    sums = "".join(
        f"{hashlib.sha256(blobs[n]).hexdigest()}  {n}\n"
        for n in names)
    (td / "SHA256SUMS").write_text(sums, encoding="utf-8")
    (td / "asset-bank-manifest.json").write_text(
        json.dumps({"assets": [
            {"kind": "music", "filename": n,
             "original_filename": n} for n in names]}),
        encoding="utf-8")
    for n in present:
        (td / n).write_bytes(blobs[n])
    return td, blobs

def _gen_bank(kind, n=3, seconds=3.0):
    """A real-audio bank: n generated mp3 tracks (sine tones
    or pink noise, or silence) with their SHA256SUMS."""
    td = Path(tempfile.mkdtemp(prefix="music-bed-edges-"))
    for i in range(n):
        name = f"t{i}.mp3"
        if kind == "sine":
            src = f"sine=frequency={330 + 110 * i}:duration={seconds}"
        elif kind == "noise":
            src = (f"anoisesrc=color=pink:duration={seconds}:"
                   f"seed={i + 1}:amplitude=0.3")
        else:
            src = f"anullsrc=r=48000:cl=stereo:d={seconds}"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                        "-i", src, "-ac", "2", "-c:a", "libmp3lame",
                        "-b:a", "192k", str(td / name)], check=True)
    (td / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256((td / f't{i}.mp3').read_bytes()).hexdigest()}"
        f"  t{i}.mp3\n" for i in range(n)), encoding="utf-8")
    return td


def _win_db(path, win_s=0.05):
    import numpy as np
    x, sr = mb._read_wav_mono(Path(path))
    w = int(win_s * sr)
    n = len(x) // w
    a = x[:n * w].reshape(n, w).astype("float64")
    return 10 * np.log10(np.mean(a ** 2, axis=1) + 1e-12), win_s


def _write_mono(path, samples, sr=48000):
    import numpy as np
    b = (np.clip(samples, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes(b.tobytes())


def edge_tests():
    if shutil.which("ffmpeg") is None:
        expect("bed edges: ffmpeg present (suite prerequisite)",
               False, "ffmpeg missing")
        return
    # Constants inside the ordered ranges.
    expect("fade-in is 12-16 frames at the film fps",
           12 <= mb.FADE_IN_FRAMES <= 16 and mb.FILM_FPS == 30
           and abs(mb.FADE_IN_S - mb.FADE_IN_FRAMES / 30) < 1e-9)
    expect("crossfade is 0.5-1.0 s", 0.5 <= mb.CROSSFADE_S <= 1.0)
    expect("fade-out is 2.5-3.0 s", 2.5 <= mb.FADE_OUT_S <= 3.0)

    # BALANCE TARGET: the one home is untouched.
    target, tol = mb.approved_ratio()
    expect("balance target REL -21.0 dB +/- 1.0 read from the spec "
           "(Blueprint Error, owner order 2026-12-24)",
           target == -21.0 and tol == 1.0, f"{target} {tol}")
    expect("balance target is never the predecessor's -13.83 dB",
           target != -13.83)
    expect("gain_for_ratio: body level lands on the target",
           abs(mb.gain_for_ratio(-28.0, -13.5) - (-21.0 - 13.5 + 28.0))
           < 1e-9)

    # PLAN: crossfade overlap, exact coverage, no stub tail.
    durs = {"a": 3.0, "b": 3.0}
    plan = mb.plan_segments(["a", "b"], durs.get, 7.0)
    overlaps = [round(plan[i - 1]["start_s"] + plan[i - 1]["take_s"]
                      - plan[i]["start_s"], 6)
                for i in range(1, len(plan))]
    expect("plan: every join overlaps by exactly the crossfade",
           overlaps and all(abs(o - mb.CROSSFADE_S) < 1e-6
                            for o in overlaps), str(overlaps))
    expect("plan: the last segment ends exactly at the film end",
           abs(plan[-1]["start_s"] + plan[-1]["take_s"] - 7.0) < 1e-6)
    stub = mb.plan_segments(["a", "b"], durs.get, 5.4)
    expect("plan: no final segment shorter than a crossfade pair",
           all(s["take_s"] >= mb.MIN_SEGMENT_S - 1e-6 for s in stub),
           str(stub))
    try:
        mb.plan_segments(["a"], {"a": 1.0}.get, 7.0)
        expect("plan: a track shorter than a crossfade pair refuses",
               False)
    except mb.MusicBedError:
        expect("plan: a track shorter than a crossfade pair refuses",
               True)

    # BUILD on sine tracks (equal level): fades + flat crossfade.
    bank = _gen_bank("sine")
    work = Path(tempfile.mkdtemp(prefix="music-bed-build-"))
    out = work / "bed.wav"
    rec = mb.build_bed("E22", 7.0, out, bank, fetch=False)
    db, w = _win_db(out)
    body = rec["bed_body_rms_db"]
    expect("build: stem is exactly the film length",
           abs(rec["bed_duration_s"] - 7.0) < 0.02,
           str(rec["bed_duration_s"]))
    expect("build: records its edges and fade windows",
           rec["edges"]["fade_in_frames"] == mb.FADE_IN_FRAMES
           and rec["edges"]["crossfade_s"] == mb.CROSSFADE_S
           and rec["edges"]["fade_out_s"] == mb.FADE_OUT_S
           and rec["fade_windows"][0] == [0.0, round(mb.FADE_IN_S, 6)]
           and rec["fade_windows"][-1]
           == [round(7.0 - mb.FADE_OUT_S, 6), 7.0]
           and len(rec["fade_windows"]) == len(rec["segments"]) + 1)
    expect("build: fade-in — first 50 ms >= 15 dB under the body",
           db[0] <= body - 15.0, f"{db[0]:.1f} vs body {body}")
    i_in = int(math.ceil(mb.FADE_IN_S / w))
    expect("build: fade-in completes within its window",
           abs(db[i_in + 1] - body) <= 1.0, f"{db[i_in + 1]:.1f}")
    expect("build: fade-out — final 50 ms >= 20 dB under the body",
           db[-1] <= body - 20.0, f"{db[-1]:.1f} vs body {body}")
    i_fo = int((7.0 - mb.FADE_OUT_S) / w)
    expect("build: the bed is at body level until the fade-out opens",
           abs(db[i_fo - 2] - body) <= 1.0, f"{db[i_fo - 2]:.1f}")
    joins = [s["start_s"] for s in rec["segments"][1:]]
    flat = all(min(db[int(j / w):int((j + mb.CROSSFADE_S) / w) + 1])
               >= body - 3.0 for j in joins
               if j + mb.CROSSFADE_S < 7.0 - mb.FADE_OUT_S)
    expect("build: crossfade has no dip or gap (>= body-3 dB)", flat)
    import numpy as np
    outside = [k for k in range(len(db))
               if all((k + 1) * w <= a or k * w >= b
                      for a, b in rec["fade_windows"])]
    pooled_out = 10 * math.log10(np.mean(10 ** (db[outside] / 10)))
    pooled_all = 10 * math.log10(np.mean(10 ** (db / 10)))
    expect("build: bed level is the body outside the fade windows",
           abs(body - pooled_out) <= 0.3
           and pooled_all < body - 0.5,
           f"body {body} outside {pooled_out:.2f} all {pooled_all:.2f}")

    # The old final-second rejection is gone: a correct fade
    # ends near silence and still builds; a silent bed refuses
    # on the second BEFORE the fade-out.
    silent = _gen_bank("silence")
    try:
        mb.build_bed("E22", 7.0, work / "silent.wav", silent,
                     fetch=False)
        expect("build: a silent bed refuses (pre-fade check)", False)
    except mb.MusicBedError as exc:
        expect("build: a silent bed refuses (pre-fade check)",
               "before its fade-out" in str(exc)
               and not (work / "silent.wav").exists(), str(exc))
    try:
        mb.build_bed("E22", 3.0, work / "short.wav", bank, fetch=False)
        expect("build: a film shorter than the edges refuses", False)
    except mb.MusicBedError:
        expect("build: a film shorter than the edges refuses", True)

    # BALANCE MEASUREMENT excludes the fade windows: a bed set
    # at the target from its body level measures on target in
    # small_speaker_check with the bed record; counting the
    # fades would pull it.
    import numpy as np
    nbank = _gen_bank("noise", seconds=8.0)
    nbed = work / "nbed.wav"
    nrec = mb.build_bed("E30", 20.0, nbed, nbank, fetch=False)
    (work / "nbed.json").write_text(json.dumps(nrec), encoding="utf-8")
    sr = 48000
    t = np.arange(int(20.0 * sr)) / sr
    on = np.zeros_like(t, dtype=bool)
    x = 1.0
    while x < 15.0:
        on |= (t >= x) & (t < x + 1.0)
        x += 1.8
    narr = np.where(on, 0.3 * np.sin(2 * np.pi * 1500 * t), 0.0)
    _write_mono(work / "narr.wav", narr)
    gain = mb.gain_for_ratio(nrec["bed_body_rms_db"],
                             10 * math.log10(np.mean(narr[on] ** 2)))
    bx, _ = mb._read_wav_mono(nbed)
    _write_mono(work / "bed_mixed.wav", bx * 10 ** (gain / 20))
    rels = {}
    for label, extra in (("record", ["--bed-record",
                                     str(work / "nbed.json")]),
                         ("default", []),
                         ("none", ["--exclude-head-s", "0",
                                   "--exclude-tail-s", "0"])):
        js = work / f"ss-{label}.json"
        subprocess.run([sys.executable, "-B",
                        str(HERE / "small_speaker_check.py"),
                        "--narration", str(work / "narr.wav"),
                        "--bed", str(work / "bed_mixed.wav"),
                        "--json-out", str(js)] + extra,
                       capture_output=True, text=True)
        rels[label] = json.loads(js.read_text())[
            "approved_ratio_rel_db_raw"]
    expect("balance: with the bed record the ratio holds the target",
           abs(rels["record"] - target) <= 0.5, str(rels))
    expect("balance: default head/tail exclusion holds the target",
           abs(rels["default"] - target) <= 0.5, str(rels))
    expect("balance: counting the fades would pull the ratio down",
           rels["none"] < rels["record"] - 0.3, str(rels))


def main() -> int:
    registry = mb._registry(mb.DEFAULT_BANK)
    names = sorted(registry)
    expect("real bank registry: 4 tracks", len(names) == 4,
           f"got {len(names)}")
    manifest = json.loads(
        (mb.DEFAULT_BANK
         / "asset-bank-manifest.json").read_text("utf-8"))
    manifest_music = sorted(
        a["filename"] for a in manifest["assets"]
        if a.get("kind") == "music")
    expect("bank tracks == the manifest's music set",
           names == manifest_music)
    expect("EBB hash == the migration record",
           registry.get("EBB-Density-and-Time.mp3")
           == EBB_SHA256)

    bank, blobs = _fake_bank(names, names)
    first = mb.pick_track("E16", bank)
    second = mb.pick_track("E16", bank)
    expect("same episode, same pick (rebuild-stable)",
           first == second)
    expect("pick names its track, hash and bank",
           first["track_name"] and first["track_sha256"]
           and first["bank"] == mb.BANK_REL
           and first["rotation_size"] == 4)
    picks = {mb.pick_track(f"E{n}", bank)["track_file"]
             for n in range(16, 41)}
    expect("picks stay inside the bank", picks <= set(names))
    expect("episode draws spread across the bank "
           "(all 4 over E16..E40)", picks == set(names),
           f"got {len(picks)}")

    # FETCH: missing tracks are fetched then hash-verified.
    sparse, _ = _fake_bank(names, names[:1])
    real_fetch = mb._fetch
    fetched = []

    def stub_fetch(filename, dest_bank):
        fetched.append(filename)
        path = dest_bank / filename
        path.write_bytes(blobs[filename])
        return path

    mb._fetch = stub_fetch
    try:
        tracks = mb.verified_tracks(sparse)
    finally:
        mb._fetch = real_fetch
    expect("verified_tracks fetches every missing track",
           [t["file"] for t in tracks] == names
           and sorted(fetched) == names[1:],
           f"fetched={fetched}")
    expect("fetched tracks hash-verify",
           all(t["sha256"] == hashlib.sha256(
               blobs[t["file"]]).hexdigest() for t in tracks))

    # Fetched bytes that hash wrong refuse.
    sparse2, _ = _fake_bank(names, names[:1])

    def bad_fetch(filename, dest_bank):
        path = dest_bank / filename
        path.write_bytes(b"wrong bytes")
        return path

    mb._fetch = bad_fetch
    try:
        mb.verified_tracks(sparse2)
        expect("wrong fetched bytes refused", False,
               "verified_tracks returned without error")
    except mb.MusicBedError:
        expect("wrong fetched bytes refused", True)
    finally:
        mb._fetch = real_fetch

    # MISSING REFUSAL with fetch disabled.
    sparse3, _ = _fake_bank(names, names[:1])
    try:
        mb.verified_tracks(sparse3, fetch=False)
        expect("incomplete bank refused (fetch=False)", False,
               "verified_tracks returned without error")
    except mb.MusicBedError:
        expect("incomplete bank refused (fetch=False)", True)

    # TAMPER REFUSAL (present but altered; never overwritten).
    tampered, _ = _fake_bank(names, names)
    victim = tampered / names[0]
    data = bytearray(victim.read_bytes())
    data[10] ^= 0xFF
    victim.write_bytes(bytes(data))
    try:
        mb.verified_tracks(tampered)
        expect("tampered bank refused", False,
               "verified_tracks returned without error")
    except mb.MusicBedError:
        expect("tampered bank refused", True)

    # CLI on the fake bank.
    proc = subprocess.run(
        [sys.executable, "-B", str(HERE / "music_bed.py"),
         "--episode", "E16", "--bank", str(bank), "--no-fetch"],
        capture_output=True, text=True)
    record = {}
    if proc.returncode == 0:
        try:
            record = json.loads(proc.stdout)
        except json.JSONDecodeError:
            pass
    expect("CLI: exit 0 + JSON pick for E16",
           record.get("track_file") in names,
           proc.stderr[:200])
    proc = subprocess.run(
        [sys.executable, "-B", str(HERE / "music_bed.py"),
         "--episode", "E16", "--bank", str(sparse3),
         "--no-fetch"],
        capture_output=True, text=True)
    expect("CLI: missing chosen track + --no-fetch exits 1",
           proc.returncode == 1
           and "music_bed FAIL" in proc.stderr,
           proc.stderr[:200])

    edge_tests()

    print()
    if FAILURES:
        print(f"{len(FAILURES)} expectation(s) FAILED")
        return 1
    print("all music_bed expectations hold")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
