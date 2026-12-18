#!/usr/bin/env python3
"""WS4 release recompute (lean-contract migration, 2026-12-10).

The release gate RECOMPUTES; it never reads declarations.
Verdict 6 attack 10 / verdict 5 A4 (executed): the proposed
release.json carried C1-C4 as committed declarations, nothing
bound the preflight record by hash or re-ran the blocking set
at upload, and the hash-comparing release_check accepted a
final_gates FAIL, a REJECTED cold pass and approved=false.
This module is the closure:

- The six categories are recomputed here from the
  packet's per-check verdicts (lean_contract.
  category_report + release_ready), decided ONLY by the
  fifteen tier-1 checks (check tiering, owner-approved
  شورا ruling 2026-12-16): viewer-breaking / factual /
  legal / broken-audio-video failures block; every other
  check's FAIL/INCOMPLETE is reported in the result
  (advisory_findings / advisory_incomplete /
  non_category), fix-next-time, never refusing release.
  Any category verdict declared in release.json is
  ignored — a declared PASS over a tier-1 FAIL refuses.
- The verdict documents and release.json must be the bytes
  committed at the named commit (git blob equality), so the
  verdicts judged are the verdicts on record, not a working
  tree edit made after the fact.
- final_gates judges the exact film bytes: either RE-RUN here
  on an immutable snapshot, or bound from the GitHub Actions
  render run that produced the film (owner ruling 2026-12-11:
  local whole-frame decode — the advisory flash leg alone ran
  3792 s in Actions and killed three local scheduling runs —
  must never again block scheduling when Actions evidence
  exists; the repo is public, Actions is unlimited, and the
  render route already runs there). The Actions evidence
  document carries the packet binding, the run id, the
  verbatim checks line and the file_sha256 final_gates itself
  printed; the snapshot's SHA-256 must equal that hash, every
  final_gates id must be present, and anyone with repo access
  can verify the line against the run log. A final_gates
  verdict declared in any other shape is superseded, never
  trusted. With no Actions evidence document the local re-run
  remains the route.
- cold_pass.verdict must be exactly PASS, recorded by an
  independent reviewer: never the person who cut the film
  and never the owner (verdict 6 attack 11 — E15's only
  confirmed production catch came from the independent
  pass). owner_view.approved must be the boolean true.
  Both bind the film hash. The final cold-review evidence
  is thus enforced here, independently of the stage seal:
  any declared stage.f7 verdict is overwritten by the
  derivation from this validated record. From episode
  19 (Batch 3) owner approval evidence is the verbatim
  owner approval message + its date + the film hash
  (owner_view.owner_message/date/film_sha256); the
  who-string identity check is deleted — the repo
  alone cannot authenticate the message's origin, the
  chat record is the audit trail. E18 keeps the
  identity form it sealed under.
- Producer-owned verdicts count only from their
  producer's document. For a tier-1 id a declared PASS
  elsewhere reads INCOMPLETE and refuses; for a demoted
  id it reads INCOMPLETE and is reported advisory —
  declaration never decides either way.
- Duplicate or unknown check ids refuse (merge_check_verdicts
  / load_verdicts_doc, WS3); a missing field refuses; a hash
  mismatch refuses. Absence is never a pass.
- Verdict documents are BOUND to the packet (red-team
  landed 1, executed): every document must carry the
  release record's episode, inputs_sha256 and tool_commit,
  exactly; a plain {id: verdict} map is not evidence and
  refuses — a PASS document from another episode or an
  earlier run must not publish this film. final_gates must
  report the judged file_sha256 (None refuses, never skips
  the byte check), and owner_view.by must be present and
  equal the owner identity the packet records.

FLIP (owner ruling 2026-12-10): this gate DECIDES the
publication route from episode 18 (and unknown identity);
the old seal decides nothing new. Pre-flip packets
(E15-E17, already scheduled) keep the legacy hash-only
route in youtube_upload.py.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import lean_contract as lc  # noqa: E402

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
FINAL_GATES_IDS = tuple(
    rid for rid in lc.CHECK_REGISTRY
    if rid.startswith("final_gates."))


class ReleaseRefused(ValueError):
    """The release recompute refuses; str() names every
    reason found, so one run reports the whole defect set."""


def _load_json(text, what):
    try:
        return json.loads(text,
                          object_pairs_hook=lc._no_duplicate_keys)
    except ValueError as exc:
        raise ReleaseRefused(
            f"{what} is not readable JSON with unique keys: "
            f"{exc}") from exc


def _episode_key(value):
    """Episode identity normalised for binding comparison:
    18, "e18", "e18_bank-holiday" are one episode."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        m = re.match(r"e(\d+)(?![a-z0-9])",
                     value.strip().lower())
        if m:
            return int(m.group(1))
        if value.strip().isdigit():
            return int(value.strip())
    return None


def _binding_problems(doc, what, binding):
    problems = []
    if _episode_key(doc.get("episode")) is None \
            or _episode_key(doc.get("episode")) \
            != binding["episode"]:
        problems.append(
            f"{what} binds episode {doc.get('episode')!r}, "
            f"not the release record's episode "
            f"{binding['episode']!r} — verdicts from "
            "another episode are not evidence for this film")
    if doc.get("inputs_sha256") != binding["inputs_sha256"]:
        problems.append(
            f"{what} binds inputs_sha256 "
            f"{doc.get('inputs_sha256')!r}, not the "
            "release record's inputs — verdicts judged "
            "other inputs")
    if doc.get("tool_commit") != binding["tool_commit"]:
        problems.append(
            f"{what} binds tool_commit "
            f"{doc.get('tool_commit')!r}, not the release "
            "record's tool commit — verdicts from another "
            "toolchain are not evidence")
    return problems


