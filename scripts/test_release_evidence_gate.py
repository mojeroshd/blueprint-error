#!/usr/bin/env python3
"""Deliberate bad cases: tampered run record, wrong film,
sample-bound cold review, stale triage pairing, and every
swap leg (upload/readback/T1/captions/text-triage/stills/
preflight) all block; clean packet passes. Throwaway key."""
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "TOOLCHAIN/FROZEN_FORMAT_V1"
                       / "tools"))


class Gate(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        key = self.d / "key.txt"
        key.write_text("throwaway-test-key")
        os.environ["TAL_SEAL_HMAC_KEY_FILE"] = str(key)
        import seal_key
        self.seal_key = seal_key
        import release_evidence_gate as g
        self.g = g
        self.packet = self.d / "packet"
        build = self.packet / "build"
        build.mkdir(parents=True)
        self.film = self.d / "final.mp4"
        self.film.write_bytes(b"film bytes")
        self.samples = self.d / "samples.mp4"
        self.samples.write_bytes(b"sample bytes")
        film_sha = hashlib.sha256(b"film bytes").hexdigest()
        sample_sha = hashlib.sha256(
            b"sample bytes").hexdigest()
        self.film_sha, self.sample_sha = film_sha, sample_sha
        run = {"verdict": "PASS"}
        seal_key.sign_record(run)
        (build / "run-record.json").write_text(json.dumps(run))
        (build / "full-render-record.json").write_text(
            json.dumps({"render": {"head_sha": "abc"},
                        "deliverable": {
                            "sha256": film_sha,
                            "duration_s": 604.587}}))
        (build / "scene-sample-record.json").write_text(
            json.dumps({"deliverable": {
                "sha256": sample_sha}}))
        (build / "text-overlap-report.json").write_text(
            json.dumps({"verdict": "PASS",
                        "film_sha256": film_sha}))
        (build / "cold-review-triage.json").write_text(
            json.dumps({"film_sha256": film_sha,
                        "sample_sha256": sample_sha,
                        "reviewed_duration_s": 604.587}))

        (self.packet / "shotlist.json").write_text("{}")
        (build / "manifest.json").write_text("{}")
        pack_dir = build / "stills-pack"
        pack_dir.mkdir()
        (pack_dir / "pack.json").write_text(json.dumps({
            "inputs": {
                "shotlist_sha256": hashlib.sha256(
                    b"{}").hexdigest(),
                "manifest_sha256": hashlib.sha256(
                    b"{}").hexdigest(),
                "film_sha256": film_sha}}))
        pub = self.packet / "publication"
        pub.mkdir()
        (pub / "T1.jpg").write_bytes(b"thumbnail bytes")
        captions = (b"1\n00:00:00,000 --> 00:00:01,000\n"
                    b"One\n\n2\n00:00:01,000 --> "
                    b"00:00:02,000\nTwo\n")
        (build / "captions.srt").write_bytes(captions)
        (pub / "upload-record.json").write_text(json.dumps({
            "video_id": "VID123",
            "video_sha256": film_sha,
            "checked_sha256": film_sha,
            "thumbnail_sha256": hashlib.sha256(
                b"thumbnail bytes").hexdigest(),
            "captions_sha256": hashlib.sha256(
                captions).hexdigest(),
            "captions_cue_count": 2}))
        (pub / "studio-readback.json").write_text(
            json.dumps({
                "video_id": "VID123",
                "duration_seconds": 604.587,
                "thumbnail_identity": {"verdict": "pass"}}))
        (self.packet / "text-triage.json").write_text(
            json.dumps({
                "film_sha256": film_sha,
                "entries": [{
                    "shot_id": "E21_01", "word": "HOTT",
                    "classification": "period-signage",
                    "reason": "period signage texture"}]}))
        catalogue = ROOT / "docs/series-catalogue.json"
        (build / "preflight-record.json").write_text(
            json.dumps({
                "endcard": {"catalogue_sha256":
                            hashlib.sha256(
                                catalogue.read_bytes()
                            ).hexdigest()},
                "audio_denylist": {"scanned": [{
                    "file": "final.mp4",
                    "sha256": film_sha}]}}))

    def mutate(self, rel, **changes):
        p = self.packet / rel
        d = json.loads(p.read_text())
        d.update(changes)
        p.write_text(json.dumps(d))
        return d

    def problems(self):
        return self.g.check(self.packet, self.film,
                            self.samples)

    def warnings(self):
        return self.g.check_with_warnings(
            self.packet, self.film, self.samples)[1]

    def assert_warns(self, needle):
        self.assertEqual(self.problems(), [])
        self.assertTrue(
            any(needle in x for x in self.warnings()),
            self.warnings())

    def test_clean_passes(self):
        self.assertEqual(self.problems(), [])

    def test_tampered_run_record_blocks(self):
        p = self.packet / "build/run-record.json"
        d = json.loads(p.read_text())
        d["verdict"] = "FORGED"
        p.write_text(json.dumps(d))
        self.assertTrue(any("HMAC" in x
                            for x in self.problems()))

    def test_wrong_film_blocks(self):
        self.film.write_bytes(b"other film")
        self.assertTrue(any("film binary" in x
                            for x in self.problems()))

    def test_absent_samples_warns(self):
        # Item 12: samples binary is advisory.
        self.samples.unlink()
        self.assert_warns("samples binary absent")

    def test_sample_bound_cold_review_blocks(self):
        p = self.packet / "build/cold-review-triage.json"
        d = json.loads(p.read_text())
        d["reviewed_duration_s"] = 64.876
        p.write_text(json.dumps(d))
        self.assertTrue(any("sample-bound" in x
                            for x in self.problems()))

    def test_stale_stills_pack_warns(self):
        (self.packet / "shotlist.json").write_text(
            '{"changed": true}')
        self.assert_warns("stills pack")

    def test_stale_triage_pairing_blocks(self):
        p = self.packet / "build/cold-review-triage.json"
        d = json.loads(p.read_text())
        d["film_sha256"] = "0" * 64
        p.write_text(json.dumps(d))
        self.assertTrue(any("no cold-review triage" in x
                            for x in self.problems()))

    # --- swap legs (executed attack caught only 1/6) ---
    def assert_blocks(self, needle):
        self.assertTrue(
            any(needle in x for x in self.problems()),
            self.problems())

    def test_upload_video_swap_blocks(self):
        self.mutate("publication/upload-record.json",
                    video_sha256="0" * 64)
        self.assert_blocks("upload record video_sha256")

    def test_upload_checked_swap_blocks(self):
        self.mutate("publication/upload-record.json",
                    checked_sha256="0" * 64)
        self.assert_blocks("upload record checked_sha256")

    def test_thumbnail_swap_warns(self):
        # Item 12: thumbnail hash is advisory.
        (self.packet / "publication/T1.jpg").write_bytes(
            b"swapped thumbnail")
        self.assert_warns("thumbnail_sha256")

    def test_captions_swap_blocks(self):
        p = self.packet / "build/captions.srt"
        p.write_bytes(p.read_bytes().replace(b"One", b"Uno"))
        self.assert_blocks("captions_sha256")

    def test_captions_cue_count_swap_blocks(self):
        self.mutate("publication/upload-record.json",
                    captions_cue_count=103)
        self.assert_blocks("captions_cue_count")

    def test_readback_video_swap_blocks(self):
        self.mutate("publication/studio-readback.json",
                    video_id="OTHERVID")
        self.assert_blocks("studio read-back video_id")

    def test_readback_short_or_absent_duration_blocks(self):
        for bad in (60, None, "604"):
            with self.subTest(duration=bad):
                self.mutate(
                    "publication/studio-readback.json",
                    duration_seconds=bad)
                self.assert_blocks("duration_seconds")

    def test_readback_thumbnail_identity_fail_warns(self):
        self.mutate("publication/studio-readback.json",
                    thumbnail_identity={"verdict": "fail"})
        self.assert_warns("thumbnail_identity")

    def test_text_triage_film_swap_warns(self):
        self.mutate("text-triage.json",
                    film_sha256="0" * 64)
        self.assert_warns("text-triage film_sha256")

    def test_text_overlap_fail_bound_blocks(self):
        self.mutate("build/text-overlap-report.json",
                    verdict="FAIL")
        self.assert_blocks("text-overlap")
        # Stale (wrong-film) FAIL is advisory only.
        self.mutate("build/text-overlap-report.json",
                    film_sha256="0" * 64)
        self.assert_warns("text-overlap")

    def test_text_triage_untriaged_entry_blocks(self):
        for entry in (
                {"shot_id": "E21_02", "word": "X"},
                {"shot_id": "E21_02", "word": "X",
                 "classification": "period-signage",
                 "reason": "  "}):
            with self.subTest(entry=entry):
                self.mutate("text-triage.json",
                            entries=[entry])
                self.assert_blocks("untriaged")

    def test_text_triage_undeclared_overlay_blocks(self):
        self.mutate("text-triage.json", entries=[
            {"shot_id": "E21_02", "word": "X",
             "classification": "undeclared-overlay",
             "reason": "overlay"}])
        self.assert_blocks("undeclared-overlay")

    def test_stills_pack_null_film_warns(self):
        p = self.packet / "build/stills-pack/pack.json"
        d = json.loads(p.read_text())
        d["inputs"]["film_sha256"] = None
        p.write_text(json.dumps(d))
        self.assert_warns("stills pack inputs.film_sha256")

    def test_preflight_catalogue_swap_warns(self):
        self.mutate("build/preflight-record.json",
                    endcard={"catalogue_sha256": "0" * 64})
        self.assert_warns("endcard.catalogue_sha256")

    def test_preflight_denylist_other_film_warns(self):
        self.mutate(
            "build/preflight-record.json",
            audio_denylist={"scanned": [{
                "file": "final.mp4",
                "sha256": "0" * 64}]})
        self.assert_warns("audio_denylist scanned")

    def test_blocker_accepted_triage_blocks(self):
        # Item 21: viewer-breaking cannot defer.
        self.mutate(
            "build/cold-review-triage.json",
            findings=[{"id": "F1", "severity": "BLOCKER",
                       "disposition": "ACCEPTED",
                       "finding": "clipped text"}])
        self.assert_blocks("ACCEPTED-deferred")

    def test_minor_accepted_triage_warns(self):
        self.mutate(
            "build/cold-review-triage.json",
            findings=[{"id": "F2", "severity": "minor",
                       "disposition": "ACCEPTED",
                       "finding": "cosmetic"}])
        self.assert_warns("ACCEPTED-deferred")

    def test_legacy_accepted_needs_explicit_reverify(self):
        # CodeRabbit 6430690138: film_sha256 binding alone
        # is not re-verification of the fix.
        self.mutate(
            "build/cold-review-triage.json",
            findings=[{"id": "F9", "severity": "BLOCKER",
                       "disposition": "ACCEPTED",
                       "fix_evidence": "fixed in render",
                       "film_sha256": self.film_sha}])
        self.assert_blocks("ACCEPTED-deferred")
        self.mutate(
            "build/cold-review-triage.json",
            findings=[{"id": "F9", "severity": "BLOCKER",
                       "disposition": "ACCEPTED",
                       "fix_evidence": "fixed in render",
                       "reverified_film_sha256":
                           self.film_sha}])
        self.assertEqual(self.problems(), [])

    def test_wrong_film_undeclared_overlay_warns(self):
        # Stale text-triage is advisory; only a current-film
        # undeclared overlay blocks (test above).
        self.mutate("text-triage.json",
                    film_sha256="0" * 64,
                    entries=[{"shot_id": "E21_02",
                              "word": "X",
                              "classification":
                                  "undeclared-overlay",
                              "reason": "overlay"}])
        self.assert_warns("text-triage film_sha256")

    def test_render_ancestry_failure_warns(self):
        # Standalone audit: render ancestry is advisory.
        problems, warnings = \
            self.g.check_with_warnings(
                self.packet, self.film, self.samples,
                audited_commit="0" * 40)
        self.assertEqual(problems, [])
        self.assertTrue(any("ancestor" in x
                            for x in warnings), warnings)

    def test_fixed_triage_unbound_blocks(self):
        self.mutate(
            "build/cold-review-triage.json",
            findings=[{"id": "F3", "severity": "BLOCKER",
                       "disposition": "FIXED",
                       "reverified_film_sha256": "0" * 64}])
        self.assert_blocks("not bound")

    def test_absent_swap_evidence_blocks(self):
        for rel, needle in (
                ("publication/upload-record.json",
                 "upload-record"),
                ("publication/studio-readback.json",
                 "studio-readback"),
                ("build/captions.srt", "captions.srt"),
                ("text-triage.json", "text-triage"),
                ):
            with self.subTest(rel=rel):
                p = self.packet / rel
                saved = p.read_bytes()
                p.unlink()
                try:
                    self.assert_blocks(needle)
                finally:
                    p.write_bytes(saved)
        self.assertEqual(self.problems(), [])
        for rel, needle in (
                ("publication/T1.jpg", "thumbnail_sha256"),
                ("build/preflight-record.json",
                 "preflight-record")):
            with self.subTest(rel=rel):
                p = self.packet / rel
                saved = p.read_bytes(); p.unlink()
                try:
                    self.assert_warns(needle)
                finally:
                    p.write_bytes(saved)


if __name__ == "__main__":
    unittest.main()
