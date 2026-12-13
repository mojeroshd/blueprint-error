#!/usr/bin/env python3
"""prep_parallax.py — split a backing photo into 2.5D depth layers (offline).

Scene-as-event capability 2 (motion prototype): a PhotoFull / PhotoCard /
KineticStatement / NumberCard backing can carry props.parallax
{layers:[{file, depth}], move}, and the renderer moves each layer by
(1 + PARALLAX_GAIN * depth) times the camera displacement (src/events.mjs).
This tool makes the layers, at asset-prep time, from the BAKED asset (so
every layer carries the same grade):

  L0 (depth 0)  the plate behind the subject: the subject region filled by
                inpainting (OpenCV Telea on a dilated mask), opaque RGB;
  L1 (depth 1)  the subject: RGBA, alpha = the subject mask, feathered;
  L2 (depth 2)  optional near layer (--near-rect): RGBA of that region.

The subject mask is either SUPPLIED (--mask, a PNG whose white is the
subject — the only route for an owner-approved hand mask) or computed by
OpenCV GrabCut, seeded with --rect X0,Y0,X1,Y1 (asset fractions) or, when
a face box is given (--face, the pool record's face), with a person rect
derived from it (the face widened 1.6x each side and run to the bottom).
Every layer keeps the source's exact pixel size, so the renderer's
cover-fit maps all layers identically. A sidecar <stem>.parallax.json
records the method, seed rect, mask coverage and each file's sha256 — the
mask is data the gate can audit, never a silent guess. A mask covering
< 2% or > 70% of the frame is refused (exit 3): GrabCut has failed or the
picture has no separable subject; supply a mask or keep the flat camera.

Usage:
  prep_parallax.py IMG.jpg --out DIR (--rect X0,Y0,X1,Y1 | --face X0,Y0,X1,Y1 | --mask M.png)
                   [--near-rect X0,Y0,X1,Y1] [--iters 5] [--feather 6]
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np

WORK_LONG_EDGE = 900  # GrabCut runs on a downscaled copy; mask is upsampled


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def frac_rect(s, w, h):
    x0, y0, x1, y1 = [float(v) for v in s.split(",")]
    if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
        raise SystemExit(f"bad rect {s}")
    return int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)


def person_rect_from_face(face, w, h):
    x0, y0, x1, y1 = [float(v) for v in face.split(",")]
    fw = x1 - x0
    rx0 = max(0.0, x0 - 1.6 * fw)
    rx1 = min(1.0, x1 + 1.6 * fw)
    ry0 = max(0.0, y0 - 0.35 * (y1 - y0))
    return int(rx0 * w), int(ry0 * h), int(rx1 * w), h - 1


def grabcut_mask(img, rect, iters):
    h, w = img.shape[:2]
    k = min(1.0, WORK_LONG_EDGE / max(w, h))
    small = cv2.resize(img, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA)
    r = tuple(int(v * k) for v in rect)
    r = (r[0], r[1], max(2, r[2] - r[0]), max(2, r[3] - r[1]))
    mask = np.zeros(small.shape[:2], np.uint8)
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)
    cv2.setRNGSeed(0)  # deterministic
    cv2.grabCut(small, mask, r, bgd, fgd, iters, cv2.GC_INIT_WITH_RECT)
    m = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    # keep the largest connected component (the subject), fill its holes
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    if n > 1:
        big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        m = np.where(lab == big, 255, 0).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--out", required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--rect")
    g.add_argument("--face")
    g.add_argument("--mask")
    ap.add_argument("--near-rect")
    ap.add_argument("--iters", type=int, default=5)
    ap.add_argument("--feather", type=int, default=6)
    a = ap.parse_args(argv)
    src = Path(a.image)
    img = cv2.imread(str(src), cv2.IMREAD_COLOR)
    if img is None:
        raise SystemExit(f"cannot read {src}")
    h, w = img.shape[:2]
    if a.mask:
        m = cv2.imread(a.mask, cv2.IMREAD_GRAYSCALE)
        if m is None or m.shape != (h, w):
            raise SystemExit("mask must be a grayscale PNG the size of the image")
        method, seed = "supplied-mask", a.mask
    else:
        rect = frac_rect(a.rect, w, h) if a.rect else person_rect_from_face(a.face, w, h)
        m = grabcut_mask(img, rect, a.iters)
        method, seed = "grabcut", [round(rect[0] / w, 4), round(rect[1] / h, 4), round(rect[2] / w, 4), round(rect[3] / h, 4)]
    hard = (m > 127).astype(np.uint8) * 255
    cover = float(hard.mean() / 255)
    if not (0.02 <= cover <= 0.70):
        print(f"REFUSED: subject mask covers {cover:.1%} of the frame (allowed 2-70%)", file=sys.stderr)
        return 3
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    stem = src.stem
    # L0: inpaint the (dilated) subject region so the plate has no ghost
    dil = cv2.dilate(hard, np.ones((25, 25), np.uint8))
    k = min(1.0, 1200 / max(w, h))
    sm = cv2.resize(img, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA)
    smm = cv2.resize(dil, (sm.shape[1], sm.shape[0]), interpolation=cv2.INTER_NEAREST)
    fill = cv2.inpaint(sm, smm, 9, cv2.INPAINT_TELEA)
    fill = cv2.resize(fill, (w, h), interpolation=cv2.INTER_CUBIC)
    fill = cv2.GaussianBlur(fill, (0, 0), 3)
    l0 = np.where(dil[..., None] > 0, fill, img)
    p0 = out / f"{stem}.L0.png"
    cv2.imwrite(str(p0), l0)
    # L1: subject with feathered alpha
    alpha = cv2.GaussianBlur(hard, (0, 0), max(0.5, a.feather))
    l1 = np.dstack([img, alpha])
    p1 = out / f"{stem}.L1.png"
    cv2.imwrite(str(p1), l1)
    files = [{"file": p0.name, "depth": 0, "sha256": sha(p0)}, {"file": p1.name, "depth": 1, "sha256": sha(p1)}]
    if a.near_rect:
        x0, y0, x1, y1 = frac_rect(a.near_rect, w, h)
        na = np.zeros((h, w), np.uint8)
        na[y0:y1, x0:x1] = 255
        na = cv2.GaussianBlur(na, (0, 0), 8)
        p2 = out / f"{stem}.L2.png"
        cv2.imwrite(str(p2), np.dstack([img, na]))
        files.append({"file": p2.name, "depth": 2, "sha256": sha(p2)})
    rec = {"tool": "prep_parallax/1.0", "source": src.name, "source_sha256": sha(src), "size": [w, h],
           "method": method, "seed": seed, "mask_coverage": round(cover, 4), "layers": files}
    (out / f"{stem}.parallax.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps(rec))
    return 0


if __name__ == "__main__":
    sys.exit(main())
