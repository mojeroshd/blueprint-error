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
    --text-scan-max-stills stills, evenly sampled;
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
                           "flagged\n")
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
        self.assertEqual(fg.ADVISORY_CHECKS, frozenset({'loudness'}))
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

    def test_collage_second_face_and_no_detection_advisory(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td); film, sl, pool = self._inputs(tmp)
            # PhotoCollage template + second smaller clipped face
            data = json.loads(sl.read_text()); data["shots"][0]["template"] = "PhotoCollage"
            sl.write_text(json.dumps(data))
            det = lambda f: [{"x": 200, "y": 40, "w": 200, "h": 220, "landmarks": [(240, 110), (320, 108)]},
                             {"x": 10, "y": -5, "w": 60, "h": 80, "landmarks": [(20, 4), (50, 4)]}]
            fails, _ = fg.eye_framing_check(film, sl, pool, detector=det)
            self.assertTrue(any("clipped" in f for f in fails), fails)
            # Round 3 #7: template name is not portrait
            # evidence — a non-face photo (no recorded
            # face/source declaration) with no detection
            # passes; a declared portrait still fails.
            pool.write_text(json.dumps({"portrait": {
                "file": "building.jpg",
                "content_class": "photograph",
                "identity_as_read": "a bank building"}}))
            fails, _ = fg.eye_framing_check(film, sl, pool, detector=lambda f: [])
            self.assertEqual(fails, [])
            pool.write_text(json.dumps({"portrait": {
                "file": "p.jpg",
                "content_class": "photograph",
                "identity_as_read": "portrait of a man"}}))
            fails, detail = fg.eye_framing_check(film, sl, pool, detector=lambda f: [])
            self.assertEqual(fails, [])
            self.assertIn("no face detected", detail)

    def test_weak_detection_and_tiny_face_absence_advisory(self):
        # Quick 2026-12-19: sub-0.70 junk is not a face;
        # a tiny recorded face does not excuse absence.
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td); film, sl, pool = self._inputs(tmp)
            det = lambda f: [{"x": 200, "y": 40, "w": 200,
                              "h": 220, "score": 0.5,
                              "landmarks": [(240, 110),
                                            (320, 108)]}]
            fails, detail = fg.eye_framing_check(
                film, sl, pool, detector=det)
            self.assertEqual(fails, [])
            self.assertIn("no face detected", detail)
            pool.write_text(json.dumps({"portrait": {
                "file": "p.jpg",
                "face": {"x0": 0.42, "y0": 0.02,
                         "x1": 0.66, "y1": 0.08}}}))
            fails, detail = fg.eye_framing_check(
                film, sl, pool, detector=lambda f: [])
            self.assertEqual(fails, [])
            self.assertIn("no face detected", detail)

    def test_face_none_advisory_declared_portrait(self):
        # Round 2 + round 3 #7: a face_none record never
        # excuses a DECLARED portrait (identity audit
        # read it as a portrait; PhotoCard here,
        # PhotoFull below) — no blanket face_none
        # exemption. E21_58: TimelineChart2 backing
        # with a recorded face behind the plate still
        # passes absence.
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td); film, sl, pool = self._inputs(tmp)
            pool.write_text(json.dumps({"portrait": {
                "file": "p.jpg",
                "content_class": "photograph",
                "identity_as_read": "portrait of a man",
                "face_none": {"checked_by": "YuNet"}}}))
            fails, detail = fg.eye_framing_check(
                film, sl, pool, detector=lambda f: [])
            self.assertEqual(fails, [])
            self.assertIn("no face detected", detail)
            data = json.loads(sl.read_text())
            data["shots"][0]["template"] = "PhotoFull"
            sl.write_text(json.dumps(data))
            fails, detail = fg.eye_framing_check(
                film, sl, pool, detector=lambda f: [])
            self.assertEqual(fails, [])
            self.assertIn("no face detected", detail)
            data = json.loads(sl.read_text())
            data["shots"][0]["template"] = "TimelineChart2"
            sl.write_text(json.dumps(data))
            pool.write_text(json.dumps({"portrait": {
                "file": "p.jpg",
                "face": {"x0": 0.25, "y0": 0.0, "x1": 0.53, "y1": 0.41}}}))
            fails, _ = fg.eye_framing_check(
                film, sl, pool, detector=lambda f: [])
            self.assertEqual(fails, [])

    def test_judged_zero_fails(self):
        # Six-gate fix round 2: judged==0 (empty
        # shotlist) is unproven, never a pass.
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td); film, sl, pool = self._inputs(tmp)
            sl.write_text(json.dumps({"shots": []}))
            fails, detail = fg.eye_framing_check(
                film, sl, pool, detector=lambda f: [])
            self.assertIn("judged 0", detail)
            self.assertTrue(
                any("judged 0" in f for f in fails), fails)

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


