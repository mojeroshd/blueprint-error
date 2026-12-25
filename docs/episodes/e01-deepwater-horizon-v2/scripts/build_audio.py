#!/usr/bin/env python3
"""E1 v2 audio build: join trimmed parts (prompt-leak heads + tail burst
removed in trim step), 2.5s bridge, words/cues, WER, EBB bed, mix iterate
REL -13.83 on delivered mix, loudnorm -14.5 LUFS."""
import csv, difflib, json, pathlib, re, subprocess, sys
import numpy as np

root = pathlib.Path(__file__).resolve().parent.parent
A = root / "audio"
P1_START, P2_START = 10.50, 9.80      # raw->trim cut points (in silence)
P1_DUR, P2_DUR, BRIDGE, TAIL = 280.13, 275.46, 2.5, 1.0
TOTAL = P1_DUR + BRIDGE + P2_DUR + TAIL
P2_OFFSET = P1_DUR + BRIDGE - P2_START
metrics = {"bridge_s": BRIDGE, "tail_pad_s": TAIL, "total_s": TOTAL,
           "part1_trim_dur_s": P1_DUR, "part2_trim_dur_s": P2_DUR,
           "part2_offset_s": P1_DUR + BRIDGE, "seam_gain_part2_db": -0.10}

def run(cmd):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True)

# --- narration.wav mono 48k: part1 + 2.5s silence + part2(-0.10dB) + 1s tail
run(["ffmpeg", "-y", "-v", "error",
     "-i", A / "voice-part1-trim.wav", "-i", A / "voice-part2-trim.wav",
     "-filter_complex",
     "[0:a]aresample=48000,aformat=sample_fmts=s16:channel_layouts=mono[p1];"
     "[1:a]aresample=48000,volume=-0.10dB,aformat=sample_fmts=s16:channel_layouts=mono[p2];"
     f"anullsrc=r=48000:cl=mono,atrim=0:{BRIDGE}[gap];"
     f"anullsrc=r=48000:cl=mono,atrim=0:{TAIL}[tail];"
     "[p1][gap][p2][tail]concat=n=4:v=0:a=1[out]",
     "-map", "[out]", "-c:a", "pcm_s16le", A / "narration.wav"])

# --- words with offsets (drop 20 prompt-leak words per part)
words = []
for i, off in ((1, -P1_START), (2, P2_OFFSET)):
    d = json.loads((A / f"align-part{i}.json").read_text())
    leak = d["words"][:20]
    metrics[f"part{i}_prompt_leak_words"] = " ".join(w["word"] for w in leak)
    for w in d["words"][20:]:
        words.append({"word": w["word"],
                      "start": round(max(0.0, w["start"] + off), 3),
                      "end": round(max(0.0, w["end"] + off), 3), "part": i})
(A / "asr-words.json").write_text(json.dumps({"words": words}, indent=1))
(A / "words.json").write_text(json.dumps(words, indent=1))
metrics["asr_words_after_leak_trim"] = len(words)
metrics["first_words"] = " ".join(w["word"] for w in words[:12])
metrics["last_words"] = " ".join(w["word"] for w in words[-12:])
metrics["seam_last_part1_word"] = [w for w in words if w["part"] == 1][-1]
metrics["seam_first_part2_word"] = [w for w in words if w["part"] == 2][0]

# --- narration map (117 sentences, beat=chapter from shotlist plan)
text = (root / "script/narration-locked.txt").read_text()
paras = [p.strip() for p in text.split("\n\n") if p.strip()]
plan = json.loads((root / "shotlist-plan.json").read_text())
beat = {}
for s in plan["shots"]:
    for cid in s["narration"]["cue_ids"]:
        beat.setdefault(cid, s.get("chapter", ""))
rows, n = [], 0
for pi, p in enumerate(paras, 1):
    for s in re.split(r"(?<=[.?!])\s+(?=[A-Z0-9\"'])", p):
        n += 1
        rows.append({"sentence_id": f"S{n:03d}", "sentence": s,
                     "paragraph_id": pi, "beat_id": beat.get(f"S{n:03d}", "")})
