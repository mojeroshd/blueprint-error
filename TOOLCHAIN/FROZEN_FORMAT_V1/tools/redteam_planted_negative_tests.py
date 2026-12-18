#!/usr/bin/env python3
"""Planted red-team tests 1,2,3,5 (Opus 2026-12-18).

1. Publish gate: hand-typed Studio/upload JSON with null
   thumbnail binding must refuse from E22.
2. Seal key: TAL_SEAL_HMAC_KEY_FILE substitution without
   the test sentinel must not let a forged record verify.
3. Text triage: empty/wrong-hash triage declaration and a
   null/empty stills sample must not pass as scanned.
5. Episode downgrade: a packet in an e22 directory whose
   record declares e20 (or omits episode) must refuse /
   key to 22, never to the declared lower era.
6. Text lock (external audit 2026-12-18): a narrated
   number changed without a ledger update — and two
   claims' years swapped, each figure/year individually
   accounted — must fail the X8 claim verification.
7. Licence (external audit 2026-12-18): a referenced
   pool asset with its licence (or provenance) removed
   must fail the scene_sample checklist producer.
Exit 0 when every expectation holds.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
sys.path.insert(
    0, str(TOOLS.parents[1] / "SYSTEM" / "scripts" / "python"))

import episode_state as es  # noqa: E402
import final_gates as fg  # noqa: E402
import seal_key  # noqa: E402
import unexpected_text_scan as uts  # noqa: E402

SHA = "a" * 64
SHA2 = "b" * 64


def main():
    fails = []

    def expect(name, cond, detail=""):
        print(f"{'PASS' if cond else 'FAIL'}: {name}"
              + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            fails.append(name)

    entry = {"sha256": SHA, "checks": {}}
    # 1a publish_scheduled thumbnail null (E22)
    doc = {"kind": "youtube_upload_record", "video_id": "x",
           "video_sha256": SHA, "checked_sha256": SHA,
           "privacyStatus": "private",
           "captions_sha256": SHA2,
           "thumbnail_sha256": None,
           "captions_cue_count": None}
    p = es._producer_problems(
        "publish_scheduled",
        [("upload.json", json.dumps(doc).encode())],
        entry, None, 22, None)
    expect("1a publish thumbnail null refused E22", bool(p), str(p))
    doc["thumbnail_sha256"] = SHA2
    doc["captions_cue_count"] = 10
    p = es._producer_problems(
        "publish_scheduled",
        [("upload.json", json.dumps(doc).encode())],
        entry, None, 22, None)
    expect("1a publish bound thumbnail passes", not p, str(p))

    # 1b studio_order thumbnail null/absent (E22)
    doc = {"kind": "youtube_studio_readback", "video_id": "x",
           "title": "T",
           "channel_id": "UC60bHFNe0g4hlUEC1dyTdog",
           "duration_seconds": 600,
           "privacyStatus": "private",
           "captions": [{"language": "en", "trackKind": "standard"}],
           "thumbnails": {"default": {"url": "u"}},
           "served_thumbnail_sha256": None,
           "thumbnail_identity": None}
    p = es._producer_problems(
        "studio_order",
        [("studio.json", json.dumps(doc).encode())],
        entry, None, 22, None)
    expect("1b studio thumbnail null refused E22", bool(p), str(p))
    doc["served_thumbnail_sha256"] = SHA2
    doc["bound_thumbnail_sha256"] = SHA2
    doc["thumbnail_identity"] = {"verdict": "pass",
                                 "psnr_db": 40.0,
                                 "ahash_hamming": 0}
    doc["problems"] = []
    p = es._producer_problems(
        "studio_order",
        [("studio.json", json.dumps(doc).encode())],
        entry, None, 22, None)
    expect("1b studio bound thumbnail passes", not p, str(p))

    # 2 seal key env substitution without sentinel
    with tempfile.TemporaryDirectory() as td:
        forged_key = Path(td) / "forged-key.txt"
        forged_key.write_text("attacker-key\n")
        old = {k: os.environ.get(k) for k in
               ("TAL_SEAL_HMAC_KEY_FILE",
                "EPISODE_STATE_TEST_SENTINEL")}
        try:
            os.environ["TAL_SEAL_HMAC_KEY_FILE"] = str(forged_key)
            os.environ.pop("EPISODE_STATE_TEST_SENTINEL", None)
            expect("2 env override ignored w/o sentinel",
                   seal_key.key_path()
                   == seal_key.DEFAULT_KEY_PATH,
                   str(seal_key.key_path()))
            # with sentinel (test suites) override honoured
            os.environ["EPISODE_STATE_TEST_SENTINEL"] = "1"
            expect("2 env override honoured with sentinel",
                   seal_key.key_path() == forged_key)
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    # 3a empty triage declaration with flags
    flags = [{"shot_id": "S1", "word": "HOUSEKEEPING"}]
    status, _ = uts.triage_verdict(
        flags, {"film_sha256": SHA, "entries": []}, SHA)
    expect("3a empty triage entries blocked",
           status == "blocked", status)
    # 3b supplied triage bound to wrong film, zero flags:
    # a declaration for another film is not 'triaged'
    status, _ = uts.triage_verdict(
        [], {"film_sha256": SHA2, "entries": []}, SHA)
    expect("3b wrong-hash triage blocked at zero flags",
           status == "blocked", status)
    # 3c final_gates: scan declaring 0 shots scanned,
    # 0 flags, exit 0 must not PASS
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        (tmp / "manifest.json").write_text(json.dumps(
            {"shots": [{"shot_id": f"S{i:02d}"}
                       for i in range(12)]}))
        (tmp / "shotlist.json").write_text("{}")
        (tmp / "pool.json").write_text("{}")
        stills = tmp / "stills"
        stills.mkdir()
        for i in range(12):
            (stills / f"S{i:02d}.png").write_bytes(b"png")

        class A:
            pass
        args = A()
        args.narration_stem = None
        args.bed_stem = None
        args.text_scan_manifest = str(tmp / "manifest.json")
        args.text_scan_shotlist = str(tmp / "shotlist.json")
        args.text_scan_pool = str(tmp / "pool.json")
        args.text_scan_stills_dir = str(stills)
        args.text_scan_max_stills = None
        args.text_scan_triage = None
        results = fg.run_advisory_checks(
            args, "spec.json",
            runner=lambda cmd: (0, "unexpected-text scan: "
                                "0 shots scanned, 0 undeclared "
                                "words flagged\n"))
        expect("3c zero-scanned sample not PASS",
               results[1]["verdict"] != "PASS",
               str(results[1]))
        # 3d sample covering fewer shots than sampled
        # (null/empty stills silently dropped) not PASS
        results = fg.run_advisory_checks(
            args, "spec.json",
            runner=lambda cmd: (0, "unexpected-text scan: "
                                "1 shots scanned, 0 undeclared "
                                "words flagged\n"))
        expect("3d under-covered sample not PASS",
               results[1]["verdict"] != "PASS",
               str(results[1]))

    # 5 episode downgrade: e22 packet dir, record says e20
    with tempfile.TemporaryDirectory() as td:
        packet = Path(td) / "e22-gold-revaluation"
        packet.mkdir()
        record = {"episode": "e20-volcker", "stages": {}}
        ent = {"line_checklist": {}}
        problems = es._line_checklist_errors(
            "topic", ent, base=packet,
            record_path=packet / "state.json",
            ep_num=None, record=record)
        expect("5 declared e20 in e22 packet refused",
               any("downgrade" in p or "mismatch" in p
                   or "episode" in p and "22" in p
                   for p in problems),
               str(problems[:3]))
        # omitted episode keys to packet dir (22), and the
        # checklist items are the E22 set / no unknown-ep
        record2 = {"stages": {}}
        problems2 = es._line_checklist_errors(
            "topic", ent, base=packet,
            record_path=packet / "state.json",
            ep_num=None, record=record2)
        expect("5 omitted episode keys to packet e22",
               not any("episode number unknown" in p
                       for p in problems2),
               str(problems2[:3]))

    # --- AWS Quick review round (PR11 follow-up) ---
    # 1c consistent thumbnail forgery: publish+studio agree
    # on a fake hash that is not the packet thumbnail bytes
    with tempfile.TemporaryDirectory() as td:
        packet = Path(td) / "e22-gold-revaluation"
        packet.mkdir()
        (packet / "thumb.jpg").write_bytes(b"real-thumb")
        import hashlib as _h
        real_sha = _h.sha256(b"real-thumb").hexdigest()
        record = {"episode": "e22-gold-revaluation",
                  "stages": {"comparison": {"line_checklist": {
                      "thumbnail": {"status": "done",
                          "evidence": {"artifact": "thumb.jpg",
                                       "sha256": real_sha}}}}}}
        ent = {"line_checklist": {
            "owner_viewing_approval": {"status": "waived",
                                       "register": "x"},
            "publish_scheduled": {"status": "done", "evidence": {
                "artifact": "upload.json", "sha256": SHA}},
            "studio_order": {"status": "done", "evidence": {
                "artifact": "studio.json", "sha256": SHA2}}}}
        (packet / "upload.json").write_text(json.dumps(
            {"kind": "youtube_upload_record", "video_id": "x",
             "video_sha256": SHA, "checked_sha256": SHA,
             "privacyStatus": "private",
             "captions_sha256": SHA2,
             "thumbnail_sha256": SHA2,
             "captions_cue_count": 10}))
        # fix evidence hashes to real file hashes
        for item, fn in (("publish_scheduled", "upload.json"),):
            ent["line_checklist"][item]["evidence"]["sha256"] = \
                _h.sha256((packet / fn).read_bytes()).hexdigest()
        (packet / "studio.json").write_text(json.dumps(
            {"kind": "youtube_studio_readback", "video_id": "x",
             "title": "T",
             "channel_id": "UC60bHFNe0g4hlUEC1dyTdog",
             "duration_seconds": 600,
             "privacyStatus": "private",
             "captions": [{"language": "en",
                           "trackKind": "standard"}],
             "thumbnails": {"default": {"url": "u"}},
             "problems": [],
             "served_thumbnail_sha256": SHA2,
             "bound_thumbnail_sha256": SHA2,
             "thumbnail_identity": {"verdict": "pass",
                                    "psnr_db": 40.0,
                                    "ahash_hamming": 0}}))
        ent["line_checklist"]["studio_order"]["evidence"]["sha256"] = \
            _h.sha256((packet / "studio.json").read_bytes()).hexdigest()
        problems = es._line_checklist_errors(
            "final_package", ent, base=packet,
            record_path=packet / "state.json",
            ep_num=22, record=record)
        expect("1c consistent fake thumbnail hash refused",
               any("thumbnail" in p for p in problems),
               str(problems[:4]))
        # type confusion: identity metrics as strings
        doc = {"kind": "youtube_studio_readback", "video_id": "x",
               "title": "T",
               "channel_id": "UC60bHFNe0g4hlUEC1dyTdog",
               "duration_seconds": 600,
               "privacyStatus": "private",
               "captions": [{"language": "en",
                             "trackKind": "standard"}],
               "thumbnails": {"default": {"url": "u"}},
               "problems": [],
               "served_thumbnail_sha256": SHA2,
               "bound_thumbnail_sha256": SHA2,
               "thumbnail_identity": {"verdict": "pass",
                                      "psnr_db": "high",
                                      "ahash_hamming": True}}
        p = es._producer_problems(
            "studio_order",
            [("studio.json", json.dumps(doc).encode())],
            entry, None, 22, None)
        expect("1d studio type confusion refused", bool(p), str(p))

    # 3e sample shrink: max_stills=1 over 12-shot manifest
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        (tmp / "manifest.json").write_text(json.dumps(
            {"shots": [{"shot_id": f"S{i:02d}", "template": "PhotoCard",
                        "elements": []} for i in range(12)]}))
        (tmp / "shotlist.json").write_text(json.dumps(
            {"shots": [{"shot_id": f"S{i:02d}",
                        "template": "PhotoCard"}
                       for i in range(12)]}))
        (tmp / "pool.json").write_text(json.dumps({"assets": {}}))
        stills = tmp / "stills"; stills.mkdir()
        for i in range(12):
            (stills / f"S{i:02d}.png").write_bytes(b"png")
        class A: pass
        args = A()
        args.narration_stem = None; args.bed_stem = None
        args.text_scan_manifest = str(tmp / "manifest.json")
        args.text_scan_shotlist = str(tmp / "shotlist.json")
        args.text_scan_pool = str(tmp / "pool.json")
        args.text_scan_stills_dir = str(stills)
        args.text_scan_triage = None
        for bad_max in (1, "12", True):
            args.text_scan_max_stills = bad_max
            results = fg.run_advisory_checks(
                args, "spec.json",
                runner=lambda cmd: (0, "unexpected-text scan: "
                    "12 shots scanned, 0 document shots skipped, "
                    "0 undeclared words flagged\n"))
            expect(f"3e sample shrink max={bad_max!r} not PASS",
                   results[1]["verdict"] != "PASS",
                   str(results[1]))
        # 3f self-declared counts: stdout claims 12 scanned
        # but the scan report (if any) does not cover sample
        args.text_scan_max_stills = 12
        results = fg.run_advisory_checks(
            args, "spec.json",
            runner=lambda cmd: (0, "unexpected-text scan: "
                "12 shots scanned, 0 document shots skipped, "
                "0 undeclared words flagged\n"))
        expect("3f stdout-only counts not PASS",
               results[1]["verdict"] != "PASS", str(results[1]))

    # 3g manifest relabel: shotlist says DocPage, manifest
    # (rendered truth) says PhotoCard -> must not skip
    import subprocess as _sp
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        (tmp / "manifest.json").write_text(json.dumps({"shots": [
            {"shot_id": "S1", "template": "PhotoCard",
             "elements": []}]}))
        (tmp / "shotlist.json").write_text(json.dumps({"shots": [
            {"shot_id": "S1", "template": "DocPage",
             "asset_id": "a1"}]}))
        (tmp / "pool.json").write_text(json.dumps({"assets": {
            "a1": {"content_class": "document"}}}))
        (tmp / "map.json").write_text(json.dumps(
            {"S1": [str(tmp / "S1.png")]}))
        (tmp / "S1.png").write_bytes(b"not a png")
        r = _sp.run([sys.executable, "-B",
                     str(TOOLS / "unexpected_text_scan.py"),
                     "--manifest", str(tmp / "manifest.json"),
                     "--shotlist", str(tmp / "shotlist.json"),
                     "--pool", str(tmp / "pool.json"),
                     "--stills-map", str(tmp / "map.json")],
                    capture_output=True, text=True)
        expect("3g relabelled DocPage not skipped clean",
               r.returncode != 0, r.stdout + r.stderr)
        # 3h type confusion inputs must fail closed, no traceback
        (tmp / "manifest.json").write_text(json.dumps(
            {"shots": {"S1": {}}}))
        r = _sp.run([sys.executable, "-B",
                     str(TOOLS / "unexpected_text_scan.py"),
                     "--manifest", str(tmp / "manifest.json"),
                     "--shotlist", str(tmp / "shotlist.json"),
                     "--pool", str(tmp / "pool.json"),
                     "--stills-map", str(tmp / "map.json")],
                    capture_output=True, text=True)
        expect("3h malformed manifest fails closed",
               r.returncode != 0 and "Traceback" not in r.stderr,
               r.stdout + r.stderr)
    status, _ = uts.triage_verdict(
        flags, {"film_sha256": SHA, "entries": [
            {"shot_id": 1, "word": 2,
             "classification": "period-signage",
             "reason": "x"}]}, SHA)
    expect("3i triage type confusion blocked",
           status == "blocked", status)

    # 5b nested record_path: e22/build/state.json, declares e20
    with tempfile.TemporaryDirectory() as td:
        packet = Path(td) / "e22-gold-revaluation"
        (packet / "build").mkdir(parents=True)
        record = {"episode": "e20-volcker", "stages": {}}
        problems = es._line_checklist_errors(
            "topic", {"line_checklist": {}}, base=packet,
            record_path=packet / "build" / "state.json",
            ep_num=None, record=record)
        expect("5b nested e22 packet declared e20 refused",
               any("downgrade" in p or "mismatch" in p
                   for p in problems), str(problems[:3]))
        # 5c renamed canonical packet dir
        packet2 = (Path(td) / "docs" / "ledger" / "task"
                   / "gold-revaluation")
        packet2.mkdir(parents=True)
        problems = es._line_checklist_errors(
            "topic", {"line_checklist": {}}, base=packet2,
            record_path=packet2 / "state.json",
            ep_num=None, record=record)
        expect("5c renamed packet identity refused",
               any("identity" in p or "unknown" in p
                   for p in problems), str(problems[:3]))
        # 5d omitted record_path on seal assembly
        problems = es.stage_check_errors(
            record, "topic", {"line_checklist": {}},
            base=packet, record_path=None)
        expect("5d omitted record_path refused at seal",
               any("identity" in p or "record_path" in p
                   for p in problems), str(problems[:3]))


    # 6 text lock: changed narrated number / swapped years
    import hashlib as _h6
    def _sha6(b):
        return _h6.sha256(b).hexdigest()

    def _text_lock_errors(td, narration):
        packet = Path(td) / "e22-gold-revaluation"
        packet.mkdir(parents=True)

        def write(name, data):
            if isinstance(data, (dict, list)):
                data = json.dumps(data).encode()
            elif isinstance(data, str):
                data = data.encode()
            (packet / name).write_bytes(data)
            return {"artifact": name, "sha256": _sha6(data)}

        narr = write("narration.md", narration)
        ledger = write(
            "claim-ledger.csv",
            'claim_id,claim,source,status\n'
            'C01,"63 million in 1778",'
            '"https://www.loc.gov/item/123/",verified\n'
            'C02,"12 million in 1779",'
            '"https://www.loc.gov/item/124/",verified\n')
        sources, claims = [], []
        for i, (cid, loc, pin) in enumerate([
                ("C01", "https://www.loc.gov/item/123/",
                 "emissions reached sixty-three million "
                 "dollars in the year 1778"),
                ("C02", "https://www.loc.gov/item/124/",
                 "emissions fell to twelve million "
                 "dollars in the year 1779")], 1):
            snap = write(f"source{i}.txt",
                         f"The record says {pin}, "
                         "as written.\n")
            prov = write(f"source{i}.provenance.json", {
                "schema":
                    "timeledger.source-provenance.v1",
                "tool": "scripts/source_fetch.py",
                "url": loc, "final_url": loc,
                "http_status": 200,
                "response_sha256": snap["sha256"],
                "snapshot_sha256": snap["sha256"],
                "excerpt": False, "excerpt_offset": None,
                "fetched_at": "2026-12-18T09:00:00+00:00"})
            sources.append({
                "id": f"S{i}", "locator": loc,
                "snapshot": snap, "provenance": prov,
                "pinpoint": pin})
            claims.append({
                "id": cid, "verdict": "supported",
                "source": loc, "source_evidence": f"S{i}"})
        ver = write("claim-verification.json", {
            "schema": "timeledger.claim-verification.v1",
            "date": "2026-12-18",
            "narration_sha256": narr["sha256"],
            "claim_ledger": ledger, "sources": sources,
            "claims": claims, "unresolved": []})
        entry = {"artifact": "narration.md",
                 "sha256": narr["sha256"],
                 "date": "2026-12-18",
                 "claim_verification": ver}
        return es._claim_verification_errors(
            entry, base=packet,
            record_path=packet / "state.json", ep_num=22)

    _clean = ("Emissions reached 63 million dollars "
              "in 1778. Emissions fell to 12 million "
              "dollars in 1779.\n")
    with tempfile.TemporaryDirectory() as td:
        expect("6 clean narration locks",
               not _text_lock_errors(td, _clean))
    with tempfile.TemporaryDirectory() as td:
        errs = _text_lock_errors(
            td, _clean.replace("63 million", "64 million"))
        expect("6 changed narrated number refused",
               any("64 million" in e for e in errs),
               str(errs[:2]))
    with tempfile.TemporaryDirectory() as td:
        errs = _text_lock_errors(
            td, "Emissions reached 63 million dollars "
                "in 1779. Emissions fell to 12 million "
                "dollars in 1778.\n")
        expect("6 swapped claim years refused",
               any("swapped" in e for e in errs),
               str(errs[:2]))

    # 7 licence removed from a referenced pool asset
    _asset = {
        "file": "a1.jpg", "license": "Public domain",
        "license_provenance":
            "https://www.loc.gov/item/2004661234/",
        "source_page_url":
            "https://www.loc.gov/item/2004661234/",
        "identity_as_read":
            "Miniature portrait captioned COL. WILLIAM "
            "DUER in an oval frame, read on the page "
            "itself.",
        "audit_verdict": "PASS",
        "narration_line":
            "William Duer wrote to his creditor.",
        "subject": "William Duer",
        "depicted_period": [1790, 1792],
        "line_year": 1792, "source_year": 1792,
        "source_date_text": "Date: 1792",
        "content_class": "photograph"}

    def _licence_errors(td, asset):
        packet = Path(td) / "e22-gold-revaluation"
        packet.mkdir(parents=True)
        raw = json.dumps(
            {"assets": {"a1": asset}}).encode()
        (packet / "pool.json").write_bytes(raw)
        ent = {"line_checklist": {"images_licences": {
            "status": "done",
            "evidence": {"artifact": "pool.json",
                         "sha256": _sha6(raw)}}}}
        record = {"episode": "e22-gold-revaluation",
                  "stages": {}}
        return es._line_checklist_errors(
            "scene_sample", ent, base=packet,
            record_path=packet / "state.json",
            ep_num=22, record=record)

    with tempfile.TemporaryDirectory() as td:
        errs = _licence_errors(td, dict(_asset))
        expect("7 licensed asset no licence error",
               not any("license" in e for e in errs),
               str(errs[:3]))
    for label, asset in [
            ("licence removed",
             {k: v for k, v in _asset.items()
              if k != "license"}),
            ("licence blanked",
             dict(_asset, license="")),
            ("provenance removed",
             {k: v for k, v in _asset.items()
              if k != "license_provenance"})]:
        with tempfile.TemporaryDirectory() as td:
            errs = _licence_errors(td, asset)
            expect(f"7 {label} refused",
                   any("license" in e for e in errs),
                   str(errs[:3]))

    print(f"{'FAIL' if fails else 'PASS'}: "
          f"{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
