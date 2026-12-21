#!/usr/bin/env python3
"""WS4 release recompute (lean-contract migration, 2026-12-10).

The release gate RECOMPUTES; it never reads declarations.
Verdict 6 attack 10 / verdict 5 A4 (executed): the proposed
release.json carried C1-C4 as committed declarations, nothing
bound the preflight record by hash or re-ran the blocking set
at upload, and the hash-comparing release_check accepted a
final_gates FAIL, a REJECTED cold pass and approved=false.
This module is the closure:

- The six gates are recomputed here from the packet's
  per-check verdicts (lean_contract.category_report +
  release_ready): only each gate's core evidence checks
  decide it; every other check is advisory/report-only
  (owner approved 2026-12-19). Any category verdict
  declared in release.json is ignored — a declared PASS
  over a core FAIL refuses.
- The verdict documents and release.json must be the bytes
  committed at the named commit (git blob equality), so the
  verdicts judged are the verdicts on record, not a working
  tree edit made after the fact.
- final_gates judges the exact film bytes: always
  RE-RUN here on an immutable snapshot with
  --require-film-checks (six-gate fix round 2, item 16:
  the Actions-evidence bypass is deleted — a synthesized
  actions_final_gates_evidence /
  actions_check_render_evidence document is refused, never
  accepted in place of recomputation; check_render
  verdicts count only from check_render's origin-bound
  producer record). The eye-framing inputs the re-run
  judges are hash-bound to the preflight record's
  shotlist_sha256 / pool_sha256, never caller-chosen
  paths (item 6).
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
- Comparison evidence (verifier item 8): stage.m1_
  comparison_evidence is a deciding claim_binding member
  whose verdict counts only from the gating producer's
  document, where it is recomputed from the packet's
  typed transcript + comments artifacts (or M1 waiver) —
  missing comparison evidence blocks release even if the
  comparison stage sealed before the check existed or
  the artifacts were deleted after sealing.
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
    "render.preflight_binding": "render_inputs_sha256",
}


def _producer_origin(doc, verdicts, what):
    """Which producer a verdict document is, by its kind.

    The gating-producers document owns exactly
    GATING_PRODUCER_IDS (count equality — the producer
    always emits all ten, INCOMPLETE where an input is
    missing, so a partial document is not its output)
    and must carry the evidence hash for every PASS.
    The conversion document owns only conversion ids.
    Any other document is generic: its verdicts for
    producer-owned ids are declarations and read
    INCOMPLETE at release (see release_check)."""
    kind = doc.get("kind")
    if kind == "gating_verdicts":
        if doc.get("schema") != 1 \
                or set(verdicts) != lc.GATING_PRODUCER_IDS:
            raise ReleaseRefused(
                f"{what} claims kind gating_verdicts but "
                "does not carry schema 1 and exactly the "
                "twelve gating-producer ids — not the "
                "producer's output")
        evidence = doc.get("evidence")
        if not isinstance(evidence, dict):
            raise ReleaseRefused(
                f"{what} is a gating_verdicts document "
                "with no evidence hashes — the bytes "
                "judged are unnamed")
        for rid, verdict in sorted(verdicts.items()):
            field = _GATING_EVIDENCE[rid]
            value = str(evidence.get(field, ""))
            if verdict == "PASS" and (
                    not _SHA256.match(value)
                    or value == "0" * 64):
                raise ReleaseRefused(
                    f"{what}: {rid} PASS carries no "
                    f"evidence.{field} hash (absent, "
                    "malformed or zero placeholder) — a "
                    "PASS over unnamed bytes is declaration")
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
        # Same evidence hash block as the gating
        # producer (item 17): a conversion PASS names
        # the bytes it judged, or it is declaration.
        evidence = doc.get("evidence")
        judged = str((evidence or {}).get(
            "judged_sha256", "")) \
            if isinstance(evidence, dict) else ""
        if any(v == "PASS" for v in verdicts.values()) \
                and (not _SHA256.match(judged)
                     or judged == "0" * 64):
            raise ReleaseRefused(
                f"{what}: conversion PASS carries no "
                "evidence.judged_sha256 hash (absent, "
                "malformed or zero placeholder) — a PASS "
                "over unnamed bytes is declaration")
        return "conversion"
    return "generic"


def _verdicts_from_doc(doc, what, binding):
    """One verdict document -> ({registry id: verdict},
    origin). Origin names the producer shape the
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
        return verdicts, _producer_origin(doc, verdicts, what)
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
        return lc.merge_check_verdicts(out), 'check_render'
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
        # Round 3 O3: advisory-only conflicts report,
        # never refuse (align producer_verdict_problems).
        if conflicts and (
                any(rid in repr(conflicts)
                    for rid in lc.CORE_IDS)
                or not isinstance(conflicts, (list, dict))):
            raise ReleaseRefused(
                f"{what} records verdict conflicts "
                f"({conflicts!r}) — refused, never last-wins")
        # Producer origin is proven, not claimed: the
        # preflight record's record_sha256 self-hash
        # (still_preflight seal_record canonical form)
        # must recompute over the record as supplied —
        # a hand-typed check_verdicts map wearing the
        # record shape refuses (item 17).
        stored = doc.get("record_sha256")
        canonical = (json.dumps(
            {k: v for k, v in doc.items()
             if k != "record_sha256"},
            sort_keys=True, ensure_ascii=False, indent=2,
            allow_nan=False) + "\n").encode()
        if not isinstance(stored, str) \
                or hashlib.sha256(canonical).hexdigest() \
                != stored:
            raise ReleaseRefused(
                f"{what} carries no valid record_sha256 "
                "self-hash — hand-typed preflight verdicts "
                "are declaration, not the producer record")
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
        return verdicts, 'preflight'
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


