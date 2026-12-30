#!/usr/bin/env python3
"""Upload an episode to the owner's YouTube channel as a PRIVATE draft
and, separately, change a video's visibility under Gate-5 approval
(owner decisions, 2026-11-19 and 2026-11-25; v2.11 item 43).

The two acts are separate commands with separate gates, because they
can do different things:

- `upload` is the VIEWING upload (owner delivery rule, 2026-11-25):
  the full video goes to YouTube private FIRST, for the owner's
  viewing, before any approval exists — approval comes from
  watching. It therefore takes no approval input at all: there is no
  --approved and no --publish-at on this command. --state IS
  required (WS4): identity, not approval — the streamed
  snapshot must hash to the checked file the sealed
  full_render record binds.
  privacyStatus is forced "private" IN the insert call: there is no
  CLI option, environment variable or metadata field that can change
  it, build_video_body() emits nothing else (and carries no
  publishAt — a scheduled flip is a visibility change, not an
  upload parameter), and resumable_upload() re-checks the body
  before the first request. The command emits an upload record
  stating on its face that viewing is not approval.
- `set-visibility` is the ONLY visibility change the tool can make
  (publish now, or schedule via publishAt), and Gate-5 approval
  gates only this act. The approval is not a flag: --state must
  name the episode's state record, whose final_package stage must
  verify (the seal re-derives the record's hash), whose sealed
  full_render entry must resolve (through the render-record
  document it binds) to the video file's hash, and whose
  final-package record must state QC explicitly — the approval
  binds the sealed final_package record's hash and the exact file.
  A requested publishAt must also satisfy its lane's slot rule
  (long episodes Tue/Thu/Sat 16:00 America/New_York, one per such
  date; Shorts two per day in the C16 cadence slots
  (docs/RULES.md C16) — separate lanes, checked against the
  channel's scheduled videos in the same lane). Every verification
  completes before the single videos.update call.

- Both commands first verify the token is bound to Blueprint Error
  (channels.list) — a boundary check (audit 2026-11-22, finding 1),
  not an approval.
- No YouTube request is made without OAuth credentials that the owner created
  in his own Google Cloud project and approved in a one-time consent flow.
  Attached captions are verified by read-back (track list + cue-text
  comparison), because captions.insert can report success with no
  track serving.
- Secrets (GitHub token, OAuth client JSON, OAuth token JSON) live only in
  the protected location outside every repo (default ~/workspace/user/files/,
  mode 0600). They are read into memory, never printed and never logged.

Standard library only. The resumable-upload protocol is implemented directly
against http.client so 308 (Resume Incomplete) responses are handled without
redirect-handler surprises.
"""
import argparse
import base64
import hashlib
import http.client
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from episode_slug import episode_number_of_slug as _shared_episode_number_of_slug  # noqa: E402
from short_probe import probe_short as _probe_short_file  # noqa: E402

PRIVACY_STATUS = "private"  # the only status this tool will ever send
API_BASE = "https://www.googleapis.com/youtube/v3"
# The one channel this tool may ever upload to: Blueprint Error
# (@BlueprintError; verified from the published E1 video
# lr4J8vqgxd4, owner 2026-12-25). A token bound to any other
# channel — the account-picker trap of lesson L352 — is refused
# before any upload (audit 2026-11-22, finding 1).
EXPECTED_CHANNEL_ID = "UCnws7pyKBB_3JG5Dzx0PxBA"
# Owner scheduling rule — TWO LANES (docs/RULES.md C16 is the
# one home of the cadence; the constants below are its code
# form): long episodes one per Tue/Thu/Sat date; Shorts two
# per date in distinct slots. The lanes never consume
# each other's slots. A publishAt at any other local time, a
# long on a non-Tue/Thu/Sat date, or a slot the SAME lane
# already holds that date, is refused.
SLOT_TZ = ZoneInfo("America/New_York")
LONG_PUBLISH_LOCAL = (16, 0)    # 16:00 America/New_York
SHORTS_PUBLISH_LOCALS = ((16, 20), (20, 20))  # America/New_York
SHORTS_PUBLISH_LOCAL = SHORTS_PUBLISH_LOCALS[0]
# Python weekday(): Mon=0 .. Sun=6.
LONG_PUBLISH_WEEKDAYS = frozenset({1, 3, 5})  # Tue, Thu, Sat
PUBLISH_LANES = {
    "long": (LONG_PUBLISH_LOCAL,),
    "short": SHORTS_PUBLISH_LOCALS,
}
# Repair-count visibility (audit 2026-11-22, item J): the voice
# entry's repair_requests is printed in every upload report; at
# or above this count the final package must carry a recorded
# repair_note. Visibility only — the owner's counting ruling
# forbids a hard cap, and none is imposed here.
REPAIR_NOTE_THRESHOLD = 10
# Per-asset rights status (audit 2026-11-22, item I): the fixed
# vocabulary a final-package record may declare per asset.
# case_review_required blocks the upload; an unlisted status
# fails closed as unreviewed.
RIGHTS_OK = {"PD", "CC0", "CC BY", "CC BY-SA", "generated in-house"}
RIGHTS_BLOCKED = {"case_review_required"}
YOUTUBE_UPLOAD_SCOPE = "https://www.googleapis.com/auth/youtube.upload"
YOUTUBE_CAPTIONS_SCOPE = "https://www.googleapis.com/auth/youtube.force-ssl"
SCOPES = [YOUTUBE_UPLOAD_SCOPE, YOUTUBE_CAPTIONS_SCOPE]
TOKEN_URL = "https://oauth2.googleapis.com/token"
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
UPLOAD_BASE = "https://www.googleapis.com/upload/youtube/v3"
DEFAULT_REDIRECT_URI = "http://127.0.0.1:8765/"
DEFAULT_REPO = "mojeroshd/kit-builder"
DEFAULT_CATEGORY_ID = "27"  # Education
CHUNK_SIZE = 8 * 1024 * 1024  # multiple of 256 KiB, as the protocol requires
PROTECTED_DIR = Path.home() / "workspace" / "user" / "files"
DEFAULT_GITHUB_TOKEN_FILE = PROTECTED_DIR / "Token-Github.txt"
DEFAULT_CLIENT_FILE = PROTECTED_DIR / "YouTube-OAuth-Client.json"
DEFAULT_TOKEN_FILE = PROTECTED_DIR / "YouTube-OAuth-Token.json"


class UploadError(ValueError):
    pass


# --------------------------------------------------------------------------
# Publication-package parsing
# --------------------------------------------------------------------------

_TITLE_LINE = re.compile(r"^(\d+)\.\s+(?:\*\*)?(★\s*Recommended\s*—\s*)?\"(.+?)\"(?:\*\*)?\s*$")


def parse_publication_package(text, title_number=None):
    """Extract upload metadata from a Gate 5 publication-package markdown.

    Returns {'title', 'description', 'tags', 'titles'} where 'titles' is the
    full ordered list of (number, title, recommended) for the report.
    """
    lines = text.splitlines()
    titles = []
    in_titles = False
    for line in lines:
        if line.startswith("## 1."):
            in_titles = True
            continue
        if in_titles and line.startswith("## 2."):
            break
        if in_titles:
            match = _TITLE_LINE.match(line.strip())
            if match:
                titles.append((int(match.group(1)), match.group(3), bool(match.group(2))))
    if not titles:
        raise UploadError("no title options found in the publication package")
    if title_number is None:
        chosen = next((t for t in titles if t[2]), titles[0])
    else:
        chosen = next((t for t in titles if t[0] == title_number), None)
        if chosen is None:
            raise UploadError(f"title number {title_number} not in the package")
    title = chosen[1]

    try:
        start = next(i for i, line in enumerate(lines) if line.startswith("## 3."))
    except StopIteration:
        raise UploadError("no description section (## 3.) in the publication package") from None
    desc_lines = []
    for line in lines[start + 1:]:
        if line.startswith("**Suggested tags:**"):
            break
        if line.startswith("---"):
            break
        desc_lines.append(line)
    description = "\n".join(desc_lines).strip()
    description = description.replace("**Chapters**", "Chapters")
    if not description:
        raise UploadError("description section is empty")

    tags = []
    for line in lines:
        if line.startswith("**Suggested tags:**"):
            raw = line[len("**Suggested tags:**"):]
            tags = [t.strip() for t in raw.split("·") if t.strip()]
            break
    if not tags:
        raise UploadError("no suggested tags found in the publication package")

    if len(title) > 100 or any(c in title for c in "<>"):
        raise UploadError("title violates YouTube limits (max 100 chars, no < or >)")
    advisories = title_advisories(title)
    for line in advisories:
        print("advisory: " + line, file=sys.stderr)
    if len(description.encode("utf-8")) > 5000:
        raise UploadError("description exceeds YouTube's 5000-byte limit")
    tag_cost = sum(len(t) + (2 if " " in t else 0) for t in tags) + len(tags) - 1
    if tag_cost > 500:
        raise UploadError("tags exceed YouTube's 500-character limit")
    return {"title": title, "description": description, "tags": tags,
            "titles": titles, "title_advisories": advisories}


def title_advisories(title):
    """Story-first title rule (RULES K24; docs/STAGE_RULES.md
    P4): over 55 chars or a banned textbook frame ("Explained",
    "What Was"). Advisory at upload (RULES C03: only the six
    gates' core evidence blocks a consumer); the packaging
    stage's thumbnail proof refuses the same title. One home
    of the rule: thumbnail_contract.story_title_problems."""
    try:
        import thumbnail_contract as _tc
    except ImportError:  # loaded by file path, dir not on sys.path
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import thumbnail_contract as _tc
    return [p + " — advisory at upload, not blocking (RULES C03)"
            for p in _tc.story_title_problems(title)]


_PUBLISH_AT_SHAPE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def validate_publish_at(value):
    """Validate an ISO 8601 UTC publishAt ('YYYY-MM-DDTHH:MM:SSZ').

    Returns the value unchanged. Anything else is refused before any request:
    YouTube only honors publishAt on a private upload, and a malformed value
    would silently unschedule (or mis-schedule) the episode."""
    if not _PUBLISH_AT_SHAPE.match(value or ""):
        raise UploadError(f"publishAt must be ISO 8601 UTC (YYYY-MM-DDTHH:MM:SSZ), got {value!r}")
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise UploadError(f"publishAt is not a real date/time: {value!r}") from None
    return value


# --------------------------------------------------------------------------
# Boundary verification (audit 2026-11-22, finding 1 + items I/J;
# v2.11 item 43)
#
# --approved used to be the ONLY check before an upload; the audit
# boundary then verified, in order: the token's channel binding, the
# lane slot rule, and the episode state record. Since item 43 those
# verifications gate the VISIBILITY CHANGE (cmd_set_visibility),
# not the viewing upload: the state record (final_package stage
# rule-clean, the video file hash-equal to the sealed full_render
# entry, an explicit QC statement in the final-package record,
# per-asset rights status, repair-count visibility) is the Gate-5
# approval record, and it is verified — with the channel binding
# and the slot rule — before the single videos.update call.
# Every failure is an UploadError raised before any mutating call.
# --------------------------------------------------------------------------

def _api_get(token, path, http):
    status, _, data = http("GET", API_BASE + path,
                           {"Authorization": f"Bearer {token}"})
    if status != 200:
        raise UploadError(f"YouTube API GET {path.split('?')[0]} failed: "
                          f"HTTP {status}")
    return json.loads(data)


def verify_channel(token, http=None):
    """The token must be bound to Blueprint Error, exactly."""
    data = _api_get(token, "/channels?part=id&mine=true",
                    http or http_request)
    ids = [item.get("id") for item in data.get("items", [])]
    if ids != [EXPECTED_CHANNEL_ID]:
        raise UploadError(
            f"refusing: the OAuth token is bound to channel(s) {ids}, not "
            f"Blueprint Error ({EXPECTED_CHANNEL_ID}). The account-picker "
            "rule (lesson L352): pick the Blueprint Error identity on the "
            "delegation screen; verify with channels.list before any upload.")
    return EXPECTED_CHANNEL_ID


def _channel_uploads(token, http=None):
    """Every upload in the channel's uploads playlist,
    as [{"video_id", "title"}] — the read-back route the
    catalogue verification rides on (root-fix batch 2,
    item 4). The TITLE rides along since verification
    round 2 (2026-12-05): the catalogue comparison now
    also judges each published entry's topic label
    against the channel's actual title for that video,
    so an id-only read-back could certify a fabricated
    label."""
    http = http or http_request
    data = _api_get(token, "/channels?part=contentDetails&mine=true", http)
    items = data.get("items", [])
    if not items:
        raise UploadError("channels.list returned no channel for the token")
    uploads = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    out = []
    page = ""
    while True:
        data = _api_get(
            token,
            "/playlistItems?part=snippet,contentDetails"
            "&maxResults=50"
            f"&playlistId={uploads}" + (f"&pageToken={page}" if page else ""),
            http)
        for item in data.get("items", []):
            vid = (item.get("contentDetails") or {}).get(
                "videoId") or ((item.get("snippet") or {})
                               .get("resourceId") or {}).get(
                                   "videoId")
            if not vid:
                continue
            out.append({"video_id": vid,
                        "title": (item.get("snippet")
                                  or {}).get("title")})
        page = data.get("nextPageToken") or ""
        if not page:
            break
    return out


def _channel_upload_ids(token, http=None):
    """Every video id in the channel's uploads playlist
    (the id projection of _channel_uploads)."""
    return [u["video_id"] for u in _channel_uploads(
        token, http)]


def _scheduled_publish_ats(token, http=None):
    """Every publishAt instant currently held on the channel."""
    http = http or http_request
    video_ids = _channel_upload_ids(token, http)
    found = []
    for i in range(0, len(video_ids), 50):
        chunk = ",".join(video_ids[i:i + 50])
        data = _api_get(token, f"/videos?part=status&id={chunk}", http)
        for item in data.get("items", []):
            publish_at = item.get("status", {}).get("publishAt")
            if publish_at:
                found.append(publish_at)
    return found


def _lane_of_scheduled(local):
    """Lane of an already-scheduled video, from its exact
    America/New_York publish time (PUBLISH_LANES below) —
    each lane has fixed local
    times, so the instant itself identifies the lane (no title
    or duration guesswork). Any other local time is NO known
    lane (None): unknown never passes, so such a video blocks
    both lanes on its date until a human looks at it."""
    for lane, slots in PUBLISH_LANES.items():
        if (local.hour, local.minute, local.second) in {
                (hour, minute, 0) for hour, minute in slots}:
            return lane
    return None


