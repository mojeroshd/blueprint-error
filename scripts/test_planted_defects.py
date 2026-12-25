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
import youtube_upload as YU  # noqa: E402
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

    def test_detailed_crop_and_half_hybrid_refused(self):
        # Detailed/noise centre-crop: natural row steps at
        # y=300/908 exceed the old absolute seam floor, but
        # the seam is no larger than neighbouring row steps.
        # Half hybrid + half crop: best-of-samples passed
        # it; 4-of-5 seam frames refuse it.
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            from PIL import Image
            import random
            rng = random.Random(7)
            img = Image.new("L", (960, 540))
            img.putdata([rng.randrange(256)
                         for _ in range(960 * 540)])
            still = td / "noise.png"
            img.convert("RGB").save(still)
            film = td / "film.mp4"
            _ffmpeg(["-loop", "1", "-framerate", "5",
                     "-i", str(still),
                     "-f", "lavfi", "-i",
                     "sine=frequency=440:duration=27",
                     "-t", "27",
                     "-shortest", "-c:v", "libx264",
                     "-preset", "ultrafast", "-crf", "32",
                     "-pix_fmt", "yuv420p", "-c:a", "aac",
                     str(film)])
            crop = td / "crop.mp4"
            _ffmpeg(["-i", str(film), "-t", "26",
                     "-vf", "crop=304:540,scale=1080:1920",
                     "-c:v", "libx264", "-preset", "ultrafast",
                     "-crf", "32", "-pix_fmt", "yuv420p",
                     "-c:a", "aac", str(crop)])
            self.assertIn("no hybrid band seam",
                          MS.probe_short(crop))
            cues = td / "cues.json"
            cues.write_text(json.dumps({"spans": [
                {"span_start": 0, "span_end": 26,
                 "text": " ".join(["ledger"] * 60)}]}))
            src = td / "src.mp4"
            _ffmpeg(["-f", "lavfi", "-i",
                     "testsrc2=size=960x540:rate=5:duration=27",
                     "-f", "lavfi", "-i",
                     "sine=frequency=440:duration=27",
                     "-shortest", "-c:v", "libx264",
                     "-preset", "ultrafast", "-crf", "28",
                     "-pix_fmt", "yuv420p", "-c:a", "aac",
                     str(src)])
            hybrid = MS.make_short(src, td / "hybrid.mp4", 0,
                                   26, "A hook that stands "
                                   "alone", cues)
            self.assertIsNone(MS.probe_short(hybrid))
            crop2 = td / "crop2.mp4"
            _ffmpeg(["-i", str(src), "-t", "26",
                     "-vf", "crop=304:540,scale=1080:1920",
                     "-c:v", "libx264", "-preset", "ultrafast",
                     "-crf", "28", "-pix_fmt", "yuv420p",
                     "-c:a", "aac", str(crop2)])
            half = td / "half.mp4"
            _ffmpeg(["-i", str(hybrid), "-i", str(crop2),
                     "-filter_complex",
                     "[0:v]trim=0:14,setpts=PTS-STARTPTS,"
                     "setsar=1,fps=5[v0];"
                     "[1:v]trim=0:12,setpts=PTS-STARTPTS,"
                     "setsar=1,fps=5[v1];"
                     "[v0][v1]concat=n=2:v=1:a=0[v];"
                     "[0:a]atrim=0:26[a]",
                     "-map", "[v]", "-map", "[a]",
                     "-c:v", "libx264", "-preset", "ultrafast",
                     "-crf", "28", "-pix_fmt", "yuv420p",
                     "-c:a", "aac", str(half)])
            self.assertIn("no hybrid band seam",
                          MS.probe_short(half))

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

    def test_one_probe_for_producer_and_uploader(self):
        # The duplicate probe is deleted: both consumers judge
        # a Short file through the same function object.
        self.assertIs(YU._probe_short_file, MS.probe_short)

    def test_centre_crop_refused_hybrid_passes(self):
        # The owner-caught form: crop=608:1080,scale to
        # 1080x1920 -- right container, film text cut off, no
        # band, no hook/caption. Metadata alone passed it;
        # the seam test must refuse it, and the hybrid cut
        # from the same film must pass.
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            film = td / "film.mp4"
            _ffmpeg(["-f", "lavfi", "-i",
                     "testsrc2=size=1920x1080:rate=5:duration=32",
                     "-f", "lavfi", "-i",
                     "sine=frequency=440:duration=32",
                     "-shortest", "-c:v", "libx264",
                     "-preset", "ultrafast", "-crf", "28",
                     "-pix_fmt", "yuv420p", "-c:a", "aac",
                     str(film)])
            cues = td / "cues.json"
            cues.write_text(json.dumps({"spans": [
                {"span_start": 0, "span_end": 30,
                 "text": " ".join(["ledger"] * 60)}]}))
            hybrid = MS.make_short(film, td / "hybrid.mp4", 0, 30,
                                   "A hook that stands alone", cues)
            self.assertIsNone(MS.probe_short(hybrid))
            crop = td / "crop.mp4"
            _ffmpeg(["-i", str(film), "-t", "30",
                     "-vf", "crop=608:1080,scale=1080:1920",
                     "-c:v", "libx264", "-preset", "ultrafast",
                     "-crf", "28", "-pix_fmt", "yuv420p",
                     "-c:a", "aac", str(crop)])
            self.assertIn("no hybrid band seam at y=300",
                          MS.probe_short(crop))
            self.assertIn("no hybrid band seam",
                          YU._probe_short_file(crop))

    def test_hybrid_geometry_without_text_refused(self):
        # Band + blurred fill but no hook/caption burned:
        # seam passes, ink must refuse.
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            out = td / "notext.mp4"
            _ffmpeg(["-f", "lavfi", "-i",
                     "color=c=blue:size=1280x720:rate=5:duration=30",
                     "-f", "lavfi", "-i",
                     "sine=frequency=440:duration=30",
                     "-filter_complex",
                     "[0:v]split=2[bg][fg];"
                     "[bg]scale=1080:1920:"
                     "force_original_aspect_ratio=increase,"
                     "crop=1080:1920,boxblur=40:5,"
                     "eq=brightness=-0.35[bg2];"
                     "[fg]scale=1080:608[fg2];"
                     "[bg2][fg2]overlay=0:300[v]",
                     "-map", "[v]", "-map", "1:a", "-shortest",
                     "-c:v", "libx264", "-preset", "ultrafast",
                     "-pix_fmt", "yuv420p", "-c:a", "aac", str(out)])
            self.assertIn("no hook ink", MS.probe_short(out))

    def test_near_black_hybrid_refused_no_exemption(self):
        # Tenth audit (2026-12-15): the near-black seam
        # exemption let a dark-matte centre-crop with
        # hook/caption burned over it pass. Exemption
        # dropped: a film so dark no seam shows in 4 of 5
        # sampled frames is refused fail-closed.
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            film = td / "film.mp4"
            _ffmpeg(["-f", "lavfi", "-i",
                     "color=c=black:size=1280x720:rate=5:duration=32",
                     "-f", "lavfi", "-i",
                     "sine=frequency=440:duration=32",
                     "-shortest", "-c:v", "libx264",
                     "-pix_fmt", "yuv420p", "-c:a", "aac",
                     str(film)])
            cues = td / "cues.json"
            cues.write_text(json.dumps({"spans": [
                {"span_start": 0, "span_end": 30,
                 "text": " ".join(["ledger"] * 60)}]}))
            with self.assertRaisesRegex(ValueError,
                                        "no hybrid band seam"):
                MS.make_short(film, td / "s.mp4", 0, 30,
                              "A hook that stands alone", cues)

    def test_dark_matte_crop_with_text_refused(self):
        # The tenth-audit plant: centre-crop of a dark matte
        # with hook/caption boxes burned over it. Ink is
        # present; no band seam exists in any frame.
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            out = td / "darkcrop.mp4"
            _ffmpeg(["-f", "lavfi", "-i",
                     "color=c=0x101418:size=1080x1920:rate=5:"
                     "duration=30",
                     "-f", "lavfi", "-i",
                     "sine=frequency=440:duration=30",
                     "-vf",
                     "drawbox=x=200:y=80:w=680:h=70:"
                     "color=white:t=fill,"
                     "drawbox=x=150:y=1050:w=780:h=180:"
                     "color=white:t=fill",
                     "-shortest", "-c:v", "libx264",
                     "-preset", "ultrafast", "-pix_fmt",
                     "yuv420p", "-c:a", "aac", str(out)])
            self.assertIn("no hybrid band seam",
                          MS.probe_short(out))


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


    def test_live_registry_validates_honest_absence(self):
        doc = json.loads(
            (ROOT / "docs" / "shorts-registry.json").read_text())
        self.assertEqual(SR.validate_registry(doc), [])
        for entry in doc["entries"]:
            self.assertNotIn(None, entry.values())
            if "slot" not in entry:
                self.assertLessEqual(entry["date"], "2026-12-23")
            if "hook" not in entry:
                self.assertIn("hook_status", entry)
            if "episode" not in entry:
                self.assertLess(entry["date"], "2026-12-14")

    def test_writer_on_copy_of_live_registry(self):
        with tempfile.TemporaryDirectory() as td:
            reg = Path(td) / "shorts-registry.json"
            reg.write_text((ROOT / "docs" / "shorts-registry.json")
                           .read_text())
            SR.add_entry(reg, dict(self.ENTRY))
            doc = json.loads(reg.read_text())
            self.assertEqual(SR.validate_registry(doc), [])
            self.assertEqual(len(doc["entries"]), 15)
            legacy = [e for e in doc["entries"]
                      if e["date"] <= "2026-12-23"]
            # The writer invents no slot for legacy entries.
            self.assertTrue(all("slot" not in e for e in legacy))
            self.assertIn(self.ENTRY["video_id"], doc["shorts"])

    def test_new_entry_violations_refuse(self):
        for over, pattern in [
                ({"slot": 3}, "slot 3 is not 1"),
                ({"slot": None}, "null"),
                ({"hook": None}, "null")]:
            with self.assertRaisesRegex(SR.RegistryError, pattern):
                SR.validate_entry(dict(self.ENTRY, **over))
        for drop in ("slot", "hook", "episode"):
            entry = {k: v for k, v in self.ENTRY.items()
                     if k != drop}
            with self.assertRaisesRegex(SR.RegistryError,
                                        f"{drop} is missing"):
                SR.validate_entry(entry)

    def test_legacy_absence_is_date_bounded(self):
        def doc_of(entry):
            return {"shorts": [entry["video_id"]],
                    "entries": [entry]}
        base = dict(self.ENTRY)
        # Slotless/hookless after the legacy bound refuses;
        # inside it, with hook_status, it validates.
        late = {k: v for k, v in base.items()
                if k not in ("slot", "hook")}
        late["hook_status"] = "unrecorded -- verify before recording"
        self.assertTrue(SR.validate_registry(doc_of(late)))
        early = dict(late, date="2026-12-20")
        self.assertEqual(SR.validate_registry(doc_of(early)), [])
        # Hookless legacy without hook_status refuses.
        silent = {k: v for k, v in early.items()
                  if k != "hook_status"}
        self.assertTrue(SR.validate_registry(doc_of(silent)))
        # Episodeless only before the writer landed.
        no_ep = {k: v for k, v in base.items() if k != "episode"}
        self.assertTrue(SR.validate_registry(doc_of(no_ep)))
        self.assertEqual(SR.validate_registry(
            doc_of(dict(no_ep, date="2026-12-10"))), [])

    def test_slot_collision_order_independent(self):
        slotted = dict(self.ENTRY, date="2026-12-20", slot=1)
        slotless = {k: v for k, v in self.ENTRY.items()
                    if k != "slot"}
        slotless.update(video_id="ZyXwVuTsRqP", date="2026-12-20")
        for entries in ([slotted, slotless], [slotless, slotted],
                        [slotless, dict(slotless,
                                        video_id="AbCdEfGhIjK")]):
            doc = {"shorts": [e["video_id"] for e in entries],
                   "entries": entries}
            problems = SR.validate_registry(doc)
            self.assertTrue(
                any("slotless" in p for p in problems),
                (entries, problems))
        # Two distinct recorded slots the same day are fine.
        ok = [dict(self.ENTRY, slot=1),
              dict(self.ENTRY, video_id="ZyXwVuTsRqP", slot=2)]
        doc = {"shorts": [e["video_id"] for e in ok],
               "entries": ok}
        self.assertEqual(SR.validate_registry(doc), [])

    def test_writer_refuses_beside_slotless_legacy(self):
        with tempfile.TemporaryDirectory() as td:
            reg = Path(td) / "shorts-registry.json"
            reg.write_text((ROOT / "docs" / "shorts-registry.json")
                           .read_text())
            # 2026-12-20 holds a slotless legacy entry: no
            # free slot can be proven beside it, either slot.
            for slot in (1, 2):
                with self.assertRaisesRegex(SR.RegistryError,
                                            "slotless"):
                    SR.add_entry(reg, dict(
                        self.ENTRY, date="2026-12-20", slot=slot))

    def test_validate_missing_registry_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            missing = str(Path(td) / "nope.json")
            self.assertEqual(
                SR.main(["validate", "--registry", missing]), 2)

    def test_views_without_date_refuses(self):
        with self.assertRaisesRegex(SR.RegistryError,
                                    "views_as_of"):
            SR.validate_entry(dict(self.ENTRY, views=10))