_OWNER_NEGATIVE_WORDS = frozenset({
    "no", "not", "never", "disapprove", "disapproved",
    "reject", "rejected", "can't", "cannot", "redo",
    "don't", "doesn't", "didn't", "won't", "wouldn't",
    "shouldn't", "isn't", "aren't", "hold", "wait",
    "stop", "نه", "نشه", "نیست", "نشود", "نکن",
    "نکردم", "fix", "repair", "broken", "unwatchable",
    "خراب", "خرابه", "but", "ولی"})
_OWNER_NEGATIVE_PHRASES = (
    "منتشر نکن", "منتشر نشود", "رد می‌کنم", "رد میکنم",
    "تایید نیست", "تایید نمی", "تایید نمی‌کنم",
    "تایید نمیکنم", "نمی‌کنم", "نمیکنم",
    "do not publish", "don't publish", "don't approve",
    "not approved", "fix it", "fix them", "fix this",
    "only after", "publish after",
    "after legal review", "after corrections",
    "درست کن", "درستش کن", "اصلاح کن")
_OWNER_AFFIRMATIVE_WORDS = frozenset({
    "approve", "approved", "publish", "yes", "ok",
    "okay", "تایید", "تاییده", "منتشر", "خوبه", "اوکی",
    "بله", "آره"})


def _owner_message_affirmative(message):
    """Whole-word affirmative matching (item 19): a
    substring scan read 'eyes'/'broken' as yes/ok and
    missed disapprove/reject/can't/cannot/redo/no/not
    and the Persian negatives. Negatives win; an
    affirmative whole word must be present."""
    low = " ".join(str(message).casefold()
                   .replace("\u2019", "'").split())
    # CodeRabbit 6434664890: benign "no X needed/problem"
    # clauses are not negation of the approval.
    # Only complete benign clauses: "no issues have
    # been resolved; publish after corrections" keeps
    # its negation (CodeRabbit 6437057142).
    low = re.sub(
        r"\bno (?:changes? needed|problems?|issues?"
        r"|objections?)(?: found| at all| remains?)?"
        r"(?=\s*(?:[.!;,]|$))", "", low)
    if "?" in low or "\u061f" in low:
        return False  # a question never approves
    if any(phrase in low
           for phrase in _OWNER_NEGATIVE_PHRASES):
        return False
    words = re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)?",
                       low, re.UNICODE)
    if any(w in _OWNER_NEGATIVE_WORDS for w in words):
        return False
    return any(w in _OWNER_AFFIRMATIVE_WORDS
               for w in words)