def validate_publish_slot(publish_at, existing_publish_ats,
                          lane="long"):
    """One lane's slot rule. The caller names its lane
    explicitly (cmd_set_visibility: "long"; cmd_shorts:
    "short"); already-scheduled videos are classified by
    _lane_of_scheduled and only the SAME lane (or an
    unknown-time video) on the same New York date blocks.

    - long: the long slot on a Tue/Thu/Sat.
    - short: a Shorts slot, any date (two per day, distinct
      slots coexist). Slot times: docs/RULES.md C16.

    Cadence is advisory (owner 2026-12-20): off-cadence
    and occupied slots print an advisory and return
    False; only a free on-cadence slot returns True, so
    no caller can report an advisory slot as verified
    (CodeRabbit 6430690138).
    """
    if lane not in PUBLISH_LANES:
        raise UploadError(
            f"refusing: unknown publish lane {lane!r} — "
            f"expected one of {sorted(PUBLISH_LANES)}")
    validate_publish_at(publish_at)
    target = datetime.strptime(
        publish_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    local = target.astimezone(SLOT_TZ)
    slots = PUBLISH_LANES[lane]
    slot = " or ".join(f"{h:02d}:{m:02d}" for h, m in slots)
    verified = True
    if (local.hour, local.minute, local.second) not in {
            (h, m, 0) for h, m in slots}:
        verified = False
        print(f"advisory: publishAt {publish_at} is "
              f"{local:%H:%M} America/New_York, not {slot} "
              f"— cadence is advisory, not blocking "
              f"(owner ruling 2026-12-20)")
    slot = f"{local.hour:02d}:{local.minute:02d}"
    if lane == "long" \
            and local.weekday() not in LONG_PUBLISH_WEEKDAYS:
        verified = False
        print(f"advisory: {local.date()} is a {local:%A}, "
              "not Tue/Thu/Sat — cadence is advisory, "
              "not blocking (owner ruling 2026-12-20)")
    for other in existing_publish_ats:
        try:
            other_dt = datetime.strptime(
                other, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        except (TypeError, ValueError):
            continue
        other_local = other_dt.astimezone(SLOT_TZ)
        if other_local.date() != local.date():
            continue
        other_lane = _lane_of_scheduled(other_local)
        if other_lane is not None and other_lane != lane:
            continue  # the other lane never consumes this slot
        if other_lane == lane and (other_local.hour,
                                   other_local.minute) != \
                (local.hour, local.minute):
            continue  # distinct slots in one lane coexist
        verified = False
        print(f"advisory: the {local.date()} {lane} slot "
              f"({slot} America/New_York) is already held "
              f"by {other} — cadence is advisory, not "
              "blocking (owner ruling 2026-12-20)")
    return verified


def _sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _collect_hash_spellings(doc, spellings):
    """Every PRESENT value among the (container, key)
    spellings a record generation uses for one hash.
    v2.11 Batch 17 (B17-3): the first-non-empty rule
    used to let two conflicting spellings coexist —
    the reader took the first and never saw the
    contradiction. Callers refuse when the collected
    set holds more than one distinct value."""
    values = set()
    for container, key in spellings:
        section = doc.get(container) \
            if isinstance(doc, dict) else None
        if isinstance(section, dict) \
                and isinstance(section.get(key), str) \
                and section[key].strip():
            values.add(section[key])
    return values


DELIVERABLE_SPELLINGS = (("deliverable", "sha256"),
                         ("uploaded_artifact", "sha256"),
                         ("video", "file_sha256"))


def sealed_deliverable_sha256(state_path, record):
    """THE deliverable-hash resolver (v2.11 Batch 17,
    B17-3, U-1; INV-2 — the one indirection every
    consumer uses): the sealed full_render entry binds
    its artifact DOCUMENT (the full-render record),
    never the MP4 — the MP4's hash lives INSIDE that
    document. (The pre-fix compare hashed the MP4
    against the entry and so refused every honestly
    sealed E7/E8/E10-era episode.) Resolves the
    document, collects its deliverable-hash spellings
    (conflicts refuse), and returns the one digest.
    A document carrying no spelling falls back to the
    entry itself only when the entry already equals
    the document's own hash chain — i.e. never: with
    no spelling the resolver refuses (INV-1)."""
    state_path = Path(state_path)
    base = state_path.parent
    entry = record.get("stages", {}).get(
        "full_render", {})
    artifact_rel = entry.get("artifact", "")
    doc_path = base / artifact_rel
    if not artifact_rel or not doc_path.is_file():
        raise UploadError(
            "refusing: the sealed full_render entry "
            f"names no readable render record "
            f"({doc_path}) — the deliverable hash "
            f"cannot be resolved")
    if _sha256_file(doc_path) != entry.get("sha256"):
        raise UploadError(
            "refusing: the full-render record's bytes "
            "do not hash to the sealed full_render "
            "entry — the seal does not cover this "
            "document")
    try:
        doc = json.loads(doc_path.read_text(
            encoding="utf-8"))
    except ValueError as exc:
        raise UploadError(
            f"refusing: the full-render record is not "
            f"JSON: {exc}") from exc
    values = _collect_hash_spellings(
        doc, DELIVERABLE_SPELLINGS)
    if len(values) > 1:
        raise UploadError(
            "refusing: the full-render record carries "
            f"conflicting deliverable hashes "
            f"({sorted(values)}) — ambiguous bindings "
            f"refuse, never resolve to the first")
    if not values:
        raise UploadError(
            "refusing: the full-render record carries "
            "no deliverable file hash (deliverable."
            "sha256, uploaded_artifact.sha256 or "
            "video.file_sha256) — the deliverable "
            "cannot be bound")
    return values.pop()


# Batch 3 item 9 + era deletion family 6: the publish
# path enforces the production line for every packet —
# set-visibility refuses unless episode_state check
# passes EVERY stage under current rules. Hash-only
# identity remains the report form after stage checks;
# the lean recompute decides every publication.


def _load_state_record(state_path):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import episode_state as state_mod
    try:
        return state_mod, state_mod.load(Path(state_path))
    except ValueError as exc:
        raise UploadError(
            f"refusing: the episode state record does "
            f"not verify its seal hash: {exc}") from exc


def _hash_only_report(state_path, video_path, record):
    """Identity report: the record's seal hash
    verifies (episode_state.load), the video bytes hash
    to the deliverable the full_render entry binds, and
    nothing else is judged here — the six-category
    recompute decides (cmd_set_visibility requires it).
    No verify_stage rule-clean judgement, no package
    QC/rights contract: those were the old dozens."""
    stages = record.get("stages", {})
    digest = _sha256_file(video_path)
    sealed_digest = sealed_deliverable_sha256(
        state_path, record)
    if digest != sealed_digest:
        raise UploadError(
            "refusing: the video file's SHA-256 does not "
            "match the deliverable hash the full_render "
            "entry resolves to — the upload must be the "
            "exact checked render")
    return {"video_sha256": digest,
            "checked_sha256": sealed_digest,
            "episode": record.get("episode"),
            "final_package_date":
                stages.get("final_package", {}).get("date"),
            "approval_route": "production_line_all_stages",
            "ruling_sha256": None,
            "final_package_sha256":
                stages.get("final_package", {}).get("sha256"),
            "repair_requests":
                stages.get("voice", {}).get("checks", {})
                .get("repair_requests"),
            "qc_status": "advisory; the "
                         "independent cold pass and owner "
                         "approval decide final viewing"}


def checked_deliverable_sha256(state_path):
    """The recorded hash of the checked file (architecture
    migration step 5 — the upload-hash binding): the
    deliverable hash the episode's sealed full_render entry
    resolves to, read through the one resolver
    (sealed_deliverable_sha256). This is IDENTITY, not
    approval: the full_render stage verifies and the hash
    is read out of its sealed record document; no
    final_package, QC or ruling judgement happens here.
    Refuses when the state record does not verify, when
    the full_render entry names no readable record, or
    when that record carries no deliverable hash — a
    missing recorded hash is a refusal, never a pass
    (INV-1)."""
    state_path = Path(state_path)
    state_mod, record = _load_state_record(state_path)
    # Hash-only identity for every packet (era
    # deletion family 5): seal hash verified by load,
    # deliverable resolved by hash; the old stage
    # rules do not gate the upload.
    return sealed_deliverable_sha256(state_path, record)


def verify_state_record(state_path, video_path, ruling_path=None,
                        publish=True):
    """Bind the upload to the episode's state record.

    Batch 3 item 9 + era deletion family 6: the
    PUBLISH path (publish=True, cmd_set_visibility)
    enforces the production line for every packet —
    every stage must
    pass episode_state check under current rules, so
    an unticked/unevidenced stage refuses publication.
    publish=False is the pre-final caption-binding
    read: identity + the stages sealed so far through
    full_render, because the private viewing upload
    (with captions) precedes owner approval and the
    final_package seal whose line ticks bind that
    upload's own record.

    Era deletion families 5+6: after the stage checks
    the report is hash-only identity — seal hash +
    deliverable hash — and the lean six-category
    recompute decides in cmd_set_visibility. The
    legacy sealed and Gate-5 ruling approval routes
    are deleted; a ruling record approves nothing.

    Returns a report dict including the approval route,
    the repair count and the QC status for the upload
    report.
    """
    state_path = Path(state_path)
    if ruling_path is not None:
        raise UploadError(
            "refusing: a Gate-5 ruling record cannot "
            "approve a publication — the ruling route "
            "is deleted (era deletion family 5); the "
            "lean six-category recompute decides")
    state_mod, record = _load_state_record(state_path)
    stages = record.get("stages", {})
    # Six-gate rule (2026-12-19): only the seal stage
    # carrying the release decision (final_package;
    # full_render pre-seal) and film identity refuse.
    # Other stage verdicts are advisory-logged.
    required = ["final_package"] if publish \
        else ["full_render"]
    for stage in required:
        if stage not in stages:
            raise UploadError(
                "refusing: the episode state record "
                "carries no " + stage + " stage — the "
                "six-gate seal/identity cannot be "
                "verified")
        try:
            state_mod.verify_stage(state_path, stage)
        except ValueError as exc:
            raise UploadError(
                "refusing: stage " + stage + " does "
                "not pass episode_state check: "
                f"{exc}") from exc
    # CodeRabbit #23 (round 3): earlier-stage core
    # failures (text-lock quote/claim) refuse too —
    # stage_rule_report already splits core errors
    # from advisory, so a verify failure is core.
    for stage in state_mod.STAGES:
        if stage in required or stage not in stages:
            continue
        try:
            state_mod.verify_stage(state_path, stage)
        except Exception as exc:
            raise UploadError(
                "refusing: earlier stage " + stage
                + " does not pass episode_state check: "
                f"{exc}") from exc
    report = _hash_only_report(state_path, video_path,
                               record)
    report["approval_route"] = \
        "production_line_all_stages" if publish \
        else "production_line_through_full_render"
    return report

def build_video_body(metadata, category_id=DEFAULT_CATEGORY_ID):
    """The exact JSON body for videos.insert. Privacy is not a parameter,
    and neither is scheduling: the body's status carries no publishAt —
    a scheduled flip to public is a visibility change and lives only in
    the set-visibility call (v2.11 item 43)."""
    status = {"privacyStatus": PRIVACY_STATUS, "selfDeclaredMadeForKids": False}
    body = {
        "snippet": {
            "title": metadata["title"],
            "description": metadata["description"],
            "tags": metadata["tags"],
            "categoryId": str(category_id),
            # Owner's standing upload-metadata rule (2026-11-19): the video
            # language and the title/description language are English. E3 set
            # these by hand in the insert snippet; they are defaults here now.
            # (Location cannot be set via the API at all — proven on E3,
            # silently dropped on read-back; the agent sets it in Studio.)
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en",
        },
        "status": status,
    }
    assert_private(body)
    return body


def assert_private(body):
    status = body.get("status", {})
    if status.get("privacyStatus") != PRIVACY_STATUS:
        raise UploadError(f"refusing to upload: privacyStatus is {status.get('privacyStatus')!r}, only 'private' is allowed")
    if "publishAt" in status:
        raise UploadError(
            "refusing to upload: the insert body carries publishAt — a "
            "scheduled visibility change smuggled into the upload call; "
            "visibility changes live only in the set-visibility call "
            "(v2.11 item 43)")


# --------------------------------------------------------------------------
# GitHub release download (token stays in memory; never printed)
# --------------------------------------------------------------------------

def read_secret_file(path):
    path = Path(path)
    if not path.is_file():
        raise UploadError(f"secret file not found: {path}")
    return path.read_text(encoding="utf-8").strip()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _github_get(url, token, accept="application/vnd.github+json"):
    request = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": accept,
        "User-Agent": "kit-youtube-upload",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(request) as response:
            return response.status, dict(response.headers), response.read()
    except urllib.error.HTTPError as exc:
        body = exc.read()
        if exc.code in (301, 302, 303, 307, 308):
            return exc.code, dict(exc.headers), body
        raise UploadError(f"GitHub request failed: HTTP {exc.code} for {url.split('?')[0]}") from exc


def github_release(token, repo, tag):
    url = f"https://api.github.com/repos/{repo}/releases/tags/{urllib.parse.quote(tag, safe='')}"
    status, _, body = _github_get(url, token)
    if status != 200:
        raise UploadError(f"GitHub release lookup failed: HTTP {status} for tag {tag}")
    return json.loads(body)


def download_asset(token, asset, dest):
    """Download one release asset via the API endpoint, following the signed
    redirect manually so the token is never sent to the storage host."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    status, headers, _ = _github_get(asset["url"], token, accept="application/octet-stream")
    if status in (301, 302, 303, 307, 308):
        location = headers.get("Location") or headers.get("location")
        if not location:
            raise UploadError("GitHub asset redirect without a Location header")
        request = urllib.request.Request(location, headers={"User-Agent": "kit-youtube-upload"})
        response = urllib.request.urlopen(request)
    elif status == 200:  # pragma: no cover - API normally redirects
        raise UploadError("unexpected direct 200 from the asset endpoint; refusing to stream blindly")
    else:
        raise UploadError(f"GitHub asset download failed: HTTP {status}")
    digest = hashlib.sha256()
    size = 0
    with response, dest.open("wb") as handle:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            handle.write(chunk)
            digest.update(chunk)
            size += len(chunk)
    return {"path": str(dest), "bytes": size, "sha256": digest.hexdigest()}


def verify_against_sums(downloads, sums_path):
    """Check downloaded files against a SHA256SUMS asset. Returns notes."""
    expected = {}
    for line in Path(sums_path).read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  \*?(.+)", line.strip())
        if match:
            expected[match.group(2)] = match.group(1)
    notes = []
    for item in downloads:
        name = Path(item["path"]).name
        if name in expected:
            if expected[name] != item["sha256"]:
                raise UploadError(f"SHA-256 mismatch for {name} against SHA256SUMS")
            notes.append(f"{name}: SHA-256 matches SHA256SUMS")
    return notes


# --------------------------------------------------------------------------
# OAuth (owner's own Google Cloud project; one-time consent)
# --------------------------------------------------------------------------

def load_client(path):
    data = json.loads(read_secret_file(path))
    client = data.get("installed") or data.get("web")
    if not client or "client_id" not in client or "client_secret" not in client:
        raise UploadError("OAuth client JSON must contain client_id and client_secret (Desktop app type)")
    return client


def build_auth_url(client, redirect_uri=DEFAULT_REDIRECT_URI):
    params = {
        "client_id": client["client_id"],
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "consent select_account",
    }
    return AUTH_URL + "?" + urllib.parse.urlencode(params)


def extract_code(value):
    value = value.strip()
    if value.startswith("http"):
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(value).query)
        codes = query.get("code")
        if not codes:
            raise UploadError("no code parameter in the pasted URL")
        return codes[0]
    return value


def _token_post(params):
    request = urllib.request.Request(
        TOKEN_URL,
        data=urllib.parse.urlencode(params).encode(),
        headers={"Content-Type": "application/x-www-form-urlencoded", "User-Agent": "kit-youtube-upload"},
    )
    try:
        with urllib.request.urlopen(request) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as exc:
        raise UploadError(f"Google token endpoint failed: HTTP {exc.code}") from exc


def save_token(path, token_data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(token_data, handle, indent=2)
    os.chmod(path, 0o600)
    return path


def exchange_code(client, code, token_out, redirect_uri=DEFAULT_REDIRECT_URI):
    token_data = _token_post({
        "code": code,
        "client_id": client["client_id"],
        "client_secret": client["client_secret"],
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    })
    if "refresh_token" not in token_data:
        raise UploadError("Google returned no refresh_token; re-run consent with prompt=consent select_account")
    return save_token(token_out, token_data)


def access_token(client, token_path):
    token_data = json.loads(read_secret_file(token_path))
    if "refresh_token" not in token_data:
        raise UploadError("saved OAuth token has no refresh_token; repeat the one-time consent")
    fresh = _token_post({
        "refresh_token": token_data["refresh_token"],
        "client_id": client["client_id"],
        "client_secret": client["client_secret"],
        "grant_type": "refresh_token",
    })
    return fresh["access_token"]


# --------------------------------------------------------------------------
# YouTube upload (resumable), captions and thumbnail
# --------------------------------------------------------------------------

def _proxy_for(parts):
    """Resolve the environment proxy for an https target URL.

    Returns (proxy_host, proxy_port, proxy_authorization) or None for a direct
    connection. Reads the standard *_proxy variables through urllib — the same
    source urllib.request honors automatically, which is why the GitHub and
    token paths worked in proxied sandboxes while raw http.client did not.
    urllib.request.proxy_bypass() applies no_proxy. The returned authorization
    is a ready Basic header value built from the proxy URL's userinfo; it is
    sent only on the CONNECT to the proxy and is never printed or logged.
    """
    if urllib.request.proxy_bypass(parts.hostname):
        return None
    proxies = urllib.request.getproxies()
    proxy_url = proxies.get("https") or proxies.get("all") or proxies.get("http")
    if not proxy_url:
        return None
    if "://" not in proxy_url:
        proxy_url = "http://" + proxy_url
    parsed = urllib.parse.urlsplit(proxy_url)
    if parsed.scheme != "http":
        raise UploadError(
            f"unsupported proxy scheme {parsed.scheme!r}: only http CONNECT proxies are supported")
    if not parsed.hostname:
        raise UploadError("proxy URL from the environment has no host")
    authorization = None
    if parsed.username:
        credentials = urllib.parse.unquote(parsed.username)
        if parsed.password:
            credentials += ":" + urllib.parse.unquote(parsed.password)
        authorization = "Basic " + base64.b64encode(credentials.encode()).decode()
    return parsed.hostname, parsed.port or 80, authorization


def http_request(method, url, headers=None, body=None):
    """One raw HTTP(S) request via http.client. Returns (status, headers, body).
    Injectable in tests. Never follows redirects. Honors the standard proxy
    environment (see _proxy_for) via CONNECT tunneling, so the resumable
    initiation, chunk PUTs, captions.insert and thumbnails.set all work in
    sandboxes whose egress goes through a proxy."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https":
        raise UploadError("only https URLs are allowed")
    proxy = _proxy_for(parts)
    if proxy is None:
        connection = http.client.HTTPSConnection(parts.hostname, parts.port or 443, timeout=120)
    else:
        proxy_host, proxy_port, authorization = proxy
        connection = http.client.HTTPSConnection(proxy_host, proxy_port, timeout=120)
        tunnel_headers = {}
        if authorization:
            tunnel_headers["Proxy-Authorization"] = authorization
        connection.set_tunnel(parts.hostname, parts.port or 443, headers=tunnel_headers)
    target = parts.path + ("?" + parts.query if parts.query else "")
    connection.request(method, target, body=body, headers=headers or {})
    response = connection.getresponse()
    data = response.read()
    result = (response.status, {k.lower(): v for k, v in response.getheaders()}, data)
    connection.close()
    return result


def parse_range_offset(range_header):
    """'bytes=0-12345' -> 12346 (next byte to send). Missing header -> 0."""
    if not range_header:
        return 0
    match = re.fullmatch(r"bytes=0-(\d+)", range_header.strip())
    if not match:
        raise UploadError(f"unexpected Range header from YouTube: {range_header!r}")
    return int(match.group(1)) + 1


MAX_CHUNK_TRANSPORT_FAILURES = 3
# Bound at module level: inside resumable_upload the name `http` is the
# injectable request function, not the stdlib package.
_TRANSPORT_ERRORS = (OSError, http.client.HTTPException)


_GATE_TOKEN = object()


def _mint_gate_proof(kind, binding):
    """Mint a proof — called only from the cmd paths
    after their verifications (seventh verdict I).
    Residual, recorded honestly: same-process code is
    trusted; a driver importing this module can reach
    private names. Keeping the token out of the
    episode-building process is flip-era architecture,
    not an in-process fix."""
    return _GateProof(kind, binding, _token=_GATE_TOKEN)


class _GateProof:
    """WS4 (2026-12-10): the capability the gated compositions
    issue after their verifications pass. E16/E17 were
    uploaded by runtime drivers importing resumable_upload
    directly, bypassing the identity/caption checks — the
    public upload and visibility calls now refuse without a
    proof bound to the exact file hash / video id, so the
    gated route is the only route this module offers. (A
    driver reaching for the private stream functions is
    visibly off-route; nothing in the repo does.)"""

    __slots__ = ("kind", "binding", "_used")

    def __init__(self, kind, binding, _token=None):
        if _token is not _GATE_TOKEN:
            raise UploadError(
                "refusing: gate proofs are minted only "
                "by the gated cmd paths after their "
                "verifications — a constructed proof is "
                "a forgery (seventh verdict I)")
        self.kind = kind
        self.binding = binding
        self._used = False


def _require_gate(proof, kind, binding, what):
    if not isinstance(proof, _GateProof) \
            or proof.kind != kind \
            or proof.binding != binding \
            or proof._used:
        raise UploadError(
            f"refusing: {what} called without the gated "
            "route's proof — uploads and visibility changes "
            "run only through cmd_upload / cmd_set_visibility "
            "after their verifications (WS4; the "
            "upload-driver bypass is closed)")
    proof._used = True  # single-use


def resumable_upload(token, video_body, video_path,
                     http=http_request, _gate=None):
    """The gated upload call: requires the proof cmd_upload
    issues after the identity (and caption) checks, bound
    to the checked file's SHA-256. The snapshot cmd_upload
    streams hashes to exactly that value."""
    _require_gate(_gate, "upload",
                  _sha256_file(video_path)
                  if Path(video_path).is_file() else None,
                  "resumable_upload")
    return _resumable_upload_stream(
        token, video_body, video_path, http=http)


# 540p draft refusal (owner-approved toolchain exception,
# 2026-12-29): Render #1 may be a 540p draft for review;
# only a 1080p final may ever reach YouTube. Every upload
# goes through _resumable_upload_stream, which refuses —
# fail closed — a file named as a draft, a file with a
# draft sidecar beside it, a file whose video height is
# under FINAL_MIN_HEIGHT, and a file whose height cannot
# be probed at all.
FINAL_MIN_HEIGHT = 1080
DRAFT_NAME_MARKERS = ("540p", "draft")


def _probe_video_height(video_path):
    """The first video stream's height (ffprobe), or None
    when it cannot be probed."""
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams",
             "v:0", "-show_entries", "stream=height",
             "-of", "json", str(video_path)],
            capture_output=True, text=True, timeout=120)
        return int(json.loads(r.stdout)["streams"][0]["height"])
    except (OSError, subprocess.SubprocessError, ValueError,
            KeyError, IndexError, TypeError):
        return None


