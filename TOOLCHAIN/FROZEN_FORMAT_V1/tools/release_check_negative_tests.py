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
    """Every tier-1/deciding/precondition/carve-out
    member PASS — the honest packet. final_gates
    verdicts are deliberately absent: the re-run
    supplies them."""
    out = {}
    for rid, entry in lc.CHECK_REGISTRY.items():
        if entry["role"] in ("core", "subordinate",
                             "precondition") \
                or entry.get("disposition") == "carve_out" \
                or entry.get("tier") == 1 \
                or (entry["blocks_today"]
                    and not entry.get("disposition")):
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
            "owner_view": {"approved": True,
                           "film_sha256": self.sha,
                           "owner_message": "تاییده، اسکجول کن",
                           "date": "2026-12-11"},
            "final_gates": {
                "plan_frames": 100,
                "audio_master_sha256": hashlib.sha256(
                    b"audio master bytes").hexdigest()},
            # Declared categories: must be IGNORED.
            "categories": {"claim_binding": "PASS"},
        }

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
                 "schema": 2,
                 "evidence": {
                     "state_sha256": "b" * 64,
                     "package_sha256": "c" * 64,
                     "render_inputs_sha256": "d" * 64,
                     "final_package_sha256": "e" * 64},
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
                 "sections": sections}))
            docs.append(crp)
        generic = {r: v for r, v in all_v.items()
                   if r not in lc.GATING_PRODUCER_IDS
                   and r not in lc.CONVERSION_PRODUCER_IDS
                   and r not in lc.CHECK_RENDER_PRODUCER_IDS}
        vp = self.root / "verdicts.json"
        vp.write_text(json.dumps(
            {**self.binding, "verdicts": generic,
             "findings": [], "incomplete": [],
             "unmapped": []}))
        docs.append(vp)
        return rp, docs

    def check(self, rp, vps, runner=None, **kw):
        kw.setdefault("_allow_uncommitted_for_tests", True)
        kw.setdefault("final_package_sha256", "e" * 64)
        return rc.release_check(
            rp, self.film, vps, 100,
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
        # Tiering: check_render is demoted EXCEPT
        # j_single_line_text (tier 1, شورا 2026-12-17) —
        # a declared PASS in a generic document reads
        # INCOMPLETE and REFUSES on the tier-1 member;
        # the demoted members alone would be advisory.
        rp, vps = p.write()
        vps = [x for x in vps
               if x.name != "check-render.json"]
        declared_cr = Path(td) / "declared-cr.json"
        declared_cr.write_text(json.dumps(
            {**p.binding,
             "verdicts": {
                 r: "PASS" for r in
                 lc.CHECK_RENDER_PRODUCER_IDS},
             "findings": [], "incomplete": [],
             "unmapped": []}))
        try:
            result = p.check(rp, vps + [declared_cr])
            refused_ok = False
        except Exception as e:
            refused_ok = ("check_render.j_single_line_text"
                          in str(e))
            result = str(e)
        expect("declared check_render PASS refuses on "
               "tier-1 j_single_line_text (clipped text)",
               refused_ok, str(result))
        # A gating document missing an id is not the
        # producer's output.
        gating = {r: "PASS" for r in lc.GATING_PRODUCER_IDS}
        del gating["stage.record_integrity"]
        refused(p, "partial gating document refuses",
                "schema 2 and exactly the "
                "thirteen gating-producer ids",
                verdict_text=json.dumps(
                    {**p.binding, "kind": "gating_verdicts",
                     "schema": 2,
                     "evidence": {"state_sha256": "b" * 64,
                                  "package_sha256":
                                      "c" * 64,
                                  "render_inputs_sha256":
                                      "d" * 64},
                     "verdicts": gating, "findings": [],
                     "incomplete": [], "unmapped": []}))
        # A gating PASS without its evidence hash refuses.
        gating = {r: "PASS" for r in lc.GATING_PRODUCER_IDS}
        refused(p, "gating PASS without evidence refuses",
                "carries no evidence",
                verdict_text=json.dumps(
                    {**p.binding, "kind": "gating_verdicts",
                     "schema": 2, "evidence": {},
                     "verdicts": gating, "findings": [],
                     "incomplete": [], "unmapped": []}))
        # Wrong binding on the gating document refuses.
        refused(p, "gating document wrong binding refuses",
                "binds episode",
                verdict_text=json.dumps(
                    {**p.binding, "episode": 17,
                     "kind": "gating_verdicts", "schema": 2,
                     "evidence": {"state_sha256": "b" * 64,
                                  "package_sha256":
                                      "c" * 64,
                                  "render_inputs_sha256":
                                      "d" * 64},
                     "verdicts": gating, "findings": [],
                     "incomplete": [], "unmapped": []}))

        # A tier-1 gating INCOMPLETE refuses by name;
        # a demoted gating INCOMPLETE (D12) is reported
        # advisory and releases (tiering 2026-12-16).
        v = dict(p.verdicts)
        v["stage.x8_claim_verification"] = "INCOMPLETE"
        refused(p, "tier-1 gating INCOMPLETE refuses",
                "could not judge this packet", verdicts=v)
        v = dict(p.verdicts)
        v["stage.d12_samples_measurement"] = "INCOMPLETE"
        rp, vps = p.write(verdicts=v)
        result = p.check(rp, vps)
        expect("demoted gating INCOMPLETE releases, "
               "reported advisory",
               result["ok"] is True
               and "stage.d12_samples_measurement"
               in result["advisory_incomplete"],
               str(result))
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

        # Demoted carve-out / precondition FAILs are
        # reported advisory and release (tiering).
        v = dict(p.verdicts)
        v["stage.a4_proof_narration"] = "FAIL"
        v["validator.episode_identity"] = "FAIL"
        v["validator.motion_checklist"] = "FAIL"
        rp, vps = p.write(verdicts=v)
        result = p.check(rp, vps)
        expect("demoted carve-out/precondition/motion "
               "FAILs release, reported advisory",
               result["ok"] is True
               and {"stage.a4_proof_narration",
                    "validator.episode_identity",
                    "validator.motion_checklist"}
               <= set(result["advisory_findings"]),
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
                   "final_gates FAIL" in str(exc), str(exc))

        # Deliberate demoted bad case: loudness FAIL
        # (final_gates exits 1) releases, reported
        # advisory; tier-1 caption FAIL refuses.
        def loudness_runner(snapshot, plan_frames,
                            audio_master=None, spec=None):
            verdicts = {rid: "PASS"
                        for rid in rc.FINAL_GATES_IDS}
            verdicts["final_gates.loudness"] = "FAIL"
            verdicts["final_gates.av_parity"] = "FAIL"
            return {"verdicts": verdicts, "exit_code": 1,
                    "file_sha256": p.sha, "output": ""}
        rp, vps = p.write()
        result = p.check(rp, vps, runner=loudness_runner)
        expect("demoted loudness/av_parity FAIL releases "
               "despite final_gates exit 1, reported",
               result["ok"] is True
               and {"final_gates.loudness",
                    "final_gates.av_parity"}
               <= set(result["advisory_findings"]),
               str(result))
        # Omitted demoted final gates read INCOMPLETE,
        # reported advisory, never silent/blocking.
        def omitted_runner(snapshot, plan_frames,
                           audio_master=None, spec=None):
            verdicts = {rid: "PASS"
                        for rid in rc.FINAL_GATES_IDS
                        if rid not in (
                            "final_gates.loudness",
                            "final_gates.av_parity")}
            return {"verdicts": verdicts, "exit_code": 0,
                    "file_sha256": p.sha, "output": ""}
        rp, vps = p.write()
        result = p.check(rp, vps, runner=omitted_runner)
        expect("omitted demoted gates release, reported "
               "advisory INCOMPLETE",
               result["ok"] is True
               and {"final_gates.loudness",
                    "final_gates.av_parity"}
               <= set(result["advisory_incomplete"])
               and result["final_gates"][
                   "final_gates.loudness"]
               == "INCOMPLETE",
               str(result))
        # Review 8: an interrupted final_gates run is
        # never excused by advisory evidence. Omitted
        # demoted gates (read INCOMPLETE) with exit 1
        # refuse — only a demoted FAIL the child itself
        # emitted explains that exit — and an abnormal
        # exit refuses even beside a demoted FAIL.
        def interrupted_runner(snapshot, plan_frames,
                               audio_master=None,
                               spec=None):
            verdicts = {rid: "PASS"
                        for rid in rc.FINAL_GATES_IDS
                        if rid not in (
                            "final_gates.loudness",
                            "final_gates.av_parity")}
            return {"verdicts": verdicts, "exit_code": 1,
                    "file_sha256": p.sha, "output": ""}
        rp, vps = p.write()
        try:
            p.check(rp, vps, runner=interrupted_runner)
            expect("exit 1 beside only demoted "
                   "INCOMPLETE refuses", False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("exit 1 beside only demoted "
                   "INCOMPLETE refuses",
                   "final_gates FAIL" in str(exc),
                   str(exc))
        def abnormal_runner(snapshot, plan_frames,
                            audio_master=None, spec=None):
            verdicts = {rid: "PASS"
                        for rid in rc.FINAL_GATES_IDS}
            verdicts["final_gates.loudness"] = "FAIL"
            return {"verdicts": verdicts, "exit_code": 2,
                    "file_sha256": p.sha, "output": ""}
        rp, vps = p.write()
        try:
            p.check(rp, vps, runner=abnormal_runner)
            expect("abnormal final_gates exit refuses "
                   "beside demoted FAIL", False,
                   "accepted")
        except rc.ReleaseRefused as exc:
            expect("abnormal final_gates exit refuses "
                   "beside demoted FAIL",
                   "final_gates FAIL" in str(exc),
                   str(exc))
        # Schema-1 twelve-id gating document (pre-
        # tiering packet): consumed for its twelve, the
        # absent tier-1 caption verdict refuses by name
        # with the regeneration migration, never a
        # whole-packet schema rejection or a pass.
        v = dict(p.verdicts)
        del v["upload.caption_binding"]
        rp, vps = p.write(verdicts=v)
        gp = [x for x in vps
              if x.name == "gating-verdicts.json"][0]
        gdoc = json.loads(gp.read_text())
        gdoc["schema"] = 1
        gp.write_text(json.dumps(gdoc))
        try:
            p.check(rp, vps)
            expect("legacy schema-1 gating document "
                   "refuses on absent caption verdict",
                   False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("legacy schema-1 gating document "
                   "refuses on absent caption verdict",
                   "upload.caption_binding recomputes "
                   "INCOMPLETE" in str(exc)
                   and "regenerate the gating document"
                   in str(exc)
                   and "not the producer's output"
                   not in str(exc), str(exc))
        # Same-seal: caption PASS judged a different
        # final_package seal than the one being
        # released refuses; unnamed seal refuses too.
        rp, vps = p.write()
        try:
            p.check(rp, vps,
                    final_package_sha256="9" * 64)
            expect("caption PASS on a replaced seal "
                   "refuses", False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("caption PASS on a replaced seal "
                   "refuses",
                   "not the seal being released"
                   in str(exc), str(exc))
        try:
            p.check(rp, vps, final_package_sha256=None)
            expect("caption PASS with unnamed seal "
                   "refuses", False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("caption PASS with unnamed seal "
                   "refuses",
                   "not bound to the seal being "
                   "released" in str(exc), str(exc))
        # Standalone CLI (CodeRabbit PR #6 review 4):
        # --final-package-sha256 is no longer required
        # at parse time; --state supplies the digest
        # from the state record, and a flag that
        # disagrees with the record refuses before
        # any recompute.
        state_path = p.root / "episode-state.json"
        state_path.write_text(json.dumps({"stages": {
            "final_package": {"sha256": "e" * 64}}}))
        cli = ["--release", "r.json", "--film", "f.mp4",
               "--verdicts", "v.json",
               "--plan-frames", "1",
               "--audio-master", "a.wav",
               "--repo", ".", "--commit", "abc"]
        # Capturing double: assert the digest main()
        # actually passes, not just its exit code
        # (CodeRabbit PR #6 review 5).
        seen = {}
        real_release_check = rc.release_check
        def capturing_double(*a, **kw):
            seen.update(kw)
            return {"ok": True}
        rc.release_check = capturing_double
        try:
            code = rc.main(cli + [
                "--state", str(state_path)])
            expect("standalone CLI: --state supplies "
                   "the digest (no parse refusal)",
                   code == 0
                   and seen.get("final_package_sha256")
                   == "e" * 64,
                   f"exit {code}, seen {seen}")
            seen.clear()
            code = rc.main(cli + [
                "--state", str(state_path),
                "--final-package-sha256", "9" * 64])
            expect("standalone CLI: flag/state digest "
                   "disagreement refuses before "
                   "recompute",
                   code == 1 and not seen,
                   f"exit {code}, seen {seen}")
        except SystemExit as exc:
            expect("standalone CLI: --state supplies "
                   "the digest (no parse refusal)",
                   False, f"SystemExit {exc.code}")
        finally:
            rc.release_check = real_release_check
        v = dict(p.verdicts)
        v["upload.caption_binding"] = "FAIL"
        refused(p, "tier-1 caption FAIL refuses",
                "word_sync recomputes FAIL", verdicts=v)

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
                   "no verdict for final_gates.media"
                   in str(exc)
                   and "sync_offset needs" not in str(exc),
                   str(exc))
        rp, vps = p.write()
        try:
            p.check(rp, vps, runner=synthetic_runner(
                "PASS", drop=("sync_offset",)))
            expect("missing sync_offset refuses", False,
                   "accepted")
        except rc.ReleaseRefused as exc:
            expect("missing sync_offset refuses naming "
                   "--audio-master",
                   "sync_offset needs --audio-master"
                   in str(exc), str(exc))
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
                p.film, 100, audio_master=str(p.audio))
        finally:
            rc.subprocess.run = real_run
        expect("run_final_gates passes --audio-master "
               "through to final_gates",
               captured["cmd"][-2:] == ["--audio-master",
                                        str(p.audio)]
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
        # Comparison evidence is demoted at release
        # (tiering): INCOMPLETE/FAIL reported advisory,
        # releases; a gating document missing the id
        # still refuses as malformed producer shape.
        for verdict in ("INCOMPLETE", "FAIL"):
            v = dict(p.verdicts)
            v["stage.m1_comparison_evidence"] = verdict
            rp, vps = p.write(verdicts=v)
            result = p.check(rp, vps)
            expect(f"demoted comparison {verdict} "
                   "releases, reported advisory",
                   result["ok"] is True
                   and "stage.m1_comparison_evidence" in
                   result["advisory_incomplete"
                          if verdict == "INCOMPLETE"
                          else "advisory_findings"],
                   str(result))
        v = dict(p.verdicts)
        del v["stage.m1_comparison_evidence"]
        refused(p, "comparison evidence absent refuses",
                "exactly the thirteen gating-producer ids",
                verdicts=v)
        # A declared tier-1 caption PASS refuses: only
        # the gating producer's document is evidence.
        refused(p, "declared tier-1 caption PASS refuses",
                "upload.caption_binding PASS was "
                "declared outside its producer",
                verdict_text=json.dumps(
                    {**p.binding,
                     "verdicts": {
                         "upload.caption_binding": "PASS"},
                     "findings": [], "incomplete": [],
                     "unmapped": []}))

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
                    "NOT_APPLICABLE refused", verdicts=v)
            for rid in ("preflight.word_sync",
                        "validator.claim_value_binding",
                        "validator.licence_allowlist",
                        "upload.caption_binding"):
                v = dict(p2.verdicts)
                v[rid] = "NOT_APPLICABLE"
                refused(p2, f"{rid} NA refuses",
                        "NOT_APPLICABLE refused", verdicts=v)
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
                "approved": True, "film_sha256": p2.sha, "reviewed_sha256": p2.sha, "reviewed_duration_s": 604.587,
                "owner_message": "تاییده، اسکجول کن",
                "date": "2026-12-11"}
            probs = rc._release_record_problems(e19, p2.sha)
            expect("verbatim owner message + date + "
                   "film hash passes with no who-string",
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
                    rp, p2.film, vps, 100,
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
        subprocess.run(env + ["add", "release.json",
                              "verdicts.json",
                              "gating-verdicts.json",
                              "conversion-verdicts.json",
                              "check-render.json"],
                       check=True)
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

        # Actions final_gates evidence (owner ruling
        # 2026-12-11): the render run's verbatim checks
        # line, bound to the film hash, releases WITHOUT
        # the local whole-frame re-run — the runner here
        # raises if touched. A legacy flash=ADVISORY-FAIL
        # pair is accepted-and-dropped and does not block.
        def no_local_decode(snapshot, plan_frames,
                            audio_master=None, spec=None):
            raise AssertionError(
                "local final_gates re-run must not run "
                "when Actions evidence is bound")

        def actions_doc(**over):
            doc = {
                **p.binding,
                "kind": "actions_final_gates_evidence",
                "schema": 1,
                "run_id": 48704744687,
                "workflow": "render",
                "conclusion": "success",
                "film_sha256": p.sha,
                "plan_frames": 100,
                "checks_line": (
                    "checks: frame_count=PASS "
                    "av_parity=PASS silence=PASS black=PASS "
                    "loudness=PASS media=PASS "
                    "flash=ADVISORY-FAIL sync_offset=PASS eye_framing=PASS"),
            }
            doc.update(over)
            return doc

        def with_actions(doc):
            rp, vps = p.write()
            ap = Path(td) / "actions-evidence.json"
            ap.write_text(json.dumps(doc))
            return rp, vps + [ap]

        rp, vps = with_actions(actions_doc())
        result = p.check(rp, vps, runner=no_local_decode)
        expect("actions evidence releases, no local decode",
               result["ok"] is True
               and result["final_gates_source"]
               == "github-actions run 48704744687",
               str(result))
        for name, over, needle in (
            ("actions evidence wrong film hash refuses",
             {"film_sha256": "e" * 64},
             "not the snapshot"),
            ("actions evidence missing check refuses",
             {"checks_line": "checks: frame_count=PASS"},
             "produced no verdict"),
            ("actions evidence without run id refuses",
             {"run_id": None}, "run_id"),
            ("actions evidence failed run refuses",
             {"conclusion": "failure"}, "not success"),
            ("actions evidence deciding FAIL refuses",
             {"checks_line": (
                 "checks: frame_count=PASS av_parity=PASS "
                 "silence=FAIL black=PASS loudness=PASS "
                 "media=PASS flash=PASS sync_offset=PASS eye_framing=PASS")},
             "final_gates FAIL"),
            ("actions evidence wrong plan_frames refuses",
             {"plan_frames": 99}, "plan_frames"),
            ("actions evidence wrong binding refuses",
             {"episode": 17}, "binds episode"),
        ):
            rp, vps = with_actions(actions_doc(**over))
            try:
                p.check(rp, vps, runner=no_local_decode)
                expect(name, False, "accepted")
            except rc.ReleaseRefused as exc:
                expect(name, needle in str(exc), str(exc))

        # Family 6: production_line / X8
        # NOT_APPLICABLE has no grandfather entry and
        # refuses release.
        v = dict(p.verdicts)
        v["stage.production_line"] = "NOT_APPLICABLE"
        v["stage.x8_claim_verification"] = \
            "NOT_APPLICABLE"
        rp, vps = p.write(verdicts=v)
        try:
            p.check(rp, vps)
            expect("carve-out NA refuses", False, "accepted")
        except rc.ReleaseRefused as exc:
            expect("carve-out NA refuses",
                   "NOT_APPLICABLE" in str(exc), str(exc))

        # Producer-record binding: a still_preflight record
        # emitted by an earlier toolchain during the same
        # episode binds by episode + inputs_sha256 with its
        # tool_commit named, not equal (E18 preflight
        # e7853b52 vs release binding). Wrong inputs still
        # refuse; an unnamed toolchain refuses.
        # E18 shape: face_overlap was advisory then, so no
        # deciding verdict doc carries it — the preflight
        # record's FAIL is its only verdict (from E21 it
        # blocks and rides as a deciding PASS/FAIL; a
        # duplicate across docs still refuses).
        rp, vps = p.write(verdicts={
            k: v for k, v in p.verdicts.items()
            if k != "layer.face_overlap"})
        pre = {**p.binding, "tool_commit": "e7853b52",
               "check_verdicts": {
                   "layer.face_overlap": "FAIL"},
               "unmapped": [], "findings": [],
               "incomplete": []}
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
            pp.write_text(json.dumps(bad))
            try:
                p.check(rp, vps + [pp])
                expect(name, False, "accepted")
            except rc.ReleaseRefused as exc:
                expect(name, needle in str(exc), str(exc))

        # Actions check_render evidence: the render join's
        # verbatim summary lines replace the deleted
        # outcomes file; missing zero-blocking proof or a
        # wrong film hash refuses.
        def cr_doc(**over):
            doc = {
                **p.binding,
                "kind": "actions_check_render_evidence",
                "schema": 1, "run_id": 48704744687,
                "workflow": "render",
                "conclusion": "success",
                "film_sha256": p.sha,
                "log_lines": [
                    "CHECK PASS: appearance audit clean "
                    "(manifest + probe)",
                    "check_render outcomes: 0 lines, "
                    "0 blocking (exit 0 superseded by the "
                    "outcomes file where they disagree)",
                ],
            }
            doc.update(over)
            return doc

        rp, vps = p.write()
        vps = [x for x in vps
               if x.name != "check-render.json"]
        cp = Path(td) / "actions-check-render.json"
        cp.write_text(json.dumps(cr_doc()))
        result = p.check(rp, vps + [cp])
        expect("actions check_render evidence releases",
               result["ok"] is True, str(result))
        for name, over, needle in (
            ("check_render evidence no zero-blocking "
             "refuses",
             {"log_lines": ["CHECK PASS: clean"]},
             "zero blocking"),
            ("check_render evidence wrong film refuses",
             {"film_sha256": "e" * 64}, "not the snapshot"),
        ):
            cp.write_text(json.dumps(cr_doc(**over)))
            try:
                p.check(rp, vps + [cp])
                expect(name, False, "accepted")
            except rc.ReleaseRefused as exc:
                expect(name, needle in str(exc), str(exc))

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
