#!/usr/bin/env python3
"""Small-speaker music check — Frozen Format pilot iteration -03.

WHY THIS GATE EXISTS: the -01/-02 music bed measured fine on meters
(final-file gap RMS -24 dBFS) and an AI reviewer analysing the digital
signal heard it, yet the owner heard NOTHING on his speakers — three
times. Root cause (measured): the in-house pad's energy sat below
180 Hz (98.5% of the raw bed's energy < 100 Hz); laptop/phone
speakers cannot reproduce that band, so the music physically never
reached his ears. Full-band meters are spectrum-blind; this gate is
not. It simulates a small-speaker playback chain on the MIX STEMS and
measures whether the bed is actually present in narration gaps there.

Simulation chain (per the vetted external consultation recorded in
docs/FROZEN_FORMAT_V1.md): mono sum, double high-pass at 250 Hz
(24 dB/oct total), presence EQ +3 dB @ 2.5 kHz, low-pass 11 kHz.

PASS criteria (ALL must hold):
  * band loss (bed RMS after the chain vs before, dB) >= -6 dB
  * mono-sum loss >= -3 dB (0 dB by construction for a mono pipeline)
  * L/R correlation > +0.3 (1.0 by construction for mono)
  * APPROVED RATIO (iteration -04, replaces the -12 dB gap-presence
    level criterion): the bed-to-narration relationship — pooled
    bed RMS over narration-inactive 50 ms windows minus pooled
    narration RMS over active windows (active = narration window
    >= -50 dBFS) — must sit within gates.music_ratio_tolerance_db
    of gates.music_approved_gap_rel_db in the deliverable spec
    (src/deliverable-spec.json, read via --spec). That
    constant is the relationship the owner APPROVED by ear on
    music test v3 (real EBB track; measured on the test's
    decomposed components). The -03 level thresholds were reasoned
    starting points; the owner's ear calibration on v3 superseded
    them, so the gate now checks the approved ratio instead of an
    invented level. The spectral criteria above stay: a real track
    passes them by nature, a sub-bass bed still cannot. The ratio
    is measured on the RAW STEMS by default; with --mix <finished
    file> it is measured on the delivered mix instead (the loudness
    stage is part of the mix and shifts the pooled ratio — see the
    ratio section in the code), which is the binding form.
    The bed's fade windows (head fade-in, rotation crossfades,
    tail fade-out; music_bed.build_bed records them as
    fade_windows, passed with --bed-record) are excluded from
    both pooled terms; without a record the head/tail fade
    lengths from music_bed are excluded. The approved
    constant is unchanged.
  * recovery: in >= 90% of gaps >= 0.7 s the bed reaches within 3 dB
    of its gap level <= 300 ms after speech offset (trivially true
    for a constant-gain bed; still binding if a follower returns)

Run on the -02 stems this check MUST FAIL (spectrum); on the -03
stems it MUST FAIL (ratio — the -03 follower targeted -9 dB, not
the then-approved -13.83 dB); on -04 it passed. The approved value
is now -21.0 dB (owner order 2026-12-24) — the spec is its one home.

Usage:
  small_speaker_check.py --narration NARR.wav --bed BED.wav [--label X]
Both stems must be the exact tracks that were mixed (the bed stem
as mixed — follower-ridden in -03, constant-gain since -04), same
length, any sample rate (ffmpeg normalizes to 48 kHz mono/stereo
PCM for measurement).
Exit 0 = PASS, 1 = FAIL.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

SR = 48000
WIN = int(0.05 * SR)  # 50 ms measurement windows


def load_wav(path: Path, workdir: Path, name: str, filt: str | None) -> np.ndarray:
    """Decode to float array shaped (n, ch) at 48 kHz via ffmpeg."""
    out = workdir / f"{name}.wav"
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(path)]
    if filt:
        cmd += ["-af", filt]
    cmd += ["-ar", str(SR), "-c:a", "pcm_s16le", str(out)]
    subprocess.run(cmd, check=True, stdin=subprocess.DEVNULL)
    import wave
    with wave.open(str(out), "rb") as w:
        ch = w.getnchannels()
        n = w.getnframes()
        raw = w.readframes(n)
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    return a.reshape(-1, ch)


def rms_db(x: np.ndarray) -> float:
    if x.size == 0:
        return float("-inf")
    r = float(np.sqrt(np.mean(x ** 2)))
    return 20 * np.log10(r) if r > 0 else float("-inf")


def win_rms_db(x: np.ndarray) -> np.ndarray:
    n = len(x) // WIN
    if n == 0:
        return np.array([])
    a = x[: n * WIN].reshape(n, WIN)
    r = np.sqrt(np.mean(a ** 2, axis=1))
    return np.where(r > 0, 20 * np.log10(np.maximum(r, 1e-12)), -240.0)


def fade_keep_mask(n_windows: int, windows_s) -> np.ndarray:
    """True for every 50 ms measurement window that lies
    wholly outside the bed's fade windows ([start_s, end_s]
    pairs: head fade-in, crossfades, tail fade-out). The
    approved ratio is a BODY relationship; a fade window
    would pull the pooled bed term down by construction."""
    keep = np.ones(n_windows, dtype=bool)
    step = WIN / SR
    for a, b in windows_s:
        lo = max(0, int(np.floor(float(a) / step)))
        hi = min(n_windows, int(np.ceil(float(b) / step)))
        if hi > lo:
            keep[lo:hi] = False
    return keep


def fade_windows_for(args, duration_s: float) -> list:
    """The bed's fade windows: the bed record's own list
    when --bed-record names it (music_bed.build_bed records
    `fade_windows`), else the head fade-in and tail fade-out
    lengths (defaults: music_bed's FADE_IN_S / FADE_OUT_S;
    0 disables an edge)."""
    if args.bed_record:
        record = json.loads(Path(args.bed_record).read_text(
            encoding="utf-8"))
        wins = record.get("fade_windows")
        if not isinstance(wins, list):
            raise ValueError("bed record carries no fade_windows")
        return [[float(a), float(b)] for a, b in wins]
    wins = []
    if args.exclude_head_s > 0:
        wins.append([0.0, float(args.exclude_head_s)])
    if args.exclude_tail_s > 0:
        wins.append([max(0.0, duration_s - float(args.exclude_tail_s)),
                     duration_s])
    return wins


def _edge_defaults():
    """music_bed's fade lengths (one home for the edges)."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import music_bed
        return float(music_bed.FADE_IN_S), float(music_bed.FADE_OUT_S)
    except Exception:  # pragma: no cover - sibling always present
        return 0.0, 0.0


