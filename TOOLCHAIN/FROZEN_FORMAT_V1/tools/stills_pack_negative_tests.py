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
            q_bytes = (out / "questions.json").read_bytes()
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
               and pack2["shots_detail"][0]["stills"]
               == ["N1__start.png", "N1__mid.png",
                   "N1__final.png"]
               and not (stale / "N1__final-old.png").exists()
               and not (stale / "M1__start-old.png").exists(),
               r.stdout[-200:] + r.stderr[-200:])
        if r.returncode == 0:
            labels = ("start", "mid", "final")
            pngs_ok = all(
                is_color(Image.open(
                    stale / f"{sid}__{lab}.png"),
                    palette[row * 3 + col])
                for row, sid in enumerate(("N1", "M1", "P1"))
                for col, lab in enumerate(labels))
            sheet = Image.open(out / "sheet-00.jpg")
            crops_ok = all(
                is_color(sheet, palette[row * 3 + col],
                         sheet_crop(sheet, row, col))
                for row in range(3) for col in range(3))
            qs2 = {q["qid"]: q for q in json.loads(
                (out / "questions.json").read_text())["questions"]}
            expect("extracted stills and sheet crops show the "
                   "film's pixels at each probe moment, not "
                   "the caller stills",
                   pngs_ok and crops_ok
                   and qs2.get("Q-N1", {}).get("key_still")
                   == "N1__final.png",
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
            qs = {q["qid"]: q for q in json.loads(
                (out / "questions.json").read_text())["questions"]}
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
        ok = r.returncode == 0 and all(
            is_color(Image.open(
                out / f"film-stills/{sid}__{lab}.png"),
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
        want = {"A": (255, 0, 0), "B": (0, 255, 0),
                "C": (0, 0, 255)}
        ok = r.returncode == 0 and all(
            is_color(Image.open(
                out / f"film-stills/{sid}__{lab}.png"), colour)
            for sid, colour in want.items()
            for lab in ("start", "mid", "final"))
        expect("short shot's probes are clamped inside it, "
               "no neighbour frames", ok,
               r.stdout[-200:] + r.stderr[-200:])
        shotlist["shots"][1]["end"] = 1.0
        base, out = case_args(td, manifest, shotlist,
                              {"sentences": []},
                              out_name="pack-degenerate")
        r = run(base + ["--film", str(film)])
        expect("degenerate shot window fails the build",
               r.returncode == 1 and "B" in r.stdout,
               r.stdout[-200:] + r.stderr[-200:])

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
        sheet = Image.open(out / "sheet-00.jpg") if colour \
            else None
        ok = colour is not None and all(
            hashlib.sha256((out / s["file"]).read_bytes())
            .hexdigest() == s["sha256"]
            for s in pack["sheets"]) and all(
            is_color(Image.open(
                out / f"film-stills/{sid}__{lab}.png"), colour)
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
               [p.name for _l, p in got.get("N1", [])]
               == ["N1.png"]
               and [p.name for _l, p in got.get("N1__final", [])]
               == ["N1__final.png"], str(got))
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
    print("STILLS PACK TESTS: " + ("FAIL" if failures else "PASS"))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
