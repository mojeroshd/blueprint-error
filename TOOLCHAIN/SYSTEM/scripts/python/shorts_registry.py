#!/usr/bin/env python3
"""The ONE writer of docs/shorts-registry.json.

Before this module the registry was hand-edited (RUNBOOK said
"record the id, keep the shorts list in sync"), so entries and
the claimed-id list drifted: 22 claimed ids, 14 entries, no
slot recorded, duplicates unrefused. Every write now goes
through add_entry(): validated, duplicate-refusing, atomic,
and the `shorts` claimed list is re-derived as the union of
legacy claimed ids and entry ids (legacy ids without entries
are preserved, never silently dropped).

Entry shape: {video_id, date, slot, episode, episode_id, hook,
related_video_set, views_48h, viewed_vs_swiped_pct_48h,
metrics_48h_as_of} plus optional {views, views_as_of} (views
only with its date).

Phase 2 Shorts order (2026-12-25; required from RULE_FROM):
every entry names episode_id (the full episode's YouTube id,
the "Full episode:" link on line 1 of the Short's
description), records related_video_set: true (the related
video is set in Studio -- no API) and the 48h distribution
pair views_48h + viewed_vs_swiped_pct_48h with the
metrics_48h_as_of date (on or after upload date + 2 days,
never in the future). Unknown values are never invented:
  * "pending" (related_video_status / metrics_48h_status) is
    honest only inside the 48h window -- through upload date
    + 2 days (America/New_York). After that a pending status
    refuses: record the values with `shorts_registry.py
    record`. The uploader registers new Shorts as pending.
  * entries dated before RULE_FROM may instead carry an
    explaining *_status ("unrecorded -- ...") for
    episode_id / related video / 48h metrics, the same legacy
    absence convention as slot and hook below.

Legacy entries -- honest absence, never invented values.
The 14 legacy entries (copied from the predecessor channel and
removed 2026-12-26; the date bounds stay for any record that
quotes them) were registered by hand on
2026-12-12 (entries through 2026-12-23), before the
two-Shorts-a-day order (2026-12-13, DECISIONS) and before
this writer landed (2026-12-14). Their slot was never
recorded, so the key is ABSENT -- slot 1 is never invented
for them, and a literal null is refused so the old drift
cannot return. The same for the three 2026-12-18..20 hooks
that were never recorded (absent hook + a hook_status saying
so) and the 2026-12-10 entry's episode. Those absences
validate only inside their date bounds below; a NEW entry
through the writer always records slot 1|2, episode and
hook, whatever its date.

A slotless legacy entry's actual slot that day is
unprovable, so it is the ONLY entry allowed on its date:
any second entry that date -- slotted or slotless, in any
order -- is a collision, in the validator and in the writer
alike. The uploader's pre-upload check applies the same
rule (a slotless entry blocks both slots that date).
"""
import argparse
import json
import os
import re
import sys
import tempfile
from datetime import date
from pathlib import Path

_VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_KEYS = {"video_id", "date", "slot", "episode", "hook",
         "hook_status", "views", "views_as_of",
         "episode_id", "episode_id_status",
         "related_video_set", "related_video_status",
         "views_48h", "viewed_vs_swiped_pct_48h",
         "metrics_48h_as_of", "metrics_48h_status"}
_METRICS_48H = ("views_48h", "viewed_vs_swiped_pct_48h",
                "metrics_48h_as_of")
PENDING = "pending"
WINDOW_DAYS = 2   # the 48h distribution window, in calendar days

# Date bounds for honest legacy absence (see module docstring).
WRITER_FROM = date(2026, 12, 14)      # this writer landed
LEGACY_THROUGH = date(2026, 12, 23)   # last pre-writer entry
RULE_FROM = date(2026, 12, 26)        # Phase 2 fields required


def _today():
    """Today in America/New_York (the Shorts slots' zone)."""
    from datetime import datetime
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("America/New_York")).date()
    except Exception:  # no tz database: UTC is the fallback
        from datetime import timezone
        return datetime.now(timezone.utc).date()


class RegistryError(ValueError):
    pass


