#!/usr/bin/env python3
"""Scene-layout crops for E25 (licence unchanged, bound to the
original Commons file page in pool.json; pool sha256/dhash bind
the cropped scene file actually rendered).

keynes-02: 1280x994 portrait, eyes at y=197 — no legal focal/
camera lands the end centre on the eye line (zoom gate
EYE_TARGET_UNREACHABLE). Head-and-shoulders crop to the top
500px keeps the natural framing and makes the eye line
reachable. Source: runtime/e25/pool/<pool-full file>."""
import json, pathlib
from PIL import Image

ROOT = pathlib.Path.home() / "workspace/studio-work/kit-wt-e25"
P = ROOT / "docs/ledger/task/e25-bretton-woods"
full = json.load(open(P / "pool-full.json"))["assets"]

CROPS = {"keynes-02": (0, 0, 1280, 500),
         # r3: single Oval Office frame from spare sheet WHPO-5836,
         # full-frame (the strip-on-black canvas was the r2 defect)
         "nixon-04": (278, 638, 494, 760),
         # r4 (owner rule: replacement viewed directly): single
         # upright Oval Office frame from WHPO-6614 (14 Jun 1971),
         # full-frame; raw strip/sideways frames were the defect
         "nixon-03": (545, 345, 765, 455),
         # r4: conference-room panorama aspect 4.18 outside
         # contract envelope; centre crop (table + fireplace)
         "hotel-04": (320, 0, 960, 306)}

for aid, box in CROPS.items():
    src = ROOT / "runtime/e25/pool" / full[aid]["file"]
    dst = ROOT / f"runtime/e25/scenes/assets/{aid}.jpg"
    im = Image.open(src).convert("RGB").crop(box)
    if aid.startswith("nixon-"):
        im = im.resize((1280, 720), Image.LANCZOS)
    elif aid == "hotel-04":
        im = im.resize((1280, 612), Image.LANCZOS)
    im.save(dst, quality=92)
    print(aid, im.size, "->", dst)
