#!/usr/bin/env python3
"""E1 v2 seam fix: pitch/EQ-matched part2 (voice-part2-matched.wav, rubberband
pitch=1.030 formant=preserved + EQ + limiter, duration preserved), loudness
trim to part1 LUFS, narration rebuild with tail pad 1.0->2.75s (total
559.09->560.84s), EBB bed rebuilt, sidechain-style ducking envelope from
narration (gentle overall + extra -3dB in swell sections), bed tail fade,
master limiter+loudnorm, bed gain iterated for REL -13.83 on delivered mix."""
import json, pathlib, subprocess, sys
import numpy as np
from scipy.io import wavfile

root = pathlib.Path(__file__).resolve().parent.parent
A = root / "audio"
P1_DUR, P2_DUR, BRIDGE, TAIL = 280.13, 275.46, 2.5, 2.75
TOTAL = P1_DUR + BRIDGE + P2_DUR + TAIL          # 560.84
SWELLS = [(182.0, 213.0), (390.0, 405.0), (490.0, 545.0)]  # 3:02-3:33, 6:30-6:45, 8:10-9:05
SEAM_TRIM_DB = -0.12                              # matched LUFS -18.39 -> -18.51 = part1

def run(cmd):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True)

# --- narration.wav mono 48k
run(["ffmpeg", "-y", "-v", "error",
     "-i", A / "voice-part1-trim.wav", "-i", A / "voice-part2-matched.wav",
     "-filter_complex",
     "[0:a]aresample=48000,aformat=sample_fmts=s16:channel_layouts=mono[p1];"
     f"[1:a]aresample=48000,volume={SEAM_TRIM_DB}dB,aformat=sample_fmts=s16:channel_layouts=mono[p2];"
     f"anullsrc=r=48000:cl=mono,atrim=0:{BRIDGE}[gap];"
     f"anullsrc=r=48000:cl=mono,atrim=0:{TAIL}[tail];"
     "[p1][gap][p2][tail]concat=n=4:v=0:a=1[out]",
     "-map", "[out]", "-c:a", "pcm_s16le", A / "narration.wav"])

# --- music bed (EBB only, filtered bank) at new duration
run([sys.executable,
     root / "repo/TOOLCHAIN/FROZEN_FORMAT_V1/tools/music_bed.py",
     "--episode", "E01", "--bank", A / "music-bank-filtered", "--no-fetch",
     "--build-bed", A / "bed.wav", "--duration", f"{TOTAL:.2f}",
     "--out", A / "bed-record.json"])
bed_rec = json.loads((A / "bed-record.json").read_text())
assert "Hostile" not in json.dumps(bed_rec) and "CAVERNS" not in json.dumps(bed_rec)
assert "EBB" in json.dumps(bed_rec)

def load_mono48(path, pan=False):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path)]
    if pan:
        cmd += ["-af", "pan=mono|c0=0.5*c0+0.5*c1"]
    raw = subprocess.check_output(cmd + ["-ac", "1", "-ar", "48000", "-f", "f32le", "-"])
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)

narr = load_mono48(A / "narration.wav")
bed = load_mono48(A / "bed.wav", pan=True)
n = min(len(narr), len(bed))
narr, bed = narr[:n], bed[:n]
sr = 48000

# --- sidechain duck envelope (block RMS follower, 5ms blocks)
blk = 240
nb = n // blk
env_db = 20*np.log10(np.sqrt(np.mean(
    narr[:nb*blk].reshape(nb, blk)**2, axis=1)) + 1e-9)
# target GR: thresh -30 dBFS, slope 0.25, cap 3.0 dB (voice median ~-20 -> 2.5 dB)
gr_target = np.clip((env_db + 30.0) * 0.25, 0.0, 3.0)
# smooth: attack 15ms, release 220ms (one-pole per block)
gr = np.zeros(nb)
a_att = 1 - np.exp(-5/15); a_rel = 1 - np.exp(-5/220)
cur = 0.0
for i, t in enumerate(gr_target):
    cur += (a_att if t > cur else a_rel) * (t - cur)
    gr[i] = cur
