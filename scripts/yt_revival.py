#!/usr/bin/env python3
"""Standalone revival entries (owner order 2026-12-10, workstream 11).

Thin, project-free entries on the EXISTING yt_outlier quota transport
(TOOLCHAIN/.../youtube-outlier-research-v1.10.1): every Data API call goes
through YouTubeAPI.request, so quota is reserved, recorded in the state
DB's quota_usage ledger, and capped by the shipped config.example.yaml
(bucketed model). The front_* project/consent wrappers stay as they are;
these entries exist so Gate-1 / comment-mining / checkpoint work no longer
needs a front project to run at all.

State (quota DB + cache) lives outside the repo: --state-dir, else
$YT_REVIVAL_STATE_DIR, else <workspace>/studio-work/runtime/yt-revival/
where <workspace> is $TIMELEDGER_WORKSPACE or derived from this repo's
location (the repo's grandparent — on the owner's machine ~/workspace). API key: $YOUTUBE_API_KEY or $YOUTUBE_API_KEY_FILE or
<workspace>/user/files/API-YouTube.txt (read into the environment only,
never printed). No absolute home paths are baked in: every machine-local
location resolves from the environment or relative to the repo, so the
entries run from any clone. runtime.max_retries is forced to 0: no
hidden quota burn.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "TOOLCHAIN/SYSTEM/scripts/python/research/TOOLS/youtube-outlier-research-v1.10.1"
CONFIG_EXAMPLE = (ROOT / "TOOLCHAIN/SYSTEM/config/research/TOOLS/"
                  "youtube-outlier-research-v1.10.1/config.example.yaml")


def _workspace() -> Path:
    """Owner workspace root: $TIMELEDGER_WORKSPACE, else derived from
    the repo location (repo = <workspace>/studio-work/kit-builder, so
    the workspace is ROOT's grandparent). Portable: no baked
    absolute home path, and any clone can point the env var elsewhere."""
    env = os.getenv("TIMELEDGER_WORKSPACE")
    if env:
        return Path(env).expanduser()
    return ROOT.parents[1] if len(ROOT.parents) > 1 else ROOT.parent


def _env_path(name: str, default: Path) -> Path:
    env = os.getenv(name)
    return Path(env).expanduser() if env else default


WORKSPACE = _workspace()
RUNTIME = WORKSPACE / "studio-work" / "runtime"
DEFAULT_STATE = _env_path("YT_REVIVAL_STATE_DIR", RUNTIME / "yt-revival")
KEY_FILE = _env_path("YOUTUBE_API_KEY_FILE",
                     WORKSPACE / "user" / "files" / "API-YouTube.txt")
sys.path.insert(0, str(TOOL / "src"))
_deps_env = os.getenv("YT_REVIVAL_DEPS_DIRS")
for _deps in ([Path(p).expanduser() for p in _deps_env.split(os.pathsep) if p]
              if _deps_env else [RUNTIME / "kitdeps", RUNTIME / "kitdeps313"]):
    if _deps.is_dir():  # recorded deps home (langdetect etc.), not on system python
        sys.path.append(str(_deps))

VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")


def today() -> str:
    return datetime.now(UTC).date().isoformat()


def stamp() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def write_json(path: Path, doc: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def producer(tool: str, inputs: dict,
             payload: dict | None = None) -> dict:
    """Producer provenance (audit 2026-12-11): a hand-written
    JSON with the right schema passed demand-evidence checks.
    Gate-1 artifacts now carry who produced them, from what
    inputs, and when; episode_state requires the record and
    binds inputs.query to the artifact query.

    Red-team 2026-12-11: a copied producer block over
    invented items passed, because only the inputs were
    hashed. The block now also carries payload_sha256 over
    the whole artifact minus the producer block itself, so
    swapping the recorded result under a real producer
    record refuses. (Residual, docs/DECISIONS.md: the hash
    is unkeyed — a forger who recomputes it still passes;
    it proves the payload was not swapped after production,
    not that the tool ran.)"""
    record = {"tool": tool, "version": "1",
              "inputs": inputs, "produced_at": stamp(),
              "inputs_sha256": hashlib.sha256(json.dumps(
                  inputs, sort_keys=True).encode()).hexdigest()}
    if payload is not None:
        record["payload_sha256"] = hashlib.sha256(json.dumps(
            payload, sort_keys=True).encode()).hexdigest()
    return record


def seal_producer(doc: dict, tool: str, inputs: dict) -> dict:
    """Attach the producer record binding this exact payload."""
    payload = {k: v for k, v in doc.items() if k != "producer"}
    doc["producer"] = producer(tool, inputs, payload=payload)
    return doc


# ---------------------------------------------------------------- transport
def make_api(state_dir: Path | None = None):
    """(api, cfg, db) on the existing quota transport; quota ledger in state DB."""
    from yt_outlier.api import YouTubeAPI
    from yt_outlier.config import load_config
    from yt_outlier.db import Database

    state = Path(state_dir) if state_dir else DEFAULT_STATE
    state.mkdir(parents=True, exist_ok=True)
    if not os.getenv("YOUTUBE_API_KEY") and KEY_FILE.exists():
        os.environ["YOUTUBE_API_KEY"] = KEY_FILE.read_text(encoding="utf-8").strip()
    cfg = load_config(CONFIG_EXAMPLE)
    cfg["database_path"] = str(state / "youtube_outliers.db")
    cfg["export"]["directory"] = str(state / "exports")
    cfg["runtime"]["max_retries"] = 0
    db = Database(cfg["database_path"])
    if not db.schema_path.exists():  # schema.sql is pinned under SYSTEM/assets, source under scripts/
        db.schema_path = (ROOT / "TOOLCHAIN/SYSTEM/assets/research/TOOLS/"
                          "youtube-outlier-research-v1.10.1/src/yt_outlier/schema.sql")
    db.init()
    return YouTubeAPI(db, cfg), cfg, db


def quota_today(db, cfg) -> dict:
    """Recorded quota spend today (Pacific usage date), by bucket and endpoint."""
    from yt_outlier.quota import quota_usage_date

    with db.connect() as con:
        rows = con.execute(
            "SELECT bucket,endpoint,COALESCE(SUM(actual_units),0),COALESCE(SUM(request_count),0)"
            " FROM quota_usage WHERE api_profile=? AND usage_date=? GROUP BY bucket,endpoint",
            (str(cfg.get("api_profile", "legacy-default")), quota_usage_date())).fetchall()
    return {"usage_date": quota_usage_date(),
            "rows": [{"bucket": r[0], "endpoint": r[1], "units": int(r[2]), "calls": int(r[3])}
                     for r in rows]}


def quota_delta(before: dict, after: dict) -> dict:
    def keyed(d):
        return {(r["bucket"], r["endpoint"]): (r["units"], r["calls"]) for r in d["rows"]}
    b, a = keyed(before), keyed(after)
    rows = []
    for k in sorted(set(a) | set(b)):
        du = a.get(k, (0, 0))[0] - b.get(k, (0, 0))[0]
        dc = a.get(k, (0, 0))[1] - b.get(k, (0, 0))[1]
        if du or dc:
            rows.append({"bucket": k[0], "endpoint": k[1], "units": du, "calls": dc})
    return {"usage_date": after["usage_date"], "spent": rows,
            "total_units": sum(r["units"] for r in rows),
            "total_calls": sum(r["calls"] for r in rows)}


# ---------------------------------------------------------------- Gate-1 topic check
def topic_check_entry(topic: str, query: str, match: str, out: Path,
                      exclude: str = "", days: int = 180, state_dir=None) -> dict:
    """One candidate, Gate-1: yt_outlier topic-check (3 searches + stats)."""
    from yt_outlier import topic_check as TC

    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    topics_file = out / "topics.csv"
    with topics_file.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["topic", "query", "match", "exclude"])
        w.writeheader()
        w.writerow({"topic": topic, "query": query, "match": match, "exclude": exclude})
    api, cfg, db = make_api(state_dir)
    before = quota_today(db, cfg)
    topics = TC.read_topics(topics_file)
    result = TC.run(api, cfg, topics, {"days": days})
    quota = quota_delta(before, quota_today(db, cfg))
    paths = TC.write_outputs(result, topics, out,
                             {"api_requests": api.stats["api_requests"],
                              "cache_hits": api.stats["cache_hits"], "quota": quota})
    cands = [r for r in result["videos"] if r.get("candidate_eligible")]
    doc = {"schema": "timeledger.gate1-topic-check.v1", "date": today(),
           "observed_at": stamp(),
           "topic": topic, "query": query, "match": match,
           "summary": result["summary"], "quota": quota,
           "relevance_review": result.get("review_status"),
           "candidate_eligible": len(cands),
           "top_candidates": [{"video_id": r["video_id"], "title": r["title"],
                               "views": r["views"], "subscribers": r["subscribers"]}
                              for r in sorted(cands, key=lambda r: -(r["views"] or 0))[:5]],
           "note": ("verdict stays INSUFFICIENT until every keyword candidate gets a "
                    "relevance decision (yt_outlier topic-check-review); candidate "
                    "counts above are the pre-review evidence"),
           "files": [str(p) for p in paths]}
    seal_producer(doc, "scripts/gate1_topic_check.py",
                  {"topic": topic, "query": query,
                   "match": match})
    write_json(out / "topic_check_entry.json", doc)
    return doc


# ---------------------------------------------------------------- discovery / outlier scoring
def outlier_score(views: int, subscribers: int | None, age_days: float) -> dict:
    """Gate-1 outlier evidence: views against the channel's subscriber base."""
    subs = subscribers if subscribers else None
    return {"views": views, "subscribers": subs,
            "views_per_subscriber": round(views / subs, 2) if subs else None,
            "views_per_day": round(views / max(age_days, 1.0), 1),
            "small_channel": bool(subs is not None and subs < 100_000)}


def outlier_entry(query: str, out: Path, max_results: int = 25, state_dir=None) -> dict:
    """Discovery + outlier scoring for one query: 1 search + videos + channels."""
    from yt_outlier.pipeline import age_days, parse_duration

    api, cfg, db = make_api(state_dir)
    before = quota_today(db, cfg)
    data = api.search(part="snippet", q=query, type="video", order="viewCount",
                      regionCode=cfg["search"]["region_code"],
                      relevanceLanguage=cfg["search"]["relevance_language"],
                      maxResults=max_results)
    ids = [it["id"]["videoId"] for it in data.get("items", []) if it.get("id", {}).get("videoId")]
    videos = api.videos(ids).get("items", []) if ids else []
    chan_ids = list(dict.fromkeys(v["snippet"]["channelId"] for v in videos))
    channels = {c["id"]: c for c in api.channels(chan_ids).get("items", [])} if chan_ids else {}
    quota = quota_delta(before, quota_today(db, cfg))
    rows = []
    for v in videos:
        sn, st = v.get("snippet", {}), v.get("statistics", {})
        chan = channels.get(sn.get("channelId"), {})
        cst = chan.get("statistics", {})
        subs = None if cst.get("hiddenSubscriberCount") else (
            int(cst["subscriberCount"]) if cst.get("subscriberCount") is not None else None)
        views = int(st.get("viewCount") or 0)
        rows.append({"video_id": v["id"], "title": sn.get("title", ""),
                     "channel": sn.get("channelTitle", ""), "channel_id": sn.get("channelId"),
                     "published": sn.get("publishedAt"),
                     "duration_seconds": parse_duration(v.get("contentDetails", {}).get("duration")),
                     **outlier_score(views, subs, age_days(sn["publishedAt"]))})
    rows.sort(key=lambda r: (r["views_per_subscriber"] is not None,
                             r["views_per_subscriber"] or 0), reverse=True)
    doc = {"schema": "timeledger.gate1-outlier.v1", "date": today(), "observed_at": stamp(),
           "query": query, "quota": quota, "videos": rows,
           "small_channel_outliers": [r for r in rows if r["small_channel"]
                                      and (r["views_per_subscriber"] or 0) >= 3]}
    seal_producer(doc, "scripts/gate1_outlier.py",
                  {"query": query, "max_results": max_results})
    write_json(Path(out) / f"outlier-{today()}.json", doc)
    return doc


# ---------------------------------------------------------------- comment mining (standing route)
def comments_entry(video_id: str, out: Path, limit: int = 50, state_dir=None) -> dict:
    """Top comments for one video via commentThreads.list (1 quota unit/call).

    THE standing comment-mining route (docs/CAPABILITIES.md). Output shape
    {comments:[{text,...}]} is what the comparison seal accepts.
    """
    if not VIDEO_ID.match(video_id or ""):
        raise ValueError(f"exact 11-char video id required, got {video_id!r}")
    api, cfg, db = make_api(state_dir)
    before = quota_today(db, cfg)
    data = api.comment_threads(video_id, max_results=min(max(limit, 1), 100))
    quota = quota_delta(before, quota_today(db, cfg))
    comments = []
    for it in data.get("items", []):
        top = it.get("snippet", {}).get("topLevelComment", {}).get("snippet", {})
        comments.append({"text": top.get("textDisplay", ""),
                         "author": top.get("authorDisplayName", ""),
                         "likes": top.get("likeCount", 0),
                         "published": top.get("publishedAt", ""),
                         "replies": it.get("snippet", {}).get("totalReplyCount", 0)})
    doc = {"schema": "timeledger.comments.v1", "date": today(), "observed_at": stamp(),
           "video_id": video_id, "source": "YouTube Data API v3 commentThreads.list order=relevance",
           "quota": quota, "comments": comments}
    write_json(Path(out) / "comments.json", doc)
    return doc


# ---------------------------------------------------------------- autocomplete (no key)
def parse_autocomplete(text: str) -> list[str]:
    """client=youtube wraps JSON in window.google.ac.h([...]); firefox is bare JSON."""
    text = text.strip()
    if text.startswith("window.google.ac.h("):
        text = text[len("window.google.ac.h("):].rstrip(");")
    data = json.loads(text)
    out = []
    for item in data[1]:
        out.append(item[0] if isinstance(item, list) else item)
    return out


def autocomplete_entry(query: str, out: Path) -> dict:
    """YouTube autocomplete completions for a query stem; dated Gate-1 evidence."""
    import requests

    last = None
    for attempt in range(3):
        try:
            r = requests.get("https://suggestqueries.google.com/complete/search",
                             params={"client": "youtube", "q": query},
                             headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
            r.raise_for_status()
            suggestions = parse_autocomplete(r.text)
            break
        except Exception as exc:  # proxy is flaky; bounded retry, then report plainly
            last = exc
            time.sleep(2 * (attempt + 1))
    else:
        raise RuntimeError(f"autocomplete fetch failed after 3 attempts: {last}")
    doc = {"schema": "timeledger.gate1-autocomplete.v1", "date": today(),
           "observed_at": stamp(),
           "query": query,
           "source": "suggestqueries.google.com client=youtube (no API key, no quota)",
           "suggestions": suggestions}
    seal_producer(doc, "scripts/gate1_autocomplete.py",
                  {"query": query})
    write_json(Path(out) / f"autocomplete-{today()}.json", doc)
    return doc


# ---------------------------------------------------------------- Google Trends (direct endpoint)
def trends_direction(values: list[int]) -> dict:
    """Direction from a weekly interest series: last 12 points vs the 12 before."""
    if len(values) < 8:
        return {"direction": "insufficient_data", "points": len(values)}
    recent = values[-12:]
    prior = values[-24:-12] or values[:-12]
    r = sum(recent) / len(recent)
    p = sum(prior) / len(prior) if prior else 0.0
    direction = "rising" if r > p * 1.15 else "falling" if r < p * 0.85 else "flat"
    if p == 0 and r == 0:
        direction = "no_measurable_interest"
    return {"direction": direction, "recent_mean": round(r, 2),
            "prior_mean": round(p, 2), "points": len(values), "peak": max(values)}


def trends_entry(query: str, out: Path, geo: str = "US", timeframe: str = "today 5-y") -> dict:
    """Google Trends interest-over-time via the direct explore/multiline endpoints.

    No key, no pytrends dependency. property=youtube (search demand on
    YouTube itself); falls back to web search and records which was used.
    """
    import requests

    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
    try:  # warmup: explore returns HTML without session cookies
        s.get("https://trends.google.com/trends/", timeout=25)
    except Exception:
        pass
    last = None
    for prop in ("youtube", ""):
      for attempt in range(3):
        try:
            req = {"comparisonItem": [{"keyword": query, "geo": geo, "time": timeframe}],
                   "category": 0, "property": prop}
            r = s.get("https://trends.google.com/trends/api/explore",
                      params={"hl": "en-US", "tz": "300", "req": json.dumps(req)}, timeout=25)
            r.raise_for_status()
            widgets = json.loads(r.text.split("\n", 1)[1])["widgets"]
            widget = next(w for w in widgets if w.get("id") == "TIMESERIES")
            r = s.get("https://trends.google.com/trends/api/widgetdata/multiline",
                      params={"hl": "en-US", "tz": "300",
                              "req": json.dumps(widget["request"]),
                              "token": widget["token"]}, timeout=25)
            r.raise_for_status()
            timeline = json.loads(r.text.split("\n", 1)[1])["default"]["timelineData"]
            values = [int(p["value"][0]) for p in timeline]
            doc = {"schema": "timeledger.gate1-trends.v1", "date": today(),
                   "observed_at": stamp(),
                   "query": query, "geo": geo,
                   "timeframe": timeframe, "property": prop or "web",
                   "source": "trends.google.com direct explore/multiline endpoints (no key)",
                   **trends_direction(values), "values": values}
            seal_producer(doc, "scripts/gate1_trends.py",
                          {"query": query, "geo": geo,
                           "timeframe": timeframe})
            write_json(Path(out) / f"trends-{today()}.json", doc)
            return doc
        except Exception as exc:
            last = exc
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"Google Trends fetch failed (youtube and web): {last}")


# ---------------------------------------------------------------- transcripts
def _clean_vtt(text: str) -> str:
    lines, seen = [], set()
    for raw in text.splitlines():
        line = re.sub(r"<[^>]+>", "", raw).strip()
        if (not line or line.startswith(("WEBVTT", "Kind:", "Language:", "NOTE"))
                or "-->" in line or re.fullmatch(r"\d+", line) or line in seen):
            continue
        seen.add(line)
        lines.append(line)
    return "\n".join(lines) + "\n"


def _ytdlp_exe() -> str | None:
    """yt-dlp resolution, portable: $YT_DLP wins, then PATH, then the
    recorded runtime venvs under <workspace>/studio-work/runtime/
    (derived from the repo / $TIMELEDGER_WORKSPACE — no baked home)."""
    env = os.getenv("YT_DLP")
    if env:
        return env
    exe = shutil.which("yt-dlp")
    if exe:
        return exe
    for cand in sorted(RUNTIME.glob("*/ytvenv/bin/yt-dlp")) + \
            sorted(RUNTIME.glob("*/venv/bin/yt-dlp")):
        if cand.exists():
            return str(cand)
    return None


def _via_ytdlp(video_id: str, scratch: Path) -> str | None:
    exe = _ytdlp_exe()
    cmd = [exe] if exe else [sys.executable, "-m", "yt_dlp"]
    try:
        r = subprocess.run(cmd + ["--skip-download", "--write-auto-subs", "--write-subs",
                                  "--sub-langs", "en.*", "--sub-format", "vtt",
                                  "-o", str(scratch / "%(id)s"), "--",
                                  f"https://www.youtube.com/watch?v={video_id}"],
                           capture_output=True, text=True, timeout=180)
    except (OSError, subprocess.TimeoutExpired):
        return None
    for vtt in sorted(scratch.glob(f"{video_id}*.vtt")):
        text = _clean_vtt(vtt.read_text(encoding="utf-8", errors="replace"))
        if text.strip():
            return text
    return None


def _via_innertube(video_id: str) -> str | None:
    """Innertube player captionTracks -> timedtext (json3). No key, no quota."""
    import requests

    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0"
    page = s.get(f"https://www.youtube.com/watch?v={video_id}", timeout=25)
    m = re.search(r'"INNERTUBE_API_KEY":"([^"]+)"', page.text)
    if not m:
        return None
    r = s.post("https://www.youtube.com/youtubei/v1/player",
               params={"key": m.group(1)},
               json={"context": {"client": {"clientName": "WEB",
                                            "clientVersion": "2.20240101.00.00"}},
                     "videoId": video_id}, timeout=25)
    r.raise_for_status()
    tracks = (r.json().get("captions", {}).get("playerCaptionsTracklistRenderer", {})
              .get("captionTracks", []))
    if not tracks:  # watch page carries the same track list
        m = re.search(r'"captionTracks":(\[\{.*?\}\])', page.text)
        if m:
            try:
                tracks = json.loads(m.group(1))
            except ValueError:
                tracks = []
    if not tracks:
        return None
    track = next((t for t in tracks if t.get("languageCode", "").startswith("en")), tracks[0])
    r = s.get(track["baseUrl"], params={"fmt": "json3"}, timeout=25)
    r.raise_for_status()
    lines = []
    for event in r.json().get("events", []):
        text = "".join(seg.get("utf8", "") for seg in event.get("segs", [])).strip()
        if text and (not lines or lines[-1] != text):
            lines.append(text)
    return "\n".join(lines) + "\n" if lines else None


def transcript_entry(video_id: str, packet: Path, owner_file: Path | None = None) -> dict:
    """Fetch one competitor transcript into packet/transcripts/ + typed manifest.

    Route order: yt-dlp captions -> Innertube/timedtext -> owner-supplied
    file (last resort). Manifest shape is the one the comparison seal
    accepts (episode_state._typed_transcript_problems): items typed
    'transcript' with file/origin/method/date/sha256, bytes preserved.
    """
    if not VIDEO_ID.match(video_id or ""):
        raise ValueError(f"exact 11-char video id required, got {video_id!r}")
    tdir = Path(packet) / "transcripts"
    tdir.mkdir(parents=True, exist_ok=True)
    text, method, origin = None, None, "agent_fetched"
    scratch = tdir / ".scratch"
    scratch.mkdir(exist_ok=True)
    try:
        text = _via_ytdlp(video_id, scratch)
        if text:
            method = "yt-dlp captions"
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    if not text:
        try:
            text = _via_innertube(video_id)
        except Exception:
            text = None
        if text:
            method = "innertube timedtext captions"
    if not text and owner_file:
        text = Path(owner_file).read_text(encoding="utf-8")
        method, origin = "owner-supplied file", "owner_supplied"
    if not text:
        raise RuntimeError(
            f"no captions obtained for {video_id} via yt-dlp or Innertube/timedtext; "
            "record the gap plainly or supply the transcript with --owner-file "
            "(never substitute the description)")
    name = f"{video_id}.txt"
    raw = text.encode("utf-8")
    (tdir / name).write_bytes(raw)
    manifest_path = tdir / "manifest.json"
    doc = {"items": []}
    if manifest_path.exists():
        doc = json.loads(manifest_path.read_text(encoding="utf-8"))
    doc["items"] = [i for i in doc.get("items", []) if i.get("file") != name]
    item = {"type": "transcript", "file": name, "video_id": video_id,
            "origin": origin, "method": method, "date": today(),
            "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
    doc["items"].append(item)
    write_json(manifest_path, doc)
    return {"schema": "timeledger.transcript-fetch.v1", "date": today(),
            "video_id": video_id, "item": item, "manifest": str(manifest_path)}


# ---------------------------------------------------------------- analytics checkpoint pull
ANALYTICS_SCOPE = "https://www.googleapis.com/auth/yt-analytics.readonly"
TOKEN_FILE = _env_path("YOUTUBE_OAUTH_TOKEN_FILE",
                       WORKSPACE / "user" / "files" / "YouTube-OAuth-Token.json")
CLIENT_FILE = _env_path("YOUTUBE_OAUTH_CLIENT_FILE",
                        WORKSPACE / "user" / "files" / "YouTube-OAuth-Client.json")

# Growth-plan baseline (docs/growth-30day-plan-2026-12-10.md, Studio
# read 2026-12-10, last 28 days) and checkpoint targets. The baseline
# holds NO search-impressions figure for the baseline week, so the
# day-7 search-impressions target needs that number supplied from
# Studio (baseline_search_impressions_7d) or it is not_evaluable.
GROWTH_BASELINE = {"date": "2026-12-10", "window_days": 28, "views": 50,
                   "impressions": 489, "ctr_pct": 2.3,
                   "new_subscribers": 0, "subscribers_total": 60,
                   "search_views": 18, "search_terms": ["gold revaluation"]}

# Exact Studio fields for every metric the Analytics API cannot give
# (thumbnail impressions / CTR / search impressions / Shorts
# viewed-vs-swiped have no Analytics API metric at all) and for any
# metric a 403 blocks. The checkpoint cron reads these in Studio
# (editor account), writes them as one JSON object, and passes it
# with --studio-json; keys are the studio_key names below.
STUDIO_FIELDS = {
    "impressions": "Studio > Analytics > Reach, video page, first 48h: 'Impressions' card",
    "ctr": "Studio > Analytics > Reach, video page, first 48h: 'Impressions click-through rate' card, percent as shown (e.g. 4.2)",
    "impressions_7d": "Studio > Analytics > Reach, custom range = checkpoint 7 days: 'Impressions' card",
    "impressions_14d": "Studio > Analytics > Reach, custom range = checkpoint 14 days: 'Impressions' card",
    "impressions_28d": "Studio > Analytics > Reach, last 28 days: 'Impressions' card",
    "ctr_28d_pct": "Studio > Analytics > Reach, last 28 days: 'Impressions click-through rate' card, percent as shown (e.g. 4.2)",
    "search_impressions_7d": "Studio > Analytics > Reach, custom range = checkpoint 7 days, traffic-source table: 'YouTube search' row, Impressions column",
    "baseline_search_impressions_7d": "Studio > Analytics > Reach, custom range 2026-12-04..2026-12-10, traffic-source table: 'YouTube search' row, Impressions column",
    "search_views_7d": "Studio > Analytics > Reach, custom range = checkpoint 7 days, traffic-source table: 'YouTube search' row, Views column",
    "search_terms": "Studio > Analytics > Reach, checkpoint range: 'YouTube search terms' table, every term listed (JSON list of strings)",
    "subscribers_total": "Studio > Analytics > Audience, checkpoint range: 'Subscribers' card total (or channel page subscriber count)",
    "new_subscribers_since_baseline": "Studio > Analytics > Audience, custom range 2026-12-11..checkpoint date: 'Subscribers' card net change",
    "shorts_viewed_vs_swiped_pct": "Per Short: Studio > Content > Shorts > open Short > Analytics: 'Viewed vs swiped away' viewed percent; JSON list, one number per Short in the window (median computed by the script)",
    "top_video_views_28d": "Studio > Analytics > Content, last 28 days: top row of 'Top content' Views column",
    "views_28d": "Studio > Analytics > Overview, last 28 days: 'Views' card",
    "watch_time_hours_28d": "Studio > Analytics > Overview, last 28 days: 'Watch time (hours)' card",
}


def _rows(report: dict) -> list[dict]:
    """Analytics API report -> list of {column: value} dicts."""
    cols = [c["name"] for c in report.get("columnHeaders", [])]
    return [dict(zip(cols, row)) for row in report.get("rows", [])]


def evaluate_checkpoint(checkpoint_day: int, m: dict) -> list[dict]:
    """Pure verdicts vs the growth-plan day-7/14/30 targets.

    `m` is the flat metric map (values or None). A target whose
    input is missing is not_evaluable with the reason — never a
    guessed pass, and no proxy metric is substituted (search views
    do not stand in for search impressions; engagedViews/views does
    not stand in for Shorts viewed-vs-swiped)."""
    def verdict(name, observed, threshold, ok=None, reason=None):
        if observed is None or ok is None:
            return {"target": name, "observed": observed,
                    "threshold": threshold, "verdict": "not_evaluable",
                    "reason": reason or "metric missing (API blocked and no Studio value supplied)"}
        return {"target": name, "observed": observed,
                "threshold": threshold,
                "verdict": "pass" if ok else "fail"}

    out = []
    if checkpoint_day == 2:
        # Day 2 is the 48h per-video distribution row; the
        # growth-plan targets start at day 7, so no verdicts.
        return out
    if checkpoint_day == 7:
        cur, base = m.get("search_impressions_7d"), m.get("baseline_search_impressions_7d")
        if cur is None or base is None:
            out.append(verdict(
                "search impressions >= 2x baseline week", cur,
                "2x baseline week",
                reason=("baseline-week search impressions were never recorded "
                        "(2026-12-10 baseline holds total impressions only); "
                        "supply baseline_search_impressions_7d from Studio"
                        if base is None else
                        "search_impressions_7d missing (Studio-only metric)")))
        elif base == 0:
            out.append(verdict("search impressions >= 2x baseline week", cur,
                               "2x baseline week",
                               reason="baseline-week search impressions = 0; a 2x ratio is undefined"))
        else:
            out.append(verdict("search impressions >= 2x baseline week", cur,
                               2 * base, cur >= 2 * base))
        n = m.get("search_terms_count")
        out.append(verdict(">= 5 distinct search terms", n, 5,
                           None if n is None else n >= 5))
    elif checkpoint_day == 14:
        v = m.get("impressions_14d")
        out.append(verdict(">= 1,500 impressions / 14 days", v, 1500,
                           None if v is None else v >= 1500))
        v = m.get("search_views_7d")
        out.append(verdict("search views >= 15 / week", v, 15,
                           None if v is None else v >= 15))
        v = m.get("shorts_median_viewed_vs_swiped_pct")
        out.append(verdict("Shorts median viewed-vs-swiped >= 55%", v, 55,
                           None if v is None else v >= 55,
                           reason="Shorts viewed-vs-swiped is Studio-only; supply shorts_viewed_vs_swiped_pct"))
    elif checkpoint_day == 30:
        v = m.get("impressions_28d")
        out.append(verdict(">= 5,000 impressions / 28 days", v, 5000,
                           None if v is None else v >= 5000))
        v = m.get("ctr_28d_pct")
        out.append(verdict("CTR >= 4%", v, 4.0,
                           None if v is None else v >= 4.0))
        v = m.get("new_subscribers_since_baseline")
        out.append(verdict(">= 25 new subscribers since 2026-12-10 baseline", v, 25,
                           None if v is None else v >= 25))
        v = m.get("top_video_views_28d")
        out.append(verdict(">= 1 video > 150 views (28-day window)", v, ">150",
                           None if v is None else v > 150))
    else:
        raise ValueError(f"checkpoint_day must be 2, 7, 14 or 30, got {checkpoint_day}")
    return out


# CTR -> packaging guidance (Phase 2 packaging order,
# 2026-12-25). The 48h CTR verdict feeds the NEXT episode's
# packaging (docs/PRODUCTION-LINE.md station 1 `packaging`:
# packaging.md carries a `CTR verdict:` line equal to the
# previous_distribution row's action), not only topic choice.
# Thresholds: the growth plan's CTR target (4%) and the
# 2026-12-10 baseline (2.3%), docs/growth-30day-plan-2026-12-10.md.
PACKAGING_RECOMMENDATION_SCHEMA = "timeledger.packaging-recommendation.v1"
CTR_TARGET_PCT = 4.0
PACKAGING_ACTIONS = ("repackage", "tighten", "keep", "measure_first")


def packaging_recommendation(checkpoint_day: int, m: dict) -> dict | None:
    """Pure: CTR verdict -> packaging action + guidance for the
    next episode's title/thumbnail. Day 2 reads the 48h `ctr`,
    day 30 the 28-day `ctr_28d_pct`; days 7/14 carry no CTR
    target, so None. A missing CTR is `measure_first`, never a
    guessed verdict. CTR values are percents (2.3 = 2.3%)."""
    key = {2: "ctr", 30: "ctr_28d_pct"}.get(checkpoint_day)
    if key is None:
        return None
    ctr = m.get(key)
    base = float(GROWTH_BASELINE["ctr_pct"])
    rec = {"schema": PACKAGING_RECOMMENDATION_SCHEMA,
           "checkpoint_day": checkpoint_day,
           "ctr_metric": key, "ctr_pct": ctr,
           "target_pct": CTR_TARGET_PCT, "baseline_pct": base,
           "applies_to": "the next episode's packaging.md "
                         "(docs/PRODUCTION-LINE.md station 1 "
                         "`packaging`, `CTR verdict:` line)"}
    if ctr is None or isinstance(ctr, bool) \
            or not isinstance(ctr, (int, float)):
        rec.update(verdict="not_evaluable", action="measure_first",
                   guidance=["CTR is Studio-only: read it (Reach > "
                             "Impressions click-through rate) and "
                             "re-run the checkpoint with --studio-json "
                             "before deciding packaging"])
        return rec
    story = ("story-first title: a recognizable anchor/name in the "
             "first ~40 chars plus a specific number or contrast, <= 55 chars, never "
             "'Explained' / 'What Was' (docs/STAGE_RULES.md P4)")
    mobile = ("thumbnail built for the phone: 1 focal subject, a "
              "large face/object, hard light/dark separation, an "
              "empty dark zone for <= 3 words of text, no tiny "
              "props/signage; judge the 320x180 and 160x90 previews "
              "(channel-taste skill)")
    if ctr < base:
        rec.update(verdict="below_baseline", action="repackage",
                   guidance=[
                       f"CTR {ctr}% is under the {base}% baseline: "
                       "change the packaging pattern for the next "
                       "episode, not only the topic",
                       story, mobile,
                       "thumbnail text must add a fact the title "
                       "does not say (< 50% shared words)"])
    elif ctr < CTR_TARGET_PCT:
        rec.update(verdict="below_target", action="tighten",
                   guidance=[
                       f"CTR {ctr}% is between the {base}% baseline "
                       f"and the {CTR_TARGET_PCT}% target: keep the "
                       "pattern, sharpen the anchor and the twist",
                       story, mobile])
    else:
        rec.update(verdict="meets_target", action="keep",
                   guidance=[
                       f"CTR {ctr}% meets the {CTR_TARGET_PCT}% "
                       "target: reuse this title/thumbnail pattern "
                       "for the next episode",
                       story])
    return rec


def analytics_entry(video_id: str, out: Path, checkpoint_day: int,
                    token_file: Path = TOKEN_FILE, client_file: Path = CLIENT_FILE,
                    studio: dict | None = None, end_date: str | None = None,
                    http=None) -> dict:
    """Read-only checkpoint pull: full growth-plan metric set.

    Each Analytics query runs separately, so a refusal (e.g. an
    HTTP 403 if the yt-analytics.readonly scope or Analytics API
    access ever regresses; resolved 2026-12-10) is recorded
    per metric, not as one blanket failure, and metrics that do
    answer are kept. Thumbnail impressions, CTR, search
    impressions and Shorts viewed-vs-swiped have no Analytics API
    metric; they are recorded studio_only with the exact Studio
    field (STUDIO_FIELDS) and filled from `studio` (the cron's
    Studio read, --studio-json) when supplied. Studio values fill
    only missing/blocked/studio-only metrics; an API value is never
    overwritten (a differing Studio value is kept alongside).
    `http` is injectable for offline tests (requests-shaped)."""
    from datetime import date, timedelta
    import statistics

    if checkpoint_day not in (2, 7, 14, 30):
        raise ValueError(f"checkpoint_day must be 2, 7, 14 or 30, got {checkpoint_day}")
    if http is None:
        import requests as http
    end = date.fromisoformat(end_date) if end_date else date.fromisoformat(today())
    base = date.fromisoformat(GROWTH_BASELINE["date"])

    def window(days: int) -> tuple[str, str]:
        return ((end - timedelta(days=days - 1)).isoformat(), end.isoformat())

    token = json.loads(Path(token_file).read_text(encoding="utf-8"))
    scopes = (token.get("scope") or "").split()
    doc = {"schema": "timeledger.analytics-checkpoint.v2",
           "producer": "scripts/analytics_checkpoint.py",
           "provenance": "youtube_analytics_api+studio_read",
           "date": today(),
           "observed_at": stamp(), "video_id": video_id,
           "checkpoint_day": checkpoint_day, "window_end": end.isoformat(),
           "baseline": GROWTH_BASELINE, "token_scopes": scopes,
           "queries": {}, "metrics": {}}
    metrics: dict[str, dict] = doc["metrics"]

    def set_metric(name, value, source, status="ok", **extra):
        metrics[name] = {"value": value, "source": source, "status": status,
                         **extra}

    def block_metric(name, http_status, blocker):
        metrics[name] = {"value": None, "source": None, "status": "blocked",
                         "http_status": http_status, "blocker": blocker,
                         "studio_key": name if name in STUDIO_FIELDS else None,
                         "studio_field": STUDIO_FIELDS.get(name)}

    client = json.loads(Path(client_file).read_text(encoding="utf-8"))
    client = client.get("installed") or client.get("web") or client
    r = http.post("https://oauth2.googleapis.com/token", timeout=25, data={
        "client_id": client["client_id"], "client_secret": client["client_secret"],
        "refresh_token": token["refresh_token"], "grant_type": "refresh_token"})
    if r.status_code != 200:
        doc.update(status="blocked",
                   blocker=f"token refresh HTTP {r.status_code}")
        # Still record every metric's state + Studio fallback, and
        # still evaluate whatever Studio supplied.
        access = None
    else:
        access = r.json()["access_token"]

    def query(name, metric_names, start, finish, **params):
        """One Analytics reports.query; returns rows or None (blocked
        recorded per metric)."""
        if access is None:
            for mn in metric_names:
                block_metric(mn, None, doc["blocker"])
            doc["queries"][name] = {"status": "blocked", "blocker": doc["blocker"]}
            return None
        r = http.get("https://youtubeanalytics.googleapis.com/v2/reports",
                     timeout=25, headers={"Authorization": f"Bearer {access}"},
                     params={"ids": "channel==MINE", "startDate": start,
                             "endDate": finish, **params})
        if r.status_code != 200:
            blocker = ("Analytics API refused the pull"
                       + (f"; token scope lacks {ANALYTICS_SCOPE}"
                          if ANALYTICS_SCOPE not in scopes else "")
                       + f": {r.text[:300]}")
            for mn in metric_names:
                block_metric(mn, r.status_code, blocker)
            doc["queries"][name] = {"status": "blocked",
                                    "http_status": r.status_code,
                                    "blocker": blocker, "params": params,
                                    "startDate": start, "endDate": finish}
            return None
        doc["queries"][name] = {"status": "ok", "params": params,
                                "startDate": start, "endDate": finish,
                                "report": r.json()}
        return _rows(r.json())

    # Channel totals per window (views / watch time / subscribers).
    for days in (7, 14, 28):
        start, finish = window(days)
        rows = query(f"channel_totals_{days}d",
                     [f"views_{days}d", f"watch_minutes_{days}d",
                      f"subscribers_gained_{days}d", f"subscribers_lost_{days}d"],
                     start, finish,
                     metrics="views,estimatedMinutesWatched,averageViewDuration,"
                             "subscribersGained,subscribersLost")
        if rows is not None:
            row = rows[0] if rows else {}
            set_metric(f"views_{days}d", row.get("views", 0), "analytics_api")
            set_metric(f"watch_minutes_{days}d",
                       row.get("estimatedMinutesWatched", 0), "analytics_api")
            set_metric(f"average_view_duration_{days}d_s",
                       row.get("averageViewDuration"), "analytics_api")
            set_metric(f"subscribers_gained_{days}d",
                       row.get("subscribersGained", 0), "analytics_api")
            set_metric(f"subscribers_lost_{days}d",
                       row.get("subscribersLost", 0), "analytics_api")

    # Subscribers since baseline (day after the baseline read).
    rows = query("subscribers_since_baseline",
                 ["new_subscribers_since_baseline"],
                 (base + timedelta(days=1)).isoformat(), end.isoformat(),
                 metrics="subscribersGained,subscribersLost")
    if rows is not None:
        row = rows[0] if rows else {}
        set_metric("new_subscribers_since_baseline",
                   row.get("subscribersGained", 0) - row.get("subscribersLost", 0),
                   "analytics_api",
                   detail="subscribersGained - subscribersLost since 2026-12-11")

    # Traffic sources + search terms (7d for the weekly targets, 28d context).
    for days in (7, 28):
        start, finish = window(days)
        rows = query(f"traffic_sources_{days}d", [f"search_views_{days}d"],
                     start, finish, dimensions="insightTrafficSourceType",
                     metrics="views,estimatedMinutesWatched", sort="-views")
        if rows is not None:
            by_type = {row.get("insightTrafficSourceType"): row.get("views", 0)
                       for row in rows}
            set_metric(f"traffic_source_views_{days}d", by_type, "analytics_api")
            set_metric(f"search_views_{days}d", by_type.get("YT_SEARCH", 0),
                       "analytics_api")
        rows = query(f"search_terms_{days}d", [f"search_terms_{days}d"],
                     start, finish, dimensions="insightTrafficSourceDetail",
                     metrics="views",
                     filters="insightTrafficSourceType==YT_SEARCH",
                     sort="-views", maxResults=25)
        if rows is not None:
            terms = [{"term": row.get("insightTrafficSourceDetail"),
                      "views": row.get("views", 0)} for row in rows]
            set_metric(f"search_terms_{days}d", terms, "analytics_api")
            if days == 7:
                set_metric("search_terms_count", len(terms), "analytics_api")

    # Top videos (day-30 >150 views) + Shorts context. Viewed-vs-
    # swiped itself is Studio-only; engagedViews is recorded as
    # context and explicitly NOT substituted for it.
    start, finish = window(28)
    rows = query("top_videos_28d", ["top_video_views_28d"], start, finish,
                 dimensions="video",
                 metrics="views,estimatedMinutesWatched,subscribersGained",
                 sort="-views", maxResults=25)
    if rows is not None:
        set_metric("top_videos_28d",
                   [{"video_id": row.get("video"), "views": row.get("views", 0)}
                    for row in rows], "analytics_api")
        set_metric("top_video_views_28d",
                   max((row.get("views", 0) for row in rows), default=0),
                   "analytics_api")
    rows = query("shorts_28d", ["shorts_views_28d"], start, finish,
                 dimensions="video",
                 metrics="views,engagedViews,averageViewPercentage",
                 filters="creatorContentType==shorts",
                 sort="-views", maxResults=50)
    if rows is not None:
        set_metric("shorts_28d",
                   [{"video_id": row.get("video"), "views": row.get("views", 0),
                     "engaged_views": row.get("engagedViews")}
                    for row in rows], "analytics_api",
                   detail="context only; engagedViews/views is not viewed-vs-swiped")

    # The focus video, lifetime (the original v1 pull, kept).
    rows = query("focus_video", ["focus_video_views"], "2020-01-01",
                 end.isoformat(),
                 metrics="views,estimatedMinutesWatched,averageViewDuration,"
                         "subscribersGained",
                 filters=f"video=={video_id}")
    if rows is not None:
        row = rows[0] if rows else {}
        set_metric("focus_video_views", row.get("views", 0), "analytics_api")
        set_metric("focus_video_watch_minutes",
                   row.get("estimatedMinutesWatched", 0), "analytics_api")
        if checkpoint_day == 2:
            # 48h per-video row for previous_distribution:
            # plain keys the distribution seal cross-checks.
            set_metric("views", row.get("views", 0), "analytics_api")
            set_metric("subs", row.get("subscribersGained", 0),
                       "analytics_api")
        doc["report"] = doc["queries"]["focus_video"]["report"]

    # Subscriber total via Data API (works under youtube.force-ssl,
    # unlike the Analytics queries above).
    if access is None:
        block_metric("subscribers_total", None, doc["blocker"])
    else:
        r = http.get("https://www.googleapis.com/youtube/v3/channels",
                     timeout=25, headers={"Authorization": f"Bearer {access}"},
                     params={"part": "statistics", "mine": "true"})
        if r.status_code == 200:
            items = r.json().get("items", [])
            total = (items[0].get("statistics", {}).get("subscriberCount")
                     if items else None)
            set_metric("subscribers_total",
                       int(total) if total is not None else None, "data_api")
        else:
            block_metric("subscribers_total", r.status_code,
                         f"Data API channels.list refused: {r.text[:300]}")

    # Studio-only metrics: no Analytics API metric exists.
    for name in ("impressions", "ctr",
                 "impressions_7d", "impressions_14d", "impressions_28d",
                 "ctr_28d_pct", "search_impressions_7d",
                 "baseline_search_impressions_7d",
                 "shorts_median_viewed_vs_swiped_pct"):
        key = ("shorts_viewed_vs_swiped_pct"
               if name == "shorts_median_viewed_vs_swiped_pct" else name)
        metrics[name] = {"value": None, "source": None, "status": "studio_only",
                         "blocker": "no YouTube Analytics API metric for this; Studio only",
                         "studio_key": key, "studio_field": STUDIO_FIELDS[key]}

    # Merge the Studio read: fills missing/blocked/studio-only only.
    studio = studio or {}
    doc["studio_supplied_keys"] = sorted(studio)
    for key, value in studio.items():
        if key == "shorts_viewed_vs_swiped_pct":
            vals = [float(v) for v in value]
            if vals:
                set_metric("shorts_median_viewed_vs_swiped_pct",
                           statistics.median(vals), "studio",
                           detail=f"median of {len(vals)} Shorts viewed-vs-swiped %",
                           per_short_pct=vals)
            continue
        if key == "search_terms":
            if metrics.get("search_terms_count", {}).get("value") is None:
                set_metric("search_terms_count", len(value), "studio",
                           detail="distinct terms in Studio search-terms table")
                set_metric("search_terms_studio", list(value), "studio")
            continue
        if key == "watch_time_hours_28d":
            key, value = "watch_minutes_28d", round(float(value) * 60)
        existing = metrics.get(key)
        if existing and existing.get("value") is not None:
            existing["studio_value"] = value  # API wins; disagreement visible
        else:
            set_metric(key, value, "studio")
    # New subscribers fallback: total minus baseline total.
    if metrics.get("new_subscribers_since_baseline", {}).get("value") is None:
        total = metrics.get("subscribers_total", {}).get("value")
        if total is not None:
            set_metric("new_subscribers_since_baseline",
                       total - GROWTH_BASELINE["subscribers_total"],
                       metrics["subscribers_total"]["source"],
                       detail="subscribers_total - baseline total 60")

    flat = {name: m.get("value") for name, m in metrics.items()}
    doc["evaluation"] = evaluate_checkpoint(checkpoint_day, flat)
    recommendation = packaging_recommendation(checkpoint_day, flat)
    if recommendation is not None:
        doc["packaging_recommendation"] = recommendation
    if "status" not in doc:
        blocked = [n for n, m in metrics.items() if m["status"] == "blocked"]
        doc["status"] = "partial" if blocked else "ok"
        if blocked:
            doc["blocked_metrics"] = blocked
            doc["fallback"] = ("read the blocked/studio_only metrics in YouTube "
                               "Studio (exact fields per metric) and re-run with "
                               "--studio-json")
    doc["producer_record"] = producer(
        "scripts/analytics_checkpoint.py",
        {"video_id": video_id, "checkpoint_day": checkpoint_day},
        payload={k: v for k, v in doc.items()
                 if k != "producer_record"})
    write_json(Path(out) / f"analytics-day{checkpoint_day}-{today()}.json", doc)
    return doc
