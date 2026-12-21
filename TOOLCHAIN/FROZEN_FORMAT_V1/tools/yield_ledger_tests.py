#!/usr/bin/env python3
"""WS2 standing tests (lean-contract migration, 2026-12-10):
the yield-ledger run records and the ledger builder.

Proven here:
  * a FAILING preflight appends a run record (red-team
    finding Y1: before WS2 it wrote none) — the failing
    layer carries the FAIL, the layers never reached are
    named not_run, and the seal record is still NOT written;
  * an INCOMPLETE preflight records INCOMPLETE the same way;
  * the recorder's verdict normalisation (NO_AUDIO ->
    NOT_APPLICABLE, FINDINGS -> FAIL with the raw spelling
    preserved) and its append-only shape;
  * the builder counts exposures and critical-path minutes
    from production runs only, renders missing timing as
    "unknown" (never 0), and counts a catch ONLY when a
    human confirmed it.

Run: python3 -B TOOLCHAIN/FROZEN_FORMAT_V1/tools/yield_ledger_tests.py
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_yield_ledger as byl  # noqa: E402
import still_preflight as sp  # noqa: E402

PREFLIGHT = HERE / "still_preflight.py"


def _args(tmp, **over):
    base = {"shotlist": str(tmp / "shotlist.json"),
            "pool": str(tmp / "pool.json"),
            "cues": str(tmp / "cues.json"),
            "narration": None, "asr_words": None}
    base.update(over)
    return SimpleNamespace(**base)


def _recorder(tmp, **over):
    return sp.RunRecorder(tmp / "preflight-runs.jsonl",
                          "production", _args(tmp, **over))


def _read_log(path):
    return [json.loads(line)
            for line in Path(path).read_text().splitlines()
            if line.strip()]


class RecorderTests(unittest.TestCase):
    def test_failure_inside_a_layer_records_that_layer(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            rec = _recorder(tmp)
            rec.begin("input_gate")
            rec.verdict("input_gate", "PASS")
            rec.begin("word_sync")
            rec.finish(1)
            (row,) = _read_log(tmp / "preflight-runs.jsonl")
            self.assertEqual(row["exit_status"], "FAIL")
            self.assertEqual(row["failed_layer"], "word_sync")
            self.assertEqual(
                row["checks"]["word_sync"]["verdict"], "FAIL")
            self.assertEqual(
                row["checks"]["word_sync"]["catch"],
                "unconfirmed")
            self.assertIn("assembly", row["not_run"])
            self.assertNotIn("word_sync", row["not_run"])
            self.assertEqual(row["source"], "production")

    def test_incomplete_exit_records_incomplete(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            rec = _recorder(tmp)
            rec.begin("input_gate")
            rec.finish(sp.cr.EXIT_INCOMPLETE)
            (row,) = _read_log(tmp / "preflight-runs.jsonl")
            self.assertEqual(row["exit_status"], "INCOMPLETE")
            self.assertEqual(
                row["checks"]["input_gate"]["verdict"],
                "INCOMPLETE")

    def test_append_only_and_absorb_normalisation(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            for _ in range(2):
                rec = _recorder(tmp)
                rec.begin("validator")
                rec.verdict("validator", "PASS")
                rec.absorb({"audio_denylist": "NO_AUDIO",
                            "spec_parity": "FINDINGS",
                            "endcard": "PASS"})
                rec.finish(0)
            rows = _read_log(tmp / "preflight-runs.jsonl")
            self.assertEqual(len(rows), 2)
            row = rows[0]
            self.assertEqual(row["exit_status"], "PASS")
            self.assertEqual(
                row["checks"]["audio_denylist"]["verdict"],
                "NOT_APPLICABLE")
            self.assertEqual(
                row["checks"]["spec_parity"]["verdict"],
                "FAIL")
            self.assertEqual(
                row["checks"]["spec_parity"]["raw_verdict"],
                "FINDINGS")
            self.assertIsNone(
                row["checks"]["endcard"]["seconds"])

    def test_finish_never_raises_on_a_bad_path(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            blocker = tmp / "blocker"
            blocker.write_text("not a directory")
            rec = sp.RunRecorder(blocker / "runs.jsonl",
                                 "production", _args(tmp))
            rec.begin("input_gate")
            rec.finish(1)  # must not raise


class FailingPreflightSubprocessTests(unittest.TestCase):
    """The Y1 regression, end to end: the real tool, failing,
    leaves exactly one run record and no seal record."""

    def _fixture(self, tmp):
        (tmp / "shotlist.json").write_text(json.dumps({
            "episode": "E99",
            "shots": [{"shot_id": "E99_01", "start": 0,
                       "end": 1}]}))
        (tmp / "pool.json").write_text("{}")
        (tmp / "cues.json").write_text("{}")
        (tmp / "assets").mkdir()
        (tmp / "stills").mkdir()

    def _run(self, tmp, *extra):
        cmd = [sys.executable, "-B", str(PREFLIGHT),
               "--shotlist", str(tmp / "shotlist.json"),
               "--pool", str(tmp / "pool.json"),
               "--cues", str(tmp / "cues.json"),
               "--assets-dir", str(tmp / "assets"),
               "--stills-dir", str(tmp / "stills"),
               "--out", str(tmp / "preflight-record.json"),
               "--source", "replay", *extra]
        return subprocess.run(cmd, capture_output=True,
                              text=True, timeout=120)

    def test_missing_narration_incomplete_writes_run_record(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            self._fixture(tmp)
            r = self._run(tmp)
            self.assertEqual(r.returncode,
                             sp.cr.EXIT_INCOMPLETE, r.stdout)
            self.assertFalse(
                (tmp / "preflight-record.json").exists())
            (row,) = _read_log(tmp / "preflight-runs.jsonl")
            self.assertEqual(row["exit_status"], "INCOMPLETE")
            self.assertEqual(row["episode"], 99)
            self.assertEqual(
                row["checks"]["input_gate"]["verdict"],
                "INCOMPLETE")
            self.assertIn("word_sync", row["not_run"])
            self.assertTrue(row["inputs"]["shotlist_sha256"])
            self.assertTrue(row["tool_sha256"])

    def test_unreadable_alignment_fails_and_records(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            self._fixture(tmp)
            (tmp / "narration.txt").write_text("locked text")
            (tmp / "alignment.json").write_text("not json")
            (tmp / "asr.json").write_text("{}")
            r = self._run(
                tmp, "--narration", str(tmp / "narration.txt"),
                "--alignment", str(tmp / "alignment.json"),
                "--asr-words", str(tmp / "asr.json"))
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertFalse(
                (tmp / "preflight-record.json").exists())
            (row,) = _read_log(tmp / "preflight-runs.jsonl")
            self.assertEqual(row["exit_status"], "FAIL")
            self.assertEqual(row["failed_layer"], "asr_binding")
            self.assertEqual(
                row["checks"]["asr_binding"]["verdict"],
                "FAIL")
            self.assertEqual(
                row["checks"]["input_gate"]["verdict"], "PASS")


    def test_face_stage_incomplete_records_mid_pipeline(self):
        # A run that dies mid-pipeline (here: the face stage)
        # still records every layer that ran before it. The
        # backing asset is deliberately ABSENT from the assets
        # dir: run_face_stage refuses before the detector is
        # consulted, in every environment. (The previous
        # fixture wrote a real blank PNG and assumed the
        # detector could not run; where cv2 + the YuNet model
        # ARE present the face stage enumerated it fine, the
        # run proceeded to the validator, and the span-less
        # cues fixture failed there with KeyError 'spans' —
        # green in pinned CI, red on a deps-complete machine,
        # 2026-12-10. Environment-dependent fixtures are the
        # defect; the recording behaviour is what is proven.)
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            self._fixture(tmp)
            shotlist = {"episode": "E99", "shots": [{
                "shot_id": "E99_01", "start": 0, "end": 1,
                "asset": {"file": "a.png"}}]}
            (tmp / "shotlist.json").write_text(
                json.dumps(shotlist))
            # NOTE: assets/a.png is NOT created — see above.
            (tmp / "narration.txt").write_text("locked text")
            (tmp / "alignment.json").write_text("{}")
            r = self._run(
                tmp, "--narration", str(tmp / "narration.txt"),
                "--alignment", str(tmp / "alignment.json"))
            self.assertEqual(r.returncode,
                             sp.cr.EXIT_INCOMPLETE, r.stdout)
            self.assertIn("face stage", r.stdout)
            self.assertIn("not in the assets dir", r.stdout)
            (row,) = _read_log(tmp / "preflight-runs.jsonl")
            self.assertEqual(row["exit_status"], "INCOMPLETE")
            self.assertEqual(row["failed_layer"], "face_stage")
            self.assertEqual(
                row["checks"]["face_stage"]["verdict"],
                "INCOMPLETE")
            self.assertEqual(
                row["checks"]["input_gate"]["verdict"], "PASS")
            self.assertIn("asr_binding", row["not_run"])
            self.assertIn("validator", row["not_run"])


def _record(run_id, episode, source, checks):
    return {"kind": "preflight_run", "run_id": run_id,
            "episode": episode, "source": source,
            "started": "2026-12-10T00:00:00+00:00",
            "checks": checks}


def _entry(verdict, seconds=None):
    return {"verdict": verdict, "seconds": seconds,
            "catch": "unconfirmed"}


class BuilderTests(unittest.TestCase):
    def test_exposures_minutes_and_unconfirmed_fail(self):
        records = [
            _record("r1", 15, "production",
                    {"word_sync": _entry("PASS", 60.0)}),
            _record("r2", 15, "production",
                    {"word_sync": _entry("FAIL", 120.0)}),
            _record("r3", 15, "production",
                    {"word_sync": _entry("INCOMPLETE", 5.0)}),
        ]
        prod, replay = byl.aggregate(records, {})
        row = prod[15]["word_sync"]
        self.assertEqual(row["exposures"], 2)
        self.assertEqual(row["minutes"], 3.0)
        self.assertEqual(row["confirmed_catches"], 0)
        self.assertEqual(row["unconfirmed_fails"], 1)
        self.assertEqual(replay, {})

    def test_catch_counts_only_when_human_confirmed(self):
        records = [_record("r2", 15, "production",
                           {"word_sync": _entry("FAIL", 30.0)})]
        prod, _ = byl.aggregate(
            records, {("r2", "word_sync"): True})
        self.assertEqual(
            prod[15]["word_sync"]["confirmed_catches"], 1)
        self.assertEqual(
            prod[15]["word_sync"]["unconfirmed_fails"], 0)
        prod, _ = byl.aggregate(
            records, {("r2", "word_sync"): False})
        self.assertEqual(
            prod[15]["word_sync"]["confirmed_catches"], 0)
        # A human judgement of "not a catch" is confirmed
        # evidence, not silence: it is not unconfirmed.
        self.assertEqual(
            prod[15]["word_sync"]["unconfirmed_fails"], 0)
        self.assertEqual(
            prod[15]["word_sync"]["confirmed_not_catches"],
            1)

    def test_missing_timing_renders_unknown_never_zero(self):
        records = [
            _record("r1", 15, "production",
                    {"validator": _entry("PASS", 60.0)}),
            _record("r2", 15, "production",
                    {"validator": _entry("PASS", None)}),
        ]
        prod, _ = byl.aggregate(records, {})
        self.assertIsNone(prod[15]["validator"]["minutes"])
        text = byl.render(prod, {}, 2, 0)
        self.assertIn("| validator | 2 | 2 | 0 | 0 | 0 | 2 "
                      "| unknown |", text)
        self.assertNotIn("| 0.00 |", text)

    def test_replay_never_counts_as_production(self):
        records = [_record("r9", 15, "replay",
                           {"validator": _entry("FAIL", 10.0)})]
        prod, replay = byl.aggregate(records, {})
        self.assertEqual(prod, {})
        self.assertEqual(
            replay[15]["validator"]["verdicts"]["FAIL"], 1)
        text = byl.render(prod, replay, 1, 0)
        self.assertIn("replay (not counted above)", text)

    def test_no_records_is_unknown_not_zero(self):
        text = byl.render({}, {}, 0, 0)
        self.assertIn("every cell is unknown, not zero", text)

    def test_load_records_from_directory_skips_bad_lines(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            sub = tmp / "packet" / "preflight-work"
            sub.mkdir(parents=True)
            (sub / "preflight-runs.jsonl").write_text(
                json.dumps(_record("r1", 15, "production", {}))
                + "\nnot json\n"
                + json.dumps({"kind": "other"}) + "\n")
            records, skipped = byl.load_records([tmp])
            self.assertEqual(len(records), 1)
            self.assertEqual(skipped, 2)


class EligibilityHardeningTests(unittest.TestCase):
    """Red-team landed 1: silence must never read eligible."""

    def _eligibility_line(self, records, conf=None,
                          skipped=0, check="validator"):
        prod, replay = byl.aggregate(records, conf or {})
        text = byl.render(prod, replay, len(records),
                          skipped)
        return [ln for ln in text.splitlines()
                if ln.startswith(f"| {check} |")][-1]

    def _five(self, **kw):
        return [_record(f"r{i}", 10 + i, "production",
                        {"validator": _entry(
                            kw.get("verdict", "PASS"),
                            kw.get("seconds", 60.0))})
                for i in range(5)]

    def test_honest_five_episodes_eligible(self):
        self.assertIn("| eligible |",
                      self._eligibility_line(self._five()))

    def test_unconfirmed_fails_hold(self):
        line = self._eligibility_line(
            self._five(verdict="FAIL"))
        self.assertIn("HOLD (unconfirmed FAIL)", line)

    def test_same_episode_reruns_hold(self):
        records = [_record("r0", 18, "production",
                           {"validator": _entry("FAIL", 60.0)})]
        records += [_record(f"r{i}", 18, "production",
                            {"validator": _entry("PASS", 60.0)})
                    for i in range(1, 5)]
        line = self._eligibility_line(
            records, {("r0", "validator"): False})
        self.assertIn("HOLD (<5 distinct episodes)", line)

    def test_duplicated_run_line_dedupes(self):
        line = self._eligibility_line([self._five()[0]] * 5)
        self.assertIn("HOLD (<5 real exposures)", line)

    def test_conflicting_duplicate_run_refuses(self):
        a = self._five()[0]
        b = _record("r0", 11, "production",
                    {"validator": _entry("FAIL", 60.0)})
        with self.assertRaises(ValueError):
            byl.aggregate([a, b], {})

    def test_unknown_source_refuses(self):
        for src in ("Replay", "replayed", "scratch", None,
                    "REPLAY", "replai"):
            records = [_record(f"r{i}", 10 + i, src,
                               {"validator": _entry(
                                   "PASS", 60.0)})
                       for i in range(5)]
            with self.assertRaises(ValueError, msg=repr(src)):
                byl.aggregate(records, {})

    def test_boolean_and_nonpositive_seconds_unknown(self):
        for secs in (True, 0, -5):
            line = self._eligibility_line(
                self._five(seconds=secs))
            self.assertIn("HOLD (minutes unknown)", line)

    def test_skipped_lines_hold_everything(self):
        line = self._eligibility_line(self._five(),
                                      skipped=1)
        self.assertIn("HOLD (incomplete evidence stream",
                      line)

    def test_duplicate_confirmation_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "c.json"
            p.write_text(json.dumps([
                {"run_id": "r0", "check": "validator",
                 "catch": True},
                {"run_id": "r0", "check": "validator",
                 "catch": False}]))
            with self.assertRaises(ValueError):
                byl.load_confirmations(str(p))

    def test_unknown_confirmation_refuses(self):
        with self.assertRaises(ValueError):
            byl.aggregate(
                self._five(),
                {("r0 ", "validator"): True})

    def test_registry_id_aggregation_minutes_honest(self):
        # check_verdicts records aggregate per registry id;
        # layer seconds belong to the layer's own id only,
        # sub-check minutes stay unknown.
        records = []
        for i in range(5):
            rec = _record(
                f"r{i}", 10 + i, "production",
                {"validator": _entry("PASS", 120.0),
                 "word_sync": _entry("PASS", 60.0)})
            rec["check_verdicts"] = {
                "preflight.validator": "PASS",
                "preflight.word_sync": "PASS",
                "validator.licence_allowlist": "PASS"}
            records.append(rec)
        prod, _ = byl.aggregate(records, {})
        self.assertEqual(
            prod[10]["preflight.word_sync"]["minutes"], 1.0)
        self.assertIsNone(
            prod[10]["validator.licence_allowlist"]
            ["minutes"])
        line = self._eligibility_line(
            records, check="validator.licence_allowlist")
        self.assertIn("EXEMPT (claim/licence)", line)
        line = self._eligibility_line(
            records, check="preflight.word_sync")
        self.assertIn("| eligible |", line)


class PendingAndEpisodeCloseTests(unittest.TestCase):
    """Verifier item 7 (2026-12-10): pending state is honest
    in the ledger, and the episode-close rebuild is wired
    into the final_package record so it cannot be skipped."""

    def test_sunset_makes_retirement_possible(self):
        # Zero-catch checks delete at Episode 20 close even
        # with no exposures/minutes; before that, HOLD.
        prod = {14: {"preflight.window_gates": {
            "verdicts": {"PASS": 0, "FAIL": 0,
                         "INCOMPLETE": 0,
                         "NOT_APPLICABLE": 0},
            "other_verdicts": {}, "runs": 0,
            "exposures": 0, "seconds": 0.0, "timed": 0,
            "judged": 0, "confirmed_catches": 1,
            "unconfirmed_fails": 0,
            "confirmed_not_catches": 0,
            "approved_exceptions": 0,
            "episodes": set(), "minutes": None}}}
        before = byl.render(prod, {}, 0, 0,
                            closed_through=19)
        self.assertNotIn("DELETE-BY-SUNSET", before)
        after = byl.render(prod, {}, 0, 0,
                           closed_through=20)
        self.assertIn("DELETE-BY-SUNSET", after)
        # The check WITH a catch survives the sunset.
        for line in after.splitlines():
            if line.startswith(
                    "| preflight.window_gates |"):
                self.assertNotIn("DELETE-BY-SUNSET", line)
        # Six-gate deletion: sunset exemption deleted —
        # zero-catch rows in any role may read
        # DELETE-BY-SUNSET except claim/licence and
        # sunset_keep rows.
        import lean_contract as _lc
        for line in after.splitlines():
            if not line.startswith("| ") \
                    or "DELETE-BY-SUNSET" not in line:
                continue
            rid = line.split("|")[1].strip()
            entry = _lc.CHECK_REGISTRY.get(rid) or {}
            self.assertNotIn(entry.get("category"),
                             ("claim_binding",
                              "licence_record"), rid)
            self.assertFalse(entry.get("sunset_keep"), rid)
        self.assertIn("KEEP (sunset review", after)
        # Round 3 #2: f7 is final_viewing's sole core
        # member — never sunset-deleted.
        f7 = [line for line in after.splitlines()
              if "stage.f7_final_film_cold_review" in line]
        self.assertTrue(f7)
        self.assertTrue(all(
            "DELETE-BY-SUNSET" not in line
            and "delete `" not in line for line in f7),
            f7)
        self.assertTrue(any(
            "sole core evidence for final_viewing"
            in line for line in f7), f7)

    def test_sunset_list_preserves_core_evidence(self):
        # CodeRabbit 6430690138: the complete deletion
        # list must not remove every core check of a
        # gate (word_sync/render_integrity all zero-yield).
        prod = {14: {"preflight.window_gates": {
            "verdicts": {"PASS": 0, "FAIL": 0,
                         "INCOMPLETE": 0,
                         "NOT_APPLICABLE": 0},
            "other_verdicts": {}, "runs": 0,
            "exposures": 0, "seconds": 0.0, "timed": 0,
            "judged": 0, "confirmed_catches": 1,
            "unconfirmed_fails": 0,
            "confirmed_not_catches": 0,
            "approved_exceptions": 0,
            "episodes": set(), "minutes": None}}}
        after = byl.render(prod, {}, 0, 0,
                           closed_through=20)
        deleted = {line.split("`")[1]
                   for line in after.splitlines()
                   if line.startswith("- [ ] delete `")}
        import lean_contract as _lc
        by_cat = {}
        for rid, row in _lc.CHECK_REGISTRY.items():
            if row.get("role") == "core" \
                    and row.get("category"):
                by_cat.setdefault(
                    row["category"], []).append(rid)
        for cat, rids in by_cat.items():
            self.assertTrue(
                any(r not in deleted for r in rids),
                f"{cat}: every core check deleted {rids}")
        self.assertTrue(deleted,
                        "zero-yield advisory still deletes")

    def test_sunset_planted_row_reddens(self):
        # Deliberate violation: at sunset a planted
        # zero-catch advisory row MUST surface on the
        # action list — if the sunset predicate is
        # weakened, this reddens in CI.
        prod = {14: {"preflight.window_gates": {
            "verdicts": {"PASS": 0, "FAIL": 0,
                         "INCOMPLETE": 0,
                         "NOT_APPLICABLE": 0},
            "other_verdicts": {}, "runs": 0,
            "exposures": 0, "seconds": 0.0, "timed": 0,
            "judged": 0, "confirmed_catches": 1,
            "unconfirmed_fails": 0,
            "confirmed_not_catches": 0,
            "approved_exceptions": 0,
            "episodes": set(), "minutes": None}}}
        after = byl.render(prod, {}, 0, 0,
                           closed_through=20)
        self.assertIn("## Sunset action list", after)
        self.assertIn("- [ ] delete `", after)

    def test_pending_episode_claims_no_evidence(self):
        text = byl.render({}, {}, 0, 0, pending=[18])
        self.assertIn("Episode 18: PENDING", text)
        self.assertIn("Run records reconciled: 0", text)

    def _wrapper(self):
        import importlib.util
        root = HERE.parents[2]
        spec = importlib.util.spec_from_file_location(
            "episode_state_wrapper",
            root / "scripts" / "episode_state.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_close_due_only_for_repo_packet_final_package(self):
        w = self._wrapper()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            packet = (root / "docs" / "ledger" / "task"
                      / "e18-x")
            packet.mkdir(parents=True)
            state = packet / "episode-state.json"
            self.assertTrue(w.yield_ledger_due(
                state, "final_package", repo_root=root))
            self.assertFalse(w.yield_ledger_due(
                state, "full_render", repo_root=root))
            self.assertFalse(w.yield_ledger_due(
                root / "elsewhere.json", "final_package",
                repo_root=root))

    def test_rebuild_invokes_builder_and_failure_blocks(self):
        w = self._wrapper()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "docs" / "ledger" / "task").mkdir(
                parents=True)
            (root / "docs" / "ledger"
             / "yield-confirmations.json").write_text("[]")
            packet = root / "docs" / "ledger" / "task" / "e18-x"
            packet.mkdir()
            seen = {}

            def ok_runner(cmd):
                seen["cmd"] = cmd
                return SimpleNamespace(
                    returncode=0, stdout="yield ledger -> x",
                    stderr="")
            out = w.rebuild_yield_ledger(
                packet, repo_root=root, runner=ok_runner)
            self.assertIn("yield ledger", out)
            self.assertIn("build_yield_ledger.py",
                          seen["cmd"][2])
            self.assertIn(str(packet), seen["cmd"])

            def bad_runner(cmd):
                return SimpleNamespace(
                    returncode=1, stdout="", stderr="boom")
            with self.assertRaises(ValueError):
                w.rebuild_yield_ledger(
                    packet, repo_root=root, runner=bad_runner)

    def test_missing_confirmations_blocks_close(self):
        w = self._wrapper()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "docs" / "ledger" / "task").mkdir(
                parents=True)
            with self.assertRaises(ValueError):
                w.rebuild_yield_ledger(
                    root, repo_root=root,
                    runner=lambda cmd: SimpleNamespace(
                        returncode=0, stdout="", stderr=""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
