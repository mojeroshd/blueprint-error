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

        film = td / "final.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                        "-i", "color=c=blue:s=320x180:d=30:r=30",
                        "-pix_fmt", "yuv420p", str(film)], check=True)
        r = run(base + ["--film", str(film)])
        pack2 = json.loads((out / "pack.json").read_text()) \
            if r.returncode == 0 else {}
        expect("post-render pack binds exact film hash",
               pack2.get("inputs", {}).get("film_sha256")
               == hashlib.sha256(film.read_bytes()).hexdigest()
               and pack2["shots_detail"][0]["stills"][0]
               == "N1__start.png"
               and (out / "film-stills/N1__start.png").exists(),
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

    print("STILLS PACK TESTS: " + ("FAIL" if failures else "PASS"))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
