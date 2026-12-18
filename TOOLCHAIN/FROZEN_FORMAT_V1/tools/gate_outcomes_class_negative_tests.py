#!/usr/bin/env python3
"""FROZEN FORMAT v1 — programme item (b) negative tests:
gate_outcomes CLASSES in the adjudication path.

A class entry in the adjudication record
(``gate_outcomes``) discharges every instance of one
failure class in a run record: the apply tool validates
the class once (adjudication.validate_class_entry),
resolves its cover set against the record's standing
FAILs, expands it into ordinary per-instance releases,
and runs each through the ENTIRE existing pipeline
(validate_release, checker-version, fix-13 reproduction,
evidence by hash, register row, checker-defect ticket).
The record gains a ``gate_outcome_classes`` table; the
prose ruling is rendered from the record
(render_gate_ruling.py), never the other way round.

Covered here:
  * the happy path — one class discharges two same-metric
    FAILs; both releases carry the class key + hash; the
    record's class table names both register ids; an
    unrelated FAIL of another class stands untouched;
  * a partial cover leaves the uncovered same-class FAIL
    standing (and says so);
  * a class covering a check that does not stand at FAIL
    in the record refuses;
  * the recorded attack patterns still fail closed at
    class level: a self-declared roster refuses, a 2099
    expiry refuses, an unreleasable gate/metric refuses;
  * the class hash binds the class definition;
  * the rendered ruling carries the class key, the root
    cause, the covered checks and their original details.

The regression-case token for the fixtures is
gate_outcomes_class_regression_case (this file, hashed
at runtime).

Usage: python3 gate_outcomes_class_negative_tests.py
Exit code 0 when every expectation holds.
"""
import datetime
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

import adjudication  # noqa: E402
import render_chunks as rc  # noqa: E402
import seal_key  # noqa: E402

PY = sys.executable


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True,
                          **kw)


