#!/usr/bin/env python3
"""FROZEN FORMAT v1 — tests for tools/build_stills_pack.py.

The pack is what the stills_review record (rules D14/F8) hashes,
so its failure modes are completeness failures:

  * a complete stills set -> exit 0; pack.json's sheet hashes
    and questions hash match the files on disk; the muted-probe
    questions carry the expected readings from the manifest
    (NumberCard amount + line, MapShot title + narration) and
    no question for a template without a key reading
  * one shot without a still -> exit 1 naming the shot (a pack
    missing shots must never assemble)
  * post-render (--film) pack: the extracted PNGs and the
    sheet crops show the film's own pixels at each shot's
    start/mid/final moments (distinguishable colour per
    probe, never the caller stills); a stale still retained
    in the output dir is not admitted; manifest fps missing
    or disagreeing with the film's measured fps fails; a
    short shot's probes stay inside the shot; concurrent
    builds sharing one output dir publish one coherent pack

Usage: python3 tools/stills_pack_negative_tests.py (exit 0 = pass)
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent


def run(args):
    return subprocess.run([sys.executable, *args], capture_output=True,
                          text=True)


def make_film(path, segments, fps=30):
    """A film whose colour changes per segment, so a frame
    extracted at the wrong moment is visibly the wrong
    colour. segments: [(duration_s, (r, g, b)), ...]."""
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for dur, (r, g, b) in segments:
        cmd += ["-f", "lavfi", "-i",
                f"color=c=0x{r:02x}{g:02x}{b:02x}"
                f":s=320x180:d={dur}:r={fps}"]
    cmd += ["-filter_complex",
            f"concat=n={len(segments)}:v=1:a=0",
            "-pix_fmt", "yuv420p", str(path)]
    subprocess.run(cmd, check=True, capture_output=True)


def mean_color(img, box=None):
    if box:
        img = img.crop(box)
    px = list(img.convert("RGB").getdata())
    return tuple(sum(c[i] for c in px) / len(px) for i in range(3))


def color_dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def is_color(img, want, box=None):
    """Mean colour within codec/JPEG tolerance of `want`
    (the palette colours are >140 apart, so 45 cannot
    confuse one probe moment with another)."""
    return color_dist(mean_color(img, box), want) < 45


def case_args(td, manifest, shotlist, cues, out_name="pack"):
    """Write one case's inputs; return (base CLI args, out)."""
    stills = td / "stills"; stills.mkdir(exist_ok=True)
    pm = td / "manifest.json"; pm.write_text(json.dumps(manifest))
    ps = td / "shotlist.json"; ps.write_text(json.dumps(shotlist))
    pc = td / "cues.json"; pc.write_text(json.dumps(cues))
    out = td / out_name
    return ([str(HERE / "build_stills_pack.py"),
             "--stills-dir", str(stills), "--manifest", str(pm),
             "--shotlist", str(ps), "--cues", str(pc),
             "--out", str(out)], out)


def pack_of(out):
    return json.loads((out / "pack.json").read_text())


def still_path(out, pack, sid, lab):
    """Film-still path resolved through pack.json (content-
    addressed names, CR8) — the reader contract."""
    for detail in pack["shots_detail"]:
        if detail["shot_id"] == sid:
            for name in detail["stills"]:
                if name.startswith(f"{sid}__{lab}-"):
                    return out / "film-stills" / name
    raise AssertionError(f"no {sid} {lab} still in pack")


def questions_of(out, pack):
    return {q["qid"]: q for q in json.loads(
        (out / pack["questions_file"]).read_text())["questions"]}


def sheet_crop(sheet, row, col):
    """Centre box of one thumbnail on a contact sheet.
    Layout constants mirror build_stills_pack.draw_sheet;
    the PIXELS inside are the evidence being judged."""
    row_h = 34 + 248 + 6 + 72 + 24
    x = 24 + 14 + col * (440 + 14)
    y = 64 + row * row_h + 34
    return (x + 140, y + 70, x + 180, y + 110)