def _triage_problems(findings, film_sha, what):
    """F7 triage ACCEPTED is severity-aware (item 21):
    a viewer-breaking / BLOCKER finding cannot be
    ACCEPTED-deferred — it needs FIXED bound to the
    current film hash or REFUTED/REJECTED with
    evidence. Lower severity may defer only named
    (id or finding text present). Findings with no
    severity recorded are lower severity (closed
    packets' triage is not reopened)."""
    problems = []
    if findings is None:
        return problems
    if not isinstance(findings, list):
        return [f"{what} findings is not a list — the "
                "triage cannot be judged"]
    for row in findings:
        if not isinstance(row, dict):
            problems.append(
                f"{what} finding {row!r} is not a "
                "structured row")
            continue
        disp = str(row.get("disposition") or "").upper()
        severity = str(row.get("severity")
                       or row.get("class") or "").casefold()
        sev = severity.replace("_", "-")
        blocker = sev in (
            "blocker", "blocking", "viewer-breaking",
            "viewer breaking", "critical", "high")
        # Severity allowlist (round 5): only named
        # advisory severities (or unrecorded legacy)
        # may defer; major/ship-blocking/unknown refuse.
        advisory_sev = sev in (
            "", "advisory", "cosmetic", "low", "minor",
            "nit", "next-time", "next time")
        name = row.get("id") or row.get("finding")
        # Legacy spelling (CodeRabbit 6430690138): a
        # named ACCEPTED finding with fix evidence
        # re-verified on the current film is FIXED in
        # substance — the stage contract accepts it, so
        # judge that predicate before the deferral
        # allowlist. Without the verified fix, a
        # non-advisory ACCEPTED still refuses below.
        if disp == "ACCEPTED" and name and str(
                row.get("fix_evidence") or "").strip() \
                and row.get(
                    "reverified_film_sha256") == film_sha:
            continue
        if disp == "ACCEPTED" and not advisory_sev:
            problems.append(
                f"{what} finding {name!r} is "
                f"{severity} but ACCEPTED-deferred — a "
                "viewer-breaking finding needs FIXED "
                "bound to the current film hash or "
                "REFUTED with evidence, never deferral")
        elif disp == "ACCEPTED" and not name:
            problems.append(
                f"{what} ACCEPTED finding is unnamed — "
                "a deferred finding must be named")
        elif disp == "FIXED" and row.get(
                "reverified_film_sha256") != film_sha:
            problems.append(
                f"{what} finding {name!r} is FIXED but "
                "not bound to the current film hash — "
                "the fix was verified on other bytes")
        elif disp in ("REFUTED", "REJECTED") and not str(
                row.get("evidence") or "").strip():
            problems.append(
                f"{what} finding {name!r} is {disp} "
                "with no evidence — refutation without "
                "evidence is declaration")
        elif disp not in ("ACCEPTED", "FIXED",
                          "REFUTED", "REJECTED"):
            # Round 3 L3: OPEN/DEFERRED/unknown/empty
            # disposition never silently passes. A
            # blocker with no disposition refuses; an
            # explicit unresolved disposition refuses at
            # any severity. No severity + no disposition
            # is the closed-packet shape, not reopened.
            if not advisory_sev or (disp and not sev):
                problems.append(
                    f"{what} finding {name!r} has "
                    f"unresolved disposition {disp!r} "
                    f"(severity {severity or 'unrecorded'})"
                    " — an open finding never releases")
    return problems


