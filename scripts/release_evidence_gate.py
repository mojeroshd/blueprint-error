#!/usr/bin/env python3
"""Strict local release-evidence route (audit 2026-12-15).

Public CI cannot hold the seal HMAC key or unreleased film
binaries, so ledger_self_check reports those legs NOT_RUN —
explicitly RELEASE-BLOCKING, never PASS. This gate is the
runnable route that actually executes them on the keyed
box before any release decision:

- run-record HMAC verifies under the protected seal key
  (absent key / bad signature refuses; key never printed);
- the local film and samples binaries hash to exactly the
  SHA-256 the packet records name;
- full-render record head_sha is an ancestor of the audited
  commit (render tree vs record commit binding explicit);
- text-overlap report is bound to the exact film hash and
  PASS; cold-review triage film/sample hashes match the
  records it pairs (filename pairing refuses mismatch);
- cold review coverage: reviewed duration covers the whole
  film, never a sample bound as the film.

Any absence or mismatch exits 1. Deliberate tampering in
the negative tests proves each leg blocks.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "TOOLCHAIN/FROZEN_FORMAT_V1"
                       / "tools"))
import seal_key  # noqa: E402


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check(packet, film, samples, audited_commit=None):
    packet = Path(packet)
    problems = []
    build = packet / "build"
    def load(name):
        try:
            return json.loads((build / name).read_text())
        except (OSError, ValueError) as e:
            problems.append(f"{name} unreadable: {e}")
            return {}
    run = load("run-record.json")
    ok, why = seal_key.verify_record(run)
    if not ok:
        problems.append(f"run-record HMAC: {why}")
    full = load("full-render-record.json")
    film_sha = (full.get("deliverable") or {}).get("sha256")
    if not film or not Path(film).exists():
        problems.append("film binary absent — NOT_RUN is "
                        "release-blocking, never PASS")
    elif sha256_file(film) != film_sha:
        problems.append("film binary hash != full-render "
                        "record deliverable sha256")
    scene = load("scene-sample-record.json")
    sample_sha = (scene.get("deliverable") or {}).get(
        "sha256")
    if not samples or not Path(samples).exists():
        problems.append("samples binary absent — NOT_RUN is "
                        "release-blocking, never PASS")
    elif sha256_file(samples) != sample_sha:
        problems.append("samples binary hash != scene-sample "
                        "record deliverable sha256")
    head = (full.get("render") or {}).get("head_sha")
    if audited_commit:
        if not head:
            problems.append("full-render record names no "
                            "render head_sha")
        else:
            r = subprocess.run(
                ["git", "-C", str(ROOT), "merge-base",
                 "--is-ancestor", head, audited_commit],
                capture_output=True)
            if r.returncode != 0:
                problems.append(
                    f"render head_sha {head} is not an "
                    f"ancestor of audited commit "
                    f"{audited_commit} — render tree binding "
                    "unproven")
    overlap = load("text-overlap-report.json")
    if overlap.get("verdict") != "PASS":
        problems.append("text-overlap report is not PASS: "
                        f"{overlap.get('verdict')!r}")
    if overlap.get("film_sha256") != film_sha:
        problems.append("text-overlap report not bound to "
                        "exact film hash")
    triage_files = sorted(build.glob("cold-review-triage*.json"))
    triage = None
    for t in triage_files:
        try:
            d = json.loads(t.read_text())
        except ValueError:
            continue
        if d.get("film_sha256") == film_sha:
            triage = d
    if triage is None:
        problems.append("no cold-review triage bound to exact "
                        "film hash (filename pairing refused)")
    else:
        if triage.get("sample_sha256") not in (None,
                                               sample_sha):
            problems.append("cold-review triage sample hash "
                            "mismatch vs scene-sample record")
        film_dur = (full.get("deliverable") or {}).get(
            "duration_s")
        rev_dur = triage.get("reviewed_duration_s")
        if not isinstance(rev_dur, (int, float)) or (
                isinstance(film_dur, (int, float)) and
                abs(rev_dur - film_dur) > max(
                    2.0, 0.01 * film_dur)):
            problems.append(
                f"cold review reviewed {rev_dur!r}s of "
                f"{film_dur}s film — sample-bound cold "
                "review does not judge the delivered film")
    pack_path = build / "stills-pack/pack.json"
    if not pack_path.exists():
        problems.append("stills pack absent — F8 evidence "
                        "missing, never PASS")
    else:
        pack = json.loads(pack_path.read_text())
        inputs = pack.get("inputs") or {}
        shotlist_path = packet / "shotlist.json"
        if shotlist_path.exists() and inputs.get(
                "shotlist_sha256") != sha256_file(
                shotlist_path):
            problems.append(
                "stills pack shotlist input != packet "
                "shotlist — pack judged other shots")
        manifest_path = build / "manifest.json"
        if manifest_path.exists() and inputs.get(
                "manifest_sha256") != sha256_file(
                manifest_path):
            problems.append(
                "stills pack manifest input != packet "
                "manifest — pack judged other layout")
        if inputs.get("film_sha256") not in (None, film_sha):
            problems.append(
                "stills pack film_sha256 binds other bytes")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--packet", required=True)
    ap.add_argument("--film", required=True)
    ap.add_argument("--samples", required=True)
    ap.add_argument("--audited-commit")
    a = ap.parse_args(argv)
    problems = check(a.packet, a.film, a.samples,
                     a.audited_commit)
    for p in problems:
        print("::error::release-evidence: " + p)
    print(f"release-evidence gate: "
          f"{'PASS' if not problems else 'FAIL'} "
          f"({len(problems)} problems)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
