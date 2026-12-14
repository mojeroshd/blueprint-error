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


def validate_entry(entry, legacy_ok=False):
    """Normalized entry or RegistryError. Pure. legacy_ok
    tolerates the pre-writer entries that record no episode
    (the 2026-12-10 Short); a NEW entry always names its
    episode — previous_distribution binds Shorts by it."""
    if not isinstance(entry, dict):
        raise RegistryError("registry entry is not a record")
    vid = entry.get("video_id")
    if not isinstance(vid, str) or not _VIDEO_ID.match(vid):
        raise RegistryError(f"video_id {vid!r} is not an 11-char YouTube id")
    day = entry.get("date")
    try:
        date.fromisoformat(str(day))
    except ValueError:
        raise RegistryError(f"date {day!r} is not YYYY-MM-DD")
    slot = entry.get("slot", 1)
    if slot not in (1, 2):
        raise RegistryError(f"slot {slot!r} is not 1 (16:20 ET) or 2 (20:20 ET)")
    hook = entry.get("hook")
    if not isinstance(hook, str) or len(hook.strip()) < 8:
        raise RegistryError("hook is missing or a shell")
    episode = entry.get("episode")
    if episode is None and legacy_ok:
        episode = None
    else:
        episode = _episode_number(episode)
    out = {"video_id": vid, "date": str(day), "slot": slot,
           "episode": episode, "hook": hook.strip()}
    if "views" in entry:
        views = entry["views"]
        if isinstance(views, bool) or not isinstance(views, int) or views < 0:
            raise RegistryError(f"views {views!r} is not a non-negative int")
        as_of = entry.get("views_as_of")
        try:
            date.fromisoformat(str(as_of))
        except ValueError:
            raise RegistryError("views recorded without a valid views_as_of date")
        out["views"] = views
        out["views_as_of"] = str(as_of)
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
    seen_ids, seen_slots = set(), set()
    for raw in entries:
        try:
            entry = validate_entry(raw, legacy_ok=True)
        except RegistryError as exc:
            problems.append(str(exc))
            continue
        if entry["video_id"] in seen_ids:
            problems.append(f"duplicate entry for {entry['video_id']}")
        seen_ids.add(entry["video_id"])
        key = (entry["date"], entry["slot"])
        # Legacy entries predate slot recording (all slot 1 by
        # default); two legacy entries may share a date only if
        # one of them actually records its slot.
        if key in seen_slots and "slot" in raw:
            problems.append(
                f"two Shorts registered in slot {entry['slot']} on {entry['date']}")
        seen_slots.add(key)
        if entry["video_id"] not in shorts:
            problems.append(
                f"entry {entry['video_id']} missing from the shorts claimed list")
    return problems


def load_registry(path):
    path = Path(path)
    if not path.is_file():
        return {"shorts": [], "entries": []}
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
    doc = load_registry(path)
    entries = doc.get("entries") or []
    if any(e.get("video_id") == entry["video_id"] for e in entries):
        raise RegistryError(
            f"{entry['video_id']} is already registered — refusing a duplicate")
    for e in entries:
        if e.get("date") == entry["date"] and e.get("slot", 1) == entry["slot"] \
                and "slot" in e:
            raise RegistryError(
                f"slot {entry['slot']} on {entry['date']} already holds "
                f"{e.get('video_id')} — two Shorts a day, one per slot")
    entries.append(entry)
    entries.sort(key=lambda e: (e["date"], e.get("slot", 1)))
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
    p.add_argument("--slot", type=int, default=1)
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
