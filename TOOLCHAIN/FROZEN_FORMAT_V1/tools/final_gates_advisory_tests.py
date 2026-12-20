#!/usr/bin/env python3
"""Standing tests (verifier item 2, 2026-12-10): the
final_gates advisory shadow checks.

Proven here:
  * both advisory checks (small_speaker_check,
    unexpected_text_scan) appear in final_gates output on
    every run — NOT_RUN with the reason when inputs are
    absent, never a silent skip;
  * an advisory FAIL (either check, or both) does not
    change the blocking verdict: blocking_fails reads only
    the blocking check ids, and a gate run whose blocking
    legs fail for their own reasons reports the advisory
    FAIL beside them without adding to the fail count;
  * the text scan invocation is bounded: the stills map
    handed to unexpected_text_scan.py holds at most
    --text-scan-max-stills stills, evenly sampled, with
    their filename moments preserved; the detail reports
    the scanner's measured OCR frame count (pack +
    explicit moments can exceed the stills sample; a
    shot with no recognized moment is INCOMPLETE, never
    substituted probes), never the stills count as
    frames judged;
  * flagged undeclared words read FAIL, a clean scan PASS,
    OCR-incomplete INCOMPLETE;
  * --receipt-out writes the machine receipt (verdicts,
    exit code, film/spec sha256, the three checker
    sha256s, argv) on FAIL runs too, naming only the
    legs actually judged.

Run: python3 -B TOOLCHAIN/FROZEN_FORMAT_V1/tools/final_gates_advisory_tests.py
"""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import final_gates as fg  # noqa: E402


def _args(**over):
    base = {"narration_stem": None, "bed_stem": None,
            "text_scan_manifest": None,
            "text_scan_shotlist": None,
            "text_scan_pool": None,
            "text_scan_stills_dir": None,
            "text_scan_max_stills": fg.TEXT_SCAN_DEFAULT_MAX_STILLS}
    base.update(over)
    return SimpleNamespace(**base)


def _scan_inputs(tmp, n_stills=30):
    manifest = {"shots": [{"shot_id": f"S{i:02d}",
                           "elements": []}
                          for i in range(n_stills)]}
    (tmp / "manifest.json").write_text(json.dumps(manifest))
    (tmp / "shotlist.json").write_text(json.dumps({"shots": []}))
    (tmp / "pool.json").write_text(json.dumps({"assets": {}}))
    stills = tmp / "stills"
    stills.mkdir()
    for i in range(n_stills):
        (stills / f"S{i:02d}.png").write_bytes(b"png")
    return _args(
        text_scan_manifest=str(tmp / "manifest.json"),
        text_scan_shotlist=str(tmp / "shotlist.json"),
        text_scan_pool=str(tmp / "pool.json"),
        text_scan_stills_dir=str(stills))


