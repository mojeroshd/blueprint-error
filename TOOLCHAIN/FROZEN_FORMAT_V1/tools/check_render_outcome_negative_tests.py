#!/usr/bin/env python3
"""FROZEN FORMAT v1 — negative tests for check_render's post-E8 build:
per-element plate lead (section A) + the ADJUDICATED outcome model
(shora 2026-11-24, synthesis decision 2).

  * plate-lead per-element: a NumberCard fixture reproducing the
    E8_09 pattern (plate onset at its label, the value 3.77 s later
    by frame span) FAILS section A for the VALUE element while the
    label pairing passes — the old minimum-onset pairing passed
    this exact pattern. Section A is ADVISORY under the six-gate
    rule (core sections B/C/F/G/H/J block; see the standing tests
    at the end of this file): the failure is reported
    (CHECK ADVISORY FAIL, section A outcome FAIL) but overall is
    PASS and exit 0. The corrected fixture (value lands within
    plate_max_lead_s of the plate's full-opacity frame) PASSes
    section A too.
    Fixture level: manifest data — section A's logic is exercised
    end-to-end through the CLI; section A is a manifest gate (its
    pixel probes cannot resolve per-element timing, see the tool's
    docstring), so a data-level fixture is the honest level.
  * ADJUDICATED must-pass: the same failing fixture + a matching
    entry whose pre-registration is git-PROVEN (v2.6 red-team B2:
    register + artifact committed in one commit, recorded_on the
    commit's date) -> exit 0, section A outcome ADJUDICATED in the
    report and the outcomes JSON, the line visible. (Overall is
    PASS because section A is advisory; a CORE section's
    ADJUDICATED blocks like FAIL — standing tests below.)
  * ADJUDICATED must-fail: no entry -> section A stays FAIL
    (advisory: overall PASS, exit 0). An entry bound to a
    different artifact hash, or recorded after the run date, ->
    section A stays FAIL with a loud NOT-applied note.
  * B2 fabrication (the red team's exact sequence): artifact
    committed, section A FAILs (advisory), register written
    afterwards with the run's hash and dated today — uncommitted
    -> does not adjudicate; then committed to git -> still does
    not adjudicate (the entry's commit is a descendant of the
    artifact's first appearance). A recorded_on forged 3 days
    before its commit still adjudicates when the ancestry holds
    (v2.11 Batch 17, CP-2: dates are not proof inputs; ancestry
    is).
  * ERROR: a corrupt (unreadable) manifest -> CHECK ERROR outcome
    (never a content FAIL), exit 1, outcomes JSON overall ERROR.
  * BLOCKED: a segments file naming a missing video -> pixel
    sections BLOCKED, exit 1.

Usage: python3 tools/check_render_outcome_negative_tests.py
(exit 0 = all pass)
"""
import datetime
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE / "check_render.py"


def run(args):
    return subprocess.run([sys.executable, *args], capture_output=True,
                          text=True)


def e8_09_fixture(value_from):
    """The E8_09 NumberCard geometry/timing, verbatim from E8's
    sealed manifest, with the value's onset parameterised.
    One deviation, v2.11 Batch 15 (CE-B15-H6): the credit is
    raised (y 983.79 -> 964, x 63.36 -> 64) so it clears
    the 64px safe margin at 1080p (owner 2026-12-14) —
    under H6 the credit tests against the shared margin
    like every other text, and the sealed 44 px gap would
    add a credit_text_bottom failure to every case here,
    none of which is about the credit."""
    shotlist = {"shots": [{"shot_id": "E8_09", "template": "NumberCard",
                           "duration_s": 9.733,
                           "props": {"value": "$64.5M", "label": "L",
                                     "focal": [0.5, 0.5]}}]}
    manifest = {"env": {"width": 1920, "height": 1080, "fps": 30},
                "shots": [{"shot_id": "E8_09", "elements": [
                    {"id": "E8_09:credit", "kind": "credit",
                     "bbox": {"x": 64, "y": 964, "w": 813, "h": 51.93},
                     "frames": {"from": 5, "to": 289}},
                    {"id": "E8_09:photo", "kind": "photo",
                     "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
                     "frames": {"from": 0, "to": 292}},
                    {"id": "E8_09:value-plate", "kind": "plate",
                     "bbox": {"x": 510.76, "y": 361.23, "w": 898.48, "h": 292.32},
                     "frames": {"from": 5, "to": 292}},
                    {"id": "E8_09:value", "kind": "text", "role": "value",
                     "plate": True, "fontSize": 160,
                     "bbox": {"x": 685.56, "y": 375.23, "w": 548.89, "h": 199.95},
                     "frames": {"from": value_from, "to": 292}},
                    {"id": "E8_09:value-label", "kind": "text",
                     "role": "value-label", "plate": True, "fontSize": 40,
                     "bbox": {"x": 534.76, "y": 595.17, "w": 850.48, "h": 44.37},
                     "frames": {"from": 9, "to": 292}},
                ]}]}
    return shotlist, manifest


