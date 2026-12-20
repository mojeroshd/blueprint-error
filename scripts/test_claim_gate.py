#!/usr/bin/env python3
"""Claim-gate bad cases must be refused; good cases allowed."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import claim_gate  # noqa: E402
import dispatch_receipt  # noqa: E402

HEAD = "a" * 40


def state(checks=None, reviews=None, head=HEAD):
    if checks is None:
        checks = [{"name": n, "status": "completed",
                   "conclusion": "success"}
                  for n in claim_gate.DEFAULT_CHECKS]
    return {"head_sha": head, "check_runs": checks,
            "reviews": reviews or []}


class EvaluateTests(unittest.TestCase):
    def test_green_while_red_refused(self):
        s = state(checks=[{"name": "gate-suites", "status": "completed",
                           "conclusion": "failure"}] +
                  [{"name": n, "status": "completed",
                    "conclusion": "success"}
                   for n in ("edge-grid", "docpage-motion")])
        r = claim_gate.evaluate(s, "green")
        self.assertFalse(r["allowed"])
        self.assertEqual(r["status"], "PARTIAL")
        self.assertTrue(any("gate-suites failure" in o
                            for o in r["open_items"]))

    def test_pending_and_absent_checks_refused(self):
        s = state(checks=[{"name": "gate-suites", "status": "in_progress",
                           "conclusion": None}])
        r = claim_gate.evaluate(s, "done")
        self.assertFalse(r["allowed"])
        self.assertTrue(any("absent" in o for o in r["open_items"]))

    def test_done_with_open_blockers_refused(self):
        r = claim_gate.evaluate(
            state(), "done",
            defects={"total": 3, "open": ["map scene too fast"]})
        self.assertFalse(r["allowed"])
        self.assertIn("open defect: map scene too fast", r["open_items"])

    def test_stale_head_refused(self):
        r = claim_gate.evaluate(state(), "done", expect_head="b" * 40)
        self.assertFalse(r["allowed"])
        self.assertTrue(any("stale head" in o for o in r["open_items"]))

    def test_changes_requested_green_ci_refused(self):
        s = state(reviews=[{"state": "CHANGES_REQUESTED",
                            "commit_id": HEAD, "user": "coderabbitai"}])
        r = claim_gate.evaluate(s, "done")
        self.assertFalse(r["allowed"])

    def test_changes_requested_superseded_by_approval(self):
        s = state(reviews=[
            {"state": "CHANGES_REQUESTED", "commit_id": HEAD,
             "user": "coderabbitai"},
            {"state": "APPROVED", "commit_id": HEAD,
             "user": "coderabbitai"}])
        r = claim_gate.evaluate(s, "done", require_review=True)
        self.assertTrue(r["allowed"], r)

    def test_good_done_allowed_with_evidence(self):
        r = claim_gate.evaluate(state(), "done", expect_head=HEAD)
        self.assertTrue(r["allowed"])
        self.assertEqual(r["status"], "DONE")
        self.assertTrue(r["evidence"])

    def test_sent_without_receipt_refused(self):
        r = claim_gate.evaluate(None, "sent", receipts=[],
                                sent_to="coderabbit")
        self.assertFalse(r["allowed"])

    def test_partial_and_planned_always_allowed(self):
        self.assertTrue(claim_gate.evaluate(state(), "partial")["allowed"])
        self.assertTrue(claim_gate.evaluate(None, "planned")["allowed"])

    def test_fa_sentence_has_no_hash(self):
        r = claim_gate.evaluate(state(), "done", expect_head="b" * 40)
        fa = claim_gate.render(r, fa=True)
        self.assertIn("نیمه‌کاره", fa)
        self.assertNotIn("bbbb", fa)
        self.assertNotIn("aaaa", fa)


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.file = str(Path(self.dir) / "receipts.jsonl")

    def test_append_requires_remote_id(self):
        with self.assertRaises(ValueError):
            dispatch_receipt.append_receipt(
                self.file, "github_comment", "", "coderabbit", "review")

    def test_chain_and_sent_allowed(self):
        dispatch_receipt.append_receipt(
            self.file, "github_comment", "7883886072", "coderabbit",
            "review request PR #14")
        receipts = dispatch_receipt.read_receipts(self.file)
        self.assertEqual(dispatch_receipt.verify_chain(receipts), [])
        r = claim_gate.evaluate(None, "sent", receipts=receipts,
                                sent_to="coderabbit",
                                sent_what="review request PR #14",
                                remote_ok=True)
        self.assertTrue(r["allowed"], r)

    def test_tampered_receipt_refused(self):
        dispatch_receipt.append_receipt(
            self.file, "github_comment", "1", "coderabbit", "review")
        p = Path(self.file)
        p.write_text(p.read_text().replace('"to": "coderabbit"',
                                           '"to": "opus"'))
        receipts = dispatch_receipt.read_receipts(self.file)
        r = claim_gate.evaluate(None, "sent", receipts=receipts,
                                sent_to="opus", remote_ok=True)
        self.assertFalse(r["allowed"])

    def test_remote_reread_failure_refused(self):
        dispatch_receipt.append_receipt(
            self.file, "github_comment", "999", "coderabbit", "review")
        receipts = dispatch_receipt.read_receipts(self.file)
        r = claim_gate.evaluate(None, "sent", receipts=receipts,
                                sent_to="coderabbit", remote_ok=False)
        self.assertFalse(r["allowed"])


class CliTests(unittest.TestCase):
    def run_cli(self, state_obj, *extra):
        with tempfile.TemporaryDirectory() as d:
            sf = Path(d) / "state.json"
            sf.write_text(json.dumps(state_obj))
            return subprocess.run(
                [sys.executable, "-B", str(ROOT / "scripts/claim_gate.py"),
                 "check", "--state-file", str(sf),
                 "--receipts", str(Path(d) / "none.jsonl"), *extra],
                capture_output=True, text=True)

    def test_cli_refuses_green_while_red(self):
        s = state(checks=[{"name": n, "status": "completed",
                           "conclusion": "failure"}
                          for n in claim_gate.DEFAULT_CHECKS])
        p = self.run_cli(s, "--claim", "green")
        self.assertEqual(p.returncode, 2)
        self.assertIn("REFUSED", p.stderr)
        self.assertIn("PARTIAL", p.stderr)

    def test_cli_allows_done_and_fa(self):
        p = self.run_cli(state(), "--claim", "done", "--fa")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("انجام شد", p.stdout)


if __name__ == "__main__":
    unittest.main()