class AdvisoryVerdictTests(unittest.TestCase):
    def test_absent_inputs_record_not_run_with_reason(self):
        results = fg.run_advisory_checks(_args(), "spec.json")
        self.assertEqual([r["id"] for r in results],
                         list(fg.ADVISORY_CHECK_IDS))
        for r in results:
            self.assertEqual(r["verdict"], "NOT_RUN")
            self.assertIn("inputs not supplied", r["detail"])

    def test_small_speaker_fail_is_advisory_fail(self):
        def runner(cmd):
            self.assertIn("small_speaker_check.py", cmd[1])
            self.assertIn("--narration", cmd)
            self.assertIn("--bed", cmd)
            return 1, "SMALL-SPEAKER CHECK [x]: FAIL\n"
        results = fg.run_advisory_checks(
            _args(narration_stem="n.wav", bed_stem="b.wav"),
            "spec.json", runner=runner)
        self.assertEqual(results[0]["verdict"], "FAIL")

    def test_text_scan_flags_fail_clean_pass_incomplete(self):
        with tempfile.TemporaryDirectory() as td:
            args = _scan_inputs(Path(td))
            for rc, out, want in (
                    (0, "unexpected-text scan: 12 shots scanned, "
                        "2 undeclared words flagged\n"
                        "  FLAG S01: HOUSEKEEPING (conf 75)\n",
                     "FAIL"),
                    (0, "unexpected-text scan: 12 shots scanned, "
                        "0 undeclared words flagged\n", "PASS"),
                    (3, "SCAN INCOMPLETE: OCR could not run\n",
                     "INCOMPLETE"),
                    (1, "SCAN EMPTY\n", "INCOMPLETE")):
                results = fg.run_advisory_checks(
                    args, "spec.json",
                    runner=lambda cmd, rc=rc, out=out: (rc, out))
                self.assertEqual(results[1]["verdict"], want,
                                 (rc, out))

    def test_text_scan_forwards_film_for_frame_extraction(self):
        # CR PR#8 65d: judged frames come from the film
        # itself; a declared hash over stills certifies
        # nothing, so the film path must reach the scanner.
        with tempfile.TemporaryDirectory() as td:
            args = _scan_inputs(Path(td))
            seen = {}

            def runner(cmd):
                seen["cmd"] = cmd
                return 0, ("unexpected-text scan: 1 shots "
                           "scanned, 0 undeclared words "
                           "flagged\n")
            fg.run_advisory_checks(
                args, "spec.json", runner=runner,
                film="film.mp4", film_sha256="a" * 64)
            cmd = seen["cmd"]
            self.assertEqual(
                cmd[cmd.index("--film") + 1], "film.mp4")
            self.assertEqual(
                cmd[cmd.index("--film-sha256") + 1], "a" * 64)

    def test_text_scan_stills_bounded_and_sampled(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            args = _scan_inputs(tmp, n_stills=30)
            seen = {}

            def runner(cmd):
                map_path = cmd[cmd.index("--stills-map") + 1]
                seen["map"] = json.loads(
                    Path(map_path).read_text())
                return 0, ("unexpected-text scan: 12 shots "
                           "scanned, 0 undeclared words "
                           "flagged\n"
                           "OCR frames: 36 frame(s) OCR'd "
                           "(coordinate source: "
                           "pack-probe-coordinates)\n")
            results = fg.run_advisory_checks(
                args, "spec.json", runner=runner)
            n = sum(len(v) for v in seen["map"].values())
            self.assertLessEqual(
                n, fg.TEXT_SCAN_DEFAULT_MAX_STILLS)
            # evenly sampled: the sample reaches past the
            # first shots instead of truncating to them
            self.assertTrue(any(
                int(sid[1:]) >= 20 for sid in seen["map"]))
            self.assertIn("bound 12", results[1]["detail"])
            # Measured frames, not the stills sample:
            # 12 sampled stills with pack probe moments
            # judged 36 OCR frames and the detail says
            # so; no frame is capped away to fit the
            # stills bound. (A shot with no recognized
            # moment is INCOMPLETE in the scanner, never
            # substituted probes.)
            self.assertIn("36 OCR frame(s) actually "
                          "judged", results[1]["detail"])
            self.assertIn("pack-probe-coordinates",
                          results[1]["detail"])

    def test_labelled_stills_keep_their_moments(self):
        # CR PR #8: sampled stills select shots AND
        # moments — their start/mid/final filename labels
        # must reach the scanner in the stills map so
        # film extraction judges those moments; an
        # unlabelled still would fail the scan INCOMPLETE
        # rather than substitute probes.
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            args = _scan_inputs(tmp, n_stills=3)
            stills = Path(args.text_scan_stills_dir)
            for i, label in enumerate(
                    ("start", "mid", "final")):
                (stills / f"S{i:02d}.png").rename(
                    stills / f"S{i:02d}__{label}.png")
            seen = {}

            def runner(cmd):
                map_path = cmd[cmd.index("--stills-map") + 1]
                seen["map"] = json.loads(
                    Path(map_path).read_text())
                return 0, ("unexpected-text scan: 3 shots "
                           "scanned, 0 undeclared words "
                           "flagged\n"
                           "OCR frames: 3 frame(s) OCR'd "
                           "(coordinate source: "
                           "supplied-still-coordinates)\n")
            results = fg.run_advisory_checks(
                args, "spec.json", runner=runner,
                film="film.mp4", film_sha256="a" * 64)
            names = sorted(
                Path(p).name
                for v in seen["map"].values() for p in v)
            self.assertEqual(names, ["S00__start.png",
                                     "S01__mid.png",
                                     "S02__final.png"])
            self.assertIn("3 OCR frame(s) actually "
                          "judged", results[1]["detail"])
            self.assertIn("supplied-still-coordinates",
                          results[1]["detail"])

    def test_advisory_fail_never_reaches_blocking_verdict(self):
        checks = {cid: [] for cid in fg.CHECK_IDS}
        # both advisory checks FAIL; blocking legs all PASS
        def runner(cmd):
            if "small_speaker" in cmd[1]:
                return 1, "SMALL-SPEAKER CHECK [x]: FAIL\n"
            return 0, ("unexpected-text scan: 1 shots "
                       "scanned, 3 undeclared words flagged\n")
        with tempfile.TemporaryDirectory() as td:
            args = _scan_inputs(Path(td))
            args.narration_stem = "n.wav"
            args.bed_stem = "b.wav"
            results = fg.run_advisory_checks(
                args, "spec.json", runner=runner)
        self.assertEqual([r["verdict"] for r in results],
                         ["FAIL", "FAIL"])
        self.assertEqual(
            fg.blocking_fails(checks, list(fg.CHECK_IDS)), [])
        checks["black"] = ["black events"]
        self.assertEqual(
            fg.blocking_fails(checks, list(fg.CHECK_IDS)),
            ["black events"])


class FlashDeletedTests(unittest.TestCase):
    """Sunset 2026-12-14: the flash leg is deleted (owner
    closed the topic 2026-11-30, report-only since, zero
    confirmed catches). No flash gate, no advisory member."""

    def test_flash_leg_absent(self):
        self.assertNotIn("flash", fg.CHECK_IDS)
        self.assertEqual(fg.ADVISORY_CHECKS, frozenset())
        checks = {cid: [] for cid in fg.CHECK_IDS}
        line = fg.checks_line(checks, list(fg.CHECK_IDS))
        self.assertNotIn("flash=", line)


class AdvisoryOutputTests(unittest.TestCase):
    def _run_gate(self, extra):
        with tempfile.TemporaryDirectory() as td:
            r = subprocess.run(
                [sys.executable, "-B", str(HERE / "final_gates.py"),
                 str(Path(td) / "nope.mp4"),
                 "--plan-frames", "100", *extra],
                capture_output=True, text=True)
        return r

    def test_both_checks_appear_in_gate_output(self):
        r = self._run_gate([])
        self.assertEqual(r.returncode, 1)  # blocking: no file
        self.assertIn("advisory: small_speaker_check=NOT_RUN "
                      "unexpected_text_scan=NOT_RUN", r.stdout)
        self.assertIn("advisory_detail: small_speaker_check:",
                      r.stdout)
        self.assertIn("advisory_detail: unexpected_text_scan:",
                      r.stdout)

    def test_advisory_fail_beside_blocking_fail_not_counted(self):
        # garbage stems make small_speaker_check really FAIL;
        # the blocking fail count is the missing file's own,
        # unchanged by the advisory verdict beside it
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            (tmp / "n.wav").write_bytes(b"not audio")
            (tmp / "b.wav").write_bytes(b"not audio")
            extra = ["--narration-stem", str(tmp / "n.wav"),
                     "--bed-stem", str(tmp / "b.wav")]
            with_advisory = self._run_gate(extra)
        without = self._run_gate([])
        self.assertIn("small_speaker_check=FAIL",
                      with_advisory.stdout)
        import re
        count = lambda s: re.search(
            r"FINAL GATES FAIL \((\d+)\)", s).group(1)
        self.assertEqual(count(with_advisory.stdout),
                         count(without.stdout))
        self.assertEqual(with_advisory.returncode, 1)


class EyeFramingTests(unittest.TestCase):
    """E20_90: clipped eyes on the FINAL film must FAIL;
    corrected framing passes. Detector injected; frame
    extraction from a real generated film is real."""
    def _inputs(self, tmp):
        film = tmp / "film.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                        "-i", "color=c=gray:s=640x360:d=3:r=10",
                        "-c:v", "libx264", str(film)], check=True)
        (tmp / "shotlist.json").write_text(json.dumps({"shots": [
            {"shot_id": "E21_01", "template": "PhotoCard",
             "asset_id": "portrait", "start": 0.0, "end": 3.0}]}))
        (tmp / "pool.json").write_text(json.dumps(
            {"portrait": {"file": "p.jpg",
                          "face": {"x0": 0.42, "y0": 0.02,
                                   "x1": 0.66, "y1": 0.22}}}))
        return film, tmp / "shotlist.json", tmp / "pool.json"

    def test_clipped_face_top_fails(self):
        with tempfile.TemporaryDirectory() as td:
            film, sl, pool = self._inputs(Path(td))
            det = lambda f: [{"x": 200, "y": -30, "w": 200, "h": 220,
                              "landmarks": [(240, 20), (320, 18)]}]
            fails, _ = fg.eye_framing_check(film, sl, pool, detector=det)
            self.assertTrue(any("clipped" in f for f in fails), fails)

    def test_corrected_framing_passes(self):
        with tempfile.TemporaryDirectory() as td:
            film, sl, pool = self._inputs(Path(td))
            det = lambda f: [{"x": 200, "y": 40, "w": 200, "h": 220,
                              "landmarks": [(240, 110), (320, 108)]}]
            fails, detail = fg.eye_framing_check(film, sl, pool, detector=det)
            self.assertEqual(fails, [])
            self.assertIn("judged 3", detail)

    def test_collage_second_face_and_no_detection_fail(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td); film, sl, pool = self._inputs(tmp)
            # PhotoCollage template + second smaller clipped face
            data = json.loads(sl.read_text()); data["shots"][0]["template"] = "PhotoCollage"
            sl.write_text(json.dumps(data))
            det = lambda f: [{"x": 200, "y": 40, "w": 200, "h": 220, "landmarks": [(240, 110), (320, 108)]},
                             {"x": 10, "y": -5, "w": 60, "h": 80, "landmarks": [(20, 4), (50, 4)]}]
            fails, _ = fg.eye_framing_check(film, sl, pool, detector=det)
            self.assertTrue(any("clipped" in f for f in fails), fails)
            # No detection on a portrait template, face metadata removed
            pool.write_text(json.dumps({"portrait": {"file": "p.jpg"}}))
            fails, _ = fg.eye_framing_check(film, sl, pool, detector=lambda f: [])
            self.assertTrue(any("no face detected" in f for f in fails), fails)

    def test_face_none_and_chart_backing_no_detection_pass(self):
        # E21_55/57: PhotoFull with face_none (map/sign) and
        # E21_58: TimelineChart2 backing with a recorded face
        # behind the plate — absence is not clipped eyes.
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td); film, sl, pool = self._inputs(tmp)
            pool.write_text(json.dumps({"portrait": {
                "file": "p.jpg", "face_none": {"checked_by": "YuNet"}}}))
            fails, _ = fg.eye_framing_check(
                film, sl, pool, detector=lambda f: [])
            self.assertEqual(fails, [])
            data = json.loads(sl.read_text())
            data["shots"][0]["template"] = "TimelineChart2"
            sl.write_text(json.dumps(data))
            pool.write_text(json.dumps({"portrait": {
                "file": "p.jpg",
                "face": {"x0": 0.25, "y0": 0.0, "x1": 0.53, "y1": 0.41}}}))
            fails, _ = fg.eye_framing_check(
                film, sl, pool, detector=lambda f: [])
            self.assertEqual(fails, [])

    def test_design_time_eye_containment(self):
        # E20_90 geometry: vertical portrait, focal y=0.1,
        # camera 1.2 -> blocking; focal y=0, scale 1.04 -> pass.
        import validate_shotlist as vs
        from PIL import Image
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            Image.new("RGB", (600, 800)).save(tmp / "p.jpg")
            entry = {"file": "p.jpg",
                     "face": {"x0": 0.42, "y0": 0.02,
                              "x1": 0.66, "y1": 0.22}}
            for props, expect_fail in (
                    ({"focal": {"x": 0.55, "y": 0.1},
                      "camera": {"scaleFrom": 1.2, "scaleTo": 1.04,
                                 "txFrom": 1.2, "txTo": -1.2}}, True),
                    ({"focal": {"x": 0.55, "y": 0.0},
                      "camera": {"scaleFrom": 1.04, "scaleTo": 1.04,
                                 "txFrom": 0, "txTo": 0}}, False)):
                v = vs.Violations()
                vs.check_focal_face(v, "E21_01", "PhotoCard",
                                    props, entry, tmp)
                eye = [f for f in v.findings
                       if f["check_id"] == "focal_face.eye_top_containment"]
                self.assertEqual(bool(eye), expect_fail, v.findings)
                if eye:
                    self.assertEqual(eye[0]["kind"], "blocking")


