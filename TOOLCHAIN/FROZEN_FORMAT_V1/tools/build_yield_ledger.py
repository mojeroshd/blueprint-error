#!/usr/bin/env python3
"""WS2 yield-ledger builder (lean-contract migration,
2026-12-10).

Reconciles the append-only preflight run records written by
still_preflight.py (one JSON object per line in
preflight-runs.jsonl files) into docs/ledger/yield-ledger.md:
per check, per episode — verdict counts, real exposures,
critical-path minutes, and catches.

The ledger's rules (the migration's hard condition: no
retirement or demotion lands without a completed row):

- A catch counts ONLY when a human confirmed it in the
  confirmations file (--confirmations: a JSON list of
  {"run_id": ..., "check": ..., "catch": true|false}).
  An unconfirmed FAIL is reported as an unconfirmed FAIL,
  never as a catch. Editing content to please a checker is
  not a catch; a knowingly shipped defect is not evidence
  of miscalibration either — both judgements are the human
  confirmation's, not this script's.
- An exposure is a PRODUCTION run in which the check
  actually judged content: verdict PASS or FAIL.
  INCOMPLETE and NOT_APPLICABLE verdicts are recorded but
  are not exposures; replay runs are never exposures and
  are reported in their own section.
- Minutes are critical-path minutes: the sum of the check's
  measured seconds over the episode's production runs. If
  any production run that carries a verdict for the check
  lacks timing, the minutes render as "unknown" — missing
  data is unknown, never 0.
- A row's evidence is "complete" only when its exposures
  and minutes are both known. Claim/licence checks are
  exempt from the five-episode retirement rule; the ledger
  reports their rows the same way regardless.
- Eligibility is a NUMBER, not a judgement (red-team
  verdict 8, 2026-12-10): a check may be demoted or
  retired only at >=5 real production exposures across
  >=5 DISTINCT episodes, each with recorded minutes,
  zero confirmed catches (production AND retrospective)
  and zero UNCONFIRMED production FAILs — silence about
  a firing is not evidence it caught nothing (red-team
  landed 1, executed: five unconfirmed FAILs, five
  same-episode reruns, one duplicated run line, typo'd
  sources and boolean seconds all read "eligible").
  Duplicate run_ids dedupe (conflicting duplicates
  refuse), unknown sources refuse, duplicate or unknown
  confirmations refuse, and any skipped/malformed record
  line holds every eligibility verdict: an incomplete
  evidence stream proves nothing. Fewer than five real
  exposures is "insufficient evidence — hold", never
  "no catch — retire". The per-check summary at the end
  of the ledger states the verdict mechanically.
- Evidence aggregates per REGISTRY id when the run
  record carries check_verdicts (WS3); legacy records
  aggregate per layer as written. Per-id minutes exist
  only where actually measured: a layer's seconds belong
  to that layer's own registry id, never spread over
  its sub-checks — unmeasured stays unknown.
- A knowingly shipped, owner-approved defect is confirmed
  as "approved_exception": neither a catch nor a false
  fail, moving the ledger in neither direction.

Usage:
  python3 tools/build_yield_ledger.py \
      --records PACKET_DIR [MORE_PATHS...] \
      [--confirmations CONFIRMATIONS.json] \
      --out docs/ledger/yield-ledger.md

--records accepts run-log files and directories (searched
recursively for preflight-runs.jsonl).

Recorded flip-era hardening (seventh verdict H, not
built now): hash-chaining run records and a CI ledger
rebuild. Reason: run records live in episode packets,
not in this repo's CI checkout, so a CI rebuild cannot
see the evidence stream it would verify; chaining
belongs with the flip's producer-record design, when
records are committed packet artefacts.
"""
import argparse
import json
import sys
from pathlib import Path

