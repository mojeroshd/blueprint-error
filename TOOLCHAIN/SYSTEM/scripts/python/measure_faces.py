#!/usr/bin/env python3
"""measure_faces — the toolchain pool face measurement
(programme item (n), 2026-12-05): the frozen face gate's own
enumerator (face_overlap.enumerate_backing, YuNet multi-scale)
so the pool records and the gate can never disagree.

Promoted from the per-episode measure_faces.py copies
(E12/E13/E14). Each image is downscaled to <=2048 px on its
long side first; boxes are image-relative (scale-invariant).
Output: <scenes>/face-measurements.json.

Run: PYTHONPATH=<kitdeps313> python3.13 measure_faces.py
     --scenes <runtime scenes dir> [--kit <kit root>]
     [--tmp-dir DIR] [--max-edge 2048]
"""
import argparse
import gc
import json
import os
import sys
import tempfile
from pathlib import Path

KIT_DEFAULT = Path(__file__).resolve().parents[4]


def prepare_probe(src, probe, max_edge):
    """Write the measurement probe for one pool asset and
    return its (width, height).

    EXIF ORIENTATION (2026-12-24, root cause): the probe is
    the asset in its DISPLAYED orientation. The browser
    renders a JPEG upright from its EXIF Orientation tag and
    bake_grade bakes the upright pixels, but the probe used
    to be resized/saved from the STORED pixels — the save
    drops the tag, so a 90-degree-tagged camera photo was
    measured sideways and its face boxes landed in the wrong
    place on the rendered frame. ImageOps.exif_transpose is
    the transpose authority bake_grade and face_overlap
    already use; on a file with no Orientation tag (or
    Orientation 1) it returns an untransposed copy, so
    those probes are byte-identical to before."""
    from PIL import Image, ImageOps

    im = Image.open(src)
    im = ImageOps.exif_transpose(im)
    w, h = im.size
    scale = min(1.0, max_edge / max(w, h))
    if scale < 1.0:
        im.resize((round(w * scale), round(h * scale)),
                  Image.LANCZOS).save(probe)
    else:
        im.save(probe)
    del im
    with Image.open(probe) as pim:
        return pim.size


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--scenes", required=True, type=Path)
    ap.add_argument("--kit", type=Path, default=KIT_DEFAULT)
    ap.add_argument("--tmp-dir", type=Path, default=None)
    ap.add_argument("--max-edge", type=int, default=2048)
    ap.add_argument("--prefixes", default="photo-,map-",
                    help="comma-separated asset filename prefixes to measure")
    a = ap.parse_args(argv)

    tools = a.kit / "TOOLCHAIN/FROZEN_FORMAT_V1/tools"
    sys.path.insert(0, str(tools))
    from face_overlap import enumerate_backing  # noqa: E402

    scenes = a.scenes
    assets = scenes / "assets"
    tmp = a.tmp_dir or Path(tempfile.gettempdir()) / "face-measure"
    tmp.mkdir(parents=True, exist_ok=True)
    prefixes = tuple(p for p in a.prefixes.split(",") if p)

    names = sorted(fn for fn in os.listdir(assets)
                   if fn.startswith(prefixes))
    out = {}
    for name in names:
        src = assets / name
        probe = tmp / name
        pw, ph = prepare_probe(src, probe, a.max_edge)
        gc.collect()
        res = enumerate_backing(str(probe))
        recs = []
        for f in res.get("faces", []):
            recs.append({
                "box_rel": [round(f["x"] / pw, 4), round(f["y"] / ph, 4),
                            round((f["x"] + f["w"]) / pw, 4),
                            round((f["y"] + f["h"]) / ph, 4)],
                "score": round(f.get("score", 0), 3),
                "review": bool(f.get("review", False))})
        out[name] = {"faces": recs, "n": len(recs),
                     "review_band": len(res.get("review_band", []))}
        print(name, len(recs))
        os.remove(probe)
    (scenes / "face-measurements.json").write_text(json.dumps(out, indent=1))
    print("measured:", len(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
