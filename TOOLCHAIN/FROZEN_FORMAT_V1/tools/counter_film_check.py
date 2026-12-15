#!/usr/bin/env python3
"""Counter animation proven on rendered film frames (owner
2026-12-15: prior fixes checked code/shotlist, not the film,
and a held 0 jumping to final shipped repeatedly).

For every anchored count, OCR the FILM at 30/55/80% of each
anchor leg. A counting number shows a value strictly between
the anchors; a held value shows the start anchor throughout.
Exit 1 if any leg shows no intermediate value.

Usage: counter_film_check.py FILM SHOTLIST MANIFEST
"""
import json, re, subprocess, sys, tempfile
from pathlib import Path

def ocr_numbers(film, t, tmp, bbox=None):
    png = Path(tmp) / "f.png"
    if bbox:
        crop = (f"crop={int(bbox['w'])}:{int(bbox['h'])}:"
                f"{int(bbox['x'])}:{int(bbox['y'])},scale=960:-1")
    else:
        crop = "crop=iw*0.6:ih*0.5:iw*0.2:ih*0.25,scale=1152:-1"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss",
                    f"{t:.3f}", "-i", str(film), "-frames:v", "1",
                    "-vf", crop, str(png)],
                   check=True, capture_output=True)
    r = subprocess.run(["tesseract", str(png), "stdout",
                        "--psm", "11"], capture_output=True,
                       text=True)
    nums = []
    for tok in re.findall(r"[0-9oO]+(?:[.,][0-9]+)?", r.stdout):
        tok = tok.replace("o", "0").replace("O", "0")
        try:
            nums.append(float(tok.replace(",", "")))
        except ValueError:
            pass
    return nums

def main():
    film = sys.argv[1]
    shotlist = json.loads(Path(sys.argv[2]).read_text())
    manifest = json.loads(Path(sys.argv[3]).read_text()) \
        if len(sys.argv) > 3 else {"shots": []}
    bboxes = {}
    for ms in manifest.get("shots", []):
        for e in ms.get("elements", []):
            if str(e.get("id", "")).endswith(":value"):
                bboxes[ms["shot_id"]] = e.get("bbox")
    fails, checked = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        for s in shotlist["shots"]:
            v = (s.get("props") or {}).get("value") or {}
            anchors = v.get("anchors") or []
            for i in range(1, len(anchors)):
                a0, a1 = anchors[i - 1], anchors[i]
                if a0["value"] == a1["value"]:
                    continue
                checked += 1
                lo, hi = sorted((a0["value"], a1["value"]))
                span = a1["at"] - a0["at"]
                seen = []
                for f in (0.3, 0.55, 0.8):
                    t = s["start"] + a0["at"] + span * f
                    seen.append(ocr_numbers(film, t, tmp, bboxes.get(s['shot_id'])))
                between = [n for nums in seen for n in nums
                           if lo + 0.02 * (hi - lo) < n
                           < hi - 0.02 * (hi - lo)]
                if between:
                    print(f"OK {s['shot_id']} "
                          f"{a0['value']}->{a1['value']} "
                          f"intermediates {between[:4]}")
                else:
                    fails.append(
                        f"{s['shot_id']}: counter "
                        f"{a0['value']}->{a1['value']} shows no "
                        f"intermediate value on film "
                        f"(OCR {seen}) — held then jumps")
    print(f"counter_film_check: {checked} legs, "
          f"{len(fails)} held")
    for f in fails:
        print("FAIL", f)
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
