#!/usr/bin/env python3
"""WS4 release-recompute negative tests (2026-12-10).

Every polarity of verdict 6 attack 10 / verdict 5 A4, plus
the render-route gate shape: a C1 FAIL refuses despite a
declared PASS; final_gates FAIL refuses; a REJECTED cold
pass refuses; approved=false refuses; a missing field
refuses; a hash mismatch refuses; duplicate/unknown ids
refuse; the cold pass may not be the cutter or the owner;
uncommitted packet bytes refuse. The honest packet passes
and the snapshot it judged is the snapshot returned.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import lean_contract as lc  # noqa: E402
import release_check as rc  # noqa: E402

FAILURES = []


def expect(name, cond, detail=""):
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          f"{' — ' + detail if detail and not cond else ''}")
    if not cond:
        FAILURES.append(name)


FILM = b"fake film bytes for the release recompute"


def all_pass_verdicts():
    """Every core/subordinate/precondition/carve-out
    member PASS — the honest packet. final_gates verdicts
    are deliberately absent: the re-run supplies them."""
    out = {}
    for rid, entry in lc.CHECK_REGISTRY.items():
        if entry["role"] in ("core", "subordinate",
                             "precondition") \
                or entry.get("disposition") == "carve_out":
            if rid.startswith("final_gates."):
                continue
            out[rid] = "PASS"
    return out


def fake_gates(verdict="PASS", sha=None):
    def runner(snapshot, plan_frames, audio_master=None,
               spec=None):
        return {
            "verdicts": {rid: verdict
                         for rid in rc.FINAL_GATES_IDS},
            "exit_code": 0 if verdict == "PASS" else 1,
            "file_sha256": sha,
            "output": "",
        }
    return runner


class Packet:
    def __init__(self, root):
        self.root = Path(root)
        self.film = self.root / "film.mp4"
        self.film.write_bytes(FILM)
        self.audio = self.root / "master.m4a"
        self.audio.write_bytes(b"audio master bytes")
        self.sha = hashlib.sha256(FILM).hexdigest()
        self.verdicts = all_pass_verdicts()
        self.binding = {
            "episode": 18,
            "inputs_sha256": "a" * 64,
            "tool_commit": "c8de212",
        }
        self.release = {
            **self.binding,
            "owner": {"by": "Saeed"},
            "film": {"sha256": self.sha, "duration_s": 604.587},
            "cutter": {"by": "agent"},
            "cold_pass": {"verdict": "PASS",
                          "film_sha256": self.sha,
                          "reviewed_sha256": self.sha,
                          "reviewed_duration_s": 604.587,
                          "by": "Gemini QC"},
            "owner_view": {"approved": True, "by": "Saeed",
                           "film_sha256": self.sha,
                           "owner_message": "تاییده، اسکجول کن",
                           "date": "2026-12-11"},
            "final_gates": {
                "plan_frames": 18138,
                "eye_shotlist": "shotlist.json",
                "eye_pool": "pool.json",
                "audio_master_sha256": hashlib.sha256(
                    b"audio master bytes").hexdigest()},
            # Declared categories: must be IGNORED.
            "categories": {"claim_binding": "PASS"},
        }

        # Committed packet files the gating evidence
        # hashes name (item 17) + eye inputs bound to
        # the preflight record (item 6).
        (self.root / "episode-state.json").write_text(
            '{"episode": 18}')
        (self.root / "publication-package.md").write_text(
            "# package")
        inputs = self.root / "inputs"
        (inputs / "gates").mkdir(parents=True)
        (inputs / "project" / "src").mkdir(parents=True)
        (inputs / "gates" / "shotlist.json").write_text(
            '{"shots": []}')
        (inputs / "project" / "src"
         / "data.json").write_text('{"segments": []}')
        (self.root / "shotlist.json").write_text(
            '{"shots": [{"shot_id": "E18_01"}]}')
        (self.root / "pool.json").write_text(
            '{"assets": {}}')
        self.evidence = {
            "state_sha256": hashlib.sha256(
                (self.root / "episode-state.json")
                .read_bytes()).hexdigest(),
            "package_sha256": hashlib.sha256(
                (self.root / "publication-package.md")
                .read_bytes()).hexdigest(),
            "render_inputs_sha256":
                rc._render_inputs_digest(inputs)}

    def write(self, release=None, verdicts=None,
              verdict_text=None):
        rp = self.root / "release.json"
        rp.write_text(json.dumps(
            release if release is not None else self.release))
        if verdict_text is not None:
            vp = self.root / "verdicts.json"
            vp.write_text(verdict_text)
            return rp, [vp]
        # The honest packet: producer-owned ids ride in
        # their producer's document (gating / conversion,
        # bound + evidence hashes), the rest generic.
        all_v = verdicts if verdicts is not None \
            else self.verdicts
        docs = []
        gating = {r: all_v[r] for r in lc.GATING_PRODUCER_IDS
                  if r in all_v}
        if gating:
            gp = self.root / "gating-verdicts.json"
            gp.write_text(json.dumps(
                {**self.binding, "kind": "gating_verdicts",
                 "schema": 1,
                 "evidence": dict(self.evidence),
                 "verdicts": gating, "findings": [],
                 "incomplete": [], "unmapped": []}))
            docs.append(gp)
        conversion = {r: all_v[r]
                      for r in lc.CONVERSION_PRODUCER_IDS
                      if r in all_v}
        if conversion:
            cp = self.root / "conversion-verdicts.json"
            cp.write_text(json.dumps(
                {**self.binding,
                 "kind": "conversion_verdicts", "schema": 1,
                 "evidence": {
                     "judged_sha256": hashlib.sha256(
                         b"episode-state.json\0"
                         + (self.root
                            / "episode-state.json")
                         .read_bytes() + b"\0").hexdigest(),
                     "judged_inputs": [{
                         "path": "episode-state.json",
                         "sha256": self.evidence[
                             "state_sha256"]}]},
                 "verdicts": conversion, "findings": [],
                 "incomplete": [], "unmapped": []}))
            docs.append(cp)
        # check_render verdicts ride in check_render.py's
        # outcomes document (flip, 2026-12-10: a declared
        # check_render PASS reads INCOMPLETE).
        cr = {r: all_v[r]
              for r in lc.CHECK_RENDER_PRODUCER_IDS
              if r in all_v}
        if cr:
            sections = {}
            for rid, verdict in cr.items():
                sec = rid.split('.')[1].split('_')[0].upper()
                sections[sec] = {"outcome": verdict}
            crp = self.root / "check-render.json"
            crp.write_text(json.dumps(
                {**self.binding, "tool": "check_render",
                 "overall": "PASS", "exit_code": 0,
                 "artifact_sha256": {"film.mp4": self.sha},
                 "sections": sections}))
            docs.append(crp)
        # validator.*/preflight.*/layer.*/focal_face.*
        # ride in the still_preflight producer record,
        # self-hash sealed (item 17).
        preflight = {r: v for r, v in all_v.items()
                     if r.split(".")[0] in (
                         "validator", "preflight",
                         "layer", "focal_face")}
        if preflight:
            pre = {**self.binding,
                   "check_verdicts": preflight,
                   "shotlist_sha256": hashlib.sha256(
                       (self.root / "shotlist.json")
                       .read_bytes()).hexdigest(),
                   "pool_sha256": hashlib.sha256(
                       (self.root / "pool.json")
                       .read_bytes()).hexdigest(),
                   "unmapped": [], "findings": [],
                   "incomplete": []}
            pre["record_sha256"] = hashlib.sha256(
                (json.dumps(pre, sort_keys=True,
                            ensure_ascii=False, indent=2)
                 + "\n").encode()).hexdigest()
            pp = self.root / "preflight-verdicts.json"
            pp.write_text(json.dumps(pre))
            docs.append(pp)
        generic = {r: v for r, v in all_v.items()
                   if r not in lc.GATING_PRODUCER_IDS
                   and r not in lc.CONVERSION_PRODUCER_IDS
                   and r not in lc.CHECK_RENDER_PRODUCER_IDS
                   and r not in preflight}
        vp = self.root / "verdicts.json"
        vp.write_text(json.dumps(
            {**self.binding, "verdicts": generic,
             "findings": [], "incomplete": [],
             "unmapped": []}))
        docs.append(vp)
        return rp, docs

    def check(self, rp, vps, runner=None, **kw):
        kw.setdefault("_allow_uncommitted_for_tests", True)
        return rc.release_check(
            rp, self.film, vps, 18138,
            audio_master=str(self.audio),
            final_gates_runner=runner
            or fake_gates(sha=self.sha),
            **kw)


def refused(packet, name, needle, **kw):
    rp, vps = packet.write(
        release=kw.pop("release", None),
        verdicts=kw.pop("verdicts", None),
        verdict_text=kw.pop("verdict_text", None))
    try:
        packet.check(rp, vps, **kw)
    except rc.ReleaseRefused as exc:
        expect(name, needle in str(exc), str(exc))
        return
    expect(name, False, "release_check accepted")


def main():
    with tempfile.TemporaryDirectory() as td:
        p = Packet(td)

        # The complete honest packet passes: every
        # gating id's verdict rides in its producer's
        # bound document (2026-12-10 producers).
        rp, vps = p.write()
        result = p.check(rp, vps)
        expect("complete honest packet releases ok",
               result["ok"] is True, str(result))
        # The same PASSes declared in ONE generic
        # document refuse: producer-owned ids count only
        # from their producer's document.
        refused(p, "declared gating PASS refuses",
                "declared outside its producer",
                verdict_text=json.dumps(
                    {**p.binding, "verdicts": p.verdicts,
                     "findings": [], "incomplete": [],
                     "unmapped": []}))
        # FLIP: check_render PASS declared in a generic
        # document refuses — only the outcomes document
        # is evidence.
        refused(p, "declared check_render PASS refuses",
                "check_render.j_single_line_text PASS was "
                "declared "
                "outside its producer",
                verdict_text=json.dumps(
                    {**p.binding,
                     "verdicts": {
                         r: "PASS" for r in
                         lc.CHECK_RENDER_PRODUCER_IDS},
                     "findings": [], "incomplete": [],
                     "unmapped": []}))
        # A gating document missing an id is not the
        # producer's output.
        gating = {r: "PASS" for r in lc.GATING_PRODUCER_IDS}
        del gating["stage.record_integrity"]
        refused(p, "partial gating document refuses",
                "exactly the twelve gating-producer ids",
                verdict_text=json.dumps(
                    {**p.binding, "kind": "gating_verdicts",
                     "schema": 1,
                     "evidence": dict(p.evidence),
                     "verdicts": gating, "findings": [],
                     "incomplete": [], "unmapped": []}))
        # A gating PASS without its evidence hash refuses.
        gating = {r: "PASS" for r in lc.GATING_PRODUCER_IDS}
        refused(p, "gating PASS without evidence refuses",
                "carries no evidence",
                verdict_text=json.dumps(
                    {**p.binding, "kind": "gating_verdicts",
                     "schema": 1, "evidence": {},
                     "verdicts": gating, "findings": [],
                     "incomplete": [], "unmapped": []}))
        # Wrong binding on the gating document refuses.
        refused(p, "gating document wrong binding refuses",
                "binds episode",
                verdict_text=json.dumps(
                    {**p.binding, "episode": 17,
                     "kind": "gating_verdicts", "schema": 1,
                     "evidence": dict(p.evidence),
                     "verdicts": gating, "findings": [],
                     "incomplete": [], "unmapped": []}))

        # Six-gate: a non-core gating INCOMPLETE (D12)
        # reports only and does not refuse release.
        v = dict(p.verdicts)
        v["stage.d12_samples_measurement"] = "INCOMPLETE"
        rp, vps = p.write(verdicts=v)
        expect("non-core gating INCOMPLETE releases ok",
               p.check(rp, vps)["ok"] is True)
        # C1 FAIL under a declared PASS refuses.
        v = dict(p.verdicts)
        v["validator.claim_value_binding"] = "FAIL"
        refused(p, "C1 FAIL refuses despite declared PASS",
                "claim_binding recomputes FAIL", verdicts=v)

        # Missing deciding verdict -> INCOMPLETE refuses.
        v = dict(p.verdicts)
        del v["validator.licence_allowlist"]
        refused(p, "missing licence verdict refuses",
                "licence_record recomputes INCOMPLETE",
                verdicts=v)

        # Six-gate both ways through the real consumer:
        # carve-out / precondition / subordinate FAILs
        # are reported in advisory_findings and release;
        # a core FAIL (C1 above) refuses.
        for rid in ("stage.a4_proof_narration",
                    "validator.episode_identity",
                    "validator.complexity_budgets",
):
            v = dict(p.verdicts)
            v[rid] = "FAIL"
            rp, vps = p.write(verdicts=v)
            result = p.check(rp, vps)
            expect(f"six-gate: {rid} FAIL releases ok "
                   "and is reported advisory",
                   result["ok"] is True
                   and rid in result["advisory_findings"],
                   str(result))

        # final_gates FAIL on the exact bytes refuses, even
        # when the packet declares final_gates PASS.
        v = dict(p.verdicts)
        v["final_gates.loudness"] = "PASS"
        rp, vps = p.write(verdicts=v)
        try:
            p.check(rp, vps, runner=fake_gates("FAIL"))
            expect("final_gates FAIL refuses", False,
                   "accepted")
        except rc.ReleaseRefused as exc:
            expect("final_gates FAIL refuses",
                   "final_gates core FAIL" in str(exc),
                   str(exc))

        # final_gates judging other bytes refuses.
        rp, vps = p.write()
        try:
            p.check(rp, vps,
                    runner=fake_gates(sha="0" * 64))
            expect("final_gates hash mismatch refuses",
                   False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("final_gates hash mismatch refuses",
                   "not the snapshot" in str(exc), str(exc))

        # Legacy flash pair (leg deleted 2026-12-14
        # sunset): closed episodes' checks lines carry
        # flash=ADVISORY-FAIL/PASS/FAIL; the parser
        # accepts and drops it — no verdict, no refusal,
        # never blocking.
        gate_names = [rid.split(".", 1)[1]
                      for rid in rc.FINAL_GATES_IDS]

        def synthetic_runner(flash_token, seen=None,
                             drop=(), extra=""):
            pairs = [f"{name}=PASS" for name in gate_names
                     if name not in drop]
            pairs.append(f"flash={flash_token}")
            out = ("checks: " + " ".join(pairs) + extra
                   + f"\nfile_sha256={p.sha}\n")

            def runner(snapshot, plan_frames,
                       audio_master=None, spec=None):
                if seen is not None:
                    seen["audio_master"] = audio_master
                verdicts, duplicates = \
                    rc._parse_final_gates_output(out)
                return {"verdicts": verdicts,
                        "exit_code": 0,
                        "file_sha256": p.sha,
                        "duplicate_checks": duplicates,
                        "output": out}
            return runner

        verdicts, duplicates = rc._parse_final_gates_output(
            "checks: " + " ".join(
                [f"{n}=PASS" for n in gate_names]
                + ["flash=ADVISORY-FAIL"]))
        expect("legacy flash=ADVISORY-FAIL accepted-and-"
               "dropped, no malformed pair, every gate judged",
               duplicates == []
               and set(verdicts) == set(rc.FINAL_GATES_IDS)
               and "final_gates.flash" not in verdicts
               and verdicts["final_gates.sync_offset"]
               == "PASS",
               f"{verdicts} {duplicates}")
        # B1 (owner approved 2026-12-20): counter_film is
        # registered core claim_binding; its FAIL is a
        # named core verdict, never the duplicates channel,
        # and its absence is named missing core evidence.
        verdicts, duplicates = rc._parse_final_gates_output(
            "checks: " + " ".join(
                [f"{n}=PASS" for n in gate_names
                 if n != "counter_film"]
                + ["counter_film=FAIL"]))
        expect("B1: counter_film=FAIL parses as named core "
               "verdict, no duplicates overload",
               duplicates == []
               and verdicts.get("final_gates.counter_film")
               == "FAIL",
               f"{verdicts} {duplicates}")
        rp, vps = p.write()
        try:
            p.check(rp, vps,
                    runner=synthetic_runner(
                        "PASS", drop=("counter_film",)))
            expect("B1: counter_film absence refuses named",
                   False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("B1: counter_film absence refuses named",
                   "final_gates.counter_film" in str(exc)
                   and "duplicate" not in str(exc),
                   str(exc))
        # L1 (2026-12-20): "fix then publish" is not
        # approval; real approvals still pass.
        for msg in ("Fix the broken captions before you "
                    "publish",
                    "Publish it only after the ending is "
                    "repaired",
                    "It is unwatchable as is, approve after "
                    "the fix",
                    "not approved",
                    "اینو درست کن بعد منتشر کن",
                    "کپشنها خرابه، درستش کن بعد منتشر کن",
                    "No issues have been resolved; "
                    "publish after corrections.",
                    "No issues remain; publish "
                    "after legal review."):
            expect(f"L1: owner fix-then-publish refuses: "
                   f"{msg[:24]}",
                   rc._owner_message_affirmative(msg)
                   is False, msg)
        for msg in ("درسته، منتشر کن", "تاییده", "منتشر کن",
                    "fixed, approved", "تاییده، اسکجول کن",
                    "Approved, publish it. "
                    "No changes needed.",
                    "yes, publish",
                    "Approved, publish it. "
                    "No issues remain."):
            expect(f"L1: owner approval passes: {msg[:24]}",
                   rc._owner_message_affirmative(msg)
                   is True, msg)
        seen = {}
        rp, vps = p.write()
        result = p.check(
            rp, vps,
            runner=synthetic_runner("ADVISORY-FAIL",
                                    seen=seen))
        expect("legacy flash=ADVISORY-FAIL releases: "
               "dropped, does not block",
               result["ok"] is True
               and "final_gates.flash"
               not in result["final_gates"],
               str(result))
        expect("release_check forwards --audio-master to "
               "the final_gates runner",
               seen.get("audio_master") == str(p.audio),
               str(seen))
        # A plain legacy flash=FAIL is dropped the same way.
        rp, vps = p.write()
        result = p.check(
            rp, vps, runner=synthetic_runner("FAIL"))
        expect("plain legacy flash=FAIL releases, dropped",
               result["ok"] is True
               and "final_gates.flash"
               not in result["final_gates"],
               str(result))
        # Spelling cannot demote a deciding gate, and
        # ADVISORY-PASS is not producer vocabulary.
        for name, token, drop, extra in (
                ("media=ADVISORY-FAIL refuses malformed",
                 "PASS", ("media",),
                 " media=ADVISORY-FAIL"),
                ("flash=ADVISORY-PASS refuses malformed",
                 "ADVISORY-PASS", (), ""),
                ("duplicate media pair refuses",
                 "ADVISORY-FAIL", (),
                 " media=PASS")):
            rp, vps = p.write()
            try:
                p.check(rp, vps, runner=synthetic_runner(
                    token, drop=drop, extra=extra))
                expect(name, False, "accepted")
            except rc.ReleaseRefused as exc:
                expect(name,
                       "malformed check pairs" in str(exc),
                       str(exc))
        # The missing-gate hint names --audio-master
        # only when sync_offset itself is missing; a
        # missing deciding gate does not blame it.
        rp, vps = p.write()
        try:
            p.check(rp, vps, runner=synthetic_runner(
                "PASS", drop=("media",)))
            expect("missing media verdict refuses", False,
                   "accepted")
        except rc.ReleaseRefused as exc:
            expect("missing media verdict refuses without "
                   "blaming --audio-master",
                   "no core verdict for final_gates.media"
                   in str(exc)
                   and "sync_offset needs" not in str(exc),
                   str(exc))
        # Six-gate: sync_offset is core word-sync
        # evidence — missing verdict refuses.
        rp, vps = p.write()
        try:
            p.check(rp, vps, runner=synthetic_runner(
                "PASS", drop=("sync_offset",)))
            expect("missing sync_offset refuses (core)",
                   False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("missing sync_offset refuses (core)",
                   "sync_offset" in str(exc), str(exc))
        # run_final_gates itself forwards --audio-master
        # to the final_gates command (set-visibility ->
        # release_check -> final_gates wiring).
        captured = {}
        real_run = rc.subprocess.run

        def fake_run(cmd, capture_output, text):
            captured["cmd"] = cmd
            out = ("checks: " + " ".join(
                [f"{n}=PASS" for n in gate_names]
                + ["flash=ADVISORY-FAIL"])
                + f"\nfile_sha256={p.sha}\n")
            return subprocess.CompletedProcess(
                cmd, 0, stdout=out, stderr="")

        rc.subprocess.run = fake_run
        try:
            gates = rc.run_final_gates(
                p.film, 18138, audio_master=str(p.audio))
        finally:
            rc.subprocess.run = real_run
        expect("run_final_gates passes --audio-master "
               "and --require-film-checks through to "
               "final_gates (item 6)",
               captured["cmd"][-2:] == ["--audio-master",
                                        str(p.audio)]
               and "--require-film-checks"
               in captured["cmd"]
               and gates["duplicate_checks"] == []
               and "final_gates.flash"
               not in gates["verdicts"]
               and gates["verdicts"]
               ["final_gates.sync_offset"] == "PASS",
               f"{captured} {gates}")

        def rel(**over):
            r = json.loads(json.dumps(p.release))
            for key, value in over.items():
                if value is None:
                    r.pop(key, None)
                else:
                    r[key] = value
            return r

        refused(p, "REJECTED cold pass refuses",
                "cold_pass.verdict is 'REJECTED'",
                release=rel(cold_pass={
                    "verdict": "REJECTED",
                    "film_sha256": p.sha, "reviewed_sha256": p.sha, "reviewed_duration_s": 604.587, "by": "Gemini QC"}))
        refused(p, "approved=false refuses",
                "owner_view.approved is False",
                release=rel(owner_view={
                    "approved": False,
                    "film_sha256": p.sha, "reviewed_sha256": p.sha, "reviewed_duration_s": 604.587, "by": "Saeed"}))
        refused(p, "approved as string refuses",
                "owner_view.approved is 'true'",
                release=rel(owner_view={
                    "approved": "true",
                    "film_sha256": p.sha, "reviewed_sha256": p.sha, "reviewed_duration_s": 604.587, "by": "Saeed"}))
        refused(p, "missing cold_pass refuses",
                "no cold_pass", release=rel(cold_pass=None))
        refused(p, "missing owner_view refuses",
                "no owner_view", release=rel(owner_view=None))
        refused(p, "missing cutter refuses",
                "names no cutter", release=rel(cutter=None))
        refused(p, "film hash mismatch refuses",
                "film hash mismatch",
                release=rel(film={"sha256": "0" * 64}))
        refused(p, "cold pass on other bytes refuses",
                "cold_pass does not bind",
                release=rel(cold_pass={
                    "verdict": "PASS",
                    "film_sha256": "0" * 64,
                    "by": "Gemini QC"}))
        refused(p, "sample-bound cold pass refuses (64.876s "
                "of 604.587s, E21 audit 2026-12-15)",
                "sample-bound cold pass",
                release=rel(cold_pass={
                    "verdict": "PASS",
                    "film_sha256": p.sha,
                    "reviewed_sha256": "d" * 64,
                    "reviewed_duration_s": 64.876,
                    "by": "Gemini QC"}))
        refused(p, "cold pass without coverage refuses",
                "sample-bound cold pass",
                release=rel(cold_pass={
                    "verdict": "PASS",
                    "film_sha256": p.sha,
                    "by": "Gemini QC"}))
        refused(p, "owner approval on other bytes refuses",
                "owner_view does not bind",
                release=rel(owner_view={
                    "approved": True,
                    "film_sha256": "0" * 64, "by": "Saeed"}))
        refused(p, "cold pass by the cutter refuses",
                "person who cut the film",
                release=rel(cold_pass={
                    "verdict": "PASS",
                    "film_sha256": p.sha, "reviewed_sha256": p.sha, "reviewed_duration_s": 604.587, "by": " Agent "}))
        refused(p, "cold pass by the owner refuses",
                "recorded by the owner",
                release=rel(cold_pass={
                    "verdict": "PASS",
                    "film_sha256": p.sha, "reviewed_sha256": p.sha, "reviewed_duration_s": 604.587, "by": "saeed"}))
        # Verifier item 8: comparison + final cold-review
        # evidence enforced at release, independently of
        # the stage seal. A declared F7 PASS cannot stand
        # in for the missing cold_pass record (derivation
        # overwrites the declaration).
        v = dict(p.verdicts)
        v["stage.f7_final_film_cold_review"] = "PASS"
        refused(p, "declared F7 PASS without cold_pass "
                "refuses", "no cold_pass",
                release=rel(cold_pass=None), verdicts=v)
        # Six-gate: comparison evidence is subordinate
        # claim_binding evidence — INCOMPLETE/FAIL report
        # only; a partial gating document still refuses
        # as a malformed producer document.
        v = dict(p.verdicts)
        v["stage.m1_comparison_evidence"] = "INCOMPLETE"
        rp, vps = p.write(verdicts=v)
        expect("comparison evidence INCOMPLETE releases "
               "ok (advisory)", p.check(rp, vps)["ok"]
               is True)
        v = dict(p.verdicts)
        v["stage.m1_comparison_evidence"] = "FAIL"
        rp, vps = p.write(verdicts=v)
        result = p.check(rp, vps)
        expect("comparison evidence FAIL releases ok "
               "and is reported advisory",
               result["ok"] is True
               and "stage.m1_comparison_evidence"
               in result["advisory_findings"])
        v = dict(p.verdicts)
        del v["stage.m1_comparison_evidence"]
        refused(p, "partial gating document refuses",
                "exactly the twelve gating-producer ids",
                verdicts=v)

        # Duplicate / unknown ids refuse.
        dup = ('{"verdicts": {"validator.claim_value_binding"'
               ': "FAIL", "validator.claim_value_binding": '
               '"PASS"}, "findings": [], "incomplete": [], '
               '"unmapped": []}')
        refused(p, "duplicate verdict key refuses",
                "duplicate", verdict_text=dup)
        v = dict(p.verdicts)
        v["validator.licence_allowlistt"] = "PASS"
        refused(p, "unknown check id refuses",
                "unknown registry id", verdicts=v)
        # Duplicate across two documents refuses.
        rp, vps = p.write()
        try:
            p.check(rp, vps + vps)
            expect("duplicate across documents refuses",
                   False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("duplicate across documents refuses",
                   "duplicate verdict" in str(exc), str(exc))
        # Unmapped finding refuses.
        doc = {**p.binding, "verdicts": p.verdicts,
               "findings": [], "incomplete": [],
               "unmapped": ["gone (focal-face audit)"]}
        refused(p, "unmapped finding refuses",
                "unmapped findings",
                verdict_text=json.dumps(doc))

        # Red-team landed 1: whole-registry NA refuses at
        # the release level; each core NA in turn refuses.
        with tempfile.TemporaryDirectory() as td2:
            p2 = Packet(td2)
            v = {rid: ("PASS" if e.get("disposition")
                       == "carve_out"
                       else "NOT_APPLICABLE")
                 for rid, e in lc.CHECK_REGISTRY.items()}
            refused(p2, "whole-registry NA document refuses",
                    "recomputes INCOMPLETE", verdicts=v)
            for rid in ("preflight.word_sync",
                        "validator.claim_value_binding",
                        "validator.licence_allowlist",
                        "validator.template_contracts"):
                v = dict(p2.verdicts)
                v[rid] = "NOT_APPLICABLE"
                refused(p2, f"{rid} NA refuses",
                        "recomputes INCOMPLETE", verdicts=v)
            # F7 declared NA is superseded by derivation
            # from cold_pass/owner_view (seventh verdict
            # A): the honest packet still releases.
            v = dict(p2.verdicts)
            v["stage.f7_final_film_cold_review"] = \
                "NOT_APPLICABLE"
            rp, vps = p2.write(verdicts=v)
            expect("F7 declared NA superseded by derivation",
                   p2.check(rp, vps)["ok"] is True)
            # A declared final_gates NA is superseded by
            # the re-run on the exact bytes (which judges
            # it PASS here) — the declaration never decides.
            v = dict(p2.verdicts)
            v["final_gates.frame_count"] = "NOT_APPLICABLE"
            rp, vps = p2.write(verdicts=v)
            expect("declared final_gates NA superseded "
                   "by re-run",
                   p2.check(rp, vps)["ok"] is True)
            # Null-id finding beside unmapped: [] refuses
            # (the exact second-verdict document).
            doc = {**p2.binding,
                   "verdicts": {rid: "PASS" for rid in
                                lc.CHECK_REGISTRY},
                   "findings": [{"check_id": None,
                                 "kind": "failure",
                                 "text": "Blocking defect "
                                         "found but "
                                         "untagged"}],
                   "incomplete": [], "unmapped": []}
            refused(p2, "null-id finding refuses",
                    "null or unknown check_id",
                    verdict_text=json.dumps(doc))
            # Incomplete row under a PASS verdict refuses.
            doc = {**p2.binding, "verdicts": p2.verdicts,
                   "findings": [],
                   "incomplete": [{
                       "check_id":
                           "validator.licence_allowlist",
                       "kind": "incomplete",
                       "text": "licence check did not run"}],
                   "unmapped": []}
            refused(p2, "incomplete row under PASS refuses",
                    "findings and verdicts disagree",
                    verdict_text=json.dumps(doc))
            # Finding under a PASS verdict refuses.
            doc = {**p2.binding, "verdicts": p2.verdicts,
                   "findings": [{
                       "check_id":
                           "validator.licence_allowlist",
                       "kind": "failure",
                       "text": "licence defect"}],
                   "incomplete": [], "unmapped": []}
            refused(p2, "finding under PASS refuses",
                    "findings and verdicts disagree",
                    verdict_text=json.dumps(doc))
            # Plain verdict map is unbound declaration.
            refused(p2, "plain verdict map refuses",
                    "binds episode",
                    verdict_text=json.dumps(p2.verdicts))
            doc = {**p2.binding, **p2.verdicts}
            refused(p2, "bound plain map still refuses",
                    "plain verdict map",
                    verdict_text=json.dumps(doc))
            # Binding mismatches refuse.
            for field, bad in (
                    ("episode", 17),
                    ("inputs_sha256", "b" * 64),
                    ("tool_commit", "deadbee")):
                doc = {**p2.binding, field: bad,
                       "verdicts": p2.verdicts,
                       "findings": [], "incomplete": [],
                       "unmapped": []}
                refused(p2, f"binding {field} mismatch "
                        "refuses", "binds",
                        verdict_text=json.dumps(doc))
            # Era deletion family 6: typed owner approval
            # binds every packet; no who-string identity.
            refused(p2, "owner_view without message refuses",
                    "verbatim owner",
                    release=rel(owner_view={
                        "approved": True,
                        "film_sha256": p2.sha, "reviewed_sha256": p2.sha, "reviewed_duration_s": 604.587,
                        "by": "Saeed"}))
            refused(p2, "cold pass by approver refuses",
                    "independent of the approver",
                    release=rel(owner_view={
                        "approved": True,
                        "film_sha256": p2.sha, "reviewed_sha256": p2.sha, "reviewed_duration_s": 604.587,
                        "owner_message": "تاییده",
                        "date": "2026-12-11",
                        "by": "Gemini QC"}))
            e19 = rel(episode=19, owner_view={
                "approved": True, "film_sha256": p2.sha, "reviewed_sha256": p2.sha, "reviewed_duration_s": 604.587,
                "by": "Saeed"})
            probs = rc._release_record_problems(e19, p2.sha)
            expect("agent-typed approval without "
                   "quoted owner message refuses",
                   any("verbatim owner" in x for x in probs),
                   str(probs))
            e19["owner_view"] = {
                "approved": True, "by": "Saeed",
                "film_sha256": p2.sha,
                "owner_message": "تاییده، اسکجول کن",
                "date": "2026-12-11"}
            probs = rc._release_record_problems(e19, p2.sha)
            expect("verbatim owner message + date + "
                   "film hash + matching owner identity passes",
                   probs == [], str(probs))
            e19["owner_view"]["date"] = "soon"
            probs = rc._release_record_problems(e19, p2.sha)
            expect("owner approval without parseable "
                   "date refuses",
                   any("date" in x for x in probs),
                   str(probs))
            # final_gates without file_sha256 refuses.
            rp, vps = p2.write()
            try:
                p2.check(rp, vps,
                         runner=fake_gates(sha=None))
                expect("final_gates no file_sha256 refuses",
                       False, "accepted")
            except rc.ReleaseRefused as exc:
                expect("final_gates no file_sha256 refuses",
                       "no file_sha256" in str(exc),
                       str(exc))
            # No repo/commit refuses outside the test fence.
            rp, vps = p2.write()
            try:
                rc.release_check(
                    rp, p2.film, vps, 18138,
                    audio_master=str(p2.audio),
                    final_gates_runner=fake_gates(
                        sha=p2.sha))
                expect("uncommitted packet refuses", False,
                       "accepted")
            except rc.ReleaseRefused as exc:
                expect("uncommitted packet refuses",
                       "committed packet bytes only"
                       in str(exc), str(exc))

    # Committed-bytes binding: the packet judged is the
    # packet committed.
    with tempfile.TemporaryDirectory() as td:
        p = Packet(td)
        rp, vps = p.write()
        env = ["git", "-C", td]
        subprocess.run(env + ["init", "-q"], check=True)
        subprocess.run(env + ["add", "-A"], check=True)
        subprocess.run(env + ["-c", "user.email=t@t",
                              "-c", "user.name=t",
                              "commit", "-qm", "packet"],
                       check=True)
        commit = subprocess.run(
            env + ["rev-parse", "HEAD"], check=True,
            capture_output=True, text=True).stdout.strip()
        result = p.check(rp, vps, repo=td, commit=commit)
        expect("committed complete packet releases ok",
               result["ok"] is True, str(result))
        # Working-tree edit after the commit refuses.
        v = dict(p.verdicts)
        v["validator.claim_value_binding"] = "FAIL"
        p.write(verdicts=v)
        try:
            p.check(rp, vps, repo=td, commit=commit)
            expect("uncommitted verdict edit refuses",
                   False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("uncommitted verdict edit refuses",
                   "differs from the bytes committed"
                   in str(exc), str(exc))

        # Item 16: the Actions-evidence bypass is
        # DELETED. A fabricated actions_final_gates_
        # evidence document refuses outright — even
        # with a perfect checks line and a local runner
        # that would PASS — and final_gates always
        # re-runs locally on the snapshot.
        def actions_doc(**over):
            doc = {
                **p.binding,
                "kind": "actions_final_gates_evidence",
                "schema": 1,
                "run_id": 48704744687,
                "workflow": "render",
                "conclusion": "success", "exit_code": 0,
                "film_sha256": p.sha,
                "plan_frames": 18138,
                "checks_line": (
                    "checks: frame_count=PASS "
                    "av_parity=PASS silence=PASS black=PASS "
                    "loudness=PASS media=PASS "
                    "sync_offset=PASS eye_framing=PASS"),
            }
            doc.update(over)
            return doc

        def with_actions(doc):
            rp, vps = p.write()
            ap = Path(td) / "actions-evidence.json"
            ap.write_text(json.dumps(doc))
            return rp, vps + [ap]

        for name, doc in (
                ("fabricated Actions final_gates doc "
                 "refuses (bypass deleted)",
                 actions_doc()),
                ("Actions doc with wrong film hash "
                 "refuses", actions_doc(
                     film_sha256="e" * 64))):
            rp, vps = with_actions(doc)
            try:
                p.check(rp, vps)
                expect(name, False, "accepted")
            except rc.ReleaseRefused as exc:
                expect(name,
                       "Actions evidence" in str(exc),
                       str(exc))
        # Recompute proof: without the Actions doc the
        # local re-run decides — a FAIL runner refuses
        # the same packet the fabricated doc claimed
        # PASS for.
        rp, vps = p.write()
        try:
            p.check(rp, vps, runner=fake_gates("FAIL"))
            expect("local re-run recomputes final_gates",
                   False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("local re-run recomputes final_gates",
                   "final_gates core FAIL" in str(exc),
                   str(exc))

        # Round 3: production_line is core licence
        # evidence; its NA refuses like X8.
        v = dict(p.verdicts)
        v["stage.production_line"] = "NOT_APPLICABLE"
        rp, vps = p.write(verdicts=v)
        try:
            p.check(rp, vps)
            expect("core production_line NA refuses",
                   False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("core production_line NA refuses",
                   "licence_record" in str(exc), str(exc))
        v["stage.production_line"] = "PASS"
        v["stage.x8_claim_verification"] = \
            "NOT_APPLICABLE"
        rp, vps = p.write(verdicts=v)
        try:
            p.check(rp, vps)
            expect("core X8 NA refuses", False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("core X8 NA refuses",
                   "claim_binding" in str(exc), str(exc))

        # Producer-record binding: a still_preflight record
        # emitted by an earlier toolchain during the same
        # episode binds by episode + inputs_sha256 with its
        # tool_commit named, not equal (E18 preflight
        # e7853b52 vs release binding). Wrong inputs still
        # refuse; an unnamed toolchain refuses.
        # The preflight record is the only doc carrying the
        # face_overlap verdict (a duplicate across docs still
        # refuses). Face occlusion blocks from E2 (era skip
        # removed 2026-12-25), so the record carries the
        # deciding PASS here; the binding rules are the
        # variable under test.
        rp, vps = p.write(verdicts={
            k: v for k, v in p.verdicts.items()
            if k != "layer.face_overlap"})
        pre = {**p.binding, "tool_commit": "e7853b52",
               "check_verdicts": {
                   "layer.face_overlap": "PASS"},
               "unmapped": [], "findings": [],
               "incomplete": []}

        def seal_pre(doc):
            doc = {k: v for k, v in doc.items()
                   if k != "record_sha256"}
            doc["record_sha256"] = hashlib.sha256(
                (json.dumps(doc, sort_keys=True,
                            ensure_ascii=False, indent=2)
                 + "\n").encode()).hexdigest()
            return doc

        pre = seal_pre(pre)
        pp = Path(td) / "preflight-record.json"
        pp.write_text(json.dumps(pre))
        result = p.check(rp, vps + [pp])
        expect("preflight record earlier toolchain binds",
               result["ok"] is True, str(result))
        for name, over, needle in (
            ("preflight record wrong inputs refuses",
             {"inputs_sha256": "f" * 64}, "inputs_sha256"),
            ("preflight record unnamed toolchain refuses",
             {"tool_commit": ""}, "tool_commit"),
        ):
            bad = dict(pre); bad.update(over)
            pp.write_text(json.dumps(seal_pre(bad)))
            try:
                p.check(rp, vps + [pp])
                expect(name, False, "accepted")
            except rc.ReleaseRefused as exc:
                expect(name, needle in str(exc), str(exc))

        # Item 16: actions_check_render_evidence also
        # refuses — check_render verdicts count only
        # from its origin-bound producer record.
        cr_doc = {
            **p.binding,
            "kind": "actions_check_render_evidence",
            "schema": 1, "run_id": 48704744687,
            "workflow": "render",
            "conclusion": "success",
            "film_sha256": p.sha,
            "log_lines": [
                "CHECK PASS: core sections F/J clean",
                "check_render core sections: "
                "F=PASS J=PASS",
                "check_render outcomes: 0 lines, "
                "0 blocking"],
        }
        rp, vps = p.write()
        vps = [x for x in vps
               if x.name != "check-render.json"]
        cp = Path(td) / "actions-check-render.json"
        cp.write_text(json.dumps(cr_doc))
        try:
            p.check(rp, vps + [cp])
            expect("fabricated Actions check_render doc "
                   "refuses (bypass deleted)",
                   False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("fabricated Actions check_render doc "
                   "refuses (bypass deleted)",
                   "Actions evidence" in str(exc),
                   str(exc))

        # 2026-12-19 bad cases: negative owner message,
        # sample-bound proxy without lineage, owner
        # identity mismatch.
        def rel2(**over):
            import copy
            r = copy.deepcopy(p.release); r.update(over)
            return r
        for name, over, needle in (
            ("negative owner message refuses",
             {"owner_view": {**p.release["owner_view"],
                             "owner_message":
                             "NO — DO NOT PUBLISH"}},
             "not an affirmative"),
            ("owner identity mismatch refuses",
             {"owner_view": {**p.release["owner_view"],
                             "by": "Someone Else"}},
             "must both be present and match"),
            ("sample proxy without lineage refuses",
             {"cold_pass": {**p.release["cold_pass"],
                            "reviewed_sha256": "e" * 64,
                            "review_copy_source_sha256":
                            p.sha}},
             "recorded lineage"),
        ):
            rp, vps = p.write(release=rel2(**over))
            try:
                p.check(rp, vps)
                expect(name, False, "accepted")
            except rc.ReleaseRefused as exc:
                expect(name, needle in str(exc), str(exc))

        # --- six-gate fix round 2 cluster C bad cases ---
        # Item 19: whole-word owner message.
        for msg in ("disapprove", "reject this",
                    "can't publish", "cannot approve",
                    "redo it", "no", "not approved",
                    "eyes broken", "نه", "نشه",
                    "منتشر نکن", "رد می‌کنم",
                    "تایید نیست"):
            probs = rc._release_record_problems(
                rel2(owner_view={
                    **p.release["owner_view"],
                    "owner_message": msg}), p.sha)
            expect(f"owner message {msg!r} refuses",
                   any("not an affirmative" in x
                       for x in probs), str(probs))
        for msg in ("تاییده، اسکجول کن", "yes, publish",
                    "approved", "ok"):
            probs = rc._release_record_problems(
                rel2(owner_view={
                    **p.release["owner_view"],
                    "owner_message": msg}), p.sha)
            expect(f"owner message {msg!r} approves",
                   probs == [], str(probs))
        # Item 18: reviewed_sha256 None, duration/plan.
        probs = rc._release_record_problems(
            rel2(cold_pass={**p.release["cold_pass"],
                            "reviewed_sha256": None}),
            p.sha)
        expect("reviewed_sha256 None refuses "
               "(None == None never coverage)",
               any("not a valid sha256" in x
                   for x in probs), str(probs))
        probs = rc._release_record_problems(
            p.release, p.sha, plan_frames=100)
        expect("film.duration_s vs plan_frames/30 "
               "mismatch refuses",
               any("does not agree with plan_frames" in x
                   for x in probs), str(probs))
        # Item 18: proxy lineage needs the proxy file
        # present hashing to the lineage; with it, the
        # proxy allowance releases.
        proxy = Path(td) / "proxy.mp4"
        # Round 3 L8: proxy duration is probed — the
        # positive control is a real 604.587s proxy file;
        # a 10-byte non-film proxy refuses (below).
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
             "-i", "testsrc=duration=604.587:size=16x16:rate=1",
             "-c:v", "libx264", "-preset", "ultrafast",
             "-pix_fmt", "yuv420p", str(proxy)],
            check=True, capture_output=True)
        proxy_sha = hashlib.sha256(
            proxy.read_bytes()).hexdigest()
        lineage = {
            "source_sha256": p.sha,
            "source_duration_s": 604.587,
            "proxy_sha256": proxy_sha,
            "proxy_duration_s": 604.587,
            "proxy_path": "proxy.mp4",
            "offsets": [[0, 604.587]]}
        cold_proxy = {**p.release["cold_pass"],
                      "reviewed_sha256": proxy_sha,
                      "review_copy_lineage": lineage}
        rp, vps = p.write(release=rel2(
            cold_pass=cold_proxy))
        expect("proxy review with lineage + present "
               "proxy file releases",
               p.check(rp, vps)["ok"] is True)
        # Non-film proxy bytes with typed duration refuse.
        proxy.write_bytes(b"not a film")
        bad_sha = hashlib.sha256(b"not a film").hexdigest()
        bad_cold = {**cold_proxy,
                    "reviewed_sha256": bad_sha,
                    "review_copy_lineage": {
                        **lineage, "proxy_sha256": bad_sha}}
        rp, vps = p.write(release=rel2(cold_pass=bad_cold))
        try:
            p.check(rp, vps)
            expect("non-film proxy refuses (probed)",
                   False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("non-film proxy refuses (probed)",
                   "review copy" in str(exc), str(exc))
        proxy.unlink()
        rp, vps = p.write(release=rel2(
            cold_pass=cold_proxy))
        try:
            p.check(rp, vps)
            expect("proxy lineage without proxy file "
                   "refuses", False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("proxy lineage without proxy file "
                   "refuses",
                   "proxy file present" in str(exc),
                   str(exc))
        # Item 21: BLOCKER ACCEPTED-deferred refuses;
        # lower severity named deferral releases.
        rp, vps = p.write(release=rel2(cold_pass={
            **p.release["cold_pass"],
            "findings": [{
                "id": "F1", "severity": "BLOCKER",
                "disposition": "ACCEPTED",
                "finding": "clipped text"}]}))
        try:
            p.check(rp, vps)
            expect("BLOCKER ACCEPTED-deferred refuses",
                   False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("BLOCKER ACCEPTED-deferred refuses",
                   "ACCEPTED-deferred" in str(exc),
                   str(exc))
        rp, vps = p.write(release=rel2(cold_pass={
            **p.release["cold_pass"],
            "findings": [{
                "id": "F2", "severity": "minor",
                "disposition": "ACCEPTED",
                "finding": "cosmetic"}]}))
        expect("minor ACCEPTED named deferral releases",
               p.check(rp, vps)["ok"] is True)
        # Legacy spelling: named high ACCEPTED with fix
        # evidence re-verified on the current film is
        # FIXED in substance (CodeRabbit 6430690138).
        rp, vps = p.write(release=rel2(cold_pass={
            **p.release["cold_pass"],
            "findings": [{
                "id": "F3", "severity": "high",
                "disposition": "ACCEPTED",
                "fix_evidence": "re-rendered",
                "reverified_film_sha256": p.sha}]}))
        expect("legacy ACCEPTED verified fix releases",
               p.check(rp, vps)["ok"] is True)
        rp, vps = p.write(release=rel2(cold_pass={
            **p.release["cold_pass"],
            "findings": [{
                "id": "F4", "severity": "high",
                "disposition": "ACCEPTED",
                "fix_evidence": "re-rendered"}]}))
        try:
            p.check(rp, vps)
            expect("legacy ACCEPTED unverified refuses",
                   False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("legacy ACCEPTED unverified refuses",
                   "ACCEPTED-deferred" in str(exc),
                   str(exc))
        # Items 17/6: hand-typed verdicts and hashes.
        gating_all = {r: "PASS"
                      for r in lc.GATING_PRODUCER_IDS}
        refused(p, "zero-placeholder gating evidence "
                "refuses", "zero placeholder",
                verdict_text=json.dumps(
                    {**p.binding, "kind": "gating_verdicts",
                     "schema": 1,
                     "evidence": {
                         "state_sha256": "0" * 64,
                         "package_sha256":
                             p.evidence["package_sha256"],
                         "render_inputs_sha256":
                             p.evidence[
                                 "render_inputs_sha256"]},
                     "verdicts": gating_all,
                     "findings": [], "incomplete": [],
                     "unmapped": []}))
        rp, vps = p.write()
        gp = [x for x in vps
              if x.name == "gating-verdicts.json"][0]
        gdoc = json.loads(gp.read_text())
        gdoc["evidence"]["state_sha256"] = "1" * 64
        gp.write_text(json.dumps(gdoc))
        try:
            p.check(rp, vps)
            expect("hand-typed gating evidence hash "
                   "refuses", False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("hand-typed gating evidence hash "
                   "refuses",
                   "matches no committed packet file"
                   in str(exc), str(exc))
        refused(p, "hand-typed validator PASS in "
                "generic doc refuses",
                "declared outside its producer",
                verdict_text=json.dumps(
                    {**p.binding,
                     "verdicts": {
                         "validator.claim_value_binding":
                             "PASS"},
                     "findings": [], "incomplete": [],
                     "unmapped": []}))
        refused(p, "conversion PASS without evidence "
                "block refuses", "judged_sha256",
                verdict_text=json.dumps(
                    {**p.binding,
                     "kind": "conversion_verdicts",
                     "schema": 1,
                     "verdicts": {
                         "stage.x5_exact_quote": "PASS"},
                     "findings": [], "incomplete": [],
                     "unmapped": []}))
        # CodeRabbit 6434664890: conversion input
        # >32 MiB verifies (streamed, not excluded).
        big = Path(td) / "big-source.txt"
        big.write_bytes(b"x" * (33 * 1024 * 1024))
        big_sha = hashlib.sha256(
            big.read_bytes()).hexdigest()
        _agg = hashlib.sha256()
        _agg.update(b"big-source.txt\0")
        _agg.update(big.read_bytes()); _agg.update(b"\0")
        expect("conversion input >32MiB verifies",
               rc._conversion_evidence_problems(
                   {"judged_sha256": _agg.hexdigest(),
                    "judged_inputs": [{
                        "path": "big-source.txt",
                        "sha256": big_sha}]},
                   td, None, None) == [], "excluded")
        big.unlink()
        rp, vps = p.write()
        pp2 = [x for x in vps
               if x.name == "preflight-verdicts.json"][0]
        pdoc = json.loads(pp2.read_text())
        pdoc["check_verdicts"][
            "validator.claim_value_binding"] = "FAIL"
        pp2.write_text(json.dumps(pdoc))
        try:
            p.check(rp, vps)
            expect("tampered preflight record self-hash "
                   "refuses", False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("tampered preflight record self-hash "
                   "refuses",
                   "record_sha256" in str(exc), str(exc))
        # Eye inputs not hash-bound to preflight record.
        rp, vps = p.write()
        (Path(td) / "shotlist.json").write_text(
            '{"shots": [{"shot_id": "OTHER"}]}')
        try:
            p.check(rp, vps)
            expect("eye shotlist hash mismatch vs "
                   "preflight record refuses",
                   False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("eye shotlist hash mismatch vs "
                   "preflight record refuses",
                   "eye_shotlist does not hash" in str(exc),
                   str(exc))
        (Path(td) / "shotlist.json").write_text(
            '{"shots": [{"shot_id": "E18_01"}]}')

    # Render route: every job runs the gate; the inputs hash
    # is compared in every job.
    repo = HERE.parents[2]
    wf_a = (repo / ".github" / "workflows" / "render.yml") \
        .read_text()
    expect("render.yml gate runs in plan+render+join",
           wf_a.count("--verify-inputs inputs") >= 3,
           str(wf_a.count("--verify-inputs inputs")))
    expect("render.yml inputs hash verified in every job",
           wf_a.count("EXPECTED_SHA256") >= 3)

    print()
    if FAILURES:
        print(f"release_check_negative_tests: "
              f"{len(FAILURES)} FAILURES")
        return 1
    print("release_check_negative_tests: ALL PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