class SixGateClusterBTests(unittest.TestCase):
    """Fix round 2: black flash + catastrophic loudness."""

    def test_half_second_black_fails_spec_thresholds(self):
        spec = json.loads(
            (HERE.parent / "src"
             / "deliverable-spec.json").read_text())
        bs = spec["black"]
        # 0.5 s full-black event fails; the measured
        # 0.100 s opening fade (E21 samples) does not.
        self.assertTrue(fg.black_event_fails(
            [("0.75", "1.25")], bs["fail_event_s"]))
        self.assertEqual(fg.black_event_fails(
            [("0", "0.1")], bs["fail_event_s"]), [])
        self.assertLessEqual(bs["detect_min_s"], 0.05)
        self.assertLess(bs["fail_event_s"], 0.5)

    def test_half_second_black_detected_by_ffmpeg(self):
        # Real detector, spec thresholds: gray film with
        # a 0.5 s full-black insert must produce a
        # failing black event.
        spec = json.loads(
            (HERE.parent / "src"
             / "deliverable-spec.json").read_text())
        bs = spec["black"]
        with tempfile.TemporaryDirectory() as td:
            film = Path(td) / "film.mp4"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-f",
                 "lavfi", "-i",
                 "color=c=gray:s=320x180:d=2:r=30",
                 "-vf",
                 "drawbox=x=0:y=0:w=iw:h=ih:color=black"
                 ":t=fill:enable='between(t,0.75,1.25)'",
                 "-c:v", "libx264", str(film)], check=True)
            r = subprocess.run(
                ["ffmpeg", "-v", "info", "-i", str(film),
                 "-vf",
                 f"blackdetect=d={bs['detect_min_s']}"
                 f":pix_th={bs['pix_th']}",
                 "-an", "-f", "null", "-"],
                capture_output=True, text=True)
        import re
        events = re.findall(
            r"black_start:([0-9.]+) black_end:([0-9.]+)",
            r.stderr)
        self.assertTrue(events, r.stderr[-500:])
        self.assertTrue(fg.black_event_fails(
            events, bs["fail_event_s"]), events)

    def test_catastrophic_loudness_routes_to_core(self):
        # Quiet film (-47 LUFS) -> core silence;
        # clipped (+21 dBTP) -> core media; non-finite
        # -> core media. Each reaches blocking_fails.
        cases = [
            (-47.0, -3.0, "silence"),
            (-15.0, 21.0, "media"),
            (float("-inf"), float("-inf"), "media"),
            (None, None, "media"),
        ]
        for lufs, tp, cid in cases:
            routed = fg.loudness_catastrophic_fails(
                lufs, tp)
            self.assertIn(cid, routed, (lufs, tp, routed))
            checks = {c: [] for c in fg.CHECK_IDS}
            for k, lines in routed.items():
                checks[k].extend(lines)
            self.assertTrue(
                fg.blocking_fails(
                    checks, list(fg.CHECK_IDS)),
                (lufs, tp))
        # Both catastrophic shapes at once route both.
        routed = fg.loudness_catastrophic_fails(-47.0, 21.0)
        self.assertEqual(set(routed), {"silence", "media"})

    def test_loudness_band_stays_advisory(self):
        # Outside the target band but not catastrophic
        # (-20 LUFS, -0.5 dBTP): no core routing, and
        # an advisory loudness FAIL alone never blocks.
        self.assertEqual(
            fg.loudness_catastrophic_fails(-20.0, -0.5),
            {})
        self.assertEqual(
            fg.loudness_catastrophic_fails(-35.0, 0.0),
            {})
        checks = {c: [] for c in fg.CHECK_IDS}
        checks["loudness"] = ["outside band"]
        self.assertEqual(
            fg.blocking_fails(checks, list(fg.CHECK_IDS)),
            [])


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