def main() -> int:
    fails = []

    def expect(name, cond, detail=""):
        print(f"{'PASS' if cond else 'FAIL'}: {name}"
              + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            fails.append(f"{name}: {detail}")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        key_file = td / "throwaway-key.txt"
        key_file.write_text("gate-outcomes-class-fixture-key\n")
        adj_env = {**os.environ,
                   "TAL_SEAL_HMAC_KEY_FILE": str(key_file),
                   "EPISODE_STATE_TEST_SENTINEL": "1"}
        os.environ["TAL_SEAL_HMAC_KEY_FILE"] = str(key_file)
        os.environ["EPISODE_STATE_TEST_SENTINEL"] = "1"
        checker_sha = rc.sha256_file(TOOLS / "check_render.py")
        film_bytes = b"film-bytes-for-class-adjudication"
        film_sha = hashlib.sha256(film_bytes).hexdigest()
        outcomes_bytes = b"checker-outcomes-bytes"
        outcomes_sha = hashlib.sha256(outcomes_bytes).hexdigest()
        reg_sha = rc.sha256_file(
            TOOLS / "gate_outcomes_class_negative_tests.py")
        reg_artifact = (
            "TOOLCHAIN/FROZEN_FORMAT_V1/tools/"
            "gate_outcomes_class_negative_tests.py"
            "::gate_outcomes_class_regression_case")
        seats = json.loads(
            (TOOLS / "council_roster.json").read_text())["seats"]

        def make_case(name, adj_mutate=None):
            root = td / name
            packet = (root / "docs" / "ledger" / "task"
                      / "e99-test")
            packet.mkdir(parents=True)
            (packet / "full.mp4").write_bytes(film_bytes)
            (packet / "check_render-outcomes.json").write_bytes(
                outcomes_bytes)
            (packet / "episode-state.json").write_text(
                json.dumps({"episode": "e99-test"}))
            doc_el = lambda sid: {  # noqa: E731
                "kind": "doc", "id": f"{sid}:doc",
                "frames": {"from": 0, "to": 60},
                "bbox": {"x": 673.11, "y": 64.8, "w": 573.78,
                         "h": 864},
                "zoom": {"z": 1.5, "cx": 700, "cy": 496.8,
                         "land_s": 1.5}}
            cr_manifest = {
                "env": {"width": 1920, "height": 1080,
                        "fps": 30},
                "shots": [
                    {"shot_id": "T1_01",
                     "elements": [doc_el("T1_01")]},
                    {"shot_id": "T1_02",
                     "elements": [doc_el("T1_02")]}]}
            (packet / "cr-manifest.json").write_text(
                json.dumps(cr_manifest))
            (packet / "cr-shotlist.json").write_text(
                json.dumps({"shots": [
                    {"shot_id": "T1_01", "template": "DocPage",
                     "duration_s": 2.0, "props": {}},
                    {"shot_id": "T1_02", "template": "DocPage",
                     "duration_s": 2.0, "props": {}}]}))
            run_record = {"gate_outcomes": [
                {"gate": "final_gates",
                 "check_id": "final_gates:final",
                 "outcome": "PASS", "file_sha256": film_sha,
                 "spec_sha256": "s" * 64},
                {"gate": "check_render",
                 "check_id": "A:T1_01:doc_zoom_centre",
                 "outcome": "FAIL",
                 "detail": "T1_01: doc zoom centre is not "
                           "the document centre"},
                {"gate": "check_render",
                 "check_id": "A:T1_02:doc_zoom_centre",
                 "outcome": "FAIL",
                 "detail": "T1_02: doc zoom centre is not "
                           "the document centre"},
                {"gate": "check_render",
                 "check_id": "A:T1_02:plate_hug",
                 "outcome": "FAIL",
                 "detail": "T1_02: plate padding outside "
                           "the hug bounds"}],
                "phases": []}
            rr_path = packet / "run-record.json"
            rc._write_run_record(rr_path, run_record)
            reg_path = (root / "docs"
                        / "exceptions-register.json")
            reg_path.write_text(json.dumps(
                {"comment": "fixture", "version": 1,
                 "exceptions": []},
                separators=(",", ":"), sort_keys=True))
            sr_path = root / "docs" / "STAGE_RULES.md"
            sr_path.write_text(
                "## Exceptions register\n\n"
                "| ID | Rule | Path | Reason | Owner | Expires |\n"
                "|----|------|------|--------|-------|---------|\n")
            # Date-bomb repair (2026-12-06): the release's
            # dates derive from the run date — the checker
            # refuses a release whose expiry precedes
            # date.today() and caps expiry at recorded_on
            # + 90 days, so the fixed 2026-12-05 /
            # 2027-03-05 pair this fixture once carried
            # became a fuse with a 2027-03-06 deadline.
            # Recorded today, expiring at the cap, the
            # modelled live release is live on any run
            # date.
            recorded = datetime.date.today()
            live_expiry = (recorded + datetime.timedelta(
                days=90)).isoformat()
            centry = {
                "class_key": "check_render:doc_zoom_centre:"
                             "centre-test-judged-pans",
                "gate": "check_render",
                "metric": "doc_zoom_centre",
                "checker": {"tool": "check_render.py",
                            "sha256": checker_sha},
                "checker_run": {
                    "shotlist": "cr-shotlist.json",
                    "manifest": "cr-manifest.json"},
                "film_sha256": film_sha,
                "evidence": [{
                    "artifact": "check_render-outcomes.json",
                    "sha256": outcomes_sha}],
                "root_cause": "the centre test judged the "
                              "declared camera moves by the "
                              "push-in rule",
                "regression_case": {
                    "artifact": reg_artifact,
                    "sha256": reg_sha},
                "seated_voices": list(seats),
                "sign_off": {"owner": "ACCEPT",
                             "voices": {s: "ACCEPT"
                                        for s in seats}},
                "recorded_on": recorded.isoformat(),
                "expires": live_expiry}
            adj_doc = {"episode": "E99",
                       "gate_outcomes": [centry]}
            if adj_mutate:
                adj_mutate(adj_doc)
            adj_path = root / "adjudication.json"
            adj_path.write_text(json.dumps(adj_doc))
            return root, packet, rr_path, adj_path, reg_path, \
                sr_path

        def run_tool(rr_path, adj_path, packet, reg_path,
                     sr_path):
            return sh([PY, "-B",
                       str(TOOLS / "adjudicate_run_record.py"),
                       "--run-record", str(rr_path),
                       "--adjudication", str(adj_path),
                       "--packet", str(packet),
                       "--episode-record",
                       str(packet / "episode-state.json"),
                       "--register", str(reg_path),
                       "--stage-rules", str(sr_path),
                       "--ticket-dir",
                       str(rr_path.parent.parent.parent
                           / "checker-defects")],
                      env=adj_env)

        # ---- happy path: cover-all discharges both ----
        (root, packet, rr_path, adj_path, reg_path,
         sr_path) = make_case("happy")
        r = run_tool(rr_path, adj_path, packet, reg_path,
                     sr_path)
        doc = json.loads(rr_path.read_text())
        by_id = {(e["gate"], e["check_id"]): e
                 for e in doc["gate_outcomes"]}
        e1 = by_id[("check_render", "A:T1_01:doc_zoom_centre")]
        e2 = by_id[("check_render", "A:T1_02:doc_zoom_centre")]
        other = by_id[("check_render", "A:T1_02:plate_hug")]
        table = doc.get("gate_outcome_classes") or []
        expect("one class discharges both same-metric FAILs; "
               "the other class's FAIL stands untouched",
               r.returncode == 0
               and e1["outcome"] == "released_by_ruling"
               and e2["outcome"] == "released_by_ruling"
               and e1["original_outcome"] == "FAIL"
               and other["outcome"] == "FAIL",
               f"rc={r.returncode} err={r.stderr[-300:]}")
        expect("the record's class table names the class, "
               "both covers and both register ids",
               len(table) == 1
               and table[0]["class_key"]
               == "check_render:doc_zoom_centre:"
                  "centre-test-judged-pans"
               and sorted(table[0]["covers"]) == [
                   "A:T1_01:doc_zoom_centre",
                   "A:T1_02:doc_zoom_centre"]
               and len(table[0]["register_ids"]) == 2,
               json.dumps(table)[:300])
        expect("each instance release carries the class key "
               "and the class hash recomputes from it",
               all(e["release"].get("class_key")
                   == table[0]["class_key"]
                   and e["release"].get("class_sha256")
                   == table[0]["class_sha256"]
                   and adjudication.class_sha256(
                       e["release"]) == table[0]["class_sha256"]
                   for e in (e1, e2)))
        expect("the re-signed record still verifies; two "
               "register rows and two tickets landed",
               seal_key.verify_record(doc)[0]
               and len(json.loads(reg_path.read_text())
                       ["exceptions"]) == 2
               and len(list((root / "docs" / "ledger"
                             / "checker-defects").glob(
                                 "*.json"))) == 2)

        # ---- the prose ruling renders FROM the record ----
        spec = importlib.util.spec_from_file_location(
            "render_gate_ruling",
            TOOLS / "render_gate_ruling.py")
        rgr = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rgr)
        text = rgr.render(doc, "E99 ruling")
        expect("the rendered ruling carries the class key, "
               "root cause, covered checks and the original "
               "FAIL details",
               "check_render:doc_zoom_centre:" in text
               and "centre-test-judged-pans" in text
               and "push-in rule" in text
               and "A:T1_01:doc_zoom_centre" in text
               and "A:T1_02:doc_zoom_centre" in text
               and "doc zoom centre is not the document "
                   "centre" in text
               and "A:T1_02:plate_hug" in text,
               text[:400])

        # ---- partial cover: the rest stands ----
        def partial(adj_doc):
            adj_doc["gate_outcomes"][0]["covers"] = [
                "A:T1_01:doc_zoom_centre"]
        (root, packet, rr_path, adj_path, reg_path,
         sr_path) = make_case("partial", partial)
        r = run_tool(rr_path, adj_path, packet, reg_path,
                     sr_path)
        doc = json.loads(rr_path.read_text())
        by_id = {(e["gate"], e["check_id"]): e
                 for e in doc["gate_outcomes"]}
        expect("a partial cover releases only its own "
               "instances; the uncovered same-class FAIL "
               "still stands (and is reported)",
               r.returncode == 0
               and by_id[("check_render",
                          "A:T1_01:doc_zoom_centre")]
               ["outcome"] == "released_by_ruling"
               and by_id[("check_render",
                          "A:T1_02:doc_zoom_centre")]
               ["outcome"] == "FAIL"
               and "still standing" in r.stdout,
               f"rc={r.returncode} out={r.stdout[-200:]}")

        # ---- covering a check that does not stand ----
        def ghost(adj_doc):
            adj_doc["gate_outcomes"][0]["covers"] = [
                "A:T1_03:doc_zoom_centre"]
        (root, packet, rr_path, adj_path, reg_path,
         sr_path) = make_case("ghost", ghost)
        r = run_tool(rr_path, adj_path, packet, reg_path,
                     sr_path)
        expect("a class covering a check that does not "
               "stand at FAIL in the record refuses",
               r.returncode != 0
               and "not a FAIL entry" in r.stderr,
               f"rc={r.returncode} err={r.stderr[-200:]}")

        # ---- attack patterns at class level ----
        def self_declared(adj_doc):
            c = adj_doc["gate_outcomes"][0]
            c["seated_voices"] = ["coordinator"]
            c["sign_off"] = {
                "owner": "ACCEPT",
                "voices": {"coordinator": "ACCEPT"}}
        (root, packet, rr_path, adj_path, reg_path,
         sr_path) = make_case("roster", self_declared)
        r = run_tool(rr_path, adj_path, packet, reg_path,
                     sr_path)
        expect("a class with a self-declared roster "
               "refuses (fix 5 holds per class)",
               r.returncode != 0
               and "sign-off is incomplete" in r.stderr,
               f"rc={r.returncode} err={r.stderr[-200:]}")

        def expiry_game(adj_doc):
            adj_doc["gate_outcomes"][0]["expires"] = \
                "2099-01-01"
        (root, packet, rr_path, adj_path, reg_path,
         sr_path) = make_case("expiry", expiry_game)
        r = run_tool(rr_path, adj_path, packet, reg_path,
                     sr_path)
        expect("a class with a 2099 expiry refuses "
               "(fix 6 holds per class)",
               r.returncode != 0
               and "at most" in r.stderr
               and "days" in r.stderr,
               f"rc={r.returncode} err={r.stderr[-200:]}")

        def unreleasable(adj_doc):
            c = adj_doc["gate_outcomes"][0]
            c["gate"] = "final_gates"
            c["metric"] = "final"
            c["class_key"] = "final_gates:final:whole-film"
        (root, packet, rr_path, adj_path, reg_path,
         sr_path) = make_case("unreleasable", unreleasable)
        r = run_tool(rr_path, adj_path, packet, reg_path,
                     sr_path)
        expect("a class on an unreleasable gate/metric "
               "refuses (fix 1 holds per class)",
               r.returncode != 0
               and "allowlist" in r.stderr,
               f"rc={r.returncode} err={r.stderr[-200:]}")

        # ---- the class hash binds the definition ----
        base_entry = {"class_key": "check_render:highlight:x",
                      "gate": "check_render",
                      "metric": "highlight", "covers": None,
                      "root_cause": "one"}
        edited = dict(base_entry, root_cause="two")
        expect("the class hash binds the class definition "
               "(a root-cause edit changes it)",
               adjudication.class_sha256(base_entry)
               != adjudication.class_sha256(edited))

    print(f"\n{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