def _episode_number(value):
    if isinstance(value, bool):
        raise RegistryError(f"episode {value!r} is not a number")
    if isinstance(value, int):
        return value
    m = re.fullmatch(r"[Ee]?(\d+)", str(value).strip())
    if not m:
        raise RegistryError(f"episode {value!r} is not a number")
    return int(m.group(1))


def _day(value):
    if not isinstance(value, str) or not _DAY.match(value):
        raise RegistryError(f"date {value!r} is not YYYY-MM-DD")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise RegistryError(f"date {value!r} is not a real day")


def _status(entry, key):
    status = entry.get(key)
    if not isinstance(status, str) or len(status.strip()) < 7:
        return None
    return status.strip()


def _absence(entry, field, status_key, day, legacy_ok, today,
             pending_ok):
    """Normalized status for an absent Phase 2 field, or
    RegistryError. "pending" stands only inside the 48h window
    (when pending_ok); any other explaining status only for a
    pre-RULE_FROM entry under legacy_ok."""
    from datetime import timedelta
    status = _status(entry, status_key)
    window_end = day + timedelta(days=WINDOW_DAYS)
    if status == PENDING and pending_ok:
        if today <= window_end:
            return status
        raise RegistryError(
            f"{field} is still {PENDING!r} past the 48h window "
            f"(upload {day}, window ends {window_end}) -- record "
            f"it with scripts/shorts_registry.py record")
    if status and status != PENDING and legacy_ok \
            and day < RULE_FROM:
        return status
    raise RegistryError(
        f"{field} is missing -- required from {RULE_FROM} "
        + (f"({status_key} {PENDING!r} only inside the 48h "
           f"window" if pending_ok else "(")
        + f"; an explaining {status_key} only for entries before "
          f"{RULE_FROM})")


