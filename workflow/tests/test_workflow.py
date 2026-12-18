"""Planted-violation fixtures: every check red on its bad case, green clean.
Fixtures are built from real past failures (E11 EndCard, E22 C04 leak,
unsourced claims, quote not in narration, shot gaps)."""
import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from workflow.core import (check_packet, next_task, report_freshness,
                           status, verdict_for)

CAT = {"published": [{"n": 3, "topic": "Panic of 1907", "video_id": "x"}],
       "scheduled": [],
       "in_production": {"n": 22, "topic": "Gold Revaluation",
                         "card_title": "GOLD REVALUATION"},
       "queue": [{"topic": "Fort Knox Gold Audit", "card_title": "FORT KNOX"}]}
WORDS = " ".join(["the ledger records the money and the fight over it"] * 120)

def make_packet(root, mutate=None):
    p = Path(root) / "e22-test"; p.mkdir(parents=True)
    (p / "narration.md").write_text(
        WORDS + " suspend temporarily the convertibility of the dollar")
    (p / "claim-ledger.csv").write_text(
        "claim_id,claim,source,status\n"
        "C01,Gold booked at 42 dollars,Treasury Fiscal Data 2026,verified\n")
    shots = [
        {"shot_id": "S1", "start": 0.0, "end": 5.0, "duration_s": 5.0,
         "template": "QuoteCard",
         "props": {"quote": {"text": "suspend temporarily the "
                                     "convertibility of the dollar"}}},
        {"shot_id": "S2", "start": 5.0, "end": 10.0, "duration_s": 5.0,
         "template": "EndCard",
         "props": {"card": {"kicker": "NEXT", "title": "FORT KNOX"}}}]
    (p / "packaging.md").write_text(
        'Query: gold revaluation\nTitle: "Gold Revaluation"\n'
        'Thumbnail: YouTube Thumbnail gold bars\nHook: Booked at 42?\n')
    (p / "pool.json").write_text(json.dumps({"assets": []}))
    if mutate:
        mutate(p, shots)
    (p / "shotlist.json").write_text(json.dumps({"shots": shots}))
    return p

def check(p, cid):
    rep = check_packet(p, CAT)
    return next(c for c in rep["checks"] if c["id"] == cid)["pass"], rep

class Planted(unittest.TestCase):
    def run_case(self, cid, mutate):
        with tempfile.TemporaryDirectory() as d:
            clean = make_packet(Path(d) / "clean")
            self.assertTrue(check(clean, cid)[0], f"{cid} clean must pass")
            bad = make_packet(Path(d) / "bad", mutate)
            self.assertFalse(check(bad, cid)[0], f"{cid} planted must fail")

    def test_claims_sourced(self):
        self.run_case("claims_sourced", lambda p, s:
            (p / "claim-ledger.csv").write_text(
                "claim_id,claim,source,status\nC01,Gold is 42,,verified\n"))

    def test_internal_id_leak(self):  # E22 "(C04)" on screen
        def m(p, s): s[0]["props"]["credit"] = "official price history (C04)"
        self.run_case("no_internal_id_leak", m)

    def test_endcard_published(self):  # E11 named published E3
        def m(p, s): s[1]["props"]["card"]["title"] = "Panic of 1907"
        self.run_case("endcard_queue_head", m)

    def test_quote_not_verbatim(self):
        def m(p, s):
            s[0]["props"]["quote"]["text"] = "words never spoken in this film"
        self.run_case("quotes_verbatim", m)

    def test_narration_runtime(self):
        self.run_case("narration_runtime", lambda p, s:
            (p / "narration.md").write_text("too short"))

    def test_shotlist_gap(self):
        def m(p, s): s[1]["start"] = 7.0
        self.run_case("shotlist_contiguous", m)

