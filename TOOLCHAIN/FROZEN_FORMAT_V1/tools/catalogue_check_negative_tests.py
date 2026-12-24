#!/usr/bin/env python3
"""ROOT-FIX BATCH 2, ITEM 4 — catalogue verification:
planted-defect proofs for the pure comparison (standing
rule: every successful attack becomes a standing test).

The EndCard gate trusts docs/series-catalogue.json; until
this batch nothing compared the catalogue to the channel
itself (STAGE_RULES T5 made its maintenance an
attestation). catalogue_check.compare_catalogue judges the
published list against the channel's uploaded video ids:

  EXACT MATCH (ids line up) -> ok, nothing flagged.
  A catalogue entry whose video the channel does not hold
    -> MISSING_FROM_CHANNEL.
  A channel upload no entry claims (the stale catalogue:
    an episode published but never appended) ->
    UNCLAIMED_UPLOAD.
  A published entry with no video_id -> reported
    ENTRIES_WITHOUT_ID, unverifiable. ROUND-3 SUPERSESSION:
    the batch-2 form let an id-less entry coexist with
    ok=True ('reported, not failed'); since the round-3
    backfill gave every E1-E13 entry a verified id, an
    id-less entry WITH a read-back now fails `ok`, a
    missing read-back (uploaded_ids=None) reports
    read_back False with ok False, and two entries
    claiming the same video_id fail as
    DUPLICATE_VIDEO_IDS.
  THE APPEND: append_published adds the entry WITH its
    video_id and removes the topic from the queue; a
    double publication (same topic, or a video_id already
    claimed) is refused.

Usage: python3 tools/catalogue_check_negative_tests.py
Exit 0 when every expectation holds.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import catalogue_check as cc  # noqa: E402

FAILURES = []


def expect(name, cond, detail=""):
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          f"{' — ' + detail if detail else ''}")
    if not cond:
        FAILURES.append(name)


CAT = {"published": [
           {"n": 1, "topic": "Crash of 1929", "aliases": [],
            "video_id": "VID01"},
           {"n": 13, "topic": "The Gold Order (EO 6102, 1933)",
            "aliases": ["The Gold Order"],
            "video_id": "VID13"}],
       "queue": [{"topic": "The Bank Holiday, 1933",
                  "card_title": "THE BANK HOLIDAY"}]}

out = cc.compare_catalogue(CAT, ["VID01", "VID13"])
expect("exact match on id-carrying entries is ok",
       out["ok"] and out["read_back"]
       and not out["missing_from_channel"]
       and not out["unclaimed_uploads"], str(out))

# ROUND 3 (fix 2): the honest verdict.
LEGACY = {"published": [
              {"n": 1, "topic": "Crash of 1929",
               "aliases": []},
              {"n": 13, "topic": "The Gold Order "
                                "(EO 6102, 1933)",
               "aliases": [], "video_id": "VID13"}],
          "queue": []}
out = cc.compare_catalogue(LEGACY, ["VID13"])
expect("round 3: an id-less entry WITH a read-back is "
       "unverifiable and fails ok",
       not out["ok"] and out["read_back"]
       and out["entries_without_id"] == [1], str(out))

out = cc.compare_catalogue(CAT, None)
expect("round 3: no read-back is reported as not "
       "verified, never a pass",
       not out["ok"] and out["read_back"] is False,
       str(out))

DUP = {"published": [
           {"n": 1, "topic": "Crash of 1929", "aliases": [],
            "video_id": "VID01"},
           {"n": 2, "topic": "The Debt Payoff of 1835",
            "aliases": [], "video_id": "VID01"}],
       "queue": []}
out = cc.compare_catalogue(DUP, ["VID01"])
expect("round 3: two entries claiming the same upload "
       "fail (duplicate video_id)",
       not out["ok"]
       and out["duplicate_video_ids"][0]["video_id"]
       == "VID01", str(out))

out = cc.compare_catalogue(CAT, [])
expect("a published video missing from the channel is "
       "flagged", not out["ok"]
       and "VID13" in [m["video_id"] for m in
                       out["missing_from_channel"]],
       str(out))

out = cc.compare_catalogue(CAT, ["VID13", "VID99"])
expect("an unclaimed upload (stale catalogue) is flagged",
       not out["ok"] and out["unclaimed_uploads"] == ["VID99"],
       str(out))

new = cc.append_published(CAT, "The Bank Holiday, 1933",
                          "VID14")
expect("the append adds the entry with its video_id",
       new["published"][-1] == {
           "n": 14, "topic": "The Bank Holiday, 1933",
           "aliases": [], "video_id": "VID14"},
       str(new["published"][-1]))
expect("the append removes the topic from the queue",
       new["queue"] == [], str(new["queue"]))
SCHED_CAT = {"published": [
                 {"n": 14, "topic": "Panic of 1893",
                  "aliases": [], "video_id": "VID14"}],
             "scheduled": [
                 {"n": 15, "topic": "The Bank Holiday, 1933",
                  "publish_date": "2026-12-10"},
                 {"n": 16, "topic": "Black Friday, 1869",
                  "publish_date": "2026-12-12"}],
             "queue": []}
sched_new = cc.append_published(
    SCHED_CAT, "The Bank Holiday, 1933", "VID15")
expect("the append removes the topic from scheduled "
       "(E15 stayed scheduled after publishing)",
       [s["n"] for s in sched_new["scheduled"]] == [16]
       and sched_new["published"][-1]["n"] == 15,
       str(sched_new))
expect("the append does not mutate the input",
       len(CAT["published"]) == 2 and len(CAT["queue"]) == 1)

out = cc.compare_catalogue(new, ["VID01", "VID13", "VID14"])
expect("after the append, the enlarged catalogue matches "
       "the channel", out["ok"], str(out))

try:
    cc.append_published(new, "The Bank Holiday, 1933", "VIDX")
    expect("a double publication is refused", False,
           "append returned")
except ValueError:
    expect("a double publication is refused", True)

try:
    cc.append_published(new, "Another Topic", "VID14")
    expect("a video_id claimed twice is refused", False,
           "append returned")
except ValueError:
    expect("a video_id claimed twice is refused", True)

# ROUND 4 (E-F): the production-start marking — the
# writer of `in_production` the EndCard gate's
# SELF_TEASE prong always assumed existed.
PROD_CAT = {"published": [
                {"n": 1, "topic": "Crash of 1929",
                 "aliases": [], "video_id": "VID01"}],
            "queue": [
                {"topic": "The Bank Holiday, 1933",
                 "card_title": "THE BANK HOLIDAY"},
                {"topic": "Black Friday, 1869",
                 "card_title": "THE BLACK FRIDAY"}],
            "in_production": None}
marked = cc.start_production(PROD_CAT, "The Bank Holiday, 1933")
expect("start_production moves the topic out of the "
       "queue into in_production",
       marked["in_production"] == {
           "topic": "The Bank Holiday, 1933",
           "card_title": "THE BANK HOLIDAY", "aliases": []}
       and [q["topic"] for q in marked["queue"]]
       == ["Black Friday, 1869"],
       str(marked.get("in_production")))
expect("start_production does not mutate the input",
       PROD_CAT["in_production"] is None
       and len(PROD_CAT["queue"]) == 2)
again = cc.start_production(marked, "The Bank Holiday, 1933")
expect("start_production is idempotent for the same "
       "topic (a re-recorded topic stage re-marks)",
       again == marked)
try:
    cc.start_production(marked, "Black Friday, 1869")
    expect("a second concurrent production is refused",
           False, "returned")
except ValueError:
    expect("a second concurrent production is refused", True)
try:
    cc.start_production(PROD_CAT, "Crash of 1929")
    expect("starting production on a published topic "
           "is refused", False, "returned")
except ValueError:
    expect("starting production on a published topic "
           "is refused", True)
try:
    cc.start_production(PROD_CAT, "The Panic of 1819")
    expect("starting production on a topic the queue "
           "does not hold is refused", False, "returned")
except ValueError:
    expect("starting production on a topic the queue "
           "does not hold is refused", True)
published = cc.append_published(
    marked, "The Bank Holiday, 1933", "VID15")
expect("publishing the in-production episode clears "
       "the marking (the lifecycle closes)",
       published["in_production"] is None
       and published["published"][-1]["topic"]
       == "The Bank Holiday, 1933",
       str(published.get("in_production")))

# VERIFICATION ROUND 2 (2026-12-05) — topic labels are
# judged against the channel's ACTUAL titles: an id
# match alone certified a fabricated label.
TITLES = {"VID01": "Why Did the Stock Market Crash "
                   "in 1929?",
          "VID13": "Executive Order 6102: The Day "
                   "America Had to Hand Over Its Gold"}
out = cc.compare_catalogue(CAT, ["VID01", "VID13"],
                           uploaded_titles=TITLES)
expect("topic labels agreeing with the channel's "
       "real titles are ok (titles_checked)",
       out["ok"] and out["titles_checked"]
       and not out["title_mismatches"], str(out))

FAB = {"published": [
           {"n": 1, "topic": "Crash of 1929",
            "aliases": [], "video_id": "VID01"},
           {"n": 13, "topic": "The Bank Holiday, 1933",
            "aliases": [], "video_id": "VID13"}],
       "queue": []}
out = cc.compare_catalogue(FAB, ["VID01", "VID13"],
                           uploaded_titles=TITLES)
expect("a fabricated topic label on a REAL video_id "
       "is flagged and fails ok",
       not out["ok"]
       and out["title_mismatches"][0]["video_id"]
       == "VID13", str(out))

out = cc.compare_catalogue(CAT, ["VID01", "VID13"])
expect("without titles the comparison is id-only "
       "and the verdict says so (titles_checked "
       "False)", out["ok"]
       and out["titles_checked"] is False, str(out))

# The REAL catalogue against the channel's actual
# titles — read back live on 2026-12-05 through the
# toolchain's own _channel_uploads route and recorded
# verbatim (the control the extension names: E1–E13
# verified against the channel pass).
import json as _json  # noqa: E402

ROOT = HERE.parents[2]
# Channel split (2026-12-24): these controls are bound to
# the predecessor channel's (Time And Ledger) frozen
# catalogue and its read-back titles below; the live
# docs/series-catalogue.json is Blueprint Error's and
# carries none of these rows.
_FULL_CAT = _json.loads(
    (ROOT / "docs" / "ledger" / "predecessor"
     / "series-catalogue.json")
    .read_text())
REAL_TITLES = {
    "QAsjhzQA2xg": "Why Did the Stock Market Crash "
                   "in 1929?",
    "gcM2E8cJEFk": "1835: America Paid Off Its "
                   "Entire Debt",
    "zhdK06sSFOU": "The Panic of 1907: One Man Saved "
                   "the Banks",
    "ZOTTpjmY1zM": "Why Did Jackson Kill America's "
                   "Central Bank?",
    "fbhjFAVhw3E": "The Crime of 1873: Killing the "
                   "Silver Dollar",
    "HiRxLd_L3ZE": "Wildcat Banks: Money Backed by "
                   "Nails",
    "Ol0WMG2Y6Dw": "The Gold Ship That Sank an "
                   "Economy (1857)",
    "2j0_ue391Xc": "America's First Crash: The Panic "
                   "of 1792",
    "hnH-hPPhCIE": "Why Did Nixon End the Gold "
                   "Standard in 1971?",
    "CwjC5YqtrvQ": "How Two Brothers Bought All the "
                   "Silver",
    "7QME_fMHDCY": "How J.P. Morgan Saved America's "
                   "Gold in 1895",
    "PSUJTDuzYAc": "Jekyll Island 1910: The Secret "
                   "Fed Meeting",
    "C-9568b9wqU": "Executive Order 6102: The Day "
                   "America Had to Hand Over Its Gold",
}
# The recorded-title control covers exactly the entries
# whose channel titles were read back and recorded above
# (E1-E13). Later published entries (E14 on) carry no
# recorded title here — inventing one would fake the
# read-back; their freshness is judged at publication
# verification against the live channel read-back
# (episode_state.catalogue_consistency_errors with
# channel_read_back; docs/RUNBOOK.md).
REAL_CAT = dict(_FULL_CAT)
REAL_CAT["published"] = [
    e for e in _FULL_CAT["published"]
    if e.get("video_id") in REAL_TITLES]
out = cc.compare_catalogue(REAL_CAT, list(REAL_TITLES),
                           uploaded_titles=REAL_TITLES)
expect("the real catalogue (E1-E13) passes against "
       "the channel's real titles",
       out["ok"] and not out["title_mismatches"],
       str(out["title_mismatches"]))

# ROUND 5 (2026-12-05) — the union form of the label
# check let an entry's TRUE aliases launder a
# fabricated topic: the topic and EVERY alias are now
# judged each on its own.
import copy as _copy  # noqa: E402

LAUNDERED = _copy.deepcopy(REAL_CAT)
LAUNDERED["published"][0]["topic"] = "The Gold Order"
out = cc.compare_catalogue(LAUNDERED, list(REAL_TITLES),
                           uploaded_titles=REAL_TITLES)
expect("round 5: a fabricated topic laundered by the "
       "entry's own true aliases is flagged, naming "
       "the topic",
       not out["ok"] and len(out["title_mismatches"]) == 1
       and out["title_mismatches"][0]["n"] == 1
       and out["title_mismatches"][0]["failed_names"]
       == ["The Gold Order"], str(out["title_mismatches"]))

FAB_ALIAS = _copy.deepcopy(REAL_CAT)
FAB_ALIAS["published"][0]["aliases"] = [
    "1929 Crash", "The Great Crash", "The Gold Order"]
out = cc.compare_catalogue(FAB_ALIAS, list(REAL_TITLES),
                           uploaded_titles=REAL_TITLES)
expect("round 5: a fabricated ALIAS under a true "
       "topic is flagged, naming only the alias",
       not out["ok"] and len(out["title_mismatches"]) == 1
       and out["title_mismatches"][0]["failed_names"]
       == ["The Gold Order"], str(out["title_mismatches"]))

# ROUND 7 (2026-12-05) — a bare-number label is not a
# name: '1929' planted as E1's topic passed on the
# shared year alone, because the number-link written
# for E7's paraphrased topic never required the name
# to carry a content token of its own. The rule read
# as 'the numbers match', not 'the name identifies
# the episode'.
YEAR_ONLY = _copy.deepcopy(REAL_CAT)
YEAR_ONLY["published"][0]["topic"] = "1929"
out = cc.compare_catalogue(YEAR_ONLY, list(REAL_TITLES),
                           uploaded_titles=REAL_TITLES)
expect("round 7: a bare-year topic label ('1929') is "
       "flagged, naming the label",
       not out["ok"] and len(out["title_mismatches"]) == 1
       and out["title_mismatches"][0]["failed_names"]
       == ["1929"], str(out["title_mismatches"]))

YEAR_ALIAS = _copy.deepcopy(REAL_CAT)
YEAR_ALIAS["published"][0]["aliases"] = ["1929"]
out = cc.compare_catalogue(YEAR_ALIAS, list(REAL_TITLES),
                           uploaded_titles=REAL_TITLES)
expect("round 7: a bare-year ALIAS under a true topic "
       "is flagged, naming the alias",
       not out["ok"] and len(out["title_mismatches"]) == 1
       and out["title_mismatches"][0]["failed_names"]
       == ["1929"], str(out["title_mismatches"]))

WRONG_YEAR = _copy.deepcopy(REAL_CAT)
WRONG_YEAR["published"][0]["topic"] = "The Crash of 1931"
out = cc.compare_catalogue(WRONG_YEAR, list(REAL_TITLES),
                           uploaded_titles=REAL_TITLES)
expect("round 7 control: a content-carrying name with "
       "the WRONG year still refuses",
       not out["ok"] and len(out["title_mismatches"]) == 1
       and out["title_mismatches"][0]["failed_names"]
       == ["The Crash of 1931"],
       str(out["title_mismatches"]))

E7_ENTRY = [e for e in REAL_CAT["published"]
            if e["n"] == 7][0]
expect("round 7 control: E7's topic 'Panic of 1857' "
       "still meets its paraphrasing title on the "
       "shared year (its own content token 'panic' "
       "carried)",
       cc._topic_matches_title(
           E7_ENTRY, REAL_TITLES[E7_ENTRY["video_id"]]))

# ROUND 8 (2026-12-05, re-attack 4) — the LINK rule:
# a name carrying its own content tokens linked on the
# year alone, and a name linked on marketing words.
# The number-link is gone from the name rule; question
# words are not content; E7's recorded-topic identity
# is restored at the entry level, and an APPENDED
# entry claiming an existing video gets no identity
# pass (its topic is not the recorded topic).
E1_TOKENS = set(cc._endcard_module().normalise(
    REAL_TITLES["QAsjhzQA2xg"]).split())
E4_TOKENS = set(cc._endcard_module().normalise(
    REAL_TITLES["ZOTTpjmY1zM"]).split())
expect("round 8: 'Silver Thursday, 1929' no longer "
       "links to E1's title on the year alone",
       not cc._name_matches_title(
           "Silver Thursday, 1929", E1_TOKENS))
expect("round 8: 'Wildcat Banking 1929' no longer "
       "links to E1's title on the year alone",
       not cc._name_matches_title(
           "Wildcat Banking 1929", E1_TOKENS))
expect("round 8: 'Why Did Silver Thursday Happen' "
       "no longer links on WHY/DID marketing words",
       not cc._name_matches_title(
           "Why Did Silver Thursday Happen", E4_TOKENS))

APPENDED = _copy.deepcopy(REAL_CAT)
APPENDED["published"].append(
    {"n": 14, "topic": "Black Friday, 1933",
     "aliases": [], "video_id": "C-9568b9wqU"})
TITLES_33 = dict(REAL_TITLES)
TITLES_33["C-9568b9wqU"] = "Executive Order 6102: " \
                           "The 1933 Gold Order"
out = cc.compare_catalogue(
    APPENDED, list(TITLES_33), uploaded_titles=TITLES_33)
expect("round 8: an appended 'Black Friday, 1933' "
       "entry over a 1933 title is flagged by name",
       not out["ok"]
       and any(m["topic"] == "Black Friday, 1933"
               and m["failed_names"]
               == ["Black Friday, 1933"]
               for m in out["title_mismatches"]),
       str(out["title_mismatches"]))

DUP_CLAIM = _copy.deepcopy(REAL_CAT)
DUP_CLAIM["published"].append(
    {"n": 14, "topic": "Silver Thursday, 1929",
     "aliases": [], "video_id": "QAsjhzQA2xg"})
out = cc.compare_catalogue(
    DUP_CLAIM, list(REAL_TITLES),
    uploaded_titles=REAL_TITLES)
expect("round 8: a duplicate entry claiming E1's "
       "video with another episode's name is flagged "
       "by name (no recorded-topic pass)",
       not out["ok"]
       and any(m["video_id"] == "QAsjhzQA2xg"
               and m["failed_names"]
               == ["Silver Thursday, 1929"]
               for m in out["title_mismatches"]),
       str(out["title_mismatches"]))

out = cc.compare_catalogue(REAL_CAT, list(REAL_TITLES),
                           uploaded_titles=REAL_TITLES)
expect("round 8 control: the real catalogue still "
       "compares clean",
       out["ok"], str(out))

print()
if FAILURES:
    print(f"{len(FAILURES)} expectation(s) FAILED")
    sys.exit(1)
print("all catalogue-check expectations hold")