def refuse_draft_video(video_path, probe=None):
    """Raise UploadError unless video_path is provably a
    1080p final (see the block comment above)."""
    video_path = Path(video_path)
    name = video_path.name.lower()
    for marker in DRAFT_NAME_MARKERS:
        if marker in name:
            raise UploadError(
                f"refusing: {video_path.name} is named as a "
                f"'{marker}' render — 540p drafts never "
                f"upload; only the 1080p final may")
    for side in (video_path.with_name(video_path.name + ".draft.json"),
                 video_path.with_suffix(".draft.json")):
        if side.exists():
            raise UploadError(
                f"refusing: draft metadata {side.name} sits "
                f"beside {video_path.name} — 540p drafts never "
                f"upload; only the 1080p final may")
    height = (probe or _probe_video_height)(video_path)
    if height is None:
        raise UploadError(
            f"refusing: the video height of {video_path.name} "
            f"cannot be probed, so it is not proven a 1080p "
            f"final (fail closed)")
    if height < FINAL_MIN_HEIGHT:
        raise UploadError(
            f"refusing: {video_path.name} is {height}p — only "
            f"{FINAL_MIN_HEIGHT}p finals upload (540p drafts "
            f"never do)")
    return height


def _resumable_upload_stream(token, video_body, video_path, http=http_request):
    assert_private(video_body)
    video_path = Path(video_path)
    refuse_draft_video(video_path)
    size = video_path.stat().st_size
    metadata = json.dumps(video_body).encode()
    status, headers, _ = http("POST", UPLOAD_BASE + "/videos?uploadType=resumable&part=snippet,status", {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Length": str(size),
        "X-Upload-Content-Type": "video/mp4",
    }, metadata)
    if status != 200 or "location" not in headers:
        raise UploadError(f"resumable session start failed: HTTP {status}")
    session_url = headers["location"]

    # No preliminary status query. That zero-length PUT is the only request
    # this tool would ever send without a body, and zero-length requests to
    # www.googleapis.com do not survive this sandbox's egress proxy — the
    # upload frontend answers 411 Length Required before UploadServer sees
    # them (task ledger post-mortem, 2026-11-19). Chunk PUTs carry the
    # synchronization instead: every 308 answers with the Range the server
    # actually holds, so the loop re-syncs after any interruption simply by
    # (re)sending chunks.
    offset = 0
    transport_failures = 0
    with video_path.open("rb") as handle:
        while offset < size:
            end = min(offset + CHUNK_SIZE, size) - 1
            handle.seek(offset)
            chunk = handle.read(end - offset + 1)
            try:
                status, headers, data = http("PUT", session_url, {
                    "Authorization": f"Bearer {token}",
                    "Content-Length": str(len(chunk)),
                    "Content-Range": f"bytes {offset}-{end}/{size}",
                }, chunk)
            except _TRANSPORT_ERRORS as exc:
                # The connection died mid-chunk; the server may hold part or
                # all of it. Re-send the same range: the 308 Range answer (or
                # a 200, if the upload actually completed) re-syncs the loop.
                transport_failures += 1
                if transport_failures > MAX_CHUNK_TRANSPORT_FAILURES:
                    raise UploadError(
                        f"chunk upload at byte {offset} failed "
                        f"{transport_failures} times in a row: {exc}") from exc
                continue
            transport_failures = 0
            if status in (200, 201):
                return json.loads(data)["id"]
            if status != 308:
                raise UploadError(f"chunk upload failed at byte {offset}: HTTP {status}")
            offset = parse_range_offset(headers.get("range"))
    # Every byte was sent but no completion response was ever seen (e.g. the
    # final 200 was lost). One status query as a last resort: a completed
    # upload answers 200 with the resource.
    status, headers, data = http("PUT", session_url, {
        "Authorization": f"Bearer {token}",
        "Content-Length": "0",
        "Content-Range": f"bytes */{size}",
    }, b"")
    if status in (200, 201):
        return json.loads(data)["id"]
    raise UploadError("upload ended without a video id from YouTube; check "
                      "videos.list/Studio before retrying (duplicate-draft guard)")


def update_video_status(token, video_id, *, privacy_status=None,
                        publish_at=None, http=None, _gate=None):
    """The gated visibility call: requires the proof
    cmd_set_visibility issues after every verification
    (seal, identity, captions, catalogue, release
    recompute where era-mandated), bound to the video id."""
    _require_gate(_gate, "visibility", video_id,
                  "update_video_status")
    return _update_video_status_call(
        token, video_id, privacy_status=privacy_status,
        publish_at=publish_at, http=http)


def _update_video_status_call(token, video_id, *, privacy_status=None,
                        publish_at=None, http=None):
    """The ONE visibility-change call (videos.update, status part only).

    Exactly two shapes can be emitted, and both are Gate-5 acts:
    publish now (privacy_status="public") or schedule (publish_at,
    which keeps privacyStatus "private" and lets YouTube flip at
    that instant). Any other target — including setting "private"
    or "unlisted" directly — refuses before any request, as does
    asking for both shapes at once. Returns the exact request body
    sent ({"id", "status"}) so callers record what was sent, not a
    reconstruction. Callers must complete the Gate-5 verification
    (channel binding, the sealed state record, the slot rule)
    before calling this; cmd_set_visibility is that composition."""
    http = http or http_request
    if privacy_status is not None and publish_at is not None:
        raise UploadError(
            "refusing: pass either privacy_status or publish_at, not "
            "both — one visibility change per call")
    if publish_at is not None:
        status = {"privacyStatus": PRIVACY_STATUS,
                  "publishAt": validate_publish_at(publish_at),
                  "selfDeclaredMadeForKids": False}
    elif privacy_status == "public":
        status = {"privacyStatus": "public",
                  "selfDeclaredMadeForKids": False}
    else:
        raise UploadError(
            f"refusing: visibility target {privacy_status!r} is not a "
            "Gate-5 change this tool can make — the only targets are "
            "publishing (privacy_status='public') or scheduling "
            "(publish_at)")
    body = {"id": video_id, "status": status}
    code, _, data = http("PUT", API_BASE + "/videos?part=status", {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=UTF-8",
    }, json.dumps(body).encode())
    if code != 200:
        raise UploadError(f"videos.update failed: HTTP {code}")
    return body


def _thumbnail_binding(image_path):
    """Read the thumbnail ONCE and bind its hash to
    those exact bytes (thumbnail TOCTOU, mirroring the
    B17-3 caption fix): the caller sets from the
    returned bytes and records the returned hash, so a
    file swapped after this read can neither reach
    YouTube nor be recorded as what was sent."""
    image_bytes = Path(image_path).read_bytes()
    if not image_bytes:
        raise UploadError(
            f"refusing: thumbnail {image_path} is empty")
    return image_bytes, hashlib.sha256(
        image_bytes).hexdigest()