def _release_record_problems(release, film_sha,
                             plan_frames=None,
                             release_dir=None):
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
        # film.duration_s must agree with the plan's
        # frame count at 30 fps (item 18): a duration
        # typed to match a sample's coverage refuses.
        if plan_frames is not None and isinstance(
                film_dur, (int, float)) and film_dur > 0 \
                and abs(film_dur - plan_frames / 30.0) \
                > max(2.0, 0.01 * film_dur):
            problems.append(
                f"film.duration_s {film_dur}s does not "
                f"agree with plan_frames {plan_frames} "
                f"at 30 fps ({plan_frames / 30.0:.3f}s) — "
                "the record's duration is not the "
                "planned film's")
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
        if not _SHA256.match(str(rev_sha or "")) \
                or rev_sha == "0" * 64:
            # None == None is never coverage (item 18).
            problems.append(
                "cold_pass reviewed_sha256 is not a "
                "valid sha256 — the reviewed bytes are "
                "unnamed")
        elif rev_sha != film_sha:
            # Proxy exception (2026-12-18): only with
            # recorded lineage — source sha+duration,
            # proxy sha+duration, exact offset ranges
            # covering the whole film. A bare source
            # hash claim is not lineage.
            lin = cold.get("review_copy_lineage")
            ok = isinstance(lin, dict) and \
                _SHA256.match(str(
                    lin.get("source_sha256") or "")) and \
                _SHA256.match(str(
                    lin.get("proxy_sha256") or "")) and \
                lin.get("source_sha256") == film_sha and \
                lin.get("proxy_sha256") == rev_sha and \
                isinstance(film_dur, (int, float)) and \
                isinstance(lin.get("source_duration_s"),
                           (int, float)) and \
                abs(lin["source_duration_s"] - film_dur) <= max(
                    2.0, 0.01 * film_dur) and \
                isinstance(lin.get("proxy_duration_s"),
                           (int, float)) and \
                isinstance(rev_dur, (int, float)) and \
                abs(lin["proxy_duration_s"] - rev_dur) <= max(
                    2.0, 0.01 * rev_dur)
            offsets = lin.get("offsets") if ok else None
            if ok:
                try:
                    spans = sorted(
                        (float(a), float(b))
                        for a, b in offsets)
                    ok = bool(spans) and spans[0][0] <= 2.0 \
                        and spans[-1][1] >= film_dur - 2.0 \
                        and all(spans[i + 1][0]
                                <= spans[i][1] + 2.0
                                for i in range(
                                    len(spans) - 1))
                except (TypeError, ValueError):
                    ok = False
            if ok:
                # The proxy allowance stays, but the
                # proxy file itself must be present and
                # hash to the lineage (item 18): lineage
                # over a file that does not exist is
                # declaration.
                proxy_rel = lin.get("proxy_path") or \
                    lin.get("proxy_file")
                proxy_path = None
                if isinstance(proxy_rel, str) \
                        and proxy_rel.strip():
                    cand = Path(proxy_rel)
                    if not cand.is_absolute() \
                            and release_dir is not None:
                        cand = Path(release_dir) / cand
                    if cand.is_file():
                        proxy_path = cand
                if proxy_path is None or hashlib.sha256(
                        proxy_path.read_bytes()
                        ).hexdigest() != rev_sha:
                    ok = False
                else:
                    # Round 3 L8: typed proxy duration is
                    # declaration — probe the file itself.
                    # A 10-byte non-film proxy refuses.
                    try:
                        _pr = subprocess.run(
                            ["ffprobe", "-v", "error",
                             "-show_entries",
                             "format=duration", "-of",
                             "csv=p=0", str(proxy_path)],
                            capture_output=True, text=True,
                            timeout=60)
                        _pd = float(_pr.stdout.strip())
                    except (OSError, ValueError,
                            subprocess.TimeoutExpired):
                        _pd = None
                    if _pd is None or abs(
                            _pd - rev_dur) > max(
                                2.0, 0.01 * rev_dur):
                        ok = False
            if not ok:
                problems.append(
                    "cold_pass reviewed_sha256 is neither "
                    "the film nor a review copy with "
                    "recorded lineage (source sha+duration, "
                    "proxy sha+duration, offsets covering "
                    "the whole film, proxy file present "
                    "hashing to proxy_sha256) bound to "
                    "the film hash")
        problems.extend(_triage_problems(
            cold.get("findings"), film_sha, "cold_pass"))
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
        if isinstance(message, str) and message.strip():
            if not _owner_message_affirmative(message):
                problems.append(
                    "owner_view.owner_message is not an "
                    "affirmative approval (a negative or "
                    "non-committal message never approves, "
                    "whatever approved=true declares)")
        day = owner.get("date")
        valid_day = False
        if isinstance(day, str) and re.fullmatch(
                r"\d{4}-\d{2}-\d{2}", day[:10] or ""):
            import datetime
            try:
                parsed = datetime.date.fromisoformat(day[:10])
                valid_day = parsed <= datetime.date.today()
            except ValueError:
                valid_day = False
        if not valid_day:
            problems.append(
                "owner_view carries no valid past-or-today "
                "date (owner_view.date, the date of "
                "the owner message)")
        # Identity: by + recorded owner must both exist
        # and match. Residual limit: this binds the
        # record's identity fields; authorship of the
        # message cannot be cryptographically proven
        # without a signed owner channel.
        owner_by = _identity(owner.get("by"))
        recorded = _identity(
            (release.get("owner") or {}).get("by")
            if isinstance(release.get("owner"), dict)
            else release.get("owner_identity"))
        if not owner_by or not recorded \
                or owner_by != recorded:
            problems.append(
                "owner_view.by and the recorded owner "
                "identity must both be present and match "
                f"(by={owner.get('by')!r})")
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
    PASS: category_report records a non-core FAIL in
    advisory_findings and it never blocks release_ready.
    ADVISORY-FAIL on a core gate-evidence check is
    malformed and refuses: spelling cannot demote a
    gate. ADVISORY-PASS is not in the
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
                # Legacy flash leg deleted 2026-12-14:
                # accept and drop, never refuse a closed
                # episode's evidence for it.
                continue
            rid = f"final_gates.{name}"
            entry = lc.CHECK_REGISTRY.get(rid)
            if entry is not None \
                    and verdict == "ADVISORY-FAIL" \
                    and entry["role"] != "core":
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


_RENDER_INPUTS_RELS = (
    "gates/preflight-record.json",
    "gates/samples-record.json",
    "gates/shotlist.json",
    "gates/manifest.json",
    "project/src/data.json")


def _render_inputs_digest(root):
    """gating_producers._render_inputs_digest, recomputed
    here over a candidate tree root so the evidence hash
    is compared, never trusted."""
    digest = hashlib.sha256()
    found = False
    for rel in _RENDER_INPUTS_RELS:
        path = Path(root) / rel
        if path.is_file():
            found = True
            digest.update(rel.encode())
            digest.update(b"\0")
            digest.update(path.read_bytes())
            digest.update(b"\0")
    return digest.hexdigest() if found else None