# swell extra duck -3 dB, 2s cosine ramps
t_blk = (np.arange(nb) + 0.5) * blk / sr
swell_db = np.zeros(nb)
for s0, s1 in SWELLS:
    ramp = 2.0
    up = np.clip((t_blk - (s0 - ramp)) / ramp, 0, 1)
    dn = np.clip(((s1 + ramp) - t_blk) / ramp, 0, 1)
    shape = 0.5 - 0.5*np.cos(np.pi * np.minimum(up, dn))
    swell_db = np.minimum(swell_db, -3.0 * shape)
# tail fade: cosine to zero over final TAIL seconds (speech ends ~558.05)
fade_db = np.zeros(nb)
fade_start = TOTAL - TAIL
m = t_blk > fade_start
frac = np.clip((t_blk[m] - fade_start) / TAIL, 0, 1)
fade_gain = 0.5 + 0.5*np.cos(np.pi * frac)
gain_blk = 10 ** ((-gr + swell_db) / 20.0)
gain_blk[m] *= fade_gain
gain_samp = np.repeat(gain_blk, blk)
bed_ducked = bed[:nb*blk] * gain_samp
# pad to full length (<=5ms remainder, faded region)
if len(bed_ducked) < n:
    bed_ducked = np.pad(bed_ducked, (0, n - len(bed_ducked)))
wavfile.write(A / "bed-ducked.wav", sr,
              (np.clip(bed_ducked, -1, 1) * 32767).astype(np.int16))

active = env_db >= -50
duck_stats = {
    "duck_max_gr_db": round(float(gr.max()), 2),
    "duck_mean_gr_active_db": round(float(gr[active].mean()), 2),
    "duck_median_gr_active_db": round(float(np.median(gr[active])), 2),
    "duck_mean_gr_inactive_db": round(float(gr[~active].mean()), 2),
    "swell_sections_s": SWELLS, "swell_extra_db": -3.0,
    "tail_fade_start_s": fade_start, "tail_fade_dur_s": TAIL,
}
for s0, s1 in SWELLS:
    sel = active & (t_blk >= s0) & (t_blk <= s1)
    duck_stats[f"mean_total_duck_{int(s0)}_{int(s1)}_db"] = round(
        float((gr[sel] - swell_db[sel]).mean()), 2)
print(duck_stats)

def _windb(x, m):
    win = 2400
    return 20*np.log10(np.maximum(
        np.sqrt(np.mean(x[:m*win].reshape(m, win)**2, axis=1)), 1e-9))
def pooled_rel_mix(narr, mix):
    m = min(len(narr), len(mix)) // 2400
    ndb, mdb = _windb(narr, m), _windb(mix, m)
    act = ndb >= -50
    pool = lambda w, mask: 10*np.log10(np.mean(10**(w[mask]/10)))
    return pool(mdb, ~act) - pool(mdb, act)
def measure_lufs(path):
    meas = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path),
        "-af", "loudnorm=print_format=json", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    return json.loads(meas[meas.rindex("{"):meas.rindex("}")+1])

gain = -13.37
iterations = []
for it in range(1, 8):
    run(["ffmpeg", "-y", "-v", "error", "-i", A / "narration.wav",
         "-i", A / "bed-ducked.wav", "-filter_complex",
         f"[1:a]volume={gain:.2f}dB[bed];"
         "[0:a][bed]amix=inputs=2:duration=first:normalize=0,"
         "alimiter=limit=0.40:attack=1:release=50:level=false,"
         "loudnorm=I=-14.5:TP=-1.5:LRA=11,aresample=48000[a]",
         "-map", "[a]", "-ac", "1", "-ar", "48000",
         "-c:a", "pcm_s16le", A / "audio-master.wav"])
    mj = measure_lufs(A / "audio-master.wav")
    lufs, tp = float(mj["input_i"]), float(mj["input_tp"])
    mix = load_mono48(A / "audio-master.wav")
    rel = float(pooled_rel_mix(narr, mix))
    print(f"iter {it}: bed_gain {gain:.2f} LUFS {lufs:.2f} TP {tp:.2f} rel {rel:.2f}")
    iterations.append({"bed_gain_db": round(gain, 2), "lufs": lufs,
                       "tp_dbtp": tp, "rel_on_mix_db": round(rel, 2)})
    if abs(rel - (-13.83)) <= 0.15:
        break
    gain += (-13.83 - rel)