class Phase2JoinTests(unittest.TestCase):
    """Phase 2 (2026-12-26): silence on the narration stem
    with the film fallback, eye-framing scope + -vsync 0
    grab parity, explicit TIMEOUT labels, the streamed
    snapshot, and the concurrency cap."""

    def _film(self, tmp, audio_filter):
        """A 12 s 1080p-free film: gray video + the given
        lavfi audio, and the matching receipt-free run."""
        film = tmp / "film.mp4"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
             "color=c=gray:s=320x180:d=12:r=30", "-f", "lavfi",
             "-i", audio_filter, "-shortest", "-c:v", "libx264",
             "-pix_fmt", "yuv420p", "-c:a", "aac", str(film)],
            check=True)
        return film

    def _gate(self, film, extra=()):
        return subprocess.run(
            [sys.executable, "-B", str(HERE / "final_gates.py"),
             str(film), "--plan-frames", "360", *extra],
            capture_output=True, text=True)

    def test_silence_judges_narration_stem_with_film_fallback(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            # The mixed film never goes silent (a bed tone
            # runs throughout) ...
            film = self._film(
                tmp, "sine=f=220:d=12:sample_rate=48000")
            # ... but the narration stem carries a 7 s gap.
            gap = tmp / "narr-gap.wav"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                 "sine=f=440:d=12:sample_rate=48000,"
                 "volume=enable='between(t,3,10)':volume=0",
                 str(gap)], check=True)
            clean = tmp / "narr-clean.wav"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                 "sine=f=440:d=12:sample_rate=48000",
                 str(clean)], check=True)
            no_stem = self._gate(film)
            self.assertIn("silence=PASS", no_stem.stdout)
            self.assertIn("silence_source=film", no_stem.stdout)
            with_gap = self._gate(film, ["--narration-stem", str(gap)])
            self.assertIn("silence=FAIL", with_gap.stdout)
            self.assertIn("in the narration stem", with_gap.stdout)
            self.assertIn("silence_source=narration-stem",
                          with_gap.stdout)
            with_clean = self._gate(
                film, ["--narration-stem", str(clean)])
            self.assertIn("silence=PASS", with_clean.stdout)
            # loudnorm still measures the FILM either way
            lufs = lambda o: o.split("LUFS=")[1].split()[0]
            self.assertEqual(lufs(no_stem.stdout),
                             lufs(with_clean.stdout))
            # an unreadable stem fails silence CLOSED
            bad = tmp / "bad.wav"
            bad.write_bytes(b"not audio")
            r = self._gate(film, ["--narration-stem", str(bad)])
            self.assertIn("silence=FAIL", r.stdout)
            self.assertIn("failing closed", r.stdout)

    def test_eye_framing_scope_and_vsync_grab_parity(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            film = tmp / "film.mp4"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                 "testsrc2=s=320x180:d=6:r=30", "-c:v", "libx264",
                 "-bf", "3", str(film)], check=True)
            shots = [
                # no photo: skipped
                {"shot_id": "K1", "template": "KineticStatement",
                 "start": 0.0, "end": 2.0},
                # chart over a photo: judged (template is not
                # the test)
                {"shot_id": "T1", "template": "TimelineChart2",
                 "asset_id": "p", "start": 2.0, "end": 4.0},
                {"shot_id": "P1", "template": "PhotoCard",
                 "asset_id": "p", "start": 4.0, "end": 6.0}]
            (tmp / "sl.json").write_text(json.dumps({"shots": shots}))
            (tmp / "pool.json").write_text(json.dumps(
                {"p": {"file": "p.jpg"}}))
            seen = []
            fails, detail = fg.eye_framing_check(
                film, tmp / "sl.json", tmp / "pool.json",
                detector=lambda fr: seen.append(Path(fr).name) or [])
            self.assertEqual(fails, [])
            self.assertIn("judged 6", detail)
            self.assertEqual(sorted(seen), sorted(
                f"{s}_{l}.png" for s in ("T1", "P1")
                for l in ("start", "mid", "end")))
            # clipped faces still fail, reported in shot order
            det = lambda fr: [{"x": 10, "y": -20, "w": 50, "h": 60,
                               "landmarks": [(20, 2), (40, 2)]}]
            fails, _ = fg.eye_framing_check(
                film, tmp / "sl.json", tmp / "pool.json",
                detector=det)
            self.assertEqual(
                [f.split()[1] + ":" + f.split()[2].rstrip(":") for f in fails],
                ["T1:start", "T1:mid", "T1:end",
                 "P1:start", "P1:mid", "P1:end"])
            # -vsync 0 grabs the very frame the plain grab does
            for t in (0.2, 3.0, 5.8):
                a = subprocess.run(
                    ["ffmpeg", "-v", "error", "-ss", str(t), "-i",
                     str(film), "-frames:v", "1", "-f", "image2pipe",
                     "-vcodec", "png", "-"], capture_output=True)
                b = subprocess.run(
                    ["ffmpeg", "-v", "error", "-ss", str(t), "-i",
                     str(film), "-frames:v", "1", "-vsync", "0",
                     "-f", "image2pipe", "-vcodec", "png", "-"],
                    capture_output=True)
                self.assertEqual(a.stdout, b.stdout, t)
                self.assertTrue(a.stdout)

    def test_timeouts_are_labelled_timeout(self):
        with tempfile.TemporaryDirectory() as td:
            args = _scan_inputs(Path(td), n_stills=2)
            to = lambda cmd, timeout=None: (
                fg.ADVISORY_TIMEOUT_RC,
                "TIMEOUT after 900s (advisory bound "
                "ADVISORY_TIMEOUT_S): boom")
            res = fg.run_advisory_checks(args, "spec.json", runner=to)
            scan = [r for r in res
                    if r["id"] == "unexpected_text_scan"][0]
            self.assertEqual(scan["verdict"], "INCOMPLETE")
            self.assertIn("TIMEOUT", scan["detail"])
            self.assertNotIn("exited -1", scan["detail"])
            fails, detail = fg.run_counter_film_check(
                "film.mp4", "sl.json", None, runner=to)
            self.assertTrue(fails)  # still a blocking failure
            self.assertIn("TIMEOUT", fails[0])
            self.assertIn("TIMEOUT", detail)
            # a real timeout through _advisory_run
            rc, out = fg._advisory_run(
                [sys.executable, "-c", "import time; time.sleep(5)"],
                timeout=0.5)
            self.assertEqual(rc, fg.ADVISORY_TIMEOUT_RC)
            self.assertTrue(out.startswith("TIMEOUT"))

    def test_concurrency_cap_and_streamed_snapshot(self):
        import os
        self.assertEqual(fg._PROC_SLOTS._initial_value,
                         max(1, os.cpu_count() or 1))
        with tempfile.TemporaryDirectory() as td:
            film = self._film(Path(td),
                              "sine=f=220:d=12:sample_rate=48000")
            r = self._gate(film)
            want = hashlib.sha256(film.read_bytes()).hexdigest()
            self.assertIn(f"file_sha256={want}", r.stdout)
            self.assertIn("frames=360/360", r.stdout)


