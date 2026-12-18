"""Planted-violation fixtures: every check red on its bad case, green clean.
Fixtures are built from real past failures (E11 EndCard, E22 C04 leak,
unsourced claims, quote not in narration, shot gaps)."""
import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from workflow.core import check_packet, next_task, status, verdict_for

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
            self.assertIn("checker=UNVERIFIED", status(root))
            rep = check_packet(root / "docs/ledger/task/e22-gold", CAT)
            rd = root / "workflow/reports"; rd.mkdir(parents=True)
            (rd / "e22.json").write_text(json.dumps(rep))
            self.assertIn("checker=PASS", status(root))
            # any edit invalidates the verdict automatically
            (root / "docs/ledger/task/e22-gold/narration.md").write_text("x")
            self.assertEqual(
                verdict_for(root / "docs/ledger/task/e22-gold", rd), "STALE")
            self.assertIn("checker=STALE", status(root))

    def test_next_pull_wip2(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.make_root(d)
            self.assertIn("NEXT finishing: E22", next_task(root))
            rep = check_packet(root / "docs/ledger/task/e22-gold", CAT)
            rd = root / "workflow/reports"; rd.mkdir(parents=True)
            (rd / "e22.json").write_text(json.dumps(rep))
            self.assertIn("NEXT preparing: Fort Knox", next_task(root))

if __name__ == "__main__":
    unittest.main()