# bed stem as mixed (ducked + faded + final gain) for small_speaker_check
run(["ffmpeg", "-y", "-v", "error", "-i", A / "bed-ducked.wav",
     "-af", f"volume={gain:.2f}dB", "-ac", "1", "-ar", "48000",
     "-c:a", "pcm_s16le", A / "bed-mixed.wav"])
run(["ffmpeg", "-y", "-v", "error", "-i", A / "audio-master.wav",
     "-ac", "1", "-b:a", "64k", A / "review-audio.mp3"])

# cues: speech timing unchanged; regenerate with new total-end (last span only)
run([sys.executable, root / "repo/scripts/make_cues.py",
     "--map", A / "narration-map.csv",
     "--narration", root / "script/narration-locked.txt",
     "--asr-words", A / "asr-words.json",
     "--total-end", f"{TOTAL:.2f}", "--out-dir", A])

metrics = json.loads((A / "metrics.json").read_text())
metrics["seam_fix"] = {
    "date": "2026-12-24",
    "reviewer_claimed_seams": ["1:37", "4:42", "8:08", "9:05"],
    "actual_tts_join_s": 282.63,
    "part2_processing": ("ffmpeg rubberband tempo=1.0 pitch=1.030 formant=preserved "
        "pitchq=quality; lowshelf f=180 g=-1.8; equalizer f=1000 q=0.8 g=+1.0; "
        "highshelf f=5500 g=-1.0; pre volume=-2dB; alimiter limit=0.60; "
        "volume=+2.85dB; seam trim -0.12dB in narration build; "
        "file voice-part2-matched.wav, duration preserved 275.46s"),
    "pitch_factor": 1.030,
    "f0_before": {"part1_median_hz": 111.37, "part1_geomean_hz": 114.82,
                  "part2_median_hz": 108.28, "part2_geomean_hz": 110.99,
                  "note": "own autocorr measure; prior report 114.6 vs 110.6 median"},
    "f0_after_part2": {"median_hz": 113.02, "geomean_hz": 115.52,
                       "note": "frame-selection bias after processing; applied factor 1.030"},
    "centroid_mean_before_hz": {"part1": 1131.5, "part2": 1201.7},
    "centroid_mean_after_part2_hz": 1198.0,
    "band_share_pooled_db": {
        "bands": ["80-200","200-400","400-800","800-1600","1600-3200","3200-6400","6400-10000"],
        "part1": [-9.65,-4.92,-3.80,-9.23,-16.59,-22.67,-22.31],
        "part2_before": [-8.01,-4.41,-4.57,-10.06,-17.27,-22.01,-21.23],
        "part2_after": [-9.14,-4.59,-4.14,-9.46,-16.89,-22.74,-22.13]},
    "lufs_part1": -18.51, "lufs_part2_before": -18.55,
    "lufs_part2_matched_before_trim": -18.39, "seam_trim_db": SEAM_TRIM_DB,
    "lufs_part2_final": -18.51,
    "tail_pad_old_s": 1.0, "tail_pad_new_s": TAIL,
    "total_old_s": 559.09, "total_new_s": TOTAL,
    "duck": duck_stats,
    "mix_iterations": iterations,
    "bed_gain_db_final": round(gain, 2),
    "master_lufs": lufs, "master_tp_dbtp": tp,
    "rel_on_mix_db_final": round(rel, 2),
}
metrics.update({"tail_pad_s": TAIL, "total_s": TOTAL,
                "seam_gain_part2_db": SEAM_TRIM_DB,
                "bed_record": bed_rec, "bed_channels": 2,
                "master_lufs": lufs, "master_tp_dbtp": tp,
                "bed_gain_db_final": round(gain, 2),
                "rel_on_mix_db_final": round(rel, 2)})
(A / "metrics.json").write_text(json.dumps(metrics, indent=1))
print(json.dumps(metrics["seam_fix"], indent=1))