class ReceiptTests(unittest.TestCase):
    """--receipt-out: the machine receipt the render driver
    binds into the run record (audit fix, 2026-12-16)."""

    def test_receipt_written_on_fail_run(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            receipt_path = tmp / "final-gates-receipt.json"
            r = subprocess.run(
                [sys.executable, "-B",
                 str(HERE / "final_gates.py"),
                 str(tmp / "nope.mp4"),
                 "--plan-frames", "100",
                 "--receipt-out", str(receipt_path)],
                capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, r.stdout)
            receipt = json.loads(receipt_path.read_text())
        self.assertEqual(receipt["exit_code"], 1)
        self.assertIsNone(receipt["film_sha256"])
        spec = HERE.parent / "src" / "deliverable-spec.json"
        self.assertEqual(
            receipt["spec_sha256"],
            hashlib.sha256(spec.read_bytes()).hexdigest())
        # Only the legs actually judged carry verdicts:
        # frame_count + media (+ advisory), no fabricated
        # PASS for silence/black/loudness that never ran.
        self.assertEqual(receipt["verdicts"], {
            "frame_count": "FAIL", "media": "FAIL",
            "small_speaker_check": "NOT_RUN",
            "unexpected_text_scan": "NOT_RUN"})
        self.assertTrue(receipt["fails"])
        self.assertEqual(
            receipt["checker_sha256"],
            {name: hashlib.sha256(
                (HERE / fname).read_bytes()).hexdigest()
             for name, fname in
             fg.RECEIPT_CHECKER_FILES.items()})
        self.assertIn("--receipt-out", receipt["argv"])
        self.assertIn("--plan-frames", receipt["argv"])
        self.assertEqual(receipt["plan_frames"], 100)

    def test_receipt_helpers(self):
        checks = {cid: [] for cid in fg.CHECK_IDS}
        checks["black"] = ["black events"]
        verdicts = fg.verdicts_from_checks(
            checks, list(fg.CHECK_IDS),
            [{"id": "unexpected_text_scan",
              "verdict": "PASS", "detail": "clean"}])
        self.assertEqual(verdicts["black"], "FAIL")
        self.assertEqual(verdicts["media"], "PASS")
        self.assertEqual(verdicts["unexpected_text_scan"],
                         "PASS")
        receipt = fg.build_receipt(
            verdicts, 1, "a" * 64, "b" * 64,
            ["final_gates.py", "film.mp4"],
            fails=["black events"], plan_frames=10)
        self.assertEqual(receipt["film_sha256"], "a" * 64)
        self.assertEqual(receipt["spec_sha256"], "b" * 64)
        self.assertEqual(
            set(receipt["checker_sha256"]),
            {"final_gates", "counter_film_check",
             "unexpected_text_scan"})
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "sub" / "receipt.json"
            fg.write_receipt(dest, receipt)
            self.assertEqual(
                json.loads(dest.read_text()), receipt)


if __name__ == "__main__":
    unittest.main(verbosity=2)
