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
  film, never a sample bound as the film;
- upload record binds the exact film, thumbnail T1 and
  captions bytes/cue count; studio read-back names the
  same video, a long-form duration and (when recorded) a
  passing served-thumbnail identity;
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
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "TOOLCHAIN/FROZEN_FORMAT_V1"
                       / "tools"))
import seal_key  # noqa: E402
import endcard_catalogue  # noqa: E402


def _episode_number(value):
    """Episode number from a packet record's own field:
    21, 'E21', 'e21-petrodollar', 'E21 — Petrodollar'.
    None when unparseable — unknown is not grandfathered."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        m = re.match(r"\s*[Ee]?(\d+)(?:\b|[-_— ]|$)",
                     value)
        if m:
            return int(m.group(1))
    return None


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
    # A preflight declaration check bound to the film hash
    # is not final evidence (CR PR #8): the report must
    # be stage=final and its shotlist input must be this
    # packet's shotlist, or it judged other declarations.
    # (The sealed E21 report satisfies both: stage final,
    # inputs.shotlist_sha256 == packet shotlist hash.)
    if overlap.get("stage") != "final":
        problems.append("text-overlap report stage "
                        f"{overlap.get('stage')!r} is not "
                        "'final' — preflight declaration "
                        "evidence cannot release the film")
    _ov_inputs = overlap.get("inputs") \
        if isinstance(overlap.get("inputs"), dict) else {}
    _packet_shotlist = packet / "shotlist.json"
    if not _packet_shotlist.exists():
        problems.append("packet shotlist absent — "
                        "text-overlap input unproven")
    elif _ov_inputs.get("shotlist_sha256") != sha256_file(
            _packet_shotlist):
        problems.append(
            "text-overlap inputs.shotlist_sha256 "
            f"{_ov_inputs.get('shotlist_sha256')!r} != "
            "packet shotlist — report judged other "
            "declarations")
    # Legacy exception enforced HERE, at the release
    # decision (CR PR #8 architecture major): the
    # producer takes --episode from an independent CLI
    # argument, so its grandfathering claim proves
    # nothing about this packet. The packet's own
    # records name its episode (shotlist, episode-state,
    # full-render record; disagreement blocks). Only a
    # packet episode <=21 may release on a legacy final
    # PASS with no rendered evidence, and only bound to
    # that exact artifact (episode claim == packet
    # episode, film + shotlist hashes checked above —
    # the sealed E21 shape). Episode >=22, or an
    # unknown episode, requires valid rendered evidence
    # regardless of the producer's claim: required+valid,
    # no problems, bound to the exact film, covering
    # every diagram shot in the packet shotlist, with
    # the report's manifest input matching this packet.
    _packet_eps = {}
    _shotlist_doc = {}
    for _label, _path in (
            ("shotlist.json", _packet_shotlist),
            ("episode-state.json",
             packet / "episode-state.json")):
        try:
            _doc = json.loads(_path.read_text())
        except (OSError, ValueError):
            continue
        if isinstance(_doc, dict):
            if _label == "shotlist.json":
                _shotlist_doc = _doc
            _n = _episode_number(_doc.get("episode"))
            if _n is not None:
                _packet_eps[_label] = _n
    _n = _episode_number(full.get("episode"))
    if _n is not None:
        _packet_eps["full-render-record.json"] = _n
    if len(set(_packet_eps.values())) > 1:
        problems.append(
            f"packet episode records disagree "
            f"{_packet_eps} — legacy exception unproven")
    _packet_ep = next(iter(_packet_eps.values()), None)
    _claim_ep = _episode_number(overlap.get("episode"))
    if _claim_ep is not None and _packet_ep is not None \
            and _claim_ep != _packet_ep:
        problems.append(
            f"text-overlap episode claim {_claim_ep} != "
            f"packet episode {_packet_ep} — producer "
            f"episode is not this packet's")
    _ev = overlap.get("rendered_evidence") \
        if isinstance(overlap.get("rendered_evidence"),
                      dict) else {}
    _diagram_ids = {
        s.get("shot_id")
        for s in (_shotlist_doc.get("shots") or [])
        if isinstance(s, dict)
        and isinstance((s.get("props") or {}).get("diagram"),
                       dict)
        and (s.get("props") or {}).get("diagram")
        and s.get("template") != "EndCard"}
    _diagram_ids.discard(None)
    _ev_ok = (
        _ev.get("required") is True
        and _ev.get("valid") is True
        and _ev.get("problems") == []
        and bool(film_sha)
        and _ev.get("film_sha256") == film_sha
        and _ev.get("triage_status")
        in ("triaged", "clean")
        and _diagram_ids <= set(
            _ev.get("covered_diagram_shots") or []))
    if _packet_ep is not None and _packet_ep <= 21:
        if not _ev_ok and _claim_ep != _packet_ep:
            problems.append(
                "text-overlap legacy exception unbound: "
                f"episode claim {overlap.get('episode')!r} "
                f"!= packet episode {_packet_ep} and no "
                "valid rendered evidence — grandfathering "
                "binds only to the exact sealed artifact")
    else:
        if not _ev_ok:
            problems.append(
                f"packet episode {_packet_ep!r} requires "
                "rendered evidence for the text-overlap "
                "leg (legacy final PASS is grandfathered "
                f"only for episode <=21): rendered_"
                f"evidence required={_ev.get('required')!r} "
                f"valid={_ev.get('valid')!r} problems="
                f"{_ev.get('problems')!r} film_sha256="
                f"{_ev.get('film_sha256')!r} covered="
                f"{_ev.get('covered_diagram_shots')!r} "
                f"diagram_shots={sorted(_diagram_ids)}")
        _manifest_path = build / "manifest.json"
        if not _manifest_path.exists() \
                or _ov_inputs.get("manifest_sha256") \
                != sha256_file(_manifest_path):
            problems.append(
                "text-overlap inputs.manifest_sha256 "
                f"{_ov_inputs.get('manifest_sha256')!r} != "
                "packet build/manifest.json — rendered "
                "evidence judged other layout")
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
        try:
            pack = json.loads(pack_path.read_text())
        except ValueError as e:
            problems.append(f"stills pack unreadable: {e}")
            pack = {}
        inputs = pack.get("inputs") or {}
        shotlist_path = packet / "shotlist.json"
        if not shotlist_path.exists():
            problems.append("packet shotlist absent — "
                            "stills pack input unproven")
        elif inputs.get("shotlist_sha256") != sha256_file(
                shotlist_path):
            problems.append(
                "stills pack shotlist input != packet "
                "shotlist — pack judged other shots")
        manifest_path = build / "manifest.json"
        if not manifest_path.exists():
            problems.append("packet manifest absent — "
                            "stills pack input unproven")
        elif inputs.get("manifest_sha256") != sha256_file(
                manifest_path):
            problems.append(
                "stills pack manifest input != packet "
                "manifest — pack judged other layout")
        if not film_sha or inputs.get(
                "film_sha256") != film_sha:
            problems.append(
                "stills pack inputs.film_sha256 "
                f"{inputs.get('film_sha256')!r} != exact "
                "film hash — null/absent/other film "
                "blocks, pack judged other bytes")

    def load_path(path, label):
        try:
            d = json.loads(Path(path).read_text())
        except (OSError, ValueError) as e:
            problems.append(f"{label} absent/unreadable: {e}")
            return {}
        if not isinstance(d, dict):
            problems.append(f"{label} is not a JSON object")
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
    t1_sha = bound_file_sha(pub / "T1.jpg",
                            "publication/T1.jpg")
    if t1_sha is None or upload.get(
            "thumbnail_sha256") != t1_sha:
        problems.append(
            "upload record thumbnail_sha256 "
            f"{upload.get('thumbnail_sha256')!r} != "
            "sha256(publication/T1.jpg) — thumbnail swap "
            "or absence blocks")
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

    # Studio read-back: same video as uploaded, long-form,
    # served thumbnail identical when identity recorded.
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
        problems.append(
            "studio read-back thumbnail_identity is not "
            f"pass: {identity!r}")

    # Text triage (packet root): exact film, every entry
    # reasoned period-signage; anything else is untriaged
    # (undeclared-overlay / missing class or reason).
    triage_text = load_path(packet / "text-triage.json",
                            "text-triage.json")
    if not film_sha or triage_text.get(
            "film_sha256") != film_sha:
        problems.append(
            "text-triage film_sha256 "
            f"{triage_text.get('film_sha256')!r} != "
            "exact film hash")
    entries = triage_text.get("entries")
    if not isinstance(entries, list):
        problems.append("text-triage entries absent/not a "
                        "list — untriaged state unproven")
    else:
        seen, untriaged = set(), 0
        for e in entries:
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
        if untriaged:
            problems.append(
                f"text-triage has {untriaged} untriaged/"
                "invalid entries — every flag needs a "
                "reasoned period-signage classification")

    # Preflight: endcard judged the current catalogue and
    # the audio denylist scanned this exact film.
    preflight = load("preflight-record.json")
    catalogue = ROOT / "docs/series-catalogue.json"
    catalogue_sha = bound_file_sha(
        catalogue, "docs/series-catalogue.json")
    endcard = preflight.get("endcard") or {}
    rec_proj = endcard.get("catalogue_endcard_sha256")
    if isinstance(rec_proj, str) and catalogue.is_file():
        # Same freshness agreement as the D6 seal: new
        # records bind the EndCard projection, so a
        # current_film/updated upload edit does not stale
        # the release decision; any projection change
        # (published topics, queue head) still blocks.
        proj_now = endcard_catalogue.\
            endcard_catalogue_sha256(
                catalogue.read_bytes())
        if rec_proj != proj_now:
            problems.append(
                "preflight endcard."
                "catalogue_endcard_sha256 "
                f"{rec_proj!r} != EndCard projection of "
                "docs/series-catalogue.json — endcard "
                "judged another catalogue")
    elif catalogue_sha is None or endcard.get(
            "catalogue_sha256") != catalogue_sha:
        problems.append(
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
        problems.append(
            "preflight audio_denylist scanned does not "
            "contain exact film hash — denylist judged "
            "other bytes or never ran on this film")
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
