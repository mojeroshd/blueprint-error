#!/usr/bin/env python3
"""E5 preflight re-treat (2026-12-28): honest re-crops of CSB machinery
assets whose texture the face detector read as engaged faces
(zoom_framing FAIL E05_011/032/058/069/073). Viewed stills: no human
face in any of them (E05_069 asset showed a worker's torso/arm, no
head; the crop removes the torso too). Also fixes e05-016, which was
squashed horizontally (709x1008 instead of the 3x 1290x1008), and
drops the detector 'face' boxes registered for e05-007/017/028 so
build_visual no longer aims the focal at a false face.
Crops are relative to the current img/ file unless from extracted."""
import hashlib, json
from pathlib import Path
from PIL import Image

E = Path.home() / "workspace/blueprint-error-work/e05-imperial-sugar"
IMG, ST = E / "img", E / "stage2"

# file -> (crop box relative, identity note or None)
CROPS = {
    # fig9 belt removed: left 62% (wheel + enclosed belt), drops the
    # frame structure the detector read as a 604x601 face
    "e05-007-fig09-silo-tunnel-steel-belt-removed.jpg": ((0, 0, 0.62, 1), None),
    # fig19 motor: right 75% keeps motor/fan guard centred
    "e05-025-fig19-motor-covered-sugar-dust.jpg": ((0.25, 0, 1, 1), None),
    # fig21 right: left 72% x top 85% (hopper, spilled cornstarch,
    # measuring tape/hand); removes worker torso at right
    "e05-028-fig21-dust-accumulations-right.jpg": (
        (0, 0, 0.72, 0.85),
        "Figure 21 (right): Cornstarch spilled under cornstarch silo, "
        "March 2008, depth measured (crop excludes worker torso)"),
    # fig22 right: top 72% keeps the electrical device centred
    "e05-030-fig22-electrical-devices-silo-tunnel-right.jpg": ((0, 0, 1, 0.72), None),
}

def white(im):
    g = im.convert("L").resize((200, 200))
    px = list(g.getdata())
    return round(sum(p > 242 for p in px) / len(px) * 100, 1)

changed = {}
for fn, (box, identity) in CROPS.items():
    p = IMG / fn
    im = Image.open(p).convert("RGB")
    if fn in changed:
        continue
    w, h = im.size
    im = im.crop((int(box[0] * w), int(box[1] * h),
                  int(box[2] * w), int(box[3] * h)))
    im.save(p, quality=92)
    changed[fn] = (im.size, identity, f"re-crop {box} 2026-12-28 preflight re-treat")

# e05-016 fig13: rebuild from extracted original, crop 0..0.65 at 3x
# (was squashed 709x1008; left-half-only crop also magnified the
# crumpled-cover texture into two engaged false faces)
src = Image.open(E / "src/extracted/im-035-019.jpg").convert("RGB")
w, h = src.size
im = src.crop((0, 0, int(0.65 * w), h))
im = im.resize((im.width * 3, im.height * 3), Image.LANCZOS)
fn = "e05-016-fig13-steel-belt-covers-crumpled-left.jpg"
im.save(IMG / fn, quality=92)
changed[fn] = (im.size,
               "Figure 13 (left and centre): Steel belt covers crumpled "
               "by initial dust explosion inside enclosure",
               "rebuilt from extracted im-035-019 crop (0,0,0.65,1) at 3x "
               "2026-12-28; previous file was horizontally squashed")

for reg_path, key in [(IMG / "registry.json", "assets"),
                      (ST / "asset-registry.json", "assets")]:
    reg = json.load(open(reg_path))
    items = reg[key]
    if isinstance(items, dict):
        iterable = items.values()
    else:
        iterable = items
    for r in iterable:
        fn = r.get("file")
        if fn in changed:
            size, identity, note = changed[fn]
            r["width"], r["height"] = size
            r["sha256"] = hashlib.sha256((IMG / fn).read_bytes()).hexdigest()
            if "white_percent" in r:
                r["white_percent"] = white(Image.open(IMG / fn))
            if identity:
                for k in ("identity", "narration_line", "description"):
                    if k in r:
                        r[k] = identity
            r["note"] = (r.get("note") + "; " if r.get("note") else "") + note
        # detector false-face boxes are not faces: drop so focal
        # defaults/opts govern (face_none records stand, viewed)
        if r.get("face"):
            r.pop("face", None)
    json.dump(reg, open(reg_path, "w"), indent=1)
    print("updated", reg_path)

for fn, (size, _, note) in changed.items():
    print(fn, size, note)