with open(A / "narration-map.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
metrics["sentences"] = n
run([sys.executable, root / "repo/scripts/make_cues.py",
     "--map", A / "narration-map.csv",
     "--narration", root / "script/narration-locked.txt",
     "--asr-words", A / "asr-words.json",
     "--total-end", f"{TOTAL:.2f}", "--out-dir", A])

# --- WER / coverage vs locked script
NUM = {"9": "nine", "11": "eleven", "17": "seventeen", "20": "twenty",
       "24": "twenty four", "27": "twenty seven", "87": "eighty seven"}
def norm(t, equiv=False):
    t = t.lower().replace("’", "'").replace("-", " ")
    toks = re.sub(r"[^a-z0-9' ]", " ", t).split()
    if equiv:
        joined = " ".join(toks)
        joined = (joined.replace("1 400", "fourteen hundred")
                  .replace("9 31", "nine thirty one")
                  .replace("9 49", "nine forty nine")
                  .replace("drill pipe", "drillpipe")
                  .replace("dead man", "deadman")
                  .replace("canceled", "cancelled"))
        toks = []
        for tok in joined.split():
            toks += NUM.get(tok, tok).split()
    return toks
script_toks = norm(text)
asr_toks = [t for w in words for t in norm(w["word"])]
def wer(ref, hyp):
    # Levenshtein DP with S/D/I backtrace counts
    R, H = len(ref), len(hyp)
    dp = [[0] * (H + 1) for _ in range(R + 1)]
    for i in range(R + 1): dp[i][0] = i
    for j in range(H + 1): dp[0][j] = j
    for i in range(1, R + 1):
        ri, dpi, dpim = ref[i - 1], dp[i], dp[i - 1]
        for j in range(1, H + 1):
            dpi[j] = min(dpim[j - 1] + (ri != hyp[j - 1]), dpim[j] + 1, dpi[j - 1] + 1)
    i, j, S, D, I, diffs = R, H, 0, 0, 0, []
    while i or j:
        if i and j and dp[i][j] == dp[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]):
            if ref[i - 1] != hyp[j - 1]:
                S += 1; diffs.append((ref[i - 1], hyp[j - 1]))
            i -= 1; j -= 1
        elif i and dp[i][j] == dp[i - 1][j] + 1:
            D += 1; diffs.append((ref[i - 1], "∅")); i -= 1
        else:
            I += 1; diffs.append(("∅", hyp[j - 1])); j -= 1
    return S, D, I, diffs[::-1]
for label, equiv in (("raw_norm", False), ("equiv", True)):
    ref = norm(text, equiv)
    hyp = norm(" ".join(w["word"] for w in words), equiv)
    S, D, I, diffs = wer(ref, hyp)
    metrics[f"wer_{label}"] = {
        "ref_tokens": len(ref), "hyp_tokens": len(hyp), "S": S, "D": D, "I": I,
        "wer_pct": round(100 * (S + D + I) / len(ref), 2),
        "coverage_pct": round(100 * (len(ref) - S - D) / len(ref), 2),
        "diffs": [f"{a}->{b}" for a, b in diffs]}
    print(label, metrics[f"wer_{label}"])

# --- music bed via repo tool, filtered bank, EBB only (558s < 880s track)
run([sys.executable,
     root / "repo/TOOLCHAIN/FROZEN_FORMAT_V1/tools/music_bed.py",
     "--episode", "E01", "--bank", A / "music-bank-filtered", "--no-fetch",
     "--build-bed", A / "bed.wav", "--duration", f"{TOTAL:.2f}",
     "--out", A / "bed-record.json"])
bed_rec = json.loads((A / "bed-record.json").read_text())
metrics["bed_record"] = bed_rec
assert "Hostile" not in json.dumps(bed_rec) and "CAVERNS" not in json.dumps(bed_rec)

def load_mono48(path, pan=False):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path)]
    if pan:  # match mix downmix exactly (ffmpeg -ac 1 adds ~+3dB vs pan avg)
        cmd += ["-af", "pan=mono|c0=0.5*c0+0.5*c1"]
    raw = subprocess.check_output(cmd + ["-ac", "1", "-ar", "48000",
                                         "-f", "f32le", "-"])
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)
def _windb(x, m):
    win = 2400
    return 20 * np.log10(np.maximum(
        np.sqrt(np.mean(x[:m * win].reshape(m, win) ** 2, axis=1)), 1e-9))
