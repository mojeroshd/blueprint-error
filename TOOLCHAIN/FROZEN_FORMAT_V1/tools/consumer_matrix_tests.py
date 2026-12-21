#!/usr/bin/env python3
"""Consumer-matrix proof (six-gate round 3, 2026-12-20).

Registry-driven, no hand list: every core id FAIL blocks
and every non-core id FAIL does not block, across the
consumers reachable in unit form:
- lean_contract.category_report + release_ready
  (release_check's predicate)
- lean_contract.producer_verdict_problems (render/seal
  preflight consumer, producer-owned ids)
- episode_state._sibling_outcome_is_core (seal/sign
  sibling filter, check_render sections)
Consumers not unit-drivable here: youtube_upload
set-visibility (network), render_chunks join (render),
still_preflight exit (full preflight fixture) — covered
by their own suites.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(
    0, str(HERE.parents[1] / "SYSTEM" / "scripts" / "python"))

import lean_contract as lc  # noqa: E402

FAILURES = []


def expect(name, cond, detail=""):
    if not cond:
        print(f"FAIL {name} — {detail}")
        FAILURES.append(name)


def all_pass():
    return {rid: "PASS" for rid in lc.CHECK_REGISTRY}


def main():
    base = all_pass()
    expect("all-PASS releases",
           lc.release_ready(lc.category_report(
               base, stage="final_package", episode=22)))
    for rid, entry in sorted(lc.CHECK_REGISTRY.items()):
        verdicts = dict(base)
        verdicts[rid] = "FAIL"
        ready = lc.release_ready(lc.category_report(
            verdicts, stage="final_package", episode=22))
        if entry["role"] == "core":
            expect(f"core {rid} FAIL blocks category_report",
                   not ready)
        else:
            expect(f"non-core {rid} FAIL advisory only",
                   ready)
    # producer_verdict_problems over producer-owned ids
    producer = [r for r in lc.PRODUCER_CHECK_IDS]
    for rid in sorted(producer):
        verdicts = {r: "PASS" for r in producer}
        verdicts[rid] = "FAIL"
        problems = lc.producer_verdict_problems(
            {"check_verdicts": verdicts})
        if lc.CHECK_REGISTRY[rid]["role"] == "core":
            expect(f"core producer {rid} FAIL blocks",
                   bool(problems), str(problems))
        else:
            expect(f"non-core producer {rid} FAIL advisory",
                   not problems, str(problems))
    # seal sibling filter over check_render sections
    import episode_state as E  # noqa: E402
    for rid, entry in sorted(lc.CHECK_REGISTRY.items()):
        if not rid.startswith("check_render."):
            continue
        sec = rid.split(".")[1].split("_")[0].upper()
        is_core = E._sibling_outcome_is_core(
            {"gate": "check_render",
             "check_id": f"{sec}:E22_01:x",
             "section": sec, "outcome": "FAIL"})
        expect(f"sibling section {sec} ({rid}) core="
               f"{entry['role'] == 'core'}",
               is_core == (entry["role"] == "core"))
    # section/check_id disagreement never demotes core
    expect("sibling section disagreement is core",
           E._sibling_outcome_is_core(
               {"gate": "check_render",
                "check_id": "B:E22_01:x", "section": "A",
                "outcome": "FAIL"}))
    # Round 5 real consumers: triage/owner/window/K
    import release_check as rc
    sha = "a" * 64
    expect("triage FIXED without reverified refuses",
           bool(rc._triage_problems(
               [{"id": "1", "disposition": "FIXED",
                 "film_sha256": sha}], sha, "x")))
    expect("triage FIXED reverified passes",
           not rc._triage_problems(
               [{"id": "1", "disposition": "FIXED",
                 "reverified_film_sha256": sha}], sha, "x"))
    expect("triage ACCEPTED major refuses",
           bool(rc._triage_problems(
               [{"id": "1", "disposition": "ACCEPTED",
                 "severity": "major"}], sha, "x")))
    expect("triage OPEN advisory passes",
           not rc._triage_problems(
               [{"id": "1", "disposition": "OPEN",
                 "severity": "low"}], sha, "x"))
    expect("triage OPEN blocker refuses",
           bool(rc._triage_problems(
               [{"id": "1", "disposition": "OPEN",
                 "severity": "blocker"}], sha, "x")))
    for bad in ("Don\u2019t release it, ok?",
                "منتشر کنم؟", "ok, but fix it"):
        expect(f"owner negative {bad!r} refuses",
               not rc._owner_message_affirmative(bad))
    expect("owner affirmative passes",
           rc._owner_message_affirmative("تاییده، منتشر کن"))
    expect("window plate_lead advisory",
           not E._d6_error_is_core(
               "preflight plate_lead gate reports FAIL"))
    expect("window count_window core",
           E._d6_error_is_core(
               "preflight count_window gate reports FAIL"))
    expect("K mech_region advisory",
           not E._sibling_outcome_is_core(
               {"gate": "check_render",
                "check_id": "K:E22_01:mech_region",
                "section": "K", "outcome": "FAIL"}))
    expect("K mech_magnitude core",
           E._sibling_outcome_is_core(
               {"gate": "check_render",
                "check_id": "K:E22_01:mech_magnitude",
                "section": "K", "outcome": "FAIL"}))
    print(f"consumer matrix: {len(lc.CHECK_REGISTRY)} ids, "
          f"{len(lc.CORE_IDS)} core, "
          f"{len(FAILURES)} failures")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    raise SystemExit(main())