class CodeRabbitRound3Tests(unittest.TestCase):
    """Round 3 #6/#8/#16/#17/#18 (eye #7 above):
    blocking-class advisory blocks, core face/s6
    absence is INCOMPLETE, NumberCard bindings are
    judged, fabricated counter origins are core."""

    def test_blocking_class_advisory_blocks(self):
        res = [{"id": "unexpected_text_scan",
                "verdict": "FAIL", "blocking": True,
                "detail": "undeclared overlay"},
               {"id": "small_speaker_check",
                "verdict": "FAIL", "detail": "loud"}]
        self.assertEqual(
            len(fg.advisory_blocking_fails(
                res, require=True)), 1)
        self.assertEqual(
            len(fg.advisory_blocking_fails(
                res, require=False)), 1)
        # metadata-only stays advisory
        self.assertEqual(fg.advisory_blocking_fails(
            [res[1]], require=True), [])

    def test_focal_face_absent_or_invalid_core_incomplete(self):
        import validate_shotlist as vs
        from PIL import Image
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            Image.new("RGB", (800, 600)).save(tmp / "p.jpg")
            for entry in (
                    {"file": "p.jpg",
                     "content_class": "photograph",
                     "identity_as_read":
                         "portrait of a man"},
                    {"file": "p.jpg",
                     "face": {"x0": .9, "y0": .9,
                              "x1": .1, "y1": .1}}):
                v = vs.Violations()
                with v.check('focal_face.face_in_frame'):
                    v.ran('focal_face.eye_top_containment')
                    vs.check_focal_face(
                        v, "S1", "PhotoCard",
                        {"focal": {"x": .5, "y": .4}},
                        entry, tmp)
                vd = v.verdicts()
                self.assertIn(
                    vd['focal_face.face_in_frame'],
                    ("FAIL", "INCOMPLETE"))
                self.assertIn(
                    vd['focal_face.eye_top_containment'],
                    ("FAIL", "INCOMPLETE"))
            v = vs.Violations()
            with v.check('focal_face.face_in_frame'):
                v.ran('focal_face.eye_top_containment')
                vs.check_focal_face(
                    v, "S1", "PhotoCard",
                    {"focal": {"x": .5, "y": .2},
                     "camera": {"scaleFrom": 1.04,
                                "scaleTo": 1.04,
                                "txFrom": 0, "txTo": 0}},
                    {"file": "p.jpg",
                     "face": {"x0": .4, "y0": .1,
                              "x1": .6, "y1": .3}}, tmp)
            vd = v.verdicts()
            self.assertEqual(
                vd['focal_face.face_in_frame'], "PASS")
            self.assertEqual(
                vd['focal_face.eye_top_containment'],
                "PASS")

    def test_numbercard_mechanism_binding_judged(self):
        import validate_shotlist as vs
        cues = {"C1": {"span_start": 0.0,
                       "span_end": 5.0,
                       "text": "drivers paid six "
                               "million barrels"}}

        def nc(value):
            v = vs.Violations()
            vs.check_mechanism_bindings(
                v, {"shot_id": "S1",
                    "template": "NumberCard2",
                    "start": 0, "duration_s": 5,
                    "narration": {"cue_id": "C1"},
                    "props": {"value": value,
                              "label": {
                                  "text": "BARRELS",
                                  "reveal": [2.8, 3.5]}}},
                cues, 0.2)
            return v
        base = {"cue": "C1", "anchor": "six million",
                "anchor_onset_s": 2.0,
                "reveal": [2.0, 2.7]}
        bad = nc({**base, "value": 99,
                  "valueText": "99"})
        self.assertTrue(any(
            f["check_id"]
            == "validator.mechanism_bindings"
            for f in bad.findings), bad.findings)
        good = nc({**base, "value": 6,
                   "valueText": "6M"})
        self.assertEqual(good.findings, [])
        plain = nc({"text": "6M",
                    "reveal": [2.0, 2.7]})
        self.assertEqual(plain.findings, [])
        # CodeRabbit 6430690138: the renderer's required
        # display field is text; a bound NumberCard
        # carrying only text judges numerically.
        text_good = nc({**base, "text": "6M"})
        self.assertEqual(text_good.findings, [])
        text_bad = nc({**base, "text": "7M"})
        self.assertTrue(any(
            "anchor-numeric-mismatch" in f["text"]
            for f in text_bad.findings),
            text_bad.findings)
        # diagram step_anchors are sync metadata, not
        # mechanism elements
        v = vs.Violations()
        vs.check_mechanism_bindings(
            v, {"shot_id": "S1",
                "template": "NumberCard2", "start": 0,
                "duration_s": 5,
                "narration": {"cue_id": "C1"},
                "props": {"value": {"text": "6M",
                                    "reveal": [2.0, 2.7]},
                          "diagram": {"step_anchors": [
                              {"cue": "C1",
                               "word": "drivers",
                               "onset_s": 0.5}]}}},
            cues, 0.2)
        self.assertEqual(v.findings, [])

    def test_s6_unmeasured_backing_incomplete(self):
        import validate_shotlist as vs

        def s6(entry):
            v = vs.Violations()
            with v.check(
                    'validator.s6_plate_over_numeric'):
                vs.check_s6_gate(
                    v, {"shot_id": "S1",
                        "template": "NumberCard",
                        "asset_id": "a"},
                    {"assets": {"a": entry}})
            return v.verdicts()[
                'validator.s6_plate_over_numeric']
        self.assertEqual(s6({"file": "x.jpg"}),
                         "INCOMPLETE")
        self.assertEqual(
            s6({"text_block": {"numeric": False}}),
            "INCOMPLETE")
        # CodeRabbit 6434664890: bare declarations are
        # not measured evidence.
        self.assertEqual(
            s6({"text_block": {"numeric": False,
                               "text": ""}}), "INCOMPLETE")
        self.assertEqual(
            s6({"text_block": {"tool": "anything",
                               "line_boxes": []}}),
            "INCOMPLETE")
        self.assertEqual(
            s6({"text_block": {
                "tool": "measure_text_block/2.11",
                "source_sha256": "a" * 64,
                "line_boxes": []}}), "INCOMPLETE")
        self.assertEqual(
            s6({"source_sha256": "a" * 64, "text_block": {
                "tool": "measure_text_block/2.11",
                "source_sha256": "a" * 64,
                "line_boxes": []}}), "PASS")
        self.assertEqual(
            s6({"text_block": {"text": "42 dollars"}}),
            "FAIL")

    def test_fabricated_counter_origin_is_core_claim(self):
        import validate_shotlist as vs

        def tok(token, onset, words=None):
            return {"token": token, "onset": onset,
                    "end": onset + 0.3,
                    "words": words or [token]}
        alignment = {"tokens": [
            tok("drivers", 0.5), tok("paid", 1.0),
            tok("num<6000000>", 2.0,
                ["six", "million"]),
            tok("barrels", 2.8)]}
        cues = {"C1": {"span_start": 0.0,
                       "span_end": 10.0,
                       "text": "drivers paid six "
                               "million barrels"}}
        shot = {"shot_id": "E21_01",
                "template": "NumberCard2", "start": 0,
                "end": 10, "duration_s": 10,
                "narration": {"cue_id": "C1"},
                "props": {
                    "value": {"text": "6M",
                              "claim": "C05",
                              "anchors": [
                                  {"at": 0.5, "value": 0,
                                   "sync": {
                                       "cue": "C1",
                                       "word": "drivers"}},
                                  {"at": 2.0, "value": 6,
                                   "sync": {
                                       "cue": "C1",
                                       "word": "six"}}]},
                    "label": {"text": "BARRELS",
                              "reveal": [2.8, 3.5]}}}
        v = vs.Violations()
        with v.check('validator.motion_checklist'):
            vs.check_owner_viewing(
                v, [shot], 21, alignment=alignment,
                cues=cues,
                designated={"C05": {6000000.0}})
        fab = [f for f in v.findings
               if "fabricated" in f["text"]]
        self.assertTrue(fab, v.findings)
        self.assertTrue(all(
            f["check_id"]
            == "validator.claim_value_binding"
            for f in fab), fab)


