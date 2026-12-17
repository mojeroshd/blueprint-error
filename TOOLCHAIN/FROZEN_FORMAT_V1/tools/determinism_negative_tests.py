#!/usr/bin/env python3
"""FROZEN FORMAT — negative tests for the determinism
spot-check's frame extraction and probe frame (post-E8 fix
build, 2026-11-24; shora synthesis item 6 / Duck's regression
requirement).

The shipped checker false-failed E8's full render 66/66 for
two measured reasons (E8 full-render record, determinism
block): (1) it extracted probe frames with `ffmpeg -ss <t>`,
which lands on wrong frames for edit-list-carrying MP4s
under ffmpeg 8.1.2; (2) it probed each shot's LAST frame,
while the key still shows the frame 0.4 s before the shot
end (dur - 13 at 30 fps) and the last frame sits inside the
boundary crossfade.

This fixture reproduces BOTH conditions synthetically:
  * an MP4 that carries an edit list (libx264 B-frames make
    the muxer write an elst; asserted from the file bytes);
  * two shots whose last 12 frames crossfade toward the next
    shot's colour, so the last frame provably differs from
    the key still while the key frame matches it exactly;
  * every frame a distinct solid colour computed from its
    index (R = 37g mod 256, G = 91g mod 256), so an extracted
    frame's identity is provable from its pixels.

  LEGACY (the shipped method, replicated inline: -ss at the
       bound last frame) -> FAILs both shots on identical
       content (the E8 false FAIL)
  GOOD new tool on the same fixture -> PASS
  GOOD new tool, probe bound mid-shot -> PASS at the bound
       frame (non-last bindings are kept)
  BAD  new tool, one still tampered -> FAIL (a genuine
       difference is still caught)

Programme item (g), lib-2.17 — the normalised model:
  PHASE a still taken 11 frames before the bound (last)
       frame -> PASS (the temporal window finds the matched
       frame; the E14 KineticStatement class)
  RELOC the record + stills copied to a fresh directory,
       the recorded stills_dir pointing at a path that does
       not exist here, no --stills-dir -> PASS (the
       reference set travels with the record)
  MISSING no resolvable stills -> exit 2 (INCOMPLETE)
  PLANT-NUMBER a still whose card value differs from the
       film frame -> FAIL (structural judge)
  PLANT-CROP a still translated 30 px against the film
       frame -> FAIL (different crop)
  PLANT-HASH a still altered after the record bound its
       sha256 -> FAIL (altered reference, refused before
       comparison)
  EDGE-HYSTERESIS near-threshold edges smoothed under the
       edge threshold by the encode (E21_07 dense aerial:
       exact frame 20.0% binary disagreement, missed-edge
       median gradient 42 vs threshold 40) -> edge metric
       PASSes with weak-edge support; the same texture
       translated 5 px -> edge metric still FAILs; and
       (CR29) both shapes judged through the CLI on an
       ENCODED film: strong bars collapsed to weak support
       -> CLI FAILs naming edge disagreement, the smoothed
       texture -> CLI PASSes

Usage: python3 tools/determinism_negative_tests.py
Exit 0 when every expectation holds.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
DETERMINISM = HERE / "determinism_check.py"

FPS = 30
DUR = 60            # frames per shot
XFADE = 12          # boundary crossfade length, frames
W, H = 320, 180


def frame_color(g: int):
    return ((37 * g) % 256, (91 * g) % 256, 128)


def shot_frame(shot: int, local: int) -> Image.Image:
    """Shot `shot`, frame `local`: the shot's own colour for
    its global index, crossfading over the last XFADE frames
    toward the NEXT shot's opening colour."""
    g = shot * DUR + local
    own = np.array(frame_color(g), dtype=np.float64)
    if local >= DUR - XFADE:
        nxt = np.array(frame_color((shot + 1) * DUR),
                       dtype=np.float64)
        alpha = (local - (DUR - XFADE) + 1) / (XFADE + 1)
        own = own * (1 - alpha) + nxt * alpha
    return Image.new("RGB", (W, H), tuple(own.astype(int)))


