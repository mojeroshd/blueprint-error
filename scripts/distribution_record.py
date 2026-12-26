#!/usr/bin/env python3
"""Build the typed 48h distribution row from an analytics pull.

previous_distribution (production line station 1, from E21)
binds a hand-typed timeledger.distribution-48h.v1 whose
metrics must cross-check against the bound
analytics_checkpoint.py output. Hand-typing those numbers is
the transcription step this producer deletes: it reads the
checkpoint output (day 2, the 48h per-video row), refuses
when any of impressions/ctr/views/subs is missing or blocked
(impressions/CTR are Studio-only — supply them to the
checkpoint via --studio-json; no proxy is substituted here
either), and writes the typed row binding the analytics
file's SHA-256. The episode-state seal re-derives every
cross-check; this producer only removes the manual copy.
"""
import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

METRICS = ("impressions", "ctr", "views", "subs")

# Append, never insert at 0: scripts/ holds CLI wrappers named like
# the TOOLCHAIN modules (listening_record, episode_state), and a
# front-of-path insert here shadowed them for later importers.
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parent))
from yt_revival import packaging_recommendation  # noqa: E402


class DistributionError(ValueError):
    pass


def _metric_value(metrics, name):
    entry = metrics.get(name)
    if isinstance(entry, dict):
        if entry.get("status") in ("blocked", "studio_only"):
            return None, entry.get("status")
        return entry.get("value"), entry.get("source")
    return entry, None


def build_distribution(analytics_path, previous_episode,
                       previous_published_at, shorts, seeding):
    analytics_path = Path(analytics_path)
    raw = analytics_path.read_bytes()
    try:
        doc = json.loads(raw.decode("utf-8"))
    except ValueError as exc:
        raise DistributionError(f"analytics output is not JSON: {exc}")
    if doc.get("schema") != "timeledger.analytics-checkpoint.v2" \
            or doc.get("producer") != "scripts/analytics_checkpoint.py":
        raise DistributionError(
            "analytics file is not an analytics_checkpoint.py "
            "output — run scripts/analytics_checkpoint.py "
            "--checkpoint-day 2 first")
    if doc.get("checkpoint_day") != 2:
        raise DistributionError(
            f"checkpoint_day is {doc.get('checkpoint_day')!r}, "
            f"not 2 — the 48h row binds the day-2 pull")
    metrics_doc = doc.get("metrics")
    if not isinstance(metrics_doc, dict):
        raise DistributionError("analytics output carries no metrics")
    metrics = {}
    for name in METRICS:
        value, source = _metric_value(metrics_doc, name)
        if value is None or isinstance(value, bool) \
                or not isinstance(value, (int, float)):
            raise DistributionError(
                f"metric {name} is {source or 'missing'} in the "
                f"analytics output — impressions/CTR come from "
                f"Studio via --studio-json, views/subs from the "
                f"API; no proxy is substituted")
        metrics[name] = value
    measured = str(doc.get("observed_at") or doc.get("date") or "")[:10]
    try:
        measured_day = date.fromisoformat(measured)
        published_day = date.fromisoformat(
            str(previous_published_at)[:10])
    except ValueError:
        raise DistributionError(
            "measured_at / previous_published_at is not a date")
    if (measured_day - published_day).days < 2:
        raise DistributionError(
            f"measured {measured} is before published+48h "
            f"({previous_published_at})")
    for label, urls in (("shorts", shorts), ("seeding", seeding)):
        if not urls or not all(
                isinstance(u, str)
                and re.match(r"https?://[^\s]+", u) for u in urls):
            raise DistributionError(f"{label} must be non-empty URLs")
    # CTR -> packaging (Phase 2, 2026-12-25): the 48h CTR
    # verdict travels with the row so the next topic station's
    # packaging.md answers it (`CTR verdict:` line). Recomputed
    # from the bound CTR; a checkpoint output that carries a
    # different recommendation is refused, never copied blind.
    recommendation = packaging_recommendation(2, {"ctr": metrics["ctr"]})
    carried = doc.get("packaging_recommendation")
    if carried is not None and carried != recommendation:
        raise DistributionError(
            "analytics packaging_recommendation disagrees with "
            "the one recomputed from its own CTR — re-run "
            "scripts/analytics_checkpoint.py")
    return {
        "schema": "timeledger.distribution-48h.v1",
        "previous_episode": int(previous_episode),
        "previous_published_at": str(previous_published_at)[:10],
        "measured_at": measured,
        "metrics": metrics,
        "analytics_sha256": hashlib.sha256(raw).hexdigest(),
        "analytics_video_id": doc.get("video_id"),
        "shorts": list(shorts),
        "seeding": list(seeding),
        "packaging_recommendation": recommendation,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--analytics", required=True,
                    help="analytics-day2-*.json from "
                         "scripts/analytics_checkpoint.py")
    ap.add_argument("--previous-episode", type=int, required=True)
    ap.add_argument("--previous-published-at", required=True,
                    help="catalogue publish date YYYY-MM-DD")
    ap.add_argument("--short", action="append", required=True,
                    help="Short URL of the previous episode (repeatable)")
    ap.add_argument("--seeding", action="append", required=True,
                    help="Reddit/Quora permalink (repeatable)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        row = build_distribution(a.analytics, a.previous_episode,
                                 a.previous_published_at,
                                 a.short, a.seeding)
    except (DistributionError, OSError) as exc:
        print(f"distribution record refused: {exc}", file=sys.stderr)
        return 2
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(row, indent=1) + "\n", encoding="utf-8")
    print(f"distribution-48h -> {out} "
          f"(E{row['previous_episode']}, measured {row['measured_at']}; "
          f"CTR verdict for the next packaging.md: "
          f"{row['packaging_recommendation']['action']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