def validate_entry(entry, legacy_ok=False, today=None):
    """Normalized entry or RegistryError. Pure.

    A new entry (legacy_ok=False, the writer path) always
    records slot 1|2, episode and hook. legacy_ok tolerates
    only the bounded pre-writer absences: no slot / no hook
    (with hook_status) on or before LEGACY_THROUGH, no
    episode before WRITER_FROM. Absence is preserved in the
    normalized entry -- never filled with an invented value.
    An explicit null anywhere is refused: delete the key and
    let the legacy rule judge the absence."""
    if not isinstance(entry, dict):
        raise RegistryError("registry entry is not a record")
    unknown = sorted(set(entry) - _KEYS)
    if unknown:
        raise RegistryError(
            f"registry entry carries unknown keys {unknown}")
    nulls = sorted(k for k, v in entry.items() if v is None)
    if nulls:
        raise RegistryError(
            f"registry entry carries null {nulls} -- absence is "
            f"an absent key with a legacy basis, never a null")
    vid = entry.get("video_id")
    if not isinstance(vid, str) or not _VIDEO_ID.match(vid):
        raise RegistryError(f"video_id {vid!r} is not an 11-char YouTube id")
    day = _day(entry.get("date"))
    out = {"video_id": vid, "date": day.isoformat()}

    if "slot" in entry:
        slot = entry["slot"]
        if isinstance(slot, bool) or slot not in (1, 2):
            raise RegistryError(
                f"slot {slot!r} is not 1 (16:20 ET) or 2 (20:20 ET)")
        out["slot"] = slot
    elif not (legacy_ok and day <= LEGACY_THROUGH):
        raise RegistryError(
            "slot is missing -- a new entry records slot 1 or 2 "
            f"(absent slot is legacy only, through {LEGACY_THROUGH})")

    if "episode" in entry:
        out["episode"] = _episode_number(entry["episode"])
    elif not (legacy_ok and day < WRITER_FROM):
        raise RegistryError(
            "episode is missing -- a new entry names its episode "
            f"(absent episode is legacy only, before {WRITER_FROM})")

    if "hook" in entry:
        hook = entry["hook"]
        if not isinstance(hook, str) or len(hook.strip()) < 8:
            raise RegistryError("hook is missing or a shell")
        if "hook_status" in entry:
            raise RegistryError(
                "hook_status beside a recorded hook is stale -- "
                "delete it")
        out["hook"] = hook.strip()
    elif legacy_ok and day <= LEGACY_THROUGH:
        status = entry.get("hook_status")
        if not isinstance(status, str) or len(status.strip()) < 8:
            raise RegistryError(
                "hook is missing without a hook_status saying "
                "why -- an unrecorded hook states itself")
        out["hook_status"] = status.strip()
    else:
        raise RegistryError(
            "hook is missing -- a new entry records its hook "
            f"(absent hook is legacy only, through {LEGACY_THROUGH})")

    today = today or _today()
    if "episode_id" in entry:
        epid = entry["episode_id"]
        if not isinstance(epid, str) or not _VIDEO_ID.match(epid):
            raise RegistryError(
                f"episode_id {epid!r} is not the full episode's "
                f"11-char YouTube id")
        if "episode_id_status" in entry:
            raise RegistryError("episode_id_status beside a "
                                "recorded episode_id is stale")
        out["episode_id"] = epid
    else:
        out["episode_id_status"] = _absence(
            entry, "episode_id", "episode_id_status", day,
            legacy_ok, today, pending_ok=False)

    if "related_video_set" in entry:
        if entry["related_video_set"] is not True:
            raise RegistryError(
                "related_video_set must be true -- set the "
                "related video (the full episode) in Studio, "
                "then record it")
        if "related_video_status" in entry:
            raise RegistryError("related_video_status beside "
                                "related_video_set is stale")
        out["related_video_set"] = True
    else:
        out["related_video_status"] = _absence(
            entry, "related_video_set", "related_video_status",
            day, legacy_ok, today, pending_ok=True)

    present = [k for k in _METRICS_48H if k in entry]
    if present:
        if len(present) != len(_METRICS_48H):
            raise RegistryError(
                f"48h metrics recorded partially {present} -- "
                f"views_48h, viewed_vs_swiped_pct_48h and "
                f"metrics_48h_as_of go together")
        if "metrics_48h_status" in entry:
            raise RegistryError("metrics_48h_status beside "
                                "recorded 48h metrics is stale")
        views = entry["views_48h"]
        if isinstance(views, bool) or not isinstance(views, int) \
                or views < 0:
            raise RegistryError(
                f"views_48h {views!r} is not a non-negative int")
        pct = entry["viewed_vs_swiped_pct_48h"]
        if isinstance(pct, bool) or not isinstance(pct, (int, float)) \
                or not 0 <= pct <= 100:
            raise RegistryError(
                f"viewed_vs_swiped_pct_48h {pct!r} is not a "
                f"percent 0-100 (Studio: viewed vs swiped away)")
        from datetime import timedelta
        as_of = _day(entry["metrics_48h_as_of"])
        if as_of < day + timedelta(days=WINDOW_DAYS):
            raise RegistryError(
                f"metrics_48h_as_of {as_of} is before upload "
                f"{day} + 48h -- not a 48h reading")
        if as_of > today:
            raise RegistryError(
                f"metrics_48h_as_of {as_of} is in the future")
        out.update(views_48h=views, viewed_vs_swiped_pct_48h=pct,
                   metrics_48h_as_of=as_of.isoformat())
    else:
        out["metrics_48h_status"] = _absence(
            entry, "48h metrics", "metrics_48h_status", day,
            legacy_ok, today, pending_ok=True)

    if "views" in entry:
        views = entry["views"]
        if isinstance(views, bool) or not isinstance(views, int) or views < 0:
            raise RegistryError(f"views {views!r} is not a non-negative int")
        out["views"] = views
        if "views_as_of" not in entry:
            raise RegistryError(
                "views recorded without a valid views_as_of date")
        out["views_as_of"] = _day(entry["views_as_of"]).isoformat()
    elif "views_as_of" in entry:
        raise RegistryError("views_as_of recorded without views")
    return out


