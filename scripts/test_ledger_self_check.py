#!/usr/bin/env python3
"""Ledger self-check honesty: local-only evidence is NOT_RUN
(never PASS); a deliberate local violation still blocks;
samples manifest/hash receipts verify without the binary."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import ledger_self_check as L


class NotRunClassification(unittest.TestCase):
    def test_seal_key_absent_is_not_run(self):
        self.assertEqual(
            L.classify_not_run(
                'x: no seal HMAC key is available at /k — '
                'an unkeyed verification is never a pass'),
            'seal HMAC key absent')

    def test_samples_binary_absent_is_not_run(self):
        self.assertIsNotNone(L.classify_not_run(
            "stage 'scene_sample' D12 is BLOCKED: the "
            'samples file the record names by SHA-256 is '
            'not present in the packet'))

    def test_deliberate_violation_still_blocks(self):
        # Hash mismatch / tampering / missing field: blocking.
        for msg in (
                'narration.md hash mismatch across stages',
                'manifest_sha256 does not match the manifest '
                'body — receipt tampered',
                "stage 'scene_sample' D12 is BLOCKED: the "
                'completion manifest the record names by '
                'SHA-256 is not present in the packet',
                'video_id does not match catalogue'):
            self.assertIsNone(L.classify_not_run(msg), msg)


class MaskingRegression(unittest.TestCase):
    def test_blocking_cooccurring_with_not_run_blocks(self):
        msg = ("rec full_render: Stage rules: stage "
               "'full_render' violates hard rules: "
               "no seal HMAC key is available at /k; "
               "cold review binding hash mismatch")
        self.assertIsNone(L.classify_not_run(msg))

    def test_pure_not_run_still_classifies(self):
        msg = ("rec full_render: Stage rules: stage "
               "'full_render' violates hard rules: "
               "no seal HMAC key is available at /k")
        self.assertEqual(L.classify_not_run(msg),
                         'seal HMAC key absent')


class StalePublishAtWarning(unittest.TestCase):
    def test_stale_publish_at_is_warning_not_failure(self):
        # Six-gate item 13: a scheduled moment already
        # past while still listed scheduled is catalogue
        # lag — a warning, never a failure.
        self.assertTrue(L.is_stale_publish_at(
            "catalogue scheduled entry 19 publish_at "
            "'2026-12-19T21:00:00Z' is already past "
            "(now 2026-12-20T00:00:00+00:00) while still "
            "scheduled — a stale scheduled entry proves "
            "no closure"))
        # Other publish_at defects still block.
        self.assertFalse(L.is_stale_publish_at(
            "catalogue scheduled entry 19 publish_at "
            "'soon' does not parse as a timestamp"))
        self.assertFalse(L.is_stale_publish_at(
            "catalogue scheduled entry 19 publish_at "
            "'2026-12-19T21:00:00Z' disagrees with "
            "publish_date '2026-12-25'"))
        # Round 3 #1: a malformed publish_at echoing
        # the stale substrings blocks, never warns.
        self.assertFalse(L.is_stale_publish_at(
            "catalogue scheduled entry 19 publish_at "
            "'publish_at is already past while still "
            "scheduled' does not parse as a timestamp"))
        self.assertFalse(L.is_stale_publish_at(
            "catalogue scheduled entry 19 publish_at "
            "'2026-12-21T21:00:00Z' is already past "
            "(now 2026-12-20T00:00:00+00:00) while "
            "still scheduled — a stale scheduled entry "
            "proves no closure"))


class StrictMode(unittest.TestCase):
    def test_not_run_blocks_in_strict_mode(self):
        self.assertEqual(L.exit_code([], [('e', 'r')], True), 1)
        self.assertEqual(L.exit_code([], [('e', 'r')], False), 0)
        self.assertEqual(L.exit_code(['e'], [], True), 1)
        self.assertEqual(L.exit_code([], [], True), 0)


class ManifestReceipt(unittest.TestCase):
    def _packet(self, doc):
        d = tempfile.mkdtemp()
        p = Path(d) / 'build'
        p.mkdir()
        (p / 'samples-manifest.json').write_text(
            json.dumps(doc))
        return Path(d)

    def test_good_receipt_verifies_without_binary(self):
        body = {
            'schema':
                'timeledger.samples-completion-manifest.v1',
            'deliverable': {'sha256': 'a' * 64},
        }
        canon = json.dumps(body, sort_keys=True,
                           separators=(',', ':')).encode()
        body['manifest_sha256'] = hashlib.sha256(
            canon).hexdigest()
        self.assertEqual(
            L.samples_manifest_receipt_errors(
                self._packet(body)), [])

    def test_tampered_receipt_blocks(self):
        body = {
            'schema':
                'timeledger.samples-completion-manifest.v1',
            'deliverable': {'sha256': 'a' * 64},
            'manifest_sha256': 'b' * 64,
        }
        errs = L.samples_manifest_receipt_errors(
            self._packet(body))
        self.assertTrue(any('tampered' in e for e in errs))

    def test_bad_digest_blocks(self):
        errs = L.samples_manifest_receipt_errors(
            self._packet({'deliverable': {'sha256': 'x'}}))
        self.assertTrue(errs)


if __name__ == '__main__':
    unittest.main()