class DraftResolutionTests(unittest.TestCase):
    """540p draft mode (owner-approved exception,
    2026-12-29): pixel-sharpness/OCR legs advisory on a
    draft; audio/duration/integrity legs still block;
    1080p unchanged."""

    def setUp(self):
        self._saved = (fg.ADVISORY_CHECKS, dict(fg._DRAFT))

        def _restore():
            fg.ADVISORY_CHECKS = self._saved[0]
            fg._DRAFT.clear()
            fg._DRAFT.update(self._saved[1])
        self.addCleanup(_restore)

    def _checks(self):
        ids = list(fg.CHECK_IDS) + ["sync_offset", "eye_framing",
                                    "counter_film"]
        return ids, {cid: [] for cid in ids}

    def test_1080p_keeps_every_leg_blocking(self):
        self.assertEqual(1.0, fg.enable_draft_mode("1080p"))
        self.assertEqual(fg.ADVISORY_CHECKS, frozenset({"loudness"}))
        ids, checks = self._checks()
        checks["counter_film"].append("value not on film")
        checks["eye_framing"].append("eyes cropped")
        self.assertEqual(2, len(fg.blocking_fails(checks, ids)))
        adv = [{"id": "unexpected_text_scan", "verdict": "FAIL",
                "blocking": True, "detail": "x"}]
        self.assertEqual(1, len(fg.advisory_blocking_fails(adv)))

    def test_540p_demotes_pixel_and_ocr_legs_only(self):
        self.assertEqual(0.5, fg.enable_draft_mode("540p"))
        ids, checks = self._checks()
        checks["counter_film"].append("value not on film")
        checks["eye_framing"].append("eyes cropped")
        self.assertEqual([], fg.blocking_fails(checks, ids))
        self.assertIn("counter_film=ADVISORY-FAIL",
                      fg.checks_line(checks, ids))
        adv = [{"id": "unexpected_text_scan", "verdict": "FAIL",
                "blocking": True, "detail": "x"}]
        self.assertEqual([], fg.advisory_blocking_fails(adv))
        # audio, duration and film-integrity legs still block
        for cid in ("frame_count", "av_parity", "silence",
                    "black", "media", "sync_offset"):
            _, checks = self._checks()
            checks[cid].append("broken")
            self.assertEqual(1, len(fg.blocking_fails(checks, ids)),
                             cid)

    def test_draft_media_spec_scales_geometry_only(self):
        spec = fg.load_spec(fg.DEFAULT_SPEC)["media"] \
            if hasattr(fg, "load_spec") else None
        spec = spec or {"width": 1920, "height": 1080,
                        "codec": "h264"}
        d = fg.draft_media_spec(spec, 0.5)
        self.assertEqual((960, 540), (d["width"], d["height"]))
        self.assertEqual({k: v for k, v in spec.items()
                          if k not in ("width", "height")},
                         {k: v for k, v in d.items()
                          if k not in ("width", "height")})
        self.assertIs(fg.draft_media_spec(spec, 1.0), spec)

    def test_unknown_resolution_fails_closed(self):
        with self.assertRaises(ValueError):
            fg.enable_draft_mode("720p")


class NumberCardS6Tests(unittest.TestCase):
    def test_plain_numbercard_plate_over_numeric_fails(self):
        import validate_shotlist as vs
        v = vs.Violations()
        with v.check('validator.s6_plate_over_numeric'):
            vs.check_s6_gate(
                v,
                {"shot_id": "E22_01", "template": "NumberCard",
                 "asset_id": "doc"},
                {"assets": {"doc": {"text_block": {
                    "text": "42 dollars"}}}})
        doc = v.verdicts_doc()
        self.assertEqual(
            doc["verdicts"]["validator.s6_plate_over_numeric"],
            "FAIL")


if __name__ == "__main__":
    unittest.main(verbosity=2)
