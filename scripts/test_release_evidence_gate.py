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
        # Genuine sealed-E21 shape: packet shotlist names
        # episode E21, report claims 21, legacy final
        # PASS with no rendered_evidence field.
        self.shotlist_doc = {"episode": "E21", "shots": [
            {"shot_id": "E21_01",
             "template": "KineticStatement", "props": {}}]}
        self.shotlist_bytes = json.dumps(
            self.shotlist_doc).encode()
        (build / "text-overlap-report.json").write_text(
            json.dumps({"verdict": "PASS", "stage": "final",
                        "episode": 21,
                        "film_sha256": film_sha,
                        "inputs": {"shotlist_sha256":
                                   hashlib.sha256(
                                       self.shotlist_bytes
                                   ).hexdigest()}}))
        (build / "cold-review-triage.json").write_text(
            json.dumps({"film_sha256": film_sha,
                        "sample_sha256": sample_sha,
                        "reviewed_duration_s": 604.587}))

        (self.packet / "shotlist.json").write_bytes(
            self.shotlist_bytes)
        (build / "manifest.json").write_text("{}")
        pack_dir = build / "stills-pack"
        pack_dir.mkdir()
        (pack_dir / "pack.json").write_text(json.dumps({
            "inputs": {
                "shotlist_sha256": hashlib.sha256(
                    self.shotlist_bytes).hexdigest(),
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

    def test_absent_samples_blocks(self):
        self.samples.unlink()
        self.assertTrue(any("samples binary absent" in x
                            for x in self.problems()))

    def test_sample_bound_cold_review_blocks(self):
        p = self.packet / "build/cold-review-triage.json"
        d = json.loads(p.read_text())
        d["reviewed_duration_s"] = 64.876
        p.write_text(json.dumps(d))
        self.assertTrue(any("sample-bound" in x
                            for x in self.problems()))

    def test_stale_stills_pack_blocks(self):
        (self.packet / "shotlist.json").write_text(
            '{"changed": true}')
        self.assertTrue(any("stills pack" in x
                            for x in self.problems()))

    def test_text_overlap_preflight_stage_blocks(self):
        # CR PR #8: a preflight declaration report bound
        # to the film hash is not final evidence.
        self.mutate("build/text-overlap-report.json",
                    stage="preflight")
        self.assert_blocks("text-overlap report stage")
        self.mutate("build/text-overlap-report.json",
                    stage=None)
        self.assert_blocks("text-overlap report stage")

    def test_text_overlap_shotlist_mismatch_blocks(self):
        self.mutate("build/text-overlap-report.json",
                    inputs={"shotlist_sha256": "0" * 64})
        self.assert_blocks("text-overlap inputs.shotlist_sha256")
        self.mutate("build/text-overlap-report.json",
                    inputs={})
        self.assert_blocks("text-overlap inputs.shotlist_sha256")

    def make_ep22_packet(self, overlap_changes):
        """Rebind the packet to episode 22 (diagram shot
        E22_01) keeping every other leg clean, so only
        the text-overlap rendered-evidence leg decides."""
        doc = {"episode": "E22", "shots": [
            {"shot_id": "E22_01",
             "template": "KineticStatement",
             "props": {"diagram": {
                 "layout": "chain", "title": "THE DEAL",
                 "nodes": [{"text": "TREASURY"}]}}}]}
        raw = json.dumps(doc).encode()
        (self.packet / "shotlist.json").write_bytes(raw)
        sha = hashlib.sha256(raw).hexdigest()
        pack = self.packet / "build/stills-pack/pack.json"
        d = json.loads(pack.read_text())
        d["inputs"]["shotlist_sha256"] = sha
        pack.write_text(json.dumps(d))
        manifest_sha = hashlib.sha256(b"{}").hexdigest()
        self.mutate(
            "build/text-overlap-report.json",
            inputs={"shotlist_sha256": sha,
                    "manifest_sha256": manifest_sha},
            **overlap_changes)

    def valid_evidence(self, covered=("E22_01",)):
        return {"required": True, "valid": True,
                "problems": [],
                "film_sha256": self.film_sha,
                "covered_diagram_shots": list(covered),
                "triage_status": "triaged"}

    def test_ep22_legacy_final_pass_blocks(self):
        # CR PR #8 architecture major: producer claimed
        # the ep21 exception (episode=21) for an ep22
        # packet — gate must refuse at release decision.
        self.make_ep22_packet({"episode": 21})
        self.assert_blocks("text-overlap episode claim")
        self.assert_blocks("requires rendered evidence")
        # Even with a matching ep22 claim, a legacy
        # final PASS with no rendered evidence blocks.
        self.mutate("build/text-overlap-report.json",
                    episode=22)
        self.assert_blocks("requires rendered evidence")
        # Grandfathered-summary shape also blocks.
        self.mutate(
            "build/text-overlap-report.json",
            rendered_evidence={
                "required": False, "valid": None,
                "problems": [],
                "film_sha256": self.film_sha,
                "covered_diagram_shots": [],
                "triage_status": None,
                "grandfathered_episode": 21})
        self.assert_blocks("requires rendered evidence")

    def test_ep22_valid_rendered_evidence_passes(self):
        self.make_ep22_packet({
            "episode": 22,
            "rendered_evidence": self.valid_evidence()})
        self.assertEqual(self.problems(), [])

    def test_ep22_evidence_missing_diagram_coverage_blocks(self):
        self.make_ep22_packet({
            "episode": 22,
            "rendered_evidence": self.valid_evidence(
                covered=())})
        self.assert_blocks("requires rendered evidence")

    def test_ep22_evidence_other_manifest_blocks(self):
        self.make_ep22_packet({
            "episode": 22,
            "rendered_evidence": self.valid_evidence()})
        d = json.loads((self.packet
                        / "build/text-overlap-report.json"
                        ).read_text())
        d["inputs"]["manifest_sha256"] = "0" * 64
        (self.packet / "build/text-overlap-report.json"
         ).write_text(json.dumps(d))
        self.assert_blocks("inputs.manifest_sha256")

    def test_unknown_episode_legacy_pass_blocks(self):
        # No packet record names an episode: unknown is
        # not grandfathered (old clean-fixture shape).
        raw = b"{}"
        (self.packet / "shotlist.json").write_bytes(raw)
        sha = hashlib.sha256(raw).hexdigest()
        pack = self.packet / "build/stills-pack/pack.json"
        d = json.loads(pack.read_text())
        d["inputs"]["shotlist_sha256"] = sha
        pack.write_text(json.dumps(d))
        self.mutate(
            "build/text-overlap-report.json",
            inputs={"shotlist_sha256": sha,
                    "manifest_sha256": hashlib.sha256(
                        b"{}").hexdigest()})
        self.assert_blocks("requires rendered evidence")

    def test_ep21_unbound_legacy_claim_blocks(self):
        # Genuine ep21 packet (setUp) passes clean; drop
        # the episode claim and the legacy exception is
        # unbound to the sealed artifact.
        self.assertEqual(self.problems(), [])
        self.mutate("build/text-overlap-report.json",
                    episode=None)
        self.assert_blocks("legacy exception unbound")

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

    def test_thumbnail_swap_blocks(self):
        (self.packet / "publication/T1.jpg").write_bytes(
            b"swapped thumbnail")
        self.assert_blocks("thumbnail_sha256")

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

    def test_readback_thumbnail_identity_fail_blocks(self):
        self.mutate("publication/studio-readback.json",
                    thumbnail_identity={"verdict": "fail"})
        self.assert_blocks("thumbnail_identity")

    def test_text_triage_film_swap_blocks(self):
        self.mutate("text-triage.json",
                    film_sha256="0" * 64)
        self.assert_blocks("text-triage film_sha256")

    def test_text_triage_untriaged_entry_blocks(self):
        for entry in (
                {"shot_id": "E21_02", "word": "X"},
                {"shot_id": "E21_02", "word": "X",
                 "classification": "undeclared-overlay",
                 "reason": "overlay"},
                {"shot_id": "E21_02", "word": "X",
                 "classification": "period-signage",
                 "reason": "  "}):
            with self.subTest(entry=entry):
                self.mutate("text-triage.json",
                            entries=[entry])
                self.assert_blocks("untriaged")

    def test_stills_pack_null_film_blocks(self):
        p = self.packet / "build/stills-pack/pack.json"
        d = json.loads(p.read_text())
        d["inputs"]["film_sha256"] = None
        p.write_text(json.dumps(d))
        self.assert_blocks("stills pack inputs.film_sha256")

    def test_preflight_catalogue_swap_blocks(self):
        self.mutate("build/preflight-record.json",
                    endcard={"catalogue_sha256": "0" * 64})
        self.assert_blocks("endcard.catalogue_sha256")

    def test_catalogue_projection_agrees_with_d6(self):
        # CR8 architecture: a projection-bearing record
        # stays current through a current_film/updated
        # edit (whole-file sha stale) exactly as at D6;
        # a projection mismatch still blocks.
        import endcard_catalogue
        catalogue = ROOT / "docs/series-catalogue.json"
        proj = endcard_catalogue.endcard_catalogue_sha256(
            catalogue.read_bytes())
        self.mutate("build/preflight-record.json",
                    endcard={
                        "catalogue_sha256": "0" * 64,
                        "catalogue_endcard_sha256": proj})
        self.assertEqual(self.problems(), [])
        self.mutate("build/preflight-record.json",
                    endcard={
                        "catalogue_sha256": "0" * 64,
                        "catalogue_endcard_sha256": "0" * 64})
        self.assert_blocks("catalogue_endcard_sha256")

    def test_catalogue_projection_bad_json_returns_none(self):
        # Opus PR8: malformed catalogue must not crash the
        # digest; None mismatches every recorded hash and
        # blocks at every caller.
        import endcard_catalogue
        for bad in (b"{not json", b"", b"[1,2]", b'"x"',
                    b"null", None):
            self.assertIsNone(
                endcard_catalogue.endcard_catalogue_sha256(bad),
                repr(bad))

    def test_preflight_denylist_other_film_blocks(self):
        self.mutate(
            "build/preflight-record.json",
            audio_denylist={"scanned": [{
                "file": "final.mp4",
                "sha256": "0" * 64}]})
        self.assert_blocks("audio_denylist scanned")

    def test_absent_swap_evidence_blocks(self):
        for rel, needle in (
                ("publication/upload-record.json",
                 "upload-record"),
                ("publication/studio-readback.json",
                 "studio-readback"),
                ("publication/T1.jpg", "T1.jpg"),
                ("build/captions.srt", "captions.srt"),
                ("text-triage.json", "text-triage"),
                ("build/preflight-record.json",
                 "preflight-record")):
            with self.subTest(rel=rel):
                p = self.packet / rel
                saved = p.read_bytes()
                p.unlink()
                try:
                    self.assert_blocks(needle)
                finally:
                    p.write_bytes(saved)
        self.assertEqual(self.problems(), [])


if __name__ == "__main__":
    unittest.main()
