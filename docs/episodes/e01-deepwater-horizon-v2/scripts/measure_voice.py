#!/usr/bin/env python3
"""Measure F0 (autocorr), spectral centroid, band energies, active RMS."""
import json, subprocess, sys
import numpy as np

def load(path, sr=24000):
    raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(path),
        "-ac","1","-ar",str(sr),"-f","f32le","-"])
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64), sr

BANDS = [(80,200),(200,400),(400,800),(800,1600),(1600,3200),(3200,6400),(6400,10000)]

def measure(path):
    x, sr = load(path)
    win, hop = int(0.04*sr), int(0.02*sr)
    f0s, cents, band_e, rms_db = [], [], [], []
    window = np.hanning(win)
    freqs = np.fft.rfftfreq(win, 1/sr)
    for s in range(0, len(x)-win, hop):
        fr = x[s:s+win]
        rms = np.sqrt(np.mean(fr**2))
        db = 20*np.log10(rms+1e-12)
        if db < -45:
            continue
        rms_db.append(db)
        spec = np.abs(np.fft.rfft(fr*window))**2
        m = (freqs>=80)&(freqs<=10000)
        cents.append(float(np.sum(freqs[m]*spec[m])/np.sum(spec[m])))
        band_e.append([float(np.sum(spec[(freqs>=lo)&(freqs<hi)])) for lo,hi in BANDS])
        # autocorr F0 70-220 Hz, require strong periodicity + level
        if db < -38:
            continue
        f = fr - fr.mean()
        ac = np.correlate(f, f, "full")[win-1:]
        if ac[0] <= 0:
            continue
        ac = ac/ac[0]
        lo, hi = int(sr/220), int(sr/70)
        lag = lo + int(np.argmax(ac[lo:hi]))
        if ac[lag] > 0.55:
            # parabolic interpolation
            if 0 < lag < len(ac)-1:
                d = 0.5*(ac[lag-1]-ac[lag+1])/(ac[lag-1]-2*ac[lag]+ac[lag+1]+1e-12)
            else:
                d = 0.0
            v=sr/(lag+d)
            if 70<=v<=220: f0s.append(v)
    f0s, cents = np.array(f0s), np.array(cents)
    be = np.array(band_e); tot = be.sum(axis=1, keepdims=True)
    band_db = 10*np.log10(np.median(be/tot, axis=0))
    # pooled band share
    pooled = 10*np.log10(be.sum(axis=0)/be.sum())
    return {
        "dur_s": round(len(x)/sr,3),
        "f0_median_hz": round(float(np.median(f0s)),2),
        "f0_geomean_hz": round(float(np.exp(np.mean(np.log(f0s)))),2),
        "f0_p25_hz": round(float(np.percentile(f0s,25)),2),
        "f0_p75_hz": round(float(np.percentile(f0s,75)),2),
        "f0_frames": int(len(f0s)),
        "centroid_median_hz": round(float(np.median(cents)),1),
        "centroid_mean_hz": round(float(np.mean(cents)),1),
        "active_rms_median_db": round(float(np.median(rms_db)),2),
        "bands_hz": [f"{lo}-{hi}" for lo,hi in BANDS],
        "band_share_median_db": [round(float(v),2) for v in band_db],
        "band_share_pooled_db": [round(float(v),2) for v in pooled],
        "peak": round(float(np.max(np.abs(x))),4),
    }

if __name__ == "__main__":
    out = {p: measure(p) for p in sys.argv[1:]}
    print(json.dumps(out, indent=1))