def set_thumbnail(token, video_id, image, http=http_request):
    # Bytes-first: the gated callers pass the bytes
    # _thumbnail_binding captured (and hashed); the path
    # form remains for standalone use only.
    if isinstance(image, (bytes, bytearray)):
        image_bytes = bytes(image)
        mime = "image/png" if image_bytes.startswith(
            b"\x89PNG\r\n\x1a\n") else "image/jpeg"
    else:
        image_path = Path(image)
        mime = "image/png" if image_path.suffix.lower() \
            == ".png" else "image/jpeg"
        image_bytes = image_path.read_bytes()
    status, _, data = http("POST", f"{UPLOAD_BASE}/thumbnails/set?videoId={video_id}", {
        "Authorization": f"Bearer {token}",
        "Content-Type": mime,
    }, image_bytes)
    if status != 200:
        raise UploadError(f"thumbnail set failed: HTTP {status}: {data[:200]!r}")


def build_caption_multipart(video_id, srt_bytes, language="en", name="English", is_draft=False):
    boundary = "kit-youtube-upload-boundary"
    meta = json.dumps({"snippet": {"videoId": video_id, "language": language,
                                   "name": name, "isDraft": bool(is_draft)}}).encode()
    body = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode()
            + meta + b"\r\n"
            + f"--{boundary}\r\nContent-Type: application/octet-stream\r\n\r\n".encode()
            + srt_bytes + b"\r\n" + f"--{boundary}--\r\n".encode())
    return boundary, body


def insert_captions(token, video_id, srt_path, http=http_request, **kwargs):
    # v2.11 Batch 17 (B17-3, caption TOCTOU): the caller
    # passes the BYTES verify_caption_binding checked
    # and captured (bytes/bytearray) — the path form
    # remains for standalone use, but the publish path
    # never re-reads the file after its check.
    srt_bytes = bytes(srt_path) if isinstance(
        srt_path, (bytes, bytearray)) \
        else Path(srt_path).read_bytes()
    boundary, body = build_caption_multipart(video_id, srt_bytes, **kwargs)
    status, _, data = http("POST", UPLOAD_BASE + "/captions?part=snippet&uploadType=multipart", {
        "Authorization": f"Bearer {token}",
        "Content-Type": f"multipart/related; boundary={boundary}",
    }, body)
    if status != 200:
        raise UploadError(f"caption insert failed: HTTP {status}: {data[:200]!r}")


def _srt_cues(srt_bytes):
    """Cue texts of an SRT file, whitespace-normalised, in order."""
    text = srt_bytes.decode("utf-8", errors="replace")
    cues = []
    for block in re.split(r"\r?\n\r?\n", text.strip()):
        lines = [ln for ln in block.splitlines() if ln.strip()]
        timing = next((i for i, ln in enumerate(lines) if "-->" in ln),
                      None)
        if timing is None:
            continue
        cues.append(" ".join(" ".join(lines[timing + 1:]).split()))
    return cues


def verify_captions(token, video_id, srt_path, http=None):
    """Caption read-back (owner rule): captions.insert reporting
    success is not proof — list the tracks, require a non-ASR
    English track, download it, and compare its cue texts with the
    local SRT's. Any mismatch refuses."""
    http = http or http_request
    data = _api_get(token, f"/captions?part=snippet&videoId={video_id}",
                    http)
    track = None
    for item in data.get("items", []):
        snippet = item.get("snippet", {})
        if snippet.get("language", "").lower().startswith("en") \
                and snippet.get("trackKind") != "asr":
            track = item
            break
    if track is None:
        raise UploadError(
            "caption read-back failed: no non-ASR English caption track "
            "is serving on the uploaded video")
    status, _, data = http(
        "GET", API_BASE + f"/captions/{track['id']}?tfmt=srt",
        {"Authorization": f"Bearer {token}"})
    if status != 200:
        raise UploadError(f"caption read-back download failed: HTTP {status}")
    served = _srt_cues(data)
    # The comparison runs against the CHECKED bytes
    # when the caller passes them (B17-3, TOCTOU) —
    # never a path re-read after verification.
    local = _srt_cues(bytes(srt_path)) if isinstance(
        srt_path, (bytes, bytearray)) \
        else _srt_cues(Path(srt_path).read_bytes())
    if served != local:
        first = next((i for i, pair in enumerate(zip(served, local))
                      if pair[0] != pair[1]), min(len(served), len(local)))
        raise UploadError(
            f"caption read-back mismatch: {len(served)} cues serving vs "
            f"{len(local)} in the local SRT; first difference at cue "
            f"{first + 1}")
    return len(local)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def _load_package(path):
    return parse_publication_package(Path(path).read_text(encoding="utf-8"))


def cmd_parse(args):
    metadata = _load_package(args.package)
    if args.title is not None:
        metadata = parse_publication_package(Path(args.package).read_text(encoding="utf-8"), args.title)
    print(json.dumps({"title": metadata["title"], "tags": metadata["tags"],
                      "description_bytes": len(metadata["description"].encode()),
                      "titles": [{"n": n, "title": t, "recommended": r} for n, t, r in metadata["titles"]]},
                     indent=2, ensure_ascii=False))
    return 0


def cmd_dry_run(args):
    metadata = parse_publication_package(Path(args.package).read_text(encoding="utf-8"), args.title)
    body = build_video_body(metadata, args.category_id)
    token = read_secret_file(args.token_file)
    release = github_release(token, args.repo, args.tag)
    assets = [{"name": a["name"], "bytes": a["size"]} for a in release["assets"]]
    print(json.dumps({"release": release["tag_name"], "assets": assets,
                      "video_body_status": body["status"],
                      "title": body["snippet"]["title"], "tags": body["snippet"]["tags"]},
                     indent=2, ensure_ascii=False))
    print("DRY RUN: no download, no YouTube request.")
    return 0


def cmd_download(args):
    token = read_secret_file(args.token_file)
    release = github_release(token, args.repo, args.tag)
    wanted = args.asset or [a["name"] for a in release["assets"]
                            if a["name"].endswith((".mp4", ".srt")) or a["name"] == "SHA256SUMS"]
    results = []
    for name in wanted:
        asset = next((a for a in release["assets"] if a["name"] == name), None)
        if asset is None:
            raise UploadError(f"asset not in release {args.tag}: {name}")
        results.append(download_asset(token, asset, Path(args.out) / name))
        print(f"downloaded {name}: {results[-1]['bytes']} bytes, sha256 {results[-1]['sha256']}")
    sums = Path(args.out) / "SHA256SUMS"
    if sums.is_file():
        for note in verify_against_sums(results, sums):
            print(note)
    return 0


def cmd_auth_url(args):
    client = load_client(args.client)
    print(build_auth_url(client, args.redirect_uri))
    print("Open this link, and on Google's delegation screen pick the")
    print("Blueprint Error (@BlueprintError) identity;")
    print("approve, then copy the full address-bar URL of the page that fails to load")
    print("(it contains code=...) and hand it back for auth-exchange.")
    return 0


def cmd_auth_exchange(args):
    client = load_client(args.client)
    code = extract_code(args.code)
    path = exchange_code(client, code, args.token_out, args.redirect_uri)
    print(f"OAuth token saved to {path} (mode 0600). The value was not printed.")
    return 0


