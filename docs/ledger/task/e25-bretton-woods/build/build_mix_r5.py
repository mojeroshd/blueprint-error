#!/usr/bin/env python3
"""E25 full-mix build — adapted from E22 build_mix_e22.py.
Rotation pick music_bed.pick_track("E25") over the eight-track
bank (Maestro Tlakaelel removed and banned permanently by
owner order 2026-12-19, after the owner heard it in fix12)
= Rapid Unscheduled Disassembly - The Grey Room _ Density &
Time (337.24 s), then the next rotation track TORSION -
Density & Time crossfaded in over its last 2 s, per the
owner full-coverage rule.
Gate 5 recipe exactly as E21: bed laid at episode time +0.80 s,
bed self-leveling from the bed alone over the whole episode
(15 s windows, correction clamped to +/-4 dB), ONE constant
gain solved in a closed loop on the full-episode mix so the
mastered episode measures REL -13.83 dB, one-bus loudnorm to
-14.5 LUFS, TP <= -1 dBTP. Timeline = narration master
473.21 s + 6.5 s silent EndCard hold (shotlist E22_67) =
479.71 s, bed alone under the card. Output:
runtime/e25/samples-r5/mix-mastered.wav + mix-record.json +
narration/bed stems. Bed wav is always rebuilt fresh (no
exists-guard: stale-bed reuse class)."""
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path.home() / "workspace/studio-work"
WORK = ROOT / "kit-wt-e25/runtime/e25/samples-r5"
WORK.mkdir(parents=True, exist_ok=True)
TAKE = sys.argv[1] if len(sys.argv) > 1 else "main"
NARRATION = ROOT / "kit-wt-e25/runtime/e25/voice-r5/narration-master.wav"
# Derive from this file (docs/ledger/task/e22-gold-revaluation/build/)
# so the producer never points at a stale worktree (round 2 fix:
# was a superseded checkout).
KIT_TOOLS = (Path(__file__).resolve().parents[5]
             / "TOOLCHAIN/FROZEN_FORMAT_V1/tools")
sys.path.insert(0, str(KIT_TOOLS))
import music_bed  # noqa: E402
MUSIC_PICK = music_bed.pick_track("E25")
BED_MP3 = Path(MUSIC_PICK["path"])
BED_WAV = WORK / "bed-48k.wav"
import wave as _wave
with _wave.open(str(NARRATION), "rb") as _r:
    EPISODE_S = round(_r.getnframes() / _r.getframerate() + 6.5, 2)
BED_OFFSET_S = 0.80
REL_V3_DB = -13.83
LOUDNORM_TARGET = -14.5
SR = 48000


def run(cmd, **kw):
    subprocess.run(cmd, check=True, capture_output=True, text=True,
                   stdin=subprocess.DEVNULL, **kw)


def decode_slice(src, start, dur, out):
    run(["ffmpeg", "-y", "-v", "error", "-ss", str(start), "-t", str(dur),
         "-i", str(src), "-ac", "1", "-ar", str(SR), "-c:a", "pcm_f32le",
         str(out)])


def read_f32(path):
    raw = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(path),
                          "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def write_wav(path, x):
    pcm = np.clip(x, -1.0, 1.0)
    raw = (pcm * 32767).astype(np.int16).tobytes()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "s16le",
                    "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-c:a", "pcm_s16le", str(path)],
                   check=True, input=raw, capture_output=True)


def rms_db(x):
    return 10.0 * np.log10(np.mean(x ** 2) + 1e-12)


def pooled_rel(narr, bed_or_mix, bed_is_mix=False):
    hop = int(0.05 * SR)
    nh = len(narr) // hop
    nw = np.array([rms_db(narr[i * hop:(i + 1) * hop]) for i in range(nh)])
    bw = np.array([rms_db(bed_or_mix[i * hop:(i + 1) * hop])
                   for i in range(nh)])
    act = nw >= -50.0

    def pooled(w, m):
        return float(10 * np.log10(np.mean(10 ** (w[m] / 10.0))))
    other_act = pooled(bw, act) if bed_is_mix else pooled(nw, act)
    return pooled(bw, ~act) - other_act