def run(cmd):
    return subprocess.run([str(c) for c in cmd],
                          capture_output=True, text=True)


def legacy_verdict(video: Path, start: int, bound: int,
                   still: Path) -> float:
    """The shipped checker's method, verbatim in miniature:
    ffmpeg -ss at (start + bound) / fps, golden metric,
    0.5% threshold. Returns the changed-pixel percentage."""
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "f.png"
        r = run(["ffmpeg", "-loglevel", "error", "-ss",
                 f"{(start + bound) / FPS:.3f}", "-i",
                 str(video), "-frames:v", "1", "-y", str(out)])
        if r.returncode != 0 or not out.exists():
            return 100.0
        a = np.asarray(Image.open(still).convert("RGB")
                       ).astype(np.int16)
        b = np.asarray(Image.open(out).convert("RGB")
                       ).astype(np.int16)
        delta = np.abs(a - b).max(axis=2)
        return float((delta > 8).mean() * 100)


def main() -> int:
    fails = []

    def expect(name, cond, detail=""):
        print(f"{'PASS' if cond else 'FAIL'}: {name}"
              + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            fails.append(f"{name}: {detail}")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        frames_dir = td / "frames"
        frames_dir.mkdir()
        for shot in range(2):
            for local in range(DUR):
                shot_frame(shot, local).save(
                    frames_dir / f"f{shot * DUR + local:04d}.png")
        video = td / "seg.mp4"
        r = run(["ffmpeg", "-loglevel", "error", "-y",
                 "-framerate", str(FPS), "-i",
                 str(frames_dir / "f%04d.png"),
                 "-c:v", "libx264", "-crf", "10",
                 "-pix_fmt", "yuv420p", str(video)])
        expect("fixture video builds", r.returncode == 0,
               r.stderr[-300:])
        if r.returncode != 0:
            return 1
        expect("fixture MP4 carries an edit list (elst)",
               b"elst" in video.read_bytes())

        stills = td / "stills"
        stills.mkdir()
        # Key stills show the key frame: dur - 13, the still
        # extraction's 0.4 s holdback frame.
        for shot, sid in enumerate(["T-A", "T-B"]):
            shot_frame(shot, DUR - 13).save(
                stills / f"{sid}__final.png")
        segments = td / "segments.json"
        segments.write_text(json.dumps([{
            "video": str(video), "fps": FPS,
            "shots": [{"shot_id": "T-A", "start_frame": 0},
                      {"shot_id": "T-B", "start_frame": DUR}]}]))
        record = td / "record.json"
        record.write_text(json.dumps({"probes": [
            {"shot_id": sid, "key_still": f"{sid}__final.png",
             "frame_in_shot": DUR - 1, "fps": FPS}
            for sid in ["T-A", "T-B"]]}))

        # Frame identity is provable from pixels: the frame
        # the new extraction must land on (T-A key frame,
        # global 47) has exactly its computed colour, and the
        # crossfading last frame (59) does not.
        out = td / "probe47.png"
        run(["ffmpeg", "-y", "-v", "error", "-i", str(video),
             "-vf", "select='eq(n\\,47)'", "-vsync", "0",
             str(out)])
        px = Image.open(out).convert("RGB").getpixel((4, 4))
        want = frame_color(47)
        expect("frame-number extraction lands on frame 47 "
               "(pixel identity)",
               all(abs(px[i] - want[i]) <= 8 for i in range(3)),
               f"pixel {px} vs computed {want}")

        # LEGACY: the shipped method false-fails this
        # identical content (the E8 defect, reproduced).
        for shot, sid in enumerate(["T-A", "T-B"]):
            pct = legacy_verdict(video, shot * DUR, DUR - 1,
                                 stills / f"{sid}__final.png")
            expect(f"LEGACY -ss at the last frame FAILs {sid} "
                   f"on identical content (old verdict)",
                   pct > 0.5, f"legacy diff {pct:.3f}%")

        # GOOD: the repaired tool passes the same fixture.
        r = run([sys.executable, DETERMINISM,
                 "--segments", segments,
                 "--preflight-record", record,
                 "--stills-dir", stills])
        expect("GOOD determinism: edit-list MP4 + crossfade, "
               "key-frame probes match (new verdict)",
               r.returncode == 0,
               r.stdout[-500:] + r.stderr[-300:])

        # GOOD: a probe bound mid-shot keeps its bound frame.
        shot_frame(0, 20).save(stills / "T-A__mid.png")
        mid_record = td / "record-mid.json"
        mid_record.write_text(json.dumps({"probes": [
            {"shot_id": "T-A", "key_still": "T-A__mid.png",
             "frame_in_shot": 20, "fps": FPS}]}))
        r = run([sys.executable, DETERMINISM,
                 "--segments", segments,
                 "--preflight-record", mid_record,
                 "--stills-dir", stills])
        expect("GOOD determinism: mid-shot bound frame is "
               "probed as bound",
               r.returncode == 0,
               r.stdout[-500:] + r.stderr[-300:])

        # PHASE (item (g)): a still taken 11 frames before
        # the bound last frame passes — the temporal window
        # finds the matched frame (E14's KineticStatement
        # class: probes bound at frames-2 escaped the old
        # holdback rule and were probed inside the exit
        # animation).
        shot_frame(0, DUR - 13 - 11).save(
            stills / "T-A__phase.png")
        phase_record = td / "record-phase.json"
        phase_record.write_text(json.dumps({"probes": [
            {"shot_id": "T-A", "key_still": "T-A__phase.png",
             "frame_in_shot": DUR - 1, "fps": FPS}]}))
        r = run([sys.executable, DETERMINISM,
                 "--segments", segments,
                 "--preflight-record", phase_record,
                 "--stills-dir", stills])
        expect("PHASE determinism: still 11 frames before "
               "the bound frame matches inside the window",
               r.returncode == 0 and "offset -11" in r.stdout,
               r.stdout[-500:] + r.stderr[-300:])

        # RELOC (item (g)): the record + stills copied to a
        # fresh directory; the copied record's stills_dir
        # names a path that does not exist on this machine;
        # no --stills-dir passed. The reference set travels
        # with the record.
        import shutil
        reloc = td / "relocated"
        (reloc / "stills").mkdir(parents=True)
        for sid in ["T-A", "T-B"]:
            shutil.copy2(stills / f"{sid}__final.png",
                         reloc / "stills" / f"{sid}__final.png")
        reloc_record = reloc / "preflight-record.json"
        reloc_record.write_text(json.dumps({
            "stills_dir": "/nonexistent/other-machine/stills",
            "probes": [
                {"shot_id": sid,
                 "key_still": f"{sid}__final.png",
                 "frame_in_shot": DUR - 1, "fps": FPS}
                for sid in ["T-A", "T-B"]]}))
        r = run([sys.executable, DETERMINISM,
                 "--segments", segments,
                 "--preflight-record", reloc_record])
        expect("RELOC determinism: stills resolved beside "
               "the record, stale recorded path ignored",
               r.returncode == 0,
               r.stdout[-500:] + r.stderr[-300:])

        # MISSING (item (g)): no resolvable stills at all —
        # INCOMPLETE (exit 2), never a silent pass.
        empty = td / "empty-stills"
        empty.mkdir()
        r = run([sys.executable, DETERMINISM,
                 "--segments", segments,
                 "--preflight-record", record,
                 "--stills-dir", empty])
        expect("MISSING determinism: unresolvable stills "
               "exit 2 INCOMPLETE",
               r.returncode == 2 and "INCOMPLETE" in r.stdout,
               r.stdout[-500:] + r.stderr[-300:])

        # PLANT-HASH (item (g)): a record that binds the
        # still's sha256 refuses an altered still before
        # any comparison.
        import hashlib
        pristine = (stills / "T-A__final.png").read_bytes()
        hash_record = td / "record-hash.json"
        hash_record.write_text(json.dumps({"probes": [
            {"shot_id": "T-A", "key_still": "T-A__final.png",
             "frame_in_shot": DUR - 1, "fps": FPS,
             "key_still_sha256":
                 hashlib.sha256(pristine).hexdigest()}]}))
        img = Image.open(stills / "T-A__final.png").convert("RGB")
        img.putpixel((0, 0), (1, 2, 3))
        img.save(stills / "T-A__final.png")
        r = run([sys.executable, DETERMINISM,
                 "--segments", segments,
                 "--preflight-record", hash_record,
                 "--stills-dir", stills])
        expect("PLANT-HASH determinism: a still altered "
               "after its hash was bound is refused",
               r.returncode == 1 and "reference set is altered"
               in r.stdout,
               r.stdout[-500:] + r.stderr[-300:])
        shot_frame(0, DUR - 13).save(stills / "T-A__final.png")

        # PLANT-NUMBER / PLANT-CROP (item (g)): structured
        # mini-fixtures whose film frames are generated
        # here, so the plant is exact.
        def mini_fixture(name, film_img, still_img):
            d = td / name
            (d / "frames").mkdir(parents=True)
            for i in range(30):
                film_img.save(d / "frames" / f"f{i:03d}.png")
            vid = d / "seg.mp4"
            rr = run(["ffmpeg", "-loglevel", "error", "-y",
                      "-framerate", str(FPS), "-i",
                      str(d / "frames" / "f%03d.png"),
                      "-c:v", "libx264", "-crf", "10",
                      "-pix_fmt", "yuv420p", str(vid)])
            assert rr.returncode == 0, rr.stderr
            (d / "stills").mkdir()
            still_img.save(d / "stills" / "T-C__final.png")
            seg = d / "segments.json"
            seg.write_text(json.dumps([{
                "video": str(vid), "fps": FPS,
                "shots": [{"shot_id": "T-C",
                           "start_frame": 0}]}]))
            rec = d / "record.json"
            rec.write_text(json.dumps({"probes": [
                {"shot_id": "T-C",
                 "key_still": "T-C__final.png",
                 "frame_in_shot": 10, "fps": FPS}]}))
            return run([sys.executable, DETERMINISM,
                        "--segments", seg,
                        "--preflight-record", rec,
                        "--stills-dir", d / "stills"])

        # A card whose value block differs (a changed
        # number): the film shows the full-width value bar,
        # the still shows a shorter one.
        card_film = Image.new("RGB", (W, H), (245, 245, 245))
        card_still = Image.new("RGB", (W, H), (245, 245, 245))
        for x in range(40, 280):
            for y in range(70, 110):
                card_film.putpixel((x, y), (20, 20, 20))
        for x in range(40, 160):
            for y in range(70, 110):
                card_still.putpixel((x, y), (20, 20, 20))
        r = mini_fixture("plant-number", card_film, card_still)
        expect("PLANT-NUMBER determinism: a changed card "
               "value is refused",
               r.returncode == 1,
               r.stdout[-500:] + r.stderr[-300:])

        # A still translated 30 px against the film frame
        # (a moved crop): phase correlation measures the
        # shift and the judge refuses it.
        # Non-periodic texture (a periodic pattern aliases
        # under phase correlation — a 30 px shift of a 32 px
        # period reads as 2 px; natural content is not
        # periodic, and the fixture must not be either).
        rng = np.random.default_rng(20261205)
        blocks = rng.integers(0, 256, size=(H // 10, (W + 60) // 10, 3),
                              dtype=np.uint8)
        canvas = Image.fromarray(
            np.repeat(np.repeat(blocks, 10, axis=0), 10,
                      axis=1)).convert("RGB")
        crop_film = canvas.crop((0, 0, W, H))
        crop_still = canvas.crop((30, 0, W + 30, H))
        r = mini_fixture("plant-crop", crop_film, crop_still)
        expect("PLANT-CROP determinism: a 30 px translated "
               "still is refused as a different crop",
               r.returncode == 1 and "different crop"
               in r.stdout,
               r.stdout[-500:] + r.stderr[-300:])

        # EDGE-HYSTERESIS (E21 r9): sparse near-threshold
        # edges (48-gray steps, gradient just over the 40
        # edge threshold) contrast-smoothed by the encode
        # to 0.82x (gradient ~39, under the threshold but
        # over the 25 support) must not read as structural
        # disagreement; a 5 px translation of the same
        # texture must still exceed the spec's 20% cap.
        sys.path.insert(0, str(HERE))
        import determinism_check as _dc
        rng_e = np.random.default_rng(7)
        tex = np.full((540, 960), 120.0)
        for _ in range(300):
            x = int(rng_e.integers(0, 920))
            y = int(rng_e.integers(0, 500))
            w = int(rng_e.integers(8, 40))
            h = int(rng_e.integers(6, 30))
            tex[y:y + h, x:x + w] = 120 + rng_e.choice(
                [-48, 48])
        smoothed = 120 + (tex - 120) * 0.82
        e_smooth, _ = _dc.edge_disagree(tex, smoothed)
        expect("EDGE-HYSTERESIS encode-smoothed "
               "near-threshold edges pass the edge metric",
               e_smooth <= 20.0, f"edge {e_smooth:.2f}%")
        e_shift, _ = _dc.edge_disagree(
            tex, np.roll(tex, 5, axis=1))
        expect("EDGE-HYSTERESIS 5 px translated texture "
               "still fails the edge metric",
               e_shift > 20.0, f"edge {e_shift:.2f}%")
        # CR29: strong 2 px bars (28/228, gradient 200)
        # collapsed to 115/141 (gradient 26 > 25 support)
        # are a content change, not encode smoothing.
        bars = np.full((540, 960), 120.0)
        bars2 = bars.copy()
        for k in range(0, 60, 4):
            bars[240:300, 450 + k:452 + k] = 28
            bars[240:300, 452 + k:454 + k] = 228
            bars2[240:300, 450 + k:452 + k] = 115
            bars2[240:300, 452 + k:454 + k] = 141
        e_bars, _ = _dc.edge_disagree(bars, bars2)
        expect("EDGE-HYSTERESIS strong edge collapsed to weak "
               "support still fails the edge metric (CR29)",
               e_bars > 20.0, f"edge {e_bars:.2f}%")
        # CR29 through the real consumer: the array check
        # above still passes if judge() stops enforcing
        # edge disagreement, so encode both shapes and let
        # the CLI judge the decoded film frames against
        # the reference still.
        def _gray_img(a):
            return Image.fromarray(
                np.clip(a, 0, 255).astype(np.uint8)
            ).convert("RGB")
        r = mini_fixture("edge-collapsed", _gray_img(bars2),
                         _gray_img(bars))
        expect("EDGE-HYSTERESIS encoded collapsed-edge film "
               "is refused by the CLI for edge disagreement "
               "(CR29)",
               r.returncode == 1
               and "edge disagreement" in r.stdout,
               r.stdout[-500:] + r.stderr[-300:])
        r = mini_fixture("edge-smoothed", _gray_img(smoothed),
                         _gray_img(tex))
        expect("EDGE-HYSTERESIS encoded smoothed film "
               "passes the CLI (control)",
               r.returncode == 0,
               r.stdout[-500:] + r.stderr[-300:])

        # BAD: a genuinely different still is still caught.
        Image.new("RGB", (W, H), (250, 250, 250)).save(
            stills / "T-B__final.png")
        r = run([sys.executable, DETERMINISM,
                 "--segments", segments,
                 "--preflight-record", record,
                 "--stills-dir", stills])
        expect("BAD determinism: a tampered still is caught",
               r.returncode == 1 and "DETERMINISM FAIL" in r.stdout,
               r.stdout[-500:] + r.stderr[-300:])

    print()
    if fails:
        print(f"DETERMINISM NEGATIVE TESTS: FAIL ({len(fails)})")
        for f in fails:
            print(" -", f)
        return 1
    print("DETERMINISM NEGATIVE TESTS: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