def main() -> int:
    head_default, tail_default = _edge_defaults()
    ap = argparse.ArgumentParser()
    ap.add_argument("--narration", required=True)
    ap.add_argument("--bed", required=True)
    ap.add_argument("--mix", help="finished mix file; when given, the approved-ratio "
                                  "criterion is measured on it (see the ratio section)")
    ap.add_argument("--label", default="mix")
    ap.add_argument("--json-out")
    ap.add_argument("--spec", default=str(
        Path(__file__).resolve().parent.parent / "src"
        / "deliverable-spec.json"),
        help="deliverable spec carrying the music pair "
             "(default: the sibling spec, as the rest of "
             "the check family)")
    ap.add_argument("--bed-record", help="music_bed build record "
                    "(JSON with fade_windows); its fade-in, "
                    "crossfade and fade-out windows are excluded "
                    "from the approved-ratio measurement")
    ap.add_argument("--exclude-head-s", type=float, default=head_default,
                    help="without --bed-record: head fade-in length "
                         "excluded from the ratio (default: music_bed "
                         "FADE_IN_S; 0 disables)")
    ap.add_argument("--exclude-tail-s", type=float, default=tail_default,
                    help="without --bed-record: tail fade-out length "
                         "excluded from the ratio (default: music_bed "
                         "FADE_OUT_S; 0 disables)")
    args = ap.parse_args()

    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        narr = load_wav(Path(args.narration), work, "narr", None)
        bed = load_wav(Path(args.bed), work, "bed", None)
        chain = "highpass=f=250,highpass=f=250,equalizer=f=2500:width_type=o:width=1:g=3,lowpass=f=11000"
        bed_sim = load_wav(Path(args.bed), work, "bedsim", chain)
        narr_sim = load_wav(Path(args.narration), work, "narrsim", chain)
        mix_arr = load_wav(Path(args.mix), work, "mix", None) if args.mix else None

    # --- channel metrics on the raw bed ---
    if bed.shape[1] >= 2:
        l, r = bed[:, 0], bed[:, 1]
        mono = (l + r) / 2.0
        mono_loss = rms_db(mono) - rms_db(bed)
        denom = float(np.sqrt(np.mean(l ** 2) * np.mean(r ** 2)))
        corr = float(np.mean(l * r) / denom) if denom > 0 else 1.0
    else:
        mono_loss = 0.0
        corr = 1.0
    bed_mono = bed.mean(axis=1)
    bed_sim_mono = bed_sim.mean(axis=1)
    narr_mono = narr.mean(axis=1)
    narr_sim_mono = narr_sim.mean(axis=1)
    band_loss = rms_db(bed_sim_mono) - rms_db(bed_mono)

    # --- gap analysis on the simulated stems ---
    narr_w = win_rms_db(narr_sim_mono)
    bed_w = win_rms_db(bed_sim_mono)
    active = narr_w >= -38.0
    narr_level = float(np.median(narr_w[active])) if active.any() else float("nan")
    # gaps: runs of inactive windows >= 0.7 s
    gaps = []
    i = 0
    while i < len(active):
        if not active[i]:
            j = i
            while j < len(active) and not active[j]:
                j += 1
            if (j - i) * 0.05 >= 0.7:
                gaps.append((i, j))
            i = j
        else:
            i += 1
    gap_stats = []
    for (a, b) in gaps:
        skip = 3  # first 150 ms: forward masking
        seg = bed_w[a + skip:b]
        if seg.size == 0:
            continue
        level = float(np.median(seg))
        # recovery: first window reaching within 3 dB of the gap level
        rec = None
        for k in range(a, b):
            if bed_w[k] >= level - 3.0:
                rec = (k - a) * 0.05
                break
        gap_stats.append({"start_s": round(a * 0.05, 2),
                          "dur_s": round((b - a) * 0.05, 2),
                          "bed_db_rel": round(level - narr_level, 2),
                          "recovery_s": None if rec is None else round(rec, 3)})
    rels = [g["bed_db_rel"] for g in gap_stats]
    recs = [g["recovery_s"] for g in gap_stats if g["recovery_s"] is not None]
    frac_recovered = (sum(1 for x in recs if x <= 0.300) / len(gap_stats)) if gap_stats else 0.0

    # --- approved ratio (iteration -04) ---
    # v2.11 Batch 13 (W5): the music pair lives in the ONE
    # deliverable spec now (OQ-10: tolerance 1.0 dB).
    # Batch 14: read from --spec like the sibling tools;
    # a spec that cannot be loaded fails the check
    # closed, it never falls back silently.
    try:
        sys.path.insert(0, str(Path(__file__).resolve()
                               .parent))
        import deliverable_spec
        _spec = deliverable_spec.load_spec(args.spec)
        approved_rel = float(_spec["music"]
                             ["approved_gap_rel_db"])
        ratio_tol = float(_spec["music"]
                          ["ratio_tolerance_db"])
    except Exception as e:
        print(f"SMALL-SPEAKER CHECK [{args.label}]: FAIL "
              f"— spec load failed ({e}); failing closed")
        return 1
    narr_w_raw = win_rms_db(narr_mono)
    bed_w_raw = win_rms_db(bed_mono)
    act_raw = narr_w_raw >= -50.0
    # Phase 2 section 5: the bed's fade windows (head fade-in,
    # rotation crossfades, tail fade-out) are excluded from
    # BOTH pooled terms, so the approved constant above is
    # judged on the bed's body exactly as it was approved
    # (music test v3 had no fades). The constant itself is
    # unchanged.
    try:
        fades = fade_windows_for(args, len(bed_mono) / SR)
    except Exception as e:
        print(f"SMALL-SPEAKER CHECK [{args.label}]: FAIL "
              f"— bed record unreadable ({e}); failing closed")
        return 1
    keep = fade_keep_mask(min(len(narr_w_raw), len(bed_w_raw)), fades)
    k0 = len(keep)
    act_raw = act_raw[:k0]
    narr_w_raw, bed_w_raw = narr_w_raw[:k0], bed_w_raw[:k0]
    pooled = lambda w, m: float(10 * np.log10(np.mean(10 ** (w[m] / 10.0))))
    inact_raw = (~act_raw) & keep
    act_kept = act_raw & keep
    if act_kept.any() and inact_raw.any():
        rel_raw = pooled(bed_w_raw, inact_raw) - pooled(narr_w_raw, act_kept)
    else:
        rel_raw = float("nan")
    # The ratio is a property of the DELIVERED mix: the loudness
    # stage is part of the mix, and per-segment or dynamic loudness
    # processing shifts the pooled ratio by decibels (measured
    # +3.28 dB on the first -04 build). When --mix names the finished
    # file, the binding ratio is measured THERE (activity windows
    # from the narration stem, time-aligned; on the mix the active
    # term is the mix itself, whose bed contribution is ~0.2 dB at
    # this ratio); the stem ratio is still reported.
    rel_mix = None
    if mix_arr is not None:
        mix_mono = mix_arr.mean(axis=1)
        mix_w_raw = win_rms_db(mix_mono)
        k = min(len(mix_w_raw), len(narr_w_raw))
        if act_kept[:k].any() and inact_raw[:k].any():
            rel_mix = pooled(mix_w_raw[:k], inact_raw[:k]) - pooled(mix_w_raw[:k], act_kept[:k])
    rel_binding = rel_mix if rel_mix is not None else rel_raw
    ratio_ok = bool(rel_binding == rel_binding and abs(rel_binding - approved_rel) <= ratio_tol)

    # H8(4) (Batch 15): the secondary criteria are verdict
    # values — they live in the spec's small_speaker group.
    # Batch 16 (Class P): the code defaults and the
    # try/except that swallowed a failed load are DELETED
    # (the mutation sweep proved a spec missing the group
    # was silently judged by the code copy). The spec was
    # already loaded above for the music group — a load
    # failure there fails the run closed — and the shared
    # loader requires the small_speaker group and every
    # key, so these reads are direct.
    _ss = _spec["small_speaker"]
    bl_min = float(_ss["band_loss_min_db"])
    mono_min = float(_ss["mono_sum_loss_min_db"])
    corr_min = float(_ss["lr_correlation_min"])
    rec_min = float(_ss["recovery_frac_min"])
    checks = {
        f"band_loss_db >= {bl_min:g}": round(band_loss, 2),
        f"mono_sum_loss_db >= {mono_min:g}": round(mono_loss, 2),
        f"lr_correlation > {corr_min:g}": round(corr, 3),
        "gaps_>=0.7s": len(gap_stats),
        f"approved_ratio rel (approved {approved_rel} +/- {ratio_tol})": round(rel_binding, 2),
        f"frac_gaps_recovery <= 300 ms >= {rec_min:g}": round(frac_recovered, 3),
    }
    ok = bool(band_loss >= bl_min and mono_loss >= mono_min and corr > corr_min
              and ratio_ok and frac_recovered >= rec_min and len(gap_stats) > 0)
    report = {"label": args.label, "pass": ok, "checks": checks,
              "narration_level_db_sim": round(narr_level, 2),
              "approved_ratio_rel_db_raw": round(rel_raw, 2),
              "approved_ratio_rel_db_mix": None if rel_mix is None else round(rel_mix, 2),
              "ratio_excluded_fade_windows_s": fades,
              "gap_median_bed_db_rel": round(float(np.median(rels)), 2) if rels else None,
              "gaps": gap_stats}
    print(json.dumps(report, indent=1))
    print(f"SMALL-SPEAKER CHECK [{args.label}]: {'PASS' if ok else 'FAIL'}")
    if args.json_out:
        Path(args.json_out).write_bytes((json.dumps(report, indent=1)).encode("utf-8"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