def main() -> int:
    failures = []

    def expect(name, cond, detail=""):
        print(("PASS " if cond else "FAIL ") + name
              + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            failures.append(name)

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        stills = td / "stills"; stills.mkdir()
        for name in ("N1__start.png", "N1__final.png",
                     "M1__end.png", "P1.png"):
            Image.new("RGB", (640, 360), (120, 110, 95)).save(
                stills / name)
        manifest = {"env": {"width": 960, "height": 540, "fps": 30},
                    "shots": [
                        {"shot_id": "N1", "template": "NumberCard",
                         "elements": [
                             {"id": "N1:value", "kind": "text",
                              "text": "$1.2 MILLION"},
                             {"id": "N1:value-label", "kind": "text",
                              "text": "REGISTERED TREASURE"}]},
                        {"shot_id": "M1", "template": "MapShot",
                         "elements": [
                             {"id": "M1:label", "kind": "text",
                              "text": "THE NEW GOLD CAME BY SEA"}]},
                        {"shot_id": "P1", "template": "PhotoFull",
                         "elements": [
                             {"id": "P1:photo", "kind": "photo",
                              "text": ""}]}]}
        shotlist = {"shots": [
            {"shot_id": "N1", "template": "NumberCard",
             "start_frame": 0, "end_frame": 300,
             "narration_sentence_ids": ["s1"]},
            {"shot_id": "M1", "template": "MapShot",
             "start_frame": 300, "end_frame": 600,
             "narration_sentence_ids": ["s2"]},
            {"shot_id": "P1", "template": "PhotoFull",
             "start_frame": 600, "end_frame": 900,
             "narration_sentence_ids": ["s3"]}]}
        cues = {"sentences": [
            {"id": "s1", "text": "One point two million dollars."},
            {"id": "s2",
             "text": "Down the Pacific, across Panama, up the "
                     "Atlantic."},
            {"id": "s3", "text": "The ship herself."}]}
        pm = td / "manifest.json"; pm.write_text(json.dumps(manifest))
        ps = td / "shotlist.json"; ps.write_text(json.dumps(shotlist))
        pc = td / "cues.json"; pc.write_text(json.dumps(cues))
        out = td / "pack"
        base = [str(HERE / "build_stills_pack.py"),
                "--stills-dir", str(stills), "--manifest", str(pm),
                "--shotlist", str(ps), "--cues", str(pc),
                "--out", str(out)]

        r = run(base)
        ok = r.returncode == 0 and (out / "pack.json").exists()
        expect("pack builds from a complete stills set", ok,
               r.stdout[-200:] + r.stderr[-200:])
        if ok:
            pack = json.loads((out / "pack.json").read_text())
            sheets_ok = all(
                hashlib.sha256(
                    (out / s["file"]).read_bytes()).hexdigest()
                == s["sha256"] for s in pack["sheets"])
            q_bytes = (out / pack["questions_file"]).read_bytes()
            expect("pack hash chain matches the files on disk",
                   sheets_ok and hashlib.sha256(
                       q_bytes).hexdigest() == pack["questions_sha256"]
                   and pack["shots"] == 3)
            qs = {q["qid"]: q for q in
                  json.loads(q_bytes)["questions"]}
            n1 = qs.get("Q-N1", {})
            m1 = qs.get("Q-M1", {})
            expect("muted-probe questions carry the expected readings",
                   n1.get("expected", {}).get("amount")
                   == "$1.2 MILLION"
                   and n1.get("expected", {}).get("line")
                   == "REGISTERED TREASURE"
                   and n1.get("key_still") == "N1__final.png"
                   and m1.get("expected", {}).get("title")
                   == "THE NEW GOLD CAME BY SEA"
                   and "Panama" in " ".join(
                       m1.get("expected", {}).get("narration", []))
                   and "Q-P1" not in qs,
                   json.dumps(qs)[:300])

        # Post-render pack, judged on PIXELS: each shot's
        # start/mid/final third of the film is a different
        # colour, all far from the brown caller stills, so a
        # pack showing caller stills or frames from the
        # wrong moment fails here even with right filenames.
        palette = [(255, 0, 0), (0, 255, 0), (0, 0, 255),
                   (255, 255, 0), (255, 0, 255), (0, 255, 255),
                   (255, 128, 0), (128, 0, 255), (255, 255, 255)]
        film = td / "final.mp4"
        make_film(film, [(10 / 3, c) for c in palette], fps=30)
        # Stale stills retained in the output dir from some
        # other film: the pack must not admit them (the old
        # rescan let N1__final-old.png win the key still).
        stale = out / "film-stills"; stale.mkdir(exist_ok=True)
        for name in ("N1__final-old.png", "M1__start-old.png"):
            Image.new("RGB", (320, 180), (120, 110, 95)).save(
                stale / name)
        r = run(base + ["--film", str(film)])
        pack2 = json.loads((out / "pack.json").read_text()) \
            if r.returncode == 0 else {}
        expect("post-render pack binds exact film hash",
               pack2.get("inputs", {}).get("film_sha256")
               == hashlib.sha256(film.read_bytes()).hexdigest()
               and [n.rsplit("-", 1)[0]
                    for n in pack2["shots_detail"][0]["stills"]]
               == ["N1__start", "N1__mid", "N1__final"]
               and not (stale / "N1__final-old.png").exists()
               and not (stale / "M1__start-old.png").exists(),
               r.stdout[-200:] + r.stderr[-200:])
        if r.returncode == 0:
            labels = ("start", "mid", "final")
            pngs_ok = all(
                is_color(Image.open(
                    still_path(out, pack2, sid, lab)),
                    palette[row * 3 + col])
                for row, sid in enumerate(("N1", "M1", "P1"))
                for col, lab in enumerate(labels))
            sheet = Image.open(out / pack2["sheets"][0]["file"])
            crops_ok = all(
                is_color(sheet, palette[row * 3 + col],
                         sheet_crop(sheet, row, col))
                for row in range(3) for col in range(3))
            qs2 = questions_of(out, pack2)
            expect("extracted stills and sheet crops show the "
                   "film's pixels at each probe moment, not "
                   "the caller stills",
                   pngs_ok and crops_ok
                   and qs2.get("Q-N1", {}).get("key_still")
                   .startswith("N1__final-"),
                   f"pngs={pngs_ok} crops={crops_ok}")
        published = (out / "pack.json").read_bytes()
        # Measured fps vs manifest: a 24 fps film under a
        # 30 fps manifest must fail, not extract at either
        # rate; a manifest with no fps must fail, not
        # silently become 30. Neither failure may disturb
        # the pack already published in the output dir.
        film24 = td / "film24.mp4"
        make_film(film24, [(5, (0, 0, 255))], fps=24)
        r = run(base + ["--film", str(film24)])
        expect("post-render pack refuses a film whose "
               "measured fps disagrees with the manifest",
               r.returncode == 1 and "fps" in r.stdout
               and (out / "pack.json").read_bytes() == published,
               r.stdout[-200:] + r.stderr[-200:])
        nofps = dict(manifest, env={"width": 960, "height": 540})
        pm2 = td / "manifest-nofps.json"
        pm2.write_text(json.dumps(nofps))
        base2 = [str(HERE / "build_stills_pack.py"),
                 "--stills-dir", str(stills),
                 "--manifest", str(pm2), "--shotlist", str(ps),
                 "--cues", str(pc), "--out", str(out)]
        r = run(base2 + ["--film", str(film)])
        expect("post-render pack refuses a manifest with no "
               "fps instead of assuming 30",
               r.returncode == 1 and "fps" in r.stdout
               and (out / "pack.json").read_bytes() == published,
               r.stdout[-200:] + r.stderr[-200:])
        bad = td / "bad.mp4"; bad.write_bytes(b"film-bytes")
        r = run(base + ["--film", str(bad)])
        expect("post-render pack refuses a film it cannot "
               "extract review frames from (CR27)",
               r.returncode == 1, r.stdout[-200:])
        (stills / "P1.png").unlink()
        r = run(base)
        expect("a shot without a still fails the build, named",
               r.returncode == 1 and "P1" in r.stdout,
               r.stdout[-200:] + r.stderr[-200:])

    # ---- stability build, hardening (d) -------------------------
    # The E7 F8 pack printed empty "SAYS:" lines and "0.0s-0.0s"
    # headers because the builder read only the episode-build
    # dialect (sentences / start_frame / narration_sentence_ids)
    # while the episode's real inputs were the validator dialect
    # (spans / start-end / narration.cue_ids). Both dialects must
    # produce real lines and windows. The same round: ShareDonut
    # expected readings come from the shotlist props (the donut's
    # manifest elements carry no ':seg-' ids — E7's Q-E7_48
    # expected was EMPTY), and probes print chronologically with
    # the held-final frame last.
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        stills = td / "stills"; stills.mkdir()
        for name in ("D1__final.png", "D1__start.png", "D1__mid.png",
                     "S1__end.png"):
            Image.new("RGB", (640, 360), (120, 110, 95)).save(
                stills / name)
        manifest = {"env": {"width": 960, "height": 540, "fps": 30},
                    "shots": [
                        {"shot_id": "D1", "template": "ShareDonut",
                         "elements": [
                             {"id": "D1:photo", "kind": "photo",
                              "text": ""}]},
                        {"shot_id": "S1", "template": "PhotoFull",
                         "elements": [
                             {"id": "S1:photo", "kind": "photo",
                              "text": ""}]}]}
        shotlist = {"shots": [
            {"shot_id": "D1", "template": "ShareDonut",
             "start": 0.0, "end": 6.0, "duration_s": 6.0,
             "narration": {"cue_id": "C1"},
             "props": {"title": {"text": "WHERE THE GOLD WENT"},
                       "chart": {
                           "segments": [
                               {"label": "INSURERS", "value": 8,
                                "valueText": "8%"},
                               {"label": "DIVERS", "value": 92,
                                "valueText": "92%"}],
                           "total": {"label": "LOCATED GOLD",
                                     "value": 100,
                                     "valueText": "100%"}}}},
            {"shot_id": "S1", "template": "PhotoFull",
             "start": 6.0, "end": 12.0, "duration_s": 6.0,
             "narration": {"cue_id": "C2"}}]}
        cues = {"spans": [
            {"id": "C1", "span_start": 0.0, "span_end": 6.0,
             "text": "The insurers took eight percent."},
            {"id": "C2", "span_start": 6.0, "span_end": 12.0,
             "text": "The ship herself."}]}
        pm = td / "manifest.json"; pm.write_text(json.dumps(manifest))
        ps = td / "shotlist.json"; ps.write_text(json.dumps(shotlist))
        pc = td / "cues.json"; pc.write_text(json.dumps(cues))
        out = td / "pack"
        r = run([str(HERE / "build_stills_pack.py"),
                 "--stills-dir", str(stills), "--manifest", str(pm),
                 "--shotlist", str(ps), "--cues", str(pc),
                 "--out", str(out)])
        ok = r.returncode == 0 and (out / "pack.json").exists()
        expect("pack builds from validator-dialect inputs", ok,
               r.stdout[-200:] + r.stderr[-200:])
        if ok:
            pack = json.loads((out / "pack.json").read_text())
            detail = {d["shot_id"]: d
                      for d in pack.get("shots_detail", [])}
            d1 = detail.get("D1", {})
            expect("validator-dialect rows carry the spoken line "
                   "and the real time window",
                   d1.get("says") == "The insurers took eight "
                                     "percent."
                   and d1.get("span") == "0.0s–6.0s",
                   json.dumps(d1)[:200])
            expect("probes are chronological, held-final last",
                   d1.get("stills") == ["D1__start.png",
                                        "D1__mid.png",
                                        "D1__final.png"],
                   json.dumps(d1.get("stills")))
            qs = questions_of(out, pack)
            exp = qs.get("Q-D1", {}).get("expected", {})
            expect("ShareDonut expected reading comes from the "
                   "shotlist props (title, values, total)",
                   exp.get("title") == "WHERE THE GOLD WENT"
                   and exp.get("values") == ["INSURERS 8%",
                                             "DIVERS 92%"]
                   and exp.get("total") == "LOCATED GOLD 100%",
                   json.dumps(exp)[:200])

    # ---- measured fps drives the extraction offsets ----------
    # A 24 fps film with a 24 fps manifest and frame-dialect
    # shots (3 s each): probes must land at 24 fps moments.
    # Extracting at an assumed 30 would put M1's start probe
    # at 2.8 s (N1's last colour) instead of 3.5 s (M1's
    # first colour), so the pixels decide.
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        palette = [(255, 0, 0), (0, 255, 0), (0, 0, 255),
                   (255, 255, 0), (255, 0, 255), (0, 255, 255),
                   (255, 128, 0), (128, 0, 255), (255, 255, 255)]
        film = td / "film24.mp4"
        make_film(film, [(1, c) for c in palette], fps=24)
        manifest = {"env": {"width": 960, "height": 540,
                            "fps": 24},
                    "shots": [{"shot_id": s, "elements": []}
                              for s in ("N1", "M1", "P1")]}
        shotlist = {"shots": [
            {"shot_id": sid, "template": "PhotoFull",
             "start_frame": i * 72, "end_frame": (i + 1) * 72}
            for i, sid in enumerate(("N1", "M1", "P1"))]}
        base, out = case_args(td, manifest, shotlist,
                              {"sentences": []})
        r = run(base + ["--film", str(film)])
        pack24 = pack_of(out) if r.returncode == 0 else {}
        ok = r.returncode == 0 and all(
            is_color(Image.open(
                still_path(out, pack24, sid, lab)),
                palette[row * 3 + col])
            for row, sid in enumerate(("N1", "M1", "P1"))
            for col, lab in enumerate(("start", "mid", "final")))
        expect("extraction offsets use the film's measured "
               "24 fps, proven by probe pixels", ok,
               r.stdout[-200:] + r.stderr[-200:])

    # ---- short shots: probes stay inside the shot ------------
    # B is 0.3 s: the nominal start probe (1.4 s) is in C
    # and the nominal final probe (0.867 s) is in A. Every
    # B still must show B's colour. A degenerate window
    # (end <= start) fails instead of sampling a neighbour.
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        film = td / "short.mp4"
        make_film(film, [(1, (255, 0, 0)), (0.3, (0, 255, 0)),
                         (1.7, (0, 0, 255))], fps=30)
        manifest = {"env": {"width": 960, "height": 540,
                            "fps": 30},
                    "shots": [{"shot_id": s, "elements": []}
                              for s in ("A", "B", "C")]}
        shotlist = {"shots": [
            {"shot_id": "A", "template": "PhotoFull",
             "start": 0.0, "end": 1.0},
            {"shot_id": "B", "template": "PhotoFull",
             "start": 1.0, "end": 1.3},
            {"shot_id": "C", "template": "PhotoFull",
             "start": 1.3, "end": 3.0}]}
        base, out = case_args(td, manifest, shotlist,
                              {"sentences": []})
        r = run(base + ["--film", str(film)])
        pack_short = pack_of(out) if r.returncode == 0 else {}
        want = {"A": (255, 0, 0), "B": (0, 255, 0),
                "C": (0, 0, 255)}
        ok = r.returncode == 0 and all(
            is_color(Image.open(
                still_path(out, pack_short, sid, lab)), colour)
            for sid, colour in want.items()
            for lab in ("start", "mid", "final"))
        expect("short shot's probes are clamped inside it, "
               "no neighbour frames", ok,
               r.stdout[-200:] + r.stderr[-200:])
        # CR 6425046859: the clamped probes carry their
        # ACTUAL coordinates — B is frames 0..8 of its
        # shot; start clamps to frame 0, the spread mid
        # extracts frame 4, final the latest eligible
        # frame 8,
        # never a fixed +12f/mid/last guess.
        _b_probes = next(
            (d.get("probes") or []
             for d in pack_short.get("shots_detail", [])
             if d.get("shot_id") == "B"), [])
        expect("clamped short-shot probes record actual "
               "frame coordinates",
               [pr["frame_in_shot"] for pr in _b_probes]
               == [0, 4, 8]
               and [pr["label"] for pr in _b_probes]
               == ["start", "mid", "final"],
               str(_b_probes))
        shotlist["shots"][1]["end"] = 1.0
        base, out = case_args(td, manifest, shotlist,
                              {"sentences": []},
                              out_name="pack-degenerate")
        r = run(base + ["--film", str(film)])
        expect("degenerate shot window fails the build",
               r.returncode == 1 and "B" in r.stdout,
               r.stdout[-200:] + r.stderr[-200:])

    # ---- decoded image and recorded coordinates together -----
    # CR 6426069946: solid shot colours cannot distinguish
    # adjacent frames, so a builder saving frame 5 while
    # recording frame 4 passed both the pixel check and
    # the coordinate check. Here every source frame
    # carries a distinct marker (white bar width encodes
    # the global frame index) over its shot colour; each
    # probe PNG's marker must identify the frame named by
    # BOTH frame_in_shot and timestamp_s, and the shot
    # colour must still match (neighbouring-shot check).
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        frames = td / "frames"; frames.mkdir()
        from PIL import ImageDraw
        for i in range(90):
            base = (255, 0, 0) if i < 30 else \
                (0, 255, 0) if i < 39 else (0, 0, 255)
            im = Image.new("RGB", (320, 180), base)
            ImageDraw.Draw(im).rectangle(
                [0, 0, (i + 1) * 3 - 1, 19],
                fill=(255, 255, 255))
            im.save(frames / f"f{i:03d}.png")
        film = td / "marker.mkv"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-framerate",
             "30", "-i", str(frames / "f%03d.png"),
             "-c:v", "ffv1", "-pix_fmt", "bgr0", str(film)],
            check=True, capture_output=True)
        manifest = {"env": {"fps": 30}, "shots": [
            {"shot_id": s, "elements": []}
            for s in ("A", "B", "C")]}
        shotlist = {"shots": [
            {"shot_id": "A", "template": "PhotoFull",
             "start": 0.0, "end": 1.0},
            {"shot_id": "B", "template": "PhotoFull",
             "start": 1.0, "end": 1.3},
            {"shot_id": "C", "template": "PhotoFull",
             "start": 1.3, "end": 3.0}]}
        base, out = case_args(td, manifest, shotlist,
                              {"sentences": []})
        r = run(base + ["--film", str(film)])
        pack_m = pack_of(out) if r.returncode == 0 else {}
        starts = {"A": 0, "B": 30, "C": 39}
        colours = {"A": (255, 0, 0), "B": (0, 255, 0),
                   "C": (0, 0, 255)}
        marker_ok = r.returncode == 0
        detail_m = r.stdout[-200:] + r.stderr[-200:]
        for detail in pack_m.get("shots_detail", []):
            sid = detail["shot_id"]
            for probe in detail.get("probes", []):
                img = Image.open(
                    out / "film-stills" / probe["file"]) \
                    .convert("RGB")
                width = sum(
                    1 for x in range(320)
                    if all(c > 200 for c in
                           img.getpixel((x, 10))))
                decoded = round(width / 3) - 1
                named = starts[sid] \
                    + probe["frame_in_shot"]
                if decoded != named or abs(
                        probe["timestamp_s"]
                        - decoded / 30) > 1e-9 or not \
                        is_color(img, colours[sid],
                                 (150, 90, 170, 110)):
                    marker_ok = False
                    detail_m = (
                        f"{sid} {probe['label']}: marker "
                        f"frame {decoded}, recorded "
                        f"frame_in_shot "
                        f"{probe['frame_in_shot']} "
                        f"timestamp_s "
                        f"{probe['timestamp_s']}")
        expect("each probe PNG's frame marker matches its "
               "recorded frame_in_shot and timestamp_s",
               marker_ok
               and len(pack_m.get("shots_detail", [])) == 3,
               detail_m)

    # ---- shot windows past the decoded video / off-grid ------
    # CR 6426069946: a 9.8 s film satisfies all three
    # probes of a 10 s shot (final probe ~9.567 s) while
    # the sheet claims 0.0s-10.0s; and a film whose
    # average fps matches but whose frames sit off the
    # constant grid records coordinates naming frames
    # other than the PNGs. Both must fail before
    # publishing; the complete window must still build.
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        film = td / "short98.mp4"
        make_film(film, [(9.8, (255, 0, 0))], fps=30)
        manifest = {"env": {"fps": 30}, "shots": [
            {"shot_id": "N1", "elements": []}]}
        shotlist = {"shots": [
            {"shot_id": "N1", "template": "PhotoFull",
             "start": 0.0, "end": 10.0}]}
        base, out = case_args(td, manifest, shotlist,
                              {"sentences": []})
        r = run(base + ["--film", str(film)])
        expect("shot window past the decoded video fails, "
               "nothing published",
               r.returncode == 1
               and "extends past the decoded video"
               in r.stdout
               and not (out / "pack.json").exists(),
               r.stdout[-300:] + r.stderr[-200:])
        shotlist["shots"][0]["end"] = 9.8
        base, out = case_args(td, manifest, shotlist,
                              {"sentences": []},
                              out_name="pack-complete")
        r = run(base + ["--film", str(film)])
        expect("shot window exactly covering the decoded "
               "video still builds (three probes kept)",
               r.returncode == 0
               and len(pack_of(out)["shots_detail"][0]
                       ["probes"]) == 3,
               r.stdout[-300:] + r.stderr[-200:])
        # Average fps matches the manifest (24) but frames
        # were re-timed after frame 29: off the constant
        # grid the probe coordinates assume.
        vfr = td / "vfr.mp4"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
             "-i", "color=c=red:s=320x180:d=2:r=30",
             "-vf",
             "setpts='if(gte(N,30),PTS+0.5/TB,PTS)'",
             "-fps_mode", "vfr", "-pix_fmt", "yuv420p",
             str(vfr)], check=True, capture_output=True)
        manifest24 = {"env": {"fps": 24}, "shots": [
            {"shot_id": "N1", "elements": []}]}
        shotlist24 = {"shots": [
            {"shot_id": "N1", "template": "PhotoFull",
             "start": 0.0, "end": 2.5}]}
        base, out = case_args(td, manifest24, shotlist24,
                              {"sentences": []},
                              out_name="pack-vfr")
        r = run(base + ["--film", str(vfr)])
        expect("off-grid frame timestamps fail before "
               "extraction, nothing published",
               r.returncode == 1
               and "off the constant" in r.stdout
               and not (out / "pack.json").exists(),
               r.stdout[-300:] + r.stderr[-200:])
        import build_stills_pack as _bsp_tl
        try:
            _bsp_tl.measured_film_timeline(
                td / "missing.mp4", 30)
            _tl_raised = False
        except ValueError:
            _tl_raised = True
        expect("unmeasurable film coverage refuses, never "
               "passes; measured coverage is exact",
               _tl_raised
               and abs(_bsp_tl.measured_film_timeline(
                   film, 30) - 9.8) < 0.001)

    # ---- concurrent builds sharing one output dir ------------
    # Two builds for different films (solid red vs solid
    # blue), same inputs and output dir, launched together.
    # Whichever publishes last, the published pack must be
    # coherent: its film hash, film-stills pixels, sheet
    # pixels and sheet hashes all from that one film.
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        manifest = {"env": {"width": 960, "height": 540,
                            "fps": 30},
                    "shots": [{"shot_id": s, "elements": []}
                              for s in ("N1", "M1", "P1")]}
        shotlist = {"shots": [
            {"shot_id": sid, "template": "PhotoFull",
             "start_frame": i * 300, "end_frame": (i + 1) * 300}
            for i, sid in enumerate(("N1", "M1", "P1"))]}
        base, out = case_args(td, manifest, shotlist,
                              {"sentences": []})
        films = {}
        for name, colour in (("red", (255, 0, 0)),
                             ("blue", (0, 0, 255))):
            f = td / f"{name}.mp4"
            make_film(f, [(30, colour)], fps=30)
            films[hashlib.sha256(f.read_bytes()).hexdigest()] \
                = colour
            films[name] = f
        procs = [subprocess.Popen(
                     [sys.executable, *base, "--film",
                      str(films[name])],
                     stdout=subprocess.PIPE,
                     stderr=subprocess.PIPE, text=True)
                 for name in ("red", "blue")]
        results = [p.communicate() for p in procs]
        pack = json.loads((out / "pack.json").read_text()) \
            if all(p.returncode == 0 for p in procs) else {}
        colour = films.get(
            pack.get("inputs", {}).get("film_sha256"))
        sheet = Image.open(
            out / pack["sheets"][0]["file"]) if colour \
            else None
        ok = colour is not None and all(
            hashlib.sha256((out / s["file"]).read_bytes())
            .hexdigest() == s["sha256"]
            for s in pack["sheets"]) and all(
            is_color(Image.open(
                still_path(out, pack, sid, lab)), colour)
            for sid in ("N1", "M1", "P1")
            for lab in ("start", "mid", "final")) and all(
            is_color(sheet, colour, sheet_crop(sheet, row, col))
            for row in range(3) for col in range(3))
        expect("concurrent builds sharing an output dir "
               "publish one coherent pack, frames unmixed", ok,
               " ".join(r[0][-120:] + r[1][-120:]
                        for r in results))

    # Short / one-frame shots: probes chronological, in-shot.
    import build_stills_pack as _bsp
    _one = _bsp.sample_times(10 / 30, 11 / 30, 30)
    expect("one-frame shot probes all on its sole frame",
           all(abs(t - 10 / 30) < 1e-9 for _l, t in _one),
           str(_one))
    _short = _bsp.sample_times(0.0, 10 / 30, 30)
    expect("short-shot probes chronological, final latest",
           [t for _l, t in _short] == sorted(
               t for _l, t in _short)
           and abs(_short[-1][1] - 9 / 30) < 1e-9, str(_short))
    try:
        _bsp.shot_window_s({"start_frame": 0, "end_frame": 30},
                           None)
        _raised = False
    except ValueError:
        _raised = True
    expect("frame dialect without fps refuses, never guesses",
           _raised)
    # Opus PR8: one still file belongs to ONE shot — the
    # longest matching shot_id. N1__final.png must not also
    # serve shot N1 (prefix) when N1__final is its own shot,
    # and duplicate shot_ids in the shotlist fail the build.
    with tempfile.TemporaryDirectory() as td2:
        td2 = Path(td2)
        sd = td2 / "stills"; sd.mkdir()
        for name in ("N1__final.png", "N1.png"):
            Image.new("RGB", (64, 36), (90, 90, 90)).save(
                sd / name)
        got = _bsp.shot_stills(sd, ["N1", "N1__final"])
        expect("still assigned to longest shot_id only (dedupe)",
               [pr.path.name for pr in got.get("N1", [])]
               == ["N1.png"]
               and [pr.path.name
                    for pr in got.get("N1__final", [])]
               == ["N1__final.png"]
               and all(pr.frame_in_shot is None
                       and pr.timestamp_s is None
                       for prs in got.values() for pr in prs),
               str(got))
        # Stale cleanup: a pre-render pack published over an
        # earlier film pack removes its film-stills.
        manifest = {"env": {"fps": 30}, "shots": [
            {"shot_id": "N1", "elements": []}]}
        shotlist = {"shots": [
            {"shot_id": "N1", "template": "PhotoFull",
             "start": 0.0, "end": 10.0}]}
        args, out = case_args(td2, manifest, shotlist,
                              {"sentences": []})
        stale = out / "film-stills"
        stale.mkdir(parents=True)
        (stale / "OLD__final.png").write_bytes(b"stale")
        r = run(args)
        expect("pre-render publish removes stale film-stills",
               r.returncode == 0
               and not (stale / "OLD__final.png").exists(),
               r.stdout + r.stderr)
        dup = {"shots": [shotlist["shots"][0],
                         dict(shotlist["shots"][0])]}
        args2, _o2 = case_args(td2, manifest, dup,
                               {"sentences": []},
                               out_name="pack2")
        r2 = run(args2)
        expect("duplicate shot_id fails the build",
               r2.returncode != 0
               and "duplicate" in (r2.stdout + r2.stderr),
               r2.stdout + r2.stderr)
    # CR8: seek floored to microseconds, never rounded
    # past the intended frame's PTS.
    expect("seek_arg floors, never rounds up",
           _bsp.seek_arg(2 / 30) == "0.066666"
           and _bsp.seek_arg(14 / 30) == "0.466666"
           and _bsp.seek_arg(0.0) == "0.000000")
    # CR8 one-frame shot, judged on pixels: frame 2 is
    # green, frame 3 blue; every probe must show green.
    with tempfile.TemporaryDirectory() as td3:
        td3 = Path(td3)
        frames = td3 / "frames"; frames.mkdir()
        for i, colour in enumerate(
                [(255, 0, 0), (255, 255, 0), (0, 255, 0),
                 (0, 0, 255), (255, 0, 255)]):
            Image.new("RGB", (320, 180), colour).save(
                frames / f"f{i:02d}.png")
        film1 = td3 / "oneframe.mp4"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-framerate", "30",
             "-i", str(frames / "f%02d.png"),
             "-pix_fmt", "yuv420p", str(film1)],
            check=True, capture_output=True)
        manifest = {"env": {"fps": 30}, "shots": [
            {"shot_id": "N1", "elements": []}]}
        shotlist = {"shots": [
            {"shot_id": "N1", "template": "PhotoFull",
             "start_frame": 2, "end_frame": 3}]}
        args, out = case_args(td3, manifest, shotlist,
                              {"sentences": []})
        r = run(args + ["--film", str(film1)])
        pack1 = pack_of(out) if r.returncode == 0 else {}
        expect("one-frame shot extracts its sole frame, "
               "never the next",
               r.returncode == 0 and all(
                   is_color(Image.open(
                       still_path(out, pack1, "N1", lab)),
                       (0, 255, 0))
                   for lab in ("start", "mid", "final")),
               r.stdout[-200:] + r.stderr[-200:])
    # CR8 publish as one generation: sabotage the questions
    # replace (destination pre-created as a directory) after
    # sheets moved — the previous pack.json and every file
    # it references must survive byte-true. Then two more
    # generations: previous referenced files retained one
    # generation, pruned after the next.
    with tempfile.TemporaryDirectory() as td4:
        td4 = Path(td4)
        def manifest_n(n):
            return {"env": {"fps": 30}, "shots": [
                {"shot_id": "N1", "template": "NumberCard",
                 "elements": [
                     {"id": "N1:value", "kind": "text",
                      "text": f"${n}"},
                     {"id": "N1:value-label", "kind": "text",
                      "text": "HELD"}]}]}
        manifest = manifest_n(1)
        shotlist = {"shots": [
            {"shot_id": "N1", "template": "NumberCard",
             "start": 0.0, "end": 10.0}]}
        args, out = case_args(td4, manifest, shotlist,
                              {"sentences": []})
        stills4 = td4 / "stills"
        gens = []
        for gi, colour in enumerate(
                [(255, 0, 0), (0, 255, 0), (0, 0, 255),
                 (255, 255, 0)], start=1):
            Image.new("RGB", (320, 180), colour).save(
                stills4 / "N1__final.png")
            (td4 / "manifest.json").write_text(
                json.dumps(manifest_n(gi)))
            r = run(args)
            assert r.returncode == 0, r.stdout + r.stderr
            gens.append(pack_of(out))
            if len(gens) == 1:
                # Sabotage generation 2's questions replace.
                Image.new("RGB", (320, 180), (0, 255, 0)).save(
                    stills4 / "N1__final.png")
                # Learn gen2's questions name from a dry
                # build into a scratch out, then block it.
                args_s, out_s = case_args(
                    td4, manifest_n(2), shotlist,
                    {"sentences": []}, out_name="scratch")
                # case_args rewrote stills dir inputs only;
                # scratch shares the same stills.
                r_s = run(args_s)
                assert r_s.returncode == 0, r_s.stdout
                q_name = pack_of(out_s)["questions_file"]
                (out / q_name).mkdir()
                before = (out / "pack.json").read_bytes()
                r_bad = run(args)
                gen1 = gens[0]
                referenced = [s["file"] for s in gen1["sheets"]] \
                    + [gen1["questions_file"]]
                expect("sabotaged publish leaves previous "
                       "generation coherent",
                       r_bad.returncode != 0
                       and (out / "pack.json").read_bytes()
                       == before
                       and all(
                           hashlib.sha256(
                               (out / s["file"]).read_bytes())
                           .hexdigest() == s["sha256"]
                           for s in gen1["sheets"])
                       and (out / gen1["questions_file"])
                       .is_file(),
                       r_bad.stdout[-200:] + r_bad.stderr[-200:])
                (out / q_name).rmdir()
        # gens: 1 red, 2 green, 3 blue, 4 yellow published.
        expect("previous generation retained, older pruned",
               all((out / s["file"]).is_file()
                   for s in gens[2]["sheets"])
               and not any((out / s["file"]).exists()
                           for s in gens[0]["sheets"]
                           if s["file"] not in
                           {x["file"] for x in gens[3]["sheets"]}
                           | {x["file"] for x in gens[2]["sheets"]}),
               str([g["sheets"] for g in gens]))
    # CR8 pack still hashes: helper verdicts.
    _pack = {"shots_detail": [{
        "shot_id": "N1",
        "stills_sha256": {"N1__final.png": "a" * 64}}]}
    expect("pack_stills_problems: match passes, tamper/"
           "missing/extra/absent-hash fail named",
           _bsp.pack_stills_problems(
               _pack, {"N1__final.png": "a" * 64}) == []
           and any("changed" in p for p in
                   _bsp.pack_stills_problems(
                       _pack, {"N1__final.png": "b" * 64}))
           and any("missing" in p for p in
                   _bsp.pack_stills_problems(_pack, {}))
           and any("does not show" in p for p in
                   _bsp.pack_stills_problems(
                       _pack, {"N1__final.png": "a" * 64,
                               "X.png": "c" * 64}))
           and _bsp.pack_stills_problems(
               {"shots_detail": [{"shot_id": "N1"}]},
               {"N1__final.png": "a" * 64}) != [])
    # CR8 review: (a) a pre-render publish over a film
    # pack retains the previous pack's film frames (only
    # frames referenced by neither pack are pruned, so
    # the next publish removes them); (b) a reader
    # holding pack_reader_lock keeps its generation for
    # its whole window — two publishes launched meanwhile
    # wait instead of pruning its frames; (c) the film
    # by_shot mapping consumers judge comes from the
    # pack's film frames, labels start/mid/final.
    import time as _time
    with tempfile.TemporaryDirectory() as td5:
        td5 = Path(td5)
        manifest = {"env": {"fps": 30}, "shots": [
            {"shot_id": "N1", "elements": []}]}
        shotlist = {"shots": [
            {"shot_id": "N1", "template": "PhotoFull",
             "start": 0.0, "end": 10.0}]}
        args, out = case_args(td5, manifest, shotlist,
                              {"sentences": []})
        Image.new("RGB", (320, 180), (120, 110, 95)).save(
            td5 / "stills" / "N1__final.png")
        film5 = td5 / "film.mp4"
        make_film(film5, [(10, (255, 0, 0))], fps=30)
        r = run(args + ["--film", str(film5)])
        assert r.returncode == 0, r.stdout + r.stderr
        pack_a = pack_of(out)
        a_frames = [out / "film-stills" / n
                    for n in pack_a["shots_detail"][0]["stills"]]
        _by = _bsp.film_stills_by_shot(pack_a, out)
        def _raises(pack):
            try:
                _bsp.film_stills_by_shot(pack, out)
            except ValueError:
                return True
            return False
        _probe_rec = {"label": "final",
                      "file": "../escape.png",
                      "timestamp_s": 9.5, "frame_in_shot": 285}
        _traversal_raised = _raises(
            {"shots_detail": [{"shot_id": "N1",
                               "stills": ["../escape.png"],
                               "probes": [_probe_rec]}]})
        _no_probes_raised = _raises(
            {"shots_detail": [{"shot_id": "N1", "stills":
                               pack_a["shots_detail"][0]
                               ["stills"]}]})
        _mismatch = json.loads(json.dumps(pack_a))
        _mismatch["shots_detail"][0]["probes"][2][
            "frame_in_shot"] = "299"
        _bad_coord_raised = _raises(_mismatch)
        # CR 6425046859: a ten-second shot at 30 fps —
        # start +12f, mid frame 150, final frame 287 (not
        # the last frame 299), timestamps the frames' PTS.
        expect("film by_shot maps the pack's film frames "
               "with actual probe coordinates, bad packs "
               "refused",
               [pr.label for pr in _by.get("N1", [])]
               == ["start", "mid", "final"]
               and [pr.frame_in_shot for pr in _by["N1"]]
               == [12, 150, 287]
               and all(abs(pr.timestamp_s
                           - pr.frame_in_shot / 30) < 1e-9
                       for pr in _by["N1"])
               and all(pr.path.parent == out / "film-stills"
                       and pr.path.is_file()
                       for pr in _by["N1"])
               and _bsp.key_still(_by["N1"]).name
               == a_frames[-1].name
               and _bsp.key_still_entry(
                   _by["N1"]).frame_in_shot == 287
               and _traversal_raised
               and _no_probes_raised
               and _bad_coord_raised,
               str(_by))
        r = run(args)  # pre-render publish over the film pack
        expect("pre-render publish retains previous film "
               "pack's frames for its readers",
               r.returncode == 0
               and all(p.is_file() for p in a_frames),
               r.stdout + r.stderr)
        r = run(args)  # next publish: referenced by neither
        expect("frames referenced by neither pack are "
               "still pruned",
               r.returncode == 0
               and not any(p.exists() for p in a_frames),
               r.stdout + r.stderr)
        r = run(args + ["--film", str(film5)])
        assert r.returncode == 0, r.stdout + r.stderr
        with _bsp.pack_reader_lock(out):
            procs = [subprocess.Popen(
                         [sys.executable, *args],
                         stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True)
                     for _ in range(2)]
            _time.sleep(2)
            _blocked = all(p.poll() is None for p in procs) \
                and all(p.is_file() for p in a_frames)
        _results = [p.communicate(timeout=60) for p in procs]
        expect("reader lock holds its generation across "
               "two publishes; prune resumes after release",
               _blocked
               and all(p.returncode == 0 for p in procs)
               and not any(p.exists() for p in a_frames),
               " ".join(o[-120:] + e[-120:]
                        for o, e in _results))
    # CR 6425046859 probe coordinates: the frame ffmpeg
    # at-or-after seek actually returns.
    expect("probe_coordinate is the extracted frame, "
           "not a fixed guess",
           _bsp.probe_coordinate(10 - 13 / 30, 0.0, 30)
           == (287 / 30, 287)
           and _bsp.probe_coordinate(1.0, 1.0, 30)
           == (1.0, 0)
           and _bsp.probe_coordinate(1.15, 1.0, 30)
           == (35 / 30, 5)
           and _bsp.probe_coordinate(0.51, 0.0, 30)
           == (16 / 30, 16),
           str([_bsp.probe_coordinate(t, a, 30)
                for t, a in ((10 - 13 / 30, 0.0),
                             (1.15, 1.0), (0.51, 0.0))]))
    # CR 6425046859 architecture minors: (a) the digest is
    # acknowledged at the commit point, before pruning,
    # and a prune failure leaves a committed-but-uncleaned
    # pack, never a stranded generation; (b) the reviewer
    # resolves questions_file from pack.json and verifies
    # its digest — a stale fixed-name questions.json
    # beside the pack is never the answer.
    with tempfile.TemporaryDirectory() as td6:
        td6 = Path(td6)
        staging6 = td6 / "staging"; staging6.mkdir()
        out6 = td6 / "out"; out6.mkdir()
        q_bytes6 = b'{"questions": []}\n'
        q_name6 = "questions-" + hashlib.sha256(
            q_bytes6).hexdigest()[:12] + ".json"
        sheet6 = "sheet-00-aaaaaaaaaaaa.jpg"
        (staging6 / sheet6).write_bytes(b"sheet")
        (staging6 / q_name6).write_bytes(q_bytes6)
        pack6 = {"sheets": [{"file": sheet6,
                             "sha256": hashlib.sha256(
                                 b"sheet").hexdigest()}],
                 "questions_file": q_name6,
                 "questions_sha256": hashlib.sha256(
                     q_bytes6).hexdigest(),
                 "shots_detail": []}
        (staging6 / "pack.json").write_text(
            json.dumps(pack6) + "\n")
        stale6 = out6 / "sheet-99-cccccccccccc.jpg"
        stale6.write_bytes(b"stale")
        (out6 / "questions.json").write_bytes(b"stale gen")
        _ack6 = []
        def _on_commit6(digest):
            _ack6.append((
                digest,
                (out6 / "pack.json").is_file()
                and hashlib.sha256(
                    (out6 / "pack.json").read_bytes())
                .hexdigest() == digest,
                stale6.exists()))
        _real_unlink = Path.unlink
        def _sabotaged_unlink(self, missing_ok=False):
            if self.name == stale6.name:
                raise OSError("prune sabotaged")
            return _real_unlink(self, missing_ok=missing_ok)
        Path.unlink = _sabotaged_unlink
        try:
            _pub6 = _bsp.publish(
                staging6, out6, [sheet6], False, q_name6,
                on_commit=_on_commit6)
        finally:
            Path.unlink = _real_unlink
        expect("publish acknowledges the digest at commit, "
               "prune failure cannot strand the pack",
               len(_ack6) == 1 and _ack6[0][1]
               and _ack6[0][2]
               and _pub6["committed"]
               and _pub6["pack_sha256"] == _ack6[0][0]
               and any(stale6.name in e
                       for e in _pub6["prune_errors"])
               and stale6.exists()
               and not (out6 / "questions.json").exists()
               and (out6 / q_name6).is_file(),
               f"ack={_ack6} pub={_pub6}")
        (out6 / "questions.json").write_bytes(
            b"previous generation")
        def _q_raises(pack):
            try:
                _bsp.resolve_questions_file(pack, out6)
            except ValueError:
                return True
            return False
        _tampered6 = dict(pack6, questions_sha256="0" * 64)
        _missing6 = dict(
            pack6, questions_file="questions-"
            + "d" * 12 + ".json")
        _escape6 = dict(pack6,
                        questions_file="../questions.json")
        expect("reviewer resolves questions_file from "
               "pack.json, digest verified, stale "
               "questions.json ignored",
               _bsp.resolve_questions_file(pack6, out6)
               == out6 / q_name6
               and _q_raises(_tampered6)
               and _q_raises(_missing6)
               and _q_raises(_escape6),
               str(pack6))
    # CR 6426069946: acknowledgment failure is not
    # publication failure. on_commit runs after pack.json
    # is replaced; its flushed write raising
    # BrokenPipeError must not skip pruning or raise as
    # if nothing committed — the committed digest returns
    # with an explicit notification_error. The CLI, with
    # stdout unavailable (/dev/full), reports the
    # committed pack on stderr and still exits 0.
    with tempfile.TemporaryDirectory() as td7:
        td7 = Path(td7)
        staging7 = td7 / "staging"; staging7.mkdir()
        out7 = td7 / "out"; out7.mkdir()
        q_bytes7 = b'{"questions": []}\n'
        q_name7 = "questions-" + hashlib.sha256(
            q_bytes7).hexdigest()[:12] + ".json"
        sheet7 = "sheet-00-aaaaaaaaaaaa.jpg"
        (staging7 / sheet7).write_bytes(b"sheet")
        (staging7 / q_name7).write_bytes(q_bytes7)
        pack7 = {"sheets": [{"file": sheet7,
                             "sha256": hashlib.sha256(
                                 b"sheet").hexdigest()}],
                 "questions_file": q_name7,
                 "questions_sha256": hashlib.sha256(
                     q_bytes7).hexdigest(),
                 "shots_detail": []}
        (staging7 / "pack.json").write_text(
            json.dumps(pack7) + "\n")
        stale7 = out7 / "sheet-99-cccccccccccc.jpg"
        stale7.write_bytes(b"stale")
        def _boom(digest):
            raise BrokenPipeError("reader closed the pipe")
        _pub7 = _bsp.publish(
            staging7, out7, [sheet7], False, q_name7,
            on_commit=_boom)
        expect("acknowledgment failure: pack committed, "
               "pruning ran, digest returned with "
               "notification_error",
               _pub7["committed"]
               and "BrokenPipeError"
               in (_pub7["notification_error"] or "")
               and _pub7["prune_errors"] == []
               and not stale7.exists()
               and hashlib.sha256(
                   (out7 / "pack.json").read_bytes())
               .hexdigest() == _pub7["pack_sha256"],
               str(_pub7))
        manifest7 = {"env": {"fps": 30}, "shots": [
            {"shot_id": "N1", "elements": []}]}
        shotlist7 = {"shots": [
            {"shot_id": "N1", "template": "PhotoFull",
             "start": 0.0, "end": 10.0}]}
        args7, out7cli = case_args(
            td7, manifest7, shotlist7, {"sentences": []},
            out_name="pack-cli")
        Image.new("RGB", (320, 180), (120, 110, 95)).save(
            td7 / "stills" / "N1__final.png")
        with open("/dev/full", "wb") as _full:
            r7 = subprocess.run(
                [sys.executable, *args7], stdout=_full,
                stderr=subprocess.PIPE, text=True)
        _digest7 = hashlib.sha256(
            (out7cli / "pack.json").read_bytes()) \
            .hexdigest() if (out7cli / "pack.json") \
            .exists() else ""
        expect("CLI with stdout unavailable reports the "
               "committed pack on stderr, exits 0, never "
               "implies publication failed",
               r7.returncode == 0
               and "stills pack committed" in r7.stderr
               and _digest7 and _digest7 in r7.stderr
               and "only the notification was lost"
               in r7.stderr,
               f"rc={r7.returncode} stderr={r7.stderr[-300:]}")
    # CR 6425046859: an unanchored headline group is not
    # counted bindable — the audit never judges it, so it
    # must not inflate the acoustic coverage denominator
    # and refuse a packet whose judged reveals all pass.
    # The anchor rule is word_sync_audit's own helper,
    # called from both places.
    import still_preflight as _sp
    import word_sync_audit as _wsa
    _hl_sl = {"shots": [{
        "shot_id": "E22_02", "template": "KineticStatement",
        "start": 100.0, "end": 110.0, "duration_s": 10.0,
        "props": {"statement": {
            "text": "PAYMENT FOLLOWED UNRELATED WORDS",
            "headline": True,
            "groups": [
                {"text": "PAYMENT FOLLOWED", "at": 0.5},
                {"text": "UNRELATED WORDS", "at": 5.0}],
            "out": 10.0}}}]}
    _hl_asr = [{"word": "payment", "start": 100.5,
                "end": 100.9}]
    _hl_sil = [(105.0, 105.5)]
    _v, _s = _wsa.audit(_hl_sl, _hl_asr, 0.05, 0.20,
                        silences=_hl_sil)
    _exact = _sp._bindable_reveal_count(
        _hl_sl, 0.05, asr_words=_hl_asr, silences=_hl_sil)
    _potential = _sp._bindable_reveal_count(_hl_sl, 0.05)
    expect("unanchored headline group excluded from the "
           "bindable denominator, judged reveals pass",
           _v == [] and _s["headline_reveals"] == 1
           and _s["acoustic_checked"] == 1
           and _exact == 1 and _potential == 2
           and not _sp._acoustic_unchecked(
               _hl_sil, _exact, _s["acoustic_checked"]),
           f"v={_v} stats={_s} exact={_exact} "
           f"potential={_potential}")
    # Anchored only through the acoustic onset (stamp in
    # the pause): counted with silences measured, exactly
    # as the audit judges it. Stamp-only matching misses
    # the anchor, but the word IS spoken in the shot, so
    # the group stays in the denominator as an unchecked
    # reveal (CR 6426069946) instead of vanishing.
    _ac_sl = {"shots": [{
        "shot_id": "E22_03", "template": "KineticStatement",
        "start": 100.0, "end": 110.0, "duration_s": 10.0,
        "props": {"statement": {
            "text": "GOLD RESERVE", "headline": True,
            "groups": [{"text": "GOLD RESERVE",
                        "at": 0.9}],
            "out": 10.0}}}]}
    _ac_asr = [{"word": "gold", "start": 100.0,
                "end": 101.4}]
    _ac_sil = [(100.0, 100.9)]
    _v2, _s2 = _wsa.audit(_ac_sl, _ac_asr, 0.05, 0.20,
                          silences=_ac_sil)
    expect("headline group anchored at the acoustic "
           "onset counts in both audit and denominator",
           _v2 == [] and _s2["acoustic_checked"] == 1
           and _sp._bindable_reveal_count(
               _ac_sl, 0.05, asr_words=_ac_asr,
               silences=_ac_sil) == 1
           and _sp._bindable_reveal_count(
               _ac_sl, 0.05, asr_words=_ac_asr,
               silences=None) == 1
           and _wsa.headline_group_anchor(
               {"text": "GOLD RESERVE", "at": 0.9},
               100.0, _ac_asr, _ac_sil) is not None,
           f"v={_v2} stats={_s2}")
    # CR 6426069946: a spoken-but-mistimed headline must
    # not be removed from coverage. GOLD RESERVE appears
    # at 2.0 s into the shot but is spoken at 5.0 s,
    # after measured silence — the anchor helper rejects
    # it, yet dropping it from the denominator let the
    # layer PASS on GLOBAL alone. It stays counted, so
    # coverage is INCOMPLETE. The same words spoken only
    # in the NEXT shot keep the unspoken-paraphrase
    # exemption above.
    _mt_sl = {"shots": [{
        "shot_id": "E22_02", "template": "KineticStatement",
        "start": 100.0, "end": 110.0, "duration_s": 10.0,
        "props": {"statement": {
            "text": "GLOBAL GOLD RESERVE",
            "headline": True,
            "groups": [
                {"text": "GLOBAL", "at": 0.1},
                {"text": "GOLD RESERVE", "at": 2.0}],
            "out": 10.0}}}]}
    _mt_asr = [{"word": "global", "start": 100.1,
                "end": 100.5},
               {"word": "gold", "start": 105.0,
                "end": 105.3},
               {"word": "reserve", "start": 105.4,
                "end": 105.9}]
    _mt_sil = [(101.0, 104.8)]
    _v3, _s3 = _wsa.audit(_mt_sl, _mt_asr, 0.05, 0.20,
                          silences=_mt_sil)
    _mt_exact = _sp._bindable_reveal_count(
        _mt_sl, 0.05, asr_words=_mt_asr,
        silences=_mt_sil)
    _next_asr = [_mt_asr[0],
                 {"word": "gold", "start": 115.0,
                  "end": 115.3},
                 {"word": "reserve", "start": 115.4,
                  "end": 115.9}]
    expect("spoken-but-mistimed headline stays in "
           "coverage (INCOMPLETE, never PASS on the rest); "
           "words spoken only in the next shot stay exempt",
           _v3 == [] and _s3["acoustic_checked"] == 1
           and _mt_exact == 2
           and _sp._acoustic_unchecked(
               _mt_sil, _mt_exact, _s3["acoustic_checked"])
           and _sp._bindable_reveal_count(
               _mt_sl, 0.05, asr_words=_next_asr,
               silences=_mt_sil) == 1,
           f"v={_v3} stats={_s3} exact={_mt_exact}")
    # CR PR #8 review 6430401364: the same mistimed
    # shape with an accented headline — CAFÉ revealed
    # at 2.0 s, ASR "cafe" spoken at 5.0 s after
    # measured silence. ASCII tokenisation turned
    # CAFÉ into "caf", never matching "cafe", so the
    # group dropped from the denominator and coverage
    # PASSed on GLOBAL alone. Normalised tokens keep
    # it counted (INCOMPLETE); spoken only in the
    # next shot, it stays exempt; revealed at the
    # spoken time, the anchor binds.
    _cafe_sl = {"shots": [{
        "shot_id": "E22_02", "template": "KineticStatement",
        "start": 100.0, "end": 110.0, "duration_s": 10.0,
        "props": {"statement": {
            "text": "GLOBAL CAFÉ", "headline": True,
            "groups": [
                {"text": "GLOBAL", "at": 0.1},
                {"text": "CAFÉ", "at": 2.0}],
            "out": 10.0}}}]}
    _cafe_asr = [{"word": "global", "start": 100.1,
                  "end": 100.5},
                 {"word": "cafe", "start": 105.0,
                  "end": 105.3}]
    _v4, _s4 = _wsa.audit(_cafe_sl, _cafe_asr, 0.05,
                          0.20, silences=_mt_sil)
    _cafe_exact = _sp._bindable_reveal_count(
        _cafe_sl, 0.05, asr_words=_cafe_asr,
        silences=_mt_sil)
    expect("accented spoken-but-mistimed headline "
           "stays in coverage; next-shot speech stays "
           "exempt; on-time reveal anchors",
           _v4 == [] and _s4["acoustic_checked"] == 1
           and _cafe_exact == 2
           and _sp._acoustic_unchecked(
               _mt_sil, _cafe_exact,
               _s4["acoustic_checked"])
           and _sp._bindable_reveal_count(
               _cafe_sl, 0.05,
               asr_words=[_cafe_asr[0],
                          {"word": "cafe",
                           "start": 115.0,
                           "end": 115.3}],
               silences=_mt_sil) == 1
           and _wsa.headline_group_anchor(
               {"text": "CAFÉ", "at": 5.0},
               100.0, _cafe_asr, _mt_sil) is not None,
           f"v={_v4} stats={_s4} exact={_cafe_exact}")
    # CR PR #8 review 6431004957: the accented timing
    # case above supplies its own records, so a renderer
    # omitting CAFÉ or moving its reveal would still
    # pass. Ground it in produced media: encode films
    # whose frames paint GLOBAL from 0 s and CAFÉ from
    # the reveal under test, with narration bursts at
    # 0-0.4 s and 5.0-5.3 s on the audio track. The
    # reveal time is measured back by OCR'ing extracted
    # frames, the spoken onsets and silences by
    # silencedetect on the produced audio — the audit
    # and coverage counters then judge those measured
    # times, for the mistimed (reveal 2 s, spoken 5 s)
    # and on-time (reveal 5 s) cases. The ASR word
    # carries a decomposed accent (cafe + U+0301) and
    # the headline a composed one; token identity must
    # agree across canonical forms, including a
    # combining mark inside the word (RE\u0301SERVE).
    expect("headline tokens agree across composed and "
           "decomposed accents",
           _wsa.headline_tokens("RÉSERVE")
           == _wsa.headline_tokens("RE\u0301SERVE")
           == ["reserve"]
           and _wsa.headline_tokens("CAFÉ")
           == _wsa.headline_tokens("CAFE\u0301")
           == ["cafe"],
           f"{_wsa.headline_tokens('RE' + chr(0x301) + 'SERVE')}")
    # CR PR #8 review 6431424242: Cyrillic transliteration
    # must run before combining marks are stripped — NFD
    # decomposes Й into И + breve, so stripping first
    # turned КРАЙ into "krai", never matching ASR "kray".
    expect("headline tokens transliterate Cyrillic before "
           "accent stripping (КРАЙ -> kray)",
           _wsa.headline_tokens("КРАЙ") == ["kray"]
           and _wsa.headline_tokens("КРАИ\u0306")
           == ["kray"]
           and _wsa.norm("и\u0306") == "y",
           f"{_wsa.headline_tokens('КРАЙ')}")

    def _cafe_media_case(reveal_s):
        import re as _re
        with tempfile.TemporaryDirectory() as _td:
            _td = Path(_td)
            _film = _td / "cafe.mp4"
            _font = ("/usr/share/fonts/truetype/dejavu/"
                     "DejaVuSans-Bold.ttf")
            _vf = (
                f"drawtext=fontfile={_font}:text='GLOBAL'"
                ":fontsize=90:fontcolor=white:x=200:y=120,"
                f"drawtext=fontfile={_font}:text='CAFÉ'"
                ":fontsize=90:fontcolor=white:x=200:y=300"
                f":enable='gte(t,{reveal_s})'")
            _audio = (
                "aevalsrc='0.5*sin(2*PI*440*t)"
                "*between(t,0,0.4)"
                "+0.5*sin(2*PI*660*t)"
                "*between(t,5,5.3)':s=16000:d=7")
            _enc = subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-f",
                 "lavfi", "-i",
                 "color=c=black:s=960x540:r=30:d=7",
                 "-f", "lavfi", "-i", _audio,
                 "-vf", _vf, "-c:v", "libx264",
                 "-pix_fmt", "yuv420p", "-c:a", "aac",
                 "-shortest", str(_film)],
                capture_output=True, text=True)
            assert _enc.returncode == 0, _enc.stderr[-300:]
            # Measured reveal: OCR extracted frames.
            _frames = {}
            for _t in (0.0, 1.5, 2.0, 4.5, 5.0, 5.5):
                _png = _td / f"f{_t}.png"
                _ext = subprocess.run(
                    ["ffmpeg", "-v", "error", "-y",
                     "-ss", str(_t), "-i", str(_film),
                     "-map", "0:v:0", "-frames:v", "1",
                     str(_png)], capture_output=True,
                    text=True)
                assert _ext.returncode == 0, \
                    _ext.stderr[-300:]
                _ocr = subprocess.run(
                    ["tesseract", "--psm", "11",
                     str(_png), "stdout"],
                    capture_output=True, text=True)
                assert _ocr.returncode == 0, \
                    _ocr.stderr[-300:]
                _frames[_t] = set(
                    _wsa.headline_tokens(_ocr.stdout))
            _measured_reveal = next(
                (_t for _t in sorted(_frames)
                 if "cafe" in _frames[_t]), None)
            # Measured narration: silencedetect on the
            # produced audio track; spoken bursts are
            # the complement of the measured silences.
            _sil = subprocess.run(
                ["ffmpeg", "-v", "info", "-i",
                 str(_film), "-map", "0:a:0", "-af",
                 "silencedetect=noise=-40dB:d=0.3",
                 "-f", "null", "-"],
                capture_output=True, text=True)
            # CR PR #8 review 6431424242: a failed
            # silence measurement must reject before its
            # (partial) log is parsed as evidence.
            assert _sil.returncode == 0, \
                _sil.stderr[-300:]
            _starts = [float(x) for x in _re.findall(
                r"silence_start: ([0-9.]+)", _sil.stderr)]
            _ends = [float(x) for x in _re.findall(
                r"silence_end: ([0-9.]+)", _sil.stderr)]
            _silences = list(zip(_starts, _ends))
            _bursts = []
            _cursor = 0.0
            for _s0, _s1 in _silences:
                if _s0 > _cursor + 0.05:
                    _bursts.append((_cursor, _s0))
                _cursor = max(_cursor, _s1)
            if _cursor < 6.95:
                _bursts.append((_cursor, 7.0))
            return _frames, _measured_reveal, \
                _silences, _bursts

    for _reveal, _checked, _unchecked, _name in (
            (2.0, 1, True, "mistimed"),
            (5.0, 2, False, "on-time")):
        _frames, _mrev, _msil, _bursts = \
            _cafe_media_case(_reveal)
        _masr = [
            {"word": w, "start": s, "end": e}
            for w, (s, e) in zip(
                ("global", "cafe\u0301"), _bursts)]
        _msl = {"shots": [{
            "shot_id": "E22_02",
            "template": "KineticStatement",
            "start": 0.0, "end": 7.0,
            "duration_s": 7.0,
            "props": {"statement": {
                "text": "GLOBAL CAFÉ", "headline": True,
                "groups": [
                    {"text": "GLOBAL", "at": 0.0},
                    {"text": "CAFÉ", "at": _mrev}],
                "out": 7.0}}}]}
        _mv, _mst = _wsa.audit(
            _msl, _masr, 0.05, 0.20, silences=_msil) \
            if _mrev is not None and len(_bursts) == 2 \
            else (["unmeasured"], {})
        _mexact = _sp._bindable_reveal_count(
            _msl, 0.05, asr_words=_masr,
            silences=_msil) \
            if _mrev is not None else -1
        expect(f"produced-media CAFÉ {_name}: rendered "
               "reveal and measured narration drive "
               "coverage",
               _mrev == _reveal
               and "global" in _frames[0.0]
               and ("cafe" in _frames[_reveal - 0.5]
                    ) is False
               and "cafe" in _frames[_reveal]
               and len(_bursts) == 2
               and abs(_bursts[1][0] - 5.0) < 0.15
               and _mv == []
               and _mst.get("acoustic_checked")
               == _checked
               and _mexact == 2
               and _sp._acoustic_unchecked(
                   _msil, _mexact,
                   _mst.get("acoustic_checked", -1))
               is _unchecked,
               f"reveal={_mrev} bursts={_bursts} "
               f"sil={_msil} v={_mv} stats={_mst} "
               f"exact={_mexact} frames={_frames}")
    # CR PR #8 review 6429625073 + 6430044715: a diagram
    # host suppresses the statement — its hidden group
    # paints no pixels and must not inflate the
    # denominator past the three judged node reveals,
    # nor the audit's acoustic_checked numerator (the
    # non-headline branch counted it, offsetting an
    # unchecked painted reveal). Grounded, not counter-
    # only (review 6430044715): the fixture carries cue
    # + alignment evidence so element_binding_problems
    # judges the node steps and the audit verdict itself
    # is asserted, and the painted element set comes
    # from the real layout consumer (build_manifest.mjs),
    # rendered into an encoded frame and OCR'd back —
    # title/nodes read, statement words absent.
    _supp_words = [("alpha", 0.5), ("beta", 1.5),
                   ("gamma", 2.5), ("gold", 5.0),
                   ("reserve", 5.4)]
    _supp_asr = [{"word": w, "start": s, "end": s + 0.3}
                 for w, s in _supp_words]
    _supp_al = {"tokens": [
        {"token": w, "words": [w], "onset": s,
         "end": s + 0.3} for w, s in _supp_words]}

    def _supp_shotlist(headline, at):
        _st = {"text": "ALPHA BETA GAMMA GOLD RESERVE",
               "groups": [{
                   "text": "ALPHA BETA GAMMA GOLD RESERVE",
                   "at": at}],
               "out": 10.0}
        if headline:
            _st["headline"] = True
        return {"shots": [{
            "shot_id": "E22_04",
            "template": "KineticStatement",
            "start": 0.0, "end": 10.0, "duration_s": 10.0,
            "asset": {"file": "a1.jpg"},
            "narration": {"cue_id": "C1"},
            "props": {"statement": _st,
                      "diagram": {
                          "layout": "chain",
                          "title": "FOLLOW PAYMENT",
                          "titleAt": 0.1,
                          "nodes": [{"text": "ALPHA"},
                                    {"text": "BETA"},
                                    {"text": "GAMMA"}],
                          "steps": [0.5, 1.5, 2.5],
                          "step_anchors": [
                              {"cue": "C1", "word": w,
                               "onset_s": s}
                              for w, s in zip(
                                  ("alpha", "beta",
                                   "gamma"),
                                  (0.5, 1.5, 2.5))],
                          "out": 10.0}}}]}

    for _hl, _at, _name in (
            (True, 0.0, "headline"),
            (False, 0.5, "non-headline")):
        _supp_sl = _supp_shotlist(_hl, _at)
        _sv, _ss = _wsa.audit(
            _supp_sl, _supp_asr, 0.05, 0.20,
            cue_ends={"C1": 10.0}, alignment=_supp_al,
            silences=[(9.0, 9.5)])
        expect(f"suppressed {_name} group excluded from "
               "both coverage sides, audit clean on "
               "cue+alignment evidence",
               _sv == []
               and _ss["acoustic_checked"] == 3
               and _ss["element_binding_violations"] == 0
               and _sp._bindable_reveal_count(
                   _supp_sl, 0.05, asr_words=_supp_asr,
                   silences=[(9.0, 9.5)]) == 3
               and _sp._bindable_reveal_count(_supp_sl)
               == 3
               and not _sp._acoustic_unchecked(
                   [(9.0, 9.5)], 3,
                   _ss["acoustic_checked"]),
               f"v={_sv} stats={_ss}")

    def _rendered_ocr_words(paint):
        """Paint one frame, encode it, extract the frame
        back and OCR it — the words a viewer could read."""
        from PIL import ImageDraw, ImageFont
        with tempfile.TemporaryDirectory() as _td:
            _td = Path(_td)
            _img = Image.new("RGB", (1920, 1080),
                             (24, 22, 20))
            paint(_img, ImageDraw.Draw(_img), ImageFont)
            _still = _td / "frame.png"
            _img.save(_still)
            _film = _td / "film.mp4"
            _enc = subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-loop",
                 "1", "-framerate", "30", "-i",
                 str(_still), "-t", "1", "-c:v",
                 "libx264", "-pix_fmt", "yuv420p",
                 str(_film)], capture_output=True,
                text=True)
            assert _enc.returncode == 0, _enc.stderr[-300:]
            _out = _td / "extracted.png"
            _ext = subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-ss",
                 "0.5", "-i", str(_film), "-frames:v", "1",
                 str(_out)], capture_output=True,
                text=True)
            assert _ext.returncode == 0, _ext.stderr[-300:]
            _ocr = subprocess.run(
                ["tesseract", "--psm", "11", str(_out),
                 "stdout"], capture_output=True,
                text=True)
            assert _ocr.returncode == 0, _ocr.stderr[-300:]
            return {w.strip(".,:;!?").upper()
                    for w in _ocr.stdout.split()}

    def _font(ImageFont, size):
        try:
            return ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/"
                "DejaVuSans-Bold.ttf", size)
        except OSError:
            return ImageFont.load_default(size=size)

    # Painted set from the layout consumer: statement
    # elements absent, title/node text elements present
    # at their manifest regions; those regions rendered
    # and OCR'd show title+nodes, never the statement.
    with tempfile.TemporaryDirectory() as _td:
        _td = Path(_td)
        (_td / "s.json").write_text(json.dumps(
            _supp_shotlist(True, 0.0)))
        _r = subprocess.run(
            ["node", "tools/build_manifest.mjs",
             str(_td / "s.json"), str(_td / "m.json"),
             "1920", "1080", "30"],
            cwd=HERE.parent, capture_output=True,
            text=True)
        _els = (json.loads((_td / "m.json").read_text())
                ["shots"][0]["elements"]
                if _r.returncode == 0 else [])
    _text_els = [e for e in _els
                 if e.get("kind") == "text" and e.get("text")]

    def _paint_diagram(img, draw, ImageFont):
        for e in _text_els:
            _b = e.get("bbox") or e.get("textBox") or {}
            draw.text((_b.get("x", 0), _b.get("y", 0)),
                      e["text"], fill=(240, 238, 230),
                      font=_font(ImageFont, max(
                          24, int(_b.get("h", 60) * 0.8))))

    _ocr_words = _rendered_ocr_words(_paint_diagram) \
        if _text_els else set()
    expect("rendered diagram frame reads title+nodes, "
           "statement suppressed from the film",
           _r.returncode == 0
           and not [e for e in _els
                    if e.get("role") == "statement"]
           and {"FOLLOW", "PAYMENT", "ALPHA", "BETA",
                "GAMMA"} <= _ocr_words
           and not ({"GOLD", "RESERVE"} & _ocr_words),
           f"els={[(e.get('id'), e.get('text')) for e in _text_els]} "
           f"ocr={sorted(_ocr_words)}")
    # CR PR #8 review 6429625073: unspoken punctuation
    # rides the previous word — timed by the audit, never
    # acoustic_checked — so it is not in the denominator.
    # Grounded: cue+alignment audit verdict asserted and
    # the rendered frame OCRs the two spoken words.
    _punct_sl = {"shots": [{
        "shot_id": "E22_05", "template": "KineticStatement",
        "start": 0.0, "end": 4.0, "duration_s": 4.0,
        "narration": {"cue_id": "C1"},
        "props": {"statement": {
            "text": "Gold — flows",
            "words": [{"text": "Gold", "at": 0.1},
                      {"text": "—", "at": 0.1},
                      {"text": "flows", "at": 0.6}]}}}]}
    _punct_asr = [{"word": "gold", "start": 0.1,
                   "end": 0.4},
                  {"word": "flows", "start": 0.6,
                   "end": 0.9}]
    _punct_al = {"tokens": [
        {"token": w, "words": [w], "onset": s,
         "end": s + 0.3}
        for w, s in (("gold", 0.1), ("flows", 0.6))]}
    _pv, _ps = _wsa.audit(
        _punct_sl, _punct_asr, 0.05, 0.20,
        cue_ends={"C1": 4.0}, alignment=_punct_al,
        silences=[(3.0, 3.5)])
    _punct_ocr = _rendered_ocr_words(
        lambda img, draw, ImageFont: draw.text(
            (300, 450), "Gold — flows",
            fill=(240, 238, 230),
            font=_font(ImageFont, 110)))
    expect("unspoken punctuation excluded from the "
           "acoustic denominator, audit+render agree",
           _pv == [] and _ps["acoustic_checked"] == 2
           and _sp._bindable_reveal_count(_punct_sl) == 2
           and {"GOLD", "FLOWS"} <= _punct_ocr,
           f"v={_pv} stats={_ps} ocr={sorted(_punct_ocr)}")
    # CR PR #8 review 6430044715: a Unicode spoken token
    # is a bindable reveal — привет pairs with privet
    # under the audit's norm; the ASCII predicate counted
    # it zero and could skip acoustic measurement.
    _uni_sl = {"shots": [{
        "shot_id": "E22_06", "template": "KineticStatement",
        "start": 0.0, "end": 4.0, "duration_s": 4.0,
        "props": {"statement": {
            "text": "привет",
            "words": [{"text": "привет", "at": 0.1}]}}}]}
    _uv, _us = _wsa.audit(
        _uni_sl, [{"word": "privet", "start": 0.1,
                   "end": 0.5}], 0.05, 0.20,
        silences=[(3.0, 3.5)])
    expect("Unicode spoken token counts bindable and "
           "acoustically checked",
           _uv == [] and _us["acoustic_checked"] == 1
           and _sp._bindable_reveal_count(_uni_sl) == 1,
           f"v={_uv} stats={_us}")
    expect("seek_arg clamps a negative probe to zero",
           _bsp.seek_arg(-0.5) == "0.000000")
    print("STILLS PACK TESTS: " + ("FAIL" if failures else "PASS"))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
