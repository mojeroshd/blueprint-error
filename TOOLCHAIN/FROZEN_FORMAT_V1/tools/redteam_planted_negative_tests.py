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
    doc["thumbnail_identity"] = {"verdict": "pass"}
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

    print(f"{'FAIL' if fails else 'PASS'}: "
          f"{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
