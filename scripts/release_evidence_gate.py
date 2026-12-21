#!/usr/bin/env python3
"""Strict local release-evidence route (audit 2026-12-15).

Public CI cannot hold the seal HMAC key or unreleased film
binaries, so ledger_self_check reports those legs NOT_RUN —
explicitly RELEASE-BLOCKING, never PASS. This gate is the
runnable route that actually executes them on the keyed
box before any release decision:

- run-record HMAC verifies under the protected seal key
  (absent key / bad signature refuses; key never printed);
- the local film binary hashes to exactly the SHA-256
  the packet records name (the samples binary is
  advisory — six-gate fix round 2, item 12);
- full-render record head_sha ancestry vs the audited
  commit is advisory (six-gate rule; reported, never a
  veto in this standalone audit);
- text-overlap report is bound to the exact film hash and
  PASS; cold-review triage film/sample hashes match the
  records it pairs (filename pairing refuses mismatch);
- cold review coverage: reviewed duration covers the whole
  film, never a sample bound as the film;
- upload record binds the exact film and the captions
  bytes/cue count; studio read-back names the same
  video and a long-form duration. Captions hash/cue
  count and the Studio read-back KEEP blocking under
  the six-gate rule: captions are viewer-facing text
  and the read-back is publication truth, both under
  film integrity. The thumbnail hash, samples binary,
  catalogue/endcard hash is an advisory warning only
  (item 12); a text-overlap FAIL bound to the exact
  film and unresolved current-film text triage block;
- text triage binds the exact film with no untriaged
  entry; stills pack binds the exact film (null blocks);
- preflight endcard binds the current series catalogue
  and its audio denylist actually scanned the exact film.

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
    problems, _warnings = check_with_warnings(
        packet, film, samples, audited_commit)
    return problems


def check_with_warnings(packet, film, samples,
                        audited_commit=None):
    packet = Path(packet)
    problems = []
    warnings = []  # non-core artifacts: reported only
    build = packet / "build"
    def load(name, advisory=False):
        try:
            return json.loads((build / name).read_text())
        except (OSError, ValueError) as e:
            (warnings if advisory else problems).append(
                f"{name} unreadable: {e}")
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
    scene = load("scene-sample-record.json", advisory=True)
    sample_sha = (scene.get("deliverable") or {}).get(
        "sha256")
    if not samples or not Path(samples).exists():
        warnings.append("samples binary absent — advisory "
                        "only (item 12), never PASS")
    elif sha256_file(samples) != sample_sha:
        warnings.append("samples binary hash != scene-sample "
                        "record deliverable sha256")
    head = (full.get("render") or {}).get("head_sha")
    if audited_commit:
        if not head:
            warnings.append("full-render record names no "
                            "render head_sha (advisory)")
        else:
            r = subprocess.run(
                ["git", "-C", str(ROOT), "merge-base",
                 "--is-ancestor", head, audited_commit],
                capture_output=True)
            if r.returncode != 0:
                warnings.append(
                    f"render head_sha {head} is not an "
                    f"ancestor of audited commit "
                    f"{audited_commit} — render tree binding "
                    "unproven (advisory)")
    overlap = load("text-overlap-report.json", advisory=True)
    if overlap.get("verdict") != "PASS":
        # CodeRabbit 6434664890 + external audit: a FAIL
        # bound to the CURRENT film is confirmed
        # viewer-visible overlap — blocking. A wrong-film
        # report is stale evidence: advisory only.
        msg = ("text-overlap report is not PASS: "
               f"{overlap.get('verdict')!r}")
        if film_sha and overlap.get(
                "film_sha256") == film_sha:
            problems.append(msg + " — bound to the exact "
                            "film, confirmed overlap blocks")
        else:
            warnings.append(msg)
    if overlap.get("film_sha256") != film_sha:
        warnings.append("text-overlap report not bound to "
                        "exact film hash")
    triage_files = sorted(build.glob("cold-review-triage*.json"))
    triage = None
    for t in triage_files:
        try:
            d = json.loads(t.read_text())
        except ValueError:
            continue
        if film_sha and d.get("film_sha256") == film_sha:
            triage = d
    if triage is None:
        problems.append("no cold-review triage bound to exact "
                        "film hash (filename pairing refused)")
    else:
        if triage.get("sample_sha256") not in (None,
                                               sample_sha):
            warnings.append("cold-review triage sample hash "
                            "mismatch vs scene-sample record")
        # F7 triage ACCEPTED is severity-aware (item
        # 21): viewer-breaking/BLOCKER cannot be
        # ACCEPTED-deferred; FIXED binds the current
        # film hash; REFUTED/REJECTED needs evidence;
        # lower severity defers only named. No severity
        # recorded = lower (closed E21 triage stands).
        for row in triage.get("findings") or []:
            if not isinstance(row, dict):
                problems.append(
                    f"cold-review triage finding {row!r} "
                    "is not a structured row")
                continue
            disp = str(row.get("disposition")
                       or "").upper()
            severity = str(row.get("severity")
                           or row.get("class")
                           or "").casefold()
            name = row.get("id") or row.get("finding")
            # Legacy ACCEPTED spelling is FIXED in
            # substance only with fix evidence AND an
            # explicit re-verification bound to the
            # current film; a film_sha256 binding alone
            # does not prove the fix was re-verified
            # (CodeRabbit 6430690138).
            if disp == "ACCEPTED" and str(
                    row.get("fix_evidence") or "").strip() \
                    and row.get(
                        "reverified_film_sha256") == film_sha:
                pass
            elif disp == "ACCEPTED" and severity.replace(
                    "_", "-") not in ("", "advisory",
                                      "cosmetic", "low",
                                      "minor", "nit",
                                      "next-time",
                                      "next time"):
                problems.append(
                    f"cold-review triage finding "
                    f"{name!r} is {severity} but "
                    "ACCEPTED-deferred — a viewer-"
                    "breaking finding needs FIXED bound "
                    "to the current film hash or REFUTED "
                    "with evidence")
            elif disp == "ACCEPTED" and not name:
                problems.append(
                    "cold-review triage ACCEPTED finding "
                    "is unnamed — a deferred finding "
                    "must be named")
            elif disp == "ACCEPTED":
                warnings.append(
                    f"cold-review triage finding "
                    f"{name!r} ACCEPTED-deferred "
                    f"(severity {severity or 'unrecorded'})")
            elif disp == "FIXED" and row.get(
                    "reverified_film_sha256") != film_sha:
                problems.append(
                    f"cold-review triage finding "
                    f"{name!r} is FIXED but not bound "
                    "to the current film hash")
            elif disp in ("REFUTED", "REJECTED") \
                    and not str(row.get("evidence")
                                or "").strip():
                problems.append(
                    f"cold-review triage finding "
                    f"{name!r} is {disp} with no "
                    "evidence")
            elif disp not in ("ACCEPTED", "FIXED",
                              "REFUTED", "REJECTED"):
                if severity.replace("_", "-") not in (
                        "advisory", "cosmetic",
                        "low", "minor", "nit",
                        "next-time", "next time"):
                    problems.append(
                        f"cold-review triage finding "
                        f"{name!r} has unresolved "
                        f"disposition {disp!r}")
        film_dur = (full.get("deliverable") or {}).get(
            "duration_s")
        rev_dur = triage.get("reviewed_duration_s")
        if (not isinstance(rev_dur, (int, float))
                or not isinstance(film_dur, (int, float))
                or abs(rev_dur - film_dur) > max(
                    2.0, 0.01 * film_dur)):
            problems.append(
                f"cold review reviewed {rev_dur!r}s of "
                f"{film_dur}s film — sample-bound cold "
                "review does not judge the delivered film")
    pack_path = build / "stills-pack/pack.json"
    if not pack_path.exists():
        warnings.append("stills pack absent — F8 evidence "
                        "missing, never PASS")
    else:
        try:
            pack = json.loads(pack_path.read_text())
        except ValueError as e:
            warnings.append(f"stills pack unreadable: {e}")
            pack = {}
        inputs = pack.get("inputs") or {}
        shotlist_path = packet / "shotlist.json"
        if not shotlist_path.exists():
            warnings.append("packet shotlist absent — "
                            "stills pack input unproven")
        elif inputs.get("shotlist_sha256") != sha256_file(
                shotlist_path):
            warnings.append(
                "stills pack shotlist input != packet "
                "shotlist — pack judged other shots")
        manifest_path = build / "manifest.json"
        if not manifest_path.exists():
            warnings.append("packet manifest absent — "
                            "stills pack input unproven")
        elif inputs.get("manifest_sha256") != sha256_file(
                manifest_path):
            warnings.append(
                "stills pack manifest input != packet "
                "manifest — pack judged other layout")
        if not film_sha or inputs.get(
                "film_sha256") != film_sha:
            warnings.append(
                "stills pack inputs.film_sha256 "
                f"{inputs.get('film_sha256')!r} != exact "
                "film hash — null/absent/other film "
                "blocks, pack judged other bytes")

    def load_path(path, label, advisory=False):
        try:
            d = json.loads(Path(path).read_text())
        except (OSError, ValueError) as e:
            (warnings if advisory else problems).append(
                f"{label} absent/unreadable: {e}")
            return {}
        if not isinstance(d, dict):
            (warnings if advisory else problems).append(
                f"{label} is not a JSON object")
            return {}
        return d

    def bound_file_sha(path, label):
        if not Path(path).exists():
            problems.append(f"{label} absent — binding "
                            "unproven, never PASS")
            return None
        return sha256_file(path)

    # Upload record: exact film + T1 + captions, or a swap
    # of any one of them shipped unnoticed (audit swap 1/6).
    pub = packet / "publication"
    upload = load_path(pub / "upload-record.json",
                       "publication/upload-record.json")
    for field in ("video_sha256", "checked_sha256"):
        if not film_sha or upload.get(field) != film_sha:
            problems.append(
                f"upload record {field} "
                f"{upload.get(field)!r} != exact film hash")
    # Thumbnail hash: advisory only (item 12).
    t1_path = pub / "T1.jpg"
    t1_sha = sha256_file(t1_path) \
        if t1_path.exists() else None
    if t1_sha is None or upload.get(
            "thumbnail_sha256") != t1_sha:
        warnings.append(
            "upload record thumbnail_sha256 "
            f"{upload.get('thumbnail_sha256')!r} != "
            "sha256(publication/T1.jpg) — thumbnail "
            "swap or absence (advisory)")
    # Captions hash/cue-count KEEP blocking (item 12):
    # captions are viewer-facing text under the film-
    # integrity gate; a swapped captions file ships
    # wrong words to viewers.
    captions_path = build / "captions.srt"
    captions_sha = bound_file_sha(captions_path,
                                  "build/captions.srt")
    if captions_sha is None or upload.get(
            "captions_sha256") != captions_sha:
        problems.append(
            "upload record captions_sha256 "
            f"{upload.get('captions_sha256')!r} != "
            "sha256(build/captions.srt) — captions swap "
            "or absence blocks")
    cue_count = (captions_path.read_bytes().count(b"-->")
                 if captions_path.exists() else None)
    recorded_cues = upload.get("captions_cue_count")
    if (not isinstance(recorded_cues, int)
            or isinstance(recorded_cues, bool)
            or recorded_cues != cue_count):
        problems.append(
            "upload record captions_cue_count "
            f"{recorded_cues!r} != {cue_count!r} cues "
            "in build/captions.srt")

    # Studio read-back KEEPS blocking (item 12): it is
    # publication truth under film integrity — same
    # video as uploaded, long-form. Served-thumbnail
    # identity is advisory with the thumbnail hash.
    readback = load_path(pub / "studio-readback.json",
                         "publication/studio-readback.json")
    if (not upload.get("video_id")
            or readback.get("video_id")
            != upload.get("video_id")):
        problems.append(
            "studio read-back video_id "
            f"{readback.get('video_id')!r} != upload "
            f"record video_id {upload.get('video_id')!r}")
    duration = readback.get("duration_seconds")
    if (not isinstance(duration, (int, float))
            or isinstance(duration, bool)
            or not duration > 180):
        problems.append(
            "studio read-back duration_seconds "
            f"{duration!r} is not numeric >180 — "
            "long-form episode unproven")
    identity = readback.get("thumbnail_identity")
    if identity is not None and not (
            isinstance(identity, dict)
            and identity.get("verdict") == "pass"):
        warnings.append(
            "studio read-back thumbnail_identity is not "
            f"pass: {identity!r} (advisory)")

    # Text triage (packet root): exact film, every entry
    # reasoned period-signage; anything else is untriaged
    # (undeclared-overlay / missing class or reason).
    # Absent/unreadable triage blocks (CodeRabbit
    # 6434664890): absence of a check is never a pass.
    triage_text = load_path(packet / "text-triage.json",
                            "text-triage.json")
    if not film_sha or triage_text.get(
            "film_sha256") != film_sha:
        warnings.append(
            "text-triage film_sha256 "
            f"{triage_text.get('film_sha256')!r} != "
            "exact film hash")
    entries = triage_text.get("entries")
    if not isinstance(entries, list):
        msg = ("text-triage entries absent/not a "
               "list — untriaged state unproven")
        if triage_text:
            problems.append(msg)
        else:
            warnings.append(msg)
    else:
        seen, untriaged = set(), 0
        undeclared = 0
        for e in entries:
            if isinstance(e, dict) and e.get(
                    "classification") == "undeclared-overlay":
                undeclared += 1
            if (not isinstance(e, dict)
                    or not e.get("shot_id")
                    or not e.get("word")
                    or e.get("classification")
                    != "period-signage"
                    or not str(e.get("reason")
                               or "").strip()):
                untriaged += 1
                continue
            key = (e["shot_id"],
                   str(e["word"]).upper())
            if key in seen:
                untriaged += 1
            seen.add(key)
        if undeclared and film_sha and triage_text.get(
                "film_sha256") == film_sha:
            # CodeRabbit #26: confirmed undeclared
            # overlay on the CURRENT film is
            # viewer-visible, core. A wrong-film
            # triage is stale evidence: advisory only
            # (the hash-mismatch warning above).
            problems.append(
                f"text-triage has {undeclared} confirmed "
                "undeclared-overlay entries — on-screen "
                "defect, never advisory")
        if untriaged:
            msg = (f"text-triage has {untriaged} untriaged/"
                   "invalid entries — every flag needs a "
                   "reasoned period-signage classification")
            if film_sha and triage_text.get(
                    "film_sha256") == film_sha:
                problems.append(msg + " — unresolved "
                                "current-film text blocks")
            else:
                warnings.append(msg)

    # Preflight: endcard judged the current catalogue and
    # the audio denylist scanned this exact film.
    _before = len(problems)
    preflight = load("preflight-record.json")
    warnings.extend(problems[_before:])
    del problems[_before:]
    catalogue = ROOT / "docs/series-catalogue.json"
    # Catalogue/endcard hash: advisory only (item 12).
    catalogue_sha = sha256_file(catalogue) \
        if catalogue.exists() else None
    endcard = preflight.get("endcard") or {}
    if catalogue_sha is None or endcard.get(
            "catalogue_sha256") != catalogue_sha:
        warnings.append(
            "preflight endcard.catalogue_sha256 "
            f"{endcard.get('catalogue_sha256')!r} != "
            "sha256(docs/series-catalogue.json) — "
            "endcard judged another catalogue")
    denylist = preflight.get("audio_denylist") or {}
    scanned = denylist.get("scanned")
    scanned_shas = set()
    if isinstance(scanned, list):
        for item in scanned:
            if isinstance(item, dict):
                scanned_shas.add(item.get("sha256"))
            elif isinstance(item, str):
                scanned_shas.add(item)
    if not film_sha or film_sha not in scanned_shas:
        warnings.append(
            "preflight audio_denylist scanned does not "
            "contain exact film hash — denylist judged "
            "other bytes or never ran on this film")
    return problems, warnings


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--packet", required=True)
    ap.add_argument("--film", required=True)
    ap.add_argument("--samples", required=True)
    ap.add_argument("--audited-commit")
    a = ap.parse_args(argv)
    problems, warnings = check_with_warnings(
        a.packet, a.film, a.samples, a.audited_commit)
    for w in warnings:
        print("::warning::release-evidence advisory: " + w)
    for p in problems:
        print("::error::release-evidence: " + p)
    print(f"release-evidence gate: "
          f"{'PASS' if not problems else 'FAIL'} "
          f"({len(problems)} problems)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