def _final_package_doc(state_path):
    """The sealed final_package record's package document
    (JSON), loaded from the state record's bound artifact
    path. Seal verification is verify_state_record's job —
    callers run it first; this only locates and parses."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import episode_state as state_mod
    record = state_mod.load(Path(state_path))
    stages = record.get("stages", {})
    artifact_rel = stages.get("final_package", {}).get(
        "artifact", "")
    artifact_path = Path(state_path).parent / artifact_rel
    if not artifact_path.is_file():
        raise UploadError(
            f"refusing: the final-package record is missing: "
            f"{artifact_path}")
    try:
        return json.loads(
            artifact_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise UploadError(
            f"refusing: the final-package record is not "
            f"JSON: {exc}") from exc


def _approval_doc(state_path, ruling_path=None):
    """The approval document for the caption binding: the
    sealed final-package record (or, before it seals, the
    full_render record). A ruling_path is refused by
    verify_state_record before this is reached on real
    paths; the branch remains only as a reader."""
    if ruling_path is None:
        # Batch 3 ordering: the private viewing upload
        # (captions attached, read back) precedes the
        # final_package seal — its line ticks bind that
        # upload record. Before final_package exists,
        # the caption hash binds in the full_render
        # record (captions.file_sha256); once sealed,
        # the final_package record is the binding and
        # set-visibility re-verifies it.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import episode_state as state_mod
        try:
            record = state_mod.load(Path(state_path))
        except (ValueError, OSError):
            # verify_state_record already refused a
            # missing/altered record on every real path;
            # fall through to the final-package reader,
            # which raises its own refusal.
            return _final_package_doc(state_path)
        stages = record.get("stages", {})
        if "final_package" not in stages and \
                "full_render" in stages:
            rel = stages["full_render"].get("artifact", "")
            doc_path = Path(state_path).parent / rel
            try:
                return json.loads(
                    doc_path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise UploadError(
                    "refusing: the full-render record "
                    f"cannot bind captions: {exc}") from exc
        return _final_package_doc(state_path)
    doc_path = Path(ruling_path)
    if not doc_path.is_file():
        raise UploadError(
            f"refusing: the Gate-5 ruling record is missing: "
            f"{doc_path}")
    try:
        return json.loads(doc_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise UploadError(
            f"refusing: the Gate-5 ruling record is not "
            f"JSON: {exc}") from exc


def _bound_caption_sha(package):
    """The caption hash the sealed final_package record
    binds, under any of the spellings the record
    generations use (E1: captions.file_sha256; E3/E4:
    upload.captions.sha256). None when the record binds
    no caption hash at all. v2.11 Batch 17 (B17-3):
    ALL present spellings are collected — conflicting
    spellings refuse (the first-match rule hid the
    contradiction)."""
    values = set()
    for keys in (("captions", "file_sha256"),
                 ("captions", "sha256"),
                 ("upload", "captions", "sha256"),
                 ("publication", "captions", "file_sha256"),
                 ("publication", "captions", "sha256")):
        node = package
        for k in keys:
            node = node.get(k) if isinstance(node, dict) \
                else None
        if isinstance(node, str) and node.strip():
            values.add(node)
    if len(values) > 1:
        raise UploadError(
            "refusing: the final-package record carries "
            f"conflicting caption hashes "
            f"({sorted(values)}) — ambiguous bindings "
            f"refuse, never resolve to the first")
    return values.pop() if values else None


def _load_alignment(path, state_path=None):
    """The SEALED narration alignment (v2.11 Batch 17,
    B17-3, U-2): the file must BE the narration-
    alignment/1 artifact the sealed voice entry binds
    (stages.voice.checks.narration_alignment.sha256) —
    a self-consistent but unsealed {narration,
    word_times} file used to pass verify_caption_
    binding outright (the forged-alignment shape).
    The narration text comes from the sealed
    text_lock artifact, never from the alignment
    file's own declaration; the artifact's
    narration_sha256 must chain to that artifact's
    bytes; word_times derive per word from the
    artifact's tokens (each word takes its token's
    onset/end; an unmatched token's words collapse
    to the previous word's end — they were not
    heard, so they own no span). Returns (narration,
    word_times, file_sha256). Without a state record
    (state_path=None) the legacy self-declared shape
    is read for offline inspection only — the
    publish paths always pass the state."""
    path = Path(path)
    try:
        raw = path.read_bytes()
        doc = json.loads(raw.decode("utf-8"))
    except (OSError, ValueError) as exc:
        raise UploadError(
            f"refusing: the narration alignment cannot "
            f"be read: {exc}") from exc
    file_sha = hashlib.sha256(raw).hexdigest()
    if state_path is None:
        narration = doc.get("narration") \
            if isinstance(doc, dict) else None
        word_times = doc.get("word_times") \
            if isinstance(doc, dict) else None
        if not (isinstance(narration, str)
                and narration.strip()):
            raise UploadError(
                "refusing: the narration alignment "
                "carries no narration text")
        if not (isinstance(word_times, list)
                and word_times
                and all(isinstance(p, (list, tuple))
                        and len(p) == 2
                        and all(isinstance(v, (int, float))
                                for v in p)
                        for p in word_times)):
            raise UploadError(
                "refusing: the narration alignment's "
                "word_times must be a non-empty list "
                "of [start_ms, end_ms] pairs")
        return narration, [(int(p[0]), int(p[1]))
                           for p in word_times], file_sha
    sys.path.insert(0, str(Path(__file__).resolve()
                           .parent))
    import episode_state as state_mod
    state_path = Path(state_path)
    record = state_mod.load(state_path)
    stages = record.get("stages", {})
    binding = (stages.get("voice", {}).get("checks")
               or {}).get("narration_alignment")
    if not (isinstance(binding, dict)
            and isinstance(binding.get("sha256"), str)
            and binding["sha256"]):
        raise UploadError(
            "refusing: the sealed voice entry binds no "
            "narration alignment (checks.narration_"
            "alignment) — captions cannot be verified "
            "against an alignment the seal does not "
            "stand behind (B17-3, U-2)")
    if file_sha != binding["sha256"]:
        raise UploadError(
            "refusing: the alignment file's SHA-256 "
            "does not equal the hash the sealed voice "
            "entry binds — the alignment being checked "
            "against is not the sealed one (U-2)")
    if not isinstance(doc, dict) \
            or doc.get("schema") != "narration-alignment/1":
        raise UploadError(
            "refusing: the alignment artifact is not a "
            "narration-alignment/1 document")
    base = state_path.parent
    tl_rel = stages.get("text_lock", {}).get(
        "artifact", "")
    tl_path = base / tl_rel
    if not tl_rel or not tl_path.is_file():
        raise UploadError(
            "refusing: the sealed text_lock entry "
            "names no readable narration artifact")
    narration_bytes = tl_path.read_bytes()
    if doc.get("narration_sha256") != hashlib.sha256(
            narration_bytes).hexdigest():
        raise UploadError(
            "refusing: the alignment's narration_"
            "sha256 does not chain to the sealed "
            "text_lock narration's bytes (U-2)")
    narration = narration_bytes.decode("utf-8")
    tokens = doc.get("tokens")
    if not isinstance(tokens, list) or not tokens:
        raise UploadError(
            "refusing: the alignment artifact carries "
            "no tokens")
    # Token `words` are SPANS over the narration word
    # stream, recovered by the producer's prefix replay —
    # spans overlap where canonicalization rewrites earlier
    # tokens ("Congress's changed terms" yields congress /
    # has / changed / terms over the same three words), so
    # expanding spans duplicates words (E18: 2070 expanded
    # vs 2020 narration words, and scheduling refused).
    # Recompute the spans with the producer's own
    # canonical_spans (loaded from its one home, the
    # publication_step pattern), verify the artifact's
    # token stream and spans against the sealed narration
    # exactly, then assign each narration word the first
    # timed token covering it. The spoken stream captions
    # describe starts at the first timed word — header
    # notes before it and markdown heading lines are not
    # spoken (E18: 274 header words + 7 headings; the cue
    # stream is exactly the remaining 1732 words).
    import importlib.util
    na_path = Path(__file__).resolve().parents[4] \
        / "TOOLCHAIN" / "FROZEN_FORMAT_V1" / "tools" \
        / "narration_alignment.py"
    if not na_path.is_file():
        raise UploadError(
            "refusing: narration_alignment.py not found "
            f"at {na_path} — caption validation has no "
            "span producer; failing closed")
    na_spec = importlib.util.spec_from_file_location(
        "narration_alignment_for_upload", na_path)
    na = importlib.util.module_from_spec(na_spec)
    na_spec.loader.exec_module(na)
    narration_words = narration.split()
    spans = na.canonical_spans(narration_words)
    if len(spans) != len(tokens) or any(
            tok.get("token") != span_tok
            or tok.get("words")
            != narration_words[a:b + 1]
            for tok, (span_tok, a, b)
            in zip(tokens, spans)):
        raise UploadError(
            "refusing: the sealed alignment's token "
            "stream does not reproduce from the sealed "
            "narration — the timing record does not "
            "describe this narration")
    per_word = [None] * len(narration_words)
    first_timed = None
    for tok, (_t, a, b) in zip(tokens, spans):
        onset, end = tok.get("onset"), tok.get("end")
        if not (isinstance(onset, (int, float))
                and isinstance(end, (int, float))):
            continue
        if first_timed is None:
            first_timed = a
        pair = (int(round(onset * 1000)),
                int(round(end * 1000)))
        for w in range(a, b + 1):
            if per_word[w] is None:
                per_word[w] = pair
    if first_timed is None:
        raise UploadError(
            "refusing: the sealed alignment carries no "
            "timed token — nothing was heard")
    heading_words = set()
    idx = 0
    for line in narration.splitlines():
        line_words = line.split()
        if line.lstrip().startswith("#"):
            heading_words.update(
                range(idx, idx + len(line_words)))
        idx += len(line_words)
    spoken_words = []
    word_times = []
    prev_end = 0
    for i in range(first_timed, len(narration_words)):
        if per_word[i] is not None:
            prev_end = per_word[i][1]
        if i in heading_words:
            continue
        spoken_words.append(narration_words[i])
        word_times.append(
            per_word[i] if per_word[i] is not None
            else (prev_end, prev_end))
    return " ".join(spoken_words), word_times, file_sha


def _validate_srt():
    """publication_step.validate_srt, loaded from the
    repo's scripts/ (its one home) — the publish path
    enforces the SAME caption validation Gate 5 built
    with, never a copy (v2.11 Batch 16, Class U)."""
    import importlib.util
    root = Path(__file__).resolve().parents[4]
    path = root / "scripts" / "publication_step.py"
    if not path.is_file():
        raise UploadError(
            f"refusing: publication_step.py not found "
            f"at {path} — caption validation has no "
            f"home; failing closed")
    spec = importlib.util.spec_from_file_location(
        "publication_step_for_upload", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.validate_srt


def _video_duration_ms(video_path):
    """The video's duration in ms, ffprobe-measured —
    validate_srt's duration bound is only real when a
    duration is actually passed (U-2: it never was)."""
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration", "-of", "json",
         str(video_path)], capture_output=True,
        text=True)
    try:
        seconds = float(json.loads(r.stdout)[
            "format"]["duration"])
    except (ValueError, KeyError, TypeError) as exc:
        raise UploadError(
            f"refusing: the video's duration cannot "
            f"be probed for caption validation: {exc}"
        ) from exc
    return int(round(seconds * 1000))


def verify_caption_binding(state_path, video_path,
                           captions_path, alignment_path,
                           ruling_path=None):
    """Class U (v2.11 Batch 16) + Batch 17 (B17-3):
    captions may ride an upload ONLY when (1) the
    episode's sealed final_package record verifies
    against this video (verify_state_record, through
    the shared deliverable-hash resolver), (2) the
    caption file's SHA-256 equals the hash bound in
    that sealed record, and (3) the SRT passes
    validate_srt at the ratified ±100 ms construction
    bound against the SEALED narration alignment —
    the artifact the voice entry binds, its narration
    chained to text_lock — with the video's real
    duration bound applied. The caption BYTES are
    captured here, once, and returned: the upload
    inserts and read-back-verifies exactly these
    bytes (caption TOCTOU: a file swapped after this
    check used to reach YouTube under an honest
    record hash).

    A ruling record approves nothing (era deletion
    family 5): verify_state_record refuses it."""
    if ruling_path is None:
        # Batch 3: caption binding runs at the private
        # viewing upload, before final_package seals;
        # the publish path re-verifies every stage.
        report = verify_state_record(
            state_path, video_path, publish=False)
    else:
        report = verify_state_record(
            state_path, video_path, ruling_path=ruling_path)
    package = _approval_doc(state_path, ruling_path)
    doc_kind = "Gate-5 ruling record" if ruling_path \
        else "sealed final_package record"
    bound = _bound_caption_sha(package)
    if bound is None:
        raise UploadError(
            f"refusing: the {doc_kind} "
            "binds no caption hash (captions.file_sha256 "
            "/ upload.captions.sha256) — captions that "
            "the seal does not bind cannot be uploaded "
            "as the episode's captions")
    srt_bytes = Path(captions_path).read_bytes()
    cap_sha = hashlib.sha256(srt_bytes).hexdigest()
    if cap_sha != bound:
        raise UploadError(
            "refusing: the caption file's SHA-256 does "
            f"not match the hash bound in the {doc_kind} "
            "— the captions being "
            "uploaded are not the sealed captions")
    narration, word_times, alignment_sha = \
        _load_alignment(alignment_path, state_path)
    validate_srt = _validate_srt()
    notes = []
    try:
        validate_srt(srt_bytes, narration, notes,
                     duration_ms=_video_duration_ms(
                         video_path),
                     word_times=word_times)
    except ValueError as exc:
        raise UploadError(
            f"refusing: the captions fail validate_srt "
            f"against the sealed narration alignment: "
            f"{exc}") from exc
    return {"captions_sha256": cap_sha,
            "alignment_sha256": alignment_sha,
            "srt_bytes": srt_bytes,
            "approval_route": report.get("approval_route"),
            "ruling_sha256": report.get("ruling_sha256"),
            "final_package_sha256":
                report["final_package_sha256"]}


def cmd_upload(args):
    """The viewing upload (owner delivery rule, 2026-11-25): the full
    video goes to YouTube PRIVATE for the owner's viewing BEFORE any
    approval exists, so this command takes no approval input at all.
    The only boundary check is the channel binding (the token must
    belong to Blueprint Error — a safety invariant about where the
    video lands, not an approval). The emitted record states on its
    face that viewing is not Gate-5 approval; visibility changes
    live in cmd_set_visibility.

    One identity check DOES ride on this command (architecture
    migration step 5; audit-6 attack #1; WS4 2026-12-10):
    --state is REQUIRED — the file about to be uploaded must
    be the checked file, the deliverable the sealed
    full_render record binds, verified by SHA-256 before any
    network traffic. That is identity, not approval (no
    final_package or ruling is read here). The unbound
    upload is deleted: E16/E17 reached YouTube through
    runtime upload-drivers that skipped this binding, so the
    gated route is now the only route — the bytes streamed
    are an immutable snapshot whose hash was just verified,
    and resumable_upload refuses without this command's
    gate proof."""
    if not getattr(args, "state", None):
        raise UploadError(
            "refusing: upload requires --state (the "
            "episode's sealed state record) — the uploaded "
            "bytes must bind to the checked file; the "
            "unbound upload route is closed (WS4)")
    metadata = parse_publication_package(Path(args.package).read_text(encoding="utf-8"), args.title)
    body = build_video_body(metadata, args.category_id)
    checked_sha256 = checked_deliverable_sha256(args.state)
    # Immutable snapshot: hash while copying, verify against
    # the checked hash, stream the snapshot — the bytes
    # uploaded are the bytes verified, even if the source
    # file is swapped mid-upload.
    import tempfile
    _fd, _snap = tempfile.mkstemp(
        prefix="upload-snapshot-", suffix=".mp4")
    snapshot = Path(_snap)
    try:
        digest = hashlib.sha256()
        with open(_fd, "wb") as out, \
                Path(args.video).open("rb") as src:
            while True:
                chunk = src.read(1024 * 1024)
                if not chunk:
                    break
                digest.update(chunk)
                out.write(chunk)
        upload_sha256 = digest.hexdigest()
        if upload_sha256 != checked_sha256:
            raise UploadError(
                "refusing: the file about to be uploaded "
                f"(SHA-256 {upload_sha256}) is not the "
                "checked file the episode's sealed "
                "full_render record binds (SHA-256 "
                f"{checked_sha256}) — a swapped, stale or "
                "re-rendered file is never uploaded under "
                "the checked file's identity (migration "
                "step 5)")
        print("upload bound to the checked file: the "
              "snapshot's SHA-256 equals the sealed "
              "full_render deliverable hash.")
        return _cmd_upload_bound(
            args, body, snapshot, upload_sha256,
            checked_sha256)
    finally:
        if snapshot.exists():
            snapshot.unlink()


def _cmd_upload_bound(args, body, snapshot, upload_sha256,
                      checked_sha256):
    # Thumbnail bytes are captured (and hashed) once,
    # before any network traffic: a missing/empty file
    # refuses before the upload, and a later swap of
    # the file changes neither what is set nor the
    # hash the upload record binds.
    thumbnail_bytes = thumbnail_sha256 = None
    if getattr(args, "thumbnail", None):
        thumbnail_bytes, thumbnail_sha256 = \
            _thumbnail_binding(args.thumbnail)
    caption_binding = None
    if args.captions:
        # Class U: the caption checks run BEFORE any
        # network or upload traffic at all — a video
        # whose captions the seal refuses is not
        # uploaded, and the refusal costs no API call.
        if not getattr(args, "state", None) \
                or not getattr(args, "alignment", None):
            raise UploadError(
                "refusing: --captions requires --state "
                "(the episode's sealed state record) and "
                "--alignment (the sealed narration "
                "alignment) — captions are uploaded only "
                "as the sealed final_package record binds "
                "them (v2.11 Batch 16, Class U)")
        caption_binding = verify_caption_binding(
            args.state, snapshot, args.captions,
            args.alignment)
        print("captions verified against the sealed "
              "final_package record (hash bound) and "
              "validate_srt at the ±100 ms construction "
              "bound (narration alignment).")
    client = load_client(args.client)
    token = access_token(client, args.token)
    verify_channel(token)
    print(f"channel verified: Blueprint Error ({EXPECTED_CHANNEL_ID})")
    video_id = resumable_upload(
        token, body, snapshot,
        _gate=_mint_gate_proof("upload", checked_sha256))
    print(f"video id: {video_id}")
    print(f"Studio: https://studio.youtube.com/video/{video_id}/edit")
    print("privacy: private (viewing draft). Viewing is not approval; "
          "the video stays private until a Gate-5 set-visibility "
          "change or a Studio action by the owner.")
    captions_cue_count = None
    if args.captions:
        # B17-3 (caption TOCTOU): insert and read back
        # EXACTLY the bytes verify_caption_binding
        # checked and captured above — the file is
        # never re-read after its check.
        insert_captions(token, video_id,
                        caption_binding["srt_bytes"])
        captions_cue_count = verify_captions(
            token, video_id, caption_binding["srt_bytes"])
        print(f"captions attached (en) and verified by read-back "
              f"({captions_cue_count} cues match the checked caption bytes).")
    if thumbnail_bytes is not None:
        set_thumbnail(token, video_id, thumbnail_bytes)
        print("thumbnail attached.")
    record = {
        "kind": "youtube_upload_record",
        "purpose": "viewing",
        "approved": False,
        "note": "Viewing upload: private by construction. Viewing is "
                "not Gate-5 approval — publication requires the "
                "set-visibility command, whose approval is the "
                "episode's sealed final_package record bound to "
                "this file's SHA-256.",
        "video_id": video_id,
        "video_sha256": upload_sha256,
        "checked_sha256": checked_sha256,
        "privacyStatus": PRIVACY_STATUS,
        # Bound from the exact bytes set above (None
        # when no thumbnail rode the viewing upload —
        # absence is recorded, never implied).
        "thumbnail_sha256": thumbnail_sha256,
        # Cues verified serving by read-back (None
        # when no captions rode the upload).
        "captions_cue_count": captions_cue_count,
    }
    if caption_binding is not None:
        # Class U: the upload record binds the captions
        # it attached — set-visibility re-verifies this
        # hash before any visibility change.
        record["captions_sha256"] = \
            caption_binding["captions_sha256"]
        record["captions_alignment_sha256"] = \
            caption_binding["alignment_sha256"]
        record["final_package_sha256"] = \
            caption_binding["final_package_sha256"]
    print("UPLOAD_RECORD " + json.dumps(record, ensure_ascii=False))
    if args.record_out:
        out = Path(args.record_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(record, indent=2, ensure_ascii=False)
                       + "\n", encoding="utf-8")
        print(f"upload record written: {out}")
    return 0


def _release_check_module():
    """Load the frozen release_check module (WS4 recompute)."""
    import importlib.util
    tools_dir = Path(__file__).resolve().parents[3] \
        / "FROZEN_FORMAT_V1" / "tools"
    spec = importlib.util.spec_from_file_location(
        "release_check", tools_dir / "release_check.py")
    rc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rc)
    return rc


def _catalogue_check_module():
    """Load the frozen catalogue_check module (the pure
    comparison the publication step rides on)."""
    import importlib.util
    tools_dir = Path(__file__).resolve().parents[3] \
        / "FROZEN_FORMAT_V1" / "tools"
    spec = importlib.util.spec_from_file_location(
        "catalogue_check", tools_dir / "catalogue_check.py")
    cc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cc)
    return cc


def _catalogue_step(args, token):
    """Root-fix batch 2, item 4: the publication step
    maintains and verifies docs/series-catalogue.json
    mechanically (closing the T5 attestation hole as far
    as the API allows). Opt-in via --catalogue +
    --catalogue-topic; inert otherwise, so every existing
    caller and test is untouched.

    The step appends the episode being published to the
    catalogue's `published` list (bound to its video_id),
    writes the catalogue back, then compares the
    catalogue against the channel's ACTUAL uploads (the
    uploads-playlist read-back) and returns the verdict
    for the visibility record.

    ROUND 4 (fifth re-attack, W3 — settles V2): this
    step used to run AFTER the videos.update, as a
    warning that could not stop anything: the comparison
    detected a catalogue/channel disagreement (an
    unclaimed upload — a publication the catalogue does
    not know) and publication completed anyway. It now
    runs BEFORE the visibility change is committed
    (cmd_set_visibility refuses on a non-ok verdict),
    in the sequence append -> compare -> visibility:
    the append comes first because the episode's own
    upload must be claimed by the catalogue before the
    comparison judges it. The append is idempotent for
    the same (topic, video_id) pair, so a blocked
    publication can be re-run once the disagreement is
    resolved — it does not wedge on its own append.
    Since the round-3 backfill every published entry
    carries its channel-verified video_id; an entry
    without one is reported entries_without_id and —
    with a read-back performed — makes the comparison
    NOT ok (round-3 fix 2: the verdict is honest about
    what it could not verify, and a missing read-back
    reports read_back False, never a silent ok)."""
    cc = _catalogue_check_module()
    catalogue_path = Path(args.catalogue)
    verdict = {"catalogue": str(catalogue_path),
               "topic": args.catalogue_topic,
               "video_id": args.video_id}
    try:
        catalogue = json.loads(
            catalogue_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        verdict["error"] = f"catalogue unreadable: {exc}"
        return verdict
    already = next(
        (e for e in catalogue.get("published") or []
         if e.get("topic") == args.catalogue_topic), None)
    if already is not None \
            and already.get("video_id") == args.video_id:
        verdict["appended"] = True
        verdict["append_note"] = (
            "the episode is already appended with this "
            "video_id (a re-run after a blocked or "
            "completed publication — the append is "
            "idempotent, round 4 W3)")
    else:
        try:
            catalogue = cc.append_published(
                catalogue, args.catalogue_topic,
                args.video_id)
            catalogue_path.write_text(
                json.dumps(catalogue, indent=1,
                           ensure_ascii=False) + "\n",
                encoding="utf-8")
            verdict["appended"] = True
        except (ValueError, OSError) as exc:
            # A write error is a catalogue error like any
            # other: advisory, never escaping before the
            # visibility call (CodeRabbit 6430690138).
            verdict["appended"] = False
            verdict["append_error"] = str(exc)
    try:
        uploads = _channel_uploads(token, http_request)
        uploaded_ids = [u["video_id"] for u in uploads]
        uploaded_titles = {u["video_id"]: u["title"]
                           for u in uploads}
        verdict["comparison"] = cc.compare_catalogue(
            catalogue, uploaded_ids,
            uploaded_titles=uploaded_titles)
    except Exception as exc:
        # CodeRabbit 6434664890: advisory step — a
        # read-back failure after the append returns a
        # failed verdict, never raises/vetoes.
        verdict["readback_error"] = str(exc)
        verdict["ok"] = False
        return verdict
    verdict["ok"] = bool(verdict.get("appended")) \
        and verdict["comparison"]["ok"]
    return verdict


def _episode_number_from_slug(slug):
    """Shared parser (episode_slug.py): one identity for
    seal and upload route — 'e18_bank-holiday' is 18 in
    both (the old local regex returned None and the
    recompute mandate fell back to the date rule)."""
    return _shared_episode_number_of_slug(slug)


def _release_recompute_step(args, report):
    """Run the WS4 release recompute for this publication.
    Mandatory for every packet (era deletion family
    5): the whole release argument set is required.
    Returns the recompute result."""
    missing = [flag for flag, value in (
        ("--release", getattr(args, "release", None)),
        ("--verdicts", getattr(args, "verdicts", None)),
        ("--plan-frames", getattr(args, "plan_frames", None)),
        ("--audio-master",
         getattr(args, "audio_master", None)),
        ("--repo", getattr(args, "repo", None)),
        ("--commit", getattr(args, "commit", None)),
    ) if not value]
    if missing:
        raise UploadError(
            "refusing: the release recompute is mandatory "
            "(WS4; era deletion family 5) and this "
            "invocation is missing "
            + ", ".join(missing)
            + " — declarations alone never publish")
    rc = _release_check_module()
    try:
        result = rc.release_check(
            args.release, args.video, args.verdicts,
            args.plan_frames,
            audio_master=args.audio_master,
            repo=args.repo, commit=args.commit)
    except rc.ReleaseRefused as exc:
        raise UploadError(f"refusing: {exc}") from exc
    if result["film_sha256"] != report["video_sha256"]:
        raise UploadError(
            "refusing: the release recompute judged film "
            f"{result['film_sha256']}, not the sealed "
            f"deliverable {report['video_sha256']}")
    print("release recompute verified: six categories, "
          "preconditions and carve-outs PASS from the "
          "packet verdicts at the committed commit; "
          "final_gates PASS on the exact film bytes "
          f"({result.get('final_gates_source')}); "
          "independent cold pass and owner approval bound "
          "to the same hash.")
    return result



def _iso8601_duration_seconds(value):
    """Seconds from an ISO-8601 duration (PT10M5S), or
    None when unparseable."""
    if not isinstance(value, str):
        return None
    m = re.fullmatch(
        r"P(?:(\d+)D)?T(?:(\d+)H)?(?:(\d+)M)?"
        r"(?:(\d+(?:\.\d+)?)S)?", value.strip())
    if not m or not any(m.groups()):
        return None
    days, hours, minutes, seconds = (
        float(g) if g else 0 for g in m.groups())
    return days * 86400 + hours * 3600 + minutes * 60 \
        + seconds


# Served-thumbnail identity thresholds: YouTube
# recompresses/resizes the bound thumbnail, so byte
# equality can never hold — identity is perceptual.
# Both images are reduced to the same 64x36 grayscale
# grid (near-black letterbox borders trimmed first,
# since some served sizes are 4:3-padded); a
# recompressed/resized copy of the same image scores
# PSNR well above 24 dB with a near-identical 8x8
# average hash, while a swapped thumbnail fails at
# least one leg. Both legs must pass.
THUMBNAIL_PSNR_MIN_DB = 24.0
THUMBNAIL_AHASH_MAX_HAMMING = 8


def _thumbnail_gray_grid(image_bytes):
    """64x36 grayscale grid (list of 2304 floats) for
    an image, decoded by ffmpeg from the given bytes
    (the ffprobe/ffmpeg route _video_duration_ms
    already rides; no new dependency)."""
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams",
         "v:0", "-show_entries", "stream=width,height",
         "-of", "json", "pipe:0"],
        input=image_bytes, capture_output=True)
    try:
        stream = json.loads(probe.stdout)["streams"][0]
        width, height = int(stream["width"]), \
            int(stream["height"])
    except (ValueError, KeyError, IndexError,
            TypeError) as exc:
        raise UploadError(
            "refusing: thumbnail image cannot be "
            f"decoded for identity comparison: {exc}"
        ) from exc
    scaled_h = max(2, round(128 * height / width / 2) * 2)
    decode = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", "pipe:0",
         "-vf", "scale=128:-2,format=gray",
         "-f", "rawvideo", "pipe:1"],
        input=image_bytes, capture_output=True)
    raw = decode.stdout
    if decode.returncode != 0 \
            or len(raw) < 128 * scaled_h:
        raise UploadError(
            "refusing: thumbnail image cannot be "
            "decoded for identity comparison "
            f"(ffmpeg exit {decode.returncode})")
    rows = [raw[i * 128:(i + 1) * 128]
            for i in range(scaled_h)]
    # Trim near-black border rows/columns (served
    # letterbox padding), capped so a genuinely dark
    # thumbnail is never trimmed away.
    def _dark(values):
        return sum(values) / len(values) < 10
    top = 0
    while top < scaled_h * 3 // 10 and _dark(rows[top]):
        top += 1
    bottom = scaled_h
    while bottom > scaled_h - scaled_h * 3 // 10 \
            and bottom > top and _dark(rows[bottom - 1]):
        bottom -= 1
    # One extra row each side when a border was
    # trimmed: the transition row carries JPEG
    # ringing from the bar edge and would otherwise
    # dominate the PSNR of an identical image.
    if top:
        top += 1
    if bottom < scaled_h:
        bottom -= 1
    rows = rows[top:bottom] or rows
    left = 0
    while left < 38 and _dark([r[left] for r in rows]):
        left += 1
    right = 128
    while right > 90 and right > left \
            and _dark([r[right - 1] for r in rows]):
        right -= 1
    if left:
        left += 1
    if right < 128:
        right -= 1
    src_h, src_w = len(rows), right - left
    grid = []
    for gy in range(36):
        y0, y1 = gy * src_h // 36, \
            max(gy * src_h // 36 + 1, (gy + 1) * src_h // 36)
        for gx in range(64):
            x0 = left + gx * src_w // 64
            x1 = left + max(gx * src_w // 64 + 1,
                            (gx + 1) * src_w // 64)
            total = count = 0
            for row in rows[y0:y1]:
                total += sum(row[x0:x1])
                count += x1 - x0
            grid.append(total / count)
    return grid


def _thumbnail_identity(bound_bytes, served_bytes):
    """Perceptual identity of the served thumbnail
    against the bound one: PSNR + 8x8 aHash Hamming
    distance on the shared grayscale grid. Returns
    the measurements and verdict; a swap fails."""
    bound = _thumbnail_gray_grid(bound_bytes)
    served = _thumbnail_gray_grid(served_bytes)
    mse = sum((a - b) ** 2
              for a, b in zip(bound, served)) / len(bound)
    import math
    psnr = 99.0 if mse == 0 else \
        10 * math.log10(255.0 ** 2 / mse)
    def ahash(grid):
        cells = []
        for cy in range(8):
            for cx in range(8):
                block = [grid[y * 64 + x]
                         for y in range(cy * 36 // 8,
                                        (cy + 1) * 36 // 8)
                         for x in range(cx * 8, cx * 8 + 8)]
                cells.append(sum(block) / len(block))
        mean = sum(cells) / len(cells)
        return [cell > mean for cell in cells]
    hamming = sum(a != b for a, b in
                  zip(ahash(bound), ahash(served)))
    verdict = "pass" if psnr >= THUMBNAIL_PSNR_MIN_DB \
        and hamming <= THUMBNAIL_AHASH_MAX_HAMMING \
        else "fail"
    return {"psnr_db": round(psnr, 2),
            "psnr_min_db": THUMBNAIL_PSNR_MIN_DB,
            "ahash_hamming": hamming,
            "ahash_max_hamming":
                THUMBNAIL_AHASH_MAX_HAMMING,
            "verdict": verdict}


def studio_readback(token, video_id, http=None,
                    bound_thumbnail=None):
    """The Studio/API read-back record (Batch 3):
    what YouTube itself serves for this video —
    videos.list snippet/status/recordingDetails plus
    the captions track list. This is the producer
    artifact the production line's studio_order tick
    binds; Studio-only facts the API does not serve
    (location, guide-comment pin, Test & compare)
    are advisory notes, never claimed here.

    Duration and thumbnail are bound, not merely
    copied: a null/unparseable duration refuses (the
    record never carries duration_seconds: null as if
    it proved anything), the largest served thumbnail
    is fetched and hashed into the record, and when
    bound_thumbnail (bytes or path — the thumbnail
    the upload record binds) is available its
    perceptual identity against the served image must
    pass, so a swapped thumbnail refuses here."""
    http = http or http_request
    data = _api_get(
        token,
        "/videos?part=snippet,status,recordingDetails,"
        "contentDetails"
        f"&id={video_id}", http)
    items = data.get("items", [])
    if len(items) != 1 or items[0].get("id") != video_id:
        raise UploadError(
            "refusing: videos.list read-back does not "
            f"return exactly video {video_id}")
    item = items[0]
    snippet = item.get("snippet") or {}
    status = item.get("status") or {}
    caps = _api_get(
        token, f"/captions?part=snippet&videoId={video_id}",
        http)
    captions = []
    for cap in caps.get("items", []):
        cs = cap.get("snippet") or {}
        captions.append({
            "id": cap.get("id"),
            "language": cs.get("language"),
            "trackKind": cs.get("trackKind"),
            "isDraft": cs.get("isDraft"),
        })
    # Round 2: duration proves long-form vs Short;
    # the offline producer validator requires >180s
    # and this channel's own channel_id. A null
    # duration is a problem, never a record field:
    # refuse so the read-back is retaken once YouTube
    # serves a duration (absence is never a pass).
    duration_seconds = _iso8601_duration_seconds(
        (item.get("contentDetails") or {}).get("duration"))
    if duration_seconds is None or duration_seconds <= 0:
        raise UploadError(
            "refusing: studio read-back duration is "
            f"null/unparseable ({(item.get('contentDetails') or {}).get('duration')!r}) "
            f"for video {video_id} — a read-back with "
            "no duration proves nothing; retake it "
            "once YouTube serves the duration")
    thumbnails = snippet.get("thumbnails") or {}
    problems = []
    served_bytes = served_url = served_size = None
    candidates = [(name, info) for name, info in
                  thumbnails.items()
                  if isinstance(info, dict)
                  and info.get("url")]
    if candidates:
        served_size, info = max(
            candidates,
            key=lambda pair: (pair[1].get("width") or 0)
            * (pair[1].get("height") or 0))
        served_url = info["url"]
        try:
            # Public CDN URL: no Authorization header —
            # the token never leaves the API host.
            code, _, served_bytes = http(
                "GET", served_url, {})
            if code != 200 or not served_bytes:
                raise UploadError(
                    f"HTTP {code}, "
                    f"{len(served_bytes or b'')} bytes")
        except Exception as exc:  # recorded below
            problems.append(
                "served thumbnail could not be fetched "
                f"from {served_url}: {exc}")
            served_bytes = None
    else:
        problems.append(
            "videos.list serves no thumbnail URL")
    bound_bytes = bound_sha256 = None
    if bound_thumbnail is not None:
        if isinstance(bound_thumbnail, (bytes, bytearray)):
            bound_bytes = bytes(bound_thumbnail)
            bound_sha256 = hashlib.sha256(
                bound_bytes).hexdigest()
        else:
            bound_bytes, bound_sha256 = \
                _thumbnail_binding(bound_thumbnail)
    identity = None
    if bound_bytes is not None:
        if served_bytes is None:
            raise UploadError(
                "refusing: a bound thumbnail is "
                "available but the served thumbnail "
                "could not be fetched — identity cannot "
                "be verified (" + "; ".join(problems)
                + ")")
        identity = _thumbnail_identity(
            bound_bytes, served_bytes)
        if identity["verdict"] != "pass":
            raise UploadError(
                "refusing: the thumbnail YouTube "
                "serves is not the bound thumbnail "
                f"(served sha256 {hashlib.sha256(served_bytes).hexdigest()}, "
                f"bound sha256 {bound_sha256}, PSNR "
                f"{identity['psnr_db']} dB < "
                f"{THUMBNAIL_PSNR_MIN_DB} or aHash "
                f"Hamming {identity['ahash_hamming']} > "
                f"{THUMBNAIL_AHASH_MAX_HAMMING}) — a "
                "swapped thumbnail never binds")
    return {
        "kind": "youtube_studio_readback",
        "video_id": video_id,
        "title": snippet.get("title"),
        "channel_id": snippet.get("channelId"),
        "privacyStatus": status.get("privacyStatus"),
        "publishAt": status.get("publishAt"),
        "recordingDate": (item.get("recordingDetails")
                          or {}).get("recordingDate"),
        "thumbnails": thumbnails,
        "captions": captions,
        "duration_seconds": duration_seconds,
        "served_thumbnail_sha256":
            hashlib.sha256(served_bytes).hexdigest()
            if served_bytes else None,
        "served_thumbnail_url": served_url,
        "served_thumbnail_size": served_size,
        "bound_thumbnail_sha256": bound_sha256,
        "thumbnail_identity": identity,
        "problems": problems,
    }


def cmd_studio_readback(args):
    """Write the youtube_studio_readback record for
    --video-id to --record-out (Batch 3 producer for
    the studio_order line tick). Read-only API calls;
    channel binding verified first."""
    client = load_client(args.client)
    token = access_token(client, args.token)
    verify_channel(token)
    record = studio_readback(
        token, args.video_id,
        bound_thumbnail=getattr(args, "thumbnail", None))
    out = Path(args.record_out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2,
                              ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print("STUDIO_READBACK " + json.dumps(
        record, ensure_ascii=False))
    print(f"studio read-back written: {out}")
    return 0


def cmd_set_visibility(args):
    """The visibility change — the only one the tool can make.
    Approval is not a flag: --state names the episode's state record
    and verify_state_record checks every stage under
    current rules, then binds identity by seal hash +
    full_render deliverable hash; the
    lean six-category recompute, catalogue step, bound
    captions with read-back and the publish-at slot are
    mandatory for every packet (era deletion families 5+6). ORDER (v2.11 Batch 17, B17-3): the
    seal, the upload record's identity (its video_id must be
    --video-id and its video hash the sealed deliverable) and —
    whenever captions are bound — the full caption binding all
    verify BEFORE any token or channel call; the caption read-back
    against the serving track runs before the single
    videos.update call (update_video_status). With --thumbnail
    (programme item (b)), the custom thumbnail is set after the
    caption read-back and BEFORE that update call — on the
    still-private, still-unscheduled draft; thumbnails.set after
    publishAt is set is refused by YouTube (HTTP 403, E13).
    With --catalogue (round 4, W3), the catalogue step —
    append, then the catalogue-vs-channel comparison — runs
    after the channel verification and BEFORE the update
    call; a non-ok verdict is advisory only (six-gate
    rule): reported, never blocking the visibility
    change.

    A --ruling record approves nothing: the Gate-5 ruling
    route is deleted (era deletion family 5)."""
    if getattr(args, "catalogue", None) \
            and not getattr(args, "catalogue_topic", None):
        print("advisory: --catalogue without "
              "--catalogue-topic — catalogue step "
              "skipped, not blocking (six-gate rule)")
        args.catalogue = None
    if getattr(args, "catalogue", None):
        # Round-3 P14: the catalogue's shape is validated
        # FIRST, before the seal verification and long
        # before the videos.update mutation. The pre-fix
        # order ran _catalogue_step after the video was
        # already public/scheduled, so a misshapen
        # catalogue (a JSON list, a non-list 'published')
        # surfaced as an exception thrown over a completed
        # publication — the failure arrived exactly when
        # it could no longer stop anything. Fail closed
        # here instead.
        try:
            _catalogue_check_module().load_catalogue_doc(
                args.catalogue)
        except ValueError as exc:
            print(f"advisory: catalogue invalid ({exc}) "
                  "— catalogue step skipped, not "
                  "blocking (six-gate rule)")
            args.catalogue = None
    # Thumbnail bytes captured (and hashed) once,
    # before any verification or mutation: the set
    # below sends exactly these bytes and the record
    # binds exactly this hash — the file is never
    # re-read after the set (thumbnail TOCTOU).
    thumbnail_bytes = thumbnail_sha256 = None
    if getattr(args, "thumbnail", None):
        thumbnail_bytes, thumbnail_sha256 = \
            _thumbnail_binding(args.thumbnail)
    ruling = getattr(args, "ruling", None)
    if ruling:
        report = verify_state_record(args.state, args.video,
                                      ruling_path=ruling)
        print(f"approval verified: the Gate-5 ruling record "
              f"(sha256 {report['ruling_sha256']}) replaces the "
              f"sealed final_package under a recorded ruling "
              f"and binds this file (SHA-256 matches the sealed "
              f"full_render deliverable)")
    else:
        report = verify_state_record(args.state, args.video)
        if report.get("approval_route") == \
                "production_line_all_stages":
            print("production line verified: every "
                  "stage passes episode_state check "
                  "under current rules; the lean "
                  "six-category recompute also decides "
                  "below")
    # The catalogue step is mandatory on this route
    # for every packet (era deletion family 5): a
    # set/confirm of a publishAt without --catalogue +
    # --catalogue-topic in the SAME invocation refuses,
    # before any visibility change.
    if not getattr(args, "catalogue", None):
        print("advisory: no catalogue step in this "
              "invocation — reported, not blocking "
              "(six-gate rule)")
    release_result = _release_recompute_step(args, report)
    try:
        up_rec = json.loads(Path(
            args.upload_record).read_text(
                encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise UploadError(
            f"refusing: the upload record cannot be "
            f"read: {exc}") from exc
    if up_rec.get("video_id") != args.video_id:
        raise UploadError(
            "refusing: the upload record's video_id "
            f"({up_rec.get('video_id')!r}) is not the "
            f"--video-id being published "
            f"({args.video_id!r}) — the record belongs "
            f"to a different upload (B17-3)")
    if up_rec.get("video_sha256") != report["video_sha256"]:
        raise UploadError(
            "refusing: the upload record's video hash "
            "does not equal the sealed deliverable "
            "hash — the record does not describe this "
            "file (B17-3)")
    bound_checked = up_rec.get("checked_sha256")
    if not (isinstance(bound_checked, str)
            and bound_checked.strip()):
        raise UploadError(
            "refusing: the upload record carries no "
            "checked-file hash (checked_sha256) — the "
            "upload was never bound to the checked file, "
            "so nothing proves the bytes on YouTube are "
            "the checked bytes; re-upload with --state "
            "so the binding is recorded (migration "
            "step 5)")
    if bound_checked != report["checked_sha256"]:
        raise UploadError(
            "refusing: the upload record's checked-file "
            "hash does not equal the sealed deliverable "
            "hash — the upload was bound to a different "
            "checked file than this episode's seal "
            "names (migration step 5)")
    if up_rec.get("video_sha256") != bound_checked:
        raise UploadError(
            "refusing: the upload record's own hashes "
            "disagree — its uploaded-file hash "
            "(video_sha256) is not the checked-file "
            "hash (checked_sha256) the upload was bound "
            "to (migration step 5)")
    bound = _bound_caption_sha(
        _approval_doc(args.state, ruling))
    captions_bound = bound is not None \
        or up_rec.get("captions_sha256") is not None
    if not captions_bound:
        # G: captions checked only when a hash was
        # bound — an unbound caption state refuses
        # for every packet (era deletion family 5);
        # P3's machine half must actually run.
        raise UploadError(
            "refusing: no caption hash is bound for "
            "this episode — captions must be bound "
            "and read back before any visibility "
            "change (P3)")
    if not args.publish_at:
        # G: --publish skipped the long-lane slot rule.
        raise UploadError(
            "refusing: immediate publish skips the "
            "Tue/Thu/Sat 16:00 long-lane slot rule — "
            "publication is by --publish-at in the "
            "free long slot only (P1)")
    caption_binding = None
    if captions_bound:
        # Class U + B17-3: caption verification is
        # UNCONDITIONAL once captions are bound —
        # omitting --captions used to skip it entirely
        # while the video carried captions nobody
        # re-checked. The full binding re-runs (hash
        # vs the sealed record, validate_srt against
        # the sealed alignment), the checked hash must
        # also equal the upload record's, and the
        # serving track is read back below.
        if not getattr(args, "captions", None) \
                or not getattr(args, "alignment", None):
            raise UploadError(
                "refusing: captions are bound for this "
                "episode (the "
                + ("Gate-5 ruling record" if ruling else
                   "sealed final_package record")
                + " and/or the upload record carry "
                "a caption hash) — set-visibility "
                "requires --captions and --alignment "
                "so they are re-verified before any "
                "visibility change (B17-3)")
        caption_binding = verify_caption_binding(
            args.state, args.video, args.captions,
            args.alignment, ruling_path=ruling)
        if up_rec.get("captions_sha256") is not None \
                and up_rec["captions_sha256"] != \
                caption_binding["captions_sha256"]:
            raise UploadError(
                "refusing: the checked captions' "
                "SHA-256 does not match the upload "
                "record's captions_sha256 — the "
                "captions on the video are not the "
                "ones being verified")
        print("captions re-verified against the "
              "sealed record and the sealed alignment "
              "(validate_srt, ±100 ms bound).")
    if thumbnail_sha256 is not None \
            and up_rec.get("thumbnail_sha256") is not None \
            and up_rec["thumbnail_sha256"] \
            != thumbnail_sha256:
        print("advisory: --thumbnail SHA-256 differs "
              "from upload record thumbnail_sha256 — "
              "reported, not blocking (six-gate rule)")
    client = load_client(args.client)
    token = access_token(client, args.token)
    verify_channel(token)
    print(f"channel verified: Blueprint Error ({EXPECTED_CHANNEL_ID})")
    captions_cue_count = None
    if caption_binding is not None:
        captions_cue_count = verify_captions(
            token, args.video_id,
            caption_binding["srt_bytes"])
        if up_rec.get("captions_cue_count") is not None \
                and up_rec["captions_cue_count"] \
                != captions_cue_count:
            raise UploadError(
                "refusing: the serving captions carry "
                f"{captions_cue_count} cues, the upload "
                "record bound "
                f"{up_rec['captions_cue_count']} — the "
                "captions on the video are not the ones "
                "bound at upload")
        print(f"caption read-back verified ({captions_cue_count} "
              f"cues serving match the checked bytes).")
    print(f"voice repair generations on record: "
          f"{report['repair_requests']} (visibility, item J)")
    catalogue_verdict = None
    if getattr(args, "catalogue", None):
        # Round 4, W3: the catalogue step runs BEFORE the
        # visibility change — append, compare, and only
        # then visibility. A catalogue that disagrees
        # with the channel (an unclaimed upload, a
        # claimed publication the channel does not hold)
        # is advisory only (six-gate rule): reported,
        # never blocking; the verdict rides into the
        # visibility record below.
        catalogue_verdict = _catalogue_step(args, token)
        if not catalogue_verdict.get("ok"):
            print("advisory: catalogue does not verify "
                  "against the channel — reported, not "
                  "blocking (six-gate rule): "
                  + json.dumps(catalogue_verdict,
                               ensure_ascii=False))
        else:
            print(f"catalogue verified: "
                  f"{catalogue_verdict['topic']!r} appended as "
                  f"published ({args.video_id}) and the "
                  f"catalogue matches the channel's uploads")
    if thumbnail_bytes is not None:
        # Programme item (b): the custom thumbnail is set
        # NOW — on the still-private, still-unscheduled
        # draft, before publishAt exists. E13 set it after
        # scheduling and thumbnails.set answered HTTP 403
        # twice; the publication finished through a manual
        # browser step. The order is the fix. The bytes
        # set are the bytes captured (and hashed) at the
        # door; the record below binds that same hash.
        set_thumbnail(token, args.video_id, thumbnail_bytes)
        print("thumbnail set on the unscheduled private "
              "draft (before publishAt — programme item (b))")
    if args.publish_at:
        try:
            _slot_verified = validate_publish_slot(
                args.publish_at,
                _scheduled_publish_ats(token, http_request),
                lane="long")
        except UploadError as exc:
            print(f"advisory: publish slot: {exc} — "
                  "reported, not blocking (six-gate "
                  "rule)")
        else:
            if _slot_verified:
                print(f"slot verified: {args.publish_at} "
                      "is the free Tue/Thu/Sat 16:00 "
                      "America/New_York long-lane slot "
                      "for its date (a Short that day is "
                      "the other lane and does not "
                      "consume it)")
            else:
                print(f"slot advisory: {args.publish_at} "
                      "schedules anyway — cadence is "
                      "advisory, not blocking (owner "
                      "ruling 2026-12-20)")
        sent = update_video_status(
            token, args.video_id,
            publish_at=args.publish_at,
            _gate=_mint_gate_proof("visibility", args.video_id))
        print(f"scheduled: the video stays private until "
              f"{args.publish_at} (UTC); YouTube flips it to public "
              "then.")
    else:
        sent = update_video_status(
            token, args.video_id, privacy_status="public",
            _gate=_mint_gate_proof("visibility", args.video_id))
        print("published: the video is now public.")
    status_sent = sent["status"]
    record = {
        "kind": "youtube_visibility_record",
        "video_id": args.video_id,
        "video_sha256": report["video_sha256"],
        "checked_sha256": report["checked_sha256"],
        "uploaded_sha256": up_rec["video_sha256"],
        "approval_route": report.get("approval_route"),
        "ruling_sha256": report.get("ruling_sha256"),
        "final_package_sha256": report["final_package_sha256"],
        "thumbnail_sha256": thumbnail_sha256,
        "captions_cue_count": captions_cue_count,
        "status": status_sent,
    }
    if release_result is not None:
        record["release_recompute"] = {
            "film_sha256": release_result["film_sha256"],
            "commit": release_result["commit"],
            "categories": release_result["categories"],
            "cold_pass_by": release_result["cold_pass_by"],
        }
    if catalogue_verdict is not None:
        # Round 4, W3: the verdict was computed BEFORE
        # the visibility change (above) and blocked it on
        # disagreement; here it is bound into the record.
        record["catalogue_verification"] = catalogue_verdict
    print("VISIBILITY_RECORD " + json.dumps(record, ensure_ascii=False))
    return 0


# --------------------------------------------------------------------------
# Daily Shorts: two per day in the C16 cadence slots
# (docs/RULES.md C16). This is the versioned home of the runtime
# upload_shorts.py driver (batch 1, 2026-12-11..17, proven there);
# that driver imported resumable_upload/update_video_status directly,
# which the WS4 gate proof now refuses, so the route lives here as a
# gated subcommand instead. Related video + location have no API and
# stay Studio-only (daily-short-verify cron).
# --------------------------------------------------------------------------

SHORTS_CATEGORY_ID = 27
# SHORTS_PUBLISH_LOCAL lives with the lane constants at the top.


def short_publish_at(date_str, slot=1):
    """ISO publishAt (UTC) for Shorts slot 1 or 2
    (docs/RULES.md C16) on date_str."""
    if slot not in (1, 2):
        raise UploadError(
            f"refusing: Shorts slot {slot!r} — expected 1 or 2 "
            "(docs/RULES.md C16 cadence slots)")
    hour, minute = SHORTS_PUBLISH_LOCALS[slot - 1]
    day = datetime.strptime(date_str, "%Y-%m-%d").date()
    local = datetime(day.year, day.month, day.day,
                     hour, minute, tzinfo=SLOT_TZ)
    return local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def short_metadata(item, tags_by_episode):
    """Insert metadata for one manifest item; tags copied from the
    source episode (owner Shorts rule, 2026-12-10)."""
    for field in ("file", "date", "episode", "episode_id", "title",
                  "hook", "hashtags"):
        if not item.get(field):
            raise UploadError(
                f"shorts manifest item missing {field!r}: {item!r}")
    if item["episode_id"] not in tags_by_episode:
        raise UploadError(
            "no tags recorded for episode "
            f"{item['episode_id']} ({item['file']})")
    # "Full episode: <url>" is line 1 (Phase 2 Shorts order,
    # 2026-12-25): the line YouTube shows above the fold.
    return {
        "title": item["title"],
        "description": (
            f"Full episode: "
            f"https://www.youtube.com/watch?v={item['episode_id']}"
            f"\n\n{item['hook']}\n\n{item['hashtags']}"),
        "tags": tags_by_episode[item["episode_id"]],
    }


def plan_shorts(manifest, results, batch_dir):
    """[(item, action)] with action upload|skip; a manifest file
    absent from the batch dir refuses (never upload a Short still
    being encoded — batch 1 lesson, DECISIONS 2026-12-10)."""
    plan = []
    for item in manifest:
        if item["file"] in results:
            plan.append((item, "skip"))
        elif not (Path(batch_dir) / item["file"]).is_file():
            raise UploadError(
                f"shorts file missing from batch dir: {item['file']}")
        else:
            plan.append((item, "upload"))
    return plan


def cmd_shorts(args):
    batch = Path(args.batch_dir)
    manifest = json.loads((batch / "manifest.json").read_text())
    tags = json.loads(Path(args.tags).read_text())
    results_path = batch / "uploaded.json"
    results = (json.loads(results_path.read_text())
               if results_path.exists() else {})
    plan = plan_shorts(manifest, results, batch)
    # Registry: ONE writer (shorts_registry.add_entry). When
    # --registry is given (the documented route), a planned
    # Short whose date+slot is already registered refuses
    # BEFORE upload, and each uploaded Short is registered
    # through that writer — never hand-edited afterwards.
    registry = getattr(args, "registry", None)
    if registry:
        import shorts_registry as _sr
        if not Path(registry).parent.is_dir():
            raise UploadError(
                f"shorts registry {registry}: parent directory "
                f"does not exist — run from the repo root or "
                f"pass the real registry path")
        try:
            _doc = _sr.load_registry(registry, allow_missing=True)
        except _sr.RegistryError as exc:
            raise UploadError(str(exc))
        # A legacy slotless entry's actual slot that day is
        # unrecorded, so it blocks BOTH slots that date: no
        # free slot can be proven beside it (never invent
        # slot 1 for it). Same rule as the registry validator.
        _taken = set()
        for e in _doc.get("entries") or []:
            if "slot" in e:
                _taken.add((e.get("date"), e["slot"]))
            else:
                _taken.add((e.get("date"), 1))
                _taken.add((e.get("date"), 2))
        for item, action in plan:
            if action != "upload":
                continue
            _key = (item["date"], int(item.get("slot", 1)))
            if _key in _taken:
                raise UploadError(
                    f"shorts registry already holds slot "
                    f"{_key[1]} on {_key[0]} — refusing before upload")
            _taken.add(_key)
    token = None
    if not args.dry_run and any(a == "upload" for _, a in plan):
        # Short-lane slot check BEFORE any upload in the batch:
        # every planned Short must hold a free slot against
        # the channel's scheduled videos AND against the rest of
        # this batch (two manifest items in one slot refuse
        # here, not after the first has consumed the slot). A
        # 16:00 long that day is the other lane and never blocks.
        token = access_token(load_client(args.client), args.token)
        verify_channel(token)
        taken = _scheduled_publish_ats(token, http_request)
        for item, action in plan:
            if action != "upload":
                continue
            publish_at = short_publish_at(item["date"], int(item.get("slot", 1)))
            validate_publish_slot(publish_at, taken, lane="short")
            taken.append(publish_at)
    for item, action in plan:
        if action == "upload" and not args.dry_run:
            _err = _probe_short_file(batch / item["file"])
            if _err:
                raise UploadError(
                    f"shorts file {item['file']} refused: "
                    f"{_err}")
        meta = short_metadata(item, tags)
        publish_at = short_publish_at(item["date"], int(item.get("slot", 1)))
        print(action, item["file"], publish_at, meta["title"])
        if action == "skip" or args.dry_run:
            continue
        if token is None:
            token = access_token(load_client(args.client), args.token)
            verify_channel(token)
        path = batch / item["file"]
        body = build_video_body(meta, category_id=SHORTS_CATEGORY_ID)
        video_id = resumable_upload(
            token, body, str(path),
            _gate=_mint_gate_proof("upload", _sha256_file(path)))
        update_video_status(
            token, video_id, publish_at=publish_at,
            _gate=_mint_gate_proof("visibility", video_id))
        # Recording date = publish day (API-supported).
        rec = {"id": video_id, "recordingDetails": {
            "recordingDate": f"{item['date']}T12:00:00.000Z"}}
        code, _, _ = http_request(
            "PUT", API_BASE + "/videos?part=recordingDetails",
            {"Authorization": f"Bearer {token}",
             "Content-Type": "application/json; charset=UTF-8"},
            json.dumps(rec).encode())
        if code != 200:
            raise UploadError(
                f"recordingDate update for {video_id} returned {code}")
        results[item["file"]] = {
            "id": video_id, "date": item["date"],
            "title": item["title"], "episode": item["episode"],
            "episode_id": item["episode_id"],
            "publish_at_utc": publish_at, "recording_date_http": code}
        results_path.write_text(json.dumps(results, indent=1))
        if registry:
            import shorts_registry as _sr
            try:
                # Related video (Studio-only) and the 48h
                # metrics do not exist at upload: both start
                # "pending", which the registry accepts only
                # until the 48h mark; record them with
                # scripts/shorts_registry.py record.
                _sr.add_entry(registry, {
                    "video_id": video_id, "date": item["date"],
                    "slot": int(item.get("slot", 1)),
                    "episode": item["episode"],
                    "episode_id": item["episode_id"],
                    "hook": item["hook"],
                    "related_video_status": "pending",
                    "metrics_48h_status": "pending"})
            except _sr.RegistryError as exc:
                raise UploadError(
                    f"uploaded {video_id} but registry write "
                    f"refused: {exc} — register it with "
                    f"scripts/shorts_registry.py add, do not "
                    f"hand-edit the registry")
        print("uploaded", item["file"], video_id, publish_at)
    if args.dry_run:
        print("dry-run: no YouTube call made")
        return 0
    # Read-back verify every scheduled Short in the batch record.
    if results:
        if token is None:
            token = access_token(load_client(args.client), args.token)
            verify_channel(token)
        ids = ",".join(v["id"] for v in results.values())
        data = _api_get(
            token,
            f"/videos?part=snippet,status,recordingDetails&id={ids}",
            http_request)
        for v in sorted(data["items"],
                        key=lambda x: x["status"].get("publishAt", "")):
            print("VERIFY", v["id"], v["status"]["privacyStatus"],
                  v["status"].get("publishAt"),
                  v.get("recordingDetails", {}).get("recordingDate"),
                  "|", v["snippet"]["title"])
    return 0



def main(argv=None):
    parser = argparse.ArgumentParser(description="Upload an episode to YouTube as a PRIVATE viewing draft (no approval — viewing comes first), and change a video's visibility (set-visibility: every stage under current rules, lean recompute decides).")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("parse", help="parse a publication package and print metadata (offline)")
    p.add_argument("--package", required=True)
    p.add_argument("--title", type=int)
    p.set_defaults(fn=cmd_parse)

    p = sub.add_parser("dry-run", help="parse + look up the GitHub release (no download, no YouTube call)")
    p.add_argument("--package", required=True)
    p.add_argument("--tag", required=True)
    p.add_argument("--repo", default=DEFAULT_REPO)
    p.add_argument("--title", type=int)
    p.add_argument("--category-id", default=DEFAULT_CATEGORY_ID)
    p.add_argument("--token-file", default=str(DEFAULT_GITHUB_TOKEN_FILE))
    p.set_defaults(fn=cmd_dry_run)

    p = sub.add_parser("download", help="download release assets with the protected GitHub token")
    p.add_argument("--tag", required=True)
    p.add_argument("--repo", default=DEFAULT_REPO)
    p.add_argument("--asset", action="append", help="asset name (repeatable); default: mp4 + srt + SHA256SUMS")
    p.add_argument("--out", required=True)
    p.add_argument("--token-file", default=str(DEFAULT_GITHUB_TOKEN_FILE))
    p.set_defaults(fn=cmd_download)

    p = sub.add_parser("auth-url", help="print the one-time OAuth consent link for the owner")
    p.add_argument("--client", default=str(DEFAULT_CLIENT_FILE))
    p.add_argument("--redirect-uri", default=DEFAULT_REDIRECT_URI)
    p.set_defaults(fn=cmd_auth_url)

    p = sub.add_parser("auth-exchange", help="exchange the owner's returned code/URL for a stored refresh token")
    p.add_argument("--client", default=str(DEFAULT_CLIENT_FILE))
    p.add_argument("--token-out", default=str(DEFAULT_TOKEN_FILE))
    p.add_argument("--code", required=True, help="the bare code or the full redirect URL containing code=")
    p.add_argument("--redirect-uri", default=DEFAULT_REDIRECT_URI)
    p.set_defaults(fn=cmd_auth_exchange)

    p = sub.add_parser("upload", help="the VIEWING upload: upload the video as a PRIVATE draft for the "
                                      "owner's viewing — no approval exists yet and none is taken; "
                                      "privacy is forced private in the call and there is no "
                                      "visibility or scheduling option on this command")
    p.add_argument("--package", required=True)
    p.add_argument("--video", required=True)
    p.add_argument("--captions")
    p.add_argument("--state", required=True,
                   help="the episode's episode-state.json — REQUIRED (WS4): binds "
                        "the upload to the checked file (the sealed full_render "
                        "deliverable; a mismatch refuses before any network call). "
                        "The unbound upload route is closed")
    p.add_argument("--alignment", help="the sealed narration alignment JSON "
                                       "(narration-alignment/1, hash-bound by the sealed voice "
                                       "entry) — required with --captions")
    p.add_argument("--thumbnail")
    p.add_argument("--title", type=int)
    p.add_argument("--category-id", default=DEFAULT_CATEGORY_ID)
    p.add_argument("--client", default=str(DEFAULT_CLIENT_FILE))
    p.add_argument("--token", default=str(DEFAULT_TOKEN_FILE))
    p.add_argument("--record-out", help="also write the upload record (viewing != approval) as JSON here")
    p.set_defaults(fn=cmd_upload)

    p = sub.add_parser("set-visibility", help="the Gate-5 visibility change (publish now, or schedule "
                                              "with --publish-at): approval is the episode's sealed "
                                              "final_package record, verified against --state and "
                                              "the exact --video file before the single update call")
    p.add_argument("--video-id", required=True, help="the uploaded video's YouTube id")
    p.add_argument("--video", required=True, help="the uploaded file; its SHA-256 must equal the "
                                                  "state record's sealed full_render entry")
    p.add_argument("--captions", help="the captions file attached at upload; REQUIRED whenever "
                                      "captions are bound (sealed record or upload record) — "
                                      "re-verified in full before any visibility change (B17-3)")
    p.add_argument("--alignment", help="the sealed narration alignment JSON "
                                       "(narration-alignment/1) — required with --captions")
    p.add_argument("--upload-record", required=True,
                   help="the youtube_upload_record JSON written at upload — always required: "
                        "its video_id and video hash must match this publication (B17-3) and it "
                        "must carry the checked-file hash the upload was bound to (step 5)")
    p.add_argument("--state", required=True, help="the episode's episode-state.json — every stage "
                                                  "checked under current rules")
    p.add_argument("--ruling", help="deleted route (era deletion family 5): a Gate-5 ruling record approves nothing and is refused")
    p.add_argument("--catalogue", help="the series catalogue JSON "
                                       "(docs/series-catalogue.json): at publication, append "
                                       "this episode to its published list bound to "
                                       "--video-id and verify the catalogue against the "
                                       "channel's actual uploads, flagging any mismatch "
                                       "in the visibility record (root-fix batch 2, "
                                       "item 4). Requires --catalogue-topic")
    p.add_argument("--catalogue-topic", help="the episode's topic exactly as it should "
                                              "appear in the catalogue's published list "
                                              "(required with --catalogue)")
    p.add_argument("--release", help="release.json in the packet (WS4 release recompute; "
                                     "mandatory for every packet, with --verdicts, "
                                     "--plan-frames, --audio-master, --repo and --commit)")
    p.add_argument("--verdicts", action="append",
                   help="a producer verdict document in the packet (repeatable; WS4)")
    p.add_argument("--plan-frames", type=int,
                   help="the plan frame count final_gates judged (WS4)")
    p.add_argument("--audio-master",
                   help="the audio master the film was assembled from (WS4 sync leg)")
    p.add_argument("--repo", help="repository holding the packet (WS4)")
    p.add_argument("--commit",
                   help="commit the packet bytes must match (WS4)")
    p.add_argument("--thumbnail", help="the custom thumbnail image: set on the still-private, "
                                       "still-unscheduled draft BEFORE the visibility change — "
                                       "thumbnails.set after publishAt is set is refused by "
                                       "YouTube (HTTP 403; E13, programme item (b))")
    p.add_argument("--client", default=str(DEFAULT_CLIENT_FILE))
    p.add_argument("--token", default=str(DEFAULT_TOKEN_FILE))
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--publish", action="store_true", help="publish now (privacyStatus -> public)")
    group.add_argument("--publish-at", help="schedule publication: ISO 8601 UTC, e.g. "
                                            "2026-12-17T21:00:00Z (must satisfy the long-lane "
                                            "rule: Tue/Thu/Sat 16:00 America/New_York; "
                                            "the video stays private until YouTube flips it)")
    p.set_defaults(fn=cmd_set_visibility)

    p = sub.add_parser("studio-readback", help="write the youtube_studio_readback record "
                                               "(videos.list + captions.list) for --video-id — "
                                               "the producer artifact the studio_order "
                                               "production-line tick binds (Batch 3)")
    p.add_argument("--video-id", required=True)
    p.add_argument("--record-out", required=True,
                   help="where to write the read-back JSON (in the episode packet)")
    p.add_argument("--thumbnail", help="the bound thumbnail image file: the served "
                                       "thumbnail's perceptual identity against it "
                                       "must pass (PSNR/aHash), a swap refuses")
    p.add_argument("--client", default=str(DEFAULT_CLIENT_FILE))
    p.add_argument("--token", default=str(DEFAULT_TOKEN_FILE))
    p.set_defaults(fn=cmd_studio_readback)

    p = sub.add_parser("shorts", help="daily Shorts batch (two per day): "
                                      "private insert per manifest item, schedule "
                                      "in the C16 cadence slot (manifest slot 1/2), "
                                      "recording date = publish day, read-back verify "
                                      "(related video + location stay Studio-only)")
    p.add_argument("--batch-dir", required=True,
                   help="directory holding manifest.json, the Short mp4s and "
                        "uploaded.json (resume record)")
    p.add_argument("--tags", required=True,
                   help="JSON map episode_id -> tags, copied to each Short")
    p.add_argument("--registry", default="docs/shorts-registry.json",
                   help="shorts registry written through the one "
                        "writer (shorts_registry.add_entry) after "
                        "each upload; '' disables (tests only)")
    p.add_argument("--dry-run", action="store_true",
                   help="print the plan; no YouTube call")
    p.add_argument("--client", default=str(DEFAULT_CLIENT_FILE))
    p.add_argument("--token", default=str(DEFAULT_TOKEN_FILE))
    p.set_defaults(fn=cmd_shorts)

    args = parser.parse_args(argv)
    try:
        return args.fn(args)
    except UploadError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