def pooled_rel(narr, bed):
    """Stem ratio: bed inactive vs narration active (initial gain only)."""
    m = min(len(narr), len(bed)) // 2400
    ndb, bdb = _windb(narr, m), _windb(bed, m)
    act = ndb >= -50
    pool = lambda w, mask: 10 * np.log10(np.mean(10 ** (w[mask] / 10)))
    return pool(bdb, ~act) - pool(ndb, act)
def pooled_rel_mix(narr, mix):
    """Binding ratio per small_speaker_check --mix: mix inactive vs mix
    active, activity windows from narration stem."""
    m = min(len(narr), len(mix)) // 2400
    ndb, mdb = _windb(narr, m), _windb(mix, m)
    act = ndb >= -50
    pool = lambda w, mask: 10 * np.log10(np.mean(10 ** (w[mask] / 10)))
    return pool(mdb, ~act) - pool(mdb, act)

narr = load_mono48(A / "narration.wav")
bed = load_mono48(A / "bed.wav", pan=True)
rel0 = pooled_rel(narr, bed)
gain = -13.83 - rel0
print(f"bed raw pooled rel {rel0:.2f} dB -> initial gain {gain:.2f} dB")
bed_ch = int(subprocess.check_output(
    ["ffprobe", "-v", "error", "-select_streams", "a:0",
     "-show_entries", "stream=channels", "-of", "csv=p=0", str(A / "bed.wav")]))
metrics["bed_channels"] = bed_ch
pan = "pan=mono|c0=0.5*c0+0.5*c1," if bed_ch == 2 else ""
def measure_lufs(path):
    meas = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path),
         "-af", "loudnorm=print_format=json", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    return json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])

# Mastering: peak limiter (0.40) -> loudnorm I=-14.5 TP=-1.5.
# Plain loudnorm undershot to -16.4..-15.8 LUFS on this speech crest
# (TP ceiling); pre-limiting peaks lands ~-14.7 LUFS / TP -1.49.
# Bed gain iterated so REL on the delivered mix = -13.83.
for it in range(1, 7):
    run(["ffmpeg", "-y", "-v", "error", "-i", A / "narration.wav",
         "-i", A / "bed.wav", "-filter_complex",
         f"[1:a]{pan}volume={gain:.2f}dB[bed];"
         "[0:a][bed]amix=inputs=2:duration=first:normalize=0,"
         "alimiter=limit=0.40:attack=1:release=50:level=false,"
         "loudnorm=I=-14.5:TP=-1.5:LRA=11,aresample=48000[a]",
         "-map", "[a]", "-ac", "1", "-ar", "48000",
         "-c:a", "pcm_s16le", A / "audio-master.wav"])
    mj = measure_lufs(A / "audio-master.wav")
    lufs, tp = float(mj["input_i"]), float(mj["input_tp"])
    mix = load_mono48(A / "audio-master.wav")
    rel = pooled_rel_mix(narr, mix)
    print(f"iter {it}: bed_gain {gain:.2f} "
          f"LUFS {lufs:.2f} TP {tp:.2f} rel_on_mix {rel:.2f} dB")
    metrics.setdefault("mix_iterations", []).append(
        {"bed_gain_db": round(gain, 2),
         "lufs": lufs, "tp_dbtp": tp, "rel_on_mix_db": round(float(rel), 2)})
    if abs(rel - (-13.83)) <= 0.15:
        break
    gain += (-13.83 - rel)
metrics["master_lufs"] = lufs
metrics["master_tp_dbtp"] = tp
metrics["bed_gain_db_final"] = round(gain, 2)
metrics["rel_on_mix_db_final"] = round(float(rel), 2)

# bed stem as mixed (for small_speaker_check)
run(["ffmpeg", "-y", "-v", "error", "-i", A / "bed.wav",
     "-af", f"{pan}volume={gain:.2f}dB", "-ac", "1", "-ar", "48000",
     "-c:a", "pcm_s16le", A / "bed-mixed.wav"])
run(["ffmpeg", "-y", "-v", "error", "-i", A / "audio-master.wav",
     "-ac", "1", "-b:a", "64k", A / "review-audio.mp3"])
(A / "metrics.json").write_text(json.dumps(metrics, indent=1))
print(json.dumps(metrics, indent=1))