def _packet_evidence_index(release_dir):
    """{sha256: [paths]} for every small file under the
    packet directory, plus render-inputs digests for
    every subtree root. Gating evidence hashes are
    compared against these committed packet files /
    binding inputs (item 17) — a hand-typed hash that
    matches nothing in the packet refuses."""
    index = {}
    base = Path(release_dir)
    if not base.is_dir():
        return index
    for path in sorted(base.rglob("*")):
        if ".git" in path.parts or not path.is_file():
            continue
        try:
            # CodeRabbit 6434664890: no size exclusion —
            # explicitly named conversion inputs >32 MiB
            # must verify; stream the hash.
            _h = hashlib.sha256()
            with open(path, "rb") as _f:
                for _chunk in iter(
                        lambda: _f.read(1 << 20), b""):
                    _h.update(_chunk)
            digest = _h.hexdigest()
        except OSError:
            continue
        index.setdefault(digest, []).append(path)
    for path in sorted(base.rglob("*")):
        if ".git" in path.parts or not path.is_dir():
            continue
        digest = _render_inputs_digest(path)
        if digest:
            index.setdefault(digest, []).append(path)
    digest = _render_inputs_digest(base)
    if digest:
        index.setdefault(digest, []).append(base)
    return index


def _conversion_evidence_problems(evidence, release_dir,
                                  repo, commit):
    """Recompute the conversion producer's aggregate
    digest from committed packet bytes (CodeRabbit
    6430690138). The producer hashes each judged input
    as path, NUL, bytes, NUL; its evidence names every
    input (path + own sha256). Each named input must
    match a committed packet file by hash, and the
    aggregate recomputed over those bytes in the
    producer's order must equal judged_sha256 — a
    normal conversion PASS verifies, a typed digest
    does not."""
    evidence = evidence if isinstance(evidence, dict) \
        else {}
    judged = str(evidence.get("judged_sha256", ""))
    inputs = evidence.get("judged_inputs")
    if not isinstance(inputs, list) or not inputs:
        return ["conversion PASS evidence carries no "
                "judged_inputs — the aggregate "
                "judged_sha256 cannot be recomputed from "
                "committed packet bytes"]
    index = _packet_evidence_index(release_dir)
    digest = hashlib.sha256()
    problems = []
    for item in inputs:
        if not isinstance(item, dict) \
                or not isinstance(item.get("path"), str) \
                or not _SHA256.match(
                    str(item.get("sha256", ""))):
            problems.append(
                f"conversion judged input {item!r} is "
                "not {path, sha256} — the judged bytes "
                "are unnamed")
            continue
        paths = [q for q in index.get(item["sha256"], [])
                 if q.is_file()]
        raw_path = None
        for q in paths:
            try:
                _h = hashlib.sha256()
                with open(q, "rb") as _f:
                    for _chunk in iter(
                            lambda: _f.read(1 << 20), b""):
                        _h.update(_chunk)
            except OSError:
                continue
            if _h.hexdigest() != item["sha256"]:
                continue
            if repo is not None:
                try:
                    if hashlib.sha256(_committed_bytes(
                            repo, commit, q)).hexdigest() \
                            != item["sha256"]:
                        continue
                except ReleaseRefused:
                    continue
            raw_path = q
            break
        if raw_path is None:
            problems.append(
                f"conversion judged input "
                f"{item['path']!r} ({item['sha256']}) "
                "matches no committed packet file — "
                "fabricated judged bytes are declaration")
            continue
        digest.update(item["path"].encode())
        digest.update(b"\0")
        with open(raw_path, "rb") as _f:
            for _chunk in iter(
                    lambda: _f.read(1 << 20), b""):
                digest.update(_chunk)
        digest.update(b"\0")
    if not problems and digest.hexdigest() != judged:
        problems.append(
            f"conversion PASS evidence.judged_sha256 "
            f"{judged} does not recompute from its "
            "judged inputs' committed bytes — the "
            "aggregate is declaration")
    return problems


def _evidence_bound_problems(evidence, verdicts, binding,
                             release_dir, repo, commit):
    """Every gating PASS evidence hash must match a
    committed packet file (or the binding inputs hash,
    or a recomputed render-inputs digest over a packet
    subtree). Zero placeholders already refused in
    _producer_origin."""
    problems = []
    index = None
    for rid, verdict in sorted(verdicts.items()):
        if verdict != "PASS":
            continue
        field = _GATING_EVIDENCE[rid]
        value = str((evidence or {}).get(field, ""))
        # Round 3 L7: evidence typed equal to
        # inputs_sha256 is NOT skipped — it must match
        # a committed packet file like every hash.
        if index is None:
            index = _packet_evidence_index(release_dir)
        paths = index.get(value)
        if not paths:
            problems.append(
                f"{rid} PASS evidence.{field} {value} "
                "matches no committed packet file or "
                "binding input — a hand-typed evidence "
                "hash is declaration")
            continue
        if repo is not None:
            # The matched bytes must be the committed
            # bytes, not a working-tree plant.
            ok = False
            for path in paths:
                try:
                    if path.is_dir():
                        ok = all(
                            _committed_bytes(
                                repo, commit, path / rel)
                            == (path / rel).read_bytes()
                            for rel in _RENDER_INPUTS_RELS
                            if (path / rel).is_file())
                    else:
                        ok = _committed_bytes(
                            repo, commit, path) \
                            == path.read_bytes()
                except (ReleaseRefused, OSError):
                    ok = False
                if ok:
                    break
            if not ok:
                problems.append(
                    f"{rid} PASS evidence.{field} "
                    "matches only uncommitted packet "
                    "bytes — the recompute judges the "
                    "committed packet")
    return problems