class StatusNext(unittest.TestCase):
    def make_root(self, d):
        root = Path(d)
        (root / "docs/ledger/task").mkdir(parents=True)
        (root / "docs/series-catalogue.json").write_text(json.dumps(CAT))
        make_packet(root / "docs/ledger/task")
        # packet dir must match e22-* glob
        (root / "docs/ledger/task/e22-test").rename(
            root / "docs/ledger/task/e22-gold")
        return root

    def test_status_hash_derived_and_stale(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.make_root(d)
            self.assertIn("checker=PASS(recomputed) report=UNVERIFIED",
                          status(root))
            rep = check_packet(root / "docs/ledger/task/e22-gold", CAT)
            rd = root / "workflow/reports"; rd.mkdir(parents=True)
            (rd / "e22.json").write_text(json.dumps(rep))
            self.assertIn("checker=PASS(recomputed) report=FRESH",
                          status(root))
            # Reports are cache only: a forged PASS report over a
            # broken packet cannot make status PASS — status
            # recomputes the checks on the files on disk.
            (root / "docs/ledger/task/e22-gold/narration.md").write_text("x")
            forged = dict(rep)
            from workflow.core import packet_hashes
            forged["input_hashes"] = packet_hashes(
                root / "docs/ledger/task/e22-gold")
            forged["pass"] = True
            (rd / "e22.json").write_text(json.dumps(forged))
            self.assertEqual(
                verdict_for(root / "docs/ledger/task/e22-gold", rd, CAT),
                "FAIL")
            self.assertIn("checker=FAIL(recomputed)", status(root))
            # Without a catalogue, report freshness is still honest.
            (root / "docs/ledger/task/e22-gold/narration.md").write_text("y")
            self.assertEqual(
                report_freshness(root / "docs/ledger/task/e22-gold", rd),
                "STALE")

    def test_next_pull_wip2(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.make_root(d)
            # Clean packet recomputes PASS: only Preparing pulled.
            out = next_task(root)
            self.assertIn("NEXT preparing: Fort Knox", out)
            self.assertNotIn("finishing", out)
            # Broken Finishing pulls BOTH slots (WIP=2): Preparing
            # is already pulled in parallel, never idle waiting.
            (root / "docs/ledger/task/e22-gold/narration.md").write_text("x")
            out = next_task(root)
            self.assertIn("NEXT finishing: E22", out)
            self.assertIn("NEXT preparing (parallel, WIP=2): Fort Knox",
                          out)

class Hardened(unittest.TestCase):
    def run_case(self, cid, mutate):
        with tempfile.TemporaryDirectory() as d:
            clean = make_packet(Path(d) / "clean")
            self.assertTrue(check(clean, cid)[0], f"{cid} clean must pass")
            bad = make_packet(Path(d) / "bad", mutate)
            self.assertFalse(check(bad, cid)[0], f"{cid} planted must fail")

    def test_required_artifacts(self):
        self.run_case("required_artifacts",
                      lambda p, s: (p / "pool.json").unlink())

    def test_claims_placeholder_source_and_status(self):
        self.run_case("claims_sourced", lambda p, s:
            (p / "claim-ledger.csv").write_text(
                "claim_id,claim,source,status\n"
                "C01,Gold is 42,xxxxxxxxxxxx,verified\n"))
        self.run_case("claims_sourced", lambda p, s:
            (p / "claim-ledger.csv").write_text(
                "claim_id,claim,source,status\n"
                "C01,Gold is 42,Treasury Fiscal Data 2026,unresolved\n"))

    def test_endcard_in_production_refused(self):
        def m(p, s): s[1]["props"]["card"]["title"] = "GOLD REVALUATION"
        self.run_case("endcard_queue_head", m)

    def test_contiguity_end_mismatch(self):
        def m(p, s): s[0]["end"] = 9.0
        self.run_case("shotlist_contiguous", m)

    def test_malformed_never_crashes(self):
        with tempfile.TemporaryDirectory() as d:
            p = make_packet(Path(d))
            for raw in ('{"shots": "nope"}', '{"shots": [1, null]}',
                        'not json', '{"shots": [{"start": "x"}]}'):
                (p / "shotlist.json").write_text(raw)
                rep = check_packet(p, CAT)
                self.assertFalse(rep["pass"], raw)
            (p / "claim-ledger.csv").write_bytes(b"\x00\xff,,,\n")
            self.assertFalse(check_packet(p, None)["pass"])
            self.assertFalse(check_packet(Path(d) / "absent", "junk")["pass"])

    def test_newest_report_wins(self):
        import os, time
        with tempfile.TemporaryDirectory() as d:
            p = make_packet(Path(d))
            rd = Path(d) / "reports"; rd.mkdir()
            rep = check_packet(p, CAT)
            (rd / "a-old.json").write_text(json.dumps(rep))
            old = time.time() - 100
            os.utime(rd / "a-old.json", (old, old))
            stale = dict(rep, input_hashes={})
            (rd / "z-new.json").write_text(json.dumps(stale))
            # Newest (stale) beats older fresh report.
            self.assertEqual(report_freshness(p, rd), "STALE")
            self.assertEqual(verdict_for(p, rd), "STALE")

if __name__ == "__main__":
    unittest.main()
