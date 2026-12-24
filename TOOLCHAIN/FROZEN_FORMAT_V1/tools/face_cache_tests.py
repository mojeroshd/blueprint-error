#!/usr/bin/env python3
"""face_overlap detection cache (perf pass 2026-12-23).

Proves, on the vendored real still, that the content-keyed cache
returns EXACTLY what the uncached detector returns (cold, disk-warm
and memory-warm), keys on the magnification, invalidates on changed
bytes, steps aside when an internal is replaced, and still fails
closed when the model is missing even with a warm cache."""
import os
import pickle
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import face_overlap as fo  # noqa: E402

FIX = HERE / "fixtures_fix3"
IMG = FIX / "E9_32__final_1080.jpg"
FAILURES = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def same(a, b):
    return pickle.dumps(a, protocol=4) == pickle.dumps(b, protocol=4)


def main():
    try:
        fo.detect_faces(IMG)
    except fo.FaceCheckUnavailable as exc:
        print(f"SKIP-AS-FAIL: detector unavailable ({exc})")
        return 1
    tmp = Path(tempfile.mkdtemp(prefix="face-cache-test-"))
    saved_env = {k: os.environ.get(k)
                 for k in ("KB_FACE_CACHE", "KB_FACE_CACHE_DIR")}
    try:
        os.environ["KB_FACE_CACHE_DIR"] = str(tmp / "cache")
        os.environ["KB_FACE_CACHE"] = "0"
        ref = {
            "enum1": fo.enumerate_backing(str(IMG)),
            "enum17": fo.enumerate_backing(str(IMG), 1.7),
            "det": fo.detect_faces(IMG),
            "rev": fo.detect_faces_review(IMG),
        }
        os.environ["KB_FACE_CACHE"] = "1"

        def calls():
            return {
                "enum1": fo.enumerate_backing(str(IMG)),
                "enum17": fo.enumerate_backing(str(IMG), 1.7),
                "det": fo.detect_faces(IMG),
                "rev": fo.detect_faces_review(IMG),
            }

        fo._FACE_CACHE_MEM.clear()
        s0 = fo.face_cache_stats()
        cold = calls()
        s1 = fo.face_cache_stats()
        check("cold run computes every entry (4 misses)",
              s1["misses"] - s0["misses"] == 4, str(s1))
        check("cold results identical to uncached",
              all(same(cold[k], ref[k]) for k in ref))
        check("disk entries written",
              len(list((tmp / "cache").rglob("*.pkl"))) == 4)
        fo._FACE_CACHE_MEM.clear()
        disk = calls()
        s2 = fo.face_cache_stats()
        check("disk-warm run hits disk for every entry",
              s2["hits_disk"] - s1["hits_disk"] == 4, str(s2))
        check("disk-warm results identical to uncached",
              all(same(disk[k], ref[k]) for k in ref))
        mem = calls()
        s3 = fo.face_cache_stats()
        check("memory-warm run hits memory for every entry",
              s3["hits_mem"] - s2["hits_mem"] == 4, str(s3))
        check("memory-warm results identical to uncached",
              all(same(mem[k], ref[k]) for k in ref))
        mem["det"].append({"poison": True})
        check("a caller mutating its result cannot poison the "
              "cache", same(fo.detect_faces(IMG), ref["det"]))
        check("magnification is part of the key",
              not same(ref["enum1"]["passes"],
                       ref["enum17"]["passes"])
              and same(cold["enum17"], ref["enum17"]))

        # Changed bytes -> new key -> fresh detection.
        flipped = tmp / "flipped.jpg"
        from PIL import Image, ImageOps
        with Image.open(IMG) as im:
            ImageOps.mirror(im).save(flipped, quality=95)
        os.environ["KB_FACE_CACHE"] = "0"
        ref_flip = fo.detect_faces(flipped)
        os.environ["KB_FACE_CACHE"] = "1"
        before = fo.face_cache_stats()["misses"]
        got_flip = fo.detect_faces(flipped)
        check("changed image bytes miss the cache and match "
              "uncached", fo.face_cache_stats()["misses"]
              == before + 1 and same(got_flip, ref_flip))

        # A replaced internal makes the cache step aside.
        orig = fo._detect_on_image
        fo._detect_on_image = lambda img, thr: []
        try:
            b0 = fo.face_cache_stats()["bypassed"]
            faked = fo.detect_faces(IMG)
            check("patched internal bypasses the cache (fake "
                  "result returned, not the cached one)",
                  faked == [] and fo.face_cache_stats()["bypassed"]
                  == b0 + 1)
        finally:
            fo._detect_on_image = orig

        # Missing model fails closed even with a warm cache.
        saved = fo.MODEL_PATH
        fo.MODEL_PATH = FIX / "no-such-model.onnx"
        try:
            try:
                fo.detect_faces(IMG)
                raised = False
            except fo.FaceCheckUnavailable:
                raised = True
        finally:
            fo.MODEL_PATH = saved
            fo._detectors.clear()
        check("missing model fails closed with a warm cache",
              raised)

        # A corrupt disk entry is recomputed, never trusted.
        for p in (tmp / "cache").rglob("*.pkl"):
            p.write_bytes(b"not a pickle")
        fo._FACE_CACHE_MEM.clear()
        check("corrupt entries recompute to the uncached result",
              same(fo.detect_faces(IMG), ref["det"]))
    finally:
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)
    print()
    if FAILURES:
        print(f"face_cache_tests: {len(FAILURES)} FAILURES")
        return 1
    print("face_cache_tests: all checks pass")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