def run_final_gates(snapshot, plan_frames, audio_master=None,
                    spec=None, eye_shotlist=None,
                    eye_pool=None, eye_manifest=None,
                    counter_shotlist=None,
                    counter_manifest=None):
    """Re-run final_gates.py on the snapshot. Returns
    ({final_gates.* id: verdict}, output). The runner is
    injectable in release_check() for tests; this is the
    production runner."""
    cmd = [sys.executable, "-B", str(HERE / "final_gates.py"),
           str(snapshot), "--plan-frames", str(plan_frames),
           "--require-film-checks"]
    if audio_master:
        cmd += ["--audio-master", str(audio_master)]
    if spec:
        cmd += ["--spec", str(spec)]
    if eye_shotlist and eye_pool:
        cmd += ["--eye-shotlist", str(eye_shotlist),
                "--eye-pool", str(eye_pool)]
        if eye_manifest:
            cmd += ["--eye-manifest", str(eye_manifest)]
    if counter_shotlist and counter_manifest:
        cmd += ["--counter-shotlist", str(counter_shotlist),
                "--counter-manifest", str(counter_manifest)]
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
    gating_verdicts = {}
    conversion_docs = []  # (evidence, verdicts) per doc
    check_render_hashes = []
    advisory_rows = []
    preflight_hashes = {}
    release_dir = Path(release_path).resolve().parent
    for vp in verdict_paths:
        doc = _load_json(
            _read_committed(repo, commit, vp,
                            f"verdict document {vp}")
            .decode("utf-8"),
            f"verdict document {vp}")
        if isinstance(doc, dict) and doc.get("kind") in (
                "actions_final_gates_evidence",
                "actions_check_render_evidence"):
            # Item 16: the Actions-evidence bypass is
            # deleted. A synthesized Actions document
            # refuses; final_gates always re-runs
            # locally on the immutable snapshot and
            # check_render verdicts count only from
            # its origin-bound producer record.
            raise ReleaseRefused(
                f"verdict document {vp} is "
                f"{doc.get('kind')} — Actions evidence "
                "no longer replaces recomputation; "
                "final_gates re-runs locally on the "
                "snapshot and check_render verdicts "
                "come only from its producer record")
        verdict_map, origin = _verdicts_from_doc(
            doc, f"verdict document {vp}", binding)
        maps.append(verdict_map)
        for rid in verdict_map:
            origins[rid] = origin
        if origin == "gating":
            gating_evidence = doc.get("evidence")
            gating_verdicts = verdict_map
            # CodeRabbit #21: advisory rows under PASS
            # surface in the release report, never drop.
            if isinstance(doc.get("advisory"), list):
                advisory_rows.extend(doc["advisory"])
        if origin == "conversion":
            conversion_docs.append(
                (doc.get("evidence"), verdict_map))
        if origin == "check_render":
            # Round 3 L2: outcomes bind the film they
            # judged (artifact_sha256) + overall/exit
            # shape; stale outcomes refuse below.
            overall = doc.get("overall")
            exit_code = doc.get("exit_code")
            if overall not in ("PASS", "FAIL", "BLOCKED",
                               "INCOMPLETE",
                               "ADJUDICATED", "ERROR") \
                    or not isinstance(exit_code, int) \
                    or isinstance(exit_code, bool) \
                    or (exit_code == 0) != (overall == "PASS"):
                raise ReleaseRefused(
                    f"verdict document {vp} check_render "
                    f"overall/exit_code shape invalid "
                    f"({overall!r}/{exit_code!r}) — not "
                    "the producer's outcomes document")
            arts = doc.get("artifact_sha256")
            check_render_hashes.append(
                set(arts.values())
                if isinstance(arts, dict) else set())
        if origin == "preflight":
            for field in ("shotlist_sha256",
                          "pool_sha256",
                          "manifest_sha256"):
                if doc.get(field):
                    preflight_hashes[field] = doc[field]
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

        problems = _release_record_problems(
            release, film_sha, plan_frames=plan_frames,
            release_dir=release_dir)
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
        problems.extend(_evidence_bound_problems(
            gating_evidence, gating_verdicts, binding,
            release_dir, repo, commit))
        # Round 5 OB-4: artifact_sha256 holds segment
        # hashes, never the joined film hash; demanding
        # film_sha there refused every honest release.
        # Film binding is the final_gates re-run below.
        # Round 3 L6/L7: conversion judged_sha256 and
        # preflight shotlist/pool hashes must match
        # committed packet files, never typed hashes.
        _index = None
        def _in_packet(h):
            nonlocal _index
            if _index is None:
                _index = _packet_evidence_index(release_dir)
            return h in _index
        for _conv_evidence, _conv_verdicts in \
                conversion_docs:
            if any(v == "PASS"
                   for v in _conv_verdicts.values()):
                problems.extend(
                    _conversion_evidence_problems(
                        _conv_evidence, release_dir,
                        repo, commit))
        for _field in ("shotlist_sha256", "pool_sha256"):
            _h = preflight_hashes.get(_field)
            if _h and not _in_packet(_h):
                problems.append(
                    f"preflight {_field} {_h} matches no "
                    "committed packet file — eye inputs "
                    "are bound to packet bytes")
        # A: producer-owned ids count only from their
        # producer's document. The twelve gating ids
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
                       lc.CHECK_RENDER_PRODUCER_IDS)]
                # ALL remaining core ids (validator.*,
                # preflight.*, layer.*, focal_face.*)
                # count only from the still_preflight
                # producer record (item 17) — a generic
                # document declaring them is declaration.
                + [(r, "preflight")
                   for r in sorted(lc.CHECK_REGISTRY)
                   if r.split(".")[0] in (
                       "validator", "preflight",
                       "layer", "focal_face")]):
            if rid in verdicts \
                    and origins.get(rid) != want_origin \
                    and verdicts[rid] != "FAIL":
                # A declared FAIL stands (the safe
                # direction; an explicit FAIL is never
                # stage- or origin-dropped). PASS and
                # NOT_APPLICABLE outside the producer
                # document are declarations.
                if verdicts[rid] == "PASS" and \
                        lc.CHECK_REGISTRY[rid]["role"] \
                        == "core":
                    # Six-gate rule: a declared PASS
                    # refuses only for core gate
                    # evidence; a non-core declaration
                    # reads INCOMPLETE and reports only.
                    problems.append(
                        f"{rid} PASS was declared outside "
                        f"its producer's {want_origin} "
                        "document; it reads INCOMPLETE "
                        "at release")
                verdicts[rid] = "INCOMPLETE"
        # A core gate-evidence producer that could not
        # judge (INCOMPLETE) refuses by name; non-core
        # INCOMPLETE reports only (six-gate rule).
        for rid in sorted(lc.GATING_PRODUCER_IDS):
            if verdicts.get(rid) == "INCOMPLETE" \
                    and origins.get(rid) == "gating" \
                    and lc.CHECK_REGISTRY[rid]["role"] \
                    == "core":
                problems.append(
                    f"{rid} recomputes INCOMPLETE from "
                    "its producer — the gating check "
                    "could not judge this packet")
        # Gating PASS with no core evidence refuses:
        # if every core verdict is absent/INCOMPLETE
        # the packet has no gate evidence at all.
        if verdicts and not any(
                verdicts.get(rid) == "PASS"
                for rid in lc.CORE_IDS):
            problems.append(
                "no core gate evidence PASSes in the "
                "packet — a gating PASS over empty core "
                "evidence refuses")
        for rid in sorted(lc.UNDERIVED_GATING_IDS):
            if verdicts.get(rid) == "PASS":
                problems.append(
                    f"{rid} has no producer emitting a "
                    "hash-bound verdict; its declared "
                    "PASS reads INCOMPLETE at release")
            verdicts[rid] = "INCOMPLETE"
        f7_ok = not _release_record_problems(
            release, film_sha, plan_frames=plan_frames,
            release_dir=release_dir)
        verdicts["stage.f7_final_film_cold_review"] = \
            "PASS" if f7_ok else "INCOMPLETE"

        # Eye inputs hash-bound to the preflight
        # record (item 6): the shotlist/pool paths the
        # packet names must hash to the record's
        # shotlist_sha256 / pool_sha256 — caller-chosen
        # eye inputs judge other shots.
        fg_doc = fg if isinstance(fg, dict) else {}
        eye_paths = {}
        for key, field in (("eye_shotlist",
                            "shotlist_sha256"),
                           ("eye_pool", "pool_sha256")):
            raw_path = fg_doc.get(key)
            resolved = None
            if isinstance(raw_path, str) \
                    and raw_path.strip():
                cand = Path(raw_path)
                if not cand.is_absolute():
                    cand = release_dir / cand
                if cand.is_file():
                    resolved = cand
            if resolved is None:
                problems.append(
                    f"final_gates.{key} is absent or "
                    "unreadable — the core eye-framing "
                    "leg has no bound inputs")
            elif hashlib.sha256(
                    resolved.read_bytes()).hexdigest() \
                    != preflight_hashes.get(field):
                problems.append(
                    f"final_gates.{key} does not hash "
                    f"to the preflight record's {field} "
                    f"({preflight_hashes.get(field)!r}) "
                    "— eye inputs are hash-bound to the "
                    "preflight record, not caller-chosen")
            else:
                eye_paths[key] = str(resolved)
        # CodeRabbit #12/#11 (round 3): eye_manifest and
        # counter inputs resolve against release_dir and
        # hash-bind to the preflight record, exactly like
        # eye shotlist/pool — never caller CWD, never an
        # empty-elements manifest defeating occlusion.
        bound_paths = {}
        for key, field in (
                ("eye_manifest", "manifest_sha256"),
                ("counter_shotlist", "shotlist_sha256"),
                ("counter_manifest", "manifest_sha256")):
            raw_path = fg_doc.get(key)
            if not (isinstance(raw_path, str)
                    and raw_path.strip()):
                continue  # absent input: core verdict
                # absence below refuses, never PASS
            cand = Path(raw_path)
            if not cand.is_absolute():
                cand = release_dir / cand
            want = preflight_hashes.get(field)
            if not cand.is_file():
                problems.append(
                    f"final_gates.{key} is absent or "
                    "unreadable — bound inputs resolve "
                    "against the packet, not caller CWD")
            elif not want or hashlib.sha256(
                    cand.read_bytes()).hexdigest() != want:
                problems.append(
                    f"final_gates.{key} does not hash to "
                    f"the preflight record's {field} — "
                    "bound inputs judge packet bytes")
            else:
                bound_paths[key] = str(cand)
        runner = final_gates_runner or run_final_gates
        try:
            gates = runner(
                snapshot, plan_frames,
                audio_master=audio_master, spec=spec,
                eye_shotlist=eye_paths.get("eye_shotlist"),
                eye_pool=eye_paths.get("eye_pool"),
                eye_manifest=bound_paths.get(
                    "eye_manifest"),
                counter_shotlist=bound_paths.get(
                    "counter_shotlist"),
                counter_manifest=bound_paths.get(
                    "counter_manifest"))
        except TypeError:
            # Injected test runners with the old
            # signature: eye evidence then reads
            # missing-core below, never PASS.
            gates = runner(snapshot, plan_frames,
                           audio_master=audio_master,
                           spec=spec)
        gates_source = "local re-run"
        gate_verdicts = gates.get("verdicts") or {}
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
        missing_gates = [rid for rid in FINAL_GATES_IDS
                         if rid not in gate_verdicts
                         and lc.CHECK_REGISTRY[rid]["role"]
                         == "core"]
        if missing_gates:
            problems.append(
                "final_gates produced no core verdict "
                "for " + ", ".join(missing_gates)
                + " — absence is never a pass")
        if gates.get("duplicate_checks"):
            problems.append(
                "final_gates output carries duplicate or "
                "malformed check pairs "
                f"({gates['duplicate_checks']!r}) — "
                "refused, never last-wins")
        # Six-gate rule: only core final_gates evidence
        # blocks. A non-core FAIL (and the nonzero exit
        # it causes) is reported through
        # advisory_findings, never a refusal.
        failed_gates = [
            rid for rid, v in gate_verdicts.items()
            if v != "PASS"
            and lc.CHECK_REGISTRY.get(rid, {}).get("role")
            == "core"]
        if failed_gates:
            problems.append(
                "final_gates core FAIL on the exact "
                "upload bytes: "
                + ", ".join(sorted(failed_gates)))
        # The judged final_gates verdicts (local re-run
        # on the snapshot) supersede any declared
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
            "advisory_rows": advisory_rows,
            "final_gates": {
                rid: gate_verdicts[rid]
                for rid in FINAL_GATES_IDS
                if rid in gate_verdicts},
            "final_gates_source": gates_source,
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
    ap.add_argument("--repo", required=True,
                    help="repository holding the packet")
    ap.add_argument("--commit", required=True,
                    help="commit the packet bytes must match")
    ap.add_argument("--snapshot-dir")
    ap.add_argument("--keep-snapshot", action="store_true",
                    help="keep the judged snapshot and print "
                         "its path (the upload streams it)")
    args = ap.parse_args(argv)
    try:
        result = release_check(
            args.release, args.film, args.verdicts,
            args.plan_frames, audio_master=args.audio_master,
            spec=args.spec, repo=args.repo,
            commit=args.commit,
            snapshot_dir=args.snapshot_dir,
            keep_snapshot=args.keep_snapshot)
    except ReleaseRefused as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