RUN_LOG_NAME = "preflight-runs.jsonl"
VERDICTS = ("PASS", "FAIL", "INCOMPLETE", "NOT_APPLICABLE")
# The preflight's layer order (still_preflight.RUN_LAYERS);
# checks outside it sort after, alphabetically.
CHECK_ORDER = [
    "input_gate", "asr_binding", "face_stage", "validator",
    "layout", "layout_540p", "geometry", "word_sync",
    "assembly", "window_gates", "chart_plate_margin",
    "spec_parity", "stills_pack", "band_fit", "face_overlap",
    "zoom_framing", "endcard", "audio_denylist",
]
UNKNOWN = "unknown"
# still_preflight.LAYER_CHECK_IDS, mirrored: the only
# layer->registry-id attribution of measured seconds.
LAYER_CHECK_IDS = {
    "input_gate": "preflight.input_type",
    "asr_binding": "preflight.asr_binding",
    "face_stage": "preflight.face_stage",
    "validator": "preflight.validator",
    "layout": "preflight.layout",
    "layout_540p": "preflight.layout",
    "geometry": "preflight.geometry",
    "word_sync": "preflight.word_sync",
    "assembly": "preflight.assembly",
    "window_gates": "preflight.window_gates",
    "chart_plate_margin": "preflight.chart_plate_margin",
    "spec_parity": "preflight.spec_parity",
    "stills_pack": "preflight.stills_pack",
    "band_fit": "preflight.band_fit",
    "face_overlap": "layer.face_overlap",
    "zoom_framing": "layer.zoom_framing",
    "endcard": "preflight.endcard",
    "audio_denylist": "preflight.audio_denylist",
}


def load_records(paths):
    """Read every preflight_run line from the given files /
    directories. Returns (records, skipped_lines)."""
    files = []
    for p in paths:
        p = Path(p)
        if p.is_dir():
            files += sorted(p.rglob(RUN_LOG_NAME))
        elif p.is_file():
            files.append(p)
        else:
            raise SystemExit(
                f"build_yield_ledger: no such path: {p}")
    records, skipped = [], 0
    for f in files:
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                doc = json.loads(line)
            except ValueError:
                skipped += 1
                continue
            if not isinstance(doc, dict) \
                    or doc.get("kind") != "preflight_run":
                skipped += 1
                continue
            records.append(doc)
    records.sort(key=lambda r: r.get("started") or "")
    return records, skipped


def load_confirmations(path):
    """{(run_id, check): bool} from the confirmations file;
    empty when no file is given. A confirmation is a human's
    judgement that a FAIL was (true) or was not (false) a
    real catch — the only route by which a catch counts."""
    if not path:
        return {}
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    out = {}
    for row in doc:
        value = row["catch"]
        if value not in (True, False, "approved_exception"):
            raise ValueError(
                "confirmation catch must be true, false or "
                f"\"approved_exception\": {row!r}")
        key = (row["run_id"], row["check"])
        if key in out:
            raise ValueError(
                f"duplicate confirmation for {key!r}: a "
                "later judgement must not erase an earlier "
                "confirmed catch (red-team landed 1)")
        out[key] = value
    return out


def _episode_key(record):
    ep = record.get("episode")
    return ep if isinstance(ep, int) else None


def _valid_seconds(value):
    """Measured seconds, or None: booleans, non-positive
    and non-finite values are not timing evidence
    (seconds:true read as known minutes — red-team
    landed 1)."""
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        return None
    value = float(value)
    if value <= 0 or value != value \
            or value in (float("inf"), float("-inf")):
        return None
    return value