def measure_loudness(path):
    check = subprocess.run(
        ["ffmpeg", "-y", "-i", str(path), "-af",
         "loudnorm=print_format=json", "-f", "null", "-"],
        capture_output=True, text=True)
    j = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}",
                             check.stderr).group(0))
    return float(j["input_i"]), float(j["input_tp"])


def loudnorm_two_pass_wav(src, dst):
    # TP parameter -1.2, not the E14 build's -1.8 (Gate 4
    # part 2, amendment A31): E15's sealed master peaks at
    # -0.85 dBTP, so at TP=-1.8 the limiter pinned the bus
    # 0.54 dB under the loudness target (LUFS stuck at
    # -15.04 over six solve iterations, REL already exact).
    # -1.2 keeps 0.2 dB of margin under the recipe's own
    # acceptance ceiling (TP <= -1.0); the targets themselves
    # (LUFS -14.5, REL -13.83, TP <= -1.0) are unchanged.
    cur = src
    for k in range(4):
        probe = subprocess.run(
            ["ffmpeg", "-y", "-i", str(cur), "-af",
             "loudnorm=I=-14.5:TP=-1.6:LRA=11:print_format=json",
             "-f", "null", "-"], capture_output=True, text=True)
        meas = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}",
                                    probe.stderr).group(0))
        args = (f"loudnorm=I={LOUDNORM_TARGET}:TP=-1.6:LRA=11"
                f":measured_I={meas['input_i']}"
                f":measured_TP={meas['input_tp']}"
                f":measured_LRA={meas['input_lra']}"
                f":measured_thresh={meas['input_thresh']}"
                f":offset={meas['target_offset']}")
        out = dst if k == 3 else Path(str(dst) + f".pass{k}.wav")
        run(["ffmpeg", "-y", "-v", "error", "-i", str(cur), "-af", args,
             "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(out)])
        i_db, _ = measure_loudness(out)
        if cur != src and cur != out:
            cur.unlink(missing_ok=True)
        if abs(i_db - LOUDNORM_TARGET) <= 0.25:
            if out != dst:
                shutil.move(str(out), str(dst))
            return
        cur = out
    if cur != dst:
        shutil.move(str(cur), str(dst))


def main():
    digest = hashlib.sha256(NARRATION.read_bytes()).hexdigest()
    if digest != ("862d7ea2ab76b545cd5a9084f695ce80479dcdd577d165b5f4f0802bb2a478eb"):
        raise SystemExit(f"narration master sha mismatch: {digest}")
    tracks = music_bed.verified_tracks(Path(MUSIC_PICK["path"]).parent)
    idx = [t["file"] for t in tracks].index(MUSIC_PICK["track_file"])
    NEXT_PICK = tracks[(idx + 1) % len(tracks)]
    picked_dur = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration", "-of", "csv=p=0", str(BED_MP3)],
        check=True, capture_output=True, text=True).stdout)
    need_next = picked_dur - BED_OFFSET_S < EPISODE_S
    print(f"picked track {picked_dur:.2f}s, episode {EPISODE_S}s, "
          f"next track needed: {need_next}", flush=True)
    BED_WAV.unlink(missing_ok=True)  # always fresh, never stale
    if need_next:
        # Picked track from +0.80 s, then next rotation track
        # crossfaded in over its last 2 s; bed >= episode length.
        run(["ffmpeg", "-y", "-v", "error",
             "-ss", str(BED_OFFSET_S), "-i", str(BED_MP3),
             "-i", NEXT_PICK["path"],
             "-filter_complex",
             "[0:a]aresample=48000,pan=mono|c0=c0[a];"
             "[1:a]aresample=48000,pan=mono|c0=c0[b];"
             "[a][b]acrossfade=d=2:c1=tri:c2=tri[out]",
             "-map", "[out]", "-ac", "1", "-ar", str(SR),
             "-c:a", "pcm_f32le", str(BED_WAV)])
    else:
        run(["ffmpeg", "-y", "-v", "error",
             "-ss", str(BED_OFFSET_S), "-t", str(EPISODE_S),
             "-i", str(BED_MP3),
             "-af", "aresample=48000,pan=mono|c0=c0",
             "-ac", "1", "-ar", str(SR),
             "-c:a", "pcm_f32le", str(BED_WAV)])
    n_ep = int(round(EPISODE_S * SR))
    narr_full_w = WORK / "mix-narr-full.wav"
    decode_slice(NARRATION, 0, EPISODE_S, narr_full_w)
    narr_full = read_f32(narr_full_w)
    narr_full = np.pad(narr_full, (0, max(0, n_ep - len(narr_full))))[:n_ep]
    bed_full_w = WORK / "mix-bed-full.wav"
    decode_slice(BED_WAV, 0, EPISODE_S, bed_full_w)
    bed_full = read_f32(bed_full_w)
    bed_full = np.pad(bed_full, (0, max(0, n_ep - len(bed_full))))[:n_ep]

    def _win_db(x, hop):
        n = len(x) // hop
        return np.array([rms_db(x[i * hop:(i + 1) * hop])
                         for i in range(n)])
    _hop = int(0.05 * SR)
    _bed_db = _win_db(bed_full, _hop)
    _win15 = int(15.0 / 0.05)
    _pad = _win15 // 2
    _padded = np.pad(_bed_db, _pad, mode="reflect")
    _kernel = np.ones(_win15) / _win15
    _smooth = np.convolve(_padded, _kernel, mode="valid")[:len(_bed_db)]
    _target = float(np.median(_smooth))
    _corr_db = np.clip(_target - _smooth, -4.0, 4.0)
    _corr_full = np.repeat(_corr_db, _hop)
    if len(_corr_full) < len(bed_full):
        _corr_full = np.pad(_corr_full,
                            (0, len(bed_full) - len(_corr_full)),
                            mode="edge")
    bed_full = bed_full * (10 ** (_corr_full[:len(bed_full)] / 20.0))
    leveling = {"window_s": 15.0, "clamp_db": 4.0,
                "correction_min_db": round(float(_corr_db.min()), 2),
                "correction_max_db": round(float(_corr_db.max()), 2)}
    print("leveling:", leveling, flush=True)

    # Seam bridge (owner-approved sample 2026-12-19):
    # bed swells +6 dB over the chapter pause
    # (300.73-302.33 s), ducks back under part 2 by 304.0 s.
    _t = np.arange(len(bed_full)) / SR
    _env = np.ones(len(bed_full))
    _up = np.clip((_t - 260.0) / 0.8, 0, 1)
    _down = np.clip((264.0 - _t) / 1.6, 0, 1)
    _env = 1.0 + (10 ** (6.0 / 20.0) - 1.0) * np.minimum(_up, _down)
    bed_full = bed_full * _env
    narr_cat = narr_full
    bed_cat = bed_full
    for _f in (BED_WAV, narr_full_w, bed_full_w):
        _f.unlink(missing_ok=True)
    hop = int(0.05 * SR)
    nh = len(narr_cat) // hop
    nw_ = np.array([rms_db(narr_cat[i * hop:(i + 1) * hop])
                    for i in range(nh)])
    bw_ = np.array([rms_db(bed_cat[i * hop:(i + 1) * hop])
                    for i in range(nh)])
    act_ = nw_ >= -50.0
    _pooled = lambda w, m: float(  # noqa: E731
        10 * np.log10(np.mean(10 ** (w[m] / 10.0))))
    gain_db = (_pooled(nw_, act_) + REL_V3_DB) - _pooled(bw_, ~act_)
    # Seed from the E18 r49 measurement (initial gain 5.41 dB hot
    # on the mastered wav); the closed loop below corrects it.
    gain_db -= 7.6  # E25 measured seed: iter1 rel -12.1 at -21.27, target -13.83
    print(f"initial gain {gain_db:+.2f} dB", flush=True)
    iterations = []
    mastered_w = WORK / "mix-mastered.wav"
    for it in range(6):
        gain = 10 ** (gain_db / 20.0)
        mix_raw_w = WORK / "mix-raw.wav"
        write_wav(mix_raw_w, narr_cat + bed_cat * gain)
        loudnorm_two_pass_wav(mix_raw_w, mastered_w)
        mastered = read_f32(mastered_w)
        rel_file = pooled_rel(narr_cat, mastered[:len(narr_cat)],
                              bed_is_mix=True)
        i_db, tp_db = measure_loudness(mastered_w)
        iterations.append({"iter": it + 1, "gain_db": round(gain_db, 2),
                           "rel_on_mastered_wav": round(rel_file, 2),
                           "lufs": i_db, "tp": tp_db})
        print(iterations[-1], flush=True)
        if abs(rel_file - REL_V3_DB) <= 0.5 \
                and abs(i_db - LOUDNORM_TARGET) <= 0.5 and tp_db <= -1.0:
            break
        gain_db -= (rel_file - REL_V3_DB)
    else:
        raise SystemExit(f"gain solve FAILED to converge: {iterations}")
    # Stems for final_gates' small_speaker_check (round 2: the
    # full join BLOCKS without them). Narration stem = the
    # narration as laid on the episode timeline; bed stem = the
    # leveled bed at the final solved gain — i.e. exactly the two
    # signals summed into mix-raw.wav before loudnorm.
    final_gain = 10 ** (gain_db / 20.0)
    narr_stem_w = WORK / "narration-stem.wav"
    bed_stem_w = WORK / "bed-stem.wav"
    write_wav(narr_stem_w, narr_cat)
    write_wav(bed_stem_w, bed_cat * final_gain)
    stems = {
        "narration-stem.wav": hashlib.sha256(
            narr_stem_w.read_bytes()).hexdigest(),
        "bed-stem.wav": hashlib.sha256(
            bed_stem_w.read_bytes()).hexdigest(),
        "bed_gain_db": round(gain_db, 2)}
    print("stems:", stems, flush=True)
    sha = hashlib.sha256(mastered_w.read_bytes()).hexdigest()
    rec = {"mix": "mix-mastered.wav", "sha256": sha,
           "duration_s": EPISODE_S, "narration_sha256": digest,
           "bed": f"{MUSIC_PICK['track_name']} "
                  f"({MUSIC_PICK['track_file']}, frozen bank), "
                  "offset +0.80 s"
                  + (f", then next rotation track "
                     f"{NEXT_PICK['name']} ({NEXT_PICK['file']}) "
                     "crossfaded in over the picked track last 2 s "
                     "(owner full-coverage rule from E21)"
                     if need_next else
                     f"; picked track {picked_dur:.2f} s covers "
                     "the whole episode, next rotation track "
                     f"{NEXT_PICK['name']} not needed"),
           "picked_track_duration_s": round(picked_dur, 2),
           "next_track": NEXT_PICK if need_next else None,
           "rotation_next_unused": None if need_next else NEXT_PICK,
           "music_pick": MUSIC_PICK,
           "leveling": leveling, "iterations": iterations,
           "stems": stems, "seam_bridge": "bed +6dB swell over seam 260.76-262.36 duck by 264.0; part2 loudness matched -0.24dB + gentle comp in narration master", "rel_target_db": REL_V3_DB, "loudnorm_target_lufs":
           LOUDNORM_TARGET}
    (WORK / "mix-record.json").write_text(json.dumps(rec, indent=1))
    print("mix mastered:", sha)


if __name__ == "__main__":
    main()