def _release_binding(release):
    """The packet binding every verdict document must
    carry: {episode, inputs_sha256, tool_commit}."""
    episode = _episode_key(release.get("episode")) \
        if isinstance(release, dict) else None
    inputs = release.get("inputs_sha256") \
        if isinstance(release, dict) else None
    commit = release.get("tool_commit") \
        if isinstance(release, dict) else None
    if episode is None or not isinstance(inputs, str) \
            or not _SHA256.match(inputs) \
            or not isinstance(commit, str) \
            or not commit.strip():
        raise ReleaseRefused(
            "release record carries no complete packet "
            "binding {episode, inputs_sha256, "
            "tool_commit} — verdict documents cannot be "
            "bound to this packet, so declarations would "
            "decide (red-team landed 1)")
    return {"episode": episode, "inputs_sha256": inputs,
            "tool_commit": commit}


_GATING_EVIDENCE = {
    # registry id -> evidence hash field the gating
    # producer document must carry for a PASS to count:
    # the producer names the bytes it judged, or the
    # verdict is a declaration wearing its kind.
    **{rid: "state_sha256"
       for rid in lc.GATING_PRODUCER_IDS
       if rid.startswith("stage.")},
    "upload.package_metadata": "package_sha256",
    "upload.caption_binding": "final_package_sha256",
    "render.preflight_binding": "render_inputs_sha256",
}


def _producer_origin(doc, verdicts, what):
    """Which producer a verdict document is, by its kind.

    The gating-producers document owns exactly
    GATING_PRODUCER_IDS (count equality — the producer
    always emits all thirteen, INCOMPLETE where an
    input is missing, so a partial document is not its
    output) at schema 2 and must carry the evidence
    hash for every PASS. Migration (2026-12-16
    tiering): a schema-1 document carrying exactly the
    twelve pre-tiering ids is still consumed for those
    twelve; the absent tier-1 caption verdict reads
    INCOMPLETE (injected by _verdicts_from_doc) and
    refuses release by name until the packet's gating
    document is regenerated with the current producer
    — the whole packet is never rejected for the
    schema step alone, and the missing tier-1 verdict
    is never a pass.
    The conversion document owns only conversion ids.
    Any other document is generic: its verdicts for
    producer-owned ids are declarations and read
    INCOMPLETE at release (see release_check)."""
    kind = doc.get("kind")
    if kind == "gating_verdicts":
        legacy = lc.GATING_PRODUCER_IDS - {
            "upload.caption_binding"}
        current = doc.get("schema") == 2 and \
            set(verdicts) == lc.GATING_PRODUCER_IDS
        migrated = doc.get("schema") == 1 and \
            set(verdicts) == legacy
        if not (current or migrated):
            raise ReleaseRefused(
                f"{what} claims kind gating_verdicts but "
                "does not carry schema 2 and exactly the "
                "thirteen gating-producer ids (or the "
                "schema-1 twelve-id pre-tiering shape) — "
                "not the producer's output")
        evidence = doc.get("evidence")
        if not isinstance(evidence, dict):
            raise ReleaseRefused(
                f"{what} is a gating_verdicts document "
                "with no evidence hashes — the bytes "
                "judged are unnamed")
        for rid, verdict in sorted(verdicts.items()):
            field = _GATING_EVIDENCE[rid]
            if verdict == "PASS" and not _SHA256.match(
                    str(evidence.get(field, ""))):
                raise ReleaseRefused(
                    f"{what}: {rid} PASS carries no "
                    f"evidence.{field} hash — a PASS over "
                    "unnamed bytes is declaration")
        return "gating"
    if kind == "conversion_verdicts":
        if doc.get("schema") != 1 \
                or not verdicts \
                or not set(verdicts) \
                <= lc.CONVERSION_PRODUCER_IDS:
            raise ReleaseRefused(
                f"{what} claims kind conversion_verdicts "
                "but carries ids conversion_checks.py "
                "does not own — not the producer's output")
        return "conversion"
    return "generic"


