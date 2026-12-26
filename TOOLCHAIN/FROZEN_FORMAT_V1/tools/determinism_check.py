#!/usr/bin/env python3
"""FROZEN FORMAT — determinism spot-check at the join
(stability build, 2026-11-24; shora #4 item 5; extraction and
probe-frame fix, post-E8 fix build, 2026-11-24; normalised
comparison + relocatable reference set, programme item (g),
2026-12-05, lib-2.17).

The preflight stills and the full render are produced by the
same library in different processes, possibly on different
machines. If they disagree, something in the pipeline is not
deterministic — a font that loaded in one process and not the
other (the E7 SegD fallback case), a different library sync, a
different asset. That is an INFRASTRUCTURE bug, never a
creative difference, and it fails the join.

WHY THE COMPARISON IS NORMALISED (item (g) diagnosis, measured
on E14's real probe set — 76 probes, the box recheck's raw
verdict reproduced exactly: 27 within the old 0.5% raw line,
49 over). A raw pixel-identity threshold cannot separate the
benign deltas from a real content change:

  * PROBE-FRAME PHASE. The bound frame is the shot's last
    frame and the nominal key frame is derived from it by a
    fixed 0.4 s holdback — but the still extraction's own
    frame does not sit at a fixed offset: on E14 the true
    match sits anywhere from 13 frames before to 4 frames
    after the nominal key frame (shots whose bound frame is
    the second-to-last frame escape the holdback rule
    entirely and were probed 11 frames late, inside the exit
    animation). At the matched frame every one of those
    probes agrees at raster level. E14_73's recorded
    "constant ~11.3% plateau" is the same class: the film
    alternates states frame-to-frame on that page and the
    still matches every second frame at 0.29%.
  * RASTER / ENCODE NOISE on fine detail (banknote engraving,
    dense statute text, a map's linework): the H.264 encode +
    1080p->still downscale flips up to ~28% of pixels past
    the delta-8 line (E14_55) while block means agree to
    ~1 gray level and the edge structure is unchanged. No
    translation is involved (phase correlation measures
    (0,0) at every matched frame on E14).

So each probe is judged at the frame that actually matches:
a temporal window around the nominal key frame (clamped to
the shot's own frames) is searched, the best raw match and
its near-ties (within the spec's band epsilon) are scored on
STRUCTURE — 32x18 block means, a 96x54 thumbnail, and edge
disagreement — and the probe passes only when the structure
agrees at the selected frame. A real change has no matching
frame: a swapped asset, a changed number on a card and a
moved crop all fail every metric at every frame in the
window (the planted controls in determinism_negative_tests.py
prove each). The match offset and every metric are printed
per probe, so the normalisation is auditable, never silent.

RELOCATABLE REFERENCE SET. The stills are resolved, in
order: --stills-dir; the record's own stills_dir when it
exists on this machine; a `stills` directory beside the
preflight record; the recorded stills_dir's basename beside
the record. Every key still used is verified against the
SHA-256 the preflight record binds for it (probe
key_still_sha256): the reference set travels with the record
and any copy of it is trustworthy anywhere. When no stills
can be resolved — or the record carries no probes — the
check did not run: exit 2 (INCOMPLETE), never a pass.

EXTRACTION — frame NUMBER, never timestamp seeking (the E8
lesson, unchanged): frame N is the Nth PRESENTED frame,
matching segments.json start_frame arithmetic. Phase 2
(2026-12-26): each segment is decoded ONCE, to EOF, as an
rgb24 rawvideo pipe under `-vsync 0` (decode_wanted_frames);
the wanted frame numbers are kept in Python and every probe
is judged as soon as its whole window has streamed past,
so no frame is held longer than a window needs. The old
batched select='eq(n,…)' path (extract_frames — one full
decode per 100-frame batch) is kept as the reference the
pixel-parity test compares against: both paths deliver the
same rgb24 pixels for every frame number. Segments are
judged concurrently; every line is printed, and every
failure listed, in the original segment and probe order.

PROBE FRAME — the nominal key frame keeps the post-E8 rule:
when the bound frame is the shot's last frame, the nominal
probe is last - round(0.4 * fps); the search window around
it absorbs the still extraction's real offset.

Usage:
  python3 tools/determinism_check.py --segments segments.json \
      --preflight-record preflight-record.json \
      [--stills-dir DIR] [--key-offset-frames N] \
      [--key-holdback-s 0.4]
Exit 0 when every probe matches; 1 listing every mismatch;
2 when the check could not run (no resolvable stills, no
probes, an unreadable input). A summary line —
`determinism summary: compared=<n> matched=<m> failed=<f>` —
is printed whenever the comparison ran.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

# Structural metric geometry (fixed; the thresholds that
# judge them live in the deliverable spec's determinism
# group, the ONE spec).
BLOCK_GRID = (32, 18)        # block-mean grid (w, h)
BLOCK_DELTA = 10             # |block mean diff| over this = bad block
THUMB_SIZE = (96, 54)
THUMB_DELTA = 16
EDGE_GRADIENT = 40           # gradient sum over this = an edge pixel
EDGE_MIN_UNION_FRAC = 0.003  # below this the edge metric is uninformative


def segment_frame_count(video: Path):
    """Presented frame count of a segment file (ffprobe)."""
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=nb_frames", "-of", "json",
         str(video)], capture_output=True, text=True)
    if r.returncode == 0:
        try:
            n = json.loads(r.stdout)["streams"][0].get("nb_frames")
            if n and n != "N/A":
                return int(n)
        except (ValueError, KeyError, IndexError):
            pass
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-count_frames", "-show_entries",
         "stream=nb_read_frames", "-of", "json", str(video)],
        capture_output=True, text=True)
    if r.returncode == 0:
        try:
            return int(json.loads(r.stdout)["streams"][0]
                       ["nb_read_frames"])
        except (ValueError, KeyError, IndexError):
            return None
    return None


def extract_frames(video: Path, frame_numbers, out_dir: Path):
    """Decode `video` once and write the wanted frames (by
    0-based presented frame number) as PNGs. Returns
    {frame_number: Path}. The proven E8 select method:
    select='eq(n\\,a)+eq(n\\,b)+...', -vsync 0, outputs in
    ascending frame order."""
    wanted = sorted(set(frame_numbers))
    if not wanted:
        return {}
    # The select expression is built in batches: a single
    # expression naming every window frame of every probe
    # (~500 terms per segment) exhausts the filter graph's
    # memory on this toolchain's machines (measured on the
    # E14 set). Each batch decodes the segment again; the
    # decode is cheap next to the comparison.
    batches = [(i, wanted[i:i + 100])
               for i in range(0, len(wanted), 100)]

    def _extract(job):
        i, batch = job
        expr = "+".join(f"eq(n\\,{n})" for n in batch)
        bdir = out_dir / f"b{i}"
        bdir.mkdir()
        # -frames:v len(batch): the select passes exactly
        # the batch's frames, in ascending order, so the
        # output stops at the batch's LAST wanted frame
        # instead of decoding the rest of the segment for
        # nothing. Same select, same frames.
        r = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(video),
             "-vf", f"select='{expr}'", "-vsync", "0",
             "-frames:v", str(len(batch)),
             str(bdir / "%06d.png")],
            capture_output=True, text=True)
        got = sorted(bdir.glob("*.png"))
        if r.returncode != 0 or len(got) != len(batch):
            return None
        return dict(zip(batch, got))

    # The batches decode independently (each its own ffmpeg
    # into its own directory); results merge in batch
    # order, and any failed batch fails the whole
    # extraction exactly as before.
    with ThreadPoolExecutor(
            max_workers=max(1, min(len(batches),
                                   os.cpu_count() or 1))) as pool:
        results = list(pool.map(_extract, batches))
    out = {}
    for res in results:
        if res is None:
            return {}
        out.update(res)
    return out


def video_dims(video: Path):
    """(width, height) of the first video stream, or None."""
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height", "-of", "json",
         str(video)], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    try:
        st = json.loads(r.stdout)["streams"][0]
        return int(st["width"]), int(st["height"])
    except (ValueError, KeyError, IndexError, TypeError):
        return None


def decode_wanted_frames(video: Path, frame_numbers, on_frame):
    """Decode `video` ONCE (to EOF) as an rgb24 rawvideo pipe
    under -vsync 0 and call on_frame(n, array) for every
    wanted 0-based presented frame number n, in ascending
    order (the array is the frame's own HxWx3 uint8 pixels
    — the same rgb24 conversion the select path's PNG
    encoder receives). Returns True only when ffmpeg exited
    0 AND every wanted frame was delivered — the select
    path's all-or-nothing contract: any failure means no
    frame of this video is trustworthy."""
    wanted = sorted(set(frame_numbers))
    if not wanted:
        return True
    dims = video_dims(video)
    if dims is None:
        return False
    w, h = dims
    size = w * h * 3
    want = set(wanted)
    last = wanted[-1]
    seen = 0
    proc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", str(video),
         "-map", "0:v:0", "-vsync", "0",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    n = 0
    try:
        while True:
            buf = proc.stdout.read(size)
            if not buf:
                break
            if len(buf) != size:
                proc.stdout.close()
                proc.wait()
                return False
            if n in want:
                on_frame(n, np.frombuffer(buf, dtype=np.uint8)
                         .reshape(h, w, 3))
                seen += 1
            n += 1
            if n > last:
                # Drain to EOF without keeping anything: the
                # exit status still judges the whole decode,
                # exactly as the select path's did.
                while proc.stdout.read(1 << 20):
                    pass
                break
    finally:
        proc.stdout.close()
        rc = proc.wait()
    return rc == 0 and seen == len(want)


def array_frame(arr, size):
    """load_frame's result for an in-memory rgb24 frame: the
    PNG path decodes to exactly these pixels (lossless
    rgb24), then resizes to the still's size when it
    differs."""
    im = Image.fromarray(arr, "RGB")
    if im.size != size:
        im = im.resize(size, Image.LANCZOS)
    return np.asarray(im)


def judge_video(video, wanted, jobs, det):
    """Judge every probe whose window lies in `video`.

    `wanted` is {abs_frame: [(sid, key_abs, still), ...]}.
    Returns (records, extract_failed) where records lists,
    in the old per_probe order (sids by their first window
    frame), (sid, ok, line, reason, video) — or, when the
    single decode failed, extract_failed is the job_of sid
    order every probe must fail in (the select path
    returned no frame at all on any failure)."""
    job_of = {j[0]: j for j in jobs if j[1] == video}
    sid_order = []
    frames_of = {}
    for abs_frame in sorted(wanted):
        for sid, _key_abs, _still in wanted[abs_frame]:
            if sid not in frames_of:
                frames_of[sid] = []
                sid_order.append(sid)
            if not frames_of[sid] or frames_of[sid][-1] != abs_frame:
                frames_of[sid].append(abs_frame)
    closes_at = {}
    refs = {}
    for sid, fl in frames_of.items():
        closes_at.setdefault(fl[-1], []).append(sid)
        for f in fl:
            refs[f] = refs.get(f, 0) + 1
    held = {}
    results = {}

    def judge_sid(sid):
        _, _, key_abs, _, still = job_of[sid]
        still_im = Image.open(still).convert("RGB")
        still_arr = np.asarray(still_im)
        raws = {}
        arrays = {}
        for f in frames_of[sid]:
            arr = array_frame(held[f], still_im.size)
            arrays[f] = arr
            raws[f] = changed_pct(arr, still_arr,
                                  det["channel_delta"])
        best_raw = min(raws.values())
        band = [f for f, r in raws.items()
                if r <= best_raw + det["band_epsilon_pct"]]
        scored = []
        for f in band:
            ok, metrics, reason = judge(arrays[f], still_arr, det)
            scored.append((metrics["blk_bad"], metrics["blk_mean"],
                           raws[f], f, ok, metrics, reason))
        scored.sort(key=lambda t: (t[0], t[1], t[2]))
        _, _, _, f_best, ok, metrics, reason = scored[0]
        off = f_best - key_abs
        line = (f"match offset {off:+d}, raw "
                f"{metrics['raw']:.2f}%, blk "
                f"{metrics['blk_mean']:.2f}/"
                f"{metrics['blk_bad']:.2f}%, thumb "
                f"{metrics['thumb_mean']:.2f}/"
                f"{metrics['thumb_bad']:.2f}%, edge "
                f"{metrics['edge']:.2f}%, shift "
                f"{metrics['shift']}")
        return ok, line, reason

    def on_frame(n, arr):
        held[n] = arr.copy()
        for sid in closes_at.get(n, ()):
            results[sid] = judge_sid(sid)
            for f in frames_of[sid]:
                refs[f] -= 1
                if refs[f] == 0:
                    held.pop(f, None)

    ok_decode = decode_wanted_frames(video, wanted.keys(), on_frame)
    held.clear()
    if not ok_decode:
        return [], list(job_of)
    # A probe of this video with no window frame at all was
    # failed first by the select path (job_of order).
    records = [(sid, None, None, None, video) for sid in job_of
               if sid not in frames_of]
    records += [(sid,) + results[sid] + (video,)
                for sid in sid_order]
    return records, None


def load_frame(path: Path, size):
    im = Image.open(path).convert("RGB")
    if im.size != size:
        im = im.resize(size, Image.LANCZOS)
    return np.asarray(im)


def changed_pct(a, b, channel_delta=8):
    delta = np.abs(a.astype(np.int16) - b.astype(np.int16)).max(axis=2)
    return float((delta > channel_delta).mean() * 100)


def block_stats(a_gray, b_gray):
    gw, gh = BLOCK_GRID
    h = min(a_gray.shape[0], b_gray.shape[0]) // gh * gh
    w = min(a_gray.shape[1], b_gray.shape[1]) // gw * gw
    def blocks(g):
        return g[:h, :w].reshape(
            gh, h // gh, gw, w // gw).mean(axis=(1, 3))
    d = np.abs(blocks(a_gray) - blocks(b_gray))
    return float(d.mean()), float((d > BLOCK_DELTA).mean() * 100)


def thumb_stats(a, b):
    def th(x):
        return np.asarray(Image.fromarray(x).resize(
            THUMB_SIZE, Image.LANCZOS)).astype(np.int16)
    d = np.abs(th(a) - th(b)).max(axis=2)
    return float(d.mean()), float((d > THUMB_DELTA).mean() * 100)


def _edges(gray):
    gx = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
    gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
    return (gx + gy) > EDGE_GRADIENT


def _dilate(mask):
    out = mask.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            out |= np.roll(np.roll(mask, dy, axis=0), dx, axis=1)
    return out


def edge_disagree(a_gray, b_gray):
    """(disagreement %, edge-union fraction of the frame).
    An edge pixel disagrees when the other image has no edge
    pixel within Chebyshev distance 1."""
    ea, eb = _edges(a_gray), _edges(b_gray)
    union = ea | eb
    frac = float(union.mean())
    if frac == 0.0:
        return 0.0, 0.0
    miss = (ea & ~_dilate(eb)) | (eb & ~_dilate(ea))
    return float(miss.sum() / union.sum() * 100), frac


def phase_shift(a_gray, b_gray):
    """Integer translation (dx, dy) aligning b onto a, by FFT
    phase correlation at half resolution (returned at full
    resolution)."""
    a = a_gray[::2, ::2]
    b = b_gray[::2, ::2]
    h, w = a.shape
    win = np.outer(np.hanning(h), np.hanning(w))
    fa = np.fft.rfft2((a - a.mean()) * win)
    fb = np.fft.rfft2((b - b.mean()) * win)
    r = fa * np.conj(fb)
    r /= (np.abs(r) + 1e-9)
    cc = np.fft.irfft2(r, s=(h, w))
    py, px = np.unravel_index(np.argmax(cc), cc.shape)
    dy = py - h if py > h // 2 else py
    dx = px - w if px > w // 2 else px
    return int(dx * 2), int(dy * 2)


def shift_array(a, dx, dy):
    """`a` shifted by (dx, dy), cropped to the overlap with
    the unshifted frame (no wraparound)."""
    h, w = a.shape[:2]
    x0, x1 = max(0, -dx), min(w, w - dx)
    y0, y1 = max(0, -dy), min(h, h - dy)
    return a[y0:y1, x0:x1]


def crop_to(a, dx, dy):
    """The region of the unshifted frame that the (dx, dy)
    shift of the other frame lands on."""
    h, w = a.shape[:2]
    x0, x1 = max(0, dx), min(w, w + dx)
    y0, y1 = max(0, dy), min(h, h + dy)
    return a[y0:y1, x0:x1]


def resolve_stills_dir(record_path: Path, record, explicit):
    """The relocatable resolution chain (see module docstring).
    Returns the first candidate that is a directory, else
    None."""
    candidates = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    recorded = record.get("stills_dir")
    if isinstance(recorded, str) and recorded:
        candidates.append(Path(recorded).expanduser())
        candidates.append(record_path.parent / "stills")
        candidates.append(record_path.parent / Path(recorded).name)
    provenance = record.get("stills")
    if isinstance(provenance, dict):
        pdir = provenance.get("dir")
        if isinstance(pdir, str) and pdir:
            candidates.append(Path(pdir).expanduser())
            candidates.append(record_path.parent / Path(pdir).name)
    candidates.append(record_path.parent / "stills")
    for c in candidates:
        if c.is_dir():
            return c
    return None


def judge(frame, still, det):
    """The structural verdict for one candidate frame against
    the still. Returns (ok, metrics dict, reason)."""
    sg = still.mean(axis=2)
    fg = frame.mean(axis=2)
    metrics = {}
    metrics["raw"] = changed_pct(frame, still, det["channel_delta"])
    dx = dy = 0
    e_dis, e_frac = edge_disagree(sg, fg)
    if e_frac >= EDGE_MIN_UNION_FRAC:
        dx, dy = phase_shift(sg, fg)
    metrics["shift"] = (dx, dy)
    if (dx or dy) and max(abs(dx), abs(dy)) > det["shift_max_px"]:
        # Worst-case fill: the caller's band selection sorts
        # on these keys for every candidate, judged or not.
        metrics.update({"blk_mean": 255.0, "blk_bad": 100.0,
                        "thumb_mean": 255.0, "thumb_bad": 100.0,
                        "edge": 100.0, "edge_frac": 1.0})
        return False, metrics, (
            f"the frame is translated by ({dx},{dy}) px against "
            f"the still — a different crop, not a phase offset "
            f"(cap {det['shift_max_px']} px)")
    if dx or dy:
        frame = shift_array(frame, dx, dy)
        still_c = crop_to(still, dx, dy)
        sg = still_c.mean(axis=2)
        fg = frame.mean(axis=2)
        metrics["raw"] = changed_pct(frame, still_c,
                                     det["channel_delta"])
    else:
        still_c = still
    metrics["blk_mean"], metrics["blk_bad"] = block_stats(sg, fg)
    metrics["thumb_mean"], metrics["thumb_bad"] = thumb_stats(
        frame, still_c)
    e_dis, e_frac = edge_disagree(sg, fg)
    metrics["edge"] = e_dis
    metrics["edge_frac"] = e_frac
    reasons = []
    if metrics["raw"] > det["raw_ceiling_pct"]:
        reasons.append(
            f"{metrics['raw']:.2f}% of pixels differ (ceiling "
            f"{det['raw_ceiling_pct']}%)")
    if metrics["blk_mean"] > det["block_mean_max"]:
        reasons.append(
            f"block-mean diff {metrics['blk_mean']:.2f} gray "
            f"levels (cap {det['block_mean_max']})")
    if metrics["blk_bad"] > det["block_bad_pct_max"]:
        reasons.append(
            f"{metrics['blk_bad']:.2f}% of blocks differ by "
            f"more than {BLOCK_DELTA} gray levels (cap "
            f"{det['block_bad_pct_max']}%)")
    if metrics["thumb_mean"] > det["thumb_mean_max"]:
        reasons.append(
            f"thumbnail mean diff {metrics['thumb_mean']:.2f} "
            f"(cap {det['thumb_mean_max']})")
    if metrics["thumb_bad"] > det["thumb_bad_pct_max"]:
        reasons.append(
            f"{metrics['thumb_bad']:.2f}% of thumbnail pixels "
            f"differ (cap {det['thumb_bad_pct_max']}%)")
    if e_frac >= EDGE_MIN_UNION_FRAC \
            and e_dis > det["edge_disagree_pct_max"]:
        reasons.append(
            f"edge disagreement {e_dis:.2f}% (cap "
            f"{det['edge_disagree_pct_max']}%)")
    if reasons:
        return False, metrics, "; ".join(reasons)
    return True, metrics, ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--segments", required=True)
    ap.add_argument("--preflight-record", required=True)
    ap.add_argument("--stills-dir",
                    help="preflight stills dir (default: "
                         "resolved from the preflight record — "
                         "its recorded stills_dir when it exists "
                         "here, else beside the record)")
    ap.add_argument("--spec",
                    default=str(Path(__file__).resolve()
                                .parent.parent / "src"
                                / "deliverable-spec.json"))
    ap.add_argument("--key-offset-frames", type=int, default=None,
                    help="frames before the shot's last frame at "
                         "which the key still sits (default: "
                         "round(--key-holdback-s * fps))")
    ap.add_argument("--key-holdback-s", type=float, default=0.4,
                    help="the still extraction's holdback from "
                         "the shot end, in seconds (default 0.4: "
                         "dur - 13 frames at 30 fps)")
    a = ap.parse_args()
    # The determinism model lives in the ONE deliverable
    # spec; fail closed on an unloadable spec.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import deliverable_spec
    _spec = deliverable_spec.load_spec(a.spec)
    det = _spec["determinism"]

    record_path = Path(a.preflight_record).expanduser()
    try:
        segments = json.loads(Path(a.segments).read_text())
        record = json.loads(record_path.read_text())
    except (OSError, ValueError) as exc:
        print(f"DETERMINISM INCOMPLETE: unreadable input: {exc}")
        return 2
    probes = record.get("probes")
    if not isinstance(probes, list) or not probes:
        print("DETERMINISM INCOMPLETE: the preflight record "
              "carries no probes — nothing was compared")
        print("determinism summary: compared=0 matched=0 failed=0")
        return 2
    stills_dir = resolve_stills_dir(record_path, record,
                                     a.stills_dir)
    if stills_dir is None:
        print("DETERMINISM INCOMPLETE: no preflight stills "
              "could be resolved on this machine (pass "
              "--stills-dir, or place the stills beside the "
              "preflight record) — the spot-check did not run")
        print("determinism summary: compared=0 matched=0 failed=0")
        return 2

    # shot_id -> (video, start_frame, fps, shot_frames)
    seg_of = {}
    for seg in segments:
        shots = sorted(seg["shots"], key=lambda s: s["start_frame"])
        total = None
        for i, s in enumerate(shots):
            if i + 1 < len(shots):
                frames = shots[i + 1]["start_frame"] - s["start_frame"]
            else:
                if total is None:
                    total = segment_frame_count(Path(seg["video"]))
                frames = (total - s["start_frame"]
                          if total is not None else None)
            seg_of[s["shot_id"]] = (Path(seg["video"]),
                                    s["start_frame"], seg["fps"],
                                    frames)

    # Resolve every probe: verify the reference still
    # against the hash the record binds, then plan the
    # search window around the nominal key frame.
    jobs = []  # (sid, video, key_abs, [abs frames], still_path)
    fails = []
    incomplete = []
    for probe in probes:
        sid = probe["shot_id"]
        if sid not in seg_of:
            fails.append(f"{sid}: not present in segments.json")
            continue
        video, start_frame, fps, shot_frames = seg_of[sid]
        still = stills_dir / probe["key_still"]
        if not still.exists():
            incomplete.append(
                f"{sid}: key still missing: {still}")
            continue
        want_hash = probe.get("key_still_sha256")
        if isinstance(want_hash, str) and want_hash:
            got_hash = hashlib.sha256(
                still.read_bytes()).hexdigest()
            if got_hash != want_hash:
                fails.append(
                    f"{sid}: the key still at {still} does not "
                    f"match the SHA-256 the preflight record "
                    f"binds for it — the reference set is "
                    f"altered, refusing to judge against it")
                continue
        bound = probe["frame_in_shot"]
        probe_in_shot = bound
        if shot_frames is not None and bound >= shot_frames - 1:
            offset = (a.key_offset_frames if a.key_offset_frames
                      is not None
                      else int(round(a.key_holdback_s * fps)))
            probe_in_shot = max(0, bound - offset)
            print(f"NOTE {sid}: bound frame is the shot's last "
                  f"frame ({bound}); the nominal key frame is "
                  f"{probe_in_shot} (key still sits {offset} "
                  f"frames before the boundary crossfade)")
        key_abs = start_frame + probe_in_shot
        if shot_frames is not None:
            lo = max(start_frame,
                     key_abs - det["window_before_frames"])
            hi = min(start_frame + shot_frames - 1,
                     key_abs + det["window_after_frames"])
        else:
            lo = key_abs - det["window_before_frames"]
            hi = key_abs + det["window_after_frames"]
        jobs.append((sid, video, key_abs,
                     list(range(lo, hi + 1)), still))

    by_video = {}
    for sid, video, key_abs, window, still in jobs:
        slot = by_video.setdefault(video, {})
        for f in window:
            slot.setdefault(f, []).append((sid, key_abs, still))

    checked = 0
    matched = 0
    # Phase 2: one decode per segment, segments judged
    # concurrently, results applied in by_video order.
    videos = list(by_video)
    if len(videos) > 1:
        import os
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=max(1, min(
                len(videos), os.cpu_count() or 1))) as ex:
            futs = [ex.submit(judge_video, v, by_video[v], jobs, det)
                    for v in videos]
            outcomes = [f.result() for f in futs]
    else:
        outcomes = [judge_video(v, by_video[v], jobs, det)
                    for v in videos]
    for video, (records, extract_failed) in zip(videos, outcomes):
        if extract_failed is not None:
            for sid in extract_failed:
                fails.append(
                    f"{sid}: could not extract any window "
                    f"frame from {video}")
            continue
        for sid, ok, line, reason, _v in records:
            if ok is None:
                fails.append(
                    f"{sid}: could not extract any window "
                    f"frame from {video}")
                continue
            checked += 1
            if ok:
                matched += 1
                print(f"OK {sid}: {line}")
            else:
                fails.append(
                    f"{sid}: no frame in the search window "
                    f"reproduces the preflight still "
                    f"(best: {line}) — {reason}; treat as "
                    f"an infrastructure bug (font load, "
                    f"library sync, or asset drift), not a "
                    f"creative difference")
    for line in incomplete:
        print("INCOMPLETE:", line)
    print(f"determinism summary: compared={checked} "
          f"matched={matched} failed={len(fails)}")
    if incomplete:
        print(f"DETERMINISM INCOMPLETE ({len(incomplete)} "
              f"probe(s) without a resolvable key still)")
        return 2
    if fails:
        print(f"DETERMINISM FAIL ({len(fails)}):")
        for f in fails:
            print("  -", f)
        return 1
    print(f"determinism OK: {checked} probes match their "
          f"preflight stills")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