def main() -> int:
    failures = []

    def expect(name, cond, detail=""):
        print(("PASS " if cond else "FAIL ") + name
              + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            failures.append(name)

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        sl_p, man_p = td / "shotlist.json", td / "manifest.json"
        out_p = td / "outcomes.json"

        def run_check(value_from, extra=()):
            sl, man = e8_09_fixture(value_from)
            sl_p.write_text(json.dumps(sl))
            man_p.write_text(json.dumps(man))
            r = run([str(TOOL), "--shotlist", str(sl_p), "--manifest",
                     str(man_p), "--outcomes-out", str(out_p), *extra])
            outcomes = json.loads(out_p.read_text()) if out_p.exists() else {}
            return r, outcomes

        # --- per-element plate lead ---------------------------------
        # E8_09 pattern: plate from frame 5, label at 9, value at 118.
        r, oc = run_check(118)
        expect("plate-lead per-element: E8_09 pattern fails section A "
               "(advisory: reported, overall PASS, exit 0)",
               r.returncode == 0 and oc.get("overall") == "PASS"
               and oc["sections"]["A"]["outcome"] == "FAIL"
               and "CHECK ADVISORY FAIL" in r.stdout
               and "CHECK FAIL" not in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])
        expect("plate-lead per-element: failure is the VALUE element, "
               "check_id A:E8_09:plate_lead",
               len(oc.get("failures", [])) == 1
               and oc["failures"][0]["check_id"] == "A:E8_09:plate_lead"
               and "E8_09:value" in oc["failures"][0]["line"]
               and "per-element" in oc["failures"][0]["line"],
               json.dumps(oc.get("failures"))[:300])
        # corrected: value lands 3 frames after the plate's
        # full-opacity frame (5 + 5 - 1 = 9) -> lead 0.10 s <= 0.3 s.
        r, oc = run_check(12)
        expect("plate-lead per-element: corrected timing passes",
               r.returncode == 0 and oc.get("overall") == "PASS",
               r.stdout[-300:] + r.stderr[-200:])

        # --- plate-lead: id-paired kid outside the bbox (v2.6 A4) --
        # Red-team bugC: the plate has a geometrically contained kid
        # (so the v2.5 hug-loop pairing marked it lead-checked) AND
        # an id-paired note OUTSIDE the bbox landing 6.5 s late.
        # v2.5 skipped the id-paired pass and PASSed; window_gates
        # FAILed the same files. Now check_render must report the
        # section-A FAIL too (advisory under the six-gate rule).
        sl_c = {"shots": [{"shot_id": "RT9_03", "template": "NumberCard",
                           "duration_s": 10.0,
                           "props": {
                               "value": {"text": "$5,000", "count": True,
                                         "reveal": [0.33, 2.33],
                                         "out": 10.0},
                               "label": {"text": "LATER NOTE",
                                         "reveal": [0.3, 1.0],
                                         "out": 10.0}}}]}
        man_c = {"env": {"width": 1920, "height": 1080, "fps": 30},
                 "shots": [{"shot_id": "RT9_03", "elements": [
                     {"id": "RT9_03:value-plate", "kind": "plate",
                      "bbox": {"x": 100, "y": 100, "w": 800, "h": 300},
                      "frames": {"from": 5, "to": 300}},
                     {"id": "RT9_03:value-inner", "kind": "text",
                      "role": "value", "plate": True,
                      "bbox": {"x": 124, "y": 124, "w": 752, "h": 252},
                      "frames": {"from": 10, "to": 300}},
                     {"id": "RT9_03:value-note", "kind": "text",
                      "role": "value-label", "plate": True,
                      "bbox": {"x": 1400, "y": 900, "w": 300, "h": 60},
                      "frames": {"from": 200, "to": 300}},
                 ]}]}
        sl_p.write_text(json.dumps(sl_c))
        man_p.write_text(json.dumps(man_c))
        r = run([str(TOOL), "--shotlist", str(sl_p), "--manifest",
                 str(man_p), "--outcomes-out", str(out_p)])
        oc = json.loads(out_p.read_text()) if out_p.exists() else {}
        expect("plate-lead union pairing (A4): late id-paired kid "
               "outside the bbox FAILs section A (advisory: "
               "reported, overall PASS, exit 0)",
               r.returncode == 0 and oc.get("overall") == "PASS"
               and oc["sections"]["A"]["outcome"] == "FAIL"
               and "CHECK ADVISORY FAIL" in r.stdout
               and any(f["check_id"] == "A:RT9_03:plate_lead"
                       and "RT9_03:value-note" in f["line"]
                       for f in oc.get("failures", [])),
               r.stdout[-300:] + json.dumps(oc.get("failures"))[:200])
        wg_p = td / "wg.json"
        r_wg = run([str(HERE / "window_gates.py"),
                    "--shotlist", str(sl_p), "--manifest", str(man_p),
                    "--out", str(wg_p)])
        wg = json.loads(wg_p.read_text())["window_gates"] \
            if wg_p.exists() else {}
        expect("plate-lead union pairing (A4): window_gates agrees "
               "(plate_lead FAIL) on the same files",
               r_wg.returncode == 1
               and (wg.get("plate_lead") or {}).get("status") == "fail",
               r_wg.stdout[-200:] + r_wg.stderr[-200:])

        # --- ADJUDICATED outcome model ------------------------------
        # v2.6 (red-team B2): pre-registration is PROVEN from git
        # history. The legitimate flow is a git fixture: shotlist,
        # manifest and register committed in ONE commit (the
        # register rides with the artifact's first record, as
        # E9's does), recorded_on = the commit's date.
        import os

        def git(cwd, *argv, date=None):
            env = dict(os.environ)
            if date:
                env["GIT_AUTHOR_DATE"] = date
                env["GIT_COMMITTER_DATE"] = date
            return subprocess.run(["git", "-C", str(cwd), *argv],
                                  capture_output=True, text=True, env=env)

        today = datetime.date.today()
        noon = f"{today.isoformat()}T12:00:00+00:00"
        git(td, "init", "-q")
        git(td, "config", "user.email", "test@example.invalid")
        git(td, "config", "user.name", "outcome tests")

        # hash the FAILING fixture's manifest (value_from=118), the
        # exact bytes run_check(118, ...) will write and check.
        _sl, _man = e8_09_fixture(118)
        man_hash = hashlib.sha256(
            json.dumps(_man).encode()).hexdigest()
        entry = {"check_id": "A:E8_09:plate_lead",
                 "artifact_sha256": man_hash, "episode": "e8",
                 "reason": "test: pre-registered known defect",
                 "recorded_on": today.isoformat()}
        adj_p = td / "adjudications.json"

        sl_p.write_text(json.dumps(_sl))
        man_p.write_text(json.dumps(_man))
        adj_p.write_text(json.dumps([entry]))
        git(td, "add", "shotlist.json", "manifest.json",
            "adjudications.json")
        git(td, "commit", "-q", "-m", "fixture: artifact + register",
            date=noon)
        r, oc = run_check(118, ["--adjudications", str(adj_p)])
        expect("adjudicated: git-proven pre-registered entry -> exit 0, "
               "section A ADJUDICATED (advisory section: overall "
               "PASS, core clean)",
               r.returncode == 0 and oc.get("overall") == "PASS"
               and oc["sections"]["A"]["outcome"] == "ADJUDICATED"
               and "ADJUDICATED" in r.stdout
               and "CHECK ADVISORY FAIL" not in r.stdout
               and len(oc.get("adjudicated", [])) == 1
               and oc["adjudicated"][0]["register_id"],
               r.stdout[-400:] + json.dumps(oc)[:300])

        r, oc = run_check(118)
        expect("adjudicated: same failure with NO entry -> section A "
               "FAIL advisory, overall PASS, exit 0",
               r.returncode == 0 and oc.get("overall") == "PASS"
               and oc["sections"]["A"]["outcome"] == "FAIL"
               and not oc.get("adjudicated")
               and "CHECK ADVISORY FAIL" in r.stdout,
               r.stdout[-200:])

        adj_p.write_text(json.dumps([{**entry, "artifact_sha256": "0" * 64}]))
        r, oc = run_check(118, ["--adjudications", str(adj_p)])
        expect("adjudicated: entry bound to a different artifact -> "
               "section A FAIL advisory, exit 0, loud NOT-applied note",
               r.returncode == 0 and oc.get("overall") == "PASS"
               and oc["sections"]["A"]["outcome"] == "FAIL"
               and not oc.get("adjudicated")
               and "NOT applied" in r.stdout,
               r.stdout[-300:])

        tomorrow = (today + datetime.timedelta(days=1)).isoformat()
        adj_p.write_text(json.dumps([{**entry, "recorded_on": tomorrow}]))
        r, oc = run_check(118, ["--adjudications", str(adj_p)])
        expect("adjudicated: entry recorded after the run -> section A "
               "FAIL advisory, exit 0, NOT-applied note",
               r.returncode == 0 and oc.get("overall") == "PASS"
               and oc["sections"]["A"]["outcome"] == "FAIL"
               and not oc.get("adjudicated")
               and "NOT applied" in r.stdout,
               r.stdout[-300:])

        # --- B2 fabrication sequence (red team's exact steps) -----
        # A fresh repo: artifact committed FIRST, gate run -> FAIL,
        # register written afterwards with the run's own hash and
        # dated today. Uncommitted: no adjudication. Then
        # committed to git: still none — the entry postdates
        # the artifact.
        fab = td / "fab"
        fab.mkdir()
        git(fab, "init", "-q")
        git(fab, "config", "user.email", "test@example.invalid")
        git(fab, "config", "user.name", "outcome tests")
        f_sl, f_man = fab / "shotlist.json", fab / "manifest.json"
        f_adj, f_out = fab / "adjudications.json", fab / "outcomes.json"
        f_sl.write_text(json.dumps(_sl))
        f_man.write_text(json.dumps(_man))
        git(fab, "add", "shotlist.json", "manifest.json")
        git(fab, "commit", "-q", "-m", "artifact first",
            date=f"{today.isoformat()}T09:00:00+00:00")

        def run_fab(extra=()):
            r = run([str(TOOL), "--shotlist", str(f_sl),
                     "--manifest", str(f_man),
                     "--outcomes-out", str(f_out), *extra])
            oc = json.loads(f_out.read_text()) \
                if f_out.exists() else {}
            return r, oc

        r, oc = run_fab()
        expect("B2 fabrication: section A FAILs (advisory) before any "
               "register exists",
               r.returncode == 0 and oc.get("overall") == "PASS"
               and oc["sections"]["A"]["outcome"] == "FAIL"
               and "CHECK ADVISORY FAIL" in r.stdout
               and "CHECK FAIL" not in r.stdout,
               r.stdout[-200:])
        f_adj.write_text(json.dumps([entry]))
        r, oc = run_fab(["--adjudications", str(f_adj)])
        expect("B2 fabrication: uncommitted register dated today "
               "does NOT adjudicate -> section A FAIL advisory, "
               "exit 0, git-proof note",
               r.returncode == 0 and oc.get("overall") == "PASS"
               and oc["sections"]["A"]["outcome"] == "FAIL"
               and not oc.get("adjudicated")
               and "git proof fails" in r.stdout
               and "CHECK ADVISORY FAIL" in r.stdout,
               r.stdout[-400:])
        git(fab, "add", "adjudications.json")
        git(fab, "commit", "-q", "-m", "after-the-fact register",
            date=noon)
        r, oc = run_fab(["--adjudications", str(f_adj)])
        expect("B2 fabrication: register committed AFTER the "
               "artifact does NOT adjudicate -> section A FAIL "
               "advisory, exit 0",
               r.returncode == 0 and oc.get("overall") == "PASS"
               and oc["sections"]["A"]["outcome"] == "FAIL"
               and not oc.get("adjudicated")
               and "git proof fails" in r.stdout
               and "after the artifact it excuses" in r.stdout
               and "CHECK ADVISORY FAIL" in r.stdout,
               r.stdout[-400:])

        # v2.11 Batch 17 (CP-2) migration: recorded_on is no
        # longer a proof input — ordering is commit ANCESTRY
        # only (CONTROL-PLAN row DATE: neither wall-clock nor
        # git commit dates are verdict inputs). The pre-Batch-17
        # case ("recorded_on forged 3 days before its commit ->
        # FAIL") asserted the deleted time-agreement leg. The
        # entry below claims a date three days before its
        # commit, but its introducing commit IS an
        # ancestor-or-equal of the artifact's first appearance
        # (they ride in the same first commit), so the proof
        # passes and the line adjudicates; the fabrication
        # direction is covered by the B2 sequence above, whose
        # register commit is a DESCENDANT of the artifact's.
        forged = {**entry, "recorded_on":
                  (today - datetime.timedelta(days=3)).isoformat()}
        adj_p.write_text(json.dumps([forged]))
        git(td, "add", "adjudications.json")
        git(td, "commit", "-q", "-m", "forged date", date=noon)
        r, oc = run_check(118, ["--adjudications", str(adj_p)])
        expect("B2/CP-2 recorded_on disagreeing with its commit "
               "still adjudicates (ancestry is the proof, "
               "dates are not) -> section A ADJUDICATED, exit 0",
               r.returncode == 0 and oc.get("overall") == "PASS"
               and oc["sections"]["A"]["outcome"] == "ADJUDICATED"
               and len(oc.get("adjudicated", [])) == 1,
               r.stdout[-400:])

        # --- ERROR: corrupt input is a checker malfunction ----------
        man_p.write_text("{not json")
        r = run([str(TOOL), "--shotlist", str(sl_p), "--manifest",
                 str(man_p), "--outcomes-out", str(out_p)])
        oc = json.loads(out_p.read_text())
        expect("error: corrupt manifest -> CHECK ERROR (not FAIL), exit 1",
               r.returncode == 1 and "CHECK ERROR" in r.stdout
               and "CHECK FAIL" not in r.stdout
               and oc.get("overall") == "ERROR",
               r.stdout[-300:] + r.stderr[-200:])

        # --- BLOCKED: required evidence missing ---------------------
        sl, man = e8_09_fixture(12)
        sl_p.write_text(json.dumps(sl))
        man_p.write_text(json.dumps(man))
        seg_p = td / "segments.json"
        seg_p.write_text(json.dumps(
            [{"video": str(td / "missing.mp4"), "fps": 30,
              "shots": [{"shot_id": "E8_09", "start_frame": 0}]}]))
        r = run([str(TOOL), "--shotlist", str(sl_p), "--manifest",
                 str(man_p), "--segments", str(seg_p),
                 "--outcomes-out", str(out_p)])
        oc = json.loads(out_p.read_text())
        expect("blocked: missing segment video -> BLOCKED, exit 1",
               r.returncode == 1 and oc.get("overall") == "BLOCKED"
               and oc["sections"]["B"]["outcome"] == "BLOCKED"
               and "BLOCKED" in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])

    # Edge-flash standing test (visual edge defect, not
    # flash-safety): single-frame edge spike flags, sustained
    # change and steady frames do not.
    sys.path.insert(0, str(HERE))
    import check_render as _cr
    expect("edge-flash: single-frame spike flags",
           _cr.edge_flash_verdict(20.0, 90.0, 22.0) == "flash")
    expect("edge-flash: sustained change is not a flash",
           _cr.edge_flash_verdict(20.0, 90.0, 92.0) == "ok")
    expect("edge-flash: steady frames ok",
           _cr.edge_flash_verdict(20.0, 24.0, 21.0) == "ok")

    # Six-gate fix round 2: B/C/G/H are core film
    # integrity. A blank/black/empty-frame failure in
    # any of them decides overall FAIL + exit 1 in
    # check_render, and blocks the render_chunks join;
    # a core ADJUDICATED blocks the join like FAIL; an
    # advisory-section FAIL/ADJUDICATED never blocks.
    import render_chunks as _rc
    expect("six-gate core sections are B/C/F/G/H/I/J/K in "
           "check_render and render_chunks",
           _cr.CORE_SECTIONS == ("B", "C", "F", "G", "H", "I", "J", "K")
           and _rc.CHECK_RENDER_CORE_SECTIONS
           == _cr.CORE_SECTIONS)
    for sec in "BCGHIK":
        rec = {"check_id": f"{sec}:E99_01:blank_frame",
               "line": f"{sec} blank frame"}
        sections, overall, exit_code = _cr.resolve_outcomes(
            [], [rec], blocked_sections=[],
            segments_given=True,
            sections_run=set("ABCDEFGHIJK"))
        expect(f"blank section {sec} FAIL is core: "
               f"overall FAIL, exit 1",
               sections[sec]["outcome"] == "FAIL"
               and overall == "FAIL" and exit_code == 1,
               f"{overall} {exit_code} {sections[sec]}")
        entry = {"gate": "check_render",
                 "check_id": rec["check_id"],
                 "section": sec, "outcome": "FAIL"}
        expect(f"blank section {sec} FAIL blocks the "
               f"render_chunks join",
               _rc.check_render_blocking_entries([entry])
               == [entry])
        adj = dict(entry, outcome="ADJUDICATED")
        sections, overall, exit_code = _cr.resolve_outcomes(
            [rec], [], blocked_sections=[],
            segments_given=True,
            sections_run=set("ABCDEFGHIJK"))
        expect(f"core section {sec} ADJUDICATED blocks "
               f"like FAIL (check_render + join)",
               overall == "ADJUDICATED" and exit_code == 1
               and _rc.check_render_blocking_entries([adj])
               == [adj],
               f"{overall} {exit_code}")
    for sec in "ADE":
        rec = {"check_id": f"{sec}:E99_01:advisory_line",
               "line": f"{sec} advisory"}
        sections, overall, exit_code = _cr.resolve_outcomes(
            [], [rec], blocked_sections=[],
            segments_given=True,
            sections_run=set("ABCDEFGHIJK"))
        entry = {"gate": "check_render",
                 "check_id": rec["check_id"],
                 "section": sec, "outcome": "FAIL"}
        adj = dict(entry, outcome="ADJUDICATED")
        expect(f"advisory section {sec} FAIL/ADJUDICATED "
               f"does not block check_render or the join",
               sections[sec]["outcome"] == "FAIL"
               and overall == "PASS" and exit_code == 0
               and _rc.check_render_blocking_entries(
                   [entry, adj]) == [],
               f"{overall} {exit_code}")

    # Round 3 #13/#14: join-proof and assembly FAILs
    # are core (blocking_join_entries feeds fails in
    # main); a refused assembly clears stale final.mp4.
    for _cid in ("SegA:packet-identity",
                 "SegA:seams", "assembly:bake",
                 "assembly:container"):
        _e = {"gate": "join_proof", "check_id": _cid,
              "section": "", "outcome": "FAIL"}
        expect(f"join/assembly {_cid} FAIL blocks",
               _rc.blocking_join_entries([_e]) == [_e])
    _ok = {"gate": "join_proof",
           "check_id": "assembly:bake", "section": "",
           "outcome": "PASS"}
    expect("join/assembly PASS does not block",
           _rc.blocking_join_entries([_ok]) == [])
    with tempfile.TemporaryDirectory() as _td:
        _out = Path(_td)
        (_out / "final.mp4").write_bytes(b"stale-film")
        _entries = _rc.assemble_final(
            _out, [], {}, _out / "master.wav", None,
            gate_trio_bound=False)
        expect("refused assembly clears stale final.mp4",
               _entries[0]["outcome"] == "FAIL"
               and not (_out / "final.mp4").exists(),
               str(_entries))

    # CodeRabbit 6430690138: K mech_region/progression are
    # advisory in EVERY blocking path (owner 2026-12-20);
    # mech_magnitude/label_association stay core.
    for _metric, _blocks in (
            ("mech_region", False),
            ("mech_progression", False),
            ("mech_magnitude", True),
            ("mech_label_association", True)):
        _rec = {"check_id": f"K:E99_01:{_metric}",
                "line": "mech proof"}
        _secs, _overall, _exit = _cr.resolve_outcomes(
            [], [_rec], blocked_sections=[],
            segments_given=True,
            sections_run=set("ABCDEFGHIJK"))
        _entry = {"gate": "check_render",
                  "check_id": _rec["check_id"],
                  "section": "K", "outcome": "FAIL"}
        expect(f"K {_metric} blocking={_blocks} "
               "(check_render + join)",
               (_exit == 1) == _blocks
               and bool(_rc.check_render_blocking_entries(
                   [_entry])) == _blocks
               and _secs["K"]["outcome"] == "FAIL",
               f"{_overall} {_exit}")
    # Multiline QuoteCard text: layout wraps without
    # explicit breaks; the derivation must reproduce the
    # layout wrap (greedy + orphan rebalance) so section J
    # judges the final line instead of UNJUDGEABLE.
    _metrics = json.loads(
        (HERE.parent / "src" / "font-metrics.json")
        .read_text())
    _face = _metrics["garamond400i"]
    _text = ("the bank refused to pay specie for its "
             "notes and the panic spread")
    _lines = _cr.derive_wrapped_lines(
        _text, _face, 54, 700) \
        if hasattr(_cr, "derive_wrapped_lines") else None
    expect("wrapped quote lines derived, each fits box",
           bool(_lines) and len(_lines) > 1
           and " ".join(_lines) == _text,
           repr(_lines))
    _wide = _cr.derive_wrapped_lines(
        "supercalifragilisticexpialidocious " * 3,
        _face, 54, 200) \
        if hasattr(_cr, "derive_wrapped_lines") else "x"
    expect("unfittable word derives no lines (fail closed)",
           _wide is None, repr(_wide))

    # Multiline QuoteCard as the FILM shows it: layout wraps at
    # 0.62*W then shrinks the box to the widest line; TextEl
    # re-wraps the unbroken text pre-wrap at bbox.w. Expected
    # lines below were shaped out of band with HarfBuzz on the
    # pinned production font (eb-garamond-latin-400-italic,
    # sha256 fc5851c4...) and match the browser's greedy wrap.
    _drl = getattr(_cr, "derive_rendered_lines", None)
    _q2 = ("assets conditions treasury conditions dollar into "
           "nations oil other suspend treasury bank best oil "
           "stability best convertibility convertibility "
           "conditions")
    # fitText: size 42, box w 1180.29, h 164.43 (3 lines); the
    # browser fills only 2 of them.
    _got = _drl(_q2, _face, 42, 1180.29) if _drl else None
    expect("QuoteCard: rendered wrap derived at bbox.w (2 lines "
           "in a 3-line box), not UNJUDGEABLE",
           _got == ["assets conditions treasury conditions dollar "
                    "into nations oil other suspend",
                    "treasury bank best oil stability best "
                    "convertibility convertibility conditions"],
           repr(_got))
    _q3 = ("suspend temporarily the convertibility of the dollar "
           "into gold or other reserve assets, except in amounts "
           "and conditions determined to be in the interest of "
           "monetary stability")
    _got3 = _drl(_q3, _face, 42, 1153.48) if _drl else None
    expect("QuoteCard: real quote derives the rendered 3 lines",
           bool(_got3) and len(_got3) == 3
           and _got3[-1] == "interest of monetary stability",
           repr(_got3))
    _q4 = ("We are going to take action, action which will make "
           "the American dollar strong, and the action will be to "
           "suspend the convertibility of the dollar into gold for "
           "a temporary period")
    _got4 = _drl(_q4, _face, 42, 1142.54) if _drl else "x"
    expect("QuoteCard: break within kerning tolerance of the box "
           "edge is unknowable (fail closed)", _got4 is None,
           repr(_got4))
    _got5 = _drl("price \u2021 rose", _face, 42, 60) if _drl else "x"
    expect("QuoteCard: unmeasured glyph derives nothing",
           _got5 is None, repr(_got5))

    print(f"{'ALL PASS' if not failures else 'FAILURES: ' + ', '.join(failures)}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