def _record_checks(rec):
    """{check name: (verdict, seconds)} for one run record.

    A record carrying WS3 check_verdicts aggregates per
    REGISTRY id; measured seconds attach only to the
    layer's own registry id (LAYER_CHECK_IDS), every
    other id's minutes stay unknown. A legacy record
    aggregates its layer names as written."""
    checks = rec.get("checks") or {}
    verdicts = rec.get("check_verdicts")
    if isinstance(verdicts, dict) and verdicts:
        seconds_by_id = {}
        for layer, entry in checks.items():
            rid = LAYER_CHECK_IDS.get(layer)
            if rid is None or not isinstance(entry, dict):
                continue
            secs = _valid_seconds(entry.get("seconds"))
            if rid in seconds_by_id:
                prev = seconds_by_id[rid]
                seconds_by_id[rid] = (
                    prev + secs
                    if prev is not None and secs is not None
                    else None)
            else:
                seconds_by_id[rid] = secs
        judged_by_id = {}
        for layer, entry in checks.items():
            rid = LAYER_CHECK_IDS.get(layer)
            if rid is not None and isinstance(entry, dict) \
                    and isinstance(entry.get("judged"), int):
                judged_by_id[rid] = entry["judged"]
        return {rid: (verdict, seconds_by_id.get(rid),
                      judged_by_id.get(rid))
                for rid, verdict in verdicts.items()}
    return {name: ((entry or {}).get("verdict"),
                   _valid_seconds((entry or {}).get("seconds")),
                   (entry or {}).get("judged")
                   if isinstance((entry or {}).get("judged"),
                                 int) else None)
            for name, entry in checks.items()}


def aggregate(records, confirmations):
    """Per (episode, check) tallies, split by source.

    Returns {episode: {check: row}} for production runs
    and the same shape for replay runs. Fail-closed on
    the evidence stream itself (red-team landed 1): a
    record whose source is not exactly "production" or
    "replay" refuses (typos counted as production);
    duplicate run_ids dedupe when identical and refuse
    when conflicting; a confirmation naming an unknown
    (run_id, check) refuses instead of being silently
    ignored."""
    seen = {}
    unique = []
    for rec in records:
        if rec.get("source") not in ("production", "replay"):
            raise ValueError(
                f"run record {rec.get('run_id')!r} carries "
                f"source {rec.get('source')!r}, not exactly "
                "'production' or 'replay' — refused, never "
                "counted as production")
        run_id = rec.get("run_id")
        if run_id is not None and run_id in seen:
            if seen[run_id] != rec:
                raise ValueError(
                    f"conflicting duplicate run_id "
                    f"{run_id!r}: two different records "
                    "claim one run — refused")
            continue
        if run_id is not None:
            seen[run_id] = rec
        unique.append(rec)
    known = set()
    for rec in unique:
        for name in _record_checks(rec):
            known.add((rec.get("run_id"), name))
    for key in confirmations:
        if key not in known:
            raise ValueError(
                f"confirmation references unknown run/check "
                f"{key!r} — refused, never silently ignored")
    prod, replay = {}, {}
    for rec in unique:
        ep = _episode_key(rec)
        target = replay if rec.get("source") == "replay" \
            else prod
        completed = rec.get("exit_status") in (None, "PASS") \
            and not rec.get("crashed")
        for name, (verdict, seconds, judged) in \
                _record_checks(rec).items():
            # H: a check that judged zero items is
            # NOT_APPLICABLE, not a PASS exposure.
            if verdict == "PASS" and judged == 0:
                verdict = "NOT_APPLICABLE"
            row = target.setdefault(ep, {}).setdefault(name, {
                "verdicts": {v: 0 for v in VERDICTS},
                "other_verdicts": {},
                "runs": 0, "exposures": 0,
                "seconds": 0.0, "timed": 0, "judged": 0,
                "confirmed_catches": 0, "unconfirmed_fails": 0,
                "confirmed_not_catches": 0,
                "approved_exceptions": 0,
                "episodes": set(),
            })
            row["runs"] += 1
            if verdict in VERDICTS:
                row["verdicts"][verdict] += 1
            else:
                row["other_verdicts"][verdict] = \
                    row["other_verdicts"].get(verdict, 0) + 1
            # H: aborted runs are not exposures — a PASS
            # in a run that stopped early judged a
            # prefix, not the episode. A FAIL still
            # counts (it is the catch candidate).
            if verdict == "FAIL" or (
                    verdict == "PASS" and completed):
                row["exposures"] += 1
                row["judged"] += 1
                if ep is not None:
                    row["episodes"].add(ep)
                if seconds is not None:
                    row["seconds"] += seconds
                    row["timed"] += 1
                if verdict == "FAIL":
                    key = (rec.get("run_id"), name)
                    judgement = confirmations.get(key)
                    if judgement is True:
                        row["confirmed_catches"] += 1
                    elif judgement == "approved_exception":
                        row["approved_exceptions"] += 1
                        # Neon: a shipped-defect FAIL is not
                        # evidence the check may retire —
                        # it is not an exposure.
                        row["exposures"] -= 1
                        row["judged"] -= 1
                    elif judgement is False:
                        row["confirmed_not_catches"] += 1
                    elif target is prod:
                        row["unconfirmed_fails"] += 1
    for table in (prod, replay):
        for checks in table.values():
            for row in checks.values():
                row["minutes"] = (
                    round(row["seconds"] / 60.0, 2)
                    if row["judged"] and row["timed"]
                    == row["judged"] else None)
    return prod, replay