def _verdicts_from_doc(doc, what, binding):
    """One verdict document -> ({registry id: verdict},
    origin, evidence). Origin names the producer shape the
    document proved: 'gating', 'conversion',
    'check_render', 'preflight' or 'generic'.

    Accepted shapes (the producers that exist): the WS3
    producer document {verdicts, findings, incomplete,
    unmapped} or a still_preflight record
    {check_verdicts, ...} — each carrying the packet
    binding. A plain {registry id: verdict} map refuses:
    unbound verdicts are declarations, not evidence."""
    if not isinstance(doc, dict):
        raise ReleaseRefused(f"{what} is not a JSON object")
    problems = _binding_problems(doc, what, binding)
    if problems:
        # Producer records (the still_preflight record and
        # check_render's outcomes document) are emitted
        # mid-production, before later toolchain fixes land
        # during the same episode (E18: preflight at
        # e7853b52, gating/conversion regenerated at
        # 7f7ee69b). Their content binding is episode +
        # inputs_sha256; the toolchain that produced them
        # must be NAMED, not equal to the release binding —
        # forcing equality would refuse every packet whose
        # toolchain moved during production, or invite
        # re-stamping a record with a commit that never ran
        # it. Verdicts-shape documents (gating, conversion,
        # generic, Actions evidence) are emitted at release
        # assembly and keep full binding equality.
        producer_record = "check_verdicts" in doc or (
            doc.get("tool") == "check_render"
            and isinstance(doc.get("sections"), dict))
        if producer_record and all(
                "tool_commit" in problem
                for problem in problems) \
                and isinstance(doc.get("tool_commit"), str) \
                and doc["tool_commit"].strip():
            problems = []
    if problems:
        raise ReleaseRefused("; ".join(problems))
    if "verdicts" in doc:
        try:
            parsed = lc.load_verdicts_doc(json.dumps(doc))
        except ValueError as exc:
            raise ReleaseRefused(
                f"{what}: {exc}") from exc
        verdicts = dict(parsed["verdicts"])
        origin = _producer_origin(doc, verdicts, what)
        if origin == "gating" and \
                "upload.caption_binding" not in verdicts:
            # Schema-1 migration: the pre-tiering
            # producer emitted no caption verdict; it
            # reads INCOMPLETE, never absent-as-pass.
            verdicts["upload.caption_binding"] = \
                "INCOMPLETE"
        evidence = doc.get("evidence") \
            if origin == "gating" else None
        return verdicts, origin, evidence
    if doc.get("tool") == "check_render" \
            and isinstance(doc.get("sections"), dict):
        # Seventh verdict A: check_render's outcomes
        # document is its producer record — section
        # outcomes map to registry ids, bound to the
        # packet like every verdict document.
        out = {}
        for sec, row in doc["sections"].items():
            rid = next(
                (r for r in lc.CHECK_REGISTRY
                 if r.startswith(
                     f"check_render.{sec.lower()}_")),
                None)
            if rid is None or not isinstance(row, dict):
                raise ReleaseRefused(
                    f"{what}: unknown check_render "
                    f"section {sec!r}")
            outcome = row.get("outcome")
            out[rid] = {
                "PASS": "PASS", "FAIL": "FAIL",
                "INCOMPLETE": "INCOMPLETE",
                "BLOCKED": "INCOMPLETE",
                "ADJUDICATED": "INCOMPLETE",
                "NOT_APPLICABLE": "NOT_APPLICABLE",
            }.get(outcome)
            if out[rid] is None:
                raise ReleaseRefused(
                    f"{what}: check_render section {sec} "
                    f"outcome {outcome!r} is not a verdict")
        return lc.merge_check_verdicts(out), 'check_render', None
    if "check_verdicts" in doc:
        # F5: unmapped/findings/incomplete refuse in
        # this shape exactly as in the verdicts shape.
        for field in ("unmapped", "findings",
                      "incomplete"):
            if doc.get(field):
                raise ReleaseRefused(
                    f"{what} carries {field} rows "
                    f"({doc[field]!r}) — refused in "
                    "every verdict-document shape")
        conflicts = doc.get("check_verdict_conflicts")
        if conflicts:
            raise ReleaseRefused(
                f"{what} records verdict conflicts "
                f"({conflicts!r}) — refused, never last-wins")
        try:
            verdicts = lc.merge_check_verdicts(
                doc["check_verdicts"])
        except ValueError as exc:
            raise ReleaseRefused(f"{what}: {exc}") from exc
        # F: an advisory-only validator FAIL under a
        # validated marking excuses at release exactly
        # as at the seal/render consumers.
        if verdicts.get("preflight.validator") == "FAIL" \
                and "validator" in lc.excused_layers(doc):
            verdicts["preflight.validator"] = "PASS"
        return verdicts, 'preflight', None
    raise ReleaseRefused(
        f"{what} is neither a producer verdict document "
        "nor a preflight record — a plain verdict map is "
        "unbound declaration, not evidence (red-team "
        "landed 1)")


def _committed_bytes(repo, commit, path):
    """The bytes of `path` at `commit` in `repo`, or refuse.
    The packet judged is the packet committed."""
    repo = Path(repo).resolve()
    path = Path(path).resolve()
    try:
        rel = path.relative_to(repo)
    except ValueError:
        raise ReleaseRefused(
            f"{path} is not inside the repository {repo} — "
            "the release recompute judges committed packet "
            "bytes only")
    proc = subprocess.run(
        ["git", "-C", str(repo), "show",
         f"{commit}:{rel.as_posix()}"],
        capture_output=True)
    if proc.returncode != 0:
        raise ReleaseRefused(
            f"{rel} is not committed at {commit} in {repo} "
            f"(git show failed) — uncommitted packet bytes "
            "are not release evidence")
    return proc.stdout


def _read_committed(repo, commit, path, what):
    raw = Path(path).read_bytes() \
        if Path(path).is_file() else None
    if raw is None:
        raise ReleaseRefused(f"{what} is missing: {path}")
    if repo is not None:
        committed = _committed_bytes(repo, commit, path)
        if committed != raw:
            raise ReleaseRefused(
                f"{what} on disk differs from the bytes "
                f"committed at {commit} — the recompute "
                "judges the committed packet, not a "
                "working-tree edit")
    return raw


def _identity(value):
    return " ".join(str(value).split()).casefold() \
        if isinstance(value, str) else ""


