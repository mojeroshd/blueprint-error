#!/usr/bin/env python3
"""rerender_guard (F4, owner 2026-12-28): an identical re-render of
a failed run is refused; a changed failing shot or a changed
TOOLCHAIN/ tree is allowed; --allow-unchanged is the explicit
transient-retry escape hatch; the packager is wired to the guard."""
from __future__ import annotations

import copy
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rerender_guard as rg  # noqa: E402

FAILS = []
N = 0


def check(name, ok, detail=""):
    global N
    N += 1
    print(("PASS  " if ok else "FAIL  ") + name
          + ("" if ok else f"  -- {detail}"))
    if not ok:
        FAILS.append(name)


SHOTLIST = {"episode": 5, "shots": [
    {"shot_id": "E05_001", "template": "PhotoFull", "duration_s": 5.0,
     "asset": {"file": "a.jpg"}},
    {"shot_id": "E05_002", "template": "QuoteCard", "duration_s": 6.0,
     "props": {"quote": {"text": "Q", "zone": "lower"}}},
    {"shot_id": "E05_003", "template": "MapShot", "duration_s": 7.0}]}
MANIFEST = {"env": {"w": 1920}, "shots": [
    {"shot_id": "E05_001", "elements": [{"id": "E05_001:credit"}]},
    {"shot_id": "E05_002", "elements": [{"id": "E05_002:quote",
                                         "bbox": {"y": 452}}]},
    {"shot_id": "E05_003", "elements": []}]}


def write(path, doc):
    path.write_text(json.dumps(doc, indent=1), encoding="utf-8")