def validate_registry(doc, today=None):
    """Problems list for a registry document (empty = valid).
    `today` (default: America/New_York today) judges the 48h
    pending window."""
    problems = []
    if not isinstance(doc, dict):
        return ["registry is not a JSON object"]
    shorts = doc.get("shorts")
    entries = doc.get("entries")
    if not isinstance(shorts, list) or not all(
            isinstance(s, str) and _VIDEO_ID.match(s) for s in shorts):
        problems.append("shorts is not a list of 11-char video ids")
        shorts = []
    if len(set(shorts)) != len(shorts):
        problems.append("shorts list carries a duplicate id")
    if not isinstance(entries, list):
        return problems + ["entries is not a list"]
    seen_ids = set()
    by_date = {}
    for raw in entries:
        try:
            entry = validate_entry(raw, legacy_ok=True, today=today)
        except RegistryError as exc:
            problems.append(str(exc))
            continue
        if entry["video_id"] in seen_ids:
            problems.append(f"duplicate entry for {entry['video_id']}")
        seen_ids.add(entry["video_id"])
        by_date.setdefault(entry["date"], []).append(entry)
        if entry["video_id"] not in shorts:
            problems.append(
                f"entry {entry['video_id']} missing from the shorts claimed list")
    # Slot collisions, order-independent: grouping by date
    # first means slotted-then-slotless and slotless-then-
    # slotted judge identically.
    for day, day_entries in sorted(by_date.items()):
        slots = [e["slot"] for e in day_entries if "slot" in e]
        if len(set(slots)) != len(slots):
            dup = sorted({s for s in slots if slots.count(s) > 1})
            problems.append(
                f"two Shorts registered in slot {dup} on {day}")
        if len(day_entries) > 1 and len(slots) < len(day_entries):
            problems.append(
                f"{day} carries a slotless legacy entry beside "
                f"another entry -- its actual slot is unrecorded, "
                f"so no second Short that day can prove a free slot")
    return problems


def load_registry(path, allow_missing=False, today=None):
    """Validated registry document. A missing file is a
    refusal unless allow_missing (the writer creating a new
    registry, the uploader's pre-check) -- validating a
    registry that is not there is never a pass."""
    path = Path(path)
    if not path.is_file():
        if allow_missing:
            return {"shorts": [], "entries": []}
        raise RegistryError(f"registry {path} does not exist")
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise RegistryError(f"registry {path} is not JSON: {exc}")
    problems = validate_registry(doc, today=today)
    if problems:
        raise RegistryError(
            f"registry {path} does not validate: " + "; ".join(problems))
    return doc


def _write(path, doc, today=None):
    problems = validate_registry(doc, today=today)
    if problems:
        raise RegistryError("refusing to write an invalid registry: "
                            + "; ".join(problems))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def record_entry(path, video_id, related_video_set=False,
                 views_48h=None, viewed_vs_swiped_pct_48h=None,
                 metrics_48h_as_of=None, today=None):
    """Fill the pending Phase 2 fields of one registered Short:
    related_video_set (Studio-verified) and/or the 48h pair
    with its date. The only update path; never invents a value
    the caller did not read."""
    doc = load_registry(path, today=today)
    entries = doc.get("entries") or []
    match = [e for e in entries if e.get("video_id") == video_id]
    if not match:
        raise RegistryError(f"{video_id} is not registered")
    entry = dict(match[0])
    if related_video_set:
        entry["related_video_set"] = True
        entry.pop("related_video_status", None)
    metrics = (views_48h, viewed_vs_swiped_pct_48h,
               metrics_48h_as_of)
    if any(v is not None for v in metrics):
        if any(v is None for v in metrics):
            raise RegistryError(
                "record the 48h metrics together: --views-48h, "
                "--viewed-vs-swiped-pct-48h and --as-of")
        entry.update(views_48h=views_48h,
                     viewed_vs_swiped_pct_48h=viewed_vs_swiped_pct_48h,
                     metrics_48h_as_of=metrics_48h_as_of)
        entry.pop("metrics_48h_status", None)
    if entry == match[0]:
        raise RegistryError("nothing to record")
    entry = validate_entry(entry, legacy_ok=True, today=today)
    doc["entries"] = [entry if e.get("video_id") == video_id else e
                      for e in entries]
    _write(path, doc, today=today)
    return entry