def _release_record_problems(release, film_sha):
    """cold_pass / owner_view / cutter validation against the
    snapshot hash. Returns a list of refusal reasons."""
    problems = []
    if not isinstance(release, dict):
        return ["release record is not a JSON object"]
    film = release.get("film")
    if not isinstance(film, dict) \
            or not _SHA256.match(str(film.get("sha256", ""))):
        problems.append(
            "release record carries no film.sha256 — the "
            "film binding is missing")
    elif film["sha256"] != film_sha:
        problems.append(
            f"film hash mismatch: release record binds "
            f"{film['sha256']}, the snapshot hashes to "
            f"{film_sha}")
    cutter = _identity(
        (release.get("cutter") or {}).get("by")
        if isinstance(release.get("cutter"), dict)
        else release.get("cut_by"))
    if not cutter:
        problems.append(
            "release record names no cutter (cutter.by) — "
            "cold-pass independence cannot be judged "
            "without it")
    cold = release.get("cold_pass")
    if not isinstance(cold, dict):
        problems.append("release record carries no cold_pass")
    else:
        if cold.get("verdict") != "PASS":
            problems.append(
                f"cold_pass.verdict is "
                f"{cold.get('verdict')!r}, not PASS — a "
                "rejected or incomplete cold pass refuses "
                "the release")
        if cold.get("film_sha256") != film_sha:
            problems.append(
                "cold_pass does not bind the snapshot film "
                "hash — the cold pass judged other bytes")
        # Whole-film coverage (audit 2026-12-15): a cold pass
        # over a 64.876s sample was bound as if it judged the
        # 604.587s film. The reviewed file must be the film
        # itself or a review copy derived from it, and its
        # duration must cover the whole film. Absence blocks.
        film_dur = film.get("duration_s") if isinstance(
            film, dict) else None
        rev_dur = cold.get("reviewed_duration_s")
        if not isinstance(film_dur, (int, float)) \
                or film_dur <= 0:
            problems.append(
                "release record carries no film.duration_s — "
                "cold-pass coverage cannot be judged")
        elif not isinstance(rev_dur, (int, float)) \
                or abs(rev_dur - film_dur) > max(
                    2.0, 0.01 * film_dur):
            problems.append(
                f"cold_pass reviewed {rev_dur!r}s of a "
                f"{film_dur}s film — a sample-bound cold pass "
                "does not judge the delivered film (F7/A15 "
                "require the exact whole film)")
        rev_sha = cold.get("reviewed_sha256")
        if rev_sha != film_sha and cold.get(
                "review_copy_source_sha256") != film_sha:
            problems.append(
                "cold_pass reviewed_sha256 is neither the film "
                "nor a review copy bound to the film hash "
                "(review_copy_source_sha256)")
        reviewer = _identity(cold.get("by"))
        if not reviewer:
            problems.append(
                "cold_pass names no reviewer (cold_pass.by)")
        elif cutter and reviewer == cutter:
            problems.append(
                "cold_pass was recorded by the person who "
                "cut the film — the cold pass must be "
                "independent (verdict 6 attack 11)")
    owner = release.get("owner_view")
    if not isinstance(owner, dict):
        problems.append("release record carries no owner_view")
    else:
        if owner.get("approved") is not True:
            problems.append(
                f"owner_view.approved is "
                f"{owner.get('approved')!r}, not true — "
                "the owner has not approved this film")
        if owner.get("film_sha256") != film_sha:
            problems.append(
                "owner_view does not bind the snapshot film "
                "hash — the owner approved other bytes")
        # Era deletion family 6: verbatim owner message +
        # date + film hash for every packet; no who-string.
        # An agent-typed approval with no quoted owner
        # message fails.
        message = owner.get("owner_message")
        if not (isinstance(message, str)
                and message.strip()):
            problems.append(
                "owner_view quotes no verbatim owner "
                "approval message "
                "(owner_view.owner_message) — an "
                "agent-typed approval without the "
                "owner's own words is not approval "
                "evidence")
        day = owner.get("date")
        if not (isinstance(day, str)
                and re.fullmatch(
                    r"\d{4}-\d{2}-\d{2}", day[:10] or "")):
            problems.append(
                "owner_view carries no parseable "
                "date (owner_view.date, the date of "
                "the owner message)")
        # Cold pass must be independent of approver too.
        if isinstance(cold, dict):
            reviewer = _identity(cold.get("by"))
            owner_by = _identity(owner.get("by")) or _identity(
                (release.get("owner") or {}).get("by")
                if isinstance(release.get("owner"), dict)
                else release.get("owner_identity"))
            if reviewer and owner_by and reviewer == owner_by:
                problems.append(
                    "cold_pass was recorded by the owner — "
                    "the cold pass must be independent of "
                    "the approver as well as the cutter")
    return problems


def _parse_final_gates_output(out):
    """The final_gates `checks:` line -> ({registry id:
    verdict}, [duplicate/malformed pairs]).

    Vocabulary (final_gates.checks_line): PASS / FAIL per
    gate, plus ADVISORY-FAIL for an advisory check's
    failure (legacy flash= pairs are accepted-and-dropped:
    the leg was deleted in the 2026-12-14 sunset).
    ADVISORY-FAIL maps to the registry verdict FAIL — not
    PASS: lean_contract.category_report records an
    advisory-role FAIL in advisory_findings/non_category
    and, by role, it decides no category and never blocks
    release_ready. ADVISORY-FAIL on a deciding (core/
    subordinate) check is malformed and refuses: spelling
    cannot demote a blocker. ADVISORY-PASS is not in the
    producer's vocabulary (an advisory pass prints PASS)
    and refuses as malformed like any unknown token."""
    verdicts = {}
    duplicates = []
    m = re.search(r"^checks: (.+)$", out, re.M)
    if m:
        for pair in m.group(1).split():
            name, _, verdict = pair.partition("=")
            if name == "flash" and verdict in (
                    "PASS", "FAIL", "ADVISORY-FAIL"):
                # Legacy checks lines (pre-2026-12-14
                # sunset) carry the deleted flash leg;
                # accept and drop it, never refuse a
                # closed episode's evidence for it.
                continue
            rid = f"final_gates.{name}"
            entry = lc.CHECK_REGISTRY.get(rid)
            if entry is not None \
                    and verdict == "ADVISORY-FAIL" \
                    and entry["role"] in ("advisory",
                                          "shadow"):
                verdict = "FAIL"
            if entry is not None \
                    and verdict in ("PASS", "FAIL"):
                # Duck verdict: name=verdict pairs were
                # last-wins; a duplicate pair refuses.
                if rid in verdicts:
                    duplicates.append(rid)
                verdicts[rid] = verdict
            else:
                duplicates.append(pair)
    return verdicts, duplicates


