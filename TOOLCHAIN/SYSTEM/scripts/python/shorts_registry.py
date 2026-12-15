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

Entry shape: {video_id, date, slot, episode, hook} plus
optional {views, views_as_of} (views only with its date).

Legacy entries -- honest absence, never invented values.
The 14 entries now in the file were registered by hand on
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
         "hook_status", "views", "views_as_of"}

# Date bounds for honest legacy absence (see module docstring).
WRITER_FROM = date(2026, 12, 14)      # this writer landed
LEGACY_THROUGH = date(2026, 12, 23)   # last pre-writer entry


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


def validate_entry(entry, legacy_ok=False):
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


def validate_registry(doc):
    """Problems list for a registry document (empty = valid)."""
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
            entry = validate_entry(raw, legacy_ok=True)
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


def load_registry(path, allow_missing=False):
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
    problems = validate_registry(doc)
    if problems:
        raise RegistryError(
            f"registry {path} does not validate: " + "; ".join(problems))
    return doc


def add_entry(path, entry):
    """Validate + append one entry, re-derive the claimed list,
    write atomically. Returns the normalized entry. The only
    write path for the registry."""
    path = Path(path)
    entry = validate_entry(entry)
    doc = load_registry(path, allow_missing=True)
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
    problems = validate_registry(doc)
    if problems:
        raise RegistryError("refusing to write an invalid registry: "
                            + "; ".join(problems))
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
    p.add_argument("--views", type=int)
    p.add_argument("--views-as-of")
    p = sub.add_parser("validate", help="validate the registry, write nothing")
    p.add_argument("--registry", default="docs/shorts-registry.json")
    a = ap.parse_args(argv)
    try:
        if a.command == "validate":
            doc = load_registry(a.registry)
            print(f"registry OK: {len(doc.get('entries') or [])} entries, "
                  f"{len(doc.get('shorts') or [])} claimed ids")
            return 0
        entry = {"video_id": a.video_id, "date": a.date, "slot": a.slot,
                 "episode": a.episode, "hook": a.hook}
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
