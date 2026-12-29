#!/usr/bin/env python3
"""FROZEN FORMAT — negative tests for the still-preflight and
the determinism spot-check (stability build, 2026-11-24;
shora #4 items 3 and 5).

  GOOD preflight on a minimal episode -> record written,
       probes bound to the key stills
  BAD  packager with --shotlist but NO record -> refuses
  BAD  packager with a record for DIFFERENT data -> refuses
  GOOD packager with the matching record -> packages, and
       the zip carries gates/preflight-record.json
  BAD  driver full mode with --shotlist but NO record ->
       refuses before rendering
  GOOD determinism: the joined frame matches the key still
  BAD  determinism: a tampered still is caught

Usage: python3 tools/preflight_negative_tests.py
Exit 0 when every expectation holds.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
PREFLIGHT = HERE / "still_preflight.py"
PACKAGER = HERE / "package_render_inputs.py"
DRIVER = HERE / "render_chunks.py"
DETERMINISM = HERE / "determinism_check.py"

LOCK_WITH_CLI = {
    "name": "fixture", "version": "1.0.0", "lockfileVersion": 3,
    "packages": {
        "": {"name": "fixture", "version": "1.0.0",
             "dependencies": {"@remotion/cli": "4.0.546"}},
        "node_modules/@remotion/cli": {
            "version": "4.0.546",
            "bin": {"remotion": "remotion-cli.js"}},
        "node_modules/remotion": {"version": "4.0.546"}}}


def run(cmd):
    return subprocess.run([str(c) for c in cmd],
                          capture_output=True, text=True)


def make_project(td: Path) -> Path:
    project = td / "project"
    (project / "src").mkdir(parents=True)
    (project / "public" / "img").mkdir(parents=True)
    seg = {"id": "SegA", "frames": 360, "w": 1920, "h": 1080,
           "shots": [{"from": 0, "shot": {"shot_id": "T-PHOTO",
                                          "asset": {"file": "a1.jpg"}}}]}
    (project / "src" / "data.json").write_text(json.dumps(
        {"fps": 30, "segments": [seg]}))
    (project / "src" / "index.tsx").write_text("export {};\n")
    (project / "public" / "img" / "a1.jpg").write_bytes(b"\xff\xd8\xff\xd9")
    (project / "public" / "img" / "grain.png").write_bytes(b"\x89PNG")
    (project / "package.json").write_text(json.dumps(
        {"name": "fixture", "private": True,
         "dependencies": {"@remotion/cli": "4.0.546",
                          "remotion": "4.0.546"}}))
    (project / "package-lock.json").write_text(
        json.dumps(LOCK_WITH_CLI))
    return project


def make_episode(td: Path):
    assets = td / "assets"
    assets.mkdir()
    Image.new("RGB", (1600, 1000), (96, 84, 70)).save(assets / "a1.jpg")
    cues = {"spans": [
        {"id": "C1", "span_start": 0.0, "span_end": 6.0,
         "text": "the bankers met at noon"},
        {"id": "C2", "span_start": 6.0, "span_end": 12.0,
         "text": "the ledger closes the story"}]}
    (td / "cues.json").write_text(json.dumps(cues))
    # v2.11 (CE-4, F-39): the locked narration for the cues
    # above — still_preflight writes no record without it.
    (td / "narration.txt").write_text(
        "the bankers met at noon\nthe ledger closes the story\n")
    # Lab shape: synthetic pool, no episode identity —
    # episode-scoped validator checks read NOT_APPLICABLE
    # (the recorded convention), never a silent pass.
    pool = {"synthetic": True, "assets": {"A1": {
        "file": "a1.jpg", "verdict": "PASS",
        "license": "Public domain",
        "narration_line": "the bankers met at noon",
        "credit": "Public domain"}}}
    (td / "pool.json").write_text(json.dumps(pool))
    shotlist = {"shots": [
        {"shot_id": "T-PHOTO", "template": "PhotoFull",
         "start": 0.0, "end": 6.0, "duration_s": 6.0,
         "narration": {"cue_id": "C1"}, "asset_id": "A1",
         "asset": {"file": "a1.jpg"}, "credit": "Public domain",
         "props": {"focal": {"x": 0.5, "y": 0.4},
                   "caption": {"text": "MARCH 1837", "reveal": [1.2, 1.8],
                               "out": 5.8}}},
        {"shot_id": "T-END", "template": "EndCard",
         "start": 6.0, "end": 12.0, "duration_s": 6.0,
         "narration": {"cue_id": "C2"},
         "props": {"card": {"title": "THE LEDGER",
                            "subline": "Time And Ledger",
                            "reveal": [0.3, 0.9], "out": 5.8}}}]}
    (td / "shotlist.json").write_text(json.dumps(shotlist))
    # No words-mode shots in this fixture: an empty ASR word
    # list satisfies the (post-E8) word-sync layer.
    (td / "asr-words.json").write_text(json.dumps({"words": []}))
    # v2.12 item 9: the fixture's sealed alignment binds its
    # own ASR stream (master mode for the preflight's
    # asr-binding layer).
    (td / "narration-alignment.json").write_text(json.dumps(
        {"schema": "narration-alignment.fixture",
         "tokens": [],
         "asr_sha256": hashlib.sha256(
             (td / "asr-words.json").read_bytes()).hexdigest()}))
    stills = td / "stills"
    stills.mkdir()
    Image.new("RGB", (640, 360), (200, 40, 40)).save(
        stills / "T-PHOTO-final.png")
    Image.new("RGB", (640, 360), (40, 40, 200)).save(
        stills / "T-END-final.png")
    return assets, stills


def main() -> int:
    fails = []

    def expect(name, cond, detail=""):
        print(f"{'PASS' if cond else 'FAIL'}: {name}"
              + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            fails.append(f"{name}: {detail}")

    # Item 10: spec_parity / stills_pack are
    # subordinate (advisory) — their failures record
    # the verdict and continue to the preflight
    # record, never early-exit without one. The
    # full-run case needs cv2 (absent in some envs);
    # pin the wiring: registry role, recorder
    # verdict, advisory recording, no early return
    # in either block.
    import lean_contract as _lc
    import still_preflight as _sp2
    for _rid, _layer in (
            ("preflight.spec_parity", "spec_parity"),
            ("preflight.stills_pack", "stills_pack")):
        expect(f"GOOD {_rid} is advisory, not core",
               _lc.CHECK_REGISTRY[_rid]["role"] != "core"
               and _rid not in _lc.CORE_IDS,
               str(_lc.CHECK_REGISTRY[_rid]))
    _src = Path(_sp2.__file__).read_text()
    _sp_block = _src.split("spec-parity ADVISORY")[1] \
        .split("asset-mix")[0]
    expect("GOOD spec_parity failure records advisory "
           "and continues (item 10)",
           'advisory_layers["spec_parity"]' in _src
           and "return 1" not in _sp_block,
           "spec_parity block still early-exits")
    expect("GOOD stills_pack failure records advisory "
           "and continues (item 10)",
           'advisory_layers["stills_pack"]' in _src
           and 'recorder.verdict("stills_pack", '
               '_pack_status)' in _src,
           "stills_pack block does not record verdict")


    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        assets, stills = make_episode(td)
        # 2026-12-04 root fix: the EndCard layer judges the
        # fixture's card ('THE LEDGER') against a series
        # catalogue — the fixture supplies its own, whose
        # queue head is that card.
        catalogue = td / "series-catalogue.json"
        catalogue.write_text(json.dumps(
            {"published": [],
             "queue": [{"topic": "The Ledger",
                        "card_title": "THE LEDGER"}]}))
        # Gate repair Z3 (2026-12-04): the fixture's
        # T-PHOTO backing is a solid colour field — under
        # the repaired zoom layer, detector silence on an
        # in-scope carrier is INCOMPLETE unless a no_face
        # adjudication attests the absence. The fixture
        # attests it, as a real episode now must.
        face_adj = td / "face-adjudications.json"
        # Six-gate: zoom_framing is CORE, and a no_face
        # attestation stands only as a receipt (by + note +
        # live expires — face_overlap.
        # no_face_attestation_stands). A bare row attests
        # nothing and the core layer reads INCOMPLETE.
        face_adj.write_text(json.dumps(
            [{"shot_id": "T-PHOTO", "kind": "no_face",
              "by": "preflight_negative_tests fixture",
              "note": "fixture backing is a solid colour "
                      "field; no face is present",
              "expires": "2099-01-01"}]))
        record = td / "preflight-record.json"
        r = run([sys.executable, PREFLIGHT,
                 "--shotlist", td / "shotlist.json",
                 "--pool", td / "pool.json",
                 "--cues", td / "cues.json",
                 "--assets-dir", assets,
                 "--stills-dir", stills,
                 "--asr-words", td / "asr-words.json",
                 "--alignment", td / "narration-alignment.json",
                 "--narration", td / "narration.txt",
                 "--series-catalogue", catalogue,
                 "--face-adjudications", face_adj,
                 "--source", "replay", "--out", record])
        expect("GOOD preflight writes a record binding every "
               "shot's key still (core zoom_framing PASS on "
               "the receipt-shaped no_face attestation)",
               r.returncode == 0 and record.exists()
               and len(json.loads(record.read_text())["probes"]) == 2
               and json.loads(record.read_text())
                   ["layers"]["zoom_framing"] == "PASS",
               r.stdout[-400:] + r.stderr[-400:])

        # Six-gate rule (2026-12-19): endcard is advisory —
        # the same run against a catalogue whose queue head
        # is a different topic records the endcard FAIL in
        # the record and exits 0; it never blocks.
        wrong = td / "series-catalogue-wrong.json"
        wrong.write_text(json.dumps(
            {"published": [],
             "queue": [{"topic": "Another Topic",
                        "card_title": "ANOTHER TOPIC"}]}))
        record2 = td / "preflight-record-2.json"
        r = run([sys.executable, PREFLIGHT,
                 "--shotlist", td / "shotlist.json",
                 "--pool", td / "pool.json",
                 "--cues", td / "cues.json",
                 "--assets-dir", assets,
                 "--stills-dir", stills,
                 "--asr-words", td / "asr-words.json",
                 "--alignment", td / "narration-alignment.json",
                 "--narration", td / "narration.txt",
                 "--series-catalogue", wrong,
                 "--face-adjudications", face_adj,
                 "--source", "replay", "--out", record2])
        expect("GOOD preflight records endcard FAIL advisory "
               "and exits 0 when the card is not the queue "
               "head (six-gate)",
               r.returncode == 0 and record2.exists()
               and json.loads(record2.read_text())
                   ["layers"]["endcard"] == "FAIL"
               and "endcard ADVISORY FAIL" in r.stdout,
               r.stdout[-400:] + r.stderr[-400:])

        # Round 3 #15/#9 executed: remove one still so
        # the advisory stills-pack fails — the run must
        # NOT crash on the missing probe; the record is
        # written, face_overlap (dependent core) reads
        # INCOMPLETE, exit is nonzero.
        (stills / "T-END-final.png").unlink()
        record3 = td / "preflight-record-3.json"
        r = run([sys.executable, PREFLIGHT,
                 "--shotlist", td / "shotlist.json",
                 "--pool", td / "pool.json",
                 "--cues", td / "cues.json",
                 "--assets-dir", assets,
                 "--stills-dir", stills,
                 "--asr-words", td / "asr-words.json",
                 "--alignment", td / "narration-alignment.json",
                 "--narration", td / "narration.txt",
                 "--series-catalogue", catalogue,
                 "--face-adjudications", face_adj,
                 "--source", "replay", "--out", record3])
        _rec3 = (json.loads(record3.read_text())
                 if record3.exists() else {})
        expect("BAD pack failure (missing still) writes "
               "record, core face INCOMPLETE, exit "
               "nonzero (item 10 executed)",
               r.returncode != 0 and record3.exists()
               and _rec3.get("layers", {}).get(
                   "stills_pack") != "PASS"
               and _rec3.get("layers", {}).get(
                   "face_overlap") == "INCOMPLETE"
               and _rec3.get("missing_probe_shots")
               == ["T-END"]
               and len(_rec3.get("probes", [])) == 1
               and "KeyError" not in r.stderr
               and "Traceback" not in r.stderr,
               f"rc={r.returncode} "
               + r.stdout[-400:] + r.stderr[-400:])
        Image.new("RGB", (640, 360), (40, 40, 200)).save(
            stills / "T-END-final.png")

        # CodeRabbit 6430690138: a missing stills dir and
        # an undecodable still are missing evidence, not
        # a crash — record written, core INCOMPLETE,
        # nonzero exit, no traceback.
        for _label, _stills_dir in (
                ("missing stills dir", td / "no-stills"),
                ("unreadable still", stills)):
            if _label == "unreadable still":
                (stills / "T-END-final.png").write_bytes(
                    b"not an image")
            _rec_path = td / f"preflight-{_label}.json"
            r = run([sys.executable, PREFLIGHT,
                     "--shotlist", td / "shotlist.json",
                     "--pool", td / "pool.json",
                     "--cues", td / "cues.json",
                     "--assets-dir", assets,
                     "--stills-dir", _stills_dir,
                     "--asr-words", td / "asr-words.json",
                     "--alignment",
                     td / "narration-alignment.json",
                     "--narration", td / "narration.txt",
                     "--series-catalogue", catalogue,
                     "--face-adjudications", face_adj,
                     "--source", "replay",
                     "--out", _rec_path])
            _rec = (json.loads(_rec_path.read_text())
                    if _rec_path.exists() else {})
            expect(f"BAD {_label} writes record, core "
                   "INCOMPLETE, exit nonzero, no crash",
                   r.returncode != 0 and _rec_path.exists()
                   and _rec.get("layers", {}).get(
                       "face_overlap") == "INCOMPLETE"
                   and "T-END" in _rec.get(
                       "missing_probe_shots", [])
                   and "Traceback" not in r.stderr,
                   f"rc={r.returncode} "
                   + r.stdout[-400:] + r.stderr[-400:])
        # CodeRabbit 6434664890: valid start + corrupt
        # final — the start still must not be relabelled
        # as the final-frame probe; shot is missing-probe
        # INCOMPLETE.
        Image.new("RGB", (640, 360), (40, 200, 40)).save(
            stills / "T-END-start.png")
        (stills / "T-END-final.png").write_bytes(b"not an image")
        _rec_path = td / "preflight-corrupt-final.json"
        r = run([sys.executable, PREFLIGHT,
                 "--shotlist", td / "shotlist.json",
                 "--pool", td / "pool.json",
                 "--cues", td / "cues.json",
                 "--assets-dir", assets,
                 "--stills-dir", stills,
                 "--asr-words", td / "asr-words.json",
                 "--alignment",
                 td / "narration-alignment.json",
                 "--narration", td / "narration.txt",
                 "--series-catalogue", catalogue,
                 "--face-adjudications", face_adj,
                 "--source", "replay",
                 "--out", _rec_path])
        _rec = (json.loads(_rec_path.read_text())
                if _rec_path.exists() else {})
        expect("BAD corrupt final still with valid start: "
               "no relabelled probe, missing-probe "
               "INCOMPLETE, nonzero exit",
               r.returncode != 0 and _rec_path.exists()
               and "T-END" in _rec.get(
                   "missing_probe_shots", [])
               and all(pr.get("shot_id") != "T-END"
                       for pr in _rec.get("probes", []))
               and "Traceback" not in r.stderr,
               f"rc={r.returncode} "
               + r.stdout[-400:] + r.stderr[-400:])
        (stills / "T-END-start.png").unlink()
        Image.new("RGB", (640, 360), (40, 40, 200)).save(
            stills / "T-END-final.png")

        r = run([sys.executable, PREFLIGHT,
                 "--verify-record", record])
        expect("GOOD preflight record self-hash verifies "
               "(R6-F12)",
               r.returncode == 0 and "self-hash OK" in r.stdout,
               r.stdout + r.stderr)
        tampered = td / "tampered-record.json"
        raw = record.read_text()
        i = raw.index('"pack_sha256": "') + len('"pack_sha256": "')
        raw = raw[:i] + ("0" if raw[i] != "0" else "1") + raw[i + 1:]
        tampered.write_text(raw)
        r = run([sys.executable, PREFLIGHT,
                 "--verify-record", tampered])
        expect("BAD a one-byte-tampered preflight record "
               "fails self-hash verification",
               r.returncode == 1, r.stdout + r.stderr)

        project = make_project(td)
        out_zip = td / "inputs.zip"
        r = run([sys.executable, PACKAGER, "--project", project,
                 "--out", out_zip,
                 "--shotlist", td / "shotlist.json",
                 # F1 (2026-12-28): --shotlist requires --manifest
                 "--manifest", td / "preflight-work" / "manifest.json"])
        expect("BAD packager refuses a shotlist with no "
               "preflight record",
               r.returncode != 0 and "preflight" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        other = td / "other-record.json"
        other.write_text(json.dumps(
            {"shotlist_sha256": "0" * 64}))
        r = run([sys.executable, PACKAGER, "--project", project,
                 "--out", out_zip,
                 "--shotlist", td / "shotlist.json",
                 # F1 (2026-12-28): --shotlist requires --manifest
                 "--manifest", td / "preflight-work" / "manifest.json",
                 "--preflight-record", other])
        expect("BAD packager refuses a record bound to "
               "different data",
               r.returncode != 0 and "does not match" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        r = run([sys.executable, PACKAGER, "--project", project,
                 "--out", out_zip,
                 "--shotlist", td / "shotlist.json",
                 # F1 (2026-12-28): --shotlist requires --manifest
                 "--manifest", td / "preflight-work" / "manifest.json",
                 "--preflight-record", record])
        # F1 (2026-12-28): the packager now self-verifies the
        # zip with the workflow's own --verify-inputs. This
        # replay fixture's record binds the data by hash, but
        # its core validator verdicts are NOT_APPLICABLE
        # (fixture episode, no claims), which the render
        # workflow's plan job refuses — so the packager must
        # refuse it too, AFTER the hash binding accepted it,
        # and leave no zip behind.
        out = r.stdout + r.stderr
        expect("GOOD packager accepts the matching record's "
               "hashes, then self-verification refuses the "
               "verdicts the workflow would refuse (no zip)",
               r.returncode != 0
               and "does not match" not in out
               and "check_verdicts" in out
               and "self-verification failed" in out
               and not out_zip.exists(),
               out[-600:])

        r = run([sys.executable, DRIVER, "--project", project,
                 "--out", td / "render-out",
                 "--shotlist", td / "shotlist.json"])
        expect("BAD driver full mode refuses a shotlist with "
               "no preflight record",
               r.returncode != 0 and "preflight" in (r.stdout + r.stderr),
               (r.stdout + r.stderr)[-400:])

        # ---- determinism -------------------------------------
        video = td / "seg.mp4"
        r = run(["ffmpeg", "-loglevel", "error", "-f", "lavfi",
                 "-i", "color=c=red:s=640x360:r=30:d=4",
                 "-c:v", "libx264", "-pix_fmt", "yuv420p",
                 str(video)])
        if r.returncode != 0:
            expect("determinism fixture video builds", False,
                   r.stderr[-300:])
        else:
            segments = td / "segments.json"
            segments.write_text(json.dumps([{
                "video": str(video), "fps": 30,
                "shots": [{"shot_id": "T-PHOTO", "start_frame": 0},
                          {"shot_id": "T-END", "start_frame": 180}]}]))
            det_record = td / "det-record.json"
            det_record.write_text(json.dumps({"probes": [
                {"shot_id": "T-PHOTO", "key_still": "T-PHOTO-final.png",
                 "frame_in_shot": 90, "fps": 30}]}))
            # The T-PHOTO key still in `stills` is solid red
            # (200,40,40) — close to the video's red; rebuild it
            # as an exact frame extract for a clean match.
            run(["ffmpeg", "-loglevel", "error", "-ss", "3.0",
                 "-i", str(video), "-frames:v", "1", "-y",
                 str(stills / "T-PHOTO-final.png")])
            r = run([sys.executable, DETERMINISM,
                     "--segments", segments,
                     "--preflight-record", det_record,
                     "--stills-dir", stills])
            expect("GOOD determinism: joined frame matches the "
                   "preflight still",
                   r.returncode == 0, r.stdout[-400:] + r.stderr[-400:])
            Image.new("RGB", (640, 360), (40, 200, 40)).save(
                stills / "T-PHOTO-final.png")
            r = run([sys.executable, DETERMINISM,
                     "--segments", segments,
                     "--preflight-record", det_record,
                     "--stills-dir", stills])
            expect("BAD determinism: a tampered still is caught",
                   r.returncode != 0 and "infrastructure" in r.stdout,
                   r.stdout[-400:] + r.stderr[-400:])

        # Input type check (2026-12-05): a WAV handed to
        # --narration is refused at the door as PREFLIGHT
        # INCOMPLETE (exit 3), naming the flag and the actual
        # kind — never a deep UnicodeDecodeError, and no record.
        wav = td / "narration.wav"
        wav.write_bytes(b"RIFF" + (36).to_bytes(4, "little")
                        + b"WAVEfmt " + b"\x00" * 64)
        record3 = td / "preflight-record-wav.json"
        r = run([sys.executable, PREFLIGHT,
                 "--shotlist", td / "shotlist.json",
                 "--pool", td / "pool.json",
                 "--cues", td / "cues.json",
                 "--assets-dir", assets,
                 "--stills-dir", stills,
                 "--asr-words", td / "asr-words.json",
                 "--alignment", td / "narration-alignment.json",
                 "--narration", wav,
                 "--series-catalogue", catalogue,
                 "--face-adjudications", face_adj,
                 "--source", "replay", "--out", record3])
        expect("BAD input type: WAV as --narration refused at "
               "the door (PREFLIGHT INCOMPLETE, exit 3)",
               r.returncode == 3 and not record3.exists()
               and "PREFLIGHT INCOMPLETE" in r.stdout
               and "--narration was handed a WAV audio file"
               in r.stdout,
               r.stdout[-400:] + r.stderr[-400:])

        # Door-check boundary (2026-12-08, E16 delivery
        # blocker): the door sniffs only the first 8192 bytes.
        # A multi-byte character split by that cut is OUR
        # truncation, not the file's defect — a valid UTF-8
        # narration whose em-dash straddles byte 8192 must be
        # accepted. A genuinely non-UTF-8 head still refuses,
        # and a short file that itself ends mid-character
        # still refuses (its truncation is the file's own).
        import still_preflight as _sp
        dash = "\u2014".encode("utf-8")
        strad = td / "narration-straddle.txt"
        strad.write_bytes(b"a" * 8191 + dash
                          + b" and the ledger goes on\n" * 40)
        expect("GOOD input type: multi-byte char straddling "
               "byte 8192 is accepted at the door",
               _sp.input_type_error("narration", strad) is None,
               str(_sp.input_type_error("narration", strad)))
        badenc = td / "narration-latin1.txt"
        badenc.write_bytes(b"plain text with a latin-1 "
                           b"tail: caf\xe9\n" + b"x" * 9000)
        _err = _sp.input_type_error("narration", badenc)
        expect("BAD input type: non-UTF-8 bytes inside the "
               "head still refused at the door",
               _err is not None and "not UTF-8 text" in _err,
               str(_err))
        short = td / "narration-truncated.txt"
        short.write_bytes(b"abc" + dash[:2])
        _err = _sp.input_type_error("narration", short)
        expect("BAD input type: short file ending "
               "mid-character still refused at the door",
               _err is not None and "not UTF-8 text" in _err,
               str(_err))

    print()
    if fails:
        print(f"PREFLIGHT NEGATIVE TESTS: FAIL ({len(fails)})")
        for f in fails:
            print(" -", f)
        return 1
    print("PREFLIGHT NEGATIVE TESTS: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