def add_entry(path, entry, today=None):
    """Validate + append one entry, re-derive the claimed list,
    write atomically. Returns the normalized entry. The only
    write path for new entries (record_entry fills the pending
    fields of an existing one)."""
    path = Path(path)
    entry = validate_entry(entry, today=today)
    doc = load_registry(path, allow_missing=True, today=today)
    entries = doc.get("entries") or []
    if any(e.get("video_id") == entry["video_id"] for e in entries):
        raise RegistryError(
            f"{entry['video_id']} is already registered — refusing a duplicate")
    for e in entries:
        if e.get("date") != entry["date"]:
            continue
        if "slot" not in e:
            raise RegistryError(
                f"{entry['date']} already holds slotless legacy "
                f"entry {e.get('video_id')} — its actual slot is "
                f"unrecorded, so no free slot can be proven")
        if e["slot"] == entry["slot"]:
            raise RegistryError(
                f"slot {entry['slot']} on {entry['date']} already holds "
                f"{e.get('video_id')} — two Shorts a day, one per slot")
    entries.append(entry)
    entries.sort(key=lambda e: (e["date"], e.get("slot") or 0))
    claimed = list(doc.get("shorts") or [])
    for e in entries:
        if e["video_id"] not in claimed:
            claimed.append(e["video_id"])
    doc["entries"] = entries
    doc["shorts"] = claimed
    _write(path, doc, today=today)
    return entry


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("add", help="register one uploaded Short (the one writer)")
    p.add_argument("--registry", default="docs/shorts-registry.json")
    p.add_argument("--video-id", required=True)
    p.add_argument("--date", required=True)
    p.add_argument("--slot", type=int, required=True,
                   help="1 (16:20 ET) or 2 (20:20 ET); never defaulted")
    p.add_argument("--episode", required=True)
    p.add_argument("--hook", required=True)
    p.add_argument("--episode-id", required=True,
                   help="the full episode's YouTube video id")
    p.add_argument("--related-video-set", action="store_true",
                   help="the related video is already set in Studio "
                        "(otherwise recorded as pending)")
    p.add_argument("--views", type=int)
    p.add_argument("--views-as-of")
    p = sub.add_parser("record", help="record the related video / "
                       "48h metrics of a registered Short")
    p.add_argument("--registry", default="docs/shorts-registry.json")
    p.add_argument("--video-id", required=True)
    p.add_argument("--related-video-set", action="store_true")
    p.add_argument("--views-48h", type=int)
    p.add_argument("--viewed-vs-swiped-pct-48h", type=float)
    p.add_argument("--as-of", help="YYYY-MM-DD of the 48h reading")
    p = sub.add_parser("validate", help="validate the registry, write nothing")
    p.add_argument("--registry", default="docs/shorts-registry.json")
    a = ap.parse_args(argv)
    try:
        if a.command == "validate":
            doc = load_registry(a.registry)
            print(f"registry OK: {len(doc.get('entries') or [])} entries, "
                  f"{len(doc.get('shorts') or [])} claimed ids")
            return 0
        if a.command == "record":
            entry = record_entry(
                a.registry, a.video_id, a.related_video_set,
                a.views_48h, a.viewed_vs_swiped_pct_48h, a.as_of)
            print(f"recorded {entry['video_id']}")
            return 0
        entry = {"video_id": a.video_id, "date": a.date, "slot": a.slot,
                 "episode": a.episode, "hook": a.hook,
                 "episode_id": a.episode_id,
                 "metrics_48h_status": PENDING}
        if a.related_video_set:
            entry["related_video_set"] = True
        else:
            entry["related_video_status"] = PENDING
        if a.views is not None:
            entry["views"] = a.views
            entry["views_as_of"] = a.views_as_of
        added = add_entry(a.registry, entry)
        print(f"registered {added['video_id']} {added['date']} "
              f"slot {added['slot']} E{added['episode']}")
        return 0
    except RegistryError as exc:
        print(f"shorts registry refused: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