def _actions_gates_evidence(doc, what, binding):
    """Validate an actions_final_gates_evidence document ->
    gates dict shaped like run_final_gates' return. The
    document is the CI producer's record: packet binding,
    run identity, the verbatim checks line and the
    file_sha256 final_gates printed in that run. Shape or
    binding defects refuse here; film-hash and plan-frames
    equality are judged in release_check against the
    snapshot, where those facts live."""
    problems = _binding_problems(doc, what, binding)
    if doc.get("schema") != 1:
        problems.append(f"{what} schema is not 1")
    run_id = doc.get("run_id")
    if not isinstance(run_id, int) or isinstance(run_id, bool) \
            or run_id <= 0:
        problems.append(
            f"{what} carries no positive integer run_id — "
            "Actions evidence without its run is declaration")
    if doc.get("conclusion") != "success":
        problems.append(
            f"{what} run conclusion is "
            f"{doc.get('conclusion')!r}, not success")
    film_sha = doc.get("film_sha256")
    if not _SHA256.match(str(film_sha or "")):
        problems.append(
            f"{what} carries no film_sha256 — the judged "
            "bytes are unnamed")
    checks_line = doc.get("checks_line")
    if not isinstance(checks_line, str) \
            or not checks_line.startswith("checks: "):
        problems.append(
            f"{what} carries no verbatim checks line")
        checks_line = ""
    if problems:
        raise ReleaseRefused("; ".join(problems))
    verdicts, duplicates = _parse_final_gates_output(
        checks_line + "\n")
    return {
        "verdicts": verdicts,
        "exit_code": 0,
        "file_sha256": film_sha,
        "duplicate_checks": duplicates,
        "output": checks_line,
        "run_id": run_id,
        "plan_frames": doc.get("plan_frames"),
    }



def _actions_check_render_evidence(doc, what, binding):
    """Validate an actions_check_render_evidence document ->
    {check_render.* id: PASS}. check_render ran inside the
    Actions render join on the exact film bytes; its
    outcomes file was deleted with the run artifacts
    (privacy), but the run log carries the producer's own
    summary lines verbatim. Evidence stands only when both
    lines are present exactly: the CHECK PASS line and
    'check_render outcomes: 0 lines, 0 blocking' — zero
    blocking outcomes across every section. Anyone with
    repo access can verify against the run log."""
    problems = _binding_problems(doc, what, binding)
    if doc.get("schema") != 1:
        problems.append(f"{what} schema is not 1")
    run_id = doc.get("run_id")
    if not isinstance(run_id, int) or isinstance(run_id, bool) \
            or run_id <= 0:
        problems.append(
            f"{what} carries no positive integer run_id")
    if doc.get("conclusion") != "success":
        problems.append(
            f"{what} run conclusion is "
            f"{doc.get('conclusion')!r}, not success")
    if not _SHA256.match(str(doc.get("film_sha256") or "")):
        problems.append(f"{what} carries no film_sha256")
    lines = doc.get("log_lines")
    if not isinstance(lines, list) or not all(
            isinstance(x, str) for x in lines):
        problems.append(f"{what} carries no log_lines list")
        lines = []
    if not any(x.startswith("CHECK PASS") for x in lines):
        problems.append(
            f"{what} log lines carry no CHECK PASS line")
    if not any(x.startswith(
            "check_render outcomes: 0 lines, 0 blocking")
            for x in lines):
        problems.append(
            f"{what} log lines do not prove zero blocking "
            "check_render outcomes")
    if problems:
        raise ReleaseRefused("; ".join(problems))
    return ({rid: "PASS" for rid in
             sorted(lc.CHECK_RENDER_PRODUCER_IDS)},
            doc["film_sha256"], run_id)



