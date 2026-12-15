#!/usr/bin/env python3
"""Planted-defect suite: known defect classes must redden.

Every successful attack / owner-caught defect becomes a
standing test (AGENTS.md). The frozen-format suites already
plant slideshow/fake-diagram/face/word-sync defects in CI;
this suite plants the restoration classes that had NO
standing test: centre-crop/textless Short, registry drift,
decorative/anachronistic/unlicensed image, analytics proxy
substitution, hand-typed distribution row, incomplete
publication package, absent listening record, silent-tail
music bed, vertical/promptless thumbnail. Each case drives
the real consumer and asserts refusal; a control case
asserts the good input passes, so the suite cannot go green
by refusing everything.
"""
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "TOOLCHAIN" / "SYSTEM"
                       / "scripts" / "python"))
sys.path.insert(0, str(ROOT / "TOOLCHAIN" / "FROZEN_FORMAT_V1"
                       / "tools"))

import distribution_record as DR  # noqa: E402
import episode_state as E  # noqa: E402
import listening_record as LR  # noqa: E402
import make_short as MS  # noqa: E402
import music_bed as MB  # noqa: E402
import publication_package as PP  # noqa: E402
import shorts_registry as SR  # noqa: E402
import thumbnail_contract as TC  # noqa: E402


def _ffmpeg(args):
    proc = subprocess.run(["ffmpeg", "-y", *args],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr[-1500:]


class ShortsDefects(unittest.TestCase):
    def test_textless_window_refuses(self):
        cues = [{"start": 100.0, "end": 110.0,
                 "text": "words far from the cut"}]
        with self.assertRaisesRegex(ValueError, "narration text"):
            MS.caption_pages(cues, 0.0, 35.0)

    def test_duration_outside_25_40_refuses(self):
        with self.assertRaisesRegex(ValueError, "25-40"):
            MS.build_command("f.mp4", "o.mp4", 0, 12, "x.ass")

    def test_no_centre_crop_in_command(self):
        cmd = " ".join(MS.build_command("f.mp4", "o.mp4", 0, 35,
                                        "x.ass"))
        self.assertIn("overlay=0:300", cmd)
        self.assertIn("ass=x.ass", cmd)
        self.assertNotIn("crop='min(iw", cmd)

    def test_hybrid_short_produced_and_probed(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            film = td / "film.mp4"
            _ffmpeg(["-f", "lavfi", "-i",
                     "color=c=blue:size=640x360:rate=5:duration=40",
                     "-f", "lavfi", "-i",
                     "sine=frequency=440:duration=40",
                     "-shortest", "-c:v", "libx264",
                     "-pix_fmt", "yuv420p", "-c:a", "aac",
                     str(film)])
            cues = td / "cues.json"
            cues.write_text(json.dumps({"spans": [
                {"span_start": 0, "span_end": 30,
                 "text": " ".join(["word"] * 60)}]}))
            out = MS.make_short(film, td / "s.mp4", 0, 30,
                                "A hook that stands alone", cues)
            self.assertIsNone(MS.probe_short(out))
            # Planted: a horizontal 30s file is not a Short.
            bad = td / "bad.mp4"
            _ffmpeg(["-f", "lavfi", "-i",
                     "color=c=blue:size=640x360:rate=5:duration=30",
                     "-f", "lavfi", "-i",
                     "sine=frequency=440:duration=30",
                     "-shortest", "-c:v", "libx264",
                     "-pix_fmt", "yuv420p", "-c:a", "aac",
                     str(bad)])
            self.assertIn("not 1080x1920", MS.probe_short(bad))


class RegistryDefects(unittest.TestCase):
    ENTRY = {"video_id": "AbCdEfGhIjK", "date": "2026-12-24",
             "slot": 2, "episode": 21,
             "hook": "A hook that stands alone"}

    def test_duplicate_and_slot_collision_refuse(self):
        with tempfile.TemporaryDirectory() as td:
            reg = Path(td) / "shorts-registry.json"
            SR.add_entry(reg, dict(self.ENTRY))
            with self.assertRaisesRegex(SR.RegistryError,
                                        "already registered"):
                SR.add_entry(reg, dict(self.ENTRY))
            clash = dict(self.ENTRY, video_id="ZyXwVuTsRqP")
            with self.assertRaisesRegex(SR.RegistryError, "slot"):
                SR.add_entry(reg, clash)
            doc = json.loads(reg.read_text())
            self.assertEqual(doc["shorts"], ["AbCdEfGhIjK"])
            self.assertEqual(SR.validate_registry(doc), [])

    def test_views_without_date_refuses(self):
        with self.assertRaisesRegex(SR.RegistryError,
                                    "views_as_of"):
            SR.validate_entry(dict(self.ENTRY, views=10))


def _asset(**over):
    asset = {
        "file": "duer.jpg", "license": "Public domain",
        "license_provenance":
            "https://www.loc.gov/item/2004661234/",
        "identity_as_read":
            "Miniature portrait captioned COL. WILLIAM DUER "
            "in an oval frame, read on the page itself.",
        "audit_verdict": "PASS",
        "narration_line": "William Duer wrote to his creditor.",
        "subject": "William Duer",
        "depicted_period": [1790, 1792], "line_year": 1792,
        "content_class": "photograph",
    }
    asset.update(over)
    return asset


class ImageDefects(unittest.TestCase):
    def test_good_asset_passes(self):
        self.assertEqual(
            E._image_enforcement_problems("a1", _asset()), [])

    def test_decorative_refuses(self):
        problems = E._image_enforcement_problems(
            "a1", _asset(subject="atmosphere texture"))
        self.assertTrue(any("decorative" in p
                            for p in problems), problems)

    def test_anachronistic_refuses(self):
        problems = E._image_enforcement_problems(
            "a1", _asset(depicted_period=[1960, 1963],
                         line_year=1933))
        self.assertTrue(any("anachronistic" in p
                            for p in problems), problems)

    def test_arkivism_provenance_refuses(self):
        problems = E._image_enforcement_problems(
            "a1", _asset(
                license_provenance="https://arkivism.com/item/1"))
        self.assertTrue(any("Arkivism" in p
                            for p in problems), problems)

    def test_modern_asset_on_historical_beat_refuses(self):
        # E21 round 2: enforcement from Episode 21; a modern
        # photograph (depicted 2010-2026) under a 1974 line
        # with no justification refuses.
        self.assertEqual(E.IMAGE_ENFORCEMENT_FROM_EPISODE, 21)
        problems = E._image_enforcement_problems(
            "a1", _asset(depicted_period=[2010, 2026],
                         line_year=1974))
        self.assertTrue(any("anachronistic" in p
                            for p in problems), problems)
        # The same modern asset on a present-day line stands.
        self.assertEqual(
            E._image_enforcement_problems(
                "a1", _asset(depicted_period=[2010, 2026],
                             line_year=2026,
                             present_day_line=True)), [])

    def test_missing_identity_refuses(self):
        problems = E._image_enforcement_problems(
            "a1", _asset(identity_as_read="", audit_verdict=""))
        self.assertGreaterEqual(len(problems), 2)


class AnalyticsDefects(unittest.TestCase):
    def _analytics(self, td, metrics):
        doc = {"schema": "timeledger.analytics-checkpoint.v2",
               "producer": "scripts/analytics_checkpoint.py",
               "checkpoint_day": 2, "video_id": "AbCdEfGhIjK",
               "observed_at": "2026-12-20", "metrics": metrics}
        path = Path(td) / "analytics.json"
        path.write_text(json.dumps(doc))
        return path

    def test_studio_only_impressions_refuse_distribution(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._analytics(td, {
                "impressions": {"value": None,
                                "status": "studio_only"},
                "ctr": {"value": 4.2, "status": "ok"},
                "views": {"value": 100, "status": "ok"},
                "subs": {"value": 2, "status": "ok"}})
            with self.assertRaisesRegex(DR.DistributionError,
                                        "impressions"):
                DR.build_distribution(
                    path, 20, "2026-12-17",
                    ["https://www.youtube.com/shorts/AbCdEfGhIjK"],
                    ["https://www.reddit.com/r/x/comments/abc"])

    def test_good_distribution_row_builds(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._analytics(td, {
                "impressions": {"value": 900, "status": "ok"},
                "ctr": {"value": 4.2, "status": "ok"},
                "views": {"value": 100, "status": "ok"},
                "subs": {"value": 2, "status": "ok"}})
            row = DR.build_distribution(
                path, 20, "2026-12-17",
                ["https://www.youtube.com/shorts/AbCdEfGhIjK"],
                ["https://www.reddit.com/r/x/comments/abc"])
            self.assertEqual(row["metrics"]["views"], 100)
            self.assertEqual(
                row["analytics_sha256"],
                hashlib.sha256(path.read_bytes()).hexdigest())


class ProducerDefects(unittest.TestCase):
    SPEC = {"title": "The Only Time America Paid Off Its Debt",
            "description": "In 1835 the debt hit zero.",
            "tags": ["national debt", "Andrew Jackson"],
            "pinned_comment": "Which explanation convinces you?"}

    def test_package_round_trips(self):
        text = PP.build_package(dict(self.SPEC))
        self.assertIn("## 3. Video description", text)

    def test_three_titles_below_threshold_refuse(self):
        spec = dict(self.SPEC,
                    titles=["One", "Two", "Three"],
                    expected_impressions=500)
        spec.pop("title")
        with self.assertRaisesRegex(PP.PackageError, "3000"):
            PP.build_package(spec)

    def test_package_without_tags_refuses(self):
        with self.assertRaisesRegex(PP.PackageError, "tags"):
            PP.build_package(dict(self.SPEC, tags=[]))

    def test_listening_fail_verdict_refuses(self):
        doc = {"schema": LR.SCHEMA,
               "producer": "listening_record.py",
               "narration_sha256": "a" * 64,
               "alignment_sha256": "b" * 64,
               "listener": "agent",
               "join_listen_through": "join at 5:08 clean",
               "measured": {"duration_s": 600},
               "verdict": "FAIL",
               "problems": ["silence gap 4.0s"]}
        problems = LR.validate_record(doc, alignment_sha256="b" * 64)
        self.assertTrue(any("FAIL" in p for p in problems))

    def test_thumbnail_proof_prompt_and_vertical_refuse(self):
        with tempfile.TemporaryDirectory() as td:
            from PIL import Image
            vertical = Path(td) / "v.png"
            Image.new("RGB", (720, 1280), "red").save(vertical)
            with self.assertRaisesRegex(ValueError, "16:9|below"):
                TC.build_proof(vertical,
                               "YouTube Thumbnail, gold coins",
                               "A title")
            good = Path(td) / "g.png"
            Image.new("RGB", (1280, 720), "red").save(good)
            with self.assertRaisesRegex(ValueError,
                                        "YouTube Thumbnail"):
                TC.build_proof(good, "gold coins falling",
                               "A title")
            proof = TC.build_proof(
                good, "YouTube Thumbnail, gold coins", "A title")
            self.assertEqual(
                TC.validate_proof(proof, good.read_bytes()), [])
            self.assertTrue(TC.validate_proof(
                proof, vertical.read_bytes()))


class MusicDefects(unittest.TestCase):
    def _bank(self, td):
        bank = Path(td) / "bank"
        bank.mkdir()
        sums = []
        for name, freq in (("a-track.mp3", 330),
                           ("b-track.mp3", 440)):
            path = bank / name
            _ffmpeg(["-f", "lavfi", "-i",
                     f"sine=frequency={freq}:duration=3",
                     "-c:a", "libmp3lame", str(path)])
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            sums.append(f"{digest}  {name}")
        (bank / "SHA256SUMS").write_text("\n".join(sums) + "\n")
        return bank

    def test_bed_covers_whole_film_no_silent_tail(self):
        with tempfile.TemporaryDirectory() as td:
            bank = self._bank(td)
            out = Path(td) / "bed.wav"
            record = MB.build_bed("E22", 7.0, out, bank,
                                  fetch=False)
            self.assertGreaterEqual(record["bed_duration_s"], 6.75)
            self.assertGreaterEqual(len(record["segments"]), 3)
            self.assertEqual(
                sum(s["take_s"] for s in record["segments"]), 7.0)

    def test_tampered_track_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            bank = self._bank(td)
            (bank / "a-track.mp3").write_bytes(b"tampered")
            (bank / "b-track.mp3").write_bytes(b"tampered")
            with self.assertRaisesRegex(MB.MusicBedError,
                                        "hash mismatch"):
                MB.build_bed("E22", 7.0, Path(td) / "bed.wav",
                             bank, fetch=False)


if __name__ == "__main__":
    unittest.main()
