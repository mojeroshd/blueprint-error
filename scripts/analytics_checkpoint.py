#!/usr/bin/env python3
"""Read-only day-2/7/14/30 growth checkpoint (day 2 = 48h per-video row): full metric set + target verdicts.

Pulls views/watch time/subscribers/traffic sources/search terms/top
videos/Shorts from the YouTube Analytics API (each query separately,
so a 403 scope refusal is recorded per metric), subscriber total
from the Data API, and fills the Studio-only metrics (impressions,
CTR, search impressions, Shorts viewed-vs-swiped) from --studio-json
— the cron's Studio read; exact Studio fields per metric are in
docs/CAPABILITIES.md ("Analytics checkpoint pull") and in the output
itself. Verdicts are vs the docs/growth-30day-plan-2026-12-10.md
targets from the 2026-12-10 baseline (50 views, 489 impressions,
CTR 2.3%, 0 new / 60 total subscribers).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import yt_revival as R


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--video-id", required=True)
    ap.add_argument("--checkpoint-day", type=int, required=True, choices=[2, 7, 14, 30])
    ap.add_argument("--out", required=True)
    ap.add_argument("--studio-json",
                    help="JSON file (or inline JSON object) with the Studio-read "
                         "fields; see STUDIO_FIELDS in scripts/yt_revival.py")
    ap.add_argument("--end-date", help="checkpoint window end, YYYY-MM-DD "
                                       "(default: today)")
    a = ap.parse_args()
    studio = None
    if a.studio_json:
        raw = (Path(a.studio_json).read_text(encoding="utf-8")
               if Path(a.studio_json).exists() else a.studio_json)
        try:
            studio = json.loads(raw)
        except ValueError as exc:
            print(f"FAILED: --studio-json is not JSON: {exc}",
                  file=sys.stderr)
            return 2
        if not isinstance(studio, dict):
            print("FAILED: --studio-json must be a JSON object "
                  "of Studio-read fields", file=sys.stderr)
            return 2
        unknown = sorted(set(studio) - set(R.STUDIO_FIELDS)
                         - {"impressions", "ctr"})
        if unknown:
            print(f"FAILED: --studio-json keys {unknown} are "
                  f"not Studio fields (see STUDIO_FIELDS in "
                  f"scripts/yt_revival.py) — a mistyped key "
                  f"would silently leave the metric studio_only",
                  file=sys.stderr)
            return 2
    try:
        doc = R.analytics_entry(a.video_id, Path(a.out), a.checkpoint_day,
                                studio=studio, end_date=a.end_date)
    except Exception as exc:
        print(f"FAILED: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(doc, indent=2, ensure_ascii=False)[:8000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