with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    tc = td / "TOOLCHAIN"
    (tc / "FROZEN_FORMAT_V1" / "src").mkdir(parents=True)
    (tc / "FROZEN_FORMAT_V1" / "src" / "layout.mjs").write_text(
        "export const X = 1;\n")
    (tc / "FROZEN_FORMAT_V1" / "node_modules").mkdir()
    ep = td / "ep"
    ep.mkdir()
    sl, mf = ep / "shotlist.json", ep / "manifest.json"
    write(sl, SHOTLIST)
    write(mf, MANIFEST)
    rec_path = ep / rg.DEFAULT_RECORD_NAME
    rec = rg.build_record(sl, mf, ["E05_002", "E05_003"], "123",
                          toolchain=tc)
    write(rec_path, rec)
    check("record binds failing shots, toolchain hash and episode",
          rec["failing_shot_ids"] == ["E05_002", "E05_003"]
          and len(rec["toolchain_sha256"]) == 64
          and rec["episode"] == 5
          and all(rec["shots"][s]["shotlist"] and rec["shots"][s]["manifest"]
                  for s in rec["failing_shot_ids"]), str(rec))

    # (a) unchanged shots + unchanged toolchain -> refused
    try:
        rg.guard(rec_path, sl, mf, toolchain=tc)
        refused = None
    except rg.UnchangedRerender as exc:
        refused = exc
    check("(a) unchanged failing shots + unchanged toolchain: refused",
          refused is not None
          and refused.shot_ids == ["E05_002", "E05_003"], str(refused))
    check("(a) refusal names every unchanged failing shot_id "
          "and the escape hatch",
          refused is not None and "E05_002" in str(refused)
          and "E05_003" in str(refused)
          and "--allow-unchanged" in str(refused), str(refused))

    # Reformatting the JSON (key order, indentation) is not a change.
    write(sl, json.loads(json.dumps(SHOTLIST)))
    sl.write_text(json.dumps(SHOTLIST, indent=4, sort_keys=True))
    check("(a) whitespace/key-order rewrite still refused",
          rg.unchanged_failing_shots(rec, sl, mf, tc)
          == ["E05_002", "E05_003"])
    # A change to a NON-failing shot does not make it a new render.
    s2 = copy.deepcopy(SHOTLIST)
    s2["shots"][0]["duration_s"] = 5.5
    write(sl, s2)
    check("(a) change to a non-failing shot only: still refused",
          rg.unchanged_failing_shots(rec, sl, mf, tc)
          == ["E05_002", "E05_003"])

    # --allow-unchanged escape hatch
    log = io.StringIO()
    try:
        out = rg.guard(rec_path, sl, mf, allow_unchanged=True,
                       toolchain=tc, log=log)
        ok = out == ["E05_002", "E05_003"] and "allow-unchanged" in \
            log.getvalue()
    except rg.UnchangedRerender:
        ok = False
    check("--allow-unchanged lets a transient CI retry through (logged)",
          ok, log.getvalue())

    # (b) changed failing shot -> allowed (shotlist side)
    s3 = copy.deepcopy(SHOTLIST)
    s3["shots"][1]["props"]["quote"]["zone"] = "centre"
    write(sl, s3)
    check("(b) changed failing shot in shotlist.json: allowed",
          rg.guard(rec_path, sl, mf, toolchain=tc) == [])
    write(sl, SHOTLIST)
    # (b) changed failing shot -> allowed (manifest side)
    m2 = copy.deepcopy(MANIFEST)
    m2["shots"][1]["elements"][0]["bbox"]["y"] = 300
    write(mf, m2)
    check("(b) changed failing shot in manifest.json: allowed",
          rg.guard(rec_path, sl, mf, toolchain=tc) == [])
    write(mf, MANIFEST)
    check("baseline restored: refused again",
          rg.unchanged_failing_shots(rec, sl, mf, tc)
          == ["E05_002", "E05_003"])

    # (c) unchanged shots + changed toolchain -> allowed
    (tc / "FROZEN_FORMAT_V1" / "src" / "layout.mjs").write_text(
        "export const X = 2;\n")
    check("(c) unchanged shots + changed toolchain: allowed",
          rg.guard(rec_path, sl, mf, toolchain=tc) == [])
    (tc / "FROZEN_FORMAT_V1" / "src" / "layout.mjs").write_text(
        "export const X = 1;\n")
    (tc / "FROZEN_FORMAT_V1" / "node_modules" / "junk.js").write_text("x")
    (tc / "FROZEN_FORMAT_V1" / "src" / "__pycache__").mkdir()
    (tc / "FROZEN_FORMAT_V1" / "src" / "__pycache__" / "a.pyc"
     ).write_bytes(b"\0")
    check("caches/node_modules are not toolchain changes (still refused)",
          rg.unchanged_failing_shots(rec, sl, mf, tc)
          == ["E05_002", "E05_003"])
    (tc / "NEW.md").write_text("new file\n")
    check("(c) an added toolchain file is a change: allowed",
          rg.unchanged_failing_shots(rec, sl, mf, tc) == [])
    (tc / "NEW.md").unlink()

    # Another episode's record never blocks this one.
    s4 = copy.deepcopy(SHOTLIST)
    s4["episode"] = 6
    write(sl, s4)
    check("record from another episode does not apply",
          rg.unchanged_failing_shots(rec, sl, mf, tc) == [])
    write(sl, SHOTLIST)

    # No record: nothing to compare, allowed.
    check("no failed-run record: allowed",
          rg.guard(ep / "absent.json", sl, mf, toolchain=tc) == [])

    # A record naming a shot that exists nowhere is refused.
    try:
        rg.build_record(sl, mf, ["E05_999"], toolchain=tc)
        bad = False
    except ValueError:
        bad = True
    check("record refuses an unknown failing shot_id", bad)

    # CLI: record then check exits 1 (refused) / 0 with escape hatch.
    cli = [sys.executable, "-B", str(HERE / "rerender_guard.py")]
    r1 = subprocess.run(cli + ["check", "--shotlist", str(sl),
                               "--manifest", str(mf)],
                        capture_output=True, text=True)
    r2 = subprocess.run(cli + ["check", "--shotlist", str(sl),
                               "--manifest", str(mf),
                               "--allow-unchanged"],
                        capture_output=True, text=True)
    # The CLI hashes the real TOOLCHAIN/, not the fixture tree, so
    # its record must be written by the CLI too.
    cli_rec = ep / "cli-record.json"
    r0 = subprocess.run(cli + ["record", "--shotlist", str(sl),
                               "--manifest", str(mf), "--record",
                               str(cli_rec), "--failing-shot", "E05_002",
                               "--run-id", "9"],
                        capture_output=True, text=True)
    r3 = subprocess.run(cli + ["check", "--shotlist", str(sl),
                               "--manifest", str(mf), "--record",
                               str(cli_rec)],
                        capture_output=True, text=True)
    r4 = subprocess.run(cli + ["check", "--shotlist", str(sl),
                               "--manifest", str(mf), "--record",
                               str(cli_rec), "--allow-unchanged"],
                        capture_output=True, text=True)
    check("CLI record writes; check refuses (exit 1) naming the shot",
          r0.returncode == 0 and r3.returncode == 1
          and "E05_002" in r3.stderr, r0.stderr + r3.stderr)
    check("CLI check --allow-unchanged exits 0",
          r4.returncode == 0, r4.stderr)
    check("CLI against a fixture-toolchain record: real toolchain "
          "differs, so allowed",
          r1.returncode == 0 and r2.returncode == 0, r1.stderr)

# Packager wiring: package_render_inputs.py consults the guard with
# the default record path and exposes the escape hatch.
pkg = (HERE / "package_render_inputs.py").read_text(encoding="utf-8")
check("packager calls rerender_guard.guard before packaging",
      "rerender_guard.guard(" in pkg
      and pkg.index("rerender_guard.guard(")
      < pkg.index('json.loads((project / "src" / "data.json")'))
check("packager exposes --allow-unchanged and --last-failed-run",
      '"--allow-unchanged"' in pkg and '"--last-failed-run"' in pkg
      and "default_record_path(args.shotlist)" in pkg)

print(f"rerender_guard_tests: {'ALL PASS' if not FAILS else 'FAIL'} "
      f"({N} cases)")
sys.exit(1 if FAILS else 0)
