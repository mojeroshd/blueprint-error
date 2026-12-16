#!/usr/bin/env python3
"""Deliberate bad cases: tampered run record, wrong film,
sample-bound cold review, stale triage pairing all block;
clean packet passes. Throwaway key only."""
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
                "film_sha256": None}}))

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

    def test_stale_triage_pairing_blocks(self):
        p = self.packet / "build/cold-review-triage.json"
        d = json.loads(p.read_text())
        d["film_sha256"] = "0" * 64
        p.write_text(json.dumps(d))
        self.assertTrue(any("no cold-review triage" in x
                            for x in self.problems()))


if __name__ == "__main__":
    unittest.main()