def _check_sort(name):
    return (CHECK_ORDER.index(name) if name in CHECK_ORDER
            else len(CHECK_ORDER), name)


def _episode_sort(ep):
    return (ep is None, ep if ep is not None else 0)


def _minutes_cell(row):
    return UNKNOWN if row["minutes"] is None \
        else f"{row['minutes']:.2f}"


def _evidence_cell(row):
    return "complete" if row["minutes"] is not None \
        and row["exposures"] else "incomplete"


def render(prod, replay, n_records, n_skipped, pending=(),
           closed_through=None, sunset_episode=20):
    # Episodes named pending are in production / not yet
    # closed: the ledger says so plainly instead of letting
    # a zero reconciled count read as "nothing happened"
    # (verifier item 7, 2026-12-10: E18 pending).
    lines = [
        "# Yield ledger",
        "",
        "Generated by `TOOLCHAIN/FROZEN_FORMAT_V1/tools/"
        "build_yield_ledger.py` (WS2, 2026-12-10) from the "
        "append-only preflight run records "
        "(`preflight-runs.jsonl`). Do not edit by hand — "
        "regenerate.",
        "",
        f"Run records reconciled: {n_records} "
        f"(skipped lines: {n_skipped}).",
        "",
        "Rules: a catch counts only when a human confirmed "
        "it in the confirmations file — an unconfirmed FAIL "
        "is listed as unconfirmed, never as a catch, and "
        "editing content to please a checker is not a catch. "
        "Exposures count production runs where the check "
        "judged content (verdict PASS or FAIL); INCOMPLETE "
        "and NOT_APPLICABLE are recorded but are not "
        "exposures. Minutes are critical-path minutes over "
        "production runs; missing timing renders as "
        "\"unknown\", never 0. A row's evidence is complete "
        "only when exposures and minutes are both known — no "
        "retirement or demotion may land on an incomplete "
        "row (claim/licence checks are exempt from the "
        "five-episode rule).",
        "",
    ]
    for ep in sorted(set(pending)):
        lines += [f"Episode {ep}: PENDING — not yet "
                  "closed; its run records reconcile at "
                  "episode close (the final_package record "
                  "rebuilds this ledger mechanically). "
                  "No exposure, catch or minute is claimed "
                  "for it until then.", ""]
    if not prod and not replay:
        lines += ["No run records yet: every cell is "
                  "unknown, not zero.", ""]
    for ep in sorted(prod, key=_episode_sort):
        title = (f"Episode {ep}" if ep is not None
                 else "Episode unknown")
        lines += [f"## {title} — production", "",
                  "| Check | Runs | PASS | FAIL | INCOMPLETE "
                  "| NOT_APPLICABLE | Exposures | Minutes "
                  "| Confirmed catches | Unconfirmed FAILs "
                  "| Evidence |",
                  "|---|---|---|---|---|---|---|---|---|---|---|"]
        for name in sorted(prod[ep], key=_check_sort):
            row = prod[ep][name]
            v = row["verdicts"]
            lines.append(
                f"| {name} | {row['runs']} | {v['PASS']} "
                f"| {v['FAIL']} | {v['INCOMPLETE']} "
                f"| {v['NOT_APPLICABLE']} | {row['exposures']} "
                f"| {_minutes_cell(row)} "
                f"| {row['confirmed_catches']} "
                f"| {row['unconfirmed_fails']} "
                f"| {_evidence_cell(row)} |")
        lines.append("")
    for ep in sorted(replay, key=_episode_sort):
        title = (f"Episode {ep}" if ep is not None
                 else "Episode unknown")
        lines += [f"## {title} — replay (not counted above)",
                  "",
                  "| Check | Runs | PASS | FAIL | INCOMPLETE "
                  "| NOT_APPLICABLE |",
                  "|---|---|---|---|---|---|"]
        for name in sorted(replay[ep], key=_check_sort):
            row = replay[ep][name]
            v = row["verdicts"]
            lines.append(
                f"| {name} | {row['runs']} | {v['PASS']} "
                f"| {v['FAIL']} | {v['INCOMPLETE']} "
                f"| {v['NOT_APPLICABLE']} |")
        lines.append("")
    # Per-check eligibility across episodes — the numeric
    # gate (verdict 8): >=5 real exposures, minutes known,
    # zero confirmed catches production + retrospective.
    totals = {}
    for ep, checks in prod.items():
        for name, row in checks.items():
            t = totals.setdefault(name, {
                "exposures": 0, "minutes_known": True,
                "catches": 0, "exceptions": 0,
                "episodes": set(), "unconfirmed": 0})
            t["exposures"] += row["exposures"]
            t["episodes"] |= row.get("episodes") or set()
            if ep is not None and (row["exposures"] or row["confirmed_catches"]):
                t["episodes"].add(ep)
            t["unconfirmed"] += row["unconfirmed_fails"]
            if row["exposures"] and row["minutes"] is None:
                t["minutes_known"] = False
            t["catches"] += row["confirmed_catches"]
            t["exceptions"] += row["approved_exceptions"]
    for ep, checks in replay.items():
        for name, row in checks.items():
            t = totals.setdefault(name, {
                "exposures": 0, "minutes_known": True,
                "catches": 0, "exceptions": 0,
                "episodes": set(), "unconfirmed": 0})
            t["catches"] += row["confirmed_catches"]
            t["exceptions"] += row["approved_exceptions"]
    if totals:
        lines += ["## Demotion / retirement eligibility",
                  "",
                  "Eligible only at >=5 real production "
                  "exposures across >=5 distinct episodes "
                  "with recorded minutes, zero confirmed "
                  "catches (production + retrospective) "
                  "and zero unconfirmed production FAILs; "
                  "any skipped/malformed record line holds "
                  "every verdict (incomplete evidence "
                  "stream). Anything else is HOLD — "
                  "insufficient evidence is never read as "
                  "\"no catch\". Claim/licence checks are "
                  "exempt from the five-episode rule "
                  "regardless of this table.",
                  "",
                  "| Check | Real exposures | Distinct "
                  "episodes | Minutes known "
                  "| Confirmed catches | Unconfirmed FAILs "
                  "| Approved exceptions | Verdict |",
                  "|---|---|---|---|---|---|---|---|"]
        try:
            import lean_contract as _lc
            _registry = _lc.CHECK_REGISTRY
        except Exception as exc:
            # Fail loud: a silent {} strips every
            # claim/licence exemption and would mark
            # them DELETE-BY-SUNSET (red-team 2026-12-11).
            raise RuntimeError(
                'yield ledger: lean_contract registry '
                'unavailable, exemptions cannot be '
                'judged: ' + str(exc)) from exc
        sunset_reached = (closed_through is not None
                          and closed_through
                          >= sunset_episode)
        # Round 3 #2: a category's SOLE core member is
        # never sunset-deleted — deleting it leaves the
        # gate with no core evidence (final_viewing's
        # only core check is stage.f7). Counted from
        # the registry by category + core role.
        _core_by_category = {}
        for _rid, _row in _registry.items():
            if _row.get("category") \
                    and _row.get("role") == "core":
                _core_by_category.setdefault(
                    _row["category"], []).append(_rid)
        def _sole_core_member(_name):
            _row = _registry.get(_name) or {}
            return (_row.get("role") == "core"
                    and _core_by_category.get(
                        _row.get("category")) == [_name])
        def _sunset_delete(_name, _t):
            # Six-gate deletion (owner approved
            # 2026-12-19): the role/disposition exemption
            # is deleted. Zero confirmed catches + zero
            # unconfirmed FAILs is zero yield in ANY
            # role, core included; claim/licence rows
            # and explicit sunset_keep rows stay exempt.
            # This only marks the ledger action list —
            # deleting a core check still needs the gate
            # to keep core evidence (category_report
            # reads INCOMPLETE, never vacuous PASS, when
            # a gate has none).
            _e = _registry.get(_name) or {}
            return (sunset_reached and not _t["catches"]
                    and not _t["unconfirmed"]
                    and _e.get("category") not in (
                        "claim_binding", "licence_record")
                    and not _e.get("sunset_keep")
                    and not _sole_core_member(_name))
        if sunset_reached:
            for _name in _registry:
                totals.setdefault(_name, {
                    "exposures": 0, "minutes_known": True,
                    "catches": 0, "exceptions": 0,
                    "episodes": set(), "unconfirmed": 0})
        # The complete deletion list must preserve core
        # evidence (CodeRabbit 6430690138): the sole-member
        # guard judged the original registry, so a list
        # deleting ALL word_sync/render_integrity core
        # checks passed it. When every core member of a
        # category is a deletion candidate, retain the
        # first (ledger order) as that gate's last core
        # evidence; zero-yield advisory checks stay
        # eligible.
        _retained_core = set()
        if sunset_reached:
            for _cat, _rids in _core_by_category.items():
                if _rids and all(
                        _sunset_delete(_r, totals[_r])
                        for _r in _rids):
                    _retained_core.add(sorted(
                        _rids, key=_check_sort)[0])
        _sunset_delete_raw = _sunset_delete
        def _sunset_delete(_name, _t):
            return (_name not in _retained_core
                    and _sunset_delete_raw(_name, _t))
        for name in sorted(totals, key=_check_sort):
            t = totals[name]
            _cat = (_registry.get(name) or {}).get(
                "category")
            _keep = (_registry.get(name) or {}).get(
                "sunset_keep")
            if _sunset_delete(name, t):
                verdict = ("DELETE-BY-SUNSET (zero "
                           "confirmed catches by "
                           "Episode "
                           + str(sunset_episode)
                           + " close)")
            elif sunset_reached \
                    and name in _retained_core:
                verdict = ("KEEP (last core evidence for "
                           + str(_cat)
                           + " — the sunset list never "
                           "deletes every core check of "
                           "a gate)")
            elif sunset_reached \
                    and _sole_core_member(name) \
                    and not t["catches"]:
                verdict = ("KEEP (sole core evidence for "
                           + str(_cat)
                           + " — sunset never deletes a "
                           "gate's only core check)")
            elif sunset_reached and _keep \
                    and not t["catches"]:
                verdict = ("KEEP (sunset review "
                           "2026-12-14: " + _keep + ")")
            elif _cat in ("claim_binding",
                        "licence_record"):
                # Neon: claim/licence rows print EXEMPT,
                # never eligible.
                verdict = "EXEMPT (claim/licence)"
            elif n_skipped:
                verdict = ("HOLD (incomplete evidence "
                           "stream: skipped records)")
            elif t["exposures"] < 5:
                verdict = "HOLD (<5 real exposures)"
            elif len(t["episodes"]) < 5:
                verdict = "HOLD (<5 distinct episodes)"
            elif not t["minutes_known"]:
                verdict = "HOLD (minutes unknown)"
            elif t["catches"]:
                verdict = "HOLD (confirmed catch)"
            elif t["unconfirmed"]:
                verdict = "HOLD (unconfirmed FAIL)"
            else:
                verdict = "eligible"
            lines.append(
                f"| {name} | {t['exposures']} "
                f"| {len(t['episodes'])} "
                f"| {'yes' if t['minutes_known'] else 'no'} "
                f"| {t['catches']} | {t['unconfirmed']} "
                f"| {t['exceptions']} | {verdict} |")
        lines.append("")
        _sunset = [n for n in sorted(totals, key=_check_sort)
                   if _sunset_delete(n, totals[n])]
        if _sunset:
            lines += ["## Sunset action list", "",
                      "Delete these checks (label is an "
                      "action, not a note):", ""]
            lines += ["- [ ] delete `" + n + "`"
                      for n in _sunset]
            lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", nargs="+", required=True,
                    help="run-log files and/or directories "
                         "searched recursively for "
                         + RUN_LOG_NAME)
    ap.add_argument("--confirmations", required=True,
                    help="JSON list of human catch judgements: "
                         "[{\"run_id\": ..., \"check\": ..., "
                         "\"catch\": true|false}]")
    ap.add_argument("--historical-catches", default=None,
                    help="committed JSON list of pre-ledger "
                         "confirmed catches [{episode, "
                         "check, note}] — the entry route "
                         "for E14-E17 catches no run record "
                         "carries (H)")
    ap.add_argument("--pending", type=int, action="append",
                    default=[], metavar="EPISODE",
                    help="episode not yet closed (closed = "
                         "owner-approved + scheduled, owner "
                         "2026-12-14; an approved+scheduled "
                         "episode is never pending); recorded "
                         "PENDING, claiming no evidence")
    ap.add_argument("--closed-through", type=int,
                    default=None, metavar="EPISODE",
                    help="highest closed episode (approved + "
                         "scheduled counts as closed); at the "
                         "sunset episode eligible zero-catch "
                         "checks read DELETE-BY-SUNSET")
    ap.add_argument("--sunset-episode", type=int,
                    default=20)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    records, skipped = load_records(a.records)
    confirmations = load_confirmations(a.confirmations)
    prod, replay = aggregate(records, confirmations)
    if a.historical_catches:
        hist = json.loads(Path(
            a.historical_catches).read_text(
                encoding="utf-8"))
        for row in hist:
            ep, name = row["episode"], row["check"]
            cell = prod.setdefault(ep, {}).setdefault(
                name, {
                    "verdicts": {v: 0 for v in VERDICTS},
                    "other_verdicts": {}, "runs": 0,
                    "exposures": 0, "seconds": 0.0,
                    "timed": 0, "judged": 0,
                    "confirmed_catches": 0,
                    "unconfirmed_fails": 0,
                    "confirmed_not_catches": 0,
                    "approved_exceptions": 0,
                    "episodes": set(), "minutes": None})
            cell["confirmed_catches"] += 1
            cell["episodes"].add(ep)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(prod, replay, len(records), skipped,
                          pending=a.pending,
                          closed_through=a.closed_through,
                          sunset_episode=a.sunset_episode),
                   encoding="utf-8")
    print(f"yield ledger -> {out} ({len(records)} run "
          f"record(s), {skipped} skipped line(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