def _asset(**over):
    asset = {
        "file": "duer.jpg", "license": "Public domain",
        "license_provenance":
            "https://www.loc.gov/item/2004661234/",
        "source_page_url":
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
    if "source_year" not in over:
        period = asset["depicted_period"]
        asset["source_year"] = period[-1] \
            if isinstance(period, (list, tuple)) else period
    if "source_date_text" not in over:
        asset["source_date_text"] = (
            f"Date: {asset['source_year']}")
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
        # Blueprint Error (2026-12-24): enforced for every
        # episode from E1 — no era constant remains. A modern
        # photograph (depicted 2010-2026) under a 1974 line
        # with no justification refuses.
        self.assertFalse(hasattr(E, "IMAGE_ENFORCEMENT_FROM_EPISODE"))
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

    def test_period_justification_free_text_never_waives(self):
        # Audit 2026-12-15 proven loophole: a planted modern
        # asset under a 1974 line passed on its own
        # period_justification sentence. The waiver is
        # deleted — justification text changes nothing.
        problems = E._image_enforcement_problems(
            "a1", _asset(
                depicted_period=[2010, 2026], line_year=1974,
                period_justification=(
                    "Modern photograph of the same building; "
                    "the subject is unchanged since 1974 and "
                    "no period detail is claimed.")))
        self.assertTrue(any("anachronistic" in p
                            and "does not waive" in p
                            for p in problems), problems)
        # An old asset far before the line is the same hole.
        problems = E._image_enforcement_problems(
            "a1", _asset(
                depicted_period=[1920, 1920], line_year=1974,
                period_justification=(
                    "It shows a security instrument "
                    "generically, not a 1974 issue.")))
        self.assertTrue(any("anachronistic" in p
                            for p in problems), problems)

    def test_present_day_flag_only_on_present_day_line(self):
        # Typed present_day_line is not a waiver either: on
        # a historical line it refuses, however modern the
        # asset; with no line_year an old asset refuses.
        problems = E._image_enforcement_problems(
            "a1", _asset(depicted_period=[2010, 2026],
                         line_year=1974,
                         present_day_line=True))
        self.assertTrue(any("present_day_line" in p
                            for p in problems), problems)
        asset = _asset(depicted_period=[1973, 1974],
                       present_day_line=True)
        del asset["line_year"]
        problems = E._image_enforcement_problems("a1", asset)
        self.assertTrue(any("present_day_line" in p
                            for p in problems), problems)
        # Present-day line, present-era asset, no line_year:
        # stands.
        asset = _asset(depicted_period=[2010, 2026],
                       present_day_line=True)
        del asset["line_year"]
        self.assertEqual(
            E._image_enforcement_problems("a1", asset), [])

    def test_clean_and_near_period_pass(self):
        # Clean period PASS, and RULES S06 tolerance: a 1973
        # photograph under a 1974 line (1 year, within the
        # about-ten-years rule) needs no justification text.
        self.assertEqual(
            E._image_enforcement_problems(
                "a1", _asset(depicted_period=[1974, 1974],
                             line_year=1974)), [])
        self.assertEqual(
            E._image_enforcement_problems(
                "a1", _asset(depicted_period=[1973, 1973],
                             line_year=1974)), [])
        # Just past tolerance refuses even with justification.
        problems = E._image_enforcement_problems(
            "a1", _asset(
                depicted_period=[1963, 1963], line_year=1974,
                period_justification=(
                    "Same terminal system, eleven years "
                    "earlier, nothing period-specific.")))
        self.assertTrue(any("anachronistic" in p
                            for p in problems), problems)

    def test_source_year_binding_refuses_relabel(self):
        # Tenth audit: Riyadh typed depicted 1974, source
        # page dates the photo 2023 — relabel refuses even
        # though depicted_period covers the line year.
        problems = E._image_enforcement_problems(
            "riyadh", _asset(depicted_period=[1974, 1974],
                             line_year=1974, source_year=2023,
                             source_date_text="Date: 2023"))
        self.assertTrue(any("relabelled" in p
                            for p in problems), problems)
        # No source year at all: typed period is unbound.
        asset = _asset()
        del asset["source_year"], asset["source_date_text"]
        problems = E._image_enforcement_problems("a1", asset)
        self.assertTrue(any("source_year is missing" in p
                            for p in problems), problems)
        # Date text not carrying the year binds nothing.
        problems = E._image_enforcement_problems(
            "a1", _asset(source_date_text="Date: see page"))
        self.assertTrue(any("source_date_text" in p
                            for p in problems), problems)
        # Clean source binding passes (good asset).
        self.assertEqual(
            E._image_enforcement_problems("a1", _asset()), [])

    def test_filler_text_refuses(self):
        # Filler identity (generic caption) refuses.
        problems = E._image_enforcement_problems(
            "a1", _asset(
                identity_as_read="Physical location map of "
                                 "Saudi Arabia"))
        self.assertTrue(any("filler" in p
                            for p in problems), problems)
        # Filler source date refuses.
        problems = E._image_enforcement_problems(
            "a1", _asset(source_date_text="Date: undated"))
        self.assertTrue(any("filler" in p
                            for p in problems), problems)
        # Justification filler present at all refuses, even
        # on an otherwise clean period asset.
        problems = E._image_enforcement_problems(
            "a1", _asset(period_justification=(
                "Same city, same palaces, nothing "
                "period-specific is claimed here.")))
        self.assertTrue(any("period_justification is present"
                            in p for p in problems), problems)

    def test_missing_source_citation_refuses(self):
        problems = E._image_enforcement_problems(
            "a1", _asset(source_page_url=""))
        self.assertTrue(any("source_page_url" in p
                            for p in problems), problems)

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