def run_final_gates(snapshot, plan_frames, audio_master=None,
                    spec=None):
    """Re-run final_gates.py on the snapshot. Returns
    ({final_gates.* id: verdict}, output). The runner is
    injectable in release_check() for tests; this is the
    production runner."""
    cmd = [sys.executable, "-B", str(HERE / "final_gates.py"),
           str(snapshot), "--plan-frames", str(plan_frames)]
    if audio_master:
        cmd += ["--audio-master", str(audio_master)]
    if spec:
        cmd += ["--spec", str(spec)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    out = proc.stdout + proc.stderr
    verdicts, duplicates = _parse_final_gates_output(out)
    sha_m = re.search(r"^file_sha256=([0-9a-f]{64})$", out, re.M)
    return {
        "verdicts": verdicts,
        "exit_code": proc.returncode,
        "file_sha256": sha_m.group(1) if sha_m else None,
        "duplicate_checks": duplicates,
        "output": out,
    }


def release_check(release_path, film_path, verdict_paths,
                  plan_frames, audio_master=None, spec=None,
                  repo=None, commit=None, snapshot_dir=None,
                  keep_snapshot=False, final_gates_runner=None,
                  final_package_sha256=None,
                  _allow_uncommitted_for_tests=False):
    """Recompute the release predicate. Returns the result
    dict on PASS; raises ReleaseRefused naming every reason
    on refusal. The film is snapshotted first and every leg
    judges the snapshot; with keep_snapshot the snapshot path
    rides in the result for the upload to stream, otherwise
    it is removed before returning."""
    if repo is not None and not commit:
        raise ReleaseRefused(
            "a repository was named without the commit the "
            "packet must match")
    if repo is None and not _allow_uncommitted_for_tests:
        raise ReleaseRefused(
            "no repository/commit named — the recompute "
            "judges committed packet bytes only; an "
            "uncommitted packet is declaration, not "
            "evidence (the CLI and youtube_upload always "
            "pass both)")
    if not verdict_paths:
        raise ReleaseRefused(
            "no verdict documents supplied — the blocking "
            "set cannot be recomputed from declarations")
    if not isinstance(plan_frames, int) \
            or isinstance(plan_frames, bool) \
            or plan_frames <= 0:
        raise ReleaseRefused(
            f"plan_frames {plan_frames!r} is not a positive "
            "integer — final_gates cannot be re-run without "
            "the plan's frame count")
    release = _load_json(
        _read_committed(repo, commit, release_path,
                        "release record").decode("utf-8"),
        "release record")
    binding = _release_binding(release)
    maps = []
    origins = {}
    gating_evidence = None
    actions_gates = None
    actions_check_render = None
    for vp in verdict_paths:
        doc = _load_json(
            _read_committed(repo, commit, vp,
                            f"verdict document {vp}")
            .decode("utf-8"),
            f"verdict document {vp}")
        if isinstance(doc, dict) and doc.get("kind") == \
                "actions_final_gates_evidence":
            if actions_gates is not None:
                raise ReleaseRefused(
                    "two actions_final_gates_evidence "
                    "documents supplied — one run judges "
                    "the film, never a choice of runs")
            actions_gates = _actions_gates_evidence(
                doc, f"verdict document {vp}", binding)
            continue
        if isinstance(doc, dict) and doc.get("kind") == \
                "actions_check_render_evidence":
            if actions_check_render is not None:
                raise ReleaseRefused(
                    "two actions_check_render_evidence "
                    "documents supplied")
            actions_check_render = \
                _actions_check_render_evidence(
                    doc, f"verdict document {vp}", binding)
            continue
        verdict_map, origin, evidence = \
            _verdicts_from_doc(
                doc, f"verdict document {vp}", binding)
        if origin == "gating":
            gating_evidence = evidence
        maps.append(verdict_map)
        for rid in verdict_map:
            origins[rid] = origin
    try:
        verdicts = lc.merge_check_verdicts(*maps)
    except ValueError as exc:
        raise ReleaseRefused(str(exc)) from exc

    film_path = Path(film_path)
    if not film_path.is_file():
        raise ReleaseRefused(f"film is missing: {film_path}")
    fd, snap_name = tempfile.mkstemp(
        prefix="release-snapshot-", suffix=".mp4",
        dir=str(snapshot_dir) if snapshot_dir else None)
    snapshot = Path(snap_name)
    try:
        digest = hashlib.sha256()
        with open(fd, "wb") as out, \
                film_path.open("rb") as src:
            while True:
                chunk = src.read(1024 * 1024)
                if not chunk:
                    break
                digest.update(chunk)
                out.write(chunk)
        film_sha = digest.hexdigest()

        problems = _release_record_problems(release, film_sha)
        # G: final_gates inputs come from the packet by
        # hash, not the caller's choice.
        fg = release.get("final_gates") \
            if isinstance(release, dict) else None
        if not isinstance(fg, dict) \
                or fg.get("plan_frames") != plan_frames:
            problems.append(
                "release record final_gates.plan_frames "
                f"{(fg or {}).get('plan_frames')!r} does "
                f"not equal the plan_frames judged "
                f"({plan_frames!r}) — the packet names "
                "the frame count, not the caller")
        audio_sha = None
        if audio_master and Path(audio_master).is_file():
            audio_sha = hashlib.sha256(
                Path(audio_master).read_bytes()).hexdigest()
        if not isinstance(fg, dict) \
                or not _SHA256.match(
                    str(fg.get("audio_master_sha256", ""))) \
                or fg.get("audio_master_sha256") != audio_sha:
            problems.append(
                "audio master does not hash to the "
                "release record's "
                "final_gates.audio_master_sha256 — the "
                "packet names the master by hash, not "
                "the caller")
        # A: producer-owned ids count only from their
        # producer's document. The thirteen gating ids
        # (gating_producers.py) and the conversion ids
        # (conversion_checks.py, incl. the deciding P2
        # precondition) declared in any other document
        # read INCOMPLETE — a declared PASS is not
        # evidence. F7 derives from the validated
        # cold_pass/owner_view record. No underived
        # gating id remains (UNDERIVED_GATING_IDS is
        # empty); the loop stays as the named rule.
        for rid, want_origin in (
                [(r, "gating")
                 for r in sorted(lc.GATING_PRODUCER_IDS)]
                + [(r, "conversion")
                   for r in sorted(
                       lc.CONVERSION_PRODUCER_IDS)]
                + [(r, "check_render")
                   for r in sorted(
                       lc.CHECK_RENDER_PRODUCER_IDS)]):
            if rid in verdicts \
                    and origins.get(rid) != want_origin \
                    and verdicts[rid] != "FAIL":
                # A declared FAIL stands (the safe
                # direction; an explicit FAIL is never
                # stage- or origin-dropped). PASS and
                # NOT_APPLICABLE outside the producer
                # document are declarations.
                if verdicts[rid] == "PASS" \
                        and lc.is_tier1(rid):
                    problems.append(
                        f"{rid} PASS was declared outside "
                        f"its producer's {want_origin} "
                        "document; it reads INCOMPLETE "
                        "at release")
                verdicts[rid] = "INCOMPLETE"
        # A gating producer that ran and could not judge
        # a TIER-1 id (INCOMPLETE) refuses by name at
        # release: absence of judgement is never a pass.
        # A demoted gating INCOMPLETE is reported in
        # advisory_incomplete, never refusing (tiering
        # 2026-12-16).
        for rid in sorted(lc.GATING_PRODUCER_IDS):
            if lc.is_tier1(rid) \
                    and verdicts.get(rid) == "INCOMPLETE" \
                    and origins.get(rid) == "gating":
                hint = ("; regenerate the gating "
                        "document with the current "
                        "producer (schema 2) after the "
                        "final_package seal"
                        if rid == "upload.caption_binding"
                        else "")
                problems.append(
                    f"{rid} recomputes INCOMPLETE from "
                    "its producer — the gating check "
                    "could not judge this packet" + hint)
        # Same-seal guarantee (tiering): a caption PASS
        # attests the final_package seal the producer
        # read (evidence.final_package_sha256); it
        # counts only when that digest IS the seal
        # being released, named by the caller from the
        # current state record. A replaced seal with a
        # stale verdict document refuses here, in the
        # recompute itself — not only on the upload
        # route's independent caption checks.
        if verdicts.get("upload.caption_binding") == \
                "PASS" and origins.get(
                    "upload.caption_binding") == "gating":
            judged = (gating_evidence or {}).get(
                "final_package_sha256")
            if not final_package_sha256:
                problems.append(
                    "upload.caption_binding PASS is not "
                    "bound to the seal being released — "
                    "the current final_package digest "
                    "was not named; absence is never a "
                    "pass")
            elif judged != final_package_sha256:
                problems.append(
                    "upload.caption_binding PASS judged "
                    f"final_package {judged}, not the "
                    "seal being released "
                    f"({final_package_sha256}) — "
                    "regenerate the gating document "
                    "against the current seal")
        for rid in sorted(lc.UNDERIVED_GATING_IDS):
            if verdicts.get(rid) == "PASS":
                problems.append(
                    f"{rid} has no producer emitting a "
                    "hash-bound verdict; its declared "
                    "PASS reads INCOMPLETE at release")
            verdicts[rid] = "INCOMPLETE"
        if actions_check_render is not None:
            cr_verdicts, cr_film_sha, cr_run = \
                actions_check_render
            if cr_film_sha != film_sha:
                problems.append(
                    "Actions check_render evidence judged "
                    f"film {cr_film_sha}, not the snapshot "
                    f"{film_sha} (run {cr_run})")
            for rid, verdict in cr_verdicts.items():
                if rid in verdicts \
                        and verdicts[rid] != verdict:
                    problems.append(
                        f"{rid} verdict conflict between "
                        "packet documents and Actions "
                        "check_render evidence")
                verdicts[rid] = verdict
                origins[rid] = "check_render"
        f7_ok = not _release_record_problems(
            release, film_sha)
        verdicts["stage.f7_final_film_cold_review"] = \
            "PASS" if f7_ok else "INCOMPLETE"

        if actions_gates is not None:
            gates = actions_gates
            gates_source = (
                f"github-actions run {gates['run_id']}")
            if gates.get("plan_frames") != plan_frames:
                problems.append(
                    "Actions final_gates evidence judged "
                    f"plan_frames {gates.get('plan_frames')!r}"
                    f", not the packet's {plan_frames!r}")
        else:
            runner = final_gates_runner or run_final_gates
            gates = runner(snapshot, plan_frames,
                           audio_master=audio_master,
                           spec=spec)
            gates_source = "local re-run"
        gate_verdicts = dict(gates.get("verdicts") or {})
        # Omitted demoted final gates (loudness,
        # av_parity) read INCOMPLETE and are reported
        # advisory — absence is reported, never silent
        # and never blocking (tiering 2026-12-16).
        for rid in FINAL_GATES_IDS:
            if rid not in gate_verdicts \
                    and not lc.is_tier1(rid):
                gate_verdicts[rid] = "INCOMPLETE"
        if not gates.get("file_sha256"):
            problems.append(
                "final_gates reported no file_sha256 — "
                "the judged bytes are unproven; absence "
                "never skips the byte check")
        elif gates["file_sha256"] != film_sha:
            problems.append(
                "final_gates judged bytes hashing to "
                f"{gates['file_sha256']}, not the snapshot "
                f"{film_sha}")
        # Tiering: only tier-1 final_gates verdicts are
        # required evidence; a missing demoted gate is
        # reported through advisory_incomplete below,
        # never refusing release.
        missing_gates = [rid for rid in FINAL_GATES_IDS
                         if lc.is_tier1(rid)
                         and rid not in gate_verdicts]
        if missing_gates:
            # The --audio-master hint names its own gate
            # only: appended unconditionally, a missing
            # flash verdict (the ADVISORY-FAIL parse
            # refusal) read as an audio-master wiring
            # defect although the command supplied it.
            hint = (" (sync_offset needs --audio-master)"
                    if "final_gates.sync_offset"
                    in missing_gates else "")
            problems.append(
                "final_gates produced no verdict for "
                + ", ".join(missing_gates)
                + hint + " — absence is never a pass")
        if gates.get("duplicate_checks"):
            problems.append(
                "final_gates output carries duplicate or "
                "malformed check pairs "
                f"({gates['duplicate_checks']!r}) — "
                "refused, never last-wins")
        # Tiering (2026-12-16): a demoted final_gates
        # FAIL (loudness, av_parity, eye_framing is
        # tier 1) is reported through category_report's
        # advisory_findings and never blocks here — the
        # registry tier decides, mirroring release_ready.
        # final_gates still exits 1 on ANY default-gate
        # failure, so that exact exit is excused only
        # when a demoted FAIL the child itself emitted
        # explains it (review 8): a demoted INCOMPLETE —
        # including one inserted above for an omitted
        # gate — never explains a nonzero exit, and any
        # other nonzero exit is an abnormal termination,
        # refused as unjudged bytes, never a pass.
        failed_gates = [
            rid for rid, v in gate_verdicts.items()
            if v != "PASS" and lc.is_tier1(rid)]
        demoted_failed = [
            rid for rid, v in gate_verdicts.items()
            if v == "FAIL" and not lc.is_tier1(rid)]
        exit_code = gates.get("exit_code")
        if failed_gates or (
                exit_code != 0
                and not (exit_code == 1
                         and demoted_failed)):
            problems.append(
                "final_gates FAIL on the exact upload bytes: "
                + (", ".join(sorted(failed_gates))
                   or f"exit {gates.get('exit_code')}"))
        # The judged final_gates verdicts (Actions evidence
        # or local re-run) supersede any declared
        # final_gates verdict in the packet; every other
        # verdict stands as the producers emitted it.
        recomputed = {rid: v for rid, v in verdicts.items()
                      if not rid.startswith("final_gates.")}
        recomputed.update(gate_verdicts)
        report = lc.category_report(
            recomputed, stage="final_package",
            episode=binding["episode"])
        if not lc.release_ready(report):
            for category, outcome in \
                    report["categories"].items():
                if outcome != "PASS":
                    problems.append(
                        f"category {category} recomputes "
                        f"{outcome}, not PASS")
            if report["preconditions"] != "PASS":
                problems.append(
                    "preconditions recompute "
                    f"{report['preconditions']}, not PASS")
            if report.get("blocking_today") != "PASS":
                problems.append(
                    "blocking_today side class recomputes "
                    f"{report.get('blocking_today')}, not "
                    "PASS — no side class decides under "
                    "tiering")
            if report.get("na_refused"):
                problems.append(
                    "NOT_APPLICABLE refused for "
                    + ", ".join(report["na_refused"])
                    + " — no registry grandfather entry; "
                    "unjudged content is not a pass")
            for rid, entry in report["non_category"].items():
                # A carve-out NOT_APPLICABLE stands only
                # under a registry na_allowed entry;
                # production_line has none after era
                # deletion family 6.
                if entry["disposition"] == "carve_out" \
                        and lc.is_tier1(rid) \
                        and entry["verdict"] != "PASS" \
                        and not (
                            entry["verdict"]
                            == "NOT_APPLICABLE"
                            and lc.CHECK_REGISTRY[rid]
                            .get("na_allowed")):
                    problems.append(
                        f"carve-out {rid} recomputes "
                        f"{entry['verdict']}, not PASS")
        if problems:
            raise ReleaseRefused(
                "release refused:\n- " + "\n- ".join(problems))
        result = {
            "ok": True,
            "film_sha256": film_sha,
            "commit": commit,
            "categories": report["categories"],
            "preconditions": report["preconditions"],
            "non_category": report["non_category"],
            "advisory_findings": report["advisory_findings"],
            "advisory_incomplete":
                report["advisory_incomplete"],
            "tier1_members": report["tier1_members"],
            "final_gates": {
                rid: gate_verdicts[rid]
                for rid in FINAL_GATES_IDS
                if rid in gate_verdicts},
            "final_gates_source": gates_source,
            "final_package_sha256":
                final_package_sha256,
            "cold_pass_by": release["cold_pass"]["by"],
            "owner_approved": True,
        }
        if keep_snapshot:
            result["snapshot_path"] = str(snapshot)
        return result
    finally:
        if not keep_snapshot and snapshot.exists():
            snapshot.unlink()


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Recompute the lean-contract release "
                    "predicate: categories from the packet's "
                    "per-check verdicts at the committed "
                    "commit, final_gates re-run on a snapshot "
                    "of the exact film bytes, independent "
                    "cold pass + owner approval bound to the "
                    "same hash. Declarations are ignored.")
    ap.add_argument("--release", required=True,
                    help="release.json in the packet")
    ap.add_argument("--film", required=True)
    ap.add_argument("--verdicts", action="append",
                    required=True,
                    help="a producer verdict document "
                         "(repeatable)")
    ap.add_argument("--plan-frames", type=int, required=True)
    ap.add_argument("--audio-master", required=True,
                    help="the audio master the film was "
                         "assembled from (sync_offset leg)")
    ap.add_argument("--spec")
    ap.add_argument("--final-package-sha256",
                    help="digest of the final_package "
                         "seal being released, from the "
                         "current state record — the "
                         "caption verdict must have "
                         "judged exactly this seal; "
                         "omit it and pass --state to "
                         "read the digest from the "
                         "state record instead")
    ap.add_argument("--state",
                    help="episode state record; its "
                         "final_package seal digest is "
                         "the release authorization "
                         "when --final-package-sha256 "
                         "is omitted (both given must "
                         "agree)")
    ap.add_argument("--repo", required=True,
                    help="repository holding the packet")
    ap.add_argument("--commit", required=True,
                    help="commit the packet bytes must match")
    ap.add_argument("--snapshot-dir")
    ap.add_argument("--keep-snapshot", action="store_true",
                    help="keep the judged snapshot and print "
                         "its path (the upload streams it)")
    args = ap.parse_args(argv)
    final_package_sha256 = args.final_package_sha256
    if args.state:
        try:
            record = json.loads(
                Path(args.state).read_text(
                    encoding="utf-8"))
            state_digest = record.get(
                "stages", {}).get(
                    "final_package", {}).get("sha256")
        except (OSError, ValueError, AttributeError) \
                as exc:
            print(f"refusing: the state record "
                  f"{args.state} cannot supply the "
                  f"final_package digest: {exc}",
                  file=sys.stderr)
            return 1
        if not state_digest:
            print(f"refusing: the state record "
                  f"{args.state} carries no "
                  f"final_package seal digest",
                  file=sys.stderr)
            return 1
        if final_package_sha256 and \
                final_package_sha256 != state_digest:
            print("refusing: --final-package-sha256 "
                  f"({final_package_sha256}) disagrees "
                  "with the state record's "
                  f"final_package seal ({state_digest})",
                  file=sys.stderr)
            return 1
        final_package_sha256 = state_digest
    try:
        result = release_check(
            args.release, args.film, args.verdicts,
            args.plan_frames, audio_master=args.audio_master,
            spec=args.spec, repo=args.repo,
            commit=args.commit,
            snapshot_dir=args.snapshot_dir,
            keep_snapshot=args.keep_snapshot,
            final_package_sha256=
            final_package_sha256)
    except ReleaseRefused as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
