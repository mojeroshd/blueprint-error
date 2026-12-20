"""One hash-bound stage record per episode (owner decision, 2026-11-19).

The record (``episode-state.json``) lives with the episode's packet
or project state so it survives checkpoint/restore. Each stage
entry binds an artifact by SHA-256; an entry is valid only while
the artifact on disk still matches. The hard transitions verify
the previous stage before running:

    text_lock     requires comparison
    voice         requires text_lock
    full_render   requires scene_sample (enforced on the Studio side)
    final_package requires full_render

Gates check existence and integrity of evidence only, never
quality. Discovery walks up from a starting path. When no record
exists nearby, the gate fails closed (audit 2026-11-22, finding
2): the only inactive case left is a pre-system episode whose
directory carries an explicit legacy marker
(``legacy-no-record.json`` with the episode name and the reason
no record exists) — an unmarked absence is an error, never a
silent pass. Canonical form: the record without ``state_sha256``,
JSON with sorted keys, two-space indent, UTF-8, trailing newline;
``state_sha256`` is the SHA-256 of that encoding. Artifact paths
are relative to the record's directory and must stay inside it.

Chain binding (audit 2026-11-22, finding 4): every entry sealed
by this tooling carries ``sealed_on`` (the calendar date the
entry was actually sealed, distinct from the stage's own
``date``) and ``prev_digest`` (the SHA-256 of the previous
stage entry exactly as stored, or None for the first recorded
stage). Verification recomputes the chain for every entry that
carries ``sealed_on``; entries sealed before the mechanism
existed carry neither field and verify exactly as before.
A stage's ``date`` may not precede the previous stage's date
or lie in the future, so a preserved historical date on a
re-sealed entry is always exposed by its ``sealed_on``.

Byte source (audit 2026-11-22, E6 closure): a stage artifact
may be a large media file kept out of git (gitignored MP4s).
Such an entry may carry ``byte_source`` naming where the sealed
bytes live (a GitHub prerelease repo/tag/asset). The binding
intent is unchanged — whenever the bytes are present their hash
is checked — but an absent artifact with a recorded byte source
reports as ``in-release`` instead of a bare STALE, and gate
errors name the source to fetch the bytes from.

Stage rules (owner decision, 2026-11-20; era deletion
2026-12-11): a record created by this tooling carries the
top-level marker ``stage_rules`` and is *rules-bound*.
Sealing or verifying a stage of a rules-bound record fails
closed on the stage's hard rules (``docs/STAGE_RULES.md``)
under the one E19+ ruleset: machine-checkable rules are
read from the stage entry itself, production-line items
bind producer/read-back artifacts, and advisory judgement
rules are notes, never ticks. Zero attestation rules
block: an ``attestations`` line is refused if present
(``_attestation_coverage_errors``); closed packets are
hash-only and never re-judged, so no sealed record's
historical attestation form is re-read. A record without
the marker is judged by the same one ruleset when open
(era deletion, 2026-12-11); the shipped markerless
packets (E3/E4/E5) are closed and hash-only.

Waivers (owner decision, 2026-11-22): a check that names
an exceptions-register row (``docs/exceptions-register.json``;
the same rows are rendered for humans in
docs/STAGE_RULES.md) stands only when the row exists,
covers the same rule, and is unexpired on the entry's
applicability date; a structurally defective register
(an empty field, an unparseable expiry, a duplicated id,
or more than one renewal row for one rule+path) fails
every waiver claim. The register
path may be overridden with the ``EPISODE_STATE_EXCEPTIONS_REGISTER``
environment variable (the test suite uses fixture registers).

Cold review (owner decision, 2026-11-22): a full_render
entry must carry a structured ``cold_review`` record — {file_sha256, routes,
triage_ref} — proving a cold first-viewer review of the exact
delivered file ran before delivery to the owner: file_sha256 must
equal the entry's own recorded artifact hash (a re-render
invalidates the review), routes must list the independent routes that ran, and
triage_ref must reference the recorded triage of every
finding. (Era deletion family 3, 2026-12-11: the pre-E15
cutoffs are gone; every open entry is judged by the one
ruleset and closed packets are hash-only.)

Triage receipt (audit 2026-11-22, item H): the triage_ref must
resolve to a real file (relative to the record's directory, or
to the repository root) holding a structured triage — per-finding
verdicts, mechanically recognisable by its ACCEPTED / REJECTED
lines. An entry sealed by the current tooling (it carries
``sealed_on``) must also store ``triage_sha256``, the SHA-256 of
that exact file, inside cold_review. When a stage artifact is
itself a JSON manifest that declares the delivered media's hash,
file_sha256 must equal that media hash, not the manifest's own
(audit finding 6).

Stills review (owner decision, 2026-11-23; early-detection
layer): F8 is advisory at the seal for every open entry
(era deletion family 5); the producer check still
measures a structured
``stills_review`` record — {pack_ref, pack_sha256, routes,
triage_ref, muted_probe} — proving the stills pack (contact
sheets of every shot's probe stills, assembled by
tools/build_stills_pack.py) was cold-reviewed BEFORE the video
render: pack_sha256 must equal the SHA-256 of the pack file at
pack_ref (a changed shot list or still invalidates the pack),
routes list any independent route that ran, triage_ref follows the same
receipt rules as cold review, and muted_probe records one
reading per key-frame question ({questions, results:[{qid,
verdict, note?}]}), every mismatch carrying its triage note.
The stills review never replaces the cold review of the
rendered file (D13/F7); it moves discovery before the render.

Sample path (programme items (e)+(m), 2026-12-05): the
sample-stage web reviews above do not bind scene_sample
entries (era deletion family 4: no sample-path era) — across E13+E14 the sample-stage
web reviews produced zero accepted defects; everything
frame-changing came from the owner, the deterministic checks
or the factual sweeps. The sample stage's review is the
deterministic pre-cut checks, the D16 factual pass and the
owner's viewing of the finished film; web review is kept for
the final film only (F7 binds at full_render/final_package for every open entry; F8 advisory at seal), and record_stage refuses a review kit for a
scene_sample entry outright — the step is gone, not
optional. The D12 measurement consumes the
sample build's completion manifest (sample_windows.py is
the one window implementation the builder cuts by and this
seal recomputes from; build_samples.py publishes the set
atomically with the manifest last).

Factual review (root-fix batch 2, 2026-12-04; rule D16): the
cold-review skill's fresh-eyes factual viewer pass — an agent
that did not build the episode reads the finished sample
against the intent records (locked text, claim ledger, series
catalogue, production queue) and verifies every on-screen
date, figure, name and the EndCard promise — existed only as
skill prose, so nothing bound it to the stage record (the
prose-only sweep's row 3). A scene_sample entry must
carry a structured
``factual_review`` record — {file_sha256, routes, triage_ref}
— with the triage-resolution hash-binding mechanism: the
file hash must equal the delivered file's recorded hash, the
triage reference must resolve to the real structured triage
file, and entries sealed by the current tooling pin its
SHA-256 as ``triage_sha256``. (Era deletion family 4:
no factual-review era; closed packets hash-only.)

Text-lock evidence (audit 2026-11-22, findings 7/14): a
text_lock entry must bind
its evidence files in ``evidence`` — the independent review
sheet and the claim ledger, each by path and SHA-256, plus the
reviewer's identity — and verification checks those files exist
and still match. Rule X5 is additionally machine-checked at
verify time: every verbatim quotation in the narration must
appear in the packet's source-side corpus (sources/, transcripts/,
source-map.md, the claim ledger, the research brief — never the
review sheet or the comparison, which quote the script itself).

Date governance (شورا decision, 2026-11-24; audit rounds 5–8,
R5-#12/#29): rule applicability keys to an entry's FIRST seal —
the moment the entry was first recorded. Entries sealed by the
current tooling store ``sealed_on`` as a full UTC timestamp at
first recording; re-recording a stage preserves the original
value, so a re-seal never moves an entry's governance date. The
declared ``date`` is a data field checked against the seal: a
declared date more than 24 hours earlier than the first seal is
refused at record and verify time unless the entry names an
exceptions-register row recording the backfill
(``backfill_register``). The receipt chain itself is checked
for ORDER (first seals non-decreasing along the stage chain)
and hash-linkage. Git commit dates are NOT a verdict input
(v2.11, Class DATE — the C-F5 git cross-check is deleted): a
packet's verdict is the same in a fresh import, an
epoch-timestamp clone and a .git-removed export.
Era deletion (2026-12-11): the governance/grandfather
split is gone — every open entry keys applicability to
its first seal and faces the same checks (D6/D15 machine
rules, V1 journal binding, backfill refusal); closed
packets are hash-only and never re-judged.
"""
import csv
import io
import re
import hashlib
import json
import os
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from episode_slug import episode_number_of_slug as _shared_episode_number_of_slug  # noqa: E402

# Injectable clock (v2.12, item 2): every wall-clock read in this
# module goes through _now()/_today(). Production always reads
# the real clock — the CLI exposes no clock control, and a
# caller-chosen seal is exactly what C2 (Batch 15) closed. Tests
# pin time through _set_clock_for_tests so fixtures stop
# comparing hard-coded historical dates against the wall clock
# (the failure that kept CI step 1 red from 2026-11-28).
_clock_override = None


def _now():
    if _clock_override is not None:
        return _clock_override()
    return datetime.now(timezone.utc)


def _today():
    return _now().date()


def _set_clock_for_tests(fn):
    """Pin the module clock (test support only).

    fn() must return an aware datetime; pass None to restore
    the real clock. Returns the previous override."""
    global _clock_override
    prev = _clock_override
    _clock_override = fn
    return prev

SCHEMA = 'timeledger.episode-state.v1'
STATE_NAME = 'episode-state.json'
STAGES = ('topic', 'comparison', 'text_lock', 'voice', 'scene_sample',
          'full_render', 'final_package')
PREVIOUS = {'comparison': 'topic', 'text_lock': 'comparison',
            'voice': 'text_lock', 'scene_sample': 'voice',
            'full_render': 'scene_sample', 'final_package': 'full_render'}
# Every stage with a previous stage is an explicit transition
# target (scatter-audit Batch B): comparison and scene_sample
# were missing, so verify_previous could not be called before
# starting them through the CLI even though PREVIOUS named
# their gates. One source: TRANSITIONS is PREVIOUS's keys in
# stage order.
TRANSITIONS = tuple(s for s in STAGES if s in PREVIOUS)
MAX_WALK = 6

RULES_MARKER = 'stage-rules.v1'
REGISTER_ENV = 'EPISODE_STATE_EXCEPTIONS_REGISTER'
# The marker file that alone keeps a record-less episode's gates
# inactive (audit 2026-11-22, finding 2): a JSON object with the
# episode name and the reason no state record exists.
LEGACY_MARKER = 'legacy-no-record.json'
# A declared date more than this far before the first seal is a
# backfill and needs a register row (شورا decision, 2026-11-24).
BACKFILL_TOLERANCE = timedelta(hours=24)
# Round 8 (re-attack 4, G-NEW): the furthest a register
# waiver's expiry may reach beyond the day the waiver is
# USED. The register's own rows run about a quarter (W1–W4,
# written late November 2026, expire 2027-02-20/27); an
# expiry further out is a permanent waiver in disguise — a
# row expiring 2027-06-01 waived a stale_config block in
# December 2026. A D6 waiver whose expiry lies beyond
# today + this horizon is inert: it waives nothing.
WAIVER_HORIZON = timedelta(days=90)
D15_FLAT_CAP_PCT = 40.0


_SAMPLE_WINDOWS = None


def _sample_windows():
    """The shared sample-window implementation
    (sample_windows.py, beside this module) — the ONE
    window calculation the sample builder cuts by and the
    D12 seal recomputes from (programme items (e)+(m),
    2026-12-05). Loaded lazily through the same file-path
    pattern as _deliverable_spec and cached. The D12
    sample-shape constants below DERIVE from it, so the
    seal and the builder can never carry two copies of
    the numbers."""
    global _SAMPLE_WINDOWS
    if _SAMPLE_WINDOWS is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            'sample_windows',
            Path(__file__).resolve().parent
            / 'sample_windows.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _SAMPLE_WINDOWS = mod
    return _SAMPLE_WINDOWS


D12_SAMPLE_WIDTH = _sample_windows().SAMPLE_WIDTH
D12_SAMPLE_HEIGHT = _sample_windows().SAMPLE_HEIGHT
D12_SAMPLE_FPS = _sample_windows().SAMPLE_FPS
# The nominal total (three 20-second excerpts). Since
# 2026-12-06 the seal's expected total follows from the
# record's declared windows — the cue-snapped middle can
# run long (E15: 28.71 s, total 68.71 s) — and this
# constant is only the fallback for a record whose
# excerpts do not parse.
D12_SAMPLE_TOTAL_S = 60.0
D12_EXCERPT_S = _sample_windows().EXCERPT_S
COLD_REVIEW_STAGES = ('scene_sample', 'full_render')
COLD_REVIEW_RULES = {'scene_sample': 'D13', 'full_render': 'F7',
                     'final_package': 'F7'}
# Audit seals (owner order, 2026-12-10; findings 1 + 5a;
# era deletion family 5): the comparison seal
# machine-checks its typed transcript + comments
# artifacts (rule M1, see _comparison_evidence_errors)
# and the final_package seal machine-checks the F7 final
# cold-review evidence, as full_render already did —
# for every open entry; closed packets are hash-only.
# Comparison evidence floor (external verifier verdict,
# 2026-12-10, item 2): the E18 comparison seal passed on
# 1 of 5 selected competitors' transcripts + 6 comments
# in total — the audit-seal check demanded *a* typed
# transcript and *a* comments artifact, not coverage of
# the selected set. From this episode the floor is per
# selected competitor (see _comparison_floor_problems):
# every competitor the comparison entry names carries a
# typed, hash-bound transcript artifact or a recorded
# no-captions record, AND a comments artifact from the
# Era deletion family 6: the per-competitor floor binds
# every open entry; closed packets are hash-only.
# Gate-1 demand evidence (external verifier verdict,
# 2026-12-10, item 4; policy docs/DECISIONS.md 2026-12-10
# demand-evidence strengthening + docs/PRODUCTION-LINE.md):
# the demand policy was prose only — a topic could seal with
# no autocomplete / Trends / outlier artifact recorded. From
# the topic seal machine-checks the three typed,
# Era deletion family 6: T6 binds every open entry.
DEMAND_EVIDENCE_RULE = 'T6'
# Claim verification before text lock (owner rebuke,
# 2026-12-10; E18 B-3): the factual pass ran AFTER
# narration + scenes, so a wrong 1779 figure (narration
# "nearly as much again" vs ~$99M) forced re-lock,
# re-narration and re-render. X3 was attestation only.
# The text_lock seal machine-checks a
# completed claim-verification artifact bound to the
# locked narration bytes (rule X8, see
# _claim_verification_errors), or an exceptions-register
# Era deletion family 6: X8 binds every open entry.
CLAIM_VERIFICATION_RULE = 'X8'
# Production line (owner order, 2026-12-10): ONE explicit
# step-by-step line, docs/PRODUCTION-LINE.md; no stage
# advances until its checklist is ticked complete. Before
# this, ticking was attestation presence (declared, not
# evidenced) plus prose checklists (the former per-video checklist)
# no seal read — every episode found a new defect class
# downstream (E18: a wrong figure caught only after
# narration + scenes + render). Every
# stage entry carries line_checklist: exactly the items
# below for its stage, each either done with a hash-bound
# evidence artifact preserved in the packet, or waived on
# an exceptions-register row (rule 'LINE:<stage>:<item>').
# A missing, extra, unticked or unevidenced item refuses
# the seal — and because record/verify/previous-stage all
# run stage_rule_errors, an unticked stage also blocks
# Era deletion family 6: the line binds every open entry.
# Verification round-2 Batch 3 (2026-12-11): the
# enforced line carries ONLY items with a tool
# producer or read-back artifact. Judgement items
# with no producer (story_review, listening_check,
# seeding_shorts_plan)
# are advisory notes (LINE_ADVISORY_ITEMS), never
# ticks: an agent-authored receipt claiming a
# judgement was made is self-attestation, and no
# timeledger.line-* JSON is evidence any more.
LINE_CHECKLIST_ITEMS = {
    'topic': ('demand_evidence', 'catalogue_updated',
              'packaging', 'previous_distribution'),
    'comparison': ('competitor_transcripts_comments',
                   'content_gap', 'angle_hook',
                   'title', 'thumbnail'),
    'text_lock': ('claims_verified', 'quotes_verified'),
    'voice': ('narration_two_part', 'alignment_checked'),
    'scene_sample': ('images_licences', 'scenes_built',
                     'motion_checklist', 'director_pass',
                     'sample_built', 'factual_pass'),
    'full_render': ('render_complete', 'final_checks',
                    'cold_review'),
    'final_package': ('owner_viewing_approval',
                      'publish_scheduled', 'studio_order'),
}
LINE_ADVISORY_ITEMS = {
    'text_lock': ('story_review',),
    'voice': ('listening_check',),
    'final_package': ('seeding_shorts_plan', 'distribution_loop'),
}
# Distribution/packaging blocking (simplify round 3,
# 2026-12-12): from Episode 21 the topic seal refuses
# without packaging (title+thumbnail+hook, before
# research) and the previous episode's distribution
# record (48h metrics or a dated not-yet-48h waiver,
# plus Shorts/seeding recorded). Episodes through E20
# are grandfathered: E20 was already in production
# when the rule landed, and sealed topic entries are
# never re-judged retroactively. An unknown episode
# number (fixtures without a slug) keeps the legacy
# item set; a real record always carries its slug.
TOPIC_DISTRIBUTION_FROM_EPISODE = 21
LEGACY_TOPIC_ITEMS = ('demand_evidence',
                      'catalogue_updated')
# Motion + director blocking (owner, 2026-12-13/14): from
# Episode 21 the scene_sample seal refuses without the
# motion_checklist and director_pass ticks — animated SVG/data-viz reuse,
# no decorative-stock dominance. The tick's evidence is
# shotlist.json itself; the seal recomputes the same
# floors validate_shotlist.check_motion_checklist
# enforces (>=6 and >=15% motion/data-viz shots,
# KineticStatement <=40%, never 4 in a row) from the
# bound shotlist's templates, so ticking over a
# decorative shotlist refuses. Episodes through E20
# (and unknown-episode fixtures) keep the legacy set;
# a real packet slug without eNN refuses earlier.
MOTION_CHECKLIST_FROM_EPISODE = 21
LEGACY_SCENE_SAMPLE_ITEMS = ('images_licences',
                             'scenes_built',
                             'sample_built',
                             'factual_pass')
MOTION_TEMPLATES = frozenset({
    'MoneyFlow2', 'AnimatedLineChart', 'MapShot',
    'UnitGrid2', 'ShareDonut2', 'TimelineChart2',
    'WaterfallChart2', 'SlopeChart2', 'DualLineChart2',
    'TimeBreakdown2', 'AreaCompare', 'LineChart'})


def line_items_for(stage, ep_num):
    if stage == 'topic' and (
            ep_num is None
            or ep_num < TOPIC_DISTRIBUTION_FROM_EPISODE):
        return LEGACY_TOPIC_ITEMS
    if stage == 'scene_sample' and (
            ep_num is None
            or ep_num < MOTION_CHECKLIST_FROM_EPISODE):
        return LEGACY_SCENE_SAMPLE_ITEMS
    return LINE_CHECKLIST_ITEMS.get(stage, ())


LINE_ADVISORY_REASONS = {
    'story_review': 'story-craft review is judgement; '
                    'no producer verdict exists to bind',
    'listening_check': 'listening is a human/agent '
                       'judgement; alignment is the '
                       'enforced machine evidence',
    'seeding_shorts_plan': 'seeding/Shorts scheduling '
                           'is conditional channel '
                           'work with no per-episode '
                           'producer at seal time',
    'distribution_loop': 'Shorts + seeding + 48h metrics '
                         'row is recorded after '
                         'publication; from Episode 21 '
                         'it blocks the NEXT topic seal '
                         '(previous_distribution), never '
                         'this episode\'s release',
}

# The zoom-framing / EndCard root-fix bindings (gate repair
# E6, 2026-12-04) are MANDATORY for every open scene_sample
# entry (era deletion family 4): both layer verdicts present
# and PASS, both receipt-tool hashes present and current,
# and the endcard section's catalogue_sha256 equal to the
# canonical catalogue's (E3).
STILLS_REVIEW_STAGES = ('scene_sample', 'full_render')
STILLS_REVIEW_RULES = {'scene_sample': 'D14', 'full_render': 'F8'}
FACTUAL_REVIEW_RULE = 'D16'
STILLS_PROBE_VERDICTS = ('match', 'mismatch')
# Machine-checked hard rules per stage (docs/STAGE_RULES.md ids).
# D6/D15 joined scene_sample's machine set in the post-E8
# fix build (شورا decision, 2026-11-24); D12 joined in
# v2.12 item 6 (remainder) as a measured rule (see
# _d12_machine_errors). Era deletion family 3: all three
# bind every open entry.
MACHINE_RULES = {'topic': ('T6',),
                 'text_lock': ('X8',),
                 'voice': ('V1',),
                 'scene_sample': ('D6', 'D12', 'D13', 'D14',
                                  'D15', 'D16'),
                 'full_render': ('F7', 'F8', 'F9')}
# The determinism gate (programme item (g), lib-2.17; rule
# F9): the join's normalised determinism spot-check blocks
# in render_chunks for every open record (era deletion
# family 4) and is advisory at the seal (family 5).
# Attested hard rules per stage: every other hard rule of the stage.
# This table mirrors docs/STAGE_RULES.md exactly; the episode-state
# tests parse the document and fail if the two drift apart.
ATTESTATION_RULES = {
    'topic': ('T1', 'T2', 'T3', 'T4', 'T5'),
    'comparison': ('M1', 'M2', 'M3'),
    'text_lock': ('X1', 'X2', 'X3', 'X4', 'X5', 'X6', 'X7'),
    'voice': ('V2', 'V3', 'V4', 'V5', 'V6', 'V7'),
    'scene_sample': ('D1', 'D2', 'D3', 'D4', 'D5', 'D7', 'D8',
                     'D9', 'D10', 'D11'),
    'full_render': ('F1', 'F2', 'F3', 'F4', 'F5', 'F6'),
    'final_package': ('P1', 'P2', 'P3', 'P4', 'P5', 'P6', 'P7'),
}
# Attestation deletions: rules whose fact a machine
# check or producer artifact enforces carry no
# attestation line for any open entry — not demanded,
# refused if present. Closed packets are hash-only.
CONVERTED_ATTESTATION_RULES = {
    'comparison': ('M1', 'M3'),
    'text_lock': (),
    'full_render': ('F1',),
    'final_package': ('P1', 'P2', 'P3', 'P7'),
}


# Attestation deletion for every open entry: a rule
# whose fact a producer / line artifact carries is
# line-covered; every other former attestation rule
# is ADVISORY — judgement with no tool producer,
# recorded as a note, never a blocking tick. Zero
# [attestation] rules block: the attestation line is
# not demanded and is refused if present, for
# line-covered and advisory rules alike. The three
# sets (converted / line-covered / advisory)
# partition ATTESTATION_RULES exactly; the docs tests
# pin STAGE_RULES [machine]/[line]/[advisory] tags
# against them.
LINE_COVERED_ATTESTATION_RULES = {
    # T2 claim ledger -> X8 ledger binding; T5
    # catalogue -> catalogue_updated catalogue
    # snapshot.
    'topic': ('T2', 'T5'),
    'comparison': (),
    # X3 claim mapping -> X8; X5/X7 quotes ->
    # quotes_verified quotes_plan + quote gates.
    'text_lock': ('X3', 'X5', 'X7'),
    # V2/V3 voice/style/route + V4 one-part plan ->
    # narration_two_part tts-journal DISPATCH row
    # (model/voice/style exact, one main take);
    # V7 alignment -> alignment_checked sealed
    # narration-alignment artifact.
    'voice': ('V2', 'V3', 'V4', 'V7'),
    # D4 licences -> images_licences pool.json;
    # D9 EndCard next question -> scenes_built
    # preflight endcard layer.
    'scene_sample': ('D4', 'D9'),
    # F2/F3 render route/chunks -> render_complete
    # full-render record + run record; F6 moving
    # review -> cold_review triage (F7).
    'full_render': ('F2', 'F3', 'F6'),
    # P4 titles/thumbnails/Studio -> title +
    # thumbnail file + studio_order API
    # read-back; P5 final checks + cold pass ->
    # final_checks run record + cold_review +
    # owner_viewing_approval.
    'final_package': ('P4', 'P5'),
}
ADVISORY_ATTESTATION_RULES = {
    'topic': ('T1', 'T3', 'T4'),
    'comparison': ('M2',),
    'text_lock': ('X1', 'X2', 'X4', 'X6'),
    'voice': ('V5', 'V6'),
    'scene_sample': ('D1', 'D2', 'D3', 'D5', 'D7',
                     'D8', 'D10', 'D11'),
    'full_render': ('F4', 'F5'),
    'final_package': ('P6',),
}
ADVISORY_ATTESTATION_REASONS = {
    'T1': 'topic quality/US-connection centrality is '
          'human judgement no producer records',
    'T3': 'input-origin labelling across all inputs; '
          'only competitor transcripts bind origin '
          'today (M1), the rest is judgement',
    'T4': 'entity-name fidelity/conflict gaps are '
          'research judgement, no producer field',
    'M2': 'comparison-as-content (content_gap) is '
          'judgement; transcripts/comments bind (M1)',
    'X1': 'story-craft review sheet is judgement '
          '(story_review advisory note)',
    'X2': 'fixing story-review FAILs is judgement '
          'with no producer verdict',
    'X4': 'duration plan binding has no producer; '
          'the locked script and take are the facts',
    'X6': 'story-format section shares have no '
          'producer or line item',
    'V5': 'listening check is judgement '
          '(listening_check advisory note); '
          'alignment binds mechanically',
    'V6': 'per-part repair judgement is human; '
          'the repair-log binding is machine-checked '
          'when repairs occurred, the proof is not',
    'D1': 'hero-moment craft is design judgement',
    'D2': 'series motif craft judgement, no '
          'producer field proves it',
    'D3': 'map-flow treatment is design judgement',
    'D5': 'on-screen credit/AI-image rules are '
          'per-shot judgements pool.json does not '
          'carry',
    'D7': 'highlight/typography placement is judged '
          'on frames, no line producer records it',
    'D8': 'one-job-per-scene is design judgement',
    'D10': 'music covering the film: the music-bed '
           'check is advisory in the registry and '
           'no seal producer measures the bed span',
    'D11': 'cold-open/motion quality is design '
           'judgement',
    'F4': 'no-re-encode/determinism: F9 is advisory, '
          'so no blocking producer carries it',
    'F5': 'check-list governance under the lean '
          'contract has no per-episode producer',
    'P6': 'packs/releases are conditional work with '
          'no per-episode producer',
}




def _digest(b):
    return hashlib.sha256(b).hexdigest()


def _encode(d):
    return (json.dumps(d, sort_keys=True, ensure_ascii=False, indent=2,
                        allow_nan=False) + '\n').encode()


def _seal(record):
    return _digest(_encode({k: v for k, v in record.items()
                             if k != 'state_sha256'}))


def _entry_digest(entry):
    """The chain digest of one stage entry exactly as stored."""
    return _digest(_encode(entry))


def _chain_errors(record):
    """Predecessor-digest violations across the recorded chain.

    Only entries carrying ``sealed_on`` are chain-bound (they were
    sealed by tooling that writes ``prev_digest``); older entries
    are skipped over, so a new entry chains to the last entry
    actually recorded before it, whatever its age.
    """
    errors = []
    stages = record.get('stages', {})
    prev_entry = None
    for stage in STAGES:
        entry = stages.get(stage)
        if not isinstance(entry, dict):
            continue
        if 'sealed_on' in entry:
            want = (_entry_digest(prev_entry)
                    if prev_entry is not None else None)
            if entry.get('prev_digest') != want:
                errors.append(
                    "stage '" + stage + "' breaks the record chain: its "
                    'prev_digest does not match the preceding stage entry '
                    'as stored (audit 2026-11-22, finding 4)')
        prev_entry = entry
    return errors


def _date_errors(record):
    """Stage-date violations across the sealed chain (verify side).

    record_stage refuses a future or non-monotone stage date when
    an entry is written (audit 2026-11-22, finding 5); this is the
    same discipline read back at verify time, so a record forged
    by hand — re-sealed and re-chained, both unkeyed — cannot carry
    a date the writer would have refused. Only sealed entries are
    bound (the population _chain_errors binds); unsealed legacy
    entries are untouched.
    """
    errors = []
    stages = record.get('stages', {})
    prev_stage, prev_date = None, None
    for stage in STAGES:
        entry = stages.get(stage)
        if not isinstance(entry, dict) or 'sealed_on' not in entry:
            continue
        parsed = _parse_date(entry.get('date'))
        if parsed is None:
            continue
        if parsed > _today():
            errors.append(
                "stage '" + stage + "' date " + str(entry.get('date')) +
                ' is in the future — stage dates are never future '
                '(audit 2026-11-22, finding 5)')
        if prev_date is not None and parsed < prev_date:
            errors.append(
                "stage '" + stage + "' date " + str(entry.get('date')) +
                " precedes the previous sealed stage '" + prev_stage +
                "' date " + str(stages[prev_stage].get('date')) +
                ' — stage dates are monotone (audit 2026-11-22, '
                'finding 5)')
        prev_stage, prev_date = stage, parsed
    return errors


def _byte_source_note(entry):
    """A human pointer to the sealed bytes of an absent artifact."""
    src = entry.get('byte_source') if isinstance(entry, dict) else None
    if not isinstance(src, dict):
        return ''
    parts = [str(src.get(k)) for k in ('repo', 'tag', 'asset')
             if src.get(k)]
    return ('; the sealed bytes are recorded as byte_source (' +
            ', '.join(parts) + ') — fetch them there to verify')


def _json_media(base, entry):
    """Media declared by a JSON stage artifact, if any.

    Returns (media_sha256, media_relpath_or_None) when the artifact
    is a JSON manifest declaring the delivered media's hash (a
    top-level ``file_sha256``/``media_sha256``, or a ``deliverable``
    object's ``sha256``), else (None, None).
    """
    rel = entry.get('artifact') if isinstance(entry, dict) else None
    if not isinstance(rel, str) or not rel.endswith('.json'):
        return None, None
    try:
        data = json.loads(_artifact_path(base, rel).read_text(
            encoding='utf-8'))
    except (OSError, ValueError):
        return None, None
    if not isinstance(data, dict):
        return None, None
    media = data.get('file_sha256') or data.get('media_sha256')
    media_file = data.get('media_file') or data.get('file')
    if media is None and isinstance(data.get('deliverable'), dict):
        media = data['deliverable'].get('sha256')
        media_file = data['deliverable'].get('file') or media_file
    if not isinstance(media, str):
        return None, None
    return media, media_file if isinstance(media_file, str) else None


def load(path):
    path = Path(path)
    if not path.is_file() or path.is_symlink():
        raise ValueError('Episode state record missing or unsafe: ' + str(path))
    try:
        record = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise ValueError('Episode state record unreadable: ' + str(path) + ': ' + str(exc))
    if not isinstance(record, dict) or record.get('schema') != SCHEMA:
        raise ValueError('Unknown episode state schema: ' + str(path))
    if record.get('state_sha256') != _seal(record):
        raise ValueError('Episode state record has been altered since it was sealed: ' + str(path))
    return record


def _artifact_path(base, rel):
    if not isinstance(rel, str) or not rel.strip():
        # Audit 2026-12-11: a missing artifact name crashed
        # with TypeError instead of refusing.
        raise ValueError(
            'Stage artifact path is missing or not a '
            'packet-relative name: ' + repr(rel))
    if Path(rel).is_absolute():
        # v2.12 item 6 (root fix; شورا Decision 1, 2026-12-02):
        # an absolute rel discards the base in (Path(base) /
        # rel), so a binding written on the sealing machine
        # resolved there and failed on every other machine —
        # seal-time and CI verdicts diverged by environment
        # (the E12 voice defect). Bindings are packet-relative,
        # full stop: an absolute rel is refused wherever it
        # points, including inside the base itself.
        raise ValueError(
            'Stage artifact path is absolute, not '
            'packet-relative: ' + rel)
    p = (Path(base) / rel).resolve()
    if not p.is_relative_to(Path(base).resolve()):
        raise ValueError('Stage artifact escapes the episode directory: ' + str(rel))
    return p


def stage_valid(record, base, stage):
    entry = record.get('stages', {}).get(stage)
    if not entry:
        return False
    p = _artifact_path(base, entry['artifact'])
    return p.is_file() and _digest(p.read_bytes()) == entry['sha256']



_BINDING_PATH_KEYS = ('artifact', 'repair_log', 'triage_ref',
                      'pack_ref', 'file', 'path')


def _absolute_binding_paths(structure, where=''):
    """Dotted locations of absolute-path binding values inside
    a caller-supplied record structure (v2.12 item 6, root fix).

    Bindings name packet files, so every path-shaped value in
    a checks / review structure must be packet-relative. The
    scan keys on the binding field names the record format
    uses ('artifact', 'repair_log', '*_ref', 'file', 'path'),
    so free-text values are never mistaken for paths."""
    found = []
    if isinstance(structure, dict):
        for key, value in structure.items():
            here = where + '.' + str(key) if where else str(key)
            if isinstance(value, str) \
                    and (key in _BINDING_PATH_KEYS
                         or str(key).endswith('_ref')
                         or str(key).endswith('_path')) \
                    and Path(value).is_absolute():
                found.append(here + ' = ' + value)
            else:
                found.extend(_absolute_binding_paths(value, here))
    elif isinstance(structure, list):
        for i, value in enumerate(structure):
            found.extend(_absolute_binding_paths(
                value, where + '[' + str(i) + ']'))
    return found


def _parse_date(value):
    # Round 7 (re-attack NV-1/NV-2): a date VALUE is a
    # date however it arrives — a datetime.date /
    # datetime.datetime instance carries the same day
    # as its ISO string, and reading it as undatable
    # made every era test downstream judge a phantom
    # absence (the record_stage marking era read its
    # date through a name that resolved to this
    # module's imported `date` class and so detected
    # no era at all for identity-less records).
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _today_utc():
    return datetime.now(timezone.utc).date()


def _series_catalogue():
    path = (Path(__file__).resolve().parents[4]
            / 'docs' / 'series-catalogue.json')
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


# Red-team round 2026-12-11: shared shape helpers.
_VIDEO_ID_RE = re.compile(r'^[A-Za-z0-9_-]{11}$')

# Explicit cross-domain redirect allowances for source
# provenance: registrable domain -> allowed final
# registrable domains. Empty today: a fetch that lands
# on another registrable domain refuses until the pair
# is named here with its reason (docs/DECISIONS.md).
_SOURCE_REDIRECT_ALLOWLIST = {}

_MULTI_LABEL_SUFFIXES = frozenset({
    'co.uk', 'org.uk', 'ac.uk', 'gov.uk', 'co.jp',
    'com.au', 'net.au', 'org.au', 'gov.au', 'edu.au',
    'co.nz', 'com.br', 'co.in', 'com.mx', 'co.za',
    # Red-team round 2: shared-hosting / private suffixes
    # collapsed distinct tenants into one registrable
    # domain (loc-gov.github.io -> attacker.github.io).
    'github.io', 'gitlab.io', 'amazonaws.com',
    's3.amazonaws.com', 'appspot.com', 'herokuapp.com',
    'netlify.app', 'vercel.app', 'pages.dev',
    'workers.dev', 'firebaseapp.com', 'web.app',
    'azurewebsites.net', 'cloudfront.net',
    'blogspot.com', 'wordpress.com'})
# Generic ccTLD second-level suffixes (com.cn, gov.au,
# co.kr, ...): a two-letter final label preceded by one
# of these is a public suffix, offline, no PSL fetch.
_CCTLD_SECOND_LEVEL = frozenset({
    'com', 'net', 'org', 'gov', 'edu', 'ac', 'co',
    'or', 'ne', 'go', 'ed', 'mil', 'sch', 'k12'})


def _registrable_domain(url):
    """Registrable domain of an http(s) URL, or None."""
    if not isinstance(url, str):
        return None
    m = re.match(r'https?://([^/?#]+)', url.strip(),
                 re.IGNORECASE)
    if not m:
        return None
    host = m.group(1).rsplit('@', 1)[-1]
    host = host.split(':', 1)[0].strip('.').lower()
    # Red-team round 2: a Cyrillic lookalike in BOTH url
    # and final_url agreed with itself and passed. Hosts
    # must be plain ASCII LDH labels (punycode xn-- is
    # ASCII and judged as its own domain).
    if not host.isascii():
        return None
    labels = [p for p in host.split('.') if p]
    if len(labels) < 2 or not all(
            re.fullmatch(r'[a-z0-9](?:[a-z0-9-]*[a-z0-9])?',
                         p) for p in labels):
        return None
    for width in (3, 2):
        if len(labels) > width and '.'.join(
                labels[-width:]) in _MULTI_LABEL_SUFFIXES:
            return '.'.join(labels[-(width + 1):])
    if len(labels) >= 3 and len(labels[-1]) == 2 \
            and labels[-2] in _CCTLD_SECOND_LEVEL:
        return '.'.join(labels[-3:])
    return '.'.join(labels[-2:])



def _parse_moment_strict(value):
    """Aware datetime from an ISO timestamp string with an
    explicit timezone, or None. Red-team round 2: naive
    timestamps and local-calendar-date comparison let
    timezone-shifted fetched_at/publish_at cross bounds
    they were outside in UTC. Callers compare the UTC
    instant, never .date() in the written offset."""
    if not isinstance(value, str) or 'T' not in value:
        return None
    try:
        moment = datetime.fromisoformat(
            value.strip().replace('Z', '+00:00'))
    except ValueError:
        return None
    if moment.tzinfo is None:
        return None
    return moment.astimezone(timezone.utc)


def _first_seal(entry):
    """An entry's first-seal moment, or None.

    Returns (moment, is_timestamp): ``sealed_on`` written by the
    current tooling is a full UTC timestamp; legacy seals are
    date-only and read as midnight at the start of that date.
    An unparseable seal yields (None, False) — callers fail
    closed where the seal governs.
    """
    raw = entry.get('sealed_on') if isinstance(entry, dict) else None
    if not isinstance(raw, str) or not raw.strip():
        return None, False
    text = raw.strip()
    try:
        moment = datetime.fromisoformat(text.replace('Z', '+00:00'))
    except ValueError:
        return None, False
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment, ('T' in text)


def _applicability_date(entry):
    """The date rule applicability keys to for `entry`:
    its first seal, falling back to the declared date
    when no seal parses (era deletion, 2026-12-11 —
    the governance/grandfather split is gone; every
    open entry is judged by the one ruleset, closed
    packets hash-only)."""
    moment, _is_timestamp = _first_seal(entry)
    if moment is not None:
        return moment.date()
    return _parse_date(entry.get('date'))

def _backfill_errors(stage, entry, record_path=None):
    """The declared-date-vs-first-seal check.

    A declared date more than 24 hours earlier than the first
    seal is a backfill: refused unless the entry names an
    exceptions-register row recording it in
    ``backfill_register`` (the row must exist and be unexpired
    on the seal date).

    v2.11 Batch 17 (B17-2a): the row's applicability — rule,
    record path, stage scope, expiry — is judged by the one
    authority, _applicable_rows; the backfill check previously
    verified existence and expiry only, so one eternal
    cross-episode row excused any backfill (red-team Opus
    F1/F2, executed).
    """
    moment, _ts = _first_seal(entry)
    declared = _parse_date(entry.get('date'))
    if moment is None or declared is None:
        # v2.11 (Class M1, F-04): a governed entry whose dates
        # cannot be parsed gives the backfill check nothing to
        # run on — that is INCOMPLETE, not a pass. (An
        # unparseable date elsewhere already fails closed; here
        # the check itself must say so.)
        cr = _check_runner()
        if declared is None:
            return [cr.incomplete_marker(
                "stage '" + stage + "' declared date "
                + repr(entry.get('date')) + ' is unparseable, '
                'so the backfill check could not run '
                '(v2.11, Class M1, F-04)')]
        return [cr.incomplete_marker(
            "stage '" + stage + "' carries no first-seal "
            'timestamp, so the backfill check could not run '
            '(v2.11, Class M1, F-04)')]
    # The declared date is a day, not an instant: measure from
    # the END of that day, so a declared date one day before the
    # seal is always inside the tolerance and two days before is
    # always a backfill.
    declared_moment = datetime(declared.year, declared.month,
                               declared.day, tzinfo=timezone.utc) \
        + timedelta(hours=24)
    if moment - declared_moment <= BACKFILL_TOLERANCE:
        return []
    wid = entry.get('backfill_register')
    label = ("stage '" + stage + "' date " + str(entry.get('date')) +
             ' is more than 24 hours earlier than its first seal ' +
             str(entry.get('sealed_on')) + ' — a backfilled date is '
             'refused unless a row of the exceptions register '
             'records the backfill (شورا decision, 2026-11-24)')
    if not isinstance(wid, str) or not wid.strip():
        return [label + "; the entry names no row in "
                "'backfill_register'"]
    row, problems, errors = _applicable_rows(
        wid, 'BACKFILL', record_path, stage, moment.date())
    if errors:
        return [label + '; the exceptions register is defective: ' +
                '; '.join(errors)]
    if row is None:
        return [label + '; register row ' + wid +
                ' does not exist in the exceptions register']
    if 'rule' in problems:
        return [label + '; register row ' + wid + ' covers rule ' +
                str(row.get('rule')) + ', not BACKFILL']
    if 'no_record_path' in problems:
        return [label + '; register row ' + wid + ' cannot be '
                "verified without the record's path — a backfill "
                'claim checked without a record path fails '
                'closed (v2.11 Batch 17, B17-2)']
    row_path, row_stage = _row_path_stage(row.get('path'))
    if 'stage' in problems:
        return [label + '; register row ' + wid + ' is scoped '
                'to the ' + str(row_stage) + ' stage only, not ' +
                stage + ' (v2.11 Batch 17, B17-2)']
    if 'path' in problems:
        return [label + '; register row ' + wid + ' names ' +
                row_path + ', not this record (' +
                str(_record_relpath(record_path)) +
                ') — a register row excuses only the record it '
                'names (v2.11 Batch 17, B17-2)']
    if 'expiry' in problems:
        return [label + '; register row ' + wid + ' expired ' +
                str(row.get('expires')) + ', before the first seal']
    return []


def _receipt_chain_errors(record):
    """Receipt-chain order consistency (v2.11, Class DATE).

    This replaces the deleted C-F5 git cross-check. Git commit
    dates were a verdict input until this batch: a packet
    imported into a fresh repository (every commit younger
    than the seals it carries — the history-rewritten shape)
    failed seals that were honestly made, and an exported
    packet's verdict depended on the clone it sat in. Git is
    not a clock the seal answers to. C-F5's question — was
    this seal backfilled? — is asked of the receipt chain
    instead: the chain is trusted for ORDER and hash-linkage
    ONLY (hash-linkage is _chain_errors), never for
    timestamps as wall-clock truth.

    The order check: first seals must be non-decreasing along
    the stage order among chain-bound entries (entries
    carrying ``sealed_on``), compared at the granularity the
    seals carry — a date-only seal compares as its date, a
    timestamp as its instant. A later stage sealed before an
    earlier one is a chain the writer could not have produced.
    """
    errors = []
    stages = record.get('stages', {})
    if not isinstance(stages, dict):
        return errors
    prev_stage, prev_moment, prev_ts = None, None, False
    for stage in STAGES:
        entry = stages.get(stage)
        if not isinstance(entry, dict) or 'sealed_on' not in entry:
            continue
        moment, is_ts = _first_seal(entry)
        if moment is None:
            continue
        if prev_moment is not None:
            if prev_ts and is_ts:
                out_of_order = moment < prev_moment
            else:
                out_of_order = moment.date() < prev_moment.date()
            if out_of_order:
                errors.append(
                    "stage '" + stage + "' breaks the receipt "
                    'chain order: its first seal '
                    + str(entry.get('sealed_on')) + ' precedes '
                    "stage '" + prev_stage + "' first seal "
                    + str(stages[prev_stage].get('sealed_on'))
                    + ' — first seals are non-decreasing along '
                    'the stage chain; the chain is trusted for '
                    'order and hash-linkage only, never for '
                    'timestamps (v2.11, Class DATE)')
        prev_stage, prev_moment, prev_ts = stage, moment, is_ts
    return errors


TEST_SENTINEL_ENV = 'EPISODE_STATE_TEST_SENTINEL'


def _register_path():
    # v2.9 (harvest-7 audit-5 C-F7): the environment override
    # silently swapped the waiver register — a foreign
    # register waived D15 at a flat 77% with no record of
    # which register was used. The override is honoured ONLY
    # with the test sentinel also set (the test suites'
    # fixture registers), and _seal_diff records the register
    # path + hash that governed each seal.
    override = os.environ.get(REGISTER_ENV)
    if override and os.environ.get(TEST_SENTINEL_ENV):
        return Path(override)
    return (Path(__file__).resolve().parents[4] / 'docs'
            / 'exceptions-register.json')


def _load_register():
    """The exceptions register, structurally validated.

    Returns (rows_by_id, errors). The register is a gate file: a
    malformed row must fail closed, never silently weaken a
    waiver check, so every structural defect is an error.
    """
    path = _register_path()
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        return None, ['the exceptions register is unreadable: ' +
                      str(path) + ': ' + str(exc)]
    rows = data.get('exceptions') if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return None, ['the exceptions register holds no exceptions list: ' +
                      str(path)]
    errors = []
    by_id = {}
    groups = {}
    for row in rows:
        if not isinstance(row, dict):
            errors.append('exceptions register row is not an object: ' +
                          json.dumps(row, ensure_ascii=False, sort_keys=True))
            continue
        rid = row.get('id')
        label = rid if isinstance(rid, str) and rid else '<no id>'
        for field in ('id', 'rule', 'path', 'reason', 'owner'):
            value = row.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append('exceptions register row ' + label +
                              ' has an empty ' + field +
                              ' (no owner, no waiver)')
        if _parse_date(row.get('expires')) is None:
            errors.append('exceptions register row ' + label +
                          ' has a missing or unparseable expires' +
                          ' (no expiry, no waiver)')
        if isinstance(rid, str) and rid:
            if rid in by_id:
                errors.append('exceptions register id ' + rid +
                              ' is duplicated')
            by_id[rid] = row
        key = (row.get('rule'), row.get('path'))
        groups[key] = groups.get(key, 0) + 1
    for (rule, path), count in sorted(groups.items(), key=str):
        if count > 2:
            errors.append(
                'exceptions register holds ' + str(count) + ' rows for rule ' +
                str(rule) + ' at ' + str(path) + '; at most one renewal row ' +
                'per (rule, path) — fix the underlying item instead')
    return by_id, errors


def _record_relpath(record_path):
    """The record's path relative to the repository root, or None.

    The register's rows name records by their repository-relative
    path; the root is where the register itself lives
    (<root>/docs/exceptions-register.json).
    """
    if record_path is None:
        return None
    root = _register_path().resolve().parents[1]
    try:
        return Path(record_path).resolve().relative_to(root).as_posix()
    except ValueError:
        return None


# ------------------------------------------------------------------
# Closed packets (architecture-audit synthesis, 2026-12-03;
# migration step 2; docs/DECISIONS.md). A published episode's
# packet is CLOSED: its stages are verified against their
# recorded artifact hashes ONLY — never re-judged against the
# gate code on disk today. Before this change, any edit to a
# gate tool re-opened every sealed packet (the D6 staleness
# wall: E11/E12 scene_sample BLOCKED after the lab-fix Stage 1
# edit to still_preflight.py — CI red with no defect in either
# film), and each such edit demanded a new waiver row to keep
# history true (the register's W5/W7 staleness rows, retired
# with this change). Tool evolution now triggers regression
# tests for current production, not waivers for closed
# packets.
#
# The closed set is named in docs/ledger/closed-packets.json:
# a plain list of repository-relative record paths, extended
# when a packet closes. A record not listed is OPEN and keeps
# the full check set. Absence of the list means nothing is
# closed (the pre-migration behaviour); a malformed list is a
# structural error that fails every check loudly rather than
# silently changing any verdict.
#
# Batch 4 (2026-12-11): listing a packet is not proof. The
# real list is validated on every read
# (closed_packet_proof_errors): each entry must be an
# episode packet record whose seal chain verifies (record
# seal hash, predecessor chain, receipt-chain order) AND
# whose episode carries a publication record in
# docs/series-catalogue.json (published with a video_id, or
# scheduled with a video_id AND a publish_at read-back —
# audit 2026-12-11: scheduled+publish_date alone let a
# hand-written fake packet close hash-only, so a bare date
# is no longer proof; E16/E17/E18 closed while scheduled
# and carry their video_id/publish_at in the catalogue).
# From episode 19 closure additionally requires every
# stage sealed and the final_package production-line
# checklist ticked complete with its evidence preserved.
# An in-production or unrecorded episode, a
# missing/tampered record, or a path outside the packet
# shape fails every check loudly; hand-editing the list
# alone closes nothing. The test-sentinel override list is
# exempt from proof (fixture copies are not episodes); it
# is honoured only with the sentinel, never in production.
# ------------------------------------------------------------------

CLOSED_PACKETS_ENV = 'EPISODE_STATE_CLOSED_PACKETS'


def _closed_packets_path():
    # Same override discipline as the exceptions register
    # (v2.9, C-F7): the environment override is honoured ONLY
    # with the test sentinel set, so a stray variable can
    # never re-scope which packets are closed in production.
    override = os.environ.get(CLOSED_PACKETS_ENV)
    if override and os.environ.get(TEST_SENTINEL_ENV):
        return Path(override)
    return (Path(__file__).resolve().parents[4] / 'docs'
            / 'ledger' / 'closed-packets.json')


_CLOSED_PACKET_RE = re.compile(
    r'^docs/ledger/task/e(\d+)-[^/]+/episode-state\.json$')

_CLOSED_PROOF_CACHE = {}



def _cross_stage_identity_errors(record, base):
    """One episode, one identity (red-team round 2).

    Stage rules judged each stage alone: E19's titles
    file rewritten to "What Were the Panic of 1873?"
    (query rebound, chain re-sealed) passed while the
    topic stage still said Greenbacks. The exact target
    query from the topic stage must appear in the
    comparison stage's titles file (its stated query and
    every numbered title is query-first), and the
    final_package studio read-back title, when present,
    must be one of those titles or carry the query's
    subject words. Absent artifacts are other checks'
    errors; a present-but-contradicting one is this
    check's."""
    errors = []
    stages = record.get('stages') or {}
    topic = stages.get('topic') or {}
    query = ((topic.get('demand_evidence') or {})
             .get('query') or '')
    query = query.strip().lower() if isinstance(
        query, str) else ''
    if not query:
        return errors
    titles = []
    comparison = stages.get('comparison') or {}
    tick = ((comparison.get('line_checklist') or {})
            .get('title') or {})
    evidence = tick.get('evidence') or {}
    path = _packet_file(base, evidence.get('artifact')) \
        if isinstance(evidence, dict) \
        and evidence.get('artifact') else None
    if path is not None:
        text = path.read_text(
            encoding='utf-8', errors='replace')
        stated = re.search(
            r'exact target query:\s*`([^`]+)`',
            text, re.IGNORECASE)
        if stated and stated.group(1).strip().lower() \
                != query:
            errors.append(
                'cross-stage identity: titles file states '
                'query ' + repr(stated.group(1))
                + ' but the topic stage sealed query '
                + repr(query) + ' — one episode, one '
                'query across stages')
        for line in text.splitlines():
            m = re.match(
                r'^(\d+)\.\s+(?:\*\*)?'
                r'(?:★\s*Recommended\s*—\s*)?'
                r'"(.+?)"(?:\*\*)?\s*$', line.strip())
            if m:
                titles.append(m.group(2).strip())
        subject = [w for w in re.findall(
            r'[a-z0-9]+', query)
            if w not in ('what', 'were', 'was', 'the',
                         'a', 'an', 'is', 'did', 'how',
                         'why', 'who')]
        for title in titles:
            low = title.lower()
            if subject and not any(
                    w in low for w in subject):
                errors.append(
                    'cross-stage identity: title '
                    + repr(title) + ' carries none of '
                    'the sealed query subject '
                    + repr(subject) + ' (query '
                    + repr(query) + ') — titles belong '
                    'to another episode')
    final = stages.get('final_package') or {}
    tick = ((final.get('line_checklist') or {})
            .get('studio_order') or {})
    evidence = tick.get('evidence') or {}
    path = _packet_file(base, evidence.get('artifact')) \
        if isinstance(evidence, dict) \
        and evidence.get('artifact') else None
    if path is not None and titles:
        try:
            doc = json.loads(path.read_bytes().decode(
                'utf-8'))
        except (UnicodeDecodeError, ValueError):
            doc = None
        if isinstance(doc, dict) and doc.get('title') \
                and doc['title'] not in titles:
            errors.append(
                'cross-stage identity: studio read-back '
                'title ' + repr(doc['title'])
                + ' is none of the comparison stage '
                'titles ' + repr(titles))
    return errors


_MANIFEST_VERIFY_CACHE = {}


def closed_packet_proof_errors(rows, root=None, catalogue=None,
                               today=None, now=None):
    """Proof errors for a proposed closed-packet list.

    Every row must name an episode packet record
    (docs/ledger/task/e<N>-.../episode-state.json) that
    exists under `root`, whose seal chain verifies (load()
    record seal, _chain_errors, _receipt_chain_errors), and
    whose episode N carries a publication record in the
    series catalogue: published with a video_id, or
    scheduled with a video_id and a publish_at read-back
    (audit 2026-12-11: publish_date alone is hand-writable
    and proved nothing). From episode 19 every stage must
    be sealed and final_package's production-line
    checklist ticked complete. Anything else — an
    in-production episode, a missing or tampered record, a
    foreign path — is an error, so appending a path to
    closed-packets.json by hand closes nothing (Batch 4).
    """
    root = (Path(root) if root is not None else
            Path(__file__).resolve().parents[4])
    if catalogue is None:
        cat_path = root / 'docs' / 'series-catalogue.json'
        try:
            catalogue = json.loads(
                cat_path.read_text(encoding='utf-8'))
        except (OSError, ValueError) as exc:
            return ['the series catalogue is unreadable, so no '
                    'closed packet can prove publication: ' +
                    str(cat_path) + ': ' + str(exc)]
    published = {}
    for entry in catalogue.get('published') or []:
        if isinstance(entry, dict) and entry.get('video_id'):
            published[entry.get('n')] = entry
    scheduled = {}
    for entry in catalogue.get('scheduled') or []:
        if isinstance(entry, dict) and entry.get('video_id') \
                and entry.get('publish_at'):
            scheduled[entry.get('n')] = entry
    errors = []
    # Red-team 2026-12-11: closure trusted catalogue
    # strings — another episode's video_id, a Shorts URL
    # as the id, a past/mismatched publish_at all closed.
    # The publication record must now be well-formed and
    # unique across published AND scheduled, and a
    # scheduled publish_at must parse, agree with
    # publish_date, and not already be past (a scheduled
    # entry whose moment passed is stale; publication
    # verification moves it to published the same day).
    today_day = _parse_date(today) if today is not None \
        else _today()
    if today_day is None:
        errors.append('closed-packet proof today parameter '
                      + repr(today) + ' is not a parseable '
                      'date')
        today_day = _today()
    seen_video_ids = {}
    for kind, entries in (
            ('published', catalogue.get('published') or []),
            ('scheduled', catalogue.get('scheduled') or [])):
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            vid = entry.get('video_id')
            if vid is None or vid == '':
                continue
            label = (kind + ' entry '
                     + repr(entry.get('n')))
            if not isinstance(vid, str) \
                    or not _VIDEO_ID_RE.match(vid):
                errors.append(
                    'catalogue ' + label + ' video_id '
                    + repr(vid) + ' is not an 11-character '
                    'YouTube video id — a URL or invented '
                    'string proves no publication')
                continue
            if vid in seen_video_ids:
                errors.append(
                    'catalogue video_id ' + vid
                    + ' is claimed by both '
                    + seen_video_ids[vid] + ' and ' + label
                    + ' — one video cannot close two '
                    'episodes')
            else:
                seen_video_ids[vid] = label
            if kind == 'scheduled':
                moment = _parse_moment_strict(
                    entry.get('publish_at'))
                if entry.get('publish_at') is not None \
                        and moment is None:
                    errors.append(
                        'catalogue ' + label
                        + ' publish_at '
                        + repr(entry.get('publish_at'))
                        + ' does not parse as a timestamp')
                elif moment is not None:
                    publish_day = _parse_date(
                        entry.get('publish_date'))
                    if publish_day is not None and abs(
                            (moment.date()
                             - publish_day).days) > 1:
                        errors.append(
                            'catalogue ' + label
                            + ' publish_at '
                            + repr(entry.get('publish_at'))
                            + ' disagrees with publish_date '
                            + repr(entry.get(
                                'publish_date')))
                    # Round 2: same-day past publish_at
                    # passed a date-only comparison.
                    # Judge the UTC instant.
                    now_moment = _parse_moment_strict(now) \
                        if isinstance(now, str) else now
                    if now_moment is None:
                        now_moment = datetime.now(
                            timezone.utc)
                    if moment <= now_moment:
                        errors.append(
                            'catalogue ' + label
                            + ' publish_at '
                            + repr(entry.get('publish_at'))
                            + ' is already past (now '
                            + now_moment.isoformat() + ') '
                            'while still scheduled — a '
                            'stale scheduled entry proves '
                            'no closure')
    for raw_row in rows:
        pruned = raw_row if isinstance(raw_row, dict) else None
        row = (pruned.get('record') if pruned else raw_row)
        if not isinstance(row, str):
            errors.append('closed packet entry ' + repr(raw_row)
                          + ' names no record path')
            continue
        m = _CLOSED_PACKET_RE.match(row)
        if not m:
            errors.append(
                'closed packet ' + row + ' is not an episode '
                'packet record path '
                '(docs/ledger/task/e<N>-.../episode-state.json)')
            continue
        n = int(m.group(1))
        if n not in published and n not in scheduled:
            errors.append(
                'closed packet ' + row + ' has no publication '
                'record: episode ' + str(n) + ' is neither '
                'published (with video_id) nor scheduled '
                '(with video_id and publish_at read-back) in '
                'docs/series-catalogue.json')
            continue
        if pruned is not None and n >= 19:
            errors.append(
                'closed packet ' + row + ' episode '
                + str(n) + ' claims pruned-summary proof '
                '— pruned proof is only for episodes '
                '<=18; from 19 closure requires the full '
                'sealed line, never a summary bypass')
            continue
        if pruned is not None:
            # Pruned closed packet (owner-approved 2026-12-11):
            # full bytes live at the archive tag; main keeps the
            # compact evidence summary. Proof = summary hash +
            # catalogue publication + manifest naming the record.
            # The packet itself must be gone from the tree.
            if (root / row).exists():
                errors.append('closed packet ' + row + ' is '
                              'listed pruned but its record is '
                              'still in the tree — prune is '
                              'incomplete')
                continue
            summary_rel = pruned.get('summary')
            summary_path = (root / summary_rel
                            if isinstance(summary_rel, str)
                            else None)
            if summary_path is None or not summary_path.is_file():
                errors.append('closed packet ' + row + ' pruned '
                              'summary is missing: '
                              + repr(summary_rel))
                continue
            raw = summary_path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != \
                    pruned.get('summary_sha256'):
                errors.append('closed packet ' + row + ' summary '
                              'hash does not match the closed '
                              'list — summary was rewritten')
                continue
            try:
                summary = json.loads(raw.decode('utf-8'))
            except (UnicodeDecodeError, ValueError):
                summary = None
            cat_entry = published.get(n) or scheduled.get(n) or {}
            manifest = summary.get('manifest') \
                if isinstance(summary, dict) else None
            if not isinstance(summary, dict) \
                    or summary.get('episode') != n \
                    or summary.get('record') != row \
                    or summary.get('video_id') != \
                    cat_entry.get('video_id') \
                    or not summary.get('archive_tag') \
                    or not summary.get('archive_commit') \
                    or not isinstance(manifest, dict) \
                    or row not in manifest:
                errors.append('closed packet ' + row + ' summary '
                              'does not prove episode, record, '
                              'video, archive location and '
                              'manifest')
                continue
            # Verify archive anchor against git itself
            # (red-team: bogus tag/commit + stub manifest
            # passed). When git/tag unavailable in a
            # scratch tree, that is an error, not a pass —
            # unless root is not a git worktree at all
            # (unit fixtures), where catalogue+hash stand.
            import subprocess as _sp
            def _git(*args):
                return _sp.run(['git', '-C', str(root),
                                *args],
                               capture_output=True)
            if _git('rev-parse', '--git-dir').returncode == 0:
                tag = str(summary['archive_tag'])
                commit = str(summary['archive_commit'])
                resolved = _git('rev-parse', '--verify',
                                tag + '^{commit}')
                if resolved.returncode != 0:
                    errors.append(
                        'closed packet ' + row
                        + ' archive tag ' + tag
                        + ' does not exist in git')
                    continue
                if not resolved.stdout.decode().strip() \
                        .startswith(commit[:12]) \
                        and commit not in \
                        resolved.stdout.decode():
                    errors.append(
                        'closed packet ' + row
                        + ' archive_commit ' + commit
                        + ' does not match tag ' + tag)
                    continue
                _cache_key = (str(root), tag,
                              tuple(sorted(
                                  manifest.items())))
                _cached = _MANIFEST_VERIFY_CACHE.get(
                    _cache_key)
                if _cached is not None:
                    if _cached:
                        errors.append(
                            'closed packet ' + row + ' '
                            + _cached)
                    continue
                _manifest_error = None
                for _path, _sha in manifest.items():
                    if not isinstance(_sha, str) or \
                            len(_sha) != 64:
                        errors.append(
                            'closed packet ' + row
                            + ' manifest entry ' + _path
                            + ' is not a sha256')
                        break
                    blob = _git('show',
                                tag + ':' + _path)
                    if blob.returncode != 0 or hashlib \
                            .sha256(blob.stdout) \
                            .hexdigest() != _sha:
                        errors.append(
                            'closed packet ' + row
                            + ' manifest bytes for '
                            + _path + ' do not match '
                            'archive tag ' + tag)
                        break
                _MANIFEST_VERIFY_CACHE[_cache_key] = (
                    errors[-1].split(' summary ',1)[-1]
                    if errors and row in errors[-1]
                    and 'manifest' in errors[-1] else '')
            continue
        record_path = root / row
        try:
            record = load(record_path)
        except ValueError as exc:
            errors.append(
                'closed packet ' + row + ' seal does not '
                'verify: ' + str(exc))
            continue
        stages = record.get('stages')
        if not isinstance(stages, dict) or not stages:
            errors.append(
                'closed packet ' + row + ' carries no sealed '
                'stages')
            continue
        episode = record.get('episode')
        if isinstance(episode, str) and episode.strip():
            em = re.match(r'^e(\d+)(?:-|$)', episode.strip())
            if not em or int(em.group(1)) != n:
                errors.append(
                    'closed packet ' + row + ' episode identity '
                    + repr(episode) + ' does not match episode '
                    + str(n))
                continue
        for err in (_chain_errors(record) +
                    _receipt_chain_errors(record)):
            errors.append(
                'closed packet ' + row + ' seal chain: ' + err)
        if n >= 19:
            # Closure proof, not an open-entry era gate:
            # packets closed before the line existed stay
            # hash-only; a packet closing now must prove
            # the complete sealed line. Audit 2026-12-11
            # hand-closed bypass: a fake
            # E19/E20 with dummy stages and a hand-added
            # scheduled entry closed hash-only. Closure from
            # episode 19 requires the complete sealed line:
            # every stage present and final_package's
            # checklist ticked with preserved evidence (the
            # durable residue of final_package passing
            # current rules at closure time).
            missing = [s for s in STAGES if s not in stages]
            if missing:
                errors.append(
                    'closed packet ' + row + ' episode '
                    + str(n) + ' closes without sealed '
                    'stage(s) ' + ', '.join(missing)
                    + ' — from episode 19 closure requires '
                    'every stage sealed')
            # Red-team 2026-12-11 (second report): only
            # final_package's checklist was judged; the
            # other six stages were presence-only, so
            # dummy JSON stages closed. Closure from
            # episode 19 runs the full current stage
            # rules on EVERY stage.
            for stage in STAGES:
                entry = stages.get(stage)
                if not isinstance(entry, dict) or not entry:
                    # Round 2 CRITICAL: seven empty-dict
                    # stages closed E19 — presence of the
                    # key was judged, content was not.
                    if stage not in missing:
                        errors.append(
                            'closed packet ' + row
                            + ' stage ' + stage
                            + ' is an empty entry — an '
                            'empty stage seals nothing '
                            'and closes nothing')
                    continue
                for err in stage_rule_errors(
                        record, stage, entry,
                        base=record_path.parent,
                        record_path=record_path):
                    errors.append(
                        'closed packet ' + row + ' stage '
                        + stage + ' does not pass current '
                        'rules: ' + err)
            for err in _cross_stage_identity_errors(
                    record, record_path.parent):
                errors.append(
                    'closed packet ' + row + ' ' + err)
            final = stages.get('final_package')
            if isinstance(final, dict):
                # Red-team 2026-12-11: a waived
                # final_package line closed E19+ with zero
                # production evidence. Waivers may let a
                # stage seal; they never close a packet —
                # closure requires every final_package
                # item done with its evidence.
                checklist = final.get('line_checklist')
                if isinstance(checklist, dict):
                    for item, tick in sorted(
                            checklist.items()):
                        if isinstance(tick, dict) and \
                                tick.get('status') == \
                                'waived':
                            errors.append(
                                'closed packet ' + row
                                + ' final_package item '
                                + item + ' is waived — '
                                'from episode 19 closure '
                                'requires every '
                                'final_package item done, '
                                'never waived')
                # (final_package's line checklist is
                # judged by the full stage-rule pass
                # below, with every other stage.)
                # The catalogue video must be THIS packet's
                # upload: bind it to the publish_scheduled
                # evidence's own video_id when that
                # evidence is a readable record.
                cat_entry = published.get(n) \
                    or scheduled.get(n) or {}
                tick = (checklist or {}).get(
                    'publish_scheduled') \
                    if isinstance(checklist, dict) else None
                evidence = tick.get('evidence') \
                    if isinstance(tick, dict) else None
                if isinstance(evidence, dict) and \
                        cat_entry.get('video_id'):
                    path = _packet_file(
                        record_path.parent,
                        evidence.get('artifact'))
                    if path is not None:
                        try:
                            doc = json.loads(
                                path.read_bytes().decode(
                                    'utf-8'))
                        except (UnicodeDecodeError,
                                ValueError):
                            doc = None
                        if isinstance(doc, dict) and \
                                doc.get('video_id') and \
                                doc['video_id'] != \
                                cat_entry['video_id']:
                            errors.append(
                                'closed packet ' + row
                                + ' catalogue video_id '
                                + repr(cat_entry[
                                    'video_id'])
                                + ' is not this packet\'s '
                                'publish_scheduled '
                                'video_id '
                                + repr(doc['video_id']))
    return errors


def _closed_packet_paths():
    """The closed-packet set: (frozenset of repository-relative
    record paths, errors). A missing list is the empty set with
    no error — nothing is closed until a packet is listed.
    The real list must also prove itself
    (closed_packet_proof_errors); the test-sentinel override
    list is exempt (fixture copies are not episodes)."""
    path = _closed_packets_path()
    if not path.is_file():
        return frozenset(), []
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        return None, ['the closed-packets list is unreadable: ' +
                      str(path) + ': ' + str(exc)]
    rows = data.get('closed') if isinstance(data, dict) else None
    def _row_record(r):
        if isinstance(r, str) and r.strip():
            return r
        if isinstance(r, dict) and isinstance(
                r.get('record'), str) and r['record'].strip():
            return r['record']
        return None
    if not isinstance(rows, list) \
            or not all(_row_record(r) for r in rows):
        return None, ['the closed-packets list holds no valid '
                      '"closed" path list: ' + str(path)]
    records = [_row_record(r) for r in rows]
    if len(set(records)) != len(records):
        return None, ['the closed-packets list names a record '
                      'path twice: ' + str(path)]
    override = os.environ.get(CLOSED_PACKETS_ENV)
    if not (override and os.environ.get(TEST_SENTINEL_ENV)):
        # Real list: proof, cached on the list + catalogue +
        # record file stamps so the ledger sweep does not
        # re-verify fourteen seals per stage check.
        root = Path(__file__).resolve().parents[4]
        stamps = []
        for cand in ([path, root / 'docs' /
                      'series-catalogue.json']
                     + [root / r for r in records]
                     + [root / r['summary'] for r in rows
                        if isinstance(r, dict)
                        and isinstance(r.get('summary'),
                                       str)]):
            try:
                st = cand.stat()
                stamps.append((str(cand), st.st_mtime_ns,
                               st.st_size))
            except OSError:
                stamps.append((str(cand), None, None))
        key = tuple(stamps)
        if key not in _CLOSED_PROOF_CACHE:
            _CLOSED_PROOF_CACHE.clear()
            _CLOSED_PROOF_CACHE[key] = \
                closed_packet_proof_errors(rows, root=root)
        proof = _CLOSED_PROOF_CACHE[key]
        if proof:
            return None, list(proof)
    return frozenset(records), []


def _is_closed_packet(record_path):
    """Whether the record at `record_path` is a closed packet.

    Identity is the record's repository-relative path (the
    _record_relpath anchoring the register uses). A record
    outside the repository, an absent record path, or an
    unreadable list all answer False — fail toward the full
    check set, never away from it.
    """
    rel = _record_relpath(record_path)
    if rel is None:
        return False
    closed, errors = _closed_packet_paths()
    if errors or closed is None:
        return False
    return rel in closed


def _row_path_stage(raw):
    """Split a register row's path field into (path, stage).

    The path may carry a trailing "(<stage> stage only)"
    suffix — the register's own stage-scoping syntax. Returns
    (path, None) when the row names no stage.
    """
    text = raw if isinstance(raw, str) else ''
    scoped = re.match(r'^(.*?)\s*\((\w+) stage only\)\s*$', text)
    if scoped:
        return scoped.group(1), scoped.group(2)
    return text, None


def _applicable_rows(row_id, rule, record_path, stage, on_date):
    """Whether a named register row applies — THE authority.

    v2.11 Batch 17 (B17-2a; red-team Opus F1/F2, Gemini S-5):
    register applicability used to be three near-copies — the
    waiver checked rule, record path, stage scope and expiry;
    the 'na' check verified rule and expiry only; the backfill
    check verified existence and expiry only — so one eternal,
    cross-episode, cross-rule row excused a backfill in the
    executed construction. Every consumer now asks here
    (INV-2: one authority per quantity), and a row applies
    only when ALL of these hold:

    - the row exists (the register itself structurally
      requires a parseable ``expires`` on every row — no
      expiry, no waiver — so an eternal row cannot be
      minted through the register's own validation);
    - its rule equals the claimed rule;
    - its path (minus an optional "(<stage> stage only)"
      suffix) equals the record's register-relative path;
    - when the row names a stage, it equals this stage;
    - ``on_date`` is on or before the row's expiry.

    Scoping runs identically under the test override (v2.6,
    red-team C4): a claim checked without a record path fails
    closed. Returns (row, problems, register_errors): ``row``
    is the register dict or None; ``problems`` is a list of
    neutral kinds from {'missing', 'rule', 'no_record_path',
    'path', 'stage', 'no_date', 'expiry'} — consumers render
    their own messages from the kinds, so each consumer's
    wording (and its suite) is unchanged; ``register_errors``
    carries _load_register's structural errors verbatim.
    """
    by_id, errors = _load_register()
    if errors:
        return None, ['register'], errors
    row = by_id.get(row_id)
    if row is None:
        return None, ['missing'], []
    problems = []
    if row.get('rule') != rule:
        problems.append('rule')
    if record_path is None:
        problems.append('no_record_path')
    else:
        relpath = _record_relpath(record_path)
        row_path, row_stage = _row_path_stage(row.get('path'))
        if relpath is None or row_path != relpath:
            problems.append('path')
        if row_stage is not None and row_stage != stage:
            problems.append('stage')
    if on_date is None:
        problems.append('no_date')
    else:
        expires = _parse_date(row.get('expires'))
        if expires is None or expires < on_date:
            problems.append('expiry')
    return row, problems, []


def _waiver_errors(stage, rule, item, entry, record_path=None):
    """A 'waived' attestation stands only on a matching register row.

    The row must cover the same rule, be unexpired on the entry's
    own date, and name THIS record (and this stage, where the
    row is stage-scoped). A waiver borrowed from another
    episode's row does not stand (audit 2026-11-22, finding 5).

    Scoping depends ONLY on the register row, the record path
    and the stage — never on environment state (v2.6, red-team
    C4): before v2.6 the whole scoping block was guarded by
    ``not os.environ.get(REGISTER_ENV)``, so merely having the
    override set — even pointing at the REAL register —
    dissolved every row's record and stage scope, and a caller
    without a record path skipped scoping too. The override
    still selects WHICH register file is read (the test suite's
    fixture registers name their fixture records by their true
    relative paths, so scoping runs identically there); it no
    longer decides WHETHER scoping runs. A waiver claim checked
    without a record path fails closed.
    """
    wid = item.get('waiver')
    if not isinstance(wid, str) or not wid.strip():
        return ["stage '" + stage + "' attestation " + rule +
                " is 'waived' without naming an exceptions register row" +
                " ('waiver': <row id>)"]
    # v2.11 Batch 17 (B17-2a): applicability is judged by the
    # one authority, _applicable_rows; this consumer only
    # renders its own messages from the problem kinds.
    row, problems, errors = _applicable_rows(
        wid, rule, record_path, stage, _applicability_date(entry))
    if errors:
        return ["stage '" + stage + "' attestation " + rule + ' claims waiver ' +
                wid + ' but the exceptions register is defective: ' +
                '; '.join(errors)]
    if row is None:
        return ["stage '" + stage + "' attestation " + rule + ' claims waiver ' +
                wid + ', which has no row in the exceptions register' +
                ' (docs/exceptions-register.json)']
    out = []
    if 'rule' in problems:
        out.append("stage '" + stage + "' attestation " + rule + ' claims waiver ' +
                   wid + ', which covers rule ' + str(row.get('rule')) +
                   ', not ' + rule)
    if 'no_record_path' in problems:
        out.append(
            "stage '" + stage + "' attestation " + rule + ' claims waiver ' +
            wid + ' but the check was invoked without the record\'s '
            'path, so the waiver\'s record and stage scoping cannot '
            'be established — a waiver claim without a record path '
            'fails closed (v2.6, red-team C4)')
    else:
        relpath = _record_relpath(record_path)
        row_path, row_stage = _row_path_stage(row.get('path'))
        if 'stage' in problems:
            out.append(
                "stage '" + stage + "' attestation " + rule +
                ' claims waiver ' + wid + ', which is scoped to the ' +
                str(row_stage) + ' stage only, not ' + stage)
        if 'path' in problems:
            out.append(
                "stage '" + stage + "' attestation " + rule + ' claims waiver ' +
                wid + ', whose register row names ' + row_path +
                ', not this record (' + str(relpath) +
                ') — a waiver stands only on its own record')
    if 'no_date' in problems:
        out.append("stage '" + stage + "' attestation " + rule + ' claims waiver ' +
                   wid + ' but the stage entry carries no parseable date' +
                   " to test the waiver's expiry against")
    elif 'expiry' in problems:
        out.append("stage '" + stage + "' attestation " + rule + ' claims waiver ' +
                   wid + ', which expired ' + row['expires'] +
                   ", before the stage entry's date " + str(entry.get('date')) +
                   ' — an expired waiver is a red check, not a historical note')
    return out


def _resolve_triage(base, triage):
    """Resolve a cold_review triage_ref to an existing file.

    The reference is read relative to the record's directory
    first, then relative to the repository root (the E6 record
    names its triage by the root-relative ledger path).

    v2.9 (harvest-7 audit-5 C-F6): the resolved candidate must
    be CONTAINED in the directory it was resolved against —
    a reference like ../../outside.md escaped the packet and
    bound a file outside it (the artifact path for the same
    record refuses exactly this escape)."""
    if base is not None:
        root_b = Path(base).resolve()
        candidate = (root_b / triage).resolve()
        if candidate.is_file() \
                and candidate.is_relative_to(root_b):
            return candidate
    root = _register_path().resolve().parents[1]
    candidate = (root / triage).resolve()
    if candidate.is_file() and candidate.is_relative_to(root):
        return candidate
    return None



def _structured_triage_errors(text, want_sha, stage, rule):
    """F7 structured triage (red-team landed 1, executed):
    free text containing the word ACCEPTED passed while
    recording "Disposition: NOT FIXED" — the word issued
    the verdict. The triage file is a
    JSON document {schema: 1, film_sha256, findings:
    [{id, disposition, ...}]}: every finding carries a
    stable id and an explicit disposition; ACCEPTED
    requires fix evidence AND re-verification bound to
    the same film hash; REJECTED requires its evidence;
    any other disposition (NOT FIXED, open, deferred...)
    refuses. An empty findings list is a clean review,
    stated structurally. Free text issues no verdict."""
    prefix = ("stage '" + stage + "' cold_review.triage_ref "
              "structured triage (docs/STAGE_RULES.md, "
              + rule + "): ")
    try:
        doc = json.loads(text)
    except ValueError:
        return [prefix + "not a JSON document — free-text "
                "triage issues no verdict (era deletion "
                "family 5)"]
    if not isinstance(doc, dict) or doc.get('schema') != 1:
        return [prefix + "schema must be 1"]
    errors = []
    if doc.get('film_sha256') != want_sha:
        errors.append(prefix + "film_sha256 does not bind "
                      "the reviewed film hash")
    findings = doc.get('findings')
    if not isinstance(findings, list):
        return errors + [prefix + "findings must be a list"]
    seen = set()
    for f in findings:
        if not isinstance(f, dict):
            errors.append(prefix + "finding is not an object")
            continue
        fid = f.get('id')
        if not isinstance(fid, str) or not fid.strip():
            errors.append(prefix + "finding carries no "
                          "stable id")
            continue
        if fid in seen:
            errors.append(prefix + "duplicate finding id "
                          + repr(fid))
        seen.add(fid)
        disposition = f.get('disposition')
        if disposition == 'ACCEPTED':
            if not (isinstance(f.get('fix_evidence'), str)
                    and f['fix_evidence'].strip()):
                errors.append(
                    prefix + "finding " + fid + " ACCEPTED "
                    "without fix_evidence")
            if f.get('reverified_film_sha256') != want_sha:
                errors.append(
                    prefix + "finding " + fid + " ACCEPTED "
                    "without re-verification bound to the "
                    "same film hash")
        elif disposition == 'REJECTED':
            if not (isinstance(f.get('evidence'), str)
                    and f['evidence'].strip()):
                errors.append(
                    prefix + "finding " + fid + " REJECTED "
                    "without evidence")
        else:
            errors.append(
                prefix + "finding " + fid + " disposition "
                + repr(disposition) + " is not ACCEPTED or "
                "REJECTED — an unfixed accepted finding "
                "does not pass")
    return errors


def _cold_review_errors(stage, entry, base=None, ep_num=None,
                        record=None):
    """The cold-review gate (owner decision, 2026-11-22).

    A scene_sample / full_render entry stands only with a
    structured cold_review record of the exact delivered
    file (era deletion family 3: no cutoff).

    Audit finding 5a (owner order, 2026-12-10; era
    deletion family 5): the final_package seal stands
    only with the same F7 evidence — the typed cold_review
    artifact bound to the full_render film it packages —
    so the package cannot seal over a film whose final
    cold review was never recorded. Every open entry is
    judged; closed packets are hash-only.
    """
    rule = COLD_REVIEW_RULES[stage]
    entry_date = _applicability_date(entry)
    if stage == 'scene_sample':
        # Programme item (m): the sample-stage web review
        # is removed — the deterministic pre-cut checks,
        # the D16 factual pass and the owner's viewing are
        # the sample stage's review. The full_render gate
        # (F7) binds every open entry. A cold_review bound
        # at this stage is refused, not ignored (era
        # deletion family 4: the removal binds at verify
        # as at record).
        if entry.get('cold_review') is not None:
            return ["stage 'scene_sample' carries a "
                    'cold_review record — the sample-stage '
                    'web review was removed, not made '
                    'optional (docs/STAGE_RULES.md, D13)']
        return []
    review = entry.get('cold_review')
    if not isinstance(review, dict):
        return ["stage '" + stage + "' must carry a cold_review record "
                '{file_sha256, routes, triage_ref}: a cold review of the '
                'exact delivered file is required before the file is '
                'delivered to the owner (docs/STAGE_RULES.md, ' + rule + ')']
    errors = []
    # Finding 6: when the stage artifact is a JSON manifest that
    # declares the delivered media's hash, the review binds the
    # MEDIA, not the manifest that names it.
    media_sha = None
    if base is not None:
        media_sha, _media_file = _json_media(base, entry)
    want_sha = media_sha if media_sha is not None else entry.get('sha256')
    if stage == 'final_package' and isinstance(record, dict):
        # The reviewed file is the film being packaged: the
        # full_render entry's media (or artifact) hash, not
        # the package artifact's own hash.
        full = (record.get('stages') or {}).get('full_render')
        if isinstance(full, dict):
            full_media = None
            if base is not None:
                full_media, _f = _json_media(base, full)
            want_sha = full_media if full_media is not None \
                else full.get('sha256')
    if review.get('file_sha256') != want_sha:
        errors.append(
            "stage '" + stage + "' cold_review.file_sha256 does not match "
            + ('the full_render film hash this package ships'
               if stage == 'final_package' else
               'the media hash declared by the stage manifest'
               if media_sha is not None else
               "the stage artifact's recorded SHA-256") +
            " — the review must be "
            'of the exact delivered file, and a re-render invalidates it '
            '(docs/STAGE_RULES.md, ' + rule + ')')
    routes = review.get('routes')
    if (not isinstance(routes, list) or not routes
            or any(not isinstance(r, str) or not r.strip()
                   for r in routes)):
        errors.append(
            "stage '" + stage + "' cold_review.routes must list the "
            'independent routes that actually ran'
            ' (docs/STAGE_RULES.md, ' + rule + ')')
    elif isinstance(entry.get('recorded_by'), str) and \
            entry['recorded_by'].strip().lower() in \
            [r.strip().lower() for r in routes]:
        # Independent = different model/account than the
        # producer (operationalized 2026-12-11): the
        # producing agent/session cannot be its own
        # cold reviewer.
        errors.append(
            "stage '" + stage + "' cold_review route "
            + repr(entry['recorded_by']) + ' is the '
            'producer itself — independent means a '
            'different model or account than the '
            'producer (docs/RULES.md A15)')
    triage = review.get('triage_ref')
    if not isinstance(triage, str) or not triage.strip():
        errors.append(
            "stage '" + stage + "' cold_review.triage_ref must reference "
            'the recorded triage of every cold-review finding '
            '(accepted / rejected-with-evidence / sample-context) '
            '(docs/STAGE_RULES.md, ' + rule + ')')
    else:
        # Item H: the reference must resolve to a real structured
        # triage file; entries sealed by the current tooling must
        # also pin its SHA-256 inside cold_review.
        resolved = _resolve_triage(base, triage)
        if resolved is None:
            errors.append(
                "stage '" + stage + "' cold_review.triage_ref '" + triage +
                "' does not resolve to an existing file (looked relative "
                'to the record directory and the repository root) — the '
                'triage receipt must be a real recorded file '
                '(docs/STAGE_RULES.md, ' + rule + ')')
        else:
            text = resolved.read_text(encoding='utf-8', errors='replace')
            errors.extend(_structured_triage_errors(
                text, want_sha, stage, rule))
            # The triage hash is part of the typed
            # artifact itself, sealed or not (finding 5a;
            # era deletion family 5).
            digest = _digest(resolved.read_bytes())
            if review.get('triage_sha256') != digest:
                errors.append(
                    "stage '" + stage + "' cold_review.triage_sha256 "
                    'does not match the triage file at ' + triage +
                    ' — the receipt stored in the record must be the '
                    'exact triage file (docs/STAGE_RULES.md, ' +
                    rule + ')')
    return errors


# ------------------------------------------------------------------
# Comparison evidence (audit finding 1; owner order,
# 2026-12-10; rule M1 + K05). M1 was attestation-only:
# a comparison could seal declaring transcripts fetched
# while the packet preserved none, or preserved public
# descriptions misread as transcripts. The seal
# machine-checks the
# packet itself: a TYPED transcript artifact — origin,
# method, retrieval date and exact-file SHA-256 recorded
# per transcript, the hash matching the preserved bytes —
# AND a comments artifact, or an applicable
# exceptions-register row waiving M1 for this record's
# comparison stage. The two typed shapes are the ones
# production already writes: the preserved-material
# manifest (transcripts/manifest.json, programme item
# (j)) extended with the M1 provenance fields, and the
# transcript provenance document (research_stage's
# ledger.agent/owner-transcript-provenance.v1).
# Verifier item 2 (2026-12-10): that floor was too thin
# — E18 sealed with 1 of 5 selected transcripts + 6
# comments. The entry-bound per-competitor floor
# (_comparison_floor_problems) binds every open entry
# (era deletion family 6); closed packets hash-only.
# ------------------------------------------------------------------

_COMPARISON_PROVENANCE_PATHS = (
    'transcripts/provenance.json',
    'evidence/transcripts/provenance.json',
    'transcript-provenance.json',
    'evidence/transcript-provenance.json')
_COMPARISON_COMMENTS_PATHS = (
    'comments.json', 'comments.md', 'comments.txt',
    'evidence/comments.json', 'evidence/comments.md',
    'evidence/comments.txt')


def _packet_file(base, rel):
    """A packet-relative regular file, contained, or None."""
    if base is None:
        return None
    root = Path(base).resolve()
    cand = (root / rel).resolve()
    if cand.is_file() and not cand.is_symlink() \
            and cand.is_relative_to(root):
        return cand
    return None


def _typed_transcript_problems(base):
    """Problems with the packet's typed transcript
    artifact; [] when at least one transcript stands typed
    (transcripts themselves uncapped, owner order
    2026-12-10; the selected competitor SET is capped
    at 5 relevant + 2 outliers in
    _comparison_floor_problems — different objects) with origin/method/date/
    SHA-256 recorded and hash-true."""
    manifest = _packet_file(base, 'transcripts/manifest.json')
    if manifest is not None:
        try:
            doc = json.loads(manifest.read_text(encoding='utf-8'))
        except (OSError, ValueError) as exc:
            return ['transcripts/manifest.json is unreadable: '
                    + str(exc)]
        items = doc.get('items') if isinstance(doc, dict) else None
        if not isinstance(items, list):
            return ['transcripts/manifest.json holds no items list']
        rows = [i for i in items if isinstance(i, dict)
                and i.get('type') == 'transcript']
        if not rows:
            return ['transcripts/manifest.json types no item '
                    'transcript — a preserved description is '
                    'not a transcript']
        problems = []
        for row in rows:
            name = row.get('file')
            label = name if isinstance(name, str) and name \
                else '<unnamed>'
            for field, keys in (
                    ('origin', ('origin',)),
                    ('method', ('method', 'retrieval_method')),
                    ('date', ('date', 'retrieval_date',
                              'supply_date'))):
                value = next((row.get(k) for k in keys
                              if isinstance(row.get(k), str)
                              and row.get(k).strip()), None)
                if value is None:
                    problems.append(
                        'typed transcript ' + label + ' records '
                        'no ' + field)
                elif field == 'date' \
                        and _parse_date(value) is None:
                    problems.append(
                        'typed transcript ' + label + ' records '
                        'an unparseable date ' + repr(value))
            sha = row.get('sha256')
            preserved = _packet_file(
                base, 'transcripts/' + str(name)) \
                if isinstance(name, str) and '/' not in name \
                and '\\' not in name else None
            if preserved is None:
                problems.append(
                    'typed transcript ' + label + ' is not '
                    'preserved in transcripts/')
            elif not isinstance(sha, str) \
                    or _digest(preserved.read_bytes()) != sha:
                problems.append(
                    'typed transcript ' + label + ' SHA-256 '
                    'does not match the preserved bytes')
        return problems
    for rel in _COMPARISON_PROVENANCE_PATHS:
        prov = _packet_file(base, rel)
        if prov is None:
            continue
        try:
            doc = json.loads(prov.read_text(encoding='utf-8'))
        except (OSError, ValueError) as exc:
            return [rel + ' is unreadable: ' + str(exc)]
        if not isinstance(doc, dict) \
                or not isinstance(doc.get('origin'), str) \
                or not doc['origin'].strip():
            return [rel + ' records no origin']
        rows = doc.get('transcripts')
        if not isinstance(rows, list) or not rows:
            return [rel + ' lists no transcripts']
        problems = []
        for row in rows:
            if not isinstance(row, dict):
                problems.append(rel + ' transcript row is not '
                                'an object')
                continue
            label = row.get('transcript_file') or '<unnamed>'
            method = row.get('retrieval_method') \
                or row.get('method')
            if not isinstance(method, str) or not method.strip():
                problems.append(
                    'typed transcript ' + str(label)
                    + ' records no method')
            day = row.get('retrieval_date') \
                or row.get('supply_date') or row.get('date')
            if _parse_date(day) is None:
                problems.append(
                    'typed transcript ' + str(label)
                    + ' records no parseable retrieval date')
            preserved = _packet_file(base, str(label)) \
                if isinstance(label, str) else None
            if preserved is None:
                problems.append(
                    'typed transcript ' + str(label)
                    + ' is not preserved in the packet')
            elif _digest(preserved.read_bytes()) \
                    != row.get('sha256'):
                problems.append(
                    'typed transcript ' + str(label)
                    + ' SHA-256 does not match the preserved '
                    'bytes')
        return problems
    return ['no typed transcript artifact in the packet '
            '(transcripts/manifest.json typing a transcript '
            'with origin/method/date/SHA-256, or a transcript '
            'provenance document)']


def _comparison_floor_problems(entry, base=None):
    """Problems with the per-competitor evidence floor
    (verifier item 2; era deletion family 6).

    The comparison entry names the selected competitor
    set and binds each competitor's evidence (the T6
    demand-evidence pattern):

        comparison_evidence: {competitors: [
          {video_id,
           transcript: {artifact, sha256, origin, method,
                        date}
             XOR no_captions: {method, date, detail},
           comments: {artifact, sha256, count, route}}]}

    Floor, per selected competitor: a typed (origin/
    method/date recorded), hash-bound transcript
    artifact preserved in the packet, OR a recorded
    no-captions record (method/date/detail — captions
    were sought and none exist; a description is never
    a transcript); AND a comments artifact from the
    standing commentThreads route (scripts/
    comment_mining.py, timeledger.comments.v1) bound by
    SHA-256, its route naming commentThreads, the
    artifact's own source naming commentThreads and its
    video_id matching the competitor, with the recorded
    count equal to the comments actually preserved —
    zero comments recorded honestly as count 0 with an
    empty list passes; a count the artifact does not
    carry, or comment rows without text inflating it,
    refuses. The selected set itself must be non-empty
    with no competitor named twice: coverage of an
    empty or duplicated set is not a comparison.
    """
    evidence = entry.get('comparison_evidence') \
        if isinstance(entry, dict) else None
    competitors = evidence.get('competitors') \
        if isinstance(evidence, dict) else None
    if not isinstance(competitors, list) or not competitors:
        return ['the comparison entry carries no '
                'comparison_evidence record naming the '
                'selected competitors '
                '{competitors: [{video_id, transcript | '
                'no_captions, comments}]}']
    problems = []
    if len(competitors) > 7:
        problems.append('selected competitor set carries '
                        + str(len(competitors)) + ' rows, over '
                        'the cap of 5 relevant + 2 outliers '
                        '(simplification 2026-12-11)')
    _roles = [r.get('role') for r in competitors
              if isinstance(r, dict)]
    if _roles.count('relevant') > 5 \
            or _roles.count('outlier') > 2 \
            or any(r not in ('relevant', 'outlier')
                   for r in _roles):
        problems.append(
            'competitor roles must be at most 5 relevant '
            '+ 2 outliers, each row role=relevant|outlier; '
            'got ' + repr(_roles))
    seen = set()
    for row in competitors:
        if not isinstance(row, dict):
            problems.append('a selected competitor row is '
                            'not an object')
            continue
        vid = row.get('video_id')
        if not isinstance(vid, str) \
                or not re.fullmatch(r'[A-Za-z0-9_-]{11}', vid):
            problems.append(
                'selected competitor carries no exact '
                '11-char video_id: ' + repr(vid))
            continue
        if vid in seen:
            problems.append('competitor ' + vid
                            + ' is selected twice')
            continue
        seen.add(vid)
        transcript = row.get('transcript')
        no_captions = row.get('no_captions')
        if bool(transcript) == bool(no_captions):
            problems.append(
                'competitor ' + vid + ' binds '
                + ('both a transcript and a no-captions '
                   'record — exactly one stands'
                   if transcript else
                   'neither a transcript artifact nor a '
                   'recorded no-captions record'))
        elif isinstance(transcript, dict):
            for field in ('origin', 'method'):
                if not isinstance(transcript.get(field), str) \
                        or not transcript[field].strip():
                    problems.append(
                        'competitor ' + vid + ' transcript '
                        'records no ' + field)
            if _parse_date(transcript.get('date')) is None:
                problems.append(
                    'competitor ' + vid + ' transcript '
                    'records no parseable date')
            artifact = transcript.get('artifact')
            path = _packet_file(base, artifact) \
                if isinstance(artifact, str) else None
            if path is None:
                problems.append(
                    'competitor ' + vid + ' transcript '
                    'artifact ' + repr(artifact)
                    + ' is not a preserved packet file')
            elif transcript.get('sha256') \
                    != _digest(path.read_bytes()):
                problems.append(
                    'competitor ' + vid + ' transcript '
                    'SHA-256 does not match the preserved '
                    'bytes')
        elif isinstance(no_captions, dict):
            for field in ('method', 'detail'):
                if not isinstance(no_captions.get(field), str) \
                        or not no_captions[field].strip():
                    problems.append(
                        'competitor ' + vid + ' no-captions '
                        'record records no ' + field)
            if _parse_date(no_captions.get('date')) is None:
                problems.append(
                    'competitor ' + vid + ' no-captions '
                    'record records no parseable date')
        else:
            problems.append(
                'competitor ' + vid + ' transcript / '
                'no-captions evidence is not an object')
        comments = row.get('comments')
        if not isinstance(comments, dict):
            problems.append(
                'competitor ' + vid + ' binds no comments '
                'artifact {artifact, sha256, count, route}')
            continue
        route = comments.get('route')
        if not (isinstance(route, str) and (
                route == 'permitted_fallback'
                or re.match(r'commentThreads(\.list)?'
                            r'(\s|\(|$)', route))):
            problems.append(
                'competitor ' + vid + ' comments route '
                + repr(route) + ' is not exactly '
                'commentThreads or permitted_fallback')
        if route == 'permitted_fallback':
            _fb = comments.get('fallback_evidence')
            if not isinstance(_fb, dict) or not all(
                    isinstance(_fb.get(k), str)
                    and _fb[k].strip() for k in
                    ('primary_failure', 'permission',
                     'quota', 'bounds')):
                problems.append(
                    'competitor ' + vid
                    + ' permitted_fallback carries no '
                    'fallback_evidence {primary_failure, '
                    'permission, quota, bounds}')
        count = comments.get('count')
        if not isinstance(count, int) \
                or isinstance(count, bool) or count < 0:
            problems.append(
                'competitor ' + vid + ' comments record '
                'no honest count (an integer >= 0; zero '
                'comments is recorded as 0)')
            count = None
        artifact = comments.get('artifact')
        path = _packet_file(base, artifact) \
            if isinstance(artifact, str) else None
        if path is None:
            problems.append(
                'competitor ' + vid + ' comments artifact '
                + repr(artifact)
                + ' is not a preserved packet file')
            continue
        raw = path.read_bytes()
        if comments.get('sha256') != _digest(raw):
            problems.append(
                'competitor ' + vid + ' comments SHA-256 '
                'does not match the preserved bytes')
            continue
        try:
            doc = json.loads(raw.decode('utf-8'))
        except (UnicodeDecodeError, ValueError) as exc:
            problems.append(
                'competitor ' + vid + ' comments artifact '
                'is unreadable: ' + str(exc))
            continue
        if not isinstance(doc, dict) \
                or doc.get('schema') \
                != 'timeledger.comments.v1':
            problems.append(
                'competitor ' + vid + ' comments artifact '
                'is not typed timeledger.comments.v1 (the '
                'standing commentThreads route output)')
            continue
        if doc.get('video_id') != vid:
            problems.append(
                'competitor ' + vid + ' comments artifact '
                'was collected for '
                + repr(doc.get('video_id'))
                + ', not this competitor')
        source = doc.get('route') or doc.get('source')
        if not (isinstance(source, str) and (
                source == 'permitted_fallback'
                or 'commentThreads' in source
                and not source.startswith('NOT'))):
            problems.append(
                'competitor ' + vid + ' comments artifact '
                'source ' + repr(source) + ' is not '
                'exactly commentThreads or '
                'permitted_fallback')
        elif (route == 'permitted_fallback') != \
                (source == 'permitted_fallback'):
            problems.append(
                'competitor ' + vid + ' comments route '
                'disagrees with artifact source')
        rows = doc.get('comments')
        if not isinstance(rows, list):
            problems.append(
                'competitor ' + vid + ' comments artifact '
                'holds no comments list')
            continue
        if count is not None and len(rows) != count:
            problems.append(
                'competitor ' + vid + ' comments count is '
                'recorded as ' + str(count) + ' but the '
                'artifact preserves ' + str(len(rows))
                + ' — the recorded count must be the '
                'evidence actually held (zero recorded '
                'honestly as zero)')
        for comment in rows:
            text = comment.strip() \
                if isinstance(comment, str) else ''
            if isinstance(comment, dict):
                text = next(
                    (comment[k].strip() for k in
                     ('text', 'comment', 'body', 'content')
                     if isinstance(comment.get(k), str)
                     and comment[k].strip()), '')
            if not text:
                problems.append(
                    'competitor ' + vid + ' comments '
                    'artifact carries a comment row with '
                    'no text — empty rows do not count as '
                    'comment evidence')
                break
    return problems


def _comparison_evidence_errors(entry, base=None,
                                record_path=None, ep_num=None):
    """The comparison seal's evidence check (finding 1).

    Every open entry (era deletion families 5+6); closed
    packets are hash-only and never reach it. The
    per-competitor floor (_comparison_floor_problems)
    binds every open entry. An applicable register row
    waiving M1 for this record's comparison stage stands
    in place of the floor. The gating producer recomputes
    this same function for release.
    """
    by_id, register_errors = _load_register()
    if register_errors:
        return ["stage 'comparison' M1 evidence cannot be "
                'judged: the exceptions register is '
                'defective: ' + '; '.join(register_errors)
                + ' (docs/STAGE_RULES.md, M1)']
    for row_id in sorted(by_id or {}):
        if (by_id[row_id] or {}).get('rule') != 'M1':
            continue
        _row, problems, _errs = _applicable_rows(
            row_id, 'M1', record_path, 'comparison',
            _applicability_date(entry))
        if not problems:
            return []
    return ["stage 'comparison' M1 evidence: " + p
            + ' — the comparison seal requires, per '
            'selected competitor, a typed hash-bound '
            'transcript artifact or a recorded '
            'no-captions record AND a comments '
            'artifact from the standing commentThreads '
            'route with its recorded count (zero '
            'recorded honestly as zero), bound in the '
            "entry's comparison_evidence, or an "
            'exceptions-register row waiving M1 for '
            'this record (docs/STAGE_RULES.md, M1; '
            'verifier item 2, 2026-12-10; era deletion '
            'family 6)'
            for p in _comparison_floor_problems(entry, base)]

# ------------------------------------------------------------------
# Claim verification before text lock (E18 B-3; rule X8).
# The factual/claim pass must COMPLETE before the text
# locks: for every open entry the
# text_lock entry binds entry['claim_verification']
# {artifact, sha256} to a typed artifact
# (timeledger.claim-verification.v1) recording, per
# claim, a verdict against its source, bound by hash to
# the exact narration bytes being locked and dated on or
# before the lock. Any unsupported/unresolved claim
# refuses the seal — a wrong figure fails here, before
# narration, scenes and render spend anything.
# ------------------------------------------------------------------

_CLAIM_VERDICTS = ('supported', 'confirmed',
                   'corrected', 'removed')


_CONVERSION_CHECKS = None


def _conversion_checks():
    """The frozen conversion-checks module (X3 narration
    numbers), loaded lazily like lean_contract — the
    figure/ledger machinery has one home and X8 reuses
    it instead of re-implementing number binding."""
    global _CONVERSION_CHECKS
    if _CONVERSION_CHECKS is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            'conversion_checks',
            _frozen_tools_dir() / 'conversion_checks.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _CONVERSION_CHECKS = mod
    return _CONVERSION_CHECKS


# Exemption reason codes (verification round-2 Batch 2,
# item 6): free-text figure/claim exemptions are deleted
# — "ok" exempted anything. An exemption stands only on
# a fixed reason code whose shape the gate can check, or
# on an applicable exceptions-register row (rule
# 'X8-EXEMPTION', this record, text_lock stage).
_CLAIM_EXEMPTION_CODES = ('not-in-narration',
                          'duplicate-of-verified')
_FIGURE_EXEMPTION_CODES = ('date', 'episode-number',
                           'section-reference',
                           'page-reference')


def _exemption_problem(row, codes, record_path, entry):
    """None when the exemption row stands, else why not."""
    if row.get('reason_code') in codes:
        return None
    register = row.get('register')
    if isinstance(register, str) and register.strip():
        _row, problems, _errs = _applicable_rows(
            register, 'X8-EXEMPTION', record_path,
            'text_lock', _applicability_date(entry))
        if not problems:
            return None
        return ('register exemption ' + register
                + ' does not apply here ('
                + ', '.join(problems) + ')')
    return ('free-text exemption reason '
            + repr(row.get('reason'))
            + ' does not exempt — an exemption needs a '
            'reason_code in {' + ', '.join(codes)
            + '} or an applicable X8-EXEMPTION '
            'exceptions-register row')


def _fabricated_locator(locator):
    """A URL that cannot be a real source by construction
    (example.invalid and kin) — shape-only acceptance
    waved these through (Batch 2 item 5)."""
    if not isinstance(locator, str):
        return False
    match = re.match(r'https?://([^/\s]+)',
                     locator.strip(), re.IGNORECASE)
    if not match:
        return False
    host = match.group(1).split(':')[0].casefold()
    return host in ('example.com', 'example.org',
                    'example.net', 'localhost') \
        or host.endswith(('.invalid', '.example',
                          '.test', '.localhost'))


def _pinpoint_norm(text):
    folded = (text.replace('\u201c', '"')
              .replace('\u201d', '"')
              .replace('\u2018', "'")
              .replace('\u2019', "'")
              .replace('\u2014', '-')
              .replace('\u2013', '-'))
    return re.sub(r'\s+', ' ', folded).strip().casefold()


def _bound_packet_bytes(base, binding, label, problems):
    """Bytes of a hash-bound packet file, or None with
    the problem recorded."""
    artifact = binding.get('artifact') \
        if isinstance(binding, dict) else None
    path = _packet_file(base, artifact) \
        if isinstance(artifact, str) else None
    if path is None:
        problems.append(label + ' ' + repr(artifact)
                        + ' is not a preserved packet file')
        return None
    raw = path.read_bytes()
    if binding.get('sha256') != _digest(raw):
        problems.append(label + ' SHA-256 does not match '
                        'the preserved bytes')
        return None
    return raw


def _source_evidence_problems(doc, claims, base,
                              entry_date=None):
    """Source authenticity (Batch 2 item 5): shape-only
    locator acceptance ends. The artifact carries
    `sources`: one source-evidence record per source
    {id, locator, snapshot {artifact, sha256}, pinpoint
    [, transcription {artifact, sha256}]} — the fetched
    snapshot (or, for archive/print, the preserved
    snapshot/photo) hash-bound in the packet, and the
    quoted pinpoint substring-matching the snapshot text
    (or its transcription, for a binary snapshot/photo).
    Every non-removed claim references its source by
    `source_evidence` id. A fabricated URL and an
    invented pinpoint with no snapshot fail here.
    Returns (problems, sources_by_id, claim_source)."""
    problems = []
    by_id = {}
    claim_source = {}
    sources = doc.get('sources')
    if sources is not None and not isinstance(sources, list):
        problems.append('artifact sources is not a list of '
                        'source-evidence records')
        sources = []
    seen_artifacts = {}
    seen_shas = {}
    seen_provenance_artifacts = {}
    seen_responses = {}
    for source in sources or []:
        if not isinstance(source, dict):
            problems.append('a source-evidence row is not '
                            'a record')
            continue
        sid = source.get('id')
        if not isinstance(sid, str) or not sid.strip():
            problems.append('a source-evidence row records '
                            'no id')
            continue
        if sid in by_id:
            problems.append('source ' + sid
                            + ' is recorded twice')
        by_id[sid] = source
        locator = source.get('locator')
        if not _is_source_locator(locator) \
                or _fabricated_locator(locator):
            problems.append(
                'source ' + sid + ' locator '
                + repr(locator) + ' is not a real source '
                'locator — a fabricated or placeholder '
                'locator verifies nothing')
        snapshot = source.get('snapshot')
        raw = _bound_packet_bytes(
            base, snapshot,
            'source ' + sid + ' snapshot', problems) \
            if isinstance(snapshot, dict) else None
        if not isinstance(snapshot, dict):
            problems.append(
                'source ' + sid + ' binds no snapshot '
                '{artifact, sha256} — a locator without '
                'the preserved source bytes is shape, '
                'not evidence')
        elif raw is not None:
            artifact = snapshot.get('artifact')
            sha = _digest(raw)
            for seen, key, label in (
                    (seen_artifacts, artifact, 'artifact'),
                    (seen_shas, sha, 'sha256')):
                other = seen.get(key)
                if other is not None and other != sid:
                    problems.append(
                        'sources ' + other + ' and ' + sid
                        + ' bind the same snapshot ' + label
                        + ' — one source-evidence file per '
                        'source')
                seen.setdefault(key, sid)
        # Audit 2026-12-11 (4 voices): a plausible invented
        # URL plus a self-written snapshot containing the
        # pinpoint passed. The snapshot must carry fetch
        # provenance from scripts/source_fetch.py: a
        # hash-bound provenance record {tool, url,
        # http_status, response_sha256, snapshot_sha256,
        # fetched_at} whose snapshot_sha256 matches the
        # bound snapshot. A hand-placed snapshot with no
        # provenance record refuses.
        provenance = source.get('provenance')
        praw = _bound_packet_bytes(
            base, provenance,
            'source ' + sid + ' provenance', problems) \
            if isinstance(provenance, dict) else None
        if not isinstance(provenance, dict):
            problems.append(
                'source ' + sid + ' binds no fetch provenance '
                '{artifact, sha256} — a hand-placed snapshot '
                'verifies nothing; fetch the source with '
                'scripts/source_fetch.py')
        elif praw is not None:
            try:
                prov = json.loads(praw.decode('utf-8'))
            except (UnicodeDecodeError, ValueError):
                prov = None
            if not isinstance(prov, dict) or prov.get(
                    'schema') != \
                    'timeledger.source-provenance.v1':
                problems.append(
                    'source ' + sid + ' provenance is not a '
                    'timeledger.source-provenance.v1 record '
                    '(scripts/source_fetch.py output)')
            else:
                if prov.get('tool') != \
                        'scripts/source_fetch.py':
                    problems.append(
                        'source ' + sid + ' provenance tool '
                        + repr(prov.get('tool')) + ' is not '
                        'scripts/source_fetch.py')
                purl = prov.get('url')
                if not isinstance(purl, str) \
                        or not re.match(r'https?://', purl) \
                        or _fabricated_locator(purl):
                    problems.append(
                        'source ' + sid + ' provenance url '
                        + repr(purl) + ' is not a fetched '
                        'source URL')
                elif isinstance(locator, str) \
                        and re.match(r'https?://',
                                     locator.strip()) \
                        and purl.strip() != locator.strip():
                    problems.append(
                        'source ' + sid + ' provenance url '
                        + repr(purl) + ' does not match its '
                        'locator ' + repr(locator))
                status = prov.get('http_status')
                if not isinstance(status, int) \
                        or isinstance(status, bool) \
                        or not 200 <= status < 300:
                    problems.append(
                        'source ' + sid + ' provenance '
                        'http_status ' + repr(status)
                        + ' is not a successful fetch')
                if not _is_sha256(prov.get('response_sha256')):
                    problems.append(
                        'source ' + sid + ' provenance '
                        'records no response_sha256')
                if raw is not None and prov.get(
                        'snapshot_sha256') != _digest(raw):
                    problems.append(
                        'source ' + sid + ' provenance '
                        'snapshot_sha256 does not match the '
                        'bound snapshot — the fetched record '
                        'is not this snapshot')
                if _parse_date(str(prov.get(
                        'fetched_at') or '')[:10]) is None:
                    problems.append(
                        'source ' + sid + ' provenance '
                        'records no fetched_at date')
                # Red-team 2026-12-11: final_url was never
                # read (cross-domain redirect passed),
                # fetched_at was unbounded (2099/1700
                # passed), snapshot+provenance rewritten
                # together passed, and one fetch replayed
                # as another source passed.
                final_url = prov.get('final_url')
                url_domain = _registrable_domain(purl)
                final_domain = _registrable_domain(
                    final_url)
                if final_domain is None:
                    problems.append(
                        'source ' + sid + ' provenance '
                        'final_url ' + repr(final_url)
                        + ' is not a fetched http(s) URL')
                elif url_domain is not None and \
                        final_domain != url_domain and \
                        final_domain not in \
                        _SOURCE_REDIRECT_ALLOWLIST.get(
                            url_domain, ()):
                    problems.append(
                        'source ' + sid + ' provenance '
                        'final_url ' + repr(final_url)
                        + ' lands on ' + final_domain
                        + ', a different registrable '
                        'domain than its url '
                        + repr(purl) + ' — a cross-domain '
                        'redirect is not this source '
                        'unless the pair is allowlisted')
                fetched = _parse_moment_strict(
                    prov.get('fetched_at'))
                if fetched is None:
                    problems.append(
                        'source ' + sid + ' provenance '
                        'fetched_at '
                        + repr(prov.get('fetched_at'))
                        + ' is not a timezone-aware '
                        'timestamp — a naive or date-only '
                        'fetch time proves no fetch moment')
                if fetched is not None:
                    fetched_day = fetched.date()
                    if fetched < datetime(
                            2020, 1, 1,
                            tzinfo=timezone.utc):
                        problems.append(
                            'source ' + sid + ' provenance '
                            'fetched_at '
                            + repr(prov.get('fetched_at'))
                            + ' predates this production '
                            '(before 2020-01-01) — not a '
                            'fetch made for this episode')
                    if entry_date is not None and \
                            fetched >= datetime(
                                entry_date.year,
                                entry_date.month,
                                entry_date.day,
                                tzinfo=timezone.utc) \
                            + timedelta(days=2):
                        problems.append(
                            'source ' + sid + ' provenance '
                            'fetched_at '
                            + repr(prov.get('fetched_at'))
                            + ' is after the verification '
                            'entry date '
                            + str(entry_date)
                            + ' — a source cannot be '
                            'fetched after it verifies')
                excerpt = prov.get('excerpt')
                if not isinstance(excerpt, bool):
                    problems.append(
                        'source ' + sid + ' provenance '
                        'records no excerpt flag — '
                        're-fetch with '
                        'scripts/source_fetch.py so the '
                        'record states whether the '
                        'snapshot is the full response '
                        'or an excerpt of it')
                elif excerpt and not (
                        isinstance(prov.get(
                            'excerpt_offset'), int)
                        and not isinstance(prov.get(
                            'excerpt_offset'), bool)
                        and prov['excerpt_offset'] >= 0):
                    # Red-team 2026-12-11 (second
                    # report): --excerpt bound an invented
                    # excerpt to a real fetch. The tool
                    # now verifies the excerpt occurs
                    # verbatim in the response and records
                    # its byte offset; no offset, no
                    # excerpt claim. (Offline validator
                    # cannot re-fetch; re-fetch comparing
                    # response_sha256 + offset audits it —
                    # residual in docs/DECISIONS.md.)
                    problems.append(
                        'source ' + sid + ' provenance '
                        'claims an excerpt but records '
                        'no excerpt_offset — the excerpt '
                        'was never proven to occur in '
                        'the fetched response')
                elif not excerpt and prov.get(
                        'snapshot_sha256') != prov.get(
                        'response_sha256'):
                    problems.append(
                        'source ' + sid + ' provenance '
                        'is not an excerpt, so its '
                        'snapshot must be the fetched '
                        'response itself '
                        '(snapshot_sha256 != '
                        'response_sha256) — a rewritten '
                        'snapshot under a real fetch '
                        'record verifies nothing')
                prov_artifact = provenance.get('artifact')
                other = seen_provenance_artifacts.get(
                    prov_artifact)
                if other is not None and other != sid:
                    problems.append(
                        'sources ' + other + ' and ' + sid
                        + ' bind the same provenance '
                        'artifact — one fetch record per '
                        'source-evidence row')
                seen_provenance_artifacts.setdefault(
                    prov_artifact, sid)
                response_sha = prov.get('response_sha256')
                if _is_sha256(response_sha):
                    # One document cited for several
                    # claims is legitimate (E19: one
                    # statute PDF, several excerpt rows,
                    # same url + response). The replay
                    # attack is the same response claimed
                    # under a DIFFERENT url.
                    prior = seen_responses.get(
                        response_sha)
                    if prior is not None and \
                            prior[0] != sid and \
                            prior[1] != purl:
                        problems.append(
                            'sources ' + prior[0]
                            + ' and ' + sid + ' claim '
                            'the same fetched response '
                            'under different urls '
                            + repr(prior[1]) + ' and '
                            + repr(purl)
                            + ' — one fetch replayed as '
                            'another source verifies '
                            'nothing')
                    seen_responses.setdefault(
                        response_sha, (sid, purl))
        pinpoint = source.get('pinpoint')
        if not isinstance(pinpoint, str) \
                or len(pinpoint.split()) < 4 \
                or len(pinpoint.strip()) < 20:
            problems.append(
                'source ' + sid + ' pinpoint '
                + repr(pinpoint) + ' is not a quoted '
                'pinpoint (at least 4 words / 20 '
                'characters of the source text)')
            continue
        texts = []
        if raw is not None:
            try:
                texts.append(raw.decode('utf-8'))
            except UnicodeDecodeError:
                pass
        transcription = source.get('transcription')
        if transcription is not None:
            traw = _bound_packet_bytes(
                base, transcription,
                'source ' + sid + ' transcription',
                problems)
            if traw is not None:
                try:
                    texts.append(traw.decode('utf-8'))
                except UnicodeDecodeError:
                    problems.append(
                        'source ' + sid + ' transcription '
                        'is not text')
        if raw is not None and not texts:
            problems.append(
                'source ' + sid + ' snapshot is not text '
                'and binds no transcription — the '
                'pinpoint cannot be checked against a '
                'photo alone')
        elif texts and not any(
                _pinpoint_norm(pinpoint)
                in _pinpoint_norm(text) for text in texts):
            problems.append(
                'source ' + sid + ' pinpoint does not '
                'appear in its preserved snapshot — an '
                'invented pinpoint verifies nothing')
    for claim in claims:
        if not isinstance(claim, dict):
            continue
        cid = claim.get('id')
        if not isinstance(cid, str) \
                or claim.get('verdict') == 'removed':
            continue
        ref = claim.get('source_evidence')
        source = by_id.get(ref) \
            if isinstance(ref, str) else None
        if source is None:
            problems.append(
                'claim ' + cid + ' references no '
                'source-evidence record (source_evidence '
                + repr(ref) + ') — every verified claim '
                'binds its preserved source snapshot + '
                'pinpoint')
            continue
        claim_source[cid] = source
        stated = claim.get('source')
        if stated is not None and (
                not isinstance(stated, str)
                or stated.strip()
                != str(source.get('locator')).strip()):
            problems.append(
                'claim ' + cid + ' source '
                + repr(stated) + ' does not match its '
                'source-evidence locator '
                + repr(source.get('locator')))
    return problems, by_id, claim_source


def _claim_ledger_problems(doc, claims, entry, base,
                           record_path=None,
                           claim_source=None):
    """Batch C item 10 + verification round-2 Batch 2:
    the verification must cover the narration against
    the claim ledger, not merely list hand-written rows.
    The artifact binds the packet's claim-ledger.csv
    {artifact, sha256}; every verified claim id stands
    in the ledger, every ledger claim is verified or
    exempted on a reason code / register row (free text
    deleted) or removed/banned in the ledger's own
    status, ledger sources match the claim's
    source-evidence locator, and every figure in the
    locked narration — digit or spelled out — binds a
    ledger value (the X3 machinery), every bare year is
    accounted by a ledger claim or a date exemption,
    and every relative comparison is declared against a
    verified ledger claim. The E18 wrong-1779 shape
    fails here, before the lock."""
    problems = []
    binding = doc.get('claim_ledger')
    if not isinstance(binding, dict):
        return ['artifact binds no claim_ledger '
                '{artifact, sha256} — verification '
                'without the ledger verifies nothing']
    artifact = binding.get('artifact')
    path = _packet_file(base, artifact) \
        if isinstance(artifact, str) else None
    if path is None:
        return ['claim_ledger artifact ' + repr(artifact)
                + ' is not a preserved packet file']
    raw = path.read_bytes()
    if binding.get('sha256') != _digest(raw):
        return ['claim_ledger SHA-256 does not match the '
                'preserved bytes']
    text = raw.decode('utf-8', errors='replace')
    reader = csv.DictReader(io.StringIO(text))
    fields = reader.fieldnames or []
    if 'claim_id' not in fields or 'claim' not in fields:
        return ['claim ledger carries no '
                'claim_id,claim header']
    ledger = {}
    for row in reader:
        cid = (row.get('claim_id') or '').strip()
        if not cid:
            continue
        if cid in ledger:
            problems.append(
                'claim ledger lists ' + cid + ' twice')
        ledger[cid] = row
    if not ledger:
        problems.append('claim ledger lists no claims')
    verified = {c.get('id') for c in claims
                if isinstance(c, dict)}
    for cid in sorted(verified - set(ledger)):
        problems.append(
            'claim ' + str(cid) + ' is verified but '
            'stands in no claim-ledger row')
    narration_rel = entry.get('artifact')
    narration_path = _packet_file(base, narration_rel) \
        if isinstance(narration_rel, str) else None
    narration = narration_path.read_text(
        encoding='utf-8', errors='replace') \
        if narration_path is not None else None
    exempted = set()
    for row in doc.get('exempted') or []:
        if not isinstance(row, dict) \
                or not isinstance(row.get('id'), str):
            problems.append('an exempted row records no '
                            'claim id')
            continue
        cid = row['id']
        problem = _exemption_problem(
            row, _CLAIM_EXEMPTION_CODES, record_path,
            entry)
        if problem is None \
                and row.get('reason_code') \
                == 'duplicate-of-verified' \
                and row.get('of') not in verified:
            problem = ('duplicate-of-verified exemption '
                       'names no verified claim (of: '
                       + repr(row.get('of')) + ')')
        if problem is None \
                and row.get('reason_code') \
                == 'not-in-narration' \
                and narration is not None \
                and cid in ledger \
                and _pinpoint_norm(
                    ledger[cid].get('claim') or '') \
                and _pinpoint_norm(
                    ledger[cid].get('claim') or '') \
                in _pinpoint_norm(narration):
            problem = ('not-in-narration exemption but '
                       'the ledger claim text stands in '
                       'the locked narration')
        if problem is not None:
            problems.append('ledger claim ' + cid
                            + ' exemption: ' + problem)
        else:
            exempted.add(cid)
    for cid, row in sorted(ledger.items()):
        status = (row.get('status') or '').strip().casefold()
        if cid not in verified and cid not in exempted \
                and status not in ('removed', 'banned',
                                   'rejected'):
            problems.append(
                'ledger claim ' + cid + ' is not '
                'verified and not exempted on a reason '
                'code or register row — every ledger '
                'claim is accounted for before the lock')
        if status not in ('removed', 'banned', 'rejected') \
                and 'source' in fields:
            source = (claim_source or {}).get(cid)
            if source is not None:
                if (row.get('source') or '').strip() \
                        != str(source.get(
                            'locator')).strip():
                    problems.append(
                        'ledger claim ' + cid + ' source '
                        + repr(row.get('source'))
                        + ' does not match its '
                        'source-evidence locator '
                        + repr(source.get('locator')))
            elif not _is_source_locator(
                    row.get('source')) \
                    or _fabricated_locator(
                        row.get('source')):
                problems.append(
                    'ledger claim ' + cid + ' source '
                    + repr(row.get('source')) + ' is not '
                    'a real locator')
    # Narration figures bind the ledger (X3 machinery):
    # digit and spelled-out figures, bare years, and
    # relative comparisons. A missing narration file is
    # reported by the caller and fails closed there —
    # never a silent skip of this accounting.
    if narration is not None:
        cc = _conversion_checks()
        # Figure exemptions: reason code or register row
        # only, matched to the exact written figure, and
        # the code must fit the figure's shape (a million
        # cannot be date-exempted).
        exemptions = {}
        date_years = set()
        for row in doc.get('figure_exemptions') or []:
            if not isinstance(row, dict) \
                    or not isinstance(
                        row.get('figure'), str) \
                    or not row['figure'].strip():
                problems.append(
                    'a figure_exemptions row records no '
                    'figure')
                continue
            written = row['figure'].strip()
            problem = _exemption_problem(
                row, _FIGURE_EXEMPTION_CODES,
                record_path, entry)
            if problem is not None:
                problems.append(
                    'figure ' + repr(written)
                    + ' exemption: ' + problem)
                continue
            exemptions[_pinpoint_norm(written)] = row
            if row.get('reason_code') == 'date':
                for _w, value in cc.years_in(written):
                    date_years.add(value)
                if re.fullmatch(r'\d{4}', written):
                    date_years.add(float(written))
        # Comparisons: declared against a verified
        # ledger claim, phrase exact.
        declared_comparisons = []
        for row in doc.get('comparisons') or []:
            if not isinstance(row, dict) \
                    or not isinstance(
                        row.get('phrase'), str) \
                    or row.get('claim_id') not in verified \
                    or row.get('claim_id') not in ledger:
                problems.append(
                    'a comparisons row must name the '
                    'exact phrase and a verified ledger '
                    'claim_id: ' + repr(row))
                continue
            declared_comparisons.append(row['phrase'])
        values = cc.ledger_values_from_csv(text)
        accounted_years = set(
            cc.ledger_years_from_csv(text)) | date_years
        verdict, findings = cc.x3_narration_numbers(
            narration, values,
            spoken_figures=doc.get('spoken_figures'),
            comparisons=declared_comparisons,
            accounted_years=accounted_years)
        if verdict != 'PASS':
            # Written forms an exemption may cover: the
            # narration's own figures/years, exact match.
            written_forms = {}
            for written, value, _d, _s in \
                    cc.figures_in(narration) \
                    + cc.spelled_figures_in(narration):
                written_forms[_pinpoint_norm(written)] = \
                    value
            for written, value in cc.years_in(narration):
                written_forms[_pinpoint_norm(written)] = \
                    value
            for finding in findings:
                match = re.search(
                    r"narration (?:figure|year) '([^']*)'",
                    finding)
                row = exemptions.get(_pinpoint_norm(
                    match.group(1))) if match else None
                if row is not None:
                    code = row.get('reason_code')
                    value = written_forms.get(
                        _pinpoint_norm(match.group(1)))
                    fits = code is None or (
                        code == 'date' and value
                        is not None
                        and 1000 <= value <= 2099) or (
                        code in ('episode-number',
                                 'section-reference',
                                 'page-reference')
                        and value is not None
                        and float(value).is_integer()
                        and abs(value) < 1000)
                    if fits:
                        continue
                    problems.append(
                        'figure ' + repr(match.group(1))
                        + ' exemption reason_code '
                        + repr(code) + ' does not fit '
                        'this figure')
                    continue
                problems.append(
                    'narration figure unaccounted: '
                    + finding)
            if verdict == 'INCOMPLETE' and not findings:
                problems.append(
                    'narration figures cannot bind: '
                    'the claim ledger states no values')
    return problems


def _claim_verification_errors(entry, base=None,
                               record_path=None,
                               ep_num=None):
    """The text_lock seal's claim-verification check (X8).

    Every open entry (era deletion family 6); closed
    packets are hash-only. A register row
    waiving X8 stands in place of the artifact only
    narrowed (Batch 2 item 6): stage-scoped to this
    record's text_lock, carrying a parseable `approved`
    date, and named in docs/DECISIONS.md — the whole
    check cannot be waived silently.
    """
    by_id, register_errors = _load_register()
    if register_errors:
        return ["stage 'text_lock' X8 claim verification "
                'cannot be judged: the exceptions '
                'register is defective: '
                + '; '.join(register_errors)
                + ' (docs/STAGE_RULES.md, X8)']
    for row_id in sorted(by_id or {}):
        row = by_id[row_id] or {}
        if row.get('rule') != CLAIM_VERIFICATION_RULE:
            continue
        _row, problems, _errs = _applicable_rows(
            row_id, CLAIM_VERIFICATION_RULE, record_path,
            'text_lock', _applicability_date(entry))
        if problems:
            continue
        _path, row_stage = _row_path_stage(row.get('path'))
        if row_stage != 'text_lock':
            continue
        if _parse_date(row.get('approved')) is None:
            continue
        decisions = _register_path().parent \
            / 'DECISIONS.md'
        try:
            named = re.search(
                r'\b' + re.escape(row_id) + r'\b',
                decisions.read_text(
                    encoding='utf-8',
                    errors='replace')) is not None
        except OSError:
            named = False
        if named:
            return []
    prefix = "stage 'text_lock' X8 claim verification: "
    suffix = (' — the text_lock seal requires a completed '
              'claim-verification artifact bound to the '
              'locked narration bytes, every claim '
              'supported/corrected/removed against its '
              'preserved source snapshot + pinpoint, or '
              'a stage-scoped, dated, DECISIONS-named '
              'register row waiving X8 for this record '
              '(docs/STAGE_RULES.md, X8; '
              'docs/DECISIONS.md, 2026-12-10 claim '
              'verification before text lock)')
    binding = entry.get('claim_verification') \
        if isinstance(entry, dict) else None
    if not isinstance(binding, dict):
        return [prefix + 'the text_lock entry carries no '
                'claim_verification record {artifact, '
                'sha256} — factual verification completes '
                'before the text locks, not after '
                'narration and scenes' + suffix]
    problems = []
    artifact = binding.get('artifact')
    path = _packet_file(base, artifact) \
        if isinstance(artifact, str) else None
    if path is None:
        return [prefix + 'claim_verification artifact '
                + repr(artifact) + ' is not a preserved '
                'packet file' + suffix]
    raw = path.read_bytes()
    if binding.get('sha256') != _digest(raw):
        return [prefix + 'claim_verification artifact '
                'SHA-256 does not match the preserved '
                'bytes' + suffix]
    try:
        doc = json.loads(raw.decode('utf-8'))
    except (UnicodeDecodeError, ValueError) as exc:
        return [prefix + 'claim_verification artifact is '
                'unreadable: ' + str(exc) + suffix]
    if not isinstance(doc, dict) or doc.get('schema') \
            != 'timeledger.claim-verification.v1':
        problems.append('artifact is not typed '
                        'timeledger.claim-verification.v1')
        doc = doc if isinstance(doc, dict) else {}
    entry_date = _applicability_date(entry)
    day = _parse_date(doc.get('date'))
    if day is None:
        problems.append('artifact records no parseable '
                        'date')
    elif entry_date is not None and day > entry_date:
        problems.append(
            'artifact is dated ' + str(day) + ', after '
            'the text_lock entry — verification completes '
            'before the lock, not after')
    # Bound to the exact narration being locked: a
    # verification of an earlier draft proves nothing
    # about this text (the E18 B-3 shape).
    narration_rel = entry.get('artifact')
    narration_path = _packet_file(base, narration_rel) \
        if isinstance(narration_rel, str) else None
    if narration_path is None:
        # Batch 2 item 6: a missing narration file fails
        # closed — it used to skip the hash binding and
        # the whole figure accounting silently.
        problems.append(
            'locked narration artifact '
            + repr(narration_rel) + ' is not a preserved '
            'packet file — X8 cannot verify claims or '
            'figures against a missing narration')
    else:
        actual = _digest(narration_path.read_bytes())
        if doc.get('narration_sha256') != actual:
            problems.append(
                'artifact narration_sha256 does not match '
                'the locked narration bytes — the '
                'verification was run on a different text')
    claims = doc.get('claims')
    if not isinstance(claims, list) or not claims:
        problems.append('artifact carries no claims list '
                        '— an empty verification verifies '
                        'nothing')
        claims = []
    seen = set()
    for claim in claims:
        if not isinstance(claim, dict):
            problems.append('a claim row is not a record')
            continue
        cid = claim.get('id')
        if not isinstance(cid, str) or not cid.strip():
            problems.append('a claim row records no id')
            continue
        if cid in seen:
            problems.append('claim ' + cid + ' is '
                            'verified twice')
        seen.add(cid)
        verdict = claim.get('verdict')
        if verdict not in _CLAIM_VERDICTS:
            problems.append(
                'claim ' + cid + ' verdict is '
                + repr(verdict) + ' — only '
                'supported/corrected/removed may lock; '
                'an unsupported or unresolved claim '
                'blocks the text lock')
    unresolved = doc.get('unresolved')
    if unresolved:
        problems.append('artifact records unresolved '
                        'claims: ' + repr(unresolved))
    source_problems, _sources, claim_source = \
        _source_evidence_problems(
            doc, claims, base,
            # fetched_at bounds to the verification
            # artifact's own date; a future-dated
            # artifact is refused above against the
            # entry date.
            entry_date=day or entry_date)
    problems.extend(source_problems)
    problems.extend(_claim_ledger_problems(
        doc, claims, entry, base,
        record_path=record_path,
        claim_source=claim_source))
    return [prefix + p + suffix for p in problems]


# ------------------------------------------------------------------
# Gate-1 demand evidence (verifier item 4; rule T6). The
# demand policy (DECISIONS 2026-12-10) required dated
# autocomplete + Trends + outlier evidence before a topic
# locks, but nothing machine-checked it: the topic seal
# attested T1-T5 and the evidence lived in prose. From
# every open entry the topic entry must bind the
# three artifacts the Gate-1 scripts already write
# (scripts/gate1_autocomplete.py / gate1_trends.py /
# gate1_outlier.py, typed schemas below) by path + SHA-256
# in entry['demand_evidence'], each artifact dated, typed
# and recorded for the entry's exact target query — or an
# exceptions-register row waiving T6 for this record's topic
# stage. Existence and integrity only, never quality: an
# empty suggestions list is recorded negative evidence, and
# whether negative evidence may lock stays the human /
# waiver decision the policy names.
# ------------------------------------------------------------------

_DEMAND_EVIDENCE_KINDS = {
    'autocomplete': ('timeledger.gate1-autocomplete.v1',
                     'suggestions'),
    'trends': ('timeledger.gate1-trends.v1', 'values'),
    'outlier': ('timeledger.gate1-outlier.v1', 'videos'),
}


def _demand_evidence_errors(entry, base=None,
                            record_path=None, ep_num=None,
                            already_sealed=False):
    """The topic seal's demand-evidence check (rule T6).

    Every open entry (era deletion family 6); closed
    packets are hash-only. An applicable register row
    waiving T6 for this
    record's topic stage stands in place of all three
    artifacts.
    """
    # Red-team 2026-12-11: an agent-written T6 register
    # row waived demand with no evidence. Topic-first is
    # the owner's supreme rule — no register row bypasses
    # proven-audience evidence.
    prefix = "stage 'topic' T6 demand evidence: "
    suffix = (' — the topic seal requires one strong '
              'signal: a dated, typed, hash-bound outlier '
              'artifact for the exact target query meeting '
              'the proven-audience floor (docs/RULES.md '
              'K25, the one home of the floor numbers; '
              'autocomplete/Trends are advisory), or an '
              'exceptions-register row waiving T6 for this '
              'record (docs/STAGE_RULES.md, T6; '
              'docs/DECISIONS.md, 2026-12-10 demand '
              'evidence)')
    evidence = entry.get('demand_evidence') \
        if isinstance(entry, dict) else None
    if not isinstance(evidence, dict):
        return [prefix + 'the topic entry carries no '
                'demand_evidence record {query, outlier}' + suffix]
    problems = []
    _kind_marks = []
    query = evidence.get('query')
    if not isinstance(query, str) or not query.strip():
        problems.append('demand_evidence records no exact '
                        'target query')
        query = ''
    query = query.strip()
    entry_date = _applicability_date(entry)
    outlier_doc = None
    for kind, (schema, content_field) in \
            _DEMAND_EVIDENCE_KINDS.items():
        _kind_marks.append((kind, len(problems)))
        binding = evidence.get(kind)
        if not isinstance(binding, dict):
            if kind == 'outlier':
                problems.append(
                    'no outlier artifact is bound '
                    '(demand_evidence.outlier '
                    '{artifact, sha256})')
            continue
        artifact = binding.get('artifact')
        path = _packet_file(base, artifact) \
            if isinstance(artifact, str) else None
        if path is None:
            problems.append(
                kind + ' artifact ' + repr(artifact)
                + ' is not a preserved packet file')
            continue
        raw = path.read_bytes()
        if binding.get('sha256') != _digest(raw):
            problems.append(
                kind + ' artifact SHA-256 does not match '
                'the preserved bytes')
            continue
        try:
            doc = json.loads(raw.decode('utf-8'))
        except (UnicodeDecodeError, ValueError) as exc:
            problems.append(kind + ' artifact is unreadable: '
                            + str(exc))
            continue
        if not isinstance(doc, dict) \
                or doc.get('schema') != schema:
            problems.append(
                kind + ' artifact is not typed ' + schema
                + ' (the Gate-1 script output shape)')
            continue
        # Audit 2026-12-11: hand-written JSON with the right
        # schema and a made-up item passed. The artifact must
        # carry its producer record (scripts/gate1_*.py via
        # yt_revival.producer): tool, inputs bound to the
        # artifact query, inputs hash, produced_at.
        producer = doc.get('producer')
        want_tool = 'scripts/gate1_' + kind + '.py'
        if not isinstance(producer, dict) \
                or producer.get('tool') != want_tool:
            problems.append(
                kind + ' artifact carries no producer record '
                'from ' + want_tool + ' — a hand-written '
                'demand artifact verifies nothing')
        else:
            inputs = producer.get('inputs')
            if not isinstance(inputs, dict) \
                    or inputs.get('query') != doc.get('query'):
                problems.append(
                    kind + ' artifact producer inputs do not '
                    'bind its query')
            elif producer.get('inputs_sha256') != _digest(
                    json.dumps(inputs, sort_keys=True)
                    .encode()):
                problems.append(
                    kind + ' artifact producer inputs_sha256 '
                    'does not match its inputs')
            if _parse_date(str(producer.get(
                    'produced_at') or '')[:10]) is None:
                problems.append(
                    kind + ' artifact producer records no '
                    'produced_at date')
            # Red-team 2026-12-11: a copied producer
            # block over invented items passed — only
            # the inputs were hashed. The producer must
            # bind the payload itself (whole artifact
            # minus the producer block), so swapping
            # the recorded result under a real producer
            # record refuses.
            payload = {k: v for k, v in doc.items()
                       if k != 'producer'}
            if producer.get('payload_sha256') != _digest(
                    json.dumps(payload, sort_keys=True)
                    .encode()):
                problems.append(
                    kind + ' artifact producer '
                    'payload_sha256 does not match its '
                    'recorded result — the payload was '
                    'swapped or hand-written under this '
                    'producer record')
        day = _parse_date(doc.get('date'))
        if day is None:
            problems.append(
                kind + ' artifact records no parseable date')
        elif entry_date is not None and day > entry_date:
            problems.append(
                kind + ' artifact is dated ' + str(day)
                + ', after the topic entry — demand '
                'evidence is recorded before the topic '
                'locks, not after')
        doc_query = doc.get('query')
        if not isinstance(doc_query, str) \
                or not doc_query.strip():
            problems.append(kind + ' artifact records no '
                            'query')
        elif query:
            # Trends / outlier judge the exact target
            # query; autocomplete judges its stem, so the
            # stem must prefix the exact query.
            stem = doc_query.strip().casefold()
            exact = query.casefold()
            if kind == 'autocomplete':
                if not exact.startswith(stem):
                    problems.append(
                        'autocomplete stem ' + repr(doc_query)
                        + ' does not prefix the exact target '
                        'query ' + repr(query))
                # Red-team 2026-12-11: one stem artifact
                # replayed for a different exact query
                # sharing the stem. The recorded
                # suggestions must contain the exact
                # target query itself.
                suggestions = doc.get('suggestions')
                if not isinstance(suggestions, list) or \
                        exact not in [
                            str(s).strip().casefold()
                            for s in suggestions]:
                    problems.append(
                        'autocomplete suggestions do not '
                        'contain the exact target query '
                        + repr(query) + ' — a stem '
                        'artifact recorded for another '
                        'query verifies nothing here')
            elif stem != exact:
                problems.append(
                    kind + ' artifact was recorded for '
                    + repr(doc_query) + ', not the exact '
                    'target query ' + repr(query))
        if not isinstance(doc.get(content_field), list):
            problems.append(
                kind + ' artifact carries no ' + content_field
                + ' list — the recorded result itself is '
                'missing')
        if kind == 'trends' and not (
                isinstance(doc.get('direction'), str)
                and doc['direction'].strip()):
            problems.append(
                'trends artifact records no direction')
        if kind == 'outlier':
            outlier_doc = doc
            if not isinstance(
                    doc.get('small_channel_outliers'), list):
                problems.append(
                    'outlier artifact carries no '
                    'small_channel_outliers list')
    # Advisory Trends/autocomplete problems never block.
    if _kind_marks:
        _keep = problems[:_kind_marks[0][1]]
        for _i, (_kind, _start) in enumerate(_kind_marks):
            _end = (_kind_marks[_i + 1][1]
                    if _i + 1 < len(_kind_marks)
                    else len(problems))
            if _kind == 'outlier':
                _keep += problems[_start:_end]
        problems = _keep
    if outlier_doc is not None:
        rows = [r for r in outlier_doc.get('videos') or []
                if isinstance(r, dict)]
        import math as _math
        def _pos_int(v):
            return v if isinstance(v, int) \
                and not isinstance(v, bool) \
                and 0 < v < 10**12 else None
        def _views(r):
            return _pos_int(r.get('views')) or 0
        _terms = [w for w in re.findall(
            r'[a-z0-9]+', query.lower())
            if len(w) > 2 and w not in (
                'the', 'what', 'were', 'was', 'how',
                'why', 'did', 'does')]
        # Relevance (2026-12-11, E19): a comparable is
        # relevant when its title or description carries
        # a query term OR a declared topic subject term
        # (demand_evidence.subject_terms, e.g. "national
        # currency" for the Greenbacks leader whose title
        # never says "greenbacks"). Subject terms are
        # hash-bound in the sealed entry and must appear
        # in the topic brief artifact, so declaring an
        # unrelated term ("funny cats") refuses; an
        # unrelated comparable with no declared term
        # still refuses.
        _subject = evidence.get('subject_terms')
        _subject_terms = []
        if _subject is not None:
            if not isinstance(_subject, list) or not _subject \
                    or len(_subject) > 12 or any(
                        not isinstance(t, str)
                        or len(t.strip()) < 3
                        or len(t.strip()) > 60
                        for t in _subject):
                problems.append(
                    'demand_evidence.subject_terms must be '
                    'a list of 1-12 declared topic subject '
                    'terms (3-60 chars each)')
            else:
                _brief = ''
                _bp = _packet_file(
                    base, entry.get('artifact')) \
                    if isinstance(entry, dict) else None
                if _bp is not None:
                    _brief = _bp.read_text(
                        encoding='utf-8',
                        errors='replace').lower()
                for _t in _subject:
                    _t = _t.strip().lower()
                    _toks = [w for w in re.findall(
                        r'[a-z0-9]+', _t) if len(w) > 2]
                    if _brief and _t not in _brief and not (
                            _toks and all(
                                w in _brief for w in _toks)):
                        problems.append(
                            'declared subject term '
                            + repr(_t) + ' does not appear '
                            'in the topic brief artifact — '
                            'subject terms declare the '
                            'topic, they do not invent one')
                    else:
                        _subject_terms.append(_t)
        def _relevant(r):
            text = (str(r.get('title') or '') + ' '
                    + str(r.get('description')
                          or '')).lower()
            if not text.strip():
                return False
            if not _terms and not _subject_terms:
                return True
            if any(w in text for w in _terms):
                return True
            for _t in _subject_terms:
                if _t in text:
                    return True
                _toks = [w for w in re.findall(
                    r'[a-z0-9]+', _t) if len(w) > 2]
                if _toks and all(w in text for w in _toks):
                    return True
            return False
        def _small(r):
            v, s = _pos_int(r.get('views')), \
                _pos_int(r.get('subscribers'))
            return bool(v and s and v >= 20000
                        and s < 100000
                        and v / s >= 3)  # computed, never declared
        proven = any(_relevant(r)
                     and _views(r) >= 45000
                     for r in rows) or any(
            _relevant(r) and _small(r) for r in rows)
        # Grandfather (2026-12-11, E19): a topic stage
        # sealed under prior gate code stays valid when
        # re-verified, provided the entry is exactly the
        # sealed entry (state seal verifies) and the
        # evidence bytes are unchanged — the hash-binding
        # checks above still run and refuse changed
        # evidence. Only the proven-audience floor /
        # relevance refusal is grandfathered; a new seal
        # (record time, or any entry differing from the
        # sealed one) faces the current rule in full.
        if not proven and not already_sealed:
            problems.append(
                'outlier evidence meets no proven-audience '
                'floor (best comparable '
                + str(max([_views(r) for r in rows],
                          default=0))
                + ' views; floor: docs/RULES.md K25) — a '
                'topic without '
                'proven large audience does not enter '
                'production')
    return [prefix + p + suffix for p in problems]


# ------------------------------------------------------------------
# Typed line evidence (scatter-audit Batch C, item 9;
# verification round-2 Batch 3, 2026-12-11). A
# hash-bound file is not evidence of WHAT was
# checked, and an agent-authored receipt is not
# evidence at all: the timeledger.line-* receipt
# schemas are DELETED. Every enforced item binds
# its producer / read-back artifact directly:
#   demand_evidence   Gate-1 script outputs (T6)
#   catalogue_updated series-catalogue snapshot
#   competitor_*      M1 transcript/comments binding
#   title             titles / publication-package file (1 title;
#                     3 only for Test & Compare >=3,000 expected impressions)
#   thumbnail         1 thumbnail image >=1280x720 decodable
#                     (3 only for Test & Compare, owner 2026-12-11)
#   claims_verified   X8 claim-verification artifact
#   quotes_verified   quotes_plan file
#   narration_two_part       tts-journal.jsonl, the exact file
#                     checks.tts_journal binds
#   alignment_checked narration-alignment/1 artifact,
#                     checks.narration_alignment
#   images_licences   pool.json (licence + provenance
#                     per asset; sha = preflight's
#                     pool_sha256 when bound)
#   scenes_built      still_preflight record (the
#                     bound preflight, self-hash true)
#   motion_checklist  shotlist.json (from E21; motion
#                     floors recomputed from templates,
#                     sha = preflight shotlist_sha256)
#   director_pass     build/direction.json (from E21;
#                     chapters/seam/hero holds judged)
#   sample_built      D12 completion manifest
#   factual_pass      D16 triage (hash-bound record)
#   render_complete   full-render record (the stage
#                     artifact, binding its run record)
#   final_checks      render run record gate_outcomes
#                     final_gates:final PASS on the film
#   cold_review       F7 triage (hash-bound record)
#   owner_viewing_*   timeledger.owner-approval.v1:
#                     verbatim owner message + date +
#                     film sha256 (item 8 below)
#   publish_scheduled youtube_upload_record (the
#                     upload tool's own record)
#   studio_order      youtube_studio_readback (the
#                     Studio/API read-back record)
# The same artifact file or sha256 bound to two
# distinct items refuses the seal, packet-wide
# across all stages (Batch 1). LINE_SHARED_EVIDENCE
# is empty: no producer is two items' evidence.
# docs/PRODUCTION-LINE.md states this contract; the
# tests pin doc against code.
# ------------------------------------------------------------------

LINE_SHARED_EVIDENCE = {}
# item -> producer artifact description(s) its
# evidence must be. No timeledger.line-* schema
# remains: a receipt ticking itself is refused by
# every validator below.
LINE_EVIDENCE_SCHEMAS = {
    'demand_evidence': (
        'timeledger.gate1-outlier.v1',),
    'catalogue_updated':
        ('series-catalogue snapshot',),
    'packaging':
        ('packaging.md (Title/Thumbnail/Hook lines)',),
    'previous_distribution':
        ('timeledger.distribution-48h.v1',),
    'competitor_transcripts_comments':
        ('comparison_evidence binding (M1)',),
    'content_gap':
        ('content-gap.md (covered/missed/angle rows)',),
    'angle_hook':
        ('angle-hook.md (angle + hook lines)',),
    'title': ('titles file (1 numbered title)',),
    'thumbnail':
        ('thumbnail image file (>=1280x720 decodable)',),
    'claims_verified':
        ('timeledger.claim-verification.v1',),
    'quotes_verified': ('quotes_plan JSON list',),
    'narration_two_part':
        ('tts-journal.jsonl (checks.tts_journal)',),
    'alignment_checked':
        ('narration-alignment/1 '
         '(checks.narration_alignment)',),
    'images_licences': ('pool.json',),
    'scenes_built': ('still_preflight record',),
    'motion_checklist':
        ('shotlist.json (motion floors recomputed)',),
    'director_pass':
        ('build/direction.json (chapters, seam, '
         'hero holds)',),
    'sample_built':
        ('timeledger.samples-completion-manifest.v1',),
    'factual_pass': ('factual_review triage (D16)',),
    'render_complete': ('full-render record',),
    'final_checks': ('render run record gate_outcomes',),
    'cold_review': ('cold_review triage (F7)',),
    'owner_viewing_approval':
        ('timeledger.owner-approval.v1',),
    'publish_scheduled': ('youtube_upload_record',),
    'studio_order': ('youtube_studio_readback',),
}


def _is_sha256(value):
    return isinstance(value, str) and re.fullmatch(
        r'[0-9a-f]{64}', value) is not None


_SOURCE_PLACEHOLDERS = frozenset({
    'not a source', 'source', 'sources', 'tbd', 'unknown',
    'n/a', 'na', 'none', 'ledger', 'see ledger',
    'claim ledger', 'the ledger', 'placeholder', 'todo',
    'x', '-', '—'})


def _is_source_locator(value):
    """A real source locator, not a placeholder string.

    Accepts a URL, or a named document/archive locator
    carrying a pinpoint (digit or section mark): e.g.
    'Act §§17-18, FRASER', 'NARA RG 56, box 12',
    'Annual Report 1895, p. LXIII'. Rejects placeholder
    strings ('not a source') and pointers back at our
    own ledger ('ledger C01, source p.1' — the ledger is
    the claim, not its source)."""
    if not isinstance(value, str):
        return False
    text = value.strip()
    if text.casefold() in _SOURCE_PLACEHOLDERS:
        return False
    if re.match(r'https?://[^\s/]+\.[^\s/]+', text):
        if _fabricated_locator(text):
            return False
        # Bare homepage/domain is not an original source
        # page: require a path beyond '/' (item page).
        m = re.match(r'https?://[^\s/]+(/[^\s]*)?', text)
        path = (m.group(1) or '') if m else ''
        return len(path.strip('/')) >= 2
    if re.match(r'(?i)(ledger|source|see)\b', text):
        return False
    words = re.findall(r'[A-Za-z]{2,}', text)
    return (len(text) >= 10 and len(words) >= 2
            and re.search(r'\d|§', text) is not None)


def _line_json(raw):
    try:
        doc = json.loads(raw.decode('utf-8'))
    except (UnicodeDecodeError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def _film_shas(entry, base, record=None):
    """Hashes a film-bound artifact may name: the stage
    entry's artifact/media, or (final_package) the
    full_render film it packages."""
    shas = set()
    for candidate in (entry,):
        if isinstance(candidate, dict):
            if _is_sha256(candidate.get('sha256')):
                shas.add(candidate['sha256'])
            if base is not None:
                media, _f = _json_media(base, candidate)
                if _is_sha256(media):
                    shas.add(media)
    if isinstance(record, dict):
        full = (record.get('stages') or {}).get(
            'full_render')
        if isinstance(full, dict):
            if _is_sha256(full.get('sha256')):
                shas.add(full['sha256'])
            if base is not None:
                media, _f = _json_media(base, full)
                if _is_sha256(media):
                    shas.add(media)
    return shas


def _binding_pair(binding):
    if isinstance(binding, dict) and isinstance(
            binding.get('artifact'), str) and isinstance(
            binding.get('sha256'), str):
        return (binding['artifact'], binding['sha256'])
    return None



def _license_family(lic):
    """The D4 licence family, from the ONE validator
    implementation (validate_shotlist._license_family),
    loaded by file location like the quote gate."""
    tools_dir = Path(__file__).resolve().parents[3] \
        / 'FROZEN_FORMAT_V1' / 'tools'
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'validate_shotlist', tools_dir / 'validate_shotlist.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module._license_family(lic)


IMAGE_ENFORCEMENT_FROM_EPISODE = 21
# RULES S06: period-accurate to about ten years. The typed
# gap is the whole rule — free-text period_justification
# never waives it (audit 2026-12-15: a modern asset under a
# 1974 line passed on its own justification sentence).
PERIOD_TOLERANCE_YEARS = 10
PRESENT_DAY_FROM_YEAR = 2020
_DECORATIVE_WORDS = ('decorative', 'atmosphere', 'texture',
                     'background', 'stock', 'mood')


def _image_enforcement_problems(aid, asset):
    """Period / identity / no-decorative enforcement for one
    pool asset (owner orders 2026-12-13: an image appears only
    if it shows the named person/place/document/object in
    that line, period-accurate; decorative/stock banned).
    From Episode 21 (E21 correction round 2, owner
    2026-12-15: E21 is unpublished and its modern assets
    under period lines are re-judged now; closed episodes
    never are). Each asset records: identity_as_read (read
    from the image itself) + audit_verdict PASS, the
    narration_line it serves, subject (the named thing shown,
    named in the identity read or the line), depicted_period
    [first_year, last_year] the image depicts and line_year
    (the year the line is about). A line year more than
    PERIOD_TOLERANCE_YEARS from the depicted period refuses
    regardless of any period_justification free text — the
    justification waiver is deleted (audit 2026-12-15).
    Typed present_day_line stands only where the line is
    present-day: line_year, when recorded, must be
    >= PRESENT_DAY_FROM_YEAR and within tolerance of the
    depicted period; with no line_year the depicted period
    itself must reach the present era. The flag never
    waives a historical line or an off-period asset.
    Source-page year binding (tenth audit 2026-12-15:
    15 of 53 E21 assets modern/relabelled — a Riyadh photo
    typed 1974 whose source page dates it 2023/24 — and
    the gate refused 0 of 53): every asset records
    source_year, the year the SOURCE PAGE states for the
    image, and source_date_text, that page's date line
    verbatim carrying the year; depicted_period must
    contain source_year. A typed period with no source
    year, or contradicting it, refuses. Filler text
    refuses: a period_justification field present at all
    (the deleted waiver's filler), an identity read with
    fewer than six distinct content words, or a source
    date text that is a placeholder (undated/unknown)."""
    problems = []
    def bad(msg):
        problems.append('pool asset ' + str(aid) + ' ' + msg)
    identity = asset.get('identity_as_read')
    if not isinstance(identity, str) or len(identity.strip()) < 20:
        bad('identity_as_read is missing or a shell — every '
            'image is identity-read from the image itself')
        identity = identity if isinstance(identity, str) else ''
    if identity and len(set(re.findall(
            r'[a-z]{3,}', identity.casefold()))) < 6:
        bad('identity_as_read is filler — fewer than six '
            'distinct content words read from the image; '
            'a generic caption is not an identity read')
    just = asset.get('period_justification')
    if isinstance(just, str) and just.strip():
        bad('period_justification is present — the free-text '
            'waiver is deleted and its filler text refuses; '
            'remove the field, period is judged on typed '
            'source_year/depicted_period/line_year only')
    if asset.get('audit_verdict') != 'PASS':
        bad('audit_verdict is not PASS — the identity audit '
            'does not stand')
    line = asset.get('narration_line')
    if not isinstance(line, str) or len(line.strip()) < 10:
        bad('narration_line is missing — an image with no '
            'line it serves is decorative')
        line = line if isinstance(line, str) else ''
    subject = asset.get('subject')
    if not isinstance(subject, str) or len(subject.strip()) < 3:
        bad('subject is missing — name the person/place/'
            'document/object the image shows')
        subject = ''
    low_subject = subject.casefold()
    if any(w in low_subject for w in _DECORATIVE_WORDS):
        bad('subject ' + repr(subject) + ' is decorative/'
            'atmosphere — banned (owner 2026-12-13); abstract '
            'lines get a diagram/chart/map')
    if subject:
        tokens = [t for t in re.findall(r'[a-z]{3,}',
                                         low_subject)]
        haystack = (identity + ' ' + line).casefold()
        if tokens and not any(t in haystack for t in tokens):
            bad('subject ' + repr(subject) + ' is named in '
                'neither identity_as_read nor narration_line '
                '— the image does not show the named thing')
    # Period evidence citation (synthesis 2026-12-15): the
    # depicted_period claim must cite its source page in the
    # pool record — a typed period with no source evidence
    # is a self-report, not evidence. No live-network check
    # (non-deterministic at render); the citation is bound
    # at pool seal and verified present here.
    src = asset.get('source_page_url')
    if not isinstance(src, str) or not src.startswith(
            ('http://', 'https://')):
        bad('source_page_url is missing — depicted_period '
            'must cite source evidence (Commons/archive '
            'page) in the pool record')
    prov = asset.get('license_provenance')
    if isinstance(prov, str) and 'arkivism' in prov.casefold():
        bad('license_provenance points at Arkivism — '
            'discovery only; the licence binds from the '
            'ORIGINAL source page')
    if _license_family(asset.get('license')) \
            == 'generated in-house':
        return problems
    period = asset.get('depicted_period')
    years = None
    if isinstance(period, (list, tuple)) and len(period) == 2 \
            and all(isinstance(y, int) and not isinstance(y, bool)
                    for y in period) and period[0] <= period[1]:
        years = (period[0], period[1])
    elif isinstance(period, int) and not isinstance(period, bool):
        years = (period, period)
    if years is None:
        bad('depicted_period is missing or malformed — '
            'record [first_year, last_year] the image depicts')
        return problems
    # Source-page year binding: depicted_period is a typed
    # claim; source_year + the page's verbatim date line are
    # its evidence. A relabelled period (typed 1974, source
    # page 2023) contradicts its own source and refuses.
    source_year = asset.get('source_year')
    date_text = asset.get('source_date_text')
    if not isinstance(source_year, int) \
            or isinstance(source_year, bool):
        bad('source_year is missing — record the year the '
            'source page states for this image; a typed '
            'depicted_period alone is a relabel, not '
            'evidence')
    else:
        if not years[0] <= source_year <= years[1]:
            bad('source page dates this image ' +
                str(source_year) + ' but depicted_period '
                'claims ' + str(years[0]) + '-' +
                str(years[1]) + ' — relabelled period '
                'refuses; anachronistic imagery refuses')
        if not isinstance(date_text, str) \
                or str(source_year) not in date_text:
            bad('source_date_text does not carry source_year '
                + str(source_year) + ' — record the source '
                'page date line verbatim')
    if isinstance(date_text, str) and re.search(
            r'\b(undated|unknown|no date|n\.d\.|date not '
            r'given|generic|stock)\b', date_text.casefold()):
        bad('source_date_text is filler (' +
            repr(date_text[:60]) + ') — a placeholder date '
            'binds nothing')
    line_year = asset.get('line_year')
    if line_year is not None and (not isinstance(line_year, int)
                                  or isinstance(line_year, bool)):
        bad('line_year is malformed — record the year the '
            'narration line is about as an integer')
        return problems
    if asset.get('present_day_line') is True:
        if line_year is None:
            if years[1] < PRESENT_DAY_FROM_YEAR:
                bad('present_day_line is set but depicts '
                    + str(years[0]) + '-' + str(years[1])
                    + ', before the present era ('
                    + str(PRESENT_DAY_FROM_YEAR)
                    + '+) — the flag does not waive an '
                    'off-period asset; anachronistic '
                    'imagery refuses')
            return problems
        if line_year < PRESENT_DAY_FROM_YEAR:
            bad('present_day_line is set under a line about '
                + str(line_year) + ', not a present-day '
                'line (' + str(PRESENT_DAY_FROM_YEAR)
                + '+) — the flag does not waive a '
                'historical line; anachronistic imagery '
                'refuses')
            return problems
    elif line_year is None:
        bad('line_year is missing — record the year the '
            'narration line is about (or present_day_line '
            'on a present-day line)')
        return problems
    gap = 0 if years[0] <= line_year <= years[1] else min(
        abs(line_year - years[0]), abs(line_year - years[1]))
    if gap > PERIOD_TOLERANCE_YEARS:
        bad('depicts ' + str(years[0]) + '-' + str(years[1])
            + ' under a line about ' + str(line_year)
            + ' (' + str(gap) + ' years off-period, '
            'tolerance ' + str(PERIOD_TOLERANCE_YEARS)
            + ') — period_justification free text does '
            'not waive it; anachronistic imagery refuses')
    return problems


def _producer_problems(item, evidences, entry, base,
                       ep_num, record):
    """Producer-artifact validation for one done tick.

    `evidences` is [(artifact, raw)]; every item binds
    exactly one file (thumbnail: one image
    files). Returns problem strings (unprefixed)."""
    problems = []

    def need(cond, msg):
        if not cond:
            problems.append(msg)

    if item == 'thumbnail':
        import thumbnail_contract as _tc
        if ep_num is not None and ep_num >= 22:
            # Thumbnail proof producer: from E22 the tick
            # binds the image AND its proof record (prompt
            # with "YouTube Thumbnail" + title + image hash),
            # produced by thumbnail_contract.py proof.
            need(len(evidences) == 2,
                 'thumbnail binds ' + str(len(evidences))
                 + ' evidence file(s), not 2 — from episode '
                 '22 the tick binds the one image plus its '
                 'thumbnail proof record')
            images = [(a, r) for a, r in evidences
                      if not a.endswith('.json')]
            proofs = [(a, r) for a, r in evidences
                      if a.endswith('.json')]
            need(len(images) == 1 and len(proofs) == 1,
                 'thumbnail evidence must be one image file '
                 'plus one proof JSON')
            if len(images) == 1:
                problems.extend(_tc.validate_thumbnail_bytes(
                    images[0][0], images[0][1]))
            if len(proofs) == 1:
                pdoc = _line_json(proofs[0][1])
                problems.extend(
                    'thumbnail proof: ' + p for p in
                    _tc.validate_proof(
                        pdoc,
                        image_raw=images[0][1]
                        if len(images) == 1 else None))
            return problems
        need(len(evidences) == 1,
             'thumbnail binds ' + str(len(evidences))
             + ' image file(s), not 1 — one thumbnail '
             'ships by default (owner 2026-12-11); three '
             'only for Test & Compare at >=3,000 expected '
             'impressions')
        # One validator (red-team 2026-12-11): the seal
        # delegates to thumbnail_contract — 16:9 +-1%,
        # <=2MB, JPG/PNG, full decode. No duplicate logic.
        for artifact, raw in evidences:
            problems.extend(
                _tc.validate_thumbnail_bytes(artifact, raw))
        return problems
    if len(evidences) != 1 and item != 'previous_distribution':
        return ['item ' + item + ' binds '
                + str(len(evidences)) + ' evidence '
                'files, not exactly one producer '
                'artifact']
    artifact, raw = evidences[0]
    sha = _digest(raw)
    doc = _line_json(raw)
    film = _film_shas(entry, base, record)
    checks = entry.get('checks') \
        if isinstance(entry.get('checks'), dict) else {}

    if item in ('content_gap', 'angle_hook'):
        text = raw.decode('utf-8', errors='replace')
        if item == 'content_gap':
            need(artifact.endswith('content-gap.md'),
                 'content_gap evidence must be '
                 'content-gap.md, not ' + artifact)
            rows = []
            for ln in text.splitlines():
                s = ln.strip()
                if s.startswith('|') and s.endswith('|'):
                    cells = [c.strip() for c in
                             s.strip('|').split('|')]
                    if cells and not all(
                            set(c) <= set('-: ')
                            for c in cells):
                        rows.append(cells)
            header = [c.lower() for c in rows[0]] \
                if rows else []
            for label in ('covered', 'missed', 'angle'):
                need(any(label in c for c in header),
                     'content-gap.md table header carries '
                     'no ' + label + ' column')
            body = rows[1:]
            need(len(body) >= 2,
                 'content-gap.md needs at least two '
                 'gap rows')
            for cells in body:
                need(len(cells) >= 3 and all(
                    len(c) >= 3 for c in cells[:3]),
                    'content-gap.md row has an empty '
                    'or shell cell: ' + repr(cells))
        else:
            need(artifact.endswith('angle-hook.md'),
                 'angle_hook evidence must be '
                 'angle-hook.md, not ' + artifact)
            vals = {}
            for ln in text.splitlines():
                m = re.match(r'\s*(Angle|Hook)\s*:\s*(.+)',
                             ln, re.I)
                if m:
                    vals[m.group(1).lower()] = \
                        m.group(2).strip()
            for label in ('angle', 'hook'):
                v = vals.get(label, '')
                need(len(v) >= 20
                     and sum(c.isalpha() for c in v) >= 15,
                     'angle-hook.md ' + label
                     + ': line is missing or a shell')
        return problems
    if item == 'catalogue_updated':
        need(doc is not None
             and doc.get('record') == 'series-catalogue',
             'evidence is not a series-catalogue '
             'snapshot (record=series-catalogue) — '
             'the catalogue file itself is the '
             'evidence, not a receipt about it')
        if doc is not None:
            queue = doc.get('queue')
            need(isinstance(queue, list) and bool(queue)
                 and all(isinstance(q, dict)
                         and isinstance(q.get('topic'), str)
                         and q['topic'].strip()
                         and isinstance(
                             q.get('card_title'), str)
                         and q['card_title'].strip()
                         for q in queue),
                 'catalogue queue is empty or a queued '
                 'topic carries no card_title')
            need(isinstance(doc.get('published'), list),
                 'catalogue carries no published list')
            in_prod = doc.get('in_production')
            need(isinstance(in_prod, dict)
                 and isinstance(in_prod.get('topic'), str)
                 and bool(in_prod['topic'].strip()),
                 'catalogue names no in_production '
                 'episode — the topic was not committed')
            if isinstance(in_prod, dict):
                if ep_num is not None:
                    need(in_prod.get('n') == ep_num,
                         'catalogue in_production is '
                         'episode ' + repr(in_prod.get('n'))
                         + ', not ' + str(ep_num))
                if isinstance(queue, list) and queue \
                        and isinstance(queue[0], dict):
                    need(queue[0].get('topic')
                         != in_prod.get('topic'),
                         'catalogue queue head still '
                         'names the in-production topic '
                         '— the catalogue was not updated')
    elif item == 'packaging':
        text = raw.decode('utf-8', errors='replace')
        need(artifact.endswith('packaging.md'),
             'packaging evidence must be packaging.md, '
             'not ' + artifact)
        vals = {}
        for ln in text.splitlines():
            m = re.match(
                r'\s*(Title|Thumbnail|Hook)\s*:\s*(.+)',
                ln, re.I)
            if m:
                vals[m.group(1).lower()] = \
                    m.group(2).strip()
        title = vals.get('title', '').strip('"')
        need(15 <= len(title) <= 100
             and len(re.findall(r'[A-Za-z]{2,}', title)) >= 3,
             'packaging.md Title: line is missing, filler, '
             'or outside 15-100 chars / 3 words — packaging '
             'is decided at the topic station, before '
             'research')
        thumb = vals.get('thumbnail', '')
        need('youtube thumbnail' in thumb.lower()
             and len(thumb) >= 60
             and len(re.findall(r'[A-Za-z]{2,}', thumb)) >= 8,
             'packaging.md Thumbnail: line must carry a '
             'substantive thumbnail prompt (>=60 chars, '
             '>=8 words) containing "YouTube Thumbnail"')
        hook = vals.get('hook', '')
        _all = (title + ' ' + thumb + ' ' + hook).lower()
        _words = re.findall(r'[a-z]{3,}', _all)
        need('placeholder' not in _all and 'filler' not in _all
             and not any(_words.count(w) >= 4 for w in set(_words)),
             'packaging.md is placeholder/filler or repeated-word text')
        _q = ''
        for ln in text.splitlines():
            _m = re.match(r'\s*Query\s*:\s*(.+)', ln, re.I)
            if _m: _q = _m.group(1).strip().strip('"')
        need(bool(_q) and all(w in title.lower() for w in re.findall(r'[a-z0-9]+', _q.lower())),
             'packaging.md Title must contain the target Query: terms')
        _brief_q = ''
        if isinstance(entry, dict):
            _brief_q = ((entry.get('demand_evidence') or {}).get('query') or '')
        if not _brief_q and isinstance(record, dict):
            _brief_q = ((((record.get('stages') or {}).get('topic') or {})
                         .get('demand_evidence') or {}).get('query') or '')
        if _brief_q:
            need(_q.strip().lower() == str(_brief_q).strip().lower(),
                 'packaging.md Query: ' + repr(_q) + ' does not equal the topic brief/demand exact target query ' + repr(_brief_q))
        need(len(hook) >= 20
             and sum(c.isalpha() for c in hook) >= 15,
             'packaging.md Hook: line is missing or a '
             'shell')
    elif item == 'previous_distribution':
        need(doc is not None and doc.get('schema') ==
             'timeledger.distribution-48h.v1',
             'evidence is not typed timeledger.distribution-48h.v1')
        if doc is not None:
            prev = doc.get('previous_episode')
            # Previous = most recent episode the CATALOGUE
            # shows published >=48h before measurement. The
            # old ep_num-2 floor deadlocked production
            # whenever >2 episodes sat scheduled (audit
            # 2026-12-13: E21 refused E16, the latest real
            # published episode, demanding unpublished E19).
            # No self waiver.
            _measured_ref = _parse_date(doc.get('measured_at')) \
                or _today_utc()
            _eligible = []
            for _row in (_series_catalogue().get('published')
                         or []):
                if not isinstance(_row, dict):
                    continue
                _n = _row.get('n')
                _d = _parse_date(str(
                    _row.get('publish_date')
                    or _row.get('published')
                    or str(_row.get('publish_at') or '')[:10])[:10])
                if (isinstance(_n, int) and ep_num is not None
                        and _n < ep_num and _d is not None
                        and (_measured_ref - _d).days >= 2):
                    _eligible.append(_n)
            _expected_prev = max(_eligible) if _eligible else None
            need(ep_num is not None and isinstance(prev, int)
                 and prev < ep_num
                 and (_expected_prev is None
                      or prev == _expected_prev),
                 'previous_distribution must name the most '
                 'recent >=48h catalogue-published episode ('
                 + ('E' + str(_expected_prev)
                    if _expected_prev is not None
                    else 'none eligible yet')
                 + '), not ' + repr(prev))
            need('not_yet_48h_waiver' not in doc,
                 'self waiver deleted — record real 48h metrics of the most recent published episode')
            metrics=doc.get('metrics'); published=_parse_date(doc.get('previous_published_at'))
            need(published is not None,'previous_published_at invalid')
            import math as _math
            need(isinstance(metrics,dict),'48h metrics required, no waiver')
            if isinstance(metrics,dict):
                for key,cap in {'impressions':10**9,'ctr':100,'views':10**9,'subs':10**7}.items():
                    v=metrics.get(key)
                    need(isinstance(v,(int,float)) and not isinstance(v,bool) and _math.isfinite(v) and 0<=v<=cap,'48h metrics '+key+' invalid')
                measured=_parse_date(doc.get('measured_at'))
                need(measured is not None and published is not None and (measured-published).days>=2,'measured_at before published+48h')
                need(measured is not None and measured<=_today_utc(),'measured_at is in the future — 48h metrics cannot be measured before they exist')
                # Analytics cross-check: another evidence file
                # whose sha256 is named and whose metrics match.
                ana=None
                for _art,_raw in evidences[1:]:
                    if _digest(_raw)==doc.get('analytics_sha256'):
                        try: ana=json.loads(_raw.decode())
                        except Exception: ana=None
                _ana_metrics=(ana or {}).get('metrics')
                if isinstance(_ana_metrics,dict) and _ana_metrics and all(isinstance(v,dict) for v in _ana_metrics.values()):
                    _flat={k:(v.get('value') if isinstance(v,dict) else None) for k,v in _ana_metrics.items()}
                    _ana_metrics={k:_flat.get(k,_flat.get(k+'_7d')) for k in metrics}
                    if _ana_metrics.get('subs') is None:
                        _ana_metrics['subs']=_flat.get('subscribers_gained_7d')
                need(isinstance(ana,dict) and ana.get('episode',prev)==prev and _ana_metrics==metrics,
                     'metrics not cross-checked against bound analytics output file (analytics_sha256 + matching episode/metrics); zero metrics only if analytics proves them')
                # Provenance: only the real analytics_checkpoint
                # producer output counts — a self-authored
                # analytics.json with matching numbers refuses.
                _prec = (ana or {}).get('producer_record')
                _payload_ok = False
                if isinstance(_prec, dict) \
                        and _prec.get('tool') == \
                        'scripts/analytics_checkpoint.py' \
                        and _is_sha256(
                            _prec.get('payload_sha256')):
                    _body = {k: v for k, v in ana.items()
                             if k != 'producer_record'}
                    _payload_ok = hashlib.sha256(json.dumps(
                        _body, sort_keys=True).encode()
                    ).hexdigest() == _prec['payload_sha256']
                need(isinstance(ana,dict)
                     and ana.get('schema')=='timeledger.analytics-checkpoint.v2'
                     and ana.get('producer')=='scripts/analytics_checkpoint.py'
                     and bool(ana.get('provenance'))
                     and _payload_ok
                     and isinstance(ana.get('queries'), dict)
                     and bool(ana.get('queries')),
                     'analytics file lacks verified analytics_checkpoint producer record (payload_sha256 over the exact body + API queries block; a hand-typed provenance string refuses)')
                _ana_day=_parse_date(str((ana or {}).get('observed_at') or (ana or {}).get('date') or '')[:10])
                need(_ana_day is not None and measured is not None and _ana_day==measured and _ana_day<=_today_utc(),
                     'analytics observed_at/date must equal measured_at and not be in the future')
                # Bind to catalogue: typed publish date and
                # analytics video_id must be the catalogue's
                # own for the previous episode — a fabricated
                # date/video for an unpublished episode refuses.
                _cat=_series_catalogue()
                # Previous must be PUBLISHED in the catalogue —
                # a scheduled episode has no 48h metrics yet.
                _rows=[r for r in (_cat.get('published') or []) if isinstance(r,dict) and r.get('n')==prev]
                need(bool(_rows),'previous episode E'+repr(prev)+' is not published in the catalogue — scheduled episodes have no 48h distribution metrics')
                _crow=_rows[0] if _rows else {}
                _cpub=str(_crow.get('publish_date') or _crow.get('published') or str(_crow.get('publish_at') or '')[:10])
                need(bool(_cpub) and str(doc.get('previous_published_at'))[:10]==_cpub,
                     'previous_published_at '+repr(doc.get('previous_published_at'))+' != catalogue publish date '+repr(_cpub)+' for E'+repr(prev))
                need(isinstance(ana,dict) and bool(_crow.get('video_id')) and ana.get('video_id')==_crow.get('video_id'),
                     'analytics video_id '+repr((ana or {}).get('video_id'))+' != catalogue video_id for E'+repr(prev))
            for key in ('shorts','seeding'):
                rows=doc.get(key)
                need(isinstance(rows,list) and bool(rows) and all(isinstance(r,str) and re.match(r'https?://[^\s]+(/[^\s]*)?$',r.strip()) for r in rows),'previous_distribution '+key+' must be URLs')
            for url in doc.get('seeding') or []:
                need(bool(re.match(r'https://(www\.)?(reddit\.com/r/[^/]+/comments/[a-z0-9]+|quora\.com/[^\s]+)',str(url))),'seeding URL not a Reddit/Quora permalink: '+repr(url))
            # seeding permalink recorded in a bound evidence file
            seed_text='\n'.join(r.decode('utf-8',errors='replace') for _a,r in evidences[1:])
            for url in doc.get('seeding') or []:
                need(str(url) in seed_text,'seeding permalink not recorded in bound evidence file: '+repr(url))
            reg_path=(Path(__file__).resolve().parents[4]/'docs'/'shorts-registry.json')
            try:
                registry=json.loads(reg_path.read_text(encoding='utf-8'))
                by_id={e.get('video_id'):e for e in registry.get('entries') or [] if isinstance(e,dict)}
            except (OSError,ValueError): by_id={}
            for url in doc.get('shorts') or []:
                m=re.search(r'(?:shorts/|watch\?v=|youtu\.be/)([A-Za-z0-9_-]{11})',str(url))
                ent=by_id.get(m.group(1)) if m else None
                need(ent is not None and ent.get('episode')==prev,'short '+repr(url)+' does not belong to previous episode '+repr(prev)+' in shorts registry')
    elif item == 'title':
        text = raw.decode('utf-8', errors='replace')
        titles = []
        for line in text.splitlines():
            m = re.match(
                r'^(\d+)\.\s+(?:\*\*)?'
                r'(?:★\s*Recommended\s*—\s*)?'
                r'"(.+?)"(?:\*\*)?\s*$', line.strip())
            if m:
                titles.append(m.group(2).strip())
        need(len(titles) == 1,
             'titles file records ' + str(len(titles))
             + ' numbered title line(s), not exactly 1 — '
             'one title ships by default (owner '
             '2026-12-11); three only for Test & '
             'Compare at >=3,000 expected impressions')
        for _title in titles:
            need(0 < len(_title) <= 100,
                 'title is ' + str(len(_title))
                 + ' chars, outside 1-100 (YouTube limit)')
    elif item == 'quotes_verified':
        try:
            plan = json.loads(raw.decode('utf-8'))
        except (UnicodeDecodeError, ValueError):
            plan = None
        need(isinstance(plan, list),
             'evidence is not the quotes_plan JSON list '
             'of {text, source} entries')
        files = (entry.get('evidence') or {}).get('files') \
            if isinstance(entry.get('evidence'), dict) \
            else None
        bound = _binding_pair(
            files.get('quotes_plan')
            if isinstance(files, dict) else None)
        if bound is not None:
            need((artifact, sha) == bound,
                 'evidence is not the quotes_plan bound '
                 'in the text_lock entry evidence')
        narration = ''
        path = _packet_file(base, entry.get('artifact')) \
            if isinstance(entry.get('artifact'), str) \
            else None
        if path is not None:
            narration = path.read_text(
                encoding='utf-8', errors='replace')
        if isinstance(plan, list):
            for row in plan:
                if not isinstance(row, dict) \
                        or not isinstance(row.get('text'), str) \
                        or not row['text'].strip():
                    problems.append(
                        'a quotes_plan row records no text')
                    continue
                if narration and _fold_quote_marks(
                        row['text']) not in \
                        _fold_quote_marks(narration):
                    problems.append(
                        'planned quote '
                        + repr(row['text'][:40])
                        + ' is not a passage of the '
                        'locked narration')
                if not _is_source_locator(row.get('source')):
                    problems.append(
                        'planned quote '
                        + repr(row['text'][:40])
                        + ' source is not a real locator')
    elif item == 'narration_two_part':
        bound = _binding_pair(checks.get('tts_journal'))
        need(bound is not None and (artifact, sha) == bound,
             'evidence is not the tts-journal.jsonl '
             'bound in checks.tts_journal — the '
             'dispatch journal itself is the evidence')
        rows = []
        for line in raw.decode(
                'utf-8', errors='replace').splitlines():
            if line.strip():
                try:
                    row = json.loads(line)
                except ValueError:
                    row = None
                if isinstance(row, dict):
                    rows.append(row)
                else:
                    problems.append(
                        'a tts-journal line is not a JSON '
                        'object — the journal is '
                        'machine-written')
        mains_ok = [r for r in rows
                    if r.get('take') == 'main'
                    and r.get('status') == 'OK']
        ok_parts = sorted(r.get('part') for r in mains_ok)
        if ep_num is None:
            need(False, 'episode number unknown — narration_two_part fails closed')
        elif ep_num >= 20:
            need(ok_parts == [1, 2],
                 'tts-journal completed main parts are '
                 + repr(ok_parts) + ', not [1, 2] — '
                 'two-part narration is mandatory from '
                 'E20 (owner 2026-12-12); [1] refuses')
        else:
            need(ok_parts in ([1], [1, 2]),
                 'tts-journal completed main parts are '
                 + repr(ok_parts) + ', not [1] (legacy '
                 'whole take) or [1, 2] (two-part)')
        dispatch = [r for r in rows
                    if r.get('take') == 'main'
                    and r.get('status') == 'DISPATCH']
        need(sorted(r.get('part') for r in dispatch)
             == ok_parts,
             'tts-journal main DISPATCH parts do not match '
             'the completed main parts exactly once each')
        if ep_num is not None and ep_num >= 20:
            for row in dispatch:
                need(isinstance(row.get('chars'), int)
                     and row['chars'] >= 1000
                     and isinstance(row.get('words'), int)
                     and row['words'] >= 150,
                     'tts-journal DISPATCH part '
                     + repr(row.get('part')) + ' chars/words '
                     + repr((row.get('chars'), row.get('words')))
                     + ' below the two-part narration floor '
                     '(>=1000 chars, >=150 words per part) — '
                     'a stub part is not half a narration')
            _pairs = [(r.get('chars'), r.get('words'))
                      for r in dispatch]
            need(len(set(_pairs)) == len(_pairs),
                 'tts-journal DISPATCH parts carry identical '
                 'chars/words — copied part, not two halves')
        if ep_num is not None and ep_num >= 20:
            # Coverage: per-part floors alone accepted an
            # 85%-truncated script (audit 2026-12-13).
            # Dispatch words must cover the locked
            # narration within [85%, 115%].
            _lock = ((record or {}).get('stages') or {}) \
                .get('text_lock') or {}
            _lock_path = _packet_file(
                base, _lock.get('artifact')) \
                if isinstance(_lock.get('artifact'), str) \
                else None
            if _lock_path is not None:
                _locked_words = len(re.findall(
                    r"[A-Za-z0-9']+",
                    _lock_path.read_text(
                        encoding='utf-8', errors='replace')))
                _dispatch_words = sum(
                    r.get('words', 0) for r in dispatch
                    if isinstance(r.get('words'), int))
                if _locked_words >= 300:
                    _ratio = _dispatch_words / _locked_words
                    need(0.85 <= _ratio <= 1.15,
                         'tts-journal two-part total words '
                         + repr(_dispatch_words)
                         + ' outside [85%, 115%] of locked '
                         'narration ' + repr(_locked_words)
                         + ' words — truncated or mismatched '
                         'script')
        for row in dispatch:
            need(row.get('model') == 'gemini-3.8-flash-tts',
                 'tts-journal DISPATCH model is '
                 + repr(row.get('model'))
                 + ', not gemini-3.8-flash-tts')
            need(row.get('voice') == 'Charon',
                 'tts-journal DISPATCH voice is '
                 + repr(row.get('voice'))
                 + ', not Charon')
            need(row.get('style')
                 == 'Investigative, conversational',
                 'tts-journal DISPATCH style is not '
                 'exactly "Investigative, '
                 'conversational"')
    elif item == 'alignment_checked':
        bound = _binding_pair(
            checks.get('narration_alignment'))
        need(bound is not None and (artifact, sha) == bound,
             'evidence is not the alignment artifact '
             'bound in checks.narration_alignment')
        need(doc is not None
             and doc.get('schema') == 'narration-alignment/1',
             'evidence is not a narration-alignment/1 '
             'artifact')
        if doc is not None and isinstance(record, dict):
            lock = (record.get('stages') or {}).get(
                'text_lock')
            if isinstance(lock, dict) and _is_sha256(
                    lock.get('sha256')):
                need(doc.get('narration_sha256')
                     == lock['sha256'],
                     'alignment narration_sha256 does '
                     'not match the locked narration')
        if ep_num is not None and ep_num >= 22:
            # Listening record producer (V5/K06): from E22
            # the advisory note is a bound producer record —
            # measured narration facts + join listen-through,
            # PASS, bound to this alignment artifact.
            lbound = _binding_pair(
                checks.get('listening_record'))
            need(lbound is not None,
                 'checks.listening_record is missing — from '
                 'episode 22 the voice seal binds the '
                 'listening_record.py producer record')
            if lbound is not None:
                lpath = _packet_file(base, lbound[0])
                ldoc = None
                if lpath is not None and \
                        _digest(lpath.read_bytes()) == lbound[1]:
                    ldoc = _line_json(lpath.read_bytes())
                need(ldoc is not None,
                     'listening record is absent from the '
                     'packet or does not hash to its binding')
                if ldoc is not None:
                    import listening_record as _lr
                    problems.extend(
                        'listening record: ' + p for p in
                        _lr.validate_record(
                            ldoc, alignment_sha256=sha))
                    need(_is_sha256(
                        ldoc.get('narration_sha256')),
                        'listening record binds no narration '
                        'audio hash')
    elif item == 'images_licences':
        assets = doc.get('assets') if doc else None
        need(isinstance(assets, dict) and bool(assets),
             'evidence is not pool.json with a '
             'non-empty assets map — the pool itself '
             'is the evidence')
        if isinstance(assets, dict):
            for aid, asset in sorted(assets.items()):
                if not isinstance(asset, dict):
                    problems.append(
                        'pool asset ' + str(aid)
                        + ' is not a record')
                    continue
                fam = _license_family(asset.get('license'))
                if fam not in ('PD', 'CC0', 'CC BY',
                               'CC BY-SA',
                               'generated in-house'):
                    problems.append(
                        'pool asset ' + str(aid)
                        + ' license '
                        + repr(asset.get('license'))
                        + ' is not on the D4 allowlist')
                elif fam != 'generated in-house' and not \
                        _is_source_locator(
                            asset.get('license_provenance')):
                    problems.append(
                        'pool asset ' + str(aid)
                        + ' license_provenance is not a '
                        'real locator — the licence '
                        'binds from the original source '
                        'page, never a label')
                if ep_num is not None and ep_num >= \
                        IMAGE_ENFORCEMENT_FROM_EPISODE:
                    problems.extend(
                        _image_enforcement_problems(aid, asset))
        preflight, _errs = _bound_preflight(
            entry, base, 'D6', 'no preflight binding')
        if isinstance(preflight, dict) and _is_sha256(
                preflight.get('pool_sha256')):
            need(sha == preflight['pool_sha256'],
                 'pool.json does not hash to the bound '
                 'preflight record pool_sha256 — the '
                 'licences judged are not the pool the '
                 'scenes were built from')
    elif item == 'scenes_built':
        need(doc is not None
             and doc.get('tool') == 'still_preflight.py',
             'evidence is not a still_preflight record '
             '— the preflight record itself is the '
             'evidence')
        if doc is not None:
            need(isinstance(doc.get('layers'), dict)
                 and bool(doc['layers']),
                 'preflight record carries no layers '
                 'verdicts')
            for field in ('shotlist_sha256',
                          'pool_sha256', 'cues_sha256'):
                need(_is_sha256(doc.get(field)),
                     'preflight record carries no '
                     + field)
            need(_preflight_self_hash_ok(doc),
                 'preflight record record_sha256 '
                 'self-hash does not verify')
        preflight, _errs = _bound_preflight(
            entry, base, 'D6', 'no preflight binding')
        if isinstance(preflight, dict):
            need(doc == preflight,
                 'evidence is not the preflight record '
                 'bound into the scene_sample entry')
    elif item == 'motion_checklist':
        shots = doc.get('shots') if doc else None
        need(isinstance(shots, list) and bool(shots),
             'evidence is not shotlist.json with a '
             'non-empty shots list — the shotlist itself '
             'is the evidence, its templates recomputed')
        if isinstance(shots, list) and shots:
            tpl = [s.get('template') if isinstance(s, dict)
                   else None for s in shots]
            n = len(tpl)
            # Same recompute as validate_shotlist
            # check_motion_checklist: a >=3-node animated
            # diagram / compare is motion whatever its host
            # template; a Kinetic/Quote shot carrying one is
            # not a text slide. The seal and the validator
            # must not disagree on the same shotlist.
            def _props(s):
                return (s.get('props') or {}) if isinstance(s, dict) else {}
            def _diagram(s):
                return _props(s).get('diagram') or {}
            def _qualified(s):
                # Mirror of asset_mix.has_qualifying_event (the
                # ONE motion definition): connected >=3-node
                # diagram, >=2-item compare, >=2 parallax
                # layers, >=2-key camera_path. Floating icons
                # and 'dials' never qualify (deleted classes).
                dg = _diagram(s)
                nodes = dg.get('nodes') or []
                edges = dg.get('edges') or []
                steps = dg.get('steps') or []
                n = len(nodes) if isinstance(nodes, list) else 0
                if dg.get('layout') != 'dials' and n >= 3 \
                        and len(steps) == n \
                        and len(edges) >= n - 1:
                    parent = list(range(n))

                    def find(x):
                        while parent[x] != x:
                            parent[x] = parent[parent[x]]
                            x = parent[x]
                        return x

                    for ed in edges:
                        if isinstance(ed, dict):
                            a, b = ed.get('from'), ed.get('to')
                        elif isinstance(ed, (list, tuple)) \
                                and len(ed) == 2:
                            a, b = ed
                        else:
                            continue
                        if isinstance(a, int) \
                                and isinstance(b, int) \
                                and 0 <= a < n and 0 <= b < n \
                                and a != b:
                            parent[find(a)] = find(b)
                    texts = [str(x.get('text', '')).strip().lower()
                             for x in nodes
                             if isinstance(x, dict)]
                    if len({find(i) for i in range(n)}) == 1 \
                            and len(texts) == n and all(texts) \
                            and len(set(texts)) == n:
                        return True
                comp = _props(s).get('compare') or {}
                items = comp.get('items') or []
                if len(items) >= 2 and len({
                        i.get('value') for i in items
                        if isinstance(i, dict)}) >= 2:
                    return True
                par = _props(s).get('parallax') or {}
                layers = par.get('layers') or []
                if len(layers) >= 2 and len({
                        layer.get('file') for layer in layers
                        if isinstance(layer, dict)}) >= 2 and len({
                        layer.get('depth') for layer in layers
                        if isinstance(layer, dict)}) >= 2:
                    return True
                cam = _props(s).get('camera_path') or {}
                keys = cam.get('keys') or []
                if len(keys) >= 2 and len({
                        (k.get('scale'), k.get('x'), k.get('y'))
                        for k in keys
                        if isinstance(k, dict)}) >= 2:
                    return True
                return False

            def _slide(s):
                if not isinstance(s, dict) or s.get('template') not in (
                        'KineticStatement', 'QuoteCard'):
                    return False
                return not _qualified(s)
            motion = sum(
                1 for s in shots if isinstance(s, dict) and (
                    s.get('template') in MOTION_TEMPLATES
                    or _qualified(s)))
            kinetic = sum(1 for s in shots if _slide(s))
            need(motion >= 6 and motion / n >= 0.15,
                 'motion checklist: only ' + str(motion)
                 + '/' + str(n) + ' animated motion/'
                 'data-viz shots (need >=6 and >=15%) — '
                 'reuse the animated templates, not '
                 'decorative photos')
            need(kinetic / n <= 0.40,
                 'motion checklist: KineticStatement '
                 + str(kinetic) + '/' + str(n)
                 + ' >40% — text over decorative photo '
                 'dominates')
            diagram_shots = [bool(_diagram(s).get('layout'))
                             if isinstance(s, dict) else False
                             for s in shots]
            need(sum(diagram_shots) / n <= 0.40,
                 'motion checklist: diagram scenes '
                 + str(sum(diagram_shots)) + '/' + str(n)
                 + ' >40% — repetitive diagram grammar')
            drun = 0
            dworst = 0
            for is_dg in diagram_shots:
                drun = drun + 1 if is_dg else 0
                dworst = max(dworst, drun)
            need(dworst < 3,
                 'motion checklist: ' + str(dworst)
                 + ' consecutive diagram scenes — break the '
                 'run with a visually distinct event')
            run = 0
            worst = 0
            for s in shots:
                run = run + 1 if _slide(s) else 0
                worst = max(worst, run)
            need(worst < 4,
                 'motion checklist: ' + str(worst)
                 + ' consecutive KineticStatement shots '
                 '(PowerPoint run) — interleave motion/'
                 'data-viz/evidence')
        preflight, _errs = _bound_preflight(
            entry, base, 'D6', 'no preflight binding')
        if isinstance(preflight, dict) and _is_sha256(
                preflight.get('shotlist_sha256')):
            need(sha == preflight['shotlist_sha256'],
                 'shotlist.json does not hash to the '
                 'bound preflight record shotlist_sha256 '
                 '— the motion floors judged are not the '
                 'scenes that were built')
    elif item == 'director_pass':
        # Evidence is the direction record itself
        # (packet build/direction.json, written after
        # voice, before shotlist): chapter map with a
        # question + hero shot per chapter, the seam
        # chapter beat, and hero holds. The validator's
        # check_direction recomputes the metrics/seam
        # derivation on the shotlist; the seal refuses
        # a tick over a direction record that does not
        # declare them (docs/RULES.md S24).
        need(doc is not None,
             'evidence is not build/direction.json — '
             'the direction record itself is the '
             'evidence')
        if doc is not None:
            if ep_num is not None and isinstance(
                    doc.get('episode'), str):
                need(doc['episode'].upper()
                     in ('E' + str(ep_num), str(ep_num)),
                     'direction record is for episode '
                     + repr(doc.get('episode'))
                     + ', not E' + str(ep_num))
            chapters = doc.get('chapters')
            need(isinstance(chapters, list)
                 and len(chapters) >= 2,
                 'direction record declares no chapter '
                 'map (>=2 chapters)')
            if isinstance(chapters, list):
                for ch in chapters:
                    need(isinstance(ch, dict) and all(
                        isinstance(ch.get(k), str)
                        and ch[k].strip()
                        for k in ('title', 'question',
                                  'hero_shot')),
                        'direction chapter lacks title/'
                        'question/hero_shot: '
                        + repr(ch)[:80])
            seam = doc.get('seam')
            need(isinstance(seam, dict)
                 and isinstance(seam.get('shot_id'), str)
                 and bool(seam['shot_id'].strip()),
                 'direction record declares no seam '
                 'shot (the narration seam is a chapter '
                 'beat)')
            if isinstance(seam, dict):
                hold = seam.get('hold_s')
                need(isinstance(hold, (int, float))
                     and not isinstance(hold, bool)
                     and 1.4 <= hold <= 1.8,
                     'direction seam hold_s '
                     + repr(hold)
                     + ' is not the measured breath '
                     '1.4-1.8s')
            holds = doc.get('hero_holds')
            need(isinstance(holds, list) and bool(holds)
                 and all(isinstance(h, str)
                         and h.strip() for h in holds),
                 'direction record lists no hero holds')
    elif item == 'render_complete':
        need(artifact == entry.get('artifact')
             and sha == entry.get('sha256'),
             'evidence is not the full-render record '
             'the stage entry binds')
        need(doc is not None, 'full-render record is '
             'not JSON')
        if doc is not None:
            deliverable = doc.get('deliverable') \
                if isinstance(doc.get('deliverable'), dict) \
                else {}
            box = doc.get('box_master') \
                if isinstance(doc.get('box_master'), dict) \
                else {}
            need(deliverable.get('sha256') in film
                 or box.get('sha256') in film,
                 'full-render record deliverable hash '
                 'does not name the film this stage '
                 'seals')
            need(_binding_pair(doc.get('run_record'))
                 is not None,
                 'full-render record binds no machine '
                 'run record (run_record {artifact, '
                 'sha256})')
    elif item == 'final_checks':
        outcomes = doc.get('gate_outcomes') if doc else None
        need(isinstance(outcomes, list),
             'evidence is not a render run record with '
             'gate_outcomes — the recorder\'s record '
             'itself is the evidence')
        if isinstance(outcomes, list):
            matches = [e for e in outcomes
                       if isinstance(e, dict)
                       and e.get('gate') == 'final_gates'
                       and e.get('check_id')
                       == 'final_gates:final']
            need(len(matches) == 1
                 and matches[0].get('outcome') == 'PASS',
                 'run record carries no exactly-one '
                 'final_gates:final PASS outcome')
            if matches:
                need(matches[0].get('file_sha256') in film,
                     'final_gates PASS is for file hash '
                     + str(matches[0].get(
                         'file_sha256'))[:12]
                     + '…, not the exact film bytes')
        # The tick must be the run record the
        # full-render record binds.
        rel = entry.get('artifact')
        render_doc = None
        if isinstance(rel, str) and base is not None:
            path = _packet_file(base, rel)
            if path is not None:
                render_doc = _line_json(path.read_bytes())
        if isinstance(render_doc, dict):
            bound = _binding_pair(
                render_doc.get('run_record'))
            if bound is not None:
                need((artifact, sha) == bound,
                     'evidence is not the run record '
                     'bound in the full-render record')
    elif item == 'owner_viewing_approval':
        # Item 8 (Batch 3): no who-string. Approval
        # evidence is the verbatim owner approval
        # message + its date + the exact film hash,
        # recorded only from an actual owner message
        # in chat. The repo alone cannot authenticate
        # the message's origin — the chat record is
        # the audit trail (docs/PRODUCTION-LINE.md);
        # what the schema refuses is an agent-typed
        # approval with no quoted owner message.
        need(doc is not None and doc.get('schema')
             == 'timeledger.owner-approval.v1',
             'evidence is not a '
             'timeledger.owner-approval.v1 record')
        if doc is not None:
            if ep_num is not None:
                need(doc.get('episode') == ep_num,
                     'owner-approval record is for '
                     'episode ' + repr(doc.get('episode'))
                     + ', not ' + str(ep_num))
            message = doc.get('owner_message')
            need(isinstance(message, str)
                 and bool(message.strip()),
                 'owner-approval record quotes no '
                 'verbatim owner approval message — '
                 'an agent-typed approval without the '
                 'owner\'s own words is not approval '
                 'evidence')
            day = _parse_date(doc.get('date'))
            need(day is not None,
                 'owner-approval record carries no '
                 'parseable date (the date of the '
                 'owner message)')
            if day is not None:
                entry_date = _applicability_date(entry)
                if entry_date is not None:
                    need(day <= entry_date,
                         'owner approval is dated after '
                         'the stage entry — approval '
                         'precedes the seal')
            need(doc.get('film_sha256') in film
                 if film else _is_sha256(
                     doc.get('film_sha256')),
                 'owner-approval film_sha256 does not '
                 'match the exact film the owner viewed')
            if 'defects' in doc:
                need(isinstance(doc['defects'], list),
                     'owner-approval defects is not a '
                     'list')
    elif item == 'publish_scheduled':
        need(doc is not None
             and doc.get('kind') == 'youtube_upload_record',
             'evidence is not a youtube_upload_record '
             '— the upload tool\'s own record is the '
             'evidence, not a receipt about it')
        if doc is not None:
            need(isinstance(doc.get('video_id'), str)
                 and bool(doc['video_id'].strip()),
                 'upload record carries no video_id')
            need(doc.get('video_sha256') in film
                 and doc.get('checked_sha256')
                 == doc.get('video_sha256'),
                 'upload record video/checked hashes '
                 'do not bind the exact film packaged')
            need(doc.get('privacyStatus') == 'private',
                 'upload record privacyStatus is not '
                 'private — never upload directly as '
                 'public; scheduling is set-visibility')
            need(_is_sha256(doc.get('captions_sha256')),
                 'upload record binds no '
                 'captions_sha256 — captions verified '
                 'by read-back ride the upload record')
            # Thumbnail/cue binding (2026-12-16): the
            # producer now always records both (null
            # only when none rode the upload). Records
            # predating the binding carry neither key
            # and stay valid; a present value must be
            # well-formed — a malformed binding is a
            # problem, never silently ignored.
            if doc.get('thumbnail_sha256') is not None:
                need(_is_sha256(
                    doc.get('thumbnail_sha256')),
                     'upload record thumbnail_sha256 '
                     'is not a SHA-256 — the bound '
                     'thumbnail is unidentifiable')
            if doc.get('captions_cue_count') is not None:
                cue_count = doc.get('captions_cue_count')
                need(isinstance(cue_count, int)
                     and not isinstance(cue_count, bool)
                     and cue_count > 0,
                     'upload record captions_cue_count '
                     + repr(cue_count) + ' is not a '
                     'positive cue count')
    elif item == 'studio_order':
        need(doc is not None
             and doc.get('kind')
             == 'youtube_studio_readback',
             'evidence is not a '
             'youtube_studio_readback — the API '
             'read-back record itself is the evidence')
        if doc is not None:
            need(isinstance(doc.get('video_id'), str)
                 and bool(doc['video_id'].strip()),
                 'studio read-back carries no video_id')
            need(isinstance(doc.get('title'), str)
                 and bool(doc['title'].strip()),
                 'studio read-back carries no title')
            # Round 2: a foreign channel's video (or a
            # Short) read back cleanly — channel_id was
            # recorded, never judged.
            need(doc.get('channel_id') ==
                 'UC60bHFNe0g4hlUEC1dyTdog',
                 'studio read-back channel_id '
                 + repr(doc.get('channel_id'))
                 + ' is not Time And Ledger '
                 '(UC60bHFNe0g4hlUEC1dyTdog) — another '
                 'channel\'s video is not this episode')
            duration = doc.get('duration_seconds')
            need(isinstance(duration, (int, float))
                 and not isinstance(duration, bool)
                 and duration > 180,
                 'studio read-back duration_seconds '
                 + repr(duration) + ' does not prove a '
                 'long-form episode (>180s; a Short '
                 'closes nothing)')
            need(doc.get('privacyStatus') in (
                'private', 'public'),
                 'studio read-back privacyStatus is '
                 + repr(doc.get('privacyStatus')))
            captions = doc.get('captions')
            need(isinstance(captions, list)
                 and any(isinstance(c, dict)
                         and str(c.get('language', ''))
                         .lower().startswith('en')
                         and c.get('trackKind') != 'asr'
                         for c in captions),
                 'studio read-back shows no serving '
                 'non-ASR English caption track')
            need(isinstance(doc.get('thumbnails'), dict)
                 and bool(doc['thumbnails']),
                 'studio read-back shows no thumbnails '
                 'serving on the video')
            # Served-thumbnail binding (2026-12-16):
            # present fields are judged — a recorded
            # problem, a malformed served hash, or a
            # failed perceptual identity closes
            # nothing. Absent fields are the
            # pre-binding producer shape.
            if 'problems' in doc:
                need(doc.get('problems') == [],
                     'studio read-back records problems '
                     + repr(doc.get('problems')))
            if doc.get('served_thumbnail_sha256') \
                    is not None:
                need(_is_sha256(doc.get(
                    'served_thumbnail_sha256')),
                     'studio read-back '
                     'served_thumbnail_sha256 is not '
                     'a SHA-256')
            identity = doc.get('thumbnail_identity')
            if identity is not None:
                need(isinstance(identity, dict)
                     and identity.get('verdict')
                     == 'pass',
                     'studio read-back thumbnail '
                     'identity verdict is not pass: '
                     + repr(identity))
    return problems


def _line_typed_problems(stage, item, entry, base,
                         evidences, ep_num, record):
    """Typed-evidence problems for one done line tick.

    `evidences` is [(artifact, raw)]. Derived items
    bind the specialised validator's own artifact;
    the rest bind their producer/read-back artifact
    (_producer_problems)."""
    problems = []
    schemas = LINE_EVIDENCE_SCHEMAS[item]
    if item not in ('demand_evidence',
                    'competitor_transcripts_comments',
                    'claims_verified', 'sample_built',
                    'factual_pass', 'cold_review'):
        return ['item ' + item + ': ' + p for p in
                _producer_problems(
                    item, evidences, entry, base,
                    ep_num, record)]
    if len(evidences) != 1:
        return ['item ' + item + ' binds '
                + str(len(evidences)) + ' evidence '
                'files, not exactly one producer '
                'artifact']
    artifact, raw = evidences[0]
    # Derived items: the tick binds the specialised
    # validator's own artifact/record.
    if item == 'demand_evidence':
        bound = set()
        evidence = entry.get('demand_evidence')
        if isinstance(evidence, dict):
            for kind in ('autocomplete', 'trends',
                         'outlier'):
                binding = evidence.get(kind)
                if isinstance(binding, dict):
                    bound.add((binding.get('artifact'),
                               binding.get('sha256')))
        if bound and (artifact, _digest(raw)) not in bound:
            problems.append(
                'item demand_evidence evidence is not '
                'one of the T6 demand_evidence artifacts '
                'bound in the topic entry — the tick '
                'derives from the T6 record')
        doc = _line_json(raw)
        if doc is None or doc.get('schema') not in schemas:
            problems.append(
                'item demand_evidence evidence is not '
                'typed timeledger.gate1-*')
    elif item == 'competitor_transcripts_comments':
        bound = set()
        evidence = entry.get('comparison_evidence')
        if isinstance(evidence, dict):
            for row in evidence.get('competitors') or []:
                if not isinstance(row, dict):
                    continue
                for kind in ('transcript', 'comments'):
                    binding = row.get(kind)
                    if isinstance(binding, dict):
                        bound.add((binding.get('artifact'),
                                   binding.get('sha256')))
        if bound and (artifact, _digest(raw)) not in bound:
            problems.append(
                'item competitor_transcripts_comments '
                'evidence is not a transcript/comments '
                'artifact bound in the M1 '
                'comparison_evidence record — the tick '
                'derives from the M1 floor')
        elif not bound:
            doc = _line_json(raw)
            if doc is None or doc.get('schema') != \
                    'timeledger.comments.v1' \
                    or not doc.get('video_id') \
                    or not isinstance(
                        doc.get('comments'), list):
                problems.append(
                    'item competitor_transcripts_comments '
                    'evidence is not a typed '
                    'timeledger.comments.v1 artifact')
    elif item == 'claims_verified':
        binding = entry.get('claim_verification')
        if isinstance(binding, dict) and (
                artifact, _digest(raw)) != (
                binding.get('artifact'),
                binding.get('sha256')):
            problems.append(
                'item claims_verified evidence is not '
                'the X8 claim_verification artifact bound '
                'in the text_lock entry')
        doc = _line_json(raw)
        if doc is None or doc.get('schema') != schemas[0]:
            problems.append(
                'item claims_verified evidence is not '
                'typed ' + schemas[0])
    elif item == 'sample_built':
        doc = _line_json(raw)
        if doc is None or doc.get('schema') != schemas[0]:
            problems.append(
                'item sample_built evidence is not the '
                'typed ' + schemas[0])
        else:
            deliverable = entry.get('deliverable')
            cm = deliverable.get('completion_manifest') \
                if isinstance(deliverable, dict) else None
            if isinstance(cm, dict) and cm.get(
                    'sha256') != _digest(raw):
                problems.append(
                    'item sample_built manifest does not '
                    'match the deliverable '
                    'completion_manifest the D12 gate '
                    'consumes')
            if not isinstance(doc.get('windows'), list) \
                    or not doc['windows']:
                problems.append(
                    'item sample_built manifest records '
                    'no windows')
    elif item in ('factual_pass', 'cold_review'):
        key = 'factual_review' if item == 'factual_pass' \
            else 'cold_review'
        review = entry.get(key)
        if isinstance(review, dict) and \
                review.get('triage_sha256') != _digest(raw):
            problems.append(
                'item ' + item + ' evidence does not '
                'hash to the ' + key + ' triage_sha256 '
                '— the tick derives from the triage '
                'record')
        if not re.search(rb'ACCEPTED|REJECTED', raw):
            problems.append(
                'item ' + item + ' triage holds no '
                'ACCEPTED/REJECTED verdicts')
    return problems


def _line_checklist_errors(stage, entry, base=None,
                           record_path=None, ep_num=None, record=None):
    """The production-line checklist check (owner order,
    2026-12-10; docs/PRODUCTION-LINE.md).

    Every open entry (era deletion family 6); closed
    packets are hash-only. The stage
    entry carries line_checklist {item: tick} with
    exactly LINE_CHECKLIST_ITEMS[stage]; a tick is either
    {'status': 'done', 'evidence': {'artifact', 'sha256'}}
    naming a preserved packet file whose bytes hash to
    the bound value AND validate as that item's
    producer / read-back artifact (Batch 3: no
    agent-authored line receipt is evidence; see
    LINE_EVIDENCE_SCHEMAS; one file or hash ticking two
    items refuses; thumbnail binds one image
    image-file bindings), or {'status': 'waived', 'register':
    row_id} standing on an applicable exceptions-register
    row (rule 'LINE:<stage>:<item>'). Anything else —
    missing checklist, missing/extra item, unticked,
    done without evidence, evidence absent or hash-false,
    waiver without an applicable row — refuses the seal.
    """
    if ep_num is None:
        ep_num = _record_episode_number(record) or (_episode_number_of_slug(Path(record_path).parent.name) if record_path else None)
    items = line_items_for(stage, ep_num)
    if ep_num is None:
        return ["stage '" + stage + "' production line: episode number unknown — fail closed at every stage; a slug without eNN refuses"]
    prefix = "stage '" + stage + "' production line: "
    suffix = (' — no stage seals until every checklist item '
              'is ticked done with hash-bound evidence or '
              'waived on a register row '
              '(docs/PRODUCTION-LINE.md)')
    checklist = entry.get('line_checklist') \
        if isinstance(entry, dict) else None
    if not isinstance(checklist, dict):
        return [prefix + 'the entry carries no '
                'line_checklist {' + ', '.join(items) + '}'
                + suffix]
    problems = []
    seen_artifacts = {}
    seen_shas = {}
    # Packet-wide duplicate evidence (verification
    # round-2 Batch 1): seed the seen sets from every
    # OTHER stage's done line ticks already in the
    # record, so the same artifact/sha cannot tick an
    # item in this stage and an item in another stage.
    # At record time the earlier stages are in the
    # record; at verify time all stages are, so a
    # cross-stage duplicate refuses from either side.
    if isinstance(record, dict):
        stages_map = record.get('stages')
        if isinstance(stages_map, dict):
            for other_stage, other_entry in \
                    stages_map.items():
                if other_stage == stage \
                        or not isinstance(other_entry, dict):
                    continue
                other_list = other_entry.get(
                    'line_checklist')
                if not isinstance(other_list, dict):
                    continue
                for other_item, other_tick in \
                        other_list.items():
                    if not isinstance(other_tick, dict) \
                            or other_tick.get(
                                'status') != 'done':
                        continue
                    ev = other_tick.get('evidence')
                    bindings = ev if isinstance(ev, list) \
                        else [ev]
                    qualified = (other_stage + ':'
                                 + str(other_item))
                    for binding in bindings:
                        if not isinstance(binding, dict):
                            continue
                        if isinstance(
                                binding.get('artifact'), str):
                            seen_artifacts.setdefault(
                                binding['artifact'], qualified)
                        if isinstance(
                                binding.get('sha256'), str):
                            seen_shas.setdefault(
                                binding['sha256'], qualified)
    receipt_docs = {}
    for item in items:
        tick = checklist.get(item)
        if tick is None and item=='narration_two_part': tick=checklist.get('single_take')  # E20 sealed alias
        if not isinstance(tick, dict):
            problems.append('item ' + item + ' is unticked')
            continue
        status = tick.get('status')
        if status == 'done':
            evidence = tick.get('evidence')
            bindings = evidence if isinstance(
                evidence, list) else [evidence]
            evidences = []
            bad = False
            for binding in bindings:
                artifact = binding.get('artifact') \
                    if isinstance(binding, dict) else None
                path = _packet_file(base, artifact) \
                    if isinstance(artifact, str) else None
                if path is None:
                    problems.append(
                        'item ' + item + ' is ticked done '
                        'but its evidence ' + repr(artifact)
                        + ' is not a preserved packet file')
                    bad = True
                    continue
                raw = path.read_bytes()
                if binding.get('sha256') != _digest(raw):
                    problems.append(
                        'item ' + item + ' evidence '
                        'SHA-256 does not match the '
                        'preserved bytes')
                    bad = True
                    continue
                evidences.append((artifact, raw))
            if not bad and not evidences:
                # E19 defect: an empty evidence list ticked
                # done with no producer artifact at all
                # (thumbnails_3 sealed with zero thumbnails).
                problems.append(
                    'item ' + item + ' is ticked done but '
                    'binds no evidence file — absence is '
                    'never a pass')
            if not bad and evidences:
                # One file / one hash may not tick two
                # distinct items unless the sharing is
                # declared in LINE_SHARED_EVIDENCE with
                # its reason (empty today).
                qualified = stage + ':' + item
                for artifact, raw in evidences:
                    sha = _digest(raw)
                    for seen, key, label in (
                            (seen_artifacts, artifact,
                             'artifact'),
                            (seen_shas, sha, 'sha256')):
                        other = seen.get(key)
                        if other is not None \
                                and other != qualified \
                                and frozenset(
                                    (other, qualified)) \
                                not in LINE_SHARED_EVIDENCE \
                                and frozenset(
                                    (other.rsplit(':', 1)[-1],
                                     item)) \
                                not in LINE_SHARED_EVIDENCE:
                            problems.append(
                                'items ' + other + ' and '
                                + qualified + ' bind the '
                                'same evidence ' + label
                                + ' (' + str(key)[:64]
                                + ') — each item validates '
                                'its own producer artifact, '
                                'packet-wide across all '
                                'stages')
                        seen.setdefault(key, qualified)
                problems.extend(_line_typed_problems(
                    stage, item, entry, base, evidences,
                    ep_num, record))
                doc = _line_json(evidences[0][1])
                if doc is not None:
                    receipt_docs[item] = doc
        elif status == 'waived':
            if item in ('packaging', 'previous_distribution',
                        'narration_two_part'):
                problems.append('item ' + item + ' cannot be waived — LINE waivers are excluded for packaging/previous_distribution/narration_two_part')
                continue
            rule = 'LINE:' + stage + ':' + item
            _row, probs, _errs = _applicable_rows(
                tick.get('register'), rule, record_path,
                stage, _applicability_date(entry))
            if item in ('packaging',
                        'previous_distribution',
                        'narration_two_part',
                        'owner_viewing_approval') \
                    and isinstance(_row, dict) \
                    and str(_row.get('owner', '')
                            ).strip().casefold() != 'owner':
                problems.append(
                    'item ' + item + ' waiver register '
                    'owner is not the owner — agent-waived '
                    'blocking items refuse')
            if probs:
                problems.append(
                    'item ' + item + ' claims a waiver '
                    'without an applicable register row '
                    '(rule ' + rule + ': '
                    + ', '.join(probs) + ')')
        else:
            problems.append(
                'item ' + item + ' status ' + repr(status)
                + " is neither 'done' nor 'waived'")
    for item in sorted(set(checklist) - set(items) - {'single_take'}):
        problems.append('unknown checklist item ' + item)
    # Hook/title single home: packaging.md (topic) is the
    # home; angle-hook.md Hook and comparison/final titles
    # must agree with it when both sides exist.
    def _tick_text(stage_name, item_name):
        stages = (record or {}).get('stages') or {}
        ent = entry if stage_name == stage else \
            stages.get(stage_name)
        if not isinstance(ent, dict):
            return None
        tick = (ent.get('line_checklist') or {}).get(item_name)
        if not isinstance(tick, dict) or \
                tick.get('status') != 'done':
            return None
        ev = tick.get('evidence')
        bindings = ev if isinstance(ev, list) else [ev]
        for b in bindings:
            if isinstance(b, dict) and isinstance(
                    b.get('artifact'), str):
                path = _packet_file(base, b['artifact'])
                if path is not None:
                    return path.read_text(
                        encoding='utf-8', errors='replace')
        return None
    def _field(text, label):
        if not text:
            return None
        m = re.search(r'(?im)^\s*' + label +
                      r'\s*:\s*(.+)$', text)
        return m.group(1).strip().strip('"') if m else None
    packaging_text = _tick_text('topic', 'packaging')
    pack_hook = _field(packaging_text, 'Hook')
    pack_title = _field(packaging_text, 'Title')
    angle_hook = _field(_tick_text('comparison',
                                   'angle_hook'), 'Hook')
    if pack_hook and angle_hook and \
            pack_hook.casefold() != angle_hook.casefold():
        problems.append(
            'angle-hook.md Hook disagrees with '
            'packaging.md Hook — packaging is the hook '
            'single home')
    titles_text = _tick_text('comparison', 'title')
    if pack_title and titles_text:
        found = re.findall(r'"(.+?)"', titles_text)
        if found and pack_title.casefold() not in \
                [f.strip().casefold() for f in found]:
            problems.append(
                'comparison title disagrees with '
                'packaging.md Title — packaging is the '
                'title single home')
    studio_doc = receipt_docs.get('studio_order') or {}
    if pack_title and studio_doc.get('title') and \
            str(studio_doc['title']).strip().casefold() \
            != pack_title.casefold():
        problems.append(
            'studio_order title disagrees with '
            'packaging.md Title')
    publish = receipt_docs.get('publish_scheduled') or {}
    studio = receipt_docs.get('studio_order') or {}
    if publish.get('video_id') and studio.get('video_id') \
            and publish['video_id'] != studio['video_id']:
        problems.append(
            'studio_order video_id does not match '
            'publish_scheduled video_id — the Studio '
            'read-back is of a different upload')
    return [prefix + p + suffix for p in problems]


def catalogue_consistency_errors(catalogue,
                                 channel_read_back=None,
                                 today=None, now=None):
    """Consistency verdicts for the series catalogue
    (audit finding 8b; owner order, 2026-12-10;
    freshness extension, external verifier verdict
    2026-12-10; past-dated scheduled entries, verifier
    item 5, 2026-12-10).

    The catalogue is the EndCard gate's independent
    truth, maintained by hand at topic/publication; a
    stale edit (a published episode still heading the
    queue) certifies a wrong NEXT card. No episode
    numbers are hardcoded, so it stays true as the
    catalogue advances: published entries numbered
    1..N in order with unique topics and video ids;
    scheduled entries numbered consecutively after the
    published run, no scheduled/in-production topic
    already published (topic or alias) or queued, and
    no topic in two places at once; the queue
    non-empty (its head is the next unproduced
    episode), every queued topic carrying its card
    title.

    Freshness: internal consistency alone compares the
    catalogue to itself — E15 stayed 'scheduled' after
    it published and every internal check passed. When
    `channel_read_back` is supplied it is judged too:
    a mapping {video_id: status} (status 'published'/
    'public', 'scheduled', 'private', …; a value may
    also be a mapping carrying 'status'/'privacy')
    read back from the channel at publication
    verification (docs/RUNBOOK.md, publication
    verification). A published entry the read-back
    does not show as published, a channel-published
    video no published entry claims (the stale
    'scheduled' shape), and a scheduled/in-production
    entry whose video is already published are each
    flagged. channel_read_back=None means no read-back
    was performed and only the internal verdicts run —
    absence of a read-back is never itself a pass on
    freshness; the caller that claims freshness must
    supply the mapping (an empty mapping flags every
    published entry as missing).

    Past-dated scheduled entries (verifier item 5): a
    scheduled entry whose publish_date is before today
    is stale by the calendar alone — its publication
    day came and the catalogue never moved it — and
    flags even with no channel read-back supplied.
    `today` is injectable for testability (a date or
    ISO date string); the default is the real today.
    A scheduled entry with no parseable publish_date
    flags too: it cannot prove it is not past-dated.
    Publishing today is not past-dated.
    """
    if not isinstance(catalogue, dict):
        return ['series catalogue is not a JSON object']
    errors = []
    today_day = _parse_date(today) if today is not None \
        else date.today()
    if today_day is None:
        errors.append(
            'today parameter ' + repr(today) + ' is not a '
            'parseable date — past-dated scheduled '
            'entries cannot be judged from it')
    published = catalogue.get('published')
    queue = catalogue.get('queue')
    if not isinstance(published, list):
        errors.append('series catalogue published is not a list')
        published = []
    if not isinstance(queue, list) or not queue:
        errors.append('series catalogue queue is empty or not '
                      'a list — its head must name the next '
                      'unproduced episode')
        queue = queue if isinstance(queue, list) else []

    def norm(value):
        return re.sub(r'[^a-z0-9]+', ' ',
                      value.lower()).strip() \
            if isinstance(value, str) else ''

    published_names = {}
    seen_ids = {}
    for index, entry in enumerate(published, start=1):
        if not isinstance(entry, dict):
            errors.append('published entry ' + str(index)
                          + ' is not an object')
            continue
        if entry.get('n') != index:
            errors.append(
                'published entries must be numbered 1..N in '
                'order; entry ' + str(index) + ' carries n='
                + repr(entry.get('n')))
        topic = norm(entry.get('topic'))
        if not topic:
            errors.append('published entry ' + str(index)
                          + ' carries no topic')
        vid = entry.get('video_id')
        if not isinstance(vid, str) or not vid.strip():
            errors.append('published entry ' + str(index)
                          + ' (' + str(entry.get('topic'))
                          + ') carries no video_id')
        elif not _VIDEO_ID_RE.match(vid):
            errors.append(
                'published entry ' + str(index)
                + ' video_id ' + repr(vid)
                + ' is not an 11-character YouTube '
                'video id')
        elif vid in seen_ids:
            errors.append('video_id ' + vid + ' is claimed by '
                          'published entries '
                          + str(seen_ids[vid]) + ' and '
                          + str(index))
        else:
            seen_ids[vid] = index
        for name in [entry.get('topic')] \
                + list(entry.get('aliases') or []):
            key = norm(name)
            if key:
                published_names.setdefault(key, index)
    seen_queue = {}
    for index, entry in enumerate(queue):
        if not isinstance(entry, dict):
            errors.append('queue entry ' + str(index)
                          + ' is not an object')
            continue
        topic = norm(entry.get('topic'))
        if not topic:
            errors.append('queue entry ' + str(index)
                          + ' carries no topic')
            continue
        if not isinstance(entry.get('card_title'), str) \
                or not entry['card_title'].strip():
            errors.append('queue entry ' + repr(entry.get('topic'))
                          + ' carries no card_title')
        if topic in published_names:
            errors.append(
                'queue entry ' + repr(entry.get('topic'))
                + ' is already published (published entry '
                + str(published_names[topic])
                + ') — a published episode in the queue '
                'makes the queue head stale')
        if topic in seen_queue:
            errors.append('queue topic '
                          + repr(entry.get('topic'))
                          + ' appears twice in the queue')
        seen_queue[topic] = index
    current = catalogue.get('in_production')
    if current is not None:
        if not isinstance(current, dict) \
                or not norm(current.get('topic')):
            errors.append('in_production carries no topic')
        else:
            topic = norm(current.get('topic'))
            if topic in published_names:
                errors.append(
                    'in_production topic '
                    + repr(current.get('topic'))
                    + ' is already published')
            if topic in seen_queue:
                errors.append(
                    'in_production topic '
                    + repr(current.get('topic'))
                    + ' still stands in the queue — the '
                    'queue head is then not the next '
                    'unproduced episode')
    scheduled = catalogue.get('scheduled')
    if scheduled is None:
        scheduled = []
    if not isinstance(scheduled, list):
        errors.append('series catalogue scheduled is not '
                      'a list')
        scheduled = []
    seen_scheduled = {}
    for offset, entry in enumerate(scheduled):
        want_n = len(published) + offset + 1
        if not isinstance(entry, dict):
            errors.append('scheduled entry ' + str(offset)
                          + ' is not an object')
            continue
        if entry.get('n') != want_n:
            errors.append(
                'scheduled entries must be numbered '
                'consecutively after the published run; '
                'entry ' + str(offset) + ' carries n='
                + repr(entry.get('n')) + ', expected '
                + str(want_n))
        publish_day = _parse_date(entry.get('publish_date'))
        if publish_day is None:
            errors.append(
                'scheduled entry '
                + repr(entry.get('topic'))
                + ' carries no parseable publish_date ('
                + repr(entry.get('publish_date'))
                + ') — it cannot prove it is not '
                'past-dated')
        elif today_day is not None \
                and publish_day < today_day:
            errors.append(
                'scheduled entry '
                + repr(entry.get('topic'))
                + ' publish_date ' + str(publish_day)
                + ' is before today ' + str(today_day)
                + ' — a scheduled entry whose publish '
                'date has passed is a stale catalogue '
                '(move it to published at publication '
                'verification, or correct the date)')
        topic = norm(entry.get('topic'))
        if not topic:
            errors.append('scheduled entry ' + str(offset)
                          + ' carries no topic')
            continue
        if topic in published_names:
            errors.append(
                'scheduled entry ' + repr(entry.get('topic'))
                + ' is already published (published entry '
                + str(published_names[topic]) + ') — a '
                'published episode still standing as '
                'scheduled is a stale catalogue')
        if topic in seen_queue:
            errors.append(
                'scheduled entry ' + repr(entry.get('topic'))
                + ' still stands in the queue')
        if topic in seen_scheduled:
            errors.append('scheduled topic '
                          + repr(entry.get('topic'))
                          + ' appears twice as scheduled')
        seen_scheduled[topic] = offset
        vid = entry.get('video_id')
        # Red-team 2026-12-11: seen_ids recorded only
        # published entries, so two scheduled episodes
        # could share one video_id, any string counted
        # as an id, and publish_at was never parsed or
        # compared to publish_date/today.
        if isinstance(vid, str) and vid.strip():
            if not _VIDEO_ID_RE.match(vid):
                errors.append(
                    'scheduled entry '
                    + repr(entry.get('topic'))
                    + ' video_id ' + repr(vid)
                    + ' is not an 11-character YouTube '
                    'video id')
            elif vid in seen_ids:
                errors.append(
                    'video_id ' + vid + ' is claimed by '
                    + str(seen_ids[vid])
                    + ' and scheduled entry '
                    + repr(entry.get('topic'))
                    + ' — one video cannot be two '
                    'episodes')
            else:
                seen_ids[vid] = ('scheduled entry '
                                 + repr(entry.get('topic')))
        if entry.get('publish_at') is not None:
            moment = _parse_moment_strict(
                entry.get('publish_at'))
            if moment is None:
                errors.append(
                    'scheduled entry '
                    + repr(entry.get('topic'))
                    + ' publish_at '
                    + repr(entry.get('publish_at'))
                    + ' does not parse as a timestamp')
            else:
                if publish_day is not None and abs(
                        (moment.date()
                         - publish_day).days) > 1:
                    errors.append(
                        'scheduled entry '
                        + repr(entry.get('topic'))
                        + ' publish_at '
                        + repr(entry.get('publish_at'))
                        + ' disagrees with publish_date '
                        + repr(entry.get('publish_date')))
                now_moment = _parse_moment_strict(now) \
                    if isinstance(now, str) else now
                if now_moment is None:
                    now_moment = datetime.now(timezone.utc)
                if moment <= now_moment:
                    errors.append(
                        'scheduled entry '
                        + repr(entry.get('topic'))
                        + ' publish_at '
                        + repr(entry.get('publish_at'))
                        + ' is already past (now '
                        + now_moment.isoformat() + ')'
                        ' — a scheduled moment already '
                        'past is a stale catalogue')
    if isinstance(current, dict) \
            and current.get('n') is not None \
            and current.get('n') != len(published) \
            + len(scheduled) + 1:
        errors.append(
            'in_production carries n='
            + repr(current.get('n')) + ', expected '
            + str(len(published) + len(scheduled) + 1)
            + ' (after the published and scheduled runs)')
    if isinstance(current, dict) \
            and norm(current.get('topic')) in seen_scheduled:
        errors.append(
            'in_production topic '
            + repr(current.get('topic'))
            + ' also stands as scheduled')
    if channel_read_back is not None:
        if not isinstance(channel_read_back, dict):
            errors.append(
                'channel read-back is not a mapping '
                '{video_id: status} — freshness cannot '
                'be verified from it')
        else:
            def read_status(value):
                if isinstance(value, dict):
                    value = value.get('status') \
                        or value.get('privacy') \
                        or value.get('privacy_status')
                return value.strip().lower() \
                    if isinstance(value, str) else ''
            live = {vid for vid, value
                    in channel_read_back.items()
                    if read_status(value)
                    in ('published', 'public')}
            for entry in published:
                if not isinstance(entry, dict):
                    continue
                vid = entry.get('video_id')
                if isinstance(vid, str) and vid.strip() \
                        and vid not in live:
                    errors.append(
                        'published entry '
                        + str(entry.get('n')) + ' ('
                        + str(entry.get('topic')) + ', '
                        + vid + ') is not shown as '
                        'published by the channel '
                        'read-back — catalogue/channel '
                        'mismatch')
            for vid in sorted(live):
                if vid not in seen_ids:
                    errors.append(
                        'channel read-back shows ' + str(vid)
                        + ' published but no published '
                        'catalogue entry claims it — a '
                        'stale catalogue (an episode '
                        'published on the channel still '
                        'standing as scheduled or '
                        'unrecorded)')
            for label, entries in (
                    ('scheduled', scheduled),
                    ('in_production',
                     [current] if isinstance(current, dict)
                     else [])):
                for entry in entries:
                    if not isinstance(entry, dict):
                        continue
                    vid = entry.get('video_id')
                    if isinstance(vid, str) \
                            and vid in live:
                        errors.append(
                            label + ' entry '
                            + repr(entry.get('topic'))
                            + ' (' + vid + ') is already '
                            'published on the channel '
                            'read-back — move it to '
                            'published')
    if _parse_date(catalogue.get('updated')) is None:
        errors.append('series catalogue carries no parseable '
                      'updated date')
    return errors


def _factual_review_errors(record, entry, base=None):
    """The factual-review gate (root-fix batch 2, 2026-12-04;
    rule D16): every open scene_sample entry stands only
    with a structured factual_review record of the exact
    delivered file — the fresh-eyes factual viewer pass,
    hash-bound with the cold review's mechanism (era
    deletion family 4: no topic-date era)."""
    rule = FACTUAL_REVIEW_RULE
    review = entry.get('factual_review')
    if not isinstance(review, dict):
        return ["stage 'scene_sample' must carry a "
                'factual_review record {file_sha256, routes, '
                'triage_ref}: the fresh-eyes factual viewer '
                'pass — a non-builder reading the delivered '
                'file against the locked text, claim ledger, '
                'series catalogue and queue — is required '
                '(docs/STAGE_RULES.md, ' + rule + ')']
    errors = []
    media_sha = None
    if base is not None:
        media_sha, _media_file = _json_media(base, entry)
    want_sha = media_sha if media_sha is not None \
        else entry.get('sha256')
    if review.get('file_sha256') != want_sha:
        errors.append(
            "stage 'scene_sample' factual_review.file_sha256 "
            'does not match ' +
            ('the media hash declared by the stage manifest'
             if media_sha is not None else
             "the stage artifact's recorded SHA-256") +
            ' — the factual pass must be on the exact '
            'delivered file, and a re-render invalidates it '
            '(docs/STAGE_RULES.md, ' + rule + ')')
    routes = review.get('routes')
    if (not isinstance(routes, list) or not routes
            or any(not isinstance(r, str) or not r.strip()
                   for r in routes)):
        errors.append(
            "stage 'scene_sample' factual_review.routes must "
            'list the route(s) that ran the fresh-eyes pass '
            '(docs/STAGE_RULES.md, ' + rule + ')')
    triage = review.get('triage_ref')
    if not isinstance(triage, str) or not triage.strip():
        errors.append(
            "stage 'scene_sample' factual_review.triage_ref "
            'must reference the recorded triage of every '
            'factual-pass finding (accepted / '
            'rejected-with-evidence) '
            '(docs/STAGE_RULES.md, ' + rule + ')')
    else:
        resolved = _resolve_triage(base, triage)
        if resolved is None:
            errors.append(
                "stage 'scene_sample' factual_review."
                "triage_ref '" + triage + "' does not resolve "
                'to an existing file (looked relative to the '
                'record directory and the repository root) — '
                'the triage receipt must be a real recorded '
                'file (docs/STAGE_RULES.md, ' + rule + ')')
        else:
            text = resolved.read_text(encoding='utf-8',
                                      errors='replace')
            if not re.search(r'ACCEPTED|REJECTED', text):
                errors.append(
                    "stage 'scene_sample' factual_review."
                    "triage_ref '" + triage + "' holds no "
                    'structured triage (no ACCEPTED / REJECTED '
                    'finding verdicts) — the receipt must '
                    'record the verdict and evidence per '
                    'finding (docs/STAGE_RULES.md, ' + rule +
                    ')')
            if 'sealed_on' in entry:
                digest = _digest(resolved.read_bytes())
                if review.get('triage_sha256') != digest:
                    errors.append(
                        "stage 'scene_sample' factual_review."
                        'triage_sha256 does not match the '
                        'triage file at ' + triage + ' — the '
                        'receipt stored in the record must be '
                        'the exact triage file '
                        '(docs/STAGE_RULES.md, ' + rule + ')')
    return errors


def _stills_review_errors(stage, entry, base=None, ep_num=None):
    """The stills-review gate (owner decision, 2026-11-23):
    a scene_sample / full_render entry stands only with a
    structured stills_review record of the assembled stills
    pack (era deletion family 3: no cutoff)."""
    rule = STILLS_REVIEW_RULES[stage]
    if stage == 'scene_sample':
        # Programme item (m): the stills pack's web review
        # at the sample stage is removed with the samples
        # review (the pack is still assembled and measured
        # by the deterministic stills/preflight machinery
        # before the cut). Its web review binds at the
        # full_render stage (F8). A stills_review bound
        # here is refused, not ignored.
        if entry.get('stills_review') is not None:
            return ["stage 'scene_sample' carries a "
                    'stills_review record — the sample-stage '
                    'web review was removed, not made '
                    'optional (docs/STAGE_RULES.md, D14)']
        return []
    review = entry.get('stills_review')
    if not isinstance(review, dict):
        return ["stage '" + stage + "' must carry a stills_review record "
                '{pack_ref, pack_sha256, routes, triage_ref, muted_probe}: '
                'a cold review of the assembled stills pack is required '
                'before the video render (docs/STAGE_RULES.md, ' +
                rule + ')']
    errors = []
    pack = review.get('pack_ref')
    if not isinstance(pack, str) or not pack.strip():
        errors.append(
            "stage '" + stage + "' stills_review.pack_ref must reference "
            'the assembled stills pack file (docs/STAGE_RULES.md, ' +
            rule + ')')
    else:
        resolved = _resolve_triage(base, pack)
        if resolved is None:
            errors.append(
                "stage '" + stage + "' stills_review.pack_ref '" + pack +
                "' does not resolve to an existing file (looked relative "
                'to the record directory and the repository root) — the '
                'pack must be a real recorded file '
                '(docs/STAGE_RULES.md, ' + rule + ')')
        elif review.get('pack_sha256') != _digest(resolved.read_bytes()):
            errors.append(
                "stage '" + stage + "' stills_review.pack_sha256 does "
                'not match the pack file at ' + pack + ' — the review '
                'must be of the exact assembled pack, and a changed '
                'shot list or still invalidates it '
                '(docs/STAGE_RULES.md, ' + rule + ')')
    routes = review.get('routes')
    if (not isinstance(routes, list) or not routes
            or any(not isinstance(r, str) or not r.strip()
                   for r in routes)):
        errors.append(
            "stage '" + stage + "' stills_review.routes must list the "
            'independent routes that actually ran'
            ' (docs/STAGE_RULES.md, ' + rule + ')')
    triage = review.get('triage_ref')
    if not isinstance(triage, str) or not triage.strip():
        errors.append(
            "stage '" + stage + "' stills_review.triage_ref must "
            'reference the recorded triage of every stills-review '
            'finding (accepted / rejected-with-evidence) '
            '(docs/STAGE_RULES.md, ' + rule + ')')
    else:
        resolved = _resolve_triage(base, triage)
        if resolved is None:
            errors.append(
                "stage '" + stage + "' stills_review.triage_ref '" +
                triage + "' does not resolve to an existing file "
                '(looked relative to the record directory and the '
                'repository root) — the triage receipt must be a real '
                'recorded file (docs/STAGE_RULES.md, ' + rule + ')')
        else:
            text = resolved.read_text(encoding='utf-8', errors='replace')
            if not re.search(r'ACCEPTED|REJECTED', text):
                errors.append(
                    "stage '" + stage + "' stills_review.triage_ref '" +
                    triage + "' holds no structured triage (no ACCEPTED "
                    '/ REJECTED finding verdicts) — the receipt must '
                    'record the verdict and evidence per finding '
                    '(docs/STAGE_RULES.md, ' + rule + ')')
            if 'sealed_on' in entry:
                digest = _digest(resolved.read_bytes())
                if review.get('triage_sha256') != digest:
                    errors.append(
                        "stage '" + stage + "' stills_review."
                        'triage_sha256 does not match the triage file '
                        'at ' + triage + ' — the receipt stored in the '
                        'record must be the exact triage file '
                        '(docs/STAGE_RULES.md, ' + rule + ')')
    probe = review.get('muted_probe')
    if not isinstance(probe, dict):
        errors.append(
            "stage '" + stage + "' stills_review.muted_probe must "
            'record the muted-viewer probe {questions, results} — one '
            'reading per key-frame question (docs/STAGE_RULES.md, ' +
            rule + ')')
    else:
        questions = probe.get('questions')
        results = probe.get('results')
        if not isinstance(questions, int) or isinstance(questions, bool) \
                or questions < 0:
            errors.append(
                "stage '" + stage + "' stills_review.muted_probe."
                'questions must be the count of key-frame questions '
                'in the pack (docs/STAGE_RULES.md, ' + rule + ')')
        if not isinstance(results, list):
            errors.append(
                "stage '" + stage + "' stills_review.muted_probe."
                'results must list one reading per question '
                '(docs/STAGE_RULES.md, ' + rule + ')')
        else:
            if isinstance(questions, int) \
                    and not isinstance(questions, bool) \
                    and len(results) != questions:
                errors.append(
                    "stage '" + stage + "' stills_review.muted_probe "
                    'records ' + str(len(results)) + ' readings for ' +
                    str(questions) + ' questions — every key-frame '
                    'question must carry a recorded reading '
                    '(docs/STAGE_RULES.md, ' + rule + ')')
            for item in results:
                if not isinstance(item, dict) \
                        or not isinstance(item.get('qid'), str) \
                        or not item.get('qid').strip() \
                        or item.get('verdict') not in STILLS_PROBE_VERDICTS:
                    errors.append(
                        "stage '" + stage + "' stills_review."
                        'muted_probe has a malformed result entry: ' +
                        json.dumps(item, ensure_ascii=False,
                                   sort_keys=True) +
                        ' (docs/STAGE_RULES.md, ' + rule + ')')
                elif item['verdict'] == 'mismatch' \
                        and not (isinstance(item.get('note'), str)
                                 and item['note'].strip()):
                    errors.append(
                        "stage '" + stage + "' stills_review."
                        "muted_probe result '" + item['qid'] + "' is a "
                        'mismatch without a triage note — a mismatch '
                        'is a triage item and must carry its '
                        'disposition (docs/STAGE_RULES.md, ' + rule + ')')
    # Pack containment + muted-probe cross-check (R6-F19 and
    # R4-A/R5-#4): when the pack file and the files committed
    # beside it are present, the pack's own recorded hashes are
    # re-verified against them, and the probe's questions are
    # cross-checked against the pack's own questions — a probe
    # question or result the pack does not contain fails.
    if base is not None and isinstance(pack, str) and pack.strip():
        pack_path = _resolve_triage(base, pack)
        pack_data = None
        if pack_path is not None:
            try:
                pack_data = json.loads(pack_path.read_text(
                    encoding='utf-8'))
            except (OSError, ValueError):
                pack_data = None
            if pack_data is None:
                # v2.11 (Class M1, F-10): the pack file is
                # present (and hash-bound above) but cannot be
                # parsed, so the sheet/questions cross-checks
                # below cannot run — INCOMPLETE, not a silent
                # skip.
                errors.append(_check_runner().incomplete_marker(
                    "stage '" + stage + "' stills pack at " + pack
                    + ' is not parseable JSON, so the pack '
                    'cross-checks could not run (v2.11, Class '
                    'M1, F-10)'))
        if isinstance(pack_data, dict):
            sheets = pack_data.get('sheets')
            if isinstance(sheets, list):
                for sheet in sheets:
                    if isinstance(sheet, dict) \
                            and isinstance(sheet.get('file'), str) \
                            and isinstance(sheet.get('sha256'), str):
                        cand = pack_path.parent / sheet['file']
                        if cand.is_file() \
                                and _digest(cand.read_bytes()) \
                                != sheet['sha256']:
                            errors.append(
                                "stage '" + stage + "' stills pack "
                                'sheet ' + sheet['file'] +
                                ' has changed since the pack recorded '
                                'its SHA-256 (sheets[].sha256 '
                                'mismatch) — the reviewed pack must '
                                'be the committed pack '
                                '(docs/STAGE_RULES.md, ' + rule + ')')
            # CR PR#8 6f5: the verified questions FILE is
            # required — the builder writes a hashed file
            # even for zero questions. A numeric count or
            # an inline list in pack.json never substitutes:
            # the cross-check reads IDs only from the file
            # whose bytes match questions_sha256, and a
            # missing/unverified file blocks, never skips.
            qpath = None
            qfile = pack_data.get('questions_file')
            if not isinstance(qfile, str) or not qfile.strip():
                errors.append(
                    "stage '" + stage + "' stills pack "
                    'records no questions_file — the '
                    'muted-probe cross-check requires the '
                    'verified questions file the builder '
                    'writes, not a count or an inline list '
                    '(docs/STAGE_RULES.md, ' + rule + ')')
            elif Path(qfile).name != qfile:
                errors.append(
                    "stage '" + stage + "' stills pack "
                    'questions_file ' + qfile
                    + ' is not a plain file name beside '
                    'the pack (docs/STAGE_RULES.md, '
                    + rule + ')')
            else:
                cand = pack_path.parent / qfile
                if cand.is_file():
                    qpath = cand
                else:
                    errors.append(
                        "stage '" + stage + "' stills "
                        'pack questions file ' + qfile
                        + ' named by pack.json is '
                        'missing beside the pack — the '
                        'muted-probe cross-check cannot '
                        'run (docs/STAGE_RULES.md, '
                        + rule + ')')
            qsha = pack_data.get('questions_sha256')
            qverified = False
            if qpath is not None:
                if not isinstance(qsha, str):
                    errors.append(
                        "stage '" + stage + "' stills pack "
                        'records no questions_sha256, so the '
                        'questions file ' + str(qfile)
                        + ' cannot be verified against the pack '
                        '(docs/STAGE_RULES.md, ' + rule + ')')
                elif _digest(qpath.read_bytes()) != qsha:
                    errors.append(
                        "stage '" + stage + "' stills pack "
                        'questions file ' + str(qfile) +
                        ' has changed since the pack recorded its '
                        'SHA-256 (questions_sha256 mismatch) '
                        '(docs/STAGE_RULES.md, ' + rule + ')')
                else:
                    qverified = True
            qids = None
            if qverified:
                try:
                    qdata = json.loads(qpath.read_text(
                        encoding='utf-8'))
                except (OSError, ValueError):
                    qdata = None
                qlist = qdata.get('questions') \
                    if isinstance(qdata, dict) else None
                if not isinstance(qlist, list) or any(
                        not isinstance(i, dict)
                        or not isinstance(i.get('qid'), str)
                        or not i['qid'].strip()
                        for i in qlist):
                    # v2.11 (Class M1, F-11): the verified
                    # questions file is unreadable or holds
                    # malformed entries, so the muted-probe
                    # cross-check cannot run — INCOMPLETE,
                    # not a silent skip.
                    errors.append(
                        _check_runner().incomplete_marker(
                            "stage '" + stage + "' stills pack "
                            'questions file ' + str(qfile)
                            + ' is not parseable JSON with '
                            'string qids, so the '
                            'muted-probe cross-check could not '
                            'run (v2.11, Class M1, F-11)'))
                else:
                    qids = [i['qid'] for i in qlist]
                    qcount = pack_data.get('questions')
                    if isinstance(qcount, int) \
                            and not isinstance(qcount, bool) \
                            and qcount != len(qids):
                        errors.append(
                            "stage '" + stage + "' stills pack "
                            'records questions=' + str(qcount)
                            + ' but its verified questions '
                            'file holds ' + str(len(qids))
                            + ' — the pack count must agree '
                            'with the file (docs/STAGE_RULES.md, '
                            + rule + ')')
            if qids is not None and isinstance(probe, dict):
                pcount = probe.get('questions')
                if isinstance(pcount, int) \
                        and not isinstance(pcount, bool) \
                        and pcount != len(qids):
                    errors.append(
                        "stage '" + stage + "' stills_review."
                        'muted_probe records ' + str(pcount) +
                        ' questions but the pack itself holds ' +
                        str(len(qids)) + ' — the probe must cover '
                        "the pack's own questions "
                        '(docs/STAGE_RULES.md, ' + rule + ')')
                presults = probe.get('results')
                if isinstance(presults, list):
                    for item in presults:
                        if isinstance(item, dict) \
                                and item.get('qid') not in qids:
                            errors.append(
                                "stage '" + stage + "' stills_review."
                                "muted_probe result '" +
                                str(item.get('qid')) + "' is not a "
                                'question in the pack — a probe '
                                'reading must answer a question the '
                                'pack contains (docs/STAGE_RULES.md, '
                                + rule + ')')
    return errors


def _bound_preflight(entry, base, rule, no_binding_text):
    """Resolve the preflight record bound into a scene_sample
    entry — the binding D6 and D15 both read (the entry's
    ``preflight`` {artifact, sha256}, or a ``preflight_record``
    binding inside the scene-sample record's own JSON).

    Returns (preflight, errors): the parsed record and no
    errors, or None and the rule's BLOCKED errors — a missing
    binding, an unresolvable or changed file, or unreadable
    JSON all fail closed, worded for `rule`.
    """
    blocked = ["stage 'scene_sample' " + rule + " is BLOCKED: "]
    binding = entry.get('preflight')
    if not isinstance(binding, dict) and base is not None:
        rel = entry.get('artifact')
        if isinstance(rel, str) and rel.endswith('.json'):
            try:
                data = json.loads(_artifact_path(base, rel).read_text(
                    encoding='utf-8'))
            except (OSError, ValueError):
                data = None
            if isinstance(data, dict):
                for key in ('preflight_record', 'preflight'):
                    if isinstance(data.get(key), dict):
                        binding = data[key]
                        break
    if not isinstance(binding, dict):
        return None, [blocked[0] + no_binding_text]
    ref = (binding.get('artifact') or binding.get('file')
           or binding.get('ref'))
    want = binding.get('sha256')
    if not isinstance(ref, str) or not ref.strip() \
            or not isinstance(want, str):
        return None, [blocked[0] + 'the preflight binding must record '
                      '{artifact, sha256} (docs/STAGE_RULES.md, '
                      + rule + ')']
    resolved = _resolve_triage(base, ref) if base is not None else None
    if resolved is None:
        return None, [blocked[0] + "the bound preflight record '" + ref +
                      "' does not resolve to an existing file "
                      '(docs/STAGE_RULES.md, ' + rule + ')']
    if _digest(resolved.read_bytes()) != want:
        return None, ["stage 'scene_sample' " + rule +
                      ': the preflight record at ' + ref +
                      ' has changed since it was bound (SHA-256 '
                      'mismatch) (docs/STAGE_RULES.md, ' + rule + ')']
    try:
        # v2.9 (harvest-7 audit-5 C-F6): duplicate keys are
        # refused — a record whose text shows one verdict and
        # whose parsed body (last key wins) seals on another
        # is not a record.
        preflight = json.loads(
            resolved.read_text(encoding='utf-8'),
            object_pairs_hook=_no_dup_keys)
    except ValueError:
        return None, [blocked[0] + 'the preflight record at ' + ref +
                      ' is not readable JSON (docs/STAGE_RULES.md, '
                      + rule + ')']
    if not isinstance(preflight, dict):
        return None, [blocked[0] + 'the preflight record at ' + ref +
                      ' is not a JSON record (docs/STAGE_RULES.md, '
                      + rule + ')']
    return preflight, []


def _no_dup_keys(pairs):
    """json object_pairs_hook refusing duplicate keys (v2.9,
    C-F6): the parsed body must be the record a reader sees."""
    obj = {}
    for k, val in pairs:
        if k in obj:
            raise ValueError('duplicate key ' + repr(k))
        obj[k] = val
    return obj


def public_override_notes(record, base=None):
    """Human-readable lines naming every loud override bound
    to this record's scene_sample preflight — printed by the
    check/verify commands so an override is never silent
    (v2.9, item 10; H6 made overrides append-only and bound,
    this makes them visible at read time too)."""
    entry = (record.get('stages') or {}).get('scene_sample') \
        if isinstance(record, dict) else None
    if not isinstance(entry, dict):
        return []
    binding = entry.get('preflight')
    want = binding.get('sha256') if isinstance(binding, dict) \
        else None
    if want is None:
        return []
    lines = []
    for row in _load_overrides(base):
        if isinstance(row, dict) and row.get('gate') == 'D6' \
                and row.get('preflight_sha256') == want:
            exc = row.get('excuses')
            scope = ('excuses: ' + ', '.join(str(x) for x in exc)) \
                if isinstance(exc, list) and exc else \
                'excuses: NONE — this row excuses no reason key'
            lines.append('OVERRIDE (loud): gate '
                         + str(row.get('gate')) + ' by '
                         + str(row.get('by')) + ' on '
                         + str(row.get('date')) + ' — '
                         + str(row.get('reason')) + ' [' + scope
                         + ']')
    # Lean release contract (2026-12-06): advisory layer
    # verdicts are printed at read time too, so a non-PASS
    # verdict the seal read as advisory is never silent.
    preflight, _errs = _bound_preflight(
        entry, base, 'D6', 'the stage entry binds no '
        'preflight record')
    if isinstance(preflight, dict):
        layers = preflight.get('layers')
        layers = layers if isinstance(layers, dict) else {}
        for name in ('validator', 'face_overlap',
                     'zoom_framing'):
            verdict = layers.get(name)
            if verdict is None \
                    or str(verdict).upper() == 'PASS':
                continue
            marking = _advisory_marking(preflight, name)
            if marking is None:
                continue
            covers = True
            if name == 'face_overlap':
                covers = _face_advisory_stands(preflight)
            elif name == 'zoom_framing':
                covers = _zoom_advisory_covers(preflight,
                                               marking)
            if covers:
                lines.append(
                    'ADVISORY (' + LEAN_RELEASE_CONTRACT
                    + '): preflight layer ' + name + ' reports '
                    + str(verdict) + ' with '
                    + str(len(marking.get('findings') or []))
                    + ' finding(s) recorded in the bound '
                    'preflight record — non-blocking under '
                    'the lean release contract')
    return lines


def _bound_media(entry, base):
    """(path, measured_sha256, excerpts, problem) for the
    media a stage entry binds — the film rendered_hold
    intervals must have been measured on (CR PR #8).

    The entry artifact is either the media file itself or
    a record JSON whose ``deliverable`` block names it
    (the D12 scene-sample shape, which also declares the
    three excerpt windows the sample concatenates; the
    full-render record shape, no excerpts — the whole
    film). The hash returned is MEASURED from packet
    bytes, never the declared value: a named file is read
    and must match its bound hash, an unnamed one is
    located in the packet by its bound hash (the D12
    pattern). ``excerpts`` is the validated excerpt list
    for a sample record, else None (identity timing: the
    media carries episode time). Anything unresolvable
    returns a problem — intervals that cannot be tied to
    the media being sealed are not evidence for it."""
    if base is None or not isinstance(entry, dict):
        return None, None, None, (
            'no packet base was given, so the bound '
            'deliverable media cannot be resolved')
    rel = entry.get('artifact')
    declared = entry.get('sha256')
    media_file = None
    excerpts = None
    if isinstance(rel, str) and rel.endswith('.json'):
        declared, media_file = _json_media(base, entry)
        if declared is None:
            return None, None, None, (
                'the stage record names no deliverable '
                'media (deliverable {file, sha256}), so '
                'the media the rendered intervals were '
                'measured on cannot be resolved')
        try:
            doc = json.loads(_artifact_path(
                base, rel).read_text(encoding='utf-8'))
        except (OSError, ValueError):
            doc = None
        deliverable = doc.get('deliverable') \
            if isinstance(doc, dict) else None
        raw = deliverable.get('excerpts') \
            if isinstance(deliverable, dict) else None
        if raw is not None:
            def _ex_ok(ex):
                if not isinstance(ex, dict):
                    return False
                lo = _finite_time(ex.get('start_s'))
                hi = _finite_time(ex.get('end_s'))
                return lo is not None and hi is not None \
                    and 0 <= lo < hi
            ok = isinstance(raw, list) and bool(raw) and all(
                _ex_ok(ex) for ex in raw)
            if not ok:
                return None, None, None, (
                    'the scene-sample record declares '
                    'malformed excerpt windows, so sample '
                    'time cannot be mapped to episode time')
            excerpts = [(float(ex['start_s']),
                         float(ex['end_s'])) for ex in raw]
    path = None
    measured = None
    named = media_file or (rel if not (
        isinstance(rel, str) and rel.endswith('.json'))
        else None)
    if isinstance(named, str) and named.strip():
        try:
            cand = _artifact_path(base, named)
            if cand.is_file():
                path = cand
                measured = _digest(cand.read_bytes())
        except (OSError, ValueError):
            path = None
            measured = None
    if measured is None and isinstance(declared, str):
        found = _find_packet_file_by_hash(base, declared)
        if found is not None:
            try:
                measured = _digest(found.read_bytes())
                path = found
            except OSError:
                measured = None
                path = None
    if measured is None or path is None:
        return None, None, None, (
            'the bound deliverable cannot be resolved to '
            'a file in the packet, so the rendered '
            'intervals cannot be tied to the media being '
            'sealed')
    if isinstance(declared, str) and measured != declared:
        return None, None, None, (
            'the bound deliverable measures '
            + measured[:12] + '… but the entry binds '
            + declared[:12] + '… — the media changed '
            'since it was bound')
    return path, measured, excerpts, None


def _bound_sample_deliverable(entry, base):
    """(measured_sha256, problem) — see _bound_media."""
    _path, measured, _excerpts, problem = _bound_media(
        entry, base)
    if problem is not None:
        # Keep the sample wording the D6 diagnostic and
        # its tests name.
        problem = problem.replace(
            'the bound deliverable',
            'the bound scene-sample deliverable').replace(
            'the media the rendered intervals were '
            'measured on',
            'the sample the rendered intervals were '
            'measured on').replace(
            'the media being sealed',
            'the sample being sealed')
    return measured, problem


def _element_bbox(element):
    """The element's rendered region {x,y,w,h} in
    manifest-env pixels (textBox preferred over bbox),
    or None when the manifest records no usable region.
    Rendered-hold measurement OCRs this region only: a
    same-spelled title elsewhere in the frame cannot
    certify a missing sub (CR PR #8 review 6429625073).
    """
    if not isinstance(element, dict):
        return None
    for key in ('textBox', 'bbox'):
        box = element.get(key)
        if isinstance(box, dict) and all(
                isinstance(box.get(k), (int, float))
                and not isinstance(box.get(k), bool)
                for k in ('x', 'y', 'w', 'h')) \
                and box['w'] > 0 and box['h'] > 0:
            return {k: float(box[k])
                    for k in ('x', 'y', 'w', 'h')}
    return None


def _union_bbox(elements):
    """Union of the elements' rendered regions, or None
    when any element has none — a statement subject is
    measured over the whole statement block, and a
    partial region could miss its own words."""
    boxes = [_element_bbox(e) for e in elements]
    if not boxes or any(b is None for b in boxes):
        return None
    x0 = min(b['x'] for b in boxes)
    y0 = min(b['y'] for b in boxes)
    x1 = max(b['x'] + b['w'] for b in boxes)
    y1 = max(b['y'] + b['h'] for b in boxes)
    return {'x': x0, 'y': y0, 'w': x1 - x0, 'h': y1 - y0}


def _d6_subjects(preflight, base):
    """({(shot_id, element): detail}, problem): the texts
    D6's text_hold gate actually counted, each with the
    reading time it requires, its text, its rendered
    region (bbox + manifest env), and the episode-time
    window it is fully revealed in (CR PR #8).

    Derived from the bound shotlist + manifest (resolved
    by hash, the inputs the trust re-derivation reads)
    and the in-force limits, mirroring gate_text_hold's
    subject selection while reusing window_gates' own
    window binding and word pricing, so the two cannot
    drift apart silently: the derived subject count is
    cross-checked against the gate's own ``checked`` and
    any disagreement is a problem, never a pass. A
    statement group is one subject named
    '<shot_id>:statement' (the gate's own subject name)
    requiring the static-complete tail; every other
    subject requires max(min_hold_s, words /
    hold_words_per_second) for its matched text. The
    interval record's self-declared required_s is never
    consulted."""
    sl_sha = preflight.get('shotlist_sha256')
    mf_sha = preflight.get('manifest_sha256')
    if not isinstance(sl_sha, str) \
            or not isinstance(mf_sha, str):
        return None, ('the preflight record binds no '
                      'shotlist/manifest hashes, so the '
                      'texts D6 checked cannot be derived')
    sl_file = _find_packet_file_by_hash(base, sl_sha)
    mf_file = _find_packet_file_by_hash(base, mf_sha)
    if sl_file is None or mf_file is None:
        return None, ('the bound shotlist/manifest are not '
                      'in the packet, so the texts D6 '
                      'checked cannot be derived')
    try:
        sys.path.insert(0, str(_frozen_tools_dir()))
        import window_gates as _wg
        shotlist = json.loads(sl_file.read_text(
            encoding='utf-8'))
        manifest = json.loads(mf_file.read_text(
            encoding='utf-8'))
        limits = json.loads(
            (_frozen_src_dir() / 'limits.json').read_text(
                encoding='utf-8'))
        glob = limits.get('global') or {}
        wps = float(glob.get('hold_words_per_second', 2.5))
        min_hold = float(glob.get('min_hold_s', 1.2))
        static_min = float((limits.get('complexity') or {})
                           .get('static_first_min_complete_s',
                                0.3))
        fps = float((manifest.get('env') or {}).get('fps')
                    or 30)
        if not (wps > 0 and min_hold > 0
                and static_min > 0 and fps > 0):
            raise ValueError('non-positive hold limit')
        sshots = {s['shot_id']: s
                  for s in shotlist.get('shots', [])}
        mshots = manifest.get('shots', [])
        subjects = {}
        _env = manifest.get('env') or {}
        env = None
        if all(isinstance(_env.get(k), (int, float))
               and not isinstance(_env.get(k), bool)
               and _env.get(k) > 0
               for k in ('width', 'height')):
            env = {'width': float(_env['width']),
                   'height': float(_env['height']),
                   'fps': fps}

        def add(key, need, text, from_s, to_s, bbox=None):
            # A duplicated element id keeps the strictest
            # requirement; the count cross-check below
            # then refuses, since one interval identity
            # cannot cover two counted texts.
            old = subjects.get(key)
            if old is None or need > old['required_s']:
                subjects[key] = {
                    'required_s': need, 'text': text or '',
                    'from_s': float(from_s),
                    'to_s': float(to_s),
                    'bbox': bbox, 'env': env}

        for shot in mshots:
            sid = shot['shot_id']
            sshot = sshots.get(sid) or {}
            windows = _wg._prop_windows(sshot)
            dur = _wg._shot_duration(sshot, shot, fps)
            start = sshot.get('start_s', sshot.get('start'))
            if not isinstance(start, (int, float)) \
                    or isinstance(start, bool):
                frames = shot.get('frames') or {}
                start = (float(frames['from']) / fps
                         if isinstance(frames.get('from'),
                                       (int, float))
                         else 0.0)
            start = float(start)
            stmt_els = []
            for e in shot['elements']:
                if e['kind'] == 'credit':
                    add((sid, e['id']), max(
                        min_hold,
                        _wg.word_count(e.get('text')) / wps),
                        e.get('text'),
                        start + e['frames']['from'] / fps,
                        start + e['frames']['to'] / fps,
                        _element_bbox(e))
                    continue
                if e['kind'] != 'text':
                    continue
                if e.get('role') == 'statement' \
                        or e.get('wordTimes'):
                    stmt_els.append(e)
                    continue
                if e.get('anchors'):
                    continue  # judged by count_window
                win = _wg._bind_window(windows, e)
                if win is None and e.get('role') in (
                        'attribution', 'kicker'):
                    # The window the element rides, exactly
                    # as gate_text_hold binds it.
                    want = 'quote' if e.get('role') \
                        == 'attribution' else None
                    for w in windows:
                        claims = {c for _k, _t, cl
                                  in w['entries']
                                  for c in cl}
                        if want and want in claims:
                            win = w
                            break
                        if not want and claims & {
                                'card', 'endcard'}:
                            win = w
                            break
                if win is None \
                        or 'unresolved_title_at' in win:
                    continue  # a gate violation, not counted
                rs, re_ = win['reveal']
                if not (0 - _wg.EPS <= rs <= re_
                        <= win['out'] <= dur + _wg.EPS):
                    continue  # window_bounds violation
                m_to = e['frames']['to'] / fps
                add((sid, e['id']), max(
                    min_hold,
                    _wg.word_count(e.get('text')) / wps),
                    e.get('text'),
                    start + float(re_),
                    start + min(float(win['out']), m_to),
                    _element_bbox(e))
            if stmt_els and any(e.get('wordTimes')
                                for e in stmt_els):
                last_at = max(
                    float(wt['at']) for e in stmt_els
                    for wt in (e.get('wordTimes') or []))
                add((sid, sid + ':statement'), static_min,
                    ' '.join(e.get('text') or ''
                             for e in stmt_els),
                    start + last_at + 0.25,
                    start + min(e['frames']['to']
                                for e in stmt_els) / fps,
                    _union_bbox(stmt_els))
        _gate = _wg.gate_text_hold(
            mshots, sshots, limits, fps)
        counted = _gate.get('checked')
        _violations = _gate.get('violations') or []
    except Exception as exc:  # fail closed, named
        return None, ('the texts D6 checked cannot be '
                      'derived from the bound inputs ('
                      + type(exc).__name__ + ': '
                      + str(exc)[:120] + ')')
    if _violations:
        # Applicability derives from text PRESENCE, not
        # the counted set (CR PR #8 review 6430044715):
        # ordinary text with no matching prop window is
        # skipped above and counts zero subjects, while
        # gate_text_hold records text_hold_unbound — an
        # empty subject dict then read as genuinely
        # subject-free and NOT_APPLICABLE sealed over
        # unmeasured text. Any gate violation (unbound,
        # unresolved titleAt, window bounds, short hold)
        # is a derivation problem here, never a pass:
        # the caller reports INCOMPLETE.
        _kinds = sorted({str(v.get('kind'))
                         for v in _violations
                         if isinstance(v, dict)})
        return None, ('the text_hold gate re-derived '
                      'from the bound inputs records '
                      + str(len(_violations))
                      + ' violation(s) ('
                      + ', '.join(_kinds) + ') — a text '
                      'subject exists that no measured '
                      'hold covers, so applicability and '
                      'coverage cannot derive from the '
                      'counted set alone')
    if counted != len(subjects):
        return None, ('deriving the texts D6 checked gives '
                      + str(len(subjects)) + ' subject(s) '
                      'but the text_hold gate counted '
                      + repr(counted) + ' — interval '
                      'coverage cannot be matched to the '
                      'checked texts')
    return subjects, None


def _d6_checked_texts(preflight, base):
    """({(shot_id, element): required_s}, problem) — the
    reading-time view of _d6_subjects."""
    subjects, problem = _d6_subjects(preflight, base)
    if problem is not None:
        return None, problem
    return {key: d['required_s']
            for key, d in subjects.items()}, None


def _d6_scoped_subjects(subjects, excerpts):
    """The subjects the bound media can actually show,
    with their windows mapped into media time (CR PR #8
    6f5: coverage matches the media containing the text).

    No excerpts (the full film, or a media artifact
    carrying episode time): every checked text, identity
    timing — complete coverage. A D12 sample (three
    excerpt windows concatenated): only subjects whose
    fully-revealed window intersects an excerpt for at
    least their required reading time — the sample has
    no frame of any other text, so demanding its
    interval would make an honest producer fail; those
    subjects are judged complete against the full film
    at the full_render gate instead."""
    scoped = {}
    if not excerpts:
        for key, d in subjects.items():
            scoped[key] = dict(d, media_from_s=d['from_s'],
                               media_to_s=d['to_s'])
        return scoped
    offset = 0.0
    spans = []
    for ex_from, ex_to in excerpts:
        spans.append((ex_from, ex_to, offset))
        offset += ex_to - ex_from
    for key, d in subjects.items():
        best = None
        for ex_from, ex_to, off in spans:
            lo = max(d['from_s'], ex_from)
            hi = min(d['to_s'], ex_to)
            if hi - lo >= d['required_s'] - 1e-6 and (
                    best is None or hi - lo > best[1] - best[0]):
                best = (lo, hi, off, ex_from)
        if best is not None:
            lo, hi, off, ex_from = best
            scoped[key] = dict(
                d, media_from_s=off + (lo - ex_from),
                media_to_s=off + (hi - ex_from))
    return scoped


def _hold_tokens(text):
    """OCR-comparable tokens of a checked text (CR PR #8
    review 6432180098): lowercase words, single letters
    kept (a one-letter word is content), and numbers
    carrying their sign, currency and percent marks —
    '-9%' tokenises to ['-9%'], never ['9'], so a frame
    showing bare '9' cannot credit the checked '-9%'
    (likewise '$5' / '5%' / '+9' differ from '5' / '9').
    Producer and verifier share this tokeniser, so the
    expected and measured sides keep the same marks; a
    mark OCR fails to read leaves the token unmatched
    and the hold incomplete, never a pass."""
    text = (text or '').lower().replace('−', '-')
    tokens = re.findall(
        r'[-+]?[$£€¥]?\s*\d+(?:[.,]\d+)?'
        r'(?:st|nd|rd|th)?\s*%?'
        r'|[a-z][a-z0-9]*|[$£€¥%]',
        text)
    return [re.sub(r'\s+', '', t) for t in tokens]


# Measured runs are memoised by film hash + subject
# windows within a process: producer and verifier (and
# repeat verifies in one run) measure the same bytes
# once. The key carries the film's measured SHA-256, so
# a changed film can never reuse another film's runs.
_HOLD_MEASURE_CACHE = {}


def _ocr_frame_tokens(png, inside=None):
    """Token set one frame OCRs to (tesseract, psm 11,
    confidence floor 40), or None when OCR cannot run.
    With ``inside`` = (x0, y0, x1, y1) in the OCR'd
    image's pixels, only words whose tesseract word-box
    CENTRE falls inside that rect contribute (CR PR #8
    review 6432180098, architecture Major): words OCR
    reads in a crop's padding, or from another surface
    overlapping the crop, do not credit the element
    whose own bbox the rect is. A word with no readable
    box geometry cannot be bound to the rect and is
    dropped (fail closed), never counted."""
    try:
        r = subprocess.run(
            ['tesseract', '--psm', '11', str(png),
             'stdout', 'tsv'],
            capture_output=True, text=True, timeout=300,
            env=dict(os.environ, OMP_THREAD_LIMIT='1'))
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    tokens = set()
    lines = r.stdout.splitlines()
    if not lines:
        return tokens
    header = lines[0].split('\t')
    try:
        ci = header.index('conf')
        ti = header.index('text')
        box_i = [header.index(k) for k in
                 ('left', 'top', 'width', 'height')] \
            if inside is not None else []
    except ValueError:
        return None
    for line in lines[1:]:
        parts = line.split('\t')
        if len(parts) <= max([ci, ti] + box_i):
            continue
        try:
            conf = float(parts[ci])
        except ValueError:
            continue
        if conf < 40:
            continue
        if inside is not None:
            try:
                left, top, width, height = (
                    float(parts[i]) for i in box_i)
            except ValueError:
                continue
            cx = left + width / 2
            cy = top + height / 2
            if not (inside[0] <= cx < inside[2]
                    and inside[1] <= cy < inside[3]):
                continue
        tokens.update(_hold_tokens(parts[ti]))
    return tokens


def _ocr_region_tokens(png, bbox, env, tmp, tag):
    """Token set OCR'd from ONE subject's rendered region
    of one extracted frame, or None when the region
    cannot be read. The crop is the element's manifest
    bbox (padded, scaled from env pixels to the
    extracted frame), upscaled for tesseract: a
    same-spelled title elsewhere in the frame is outside
    the crop and cannot certify this element (CR PR #8
    review 6429625073). The padding only gives tesseract
    glyph context: a word counts only when its word-box
    centre lies inside the element's own UNPADDED bbox
    (review 6432180098), so text painted into the
    underlying imagery or another surface inside the
    padded crop does not credit an absent element. The
    claim this supports is text readable with word
    centres inside the element's region — OCR of a
    composited frame cannot prove which surface painted
    it, and no wording here claims it does."""
    try:
        from PIL import Image, ImageOps
        src = Image.open(png).convert('L')
    except Exception:
        return None
    sx = src.width / env['width']
    sy = src.height / env['height']
    pad_x, pad_y = 16 * sx, 12 * sy
    x0 = max(0, int(bbox['x'] * sx - pad_x))
    y0 = max(0, int(bbox['y'] * sy - pad_y))
    x1 = min(src.width,
             int((bbox['x'] + bbox['w']) * sx + pad_x))
    y1 = min(src.height,
             int((bbox['y'] + bbox['h']) * sy + pad_y))
    if x1 - x0 < 8 or y1 - y0 < 8:
        return None
    crop = src.crop((x0, y0, x1, y1))
    scale = max(1.0, 240 / max(1, crop.height))
    big = ImageOps.autocontrast(crop, cutoff=1).resize(
        (max(1, int(crop.width * scale)),
         max(1, int(crop.height * scale))),
        Image.LANCZOS)
    out = Path(tmp) / ('crop-%s.png' % tag)
    try:
        big.save(out)
    except OSError:
        return None
    # The element's own unpadded bbox, in the upscaled
    # crop's pixels: word-box centres must land here.
    inside = ((bbox['x'] * sx - x0) * scale,
              (bbox['y'] * sy - y0) * scale,
              ((bbox['x'] + bbox['w']) * sx - x0) * scale,
              ((bbox['y'] + bbox['h']) * sy - y0) * scale)
    return _ocr_frame_tokens(out, inside=inside)


def _measure_rendered_hold(media_path, media_sha, scoped,
                           declared=None):
    """({key: (from_s, to_s, step_s)}, problem): measure
    each scoped text's continuous visibility from the
    bound film's own frames (CR PR #8 6f5).

    Frames are extracted from the media bytes at a probe
    grid inside each subject's mapped window and each
    subject is OCR'd in its OWN rendered region (its
    manifest bbox); a probe hits only when every token
    of the checked text reads with its word-box centre
    inside that unpadded bbox (review 6432180098) — the
    claim is text readable in the element's region, not
    proof of which surface painted it. The
    measured interval is the longest run of consecutive
    hits, ending at the last successful frame's own end
    (last hit + one frame duration) — never extended by
    the probe step past a frame that was not verified
    (CR PR #8 review 6429625073: a credit disappearing
    at 1.1 s with hits at 0/0.5/1.0 was recorded as a
    1.5 s hold and cleared a 1.2 s requirement). When a
    run falls short of the required reading time but
    the neighbouring failed probes leave room for it,
    the run boundaries are refined frame by frame, so
    an honest hold is judged at frame accuracy rather
    than probe-grid accuracy. A subject with no
    rendered region in the manifest, or whose text
    never reads, has no/short run here; the caller
    judges it against the required reading time.
    Extraction or OCR failure is a problem
    (INCOMPLETE), never a pass.

    Continuity (CR PR #8 review 6430044715, architecture
    Major): joining successive coarse-grid hits credited
    a hold interrupted between probes — a brief occlusion
    inside the run left the verdict unchanged, and
    frame-by-frame refinement was skipped once the run
    was long enough. So an interval used to PASS is
    verified frame by frame: the producer scans every
    coarse candidate that could contain the hold
    (longest first, each over its miss-bounded extent;
    review 6430401364 — the longest candidate alone can
    split under frame checks while a later one holds),
    the verifier scans the declared interval
    (intersected with the subject window), each from its
    start until a continuous required-length stretch is
    proven or the candidates/interval are exhausted. The returned
    run for such a subject is that verified stretch
    (step = one frame), never the coarse run. A clean
    hold costs one required-length of frame probes; an
    interrupted one costs the rest of its interval and
    reports its longest true stretch."""
    import tempfile
    cache_key = (media_sha, tuple(sorted(
        (key, round(d['media_from_s'], 3),
         round(d['media_to_s'], 3), d['text'],
         d.get('required_s'),
         tuple(sorted((d.get('bbox') or {}).items())),
         tuple(sorted((d.get('env') or {}).items())))
        for key, d in scoped.items())),
        tuple(sorted(
            (key, round(v[0], 3), round(v[1], 3))
            for key, v in (declared or {}).items())))
    if cache_key in _HOLD_MEASURE_CACHE:
        return _HOLD_MEASURE_CACHE[cache_key]
    # The continuity grid steps at the manifest fps, so
    # it only samples every film frame when the bound
    # film actually runs at that rate (CR PR #8 review
    # 6431004957): a 60 fps film under a 30 fps manifest
    # hid a one-frame occlusion between grid probes and
    # the stretch credited it as held. Probe the bound
    # media and fail closed on a mismatch — producer
    # and verifier share this path, so neither can
    # certify a hold sampled at the wrong rate.
    probe = _d12_probe(media_path)
    if probe is None:
        return (None, 'the bound media cannot be probed, '
                'so its frame rate cannot be checked '
                'against the manifest fps and the '
                'rendered hold cannot be measured')
    measured_fps = probe[2]
    grids = {}
    for key, d in scoped.items():
        a, b = d['media_from_s'], d['media_to_s']
        if not _hold_tokens(d['text']):
            return (None, 'checked text ' + repr(key)
                    + ' carries no OCR-readable tokens, '
                    'so its rendered hold cannot be '
                    'measured from frames')
        if not d.get('bbox') or not d.get('env'):
            return (None, 'checked text ' + repr(key)
                    + ' carries no rendered region '
                    '(manifest bbox/env), so its hold '
                    'cannot be measured in its own '
                    'region — whole-frame words are not '
                    'element evidence')
        fps = float(d['env'].get('fps') or 30)
        if not measured_fps or fps <= 0 \
                or abs(measured_fps - fps) > 0.01:
            return (None, 'bound media fps '
                    + repr(measured_fps)
                    + ' differs from manifest env.fps '
                    + repr(fps) + ' for checked text '
                    + repr(key) + ', so a continuity '
                    'grid at the manifest rate would '
                    'leave film frames unsampled — '
                    'refusing to measure the hold at '
                    'either rate')
        frame_dur = 1.0 / fps
        span = b - a
        step = 0.5 if span <= 6 else min(1.0, span / 12)
        times = []
        t = a
        while t < b - 0.01:
            times.append(t)
            t += step
        # Unrounded: rounding the tail 239/30 = 7.9667
        # to 7.967 seeks past the last frame.
        tail = max(a, b - frame_dur)
        if not times or tail - times[-1] > 0.01:
            times.append(tail)
        grids[key] = (times, step, frame_dur)
    # Which subjects are probed at each time: region OCR
    # is per subject, frame extraction shared per time.
    subjects_at = {}
    for key, (times, _step, _fd) in grids.items():
        for t in times:
            subjects_at.setdefault(t, []).append(key)
    hits = {key: {} for key in scoped}
    from concurrent.futures import ThreadPoolExecutor
    with tempfile.TemporaryDirectory() as tmp:
        def probe_one(item):
            t, keys = item
            png = Path(tmp) / ('f%.3f.png' % t)
            # Seek floored to the millisecond: rounding
            # 239/30 = 7.9667 up to 7.967 lands past the
            # last frame's timestamp and extracts
            # nothing.
            import math
            seek = '%.3f' % (math.floor(t * 1000) / 1000)

            def extract(accurate):
                cmd = ['ffmpeg', '-y', '-v', 'error']
                if not accurate:
                    cmd += ['-ss', seek]
                cmd += ['-i', str(media_path)]
                if accurate:
                    cmd += ['-ss', seek]
                cmd += ['-map', '0:v:0', '-vf',
                        "scale='min(960,iw)':-2",
                        '-frames:v', '1', str(png)]
                return subprocess.run(
                    cmd, capture_output=True, text=True,
                    timeout=120)
            try:
                r = extract(False)
                if r.returncode != 0 or not png.is_file():
                    # Fast seek can land past the last
                    # frame near the media end; retry
                    # with accurate seek before refusing.
                    r = extract(True)
            except (OSError, subprocess.SubprocessError):
                return t, None, 'extract'
            if r.returncode != 0 or not png.is_file():
                return t, None, 'extract'
            out = {}
            for n, key in enumerate(keys):
                d = scoped[key]
                tokens = _ocr_region_tokens(
                    png, d['bbox'], d['env'], tmp,
                    '%.3f-%d' % (t, n))
                if tokens is None:
                    return t, None, 'ocr'
                out[key] = set(_hold_tokens(d['text'])) \
                    <= tokens
            return t, out, None

        def probe_all(items):
            with ThreadPoolExecutor(
                    max_workers=min(2, len(items) or 1)) as pool:
                for t, out, failure in pool.map(
                        probe_one, items):
                    if failure == 'extract':
                        return ('frames could not be '
                                'extracted from the bound '
                                'media at %.3fs, so the '
                                'rendered hold cannot be '
                                'measured' % t)
                    if failure == 'ocr':
                        return ('OCR could not run on '
                                'the bound media frames, '
                                'so the rendered hold '
                                'cannot be measured')
                    for key, hit in out.items():
                        hits[key][t] = hit
            return None

        problem = probe_all(sorted(subjects_at.items()))
        if problem is not None:
            return None, problem

        def coarse_runs(key):
            """Every hit run in the measured probes:
            [(start, end, prev_miss, next_miss)] in
            time order. end is the last hit + one frame
            (capped at the window end) — the apparent
            run, never credited past a verified frame."""
            times = sorted(hits[key])
            frame_dur = grids[key][2]
            runs = []
            run_start = None
            prev = None
            prev_miss = None
            run_prev_miss = None
            for t in times:
                if hits[key][t]:
                    if run_start is None:
                        run_start = t
                        run_prev_miss = prev_miss
                    prev = t
                else:
                    if run_start is not None:
                        runs.append((run_start, min(
                            scoped[key]['media_to_s'],
                            prev + frame_dur),
                            run_prev_miss, t))
                        run_start = None
                    prev_miss = t
            if run_start is not None:
                runs.append((run_start, min(
                    scoped[key]['media_to_s'],
                    prev + frame_dur), run_prev_miss,
                    None))
            return runs

        def best_run(key):
            runs = coarse_runs(key)
            if not runs:
                return None
            return max(runs,
                       key=lambda r: r[1] - r[0])

        # Boundary refinement: a run short of the
        # requirement whose neighbouring misses (or the
        # window end) leave room for the requirement is
        # re-probed frame by frame at both ends, so the
        # verdict rests on verified frames, not on where
        # the coarse grid happened to land.
        refine_at = {}
        for key, d in scoped.items():
            best = best_run(key)
            if best is None:
                continue
            need = d.get('required_s') or 0
            if best[1] - best[0] >= need - 1e-6:
                continue
            frame_dur = grids[key][2]
            lo_bound = best[2] if best[2] is not None \
                else d['media_from_s']
            hi_bound = best[3] if best[3] is not None \
                else d['media_to_s']
            if hi_bound - lo_bound < need - 1e-6:
                continue
            t = best[0] - frame_dur
            while t > lo_bound + 1e-9 \
                    and t >= d['media_from_s'] - 1e-9:
                refine_at.setdefault(t, []).append(key)
                t -= frame_dur
            t = best[1] - frame_dur + frame_dur
            while t < hi_bound - 1e-9 \
                    and t < d['media_to_s'] - 1e-9:
                refine_at.setdefault(t, []).append(key)
                t += frame_dur
        # Drop refinement probes already measured.
        refine_items = []
        for t, keys in sorted(refine_at.items()):
            keys = [k for k in keys if t not in hits[k]]
            if keys:
                refine_items.append((t, keys))
        if refine_items:
            problem = probe_all(refine_items)
            if problem is not None:
                return None, problem

        # Continuity verification (architecture Major,
        # review 6430044715): every interval that could
        # pass the gate is re-probed frame by frame, so
        # an occlusion between coarse probes breaks the
        # stretch instead of being credited through.
        # The producer searches beyond the longest
        # coarse candidate (review 6430401364, Major):
        # frame checks can split that candidate into
        # stretches under the requirement while a
        # later, shorter coarse candidate contains the
        # valid continuous hold — searching only the
        # longest emitted a short interval and
        # verification rejected a sufficient rendered
        # hold, preventing the seal. So every coarse
        # run whose neighbouring misses (or window
        # ends) leave room for the requirement is a
        # candidate, longest apparent first, each
        # frame-scanned over its full miss-bounded
        # extent (a hold can extend past the run's
        # last coarse hit toward the next miss) until
        # one verifies. When the requirement could
        # hide entirely between coarse probes
        # (need <= probe step), the whole subject
        # window is the final candidate. The verifier
        # (declared) still judges only its declared
        # interval, never a candidate elsewhere.
        verified = {}
        candidates = {}
        for key, d in scoped.items():
            need = d.get('required_s') or 0
            if declared and key in declared:
                lo = max(declared[key][0],
                         d['media_from_s'])
                hi = min(declared[key][1],
                         d['media_to_s'])
                if hi <= lo:
                    # Declared interval disjoint from the
                    # subject's window: no verified stretch
                    # exists inside it — never fall back to
                    # the coarse run elsewhere in the film.
                    verified[key] = (lo, lo,
                                     grids[key][2])
                    continue
                candidates[key] = [(lo, hi, lo, hi)]
                continue
            cands = []
            for run in sorted(
                    coarse_runs(key),
                    key=lambda r: (-(r[1] - r[0]), r[0])):
                lo_bound = run[2] if run[2] is not None \
                    else d['media_from_s']
                hi_bound = run[3] if run[3] is not None \
                    else d['media_to_s']
                if hi_bound - lo_bound >= need - 1e-6:
                    cands.append((lo_bound, hi_bound,
                                  run[0], run[1]))
            if need <= grids[key][1] + 1e-9:
                whole = (d['media_from_s'],
                         d['media_to_s'],
                         d['media_from_s'],
                         d['media_to_s'])
                if whole not in cands:
                    cands.append(whole)
            if cands:
                candidates[key] = cands

        def frame_times(key, lo, hi):
            # Absolute film-frame starts covering
            # [lo, hi) (CR 6431424242 additional,
            # verified by execution): an off-grid anchor
            # (lo=0.0005 at 30 fps) probed at 0.0672 s,
            # whose millisecond-floored seek 0.067
            # extracts frame 3 — frame 2 was never
            # sampled yet its interval was credited.
            # Frame-aligned starts seek (floored) to
            # their own frame, so every credited
            # interval is a frame actually extracted.
            import math
            fd = grids[key][2]
            first = math.floor((lo + 1e-9) / fd) * fd
            times = []
            k = 0
            while first + k * fd < hi - 1e-9:
                times.append(round(first + k * fd, 6))
                k += 1
            return times

        def stretch_of(key, cand, times):
            """Longest continuous hit stretch over one
            candidate's frame-grid times. One grid per
            candidate (anchored at its miss bound), so
            the interval the producer emits re-scans on
            the verifier's grid from its own start.

            A verified frame credits its whole frame
            interval [t, t+fd), capped only at the
            subject window's end — never at the
            candidate's hi (CR PR #8 review
            6431004957, architecture): a declared
            interval serialized in rounded seconds
            (0.033-1.233 for the frame-exact
            1/30-37/30 window) clipped the last
            verified frame's end to the rounded-down
            hi, shrinking a qualifying 1.2 s hold
            below its requirement. The frame at t was
            measured; its interval is the evidence."""
            fd = grids[key][2]
            lo = cand[0]
            best = (lo, lo)
            run_start = None
            prev = None
            for t in times:
                if hits[key].get(t):
                    if run_start is None or prev is None \
                            or t - prev > fd * 1.5:
                        # First frame may start before the
                        # candidate bound; credit only
                        # from the bound.
                        run_start = max(t, lo)
                    found = (run_start, min(
                        scoped[key]['media_to_s'],
                        t + fd))
                    if found[1] - found[0] \
                            > best[1] - best[0]:
                        best = found
                    prev = t
                else:
                    run_start = None
                    prev = None
            return best

        # Per candidate, two phases batched across
        # subjects (shared frame extraction): first the
        # required-length stretch from the run's start
        # — a clean hold costs one required-length of
        # probes, as before — then, only if that fails
        # continuity, the candidate's remaining extent.
        # A subject stops at its first candidate that
        # verifies; if none does, its longest
        # frame-verified stretch is the measured run.
        best_stretch = {}
        max_cands = max(
            (len(c) for c in candidates.values()),
            default=0)
        for cand_idx in range(max_cands):
            scanned_times = {}
            for phase in (0, 1):
                batch = {}
                for key, cands in candidates.items():
                    if key in verified \
                            or cand_idx >= len(cands):
                        continue
                    cand = cands[cand_idx]
                    need = scoped[key].get(
                        'required_s') or 0
                    grid = frame_times(
                        key, cand[0], cand[1])
                    if phase == 0:
                        times = [
                            t for t in grid
                            if cand[2] - 1e-9 <= t
                            < min(cand[1],
                                  cand[2] + need)]
                    else:
                        times = [
                            t for t in grid
                            if t not in scanned_times.get(
                                key, ())]
                    scanned_times.setdefault(
                        key, []).extend(times)
                    for t in times:
                        if t not in hits[key]:
                            batch.setdefault(
                                t, []).append(key)
                if batch:
                    problem = probe_all(
                        sorted(batch.items()))
                    if problem is not None:
                        return None, problem
                for key, cands in candidates.items():
                    if key in verified \
                            or cand_idx >= len(cands):
                        continue
                    need = scoped[key].get(
                        'required_s') or 0
                    stretch = stretch_of(
                        key, cands[cand_idx],
                        sorted(set(scanned_times.get(
                            key, ()))))
                    prev_best = best_stretch.get(key)
                    if prev_best is None or \
                            stretch[1] - stretch[0] > \
                            prev_best[1] - prev_best[0]:
                        best_stretch[key] = stretch
                    if stretch[1] - stretch[0] \
                            >= need - 1e-6:
                        verified[key] = (
                            stretch[0], stretch[1],
                            grids[key][2])
        for key, stretch in best_stretch.items():
            if key not in verified:
                verified[key] = (stretch[0], stretch[1],
                                 grids[key][2])
    runs = {}
    for key in scoped:
        if key in verified:
            runs[key] = verified[key]
            continue
        best = best_run(key)
        if best is not None:
            runs[key] = (best[0], best[1], grids[key][1])
    result = (runs, None)
    _HOLD_MEASURE_CACHE[cache_key] = result
    return result

def _finite_time(value):
    """A declared interval endpoint as a finite float, or
    None — malformed shapes (bool, string, a huge int a
    float cannot represent) are INCOMPLETE, never an
    exception (CR PR #8 6f5)."""
    import math as _math
    if not isinstance(value, (int, float)) \
            or isinstance(value, bool):
        return None
    try:
        out = float(value)
    except (OverflowError, ValueError):
        return None
    return out if _math.isfinite(out) else None


def _verify_rendered_hold(rh, entry, base, preflight,
                          scope):
    """Problem string or None: verify a rendered_hold
    section against the bound media's frames.

    ``scope`` is 'sample' (coverage = subjects in the
    D12 excerpts) or 'full' (complete coverage against
    the full film). The declared intervals are never
    trusted: identities must be exactly the scoped
    checked texts, endpoints well-formed, inside the
    media, and long enough for the derived reading
    time — and each declared interval is re-measured
    frame by frame from the film bytes bound by hash
    and must contain a continuous required-length
    stretch of its text. Declared-only evidence, an
    interval outside the media, or text the frames do
    not show all fail."""
    if not isinstance(rh, dict) \
            or rh.get('evidence') != 'rendered-frames' \
            or not isinstance(rh.get('film_sha256'), str) \
            or len(rh['film_sha256']) != 64 \
            or any(c not in '0123456789abcdef'
                   for c in rh['film_sha256'].lower()):
        return ('no rendered_hold section with '
                "evidence='rendered-frames' and a "
                'film_sha256 binding')
    intervals = rh.get('intervals')
    if not isinstance(intervals, list):
        return 'rendered_hold carries no interval list'
    media_path, measured_sha, excerpts, problem = \
        _bound_media(entry, base)
    if problem is not None:
        return problem
    if rh['film_sha256'].lower() != measured_sha:
        return ('rendered_hold film_sha256 '
                + rh['film_sha256'][:12]
                + '… does not match the bound '
                + ('scene-sample deliverable'
                   if scope == 'sample' else 'full film')
                + ' measured at ' + measured_sha[:12]
                + '… — intervals measured on another '
                'film prove nothing about the media '
                'being sealed')
    subjects, problem = _d6_subjects(preflight, base)
    if problem is not None:
        return problem
    scoped = _d6_scoped_subjects(
        subjects, excerpts if scope == 'sample' else None)
    seen = {}
    for iv in intervals:
        if not isinstance(iv, dict):
            return 'a rendered interval is not an object'
        shot_id = iv.get('shot_id')
        element = iv.get('element')
        if not isinstance(shot_id, str) \
                or not isinstance(element, str):
            return ('a rendered interval carries a '
                    'non-string shot_id/element identity: '
                    + repr((shot_id, element)))
        key = (shot_id, element)
        if key in seen:
            return ('rendered interval ' + repr(key)
                    + ' is duplicated')
        if key not in scoped:
            return ('rendered interval ' + repr(key)
                    + ' names no text D6 checked in the '
                    + ('measured excerpts'
                       if scope == 'sample' else 'full film')
                    + ' — unrelated coverage is not hold '
                    'evidence')
        from_s = _finite_time(iv.get('from_s'))
        to_s = _finite_time(iv.get('to_s'))
        # Millisecond-rounded legacy endpoints can
        # shrink a frame-exact interval by under
        # 0.001 s (review 6431004957); the declared
        # length is only a malformed-shape check here —
        # the frame-by-frame re-measurement below is
        # what decides the hold, so rounding alone
        # must not refuse it before measurement.
        if from_s is None or to_s is None or from_s < 0 \
                or to_s - from_s \
                < scoped[key]['required_s'] - 0.001 - 1e-6:
            return ('rendered interval ' + repr(key)
                    + ' is malformed or shorter than the '
                    + ('%.3f' % scoped[key]['required_s'])
                    + 's reading time derived for its '
                    'matched text')
        seen[key] = (from_s, to_s)
    if set(seen) != set(scoped):
        missing = sorted(set(scoped) - set(seen), key=repr)
        return ('rendered_hold carries no measured '
                'interval for checked text(s) '
                + repr(missing[:3]) + ' — missing '
                'coverage is not hold evidence')
    probe = _d12_probe(media_path)
    if probe is None:
        return ('the bound media cannot be probed, so '
                'the rendered intervals cannot be '
                'verified against its frames')
    duration = probe[3]
    for key, (from_s, to_s) in seen.items():
        if to_s > duration + 0.05:
            return ('rendered interval ' + repr(key)
                    + ' ends at %.3fs, past the bound '
                    'media duration %.3fs — the media '
                    'has no frames there'
                    % (to_s, duration))
    # The declared intervals themselves are scanned
    # frame by frame (continuity, review 6430044715):
    # the run returned per subject is the verified
    # continuous stretch inside its declared interval,
    # so an occlusion between coarse probes inside the
    # declared hold fails here even when every coarse
    # probe hit.
    runs, problem = _measure_rendered_hold(
        media_path, measured_sha, scoped, declared=seen)
    if problem is not None:
        return problem
    for key, (from_s, to_s) in seen.items():
        run = runs.get(key)
        need = scoped[key]['required_s']
        if run is None or run[1] - run[0] < need - 1e-6:
            return ('the bound media frames do not show '
                    'checked text ' + repr(key)
                    + ' continuously for its '
                    + ('%.3f' % need) + 's reading time — '
                    'declared endpoints are not hold '
                    'evidence')
        if from_s > run[0] + run[2] + 0.05 \
                or to_s < run[1] - 0.05:
            return ('rendered interval ' + repr(key)
                    + ' %.3f–%.3fs does not contain the '
                    'continuous visibility measured from '
                    'the bound media frames (%.3f–%.3fs)'
                    % (from_s, to_s, run[0], run[1]))
    return None


def _produce_rendered_hold(entry, base, preflight, scope):
    """The production producer (CR PR #8 6f5): measure
    rendered_hold from the bound media's frames, for
    record_stage to seal into the entry before the D6
    gate requires it. Returns the section, or None when
    measurement cannot run — the gate then reports
    INCOMPLETE (fail-closed), never a fabricated pass.
    The verifier re-measures from the film bytes, so
    this section is evidence to be checked, not trust."""
    try:
        media_path, measured_sha, excerpts, problem = \
            _bound_media(entry, base)
        if problem is not None:
            return None
        subjects, problem = _d6_subjects(preflight, base)
        if problem is not None:
            return None
        scoped = _d6_scoped_subjects(
            subjects,
            excerpts if scope == 'sample' else None)
        runs, problem = _measure_rendered_hold(
            media_path, measured_sha, scoped)
        if problem is not None:
            return None
        intervals = []
        for key in sorted(scoped, key=repr):
            run = runs.get(key)
            if run is None:
                continue
            # Microsecond precision preserves the
            # measured frame boundaries across the
            # producer/verifier handoff (review
            # 6431004957): millisecond rounding turned
            # the frame-exact 0.033333-1.233333 hold
            # into 0.033-1.233 and the verifier could
            # not recover the rounded-down end.
            intervals.append({
                'shot_id': key[0], 'element': key[1],
                'from_s': round(run[0], 6),
                'to_s': round(run[1], 6),
                'required_s': scoped[key]['required_s']})
        return {'evidence': 'rendered-frames',
                'film_sha256': measured_sha,
                'scope': scope,
                'intervals': intervals}
    except Exception:
        return None


# The exact sealed E21 packet (CR PR #8 6f5): its
# preflight predates rendered_hold (text_hold PASS, 181
# subjects, no rendered section) and the packet is
# sealed and scheduled. The compatibility exemption is
# bound to the exact unchanged STAGE ENTRY digests
# (_entry_digest of each entry as stored in the sealed
# record) AND the preflight digest only — a changed
# entry, changed media/preflight binding inside it, a
# later episode, or an unknown episode faces the
# rendered-evidence requirement in full. It is NOT
# bound to the whole-record state_sha256 (CR PR #8
# review 6430044715): recording a later stage
# (final_package, absent from the sealed record)
# recalculates that digest although scene_sample,
# full_render, their preflight and the film are
# unchanged, and both exemptions stopped matching.
# Each entry digest also binds its prev_digest chain,
# so a changed earlier entry breaks it too.
_E21_SEALED_ENTRY_SHA256 = {
    'scene_sample':
        'f95b1ccf387fd2df162f239c8a324f92fa66b018868cad9ee4560c99a714156b',
    'full_render':
        'cbca028c349778abee4d29979387a373fe684b9bb12a2da8a8a8757f16b71247',
}
_E21_PREFLIGHT_SHA256 = (
    '4f4307ed893eec94305957cf98ff871d573892a780fe8bbe6ad007066270a3a9')


def _e21_exempt_entry(stage, entry, base):
    """True only for E21's exact sealed stage entry:
    entry digest and preflight binding both unchanged."""
    if not isinstance(entry, dict):
        return False
    try:
        digest = _entry_digest(entry)
    except (TypeError, ValueError):
        return False
    return digest == _E21_SEALED_ENTRY_SHA256.get(stage) \
        and _preflight_binding_sha(entry, base) \
        == _E21_PREFLIGHT_SHA256


def _preflight_binding_sha(entry, base):
    binding = entry.get('preflight') \
        if isinstance(entry, dict) else None
    if not isinstance(binding, dict) and base is not None:
        rel = entry.get('artifact') \
            if isinstance(entry, dict) else None
        if isinstance(rel, str) and rel.endswith('.json'):
            try:
                data = json.loads(_artifact_path(
                    base, rel).read_text(encoding='utf-8'))
            except (OSError, ValueError):
                data = None
            if isinstance(data, dict):
                for key in ('preflight_record', 'preflight'):
                    if isinstance(data.get(key), dict):
                        binding = data[key]
                        break
    if isinstance(binding, dict) \
            and isinstance(binding.get('sha256'), str):
        return binding['sha256']
    return None


def _d6_machine_errors(entry, base=None, narration_sha256=None,
                       record_path=None, episode=None,
                       already_sealed=False):
    """D6 as a machine rule (شورا decision, 2026-11-24; R5-#8).

    For governed scene_sample entries the text-hold verdict is
    read from the preflight window-gate results bound into the
    stage record's artifact chain: the entry binds the preflight
    record (``preflight`` {artifact, sha256} on the entry, or a
    ``preflight_record`` binding inside the scene-sample
    record's own JSON), and the preflight record carries
    ``window_gates.text_hold`` {status, min_margin_s,
    violations}. A missing binding, a missing window_gates
    section, or a non-PASS verdict is BLOCKED — fail closed.
    Grandfathered entries return [] here and carry D6 as an
    attestation instead.
    """
    preflight, errors = _bound_preflight(
        entry, base, 'D6',
        'the stage entry binds no preflight '
        'record, so no window-gate hold verdict exists to '
        'read — D6 is a machine rule from 2026-11-24 and '
        'cannot be attested (docs/STAGE_RULES.md, D6)')
    if errors:
        return errors
    gates = preflight.get('window_gates')
    if not isinstance(gates, dict) \
            or not isinstance(gates.get('text_hold'), dict):
        return ["stage 'scene_sample' D6 is BLOCKED: "
                'the bound preflight record carries '
                'no window_gates.text_hold section — the hold '
                'verdict cannot be read (docs/STAGE_RULES.md, D6)']
    hold = gates['text_hold']
    errors = []
    # v2.11 (Class M1, F-42): NOT_APPLICABLE is a verdict the
    # runner derives from the stage data (the gate's subject
    # is absent from the episode) — the seal accepts it
    # exactly like PASS. INCOMPLETE (subject present, nothing
    # measured) refuses, like any non-PASS.
    if str(hold.get('status')).upper() not in (
            'PASS', 'NOT_APPLICABLE'):
        errors.append(
            "stage 'scene_sample' D6: the preflight text_hold gate "
            'reports ' + str(hold.get('status')) +
            ', not PASS — every on-screen text must hold fully '
            'revealed for at least its reading time '
            '(docs/STAGE_RULES.md, D6)')
    violations = hold.get('violations')
    if isinstance(violations, list) and violations:
        errors.append(
            "stage 'scene_sample' D6: the preflight text_hold gate "
            'records ' + str(len(violations)) + ' violation(s): ' +
            '; '.join(str(v) for v in violations[:3]) +
            ' (docs/STAGE_RULES.md, D6)')
    margin = hold.get('min_margin_s')
    if margin is not None and (not isinstance(margin, (int, float))
                               or isinstance(margin, bool)
                               or margin < 0):
        errors.append(
            "stage 'scene_sample' D6: the preflight text_hold "
            'min_margin_s is ' + str(margin) +
            ' — the tightest hold margin cannot be negative '
            '(docs/STAGE_RULES.md, D6)')
    # Evidence scope at the D6 boundary (CR PR #8):
    # window_gates verdicts are preflight-data (authored
    # windows + manifest endpoints) — planning
    # validation, never proof the rendered text actually
    # held. A data-only PASS is therefore not hold
    # evidence: D6 requires measured rendered-frame
    # intervals (rendered_hold {evidence:
    # 'rendered-frames', film_sha256, intervals:
    # [{shot_id, element, from_s, to_s}]}), produced by
    # record_stage's frame measurement into the entry
    # (or carried by the bound preflight record) and
    # RE-MEASURED here from the bound sample's frames:
    # coverage is the checked texts inside the measured
    # D12 excerpts (complete coverage binds the full
    # film at full_render), identities exact, endpoints
    # well-formed and inside the media, each interval
    # inside the visibility the frames actually show
    # for at least the derived reading time. Missing or
    # malformed rendered evidence is INCOMPLETE, never
    # a pass. NOT_APPLICABLE (no text subject) needs
    # no intervals. The one exemption is the exact
    # sealed E21 packet above.
    if str(hold.get('status')).upper() == 'PASS':
        checked = hold.get('checked')
        rh = entry.get('rendered_hold') \
            if isinstance(entry, dict) else None
        if rh is None:
            rh = preflight.get('rendered_hold')
        problem = None
        if not isinstance(checked, int) \
                or isinstance(checked, bool) or checked <= 0:
            problem = ('text_hold PASS measured no texts '
                       '(checked=' + repr(checked) + ')')
        elif rh is None and episode == 'e21-petrodollar' \
                and already_sealed \
                and _e21_exempt_entry(
                    'scene_sample', entry, base):
            # Exact sealed E21 scene_sample entry —
            # survives recording a later stage, which
            # changes only the whole-record digest.
            problem = None
        else:
            problem = _verify_rendered_hold(
                rh, entry, base, preflight, 'sample')
        if problem is not None:
            errors.append(_check_runner().incomplete_marker(
                "stage 'scene_sample' D6: text_hold PASS is "
                'preflight-data only — ' + problem + '; '
                'measured rendered-frame hold intervals are '
                'required hold evidence (docs/STAGE_RULES.md, '
                'D6)'))
    elif str(hold.get('status')).upper() \
            == 'NOT_APPLICABLE':
        # NOT_APPLICABLE is derived, never declared —
        # same rule as full_render (CR PR #8 review
        # 6430044715): accept it only when the bound
        # inputs derive no text subject and no gate
        # violation. Unbound ordinary text counts zero
        # subjects but records text_hold_unbound, so it
        # must not seal as subject-free.
        subjects, problem = _d6_subjects(preflight, base)
        if problem is not None or subjects:
            errors.append(_check_runner().incomplete_marker(
                "stage 'scene_sample' D6: text_hold claims "
                'NOT_APPLICABLE but '
                + (problem if problem is not None else
                   'the bound inputs derive '
                   + str(len(subjects))
                   + ' checked text(s)')
                + ' — applicability derives from text '
                  'presence in the bound inputs, never '
                  'from the declared verdict '
                  '(docs/STAGE_RULES.md, D6)'))
    # v2.9 (item 11; harvest-7 audit-3 #3, audit-4 F2): EVERY
    # required window gate's PASS is enforced here, not
    # text_hold's alone — first_reveal / plate_lead /
    # count_window / band_draw verdicts used to be enforced
    # by nothing (presence + re-derivation agreement only).
    for gate in D6_GATE_MANIFEST['required_window_gates']:
        if gate == 'text_hold':
            continue
        section = gates.get(gate)
        if not isinstance(section, dict):
            continue  # a missing section is BLOCKED by the
            # trust check below, not silently passed here
        if str(section.get('status')).upper() not in (
                'PASS', 'NOT_APPLICABLE'):
            errors.append(
                "stage 'scene_sample' D6: the preflight "
                + gate + ' gate reports '
                + str(section.get('status')) + ', not PASS '
                '(docs/STAGE_RULES.md, D6)')
        gv = section.get('violations')
        if isinstance(gv, list) and gv:
            errors.append(
                "stage 'scene_sample' D6: the preflight "
                + gate + ' gate records ' + str(len(gv))
                + ' violation(s) (docs/STAGE_RULES.md, D6)')
    # v2.7 trust model (C-RT04 + Group H): the record must be
    # tied to real inputs by hash, carry an intact self-hash and
    # the full required-gate manifest; current (receipt-bearing)
    # records are additionally verified against the executed
    # code/config and RE-DERIVED. A hand-written record with the
    # right shape satisfies none of this.
    blocked, fails, _notes = _d6_trust_errors(
        entry, base, preflight, narration_sha256=narration_sha256,
        record_path=record_path, episode=episode,
        already_sealed=already_sealed)
    errors.extend(blocked)
    errors.extend(fails)
    return errors


# --- v2.7 Group H: the trust model (شورا decision, 2026-11-25) ---
# H1/H2: the frozen required-gate manifest lives HERE, in code —
# the seal learns what is required from this manifest, never
# from the records it validates. Cheap deterministic gates are
# RE-DERIVED at seal time and their stored results are not
# evidence; receipts cover only the layers that cannot be
# recomputed in-process, and a receipt binds the executed tool
# files + the resolved gate config + the git state it ran from.
D6_GATE_MANIFEST = {
    'required_window_gates': ('text_hold', 'plate_lead',
                              'first_reveal', 'count_window',
                              'band_draw'),
    'rederive': ('window_gates',),
    'receipt_layers': ('validator', 'layout', 'geometry',
                       'word_sync', 'assembly', 'stills_pack',
                       'band_fit'),
    'receipt_tools': ('still_preflight.py', 'window_gates.py',
                      'validate_shotlist.py', 'word_sync_audit.py',
                      'build_stills_pack.py', 'measure_text_block.py',
                      'build_manifest.mjs', 'layout.mjs',
                      'asset_mix.py', 'narration_assembly.py'),
}


# --- Lean release contract (شورا decision, 2026-12-06) ---
# Six checks block a release: claim binding, the licence
# record, design-time framing, word-sync, render integrity
# and the final-film viewing. Everything else is advisory —
# executed and reported, never blocking. The face/framing
# layers the calibration proved miscalibrated against
# shipped, owner-approved episodes (round 9: the calibrated
# zoom layer still reports 20 violations on E14's approved
# shotlist) are that advisory class: the preflight writer
# records their REAL verdicts and their findings under an
# `advisory` section naming this contract, and the seal
# reads a non-PASS verdict on such a layer as an advisory
# finding — reported, never a refusal — only when the
# marking validates in lean_contract.py (the one
# definition the seal and the render path share).
# Every other layer's verdict
# keeps its full force. A marking that names another
# contract, carries no findings, or (for the validator)
# lists a finding the focal/face audit did not stamp
# excuses nothing: the validator is advisory ONLY through
# its focal/face audit, so a validator failure on claim
# binding, licences or contracts stays blocking.
# The advisory predicate itself lives in the frozen
# tools (lean_contract.py) — the ONE definition both
# the seal and the render path (render_chunks' B17-1
# preflight-record check) apply. Loaded lazily through
# the same frozen-tools path pattern as the check runner
# below, and cached: the seal never re-defines the
# predicate, so the two consumers cannot drift apart
# again (from c7bb683 the seal excused advisory layers
# while the render path kept refusing them, which
# blocked the E15 Gate 5 smoke). The wrappers keep the
# seal's call sites — and the tests' — unchanged.
_LEAN_CONTRACT = None
_ENDCARD = None


def _endcard_mod():
    global _ENDCARD
    if _ENDCARD is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            'endcard_catalogue', _frozen_tools_dir() / 'endcard_catalogue.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _ENDCARD = mod
    return _ENDCARD


def _lean_contract():
    global _LEAN_CONTRACT
    if _LEAN_CONTRACT is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            'lean_contract',
            _frozen_tools_dir() / 'lean_contract.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _LEAN_CONTRACT = mod
    return _LEAN_CONTRACT


def _advisory_marking(preflight, layer):
    """The validated lean-contract advisory marking for
    `layer` in a bound preflight record, or None — see
    lean_contract.advisory_marking for the definition."""
    return _lean_contract().advisory_marking(
        preflight, layer)


def _face_advisory_covers(preflight, marking):
    """Whether a face_overlap advisory marking's findings
    account for the record's OWN face_check content —
    see lean_contract.face_advisory_covers."""
    return _lean_contract().face_advisory_covers(
        preflight, marking)


def _face_advisory_stands(preflight):
    """Whether a face_overlap advisory marking excuses this
    record: marking validates, covers the record's own
    face_check, AND the record predates the E21 blocking
    era (lean_contract.face_occlusion_blocking). E21+
    occlusion blocks at the seal exactly as at preflight."""
    if _lean_contract().face_occlusion_blocking(preflight):
        return False
    marking = _advisory_marking(preflight, 'face_overlap')
    return marking is not None and _face_advisory_covers(
        preflight, marking)


def _zoom_advisory_covers(preflight, marking):
    """Whether a zoom_framing advisory marking's findings
    account for the record's OWN zoom section — see
    lean_contract.zoom_advisory_covers."""
    return _lean_contract().zoom_advisory_covers(
        preflight, marking)


def _frozen_tools_dir():
    return (Path(__file__).resolve().parents[3]
            / 'FROZEN_FORMAT_V1' / 'tools')


# The contract identity the seal's notes name — read
# from the shared module, so the string has one
# definition too. Assigned here, after _frozen_tools_dir
# exists: lean_contract.py is a pure stdlib module with
# no side effects, and every use below is inside a
# function body resolved at call time.
LEAN_RELEASE_CONTRACT = _lean_contract().LEAN_RELEASE_CONTRACT
ADVISORY_LAYERS = _lean_contract().ADVISORY_LAYERS
FOCAL_AUDIT_STAMPS = _lean_contract().FOCAL_AUDIT_STAMPS


_CHECK_RUNNER = None


def _check_runner():
    """The shared check runner (v2.11, Class M1): the status
    model every checker in the format speaks — a check that
    cannot run or measured nothing is INCOMPLETE, never a
    silent pass. Loaded lazily through the same frozen-tools
    path pattern as the other cross-tree imports, and cached:
    every consumer in the repo resolves the ONE runner file.
    Its INCOMPLETE marker helpers ride this core's plain
    error-string lists: the seal refuses a list carrying a
    marker exactly as it refuses a list carrying errors."""
    global _CHECK_RUNNER
    if _CHECK_RUNNER is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            'check_runner', _frozen_tools_dir() / 'check_runner.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _CHECK_RUNNER = mod
    return _CHECK_RUNNER


def _frozen_src_dir():
    return (Path(__file__).resolve().parents[3]
            / 'FROZEN_FORMAT_V1' / 'src')


def _resolve_receipt_tool(tools_dir, src_dir, name):
    """THE canonical receipt-tool resolution (migration
    step 4, hardening H2): a receipt-bound tool name
    resolves tools-dir-first, falling back to the src dir —
    the rule the D6 trust loop has always applied. Every
    consumer that hashes or compares a receipt-bound tool
    (the trust loop, the staleness surface check, any
    future binding check) resolves through THIS function,
    so two checks can never disagree about which file a
    name means. A planted tools/<name> shadow is therefore
    the file EVERY check sees — it can never hide behind a
    src/ path another check preferred. Returns the resolved
    Path, or None when the name exists in neither dir."""
    p = tools_dir / name
    if p.is_file():
        return p
    p = src_dir / name
    if p.is_file():
        return p
    return None


_CATALOGUE_CHECK = None


def _catalogue_check():
    """The series-catalogue module (round 4, E-F): loaded
    lazily through the frozen-tools path pattern (as
    _seal_key) and cached — the recorder's production
    marking and the catalogue's own tools share the one
    implementation."""
    global _CATALOGUE_CHECK
    if _CATALOGUE_CHECK is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            'catalogue_check',
            _frozen_tools_dir() / 'catalogue_check.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _CATALOGUE_CHECK = mod
    return _CATALOGUE_CHECK




# Round 4, E-F + verification round 2 item 10 (era deletion
# family 4): recording a topic stage always marks the
# episode in production in the canonical series catalogue,
# and the full_render seal always requires the
# audio-denylist scan's PASS verdict in the bound preflight
# record (absence is INCOMPLETE).

def _episode_number_of_slug(slug):
    """Shared parser (episode_slug.py): the seal and the
    upload route must read one identity from a slug."""
    return _shared_episode_number_of_slug(slug)


def _record_episode_number(record):
    """The episode number the state record's own slug
    declares ('e15-bank-holiday' -> 15), or None."""
    return _episode_number_of_slug((record or {}).get('episode'))




_SEAL_KEY = None


def _seal_key():
    """The seal HMAC module (v2.11 Batch 17, B17-1e; شورا
    Q1, KEY THE SEAL): loaded lazily through the same
    frozen-tools path pattern as _check_runner, and
    cached. The key itself lives outside the tree (see
    seal_key.py); this loader only finds the code."""
    global _SEAL_KEY
    if _SEAL_KEY is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            'seal_key', _frozen_tools_dir() / 'seal_key.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _SEAL_KEY = mod
    return _SEAL_KEY


_ADJUDICATION = None


def _adjudication():
    """The shared adjudication module (v2.12 item 6
    remainder): the release shape rules the apply tool
    (adjudicate_run_record.py) and this seal both
    validate through, loaded lazily through the
    frozen-tools path pattern (as _seal_key) and cached,
    so the two sides cannot drift."""
    global _ADJUDICATION
    if _ADJUDICATION is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            'adjudication',
            _frozen_tools_dir() / 'adjudication.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _ADJUDICATION = mod
    return _ADJUDICATION


_DELIVERABLE_SPEC = None


def _deliverable_spec():
    """The shared spec loader module, loaded lazily
    through the frozen-tools path pattern (as
    _seal_key) and cached."""
    global _DELIVERABLE_SPEC
    if _DELIVERABLE_SPEC is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            'deliverable_spec',
            _frozen_tools_dir() / 'deliverable_spec.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _DELIVERABLE_SPEC = mod
    return _DELIVERABLE_SPEC


def _in_force_spec_sha256():
    """The SHA-256 of the deliverable spec IN FORCE: the
    shipped src/deliverable-spec.json of this frozen
    format (v2.11 Batch 17, B17-1c). The run record's
    final_gates entry must name exactly this hash — a
    spec edited after the gate ran, or a gate run
    against another spec, does not bind. Batch 17
    Segment C (INV-2): re-pointed to the ONE
    ResolvedSpec — deliverable_spec.resolve_spec reads
    and validates the shipped bytes once; the hash
    returned is that read's. An unreadable or invalid
    in-force spec yields None (no hash can bind)."""
    try:
        _doc, _raw, sha = _deliverable_spec().resolve_spec(
            _frozen_src_dir() / 'deliverable-spec.json')
    except (OSError, ValueError):
        return None
    return sha


# The run record's outcome vocabulary — the format
# contract render_chunks.OUTCOME_VOCABULARY defines; the
# seal validates structure against it without importing
# the recorder.
_RUN_OUTCOME_VOCABULARY = (
    'PASS', 'FAIL', 'ADJUDICATED', 'NOT_APPLICABLE',
    'BLOCKED', 'ERROR', 'INCOMPLETE', 'NOT_RUN',
    # v2.12 item 6 (remainder): the named-FAIL adjudication
    # outcome — spelled exactly as the synthesis names it.
    # A FAIL released by ruling keeps this outcome with
    # its original FAIL preserved on the entry; it is NOT
    # in _RUN_BLOCKING_OUTCOMES because the release itself
    # is validated field by field in
    # _released_outcome_errors — an unvalidated or broken
    # release refuses there, never by vocabulary.
    'released_by_ruling')
_RUN_BLOCKING_OUTCOMES = frozenset({
    'FAIL', 'BLOCKED', 'ERROR', 'INCOMPLETE', 'NOT_RUN'})


def _run_record_errors(run_doc):
    """Structural validation of a machine run record
    (v2.11 Batch 17, B17-1a/b): the record the seal reads
    the final_gates verdict from must be the recorder's
    shape — a gate_outcomes list of entries each naming
    a gate and check_id and carrying an outcome from the
    format vocabulary, and a phases list of named phase
    dicts when present. Anything else is not the
    recorder's output, whatever its signature says (the
    signature attests authorship, never shape)."""
    errors = []
    outcomes = run_doc.get('gate_outcomes')
    if not isinstance(outcomes, list):
        return ['the run record carries no gate_outcomes '
                'list — it is not the recorder\'s shape '
                '(v2.11 Batch 17, B17-1)']
    for i, e in enumerate(outcomes):
        if not isinstance(e, dict) \
                or not isinstance(e.get('gate'), str) \
                or not e.get('gate') \
                or not isinstance(e.get('check_id'), str) \
                or not e.get('check_id') \
                or e.get('outcome') \
                not in _RUN_OUTCOME_VOCABULARY:
            errors.append(
                'run record gate_outcomes[' + str(i) + '] '
                'is not a {gate, check_id, outcome} entry '
                'with an outcome from the format vocabulary '
                '— the record is not the recorder\'s shape '
                '(v2.11 Batch 17, B17-1)')
    phases = run_doc.get('phases')
    if phases is not None:
        if not isinstance(phases, list) or any(
                not isinstance(p, dict)
                or not isinstance(p.get('name'), str)
                for p in phases):
            errors.append(
                'the run record\'s phases are not a list of '
                'named phase records — the record is not '
                'the recorder\'s shape (v2.11 Batch 17, '
                'B17-1)')
    return errors


def _bound_preflight_verdict_errors(record):
    """FAIL verdicts a preflight record declares about
    itself (v2.11 Batch 17, B17-1; Hark seed r3v): a
    layer reporting FAIL, a window-gate section reporting
    pass=false, or a receipt exit_status other than
    'complete'. The seal-side mirror of render_chunks'
    preflight_verdict_problems, applied to the record
    the run record's final_gates entry binds. Lean
    release contract (2026-12-06): a FAIL on validator,
    face_overlap or zoom_framing standing under a
    validated advisory marking (lean_contract.
    excused_layers — the same predicate the render path
    applies) is an advisory finding, not a problem; the
    seal and the render cannot disagree about the same
    record. A BLOCKING-layer FAIL, an unmarked FAIL, or
    a marking whose findings do not cover the record
    still refuses the seal, as do window gates and the
    receipt."""
    problems = []
    excused = _lean_contract().excused_layers(record)
    layers = record.get('layers')
    if isinstance(layers, dict):
        for name, verdict in layers.items():
            if verdict == 'FAIL' and name not in excused:
                problems.append('layer ' + str(name)
                                + ' reports FAIL')
    gates = record.get('window_gates')
    if isinstance(gates, dict):
        for name, section in gates.items():
            if isinstance(section, dict) \
                    and section.get('pass') is False:
                problems.append('window gate ' + str(name)
                                + ' reports pass=false')
    receipt = record.get('receipt')
    if isinstance(receipt, dict):
        status = receipt.get('exit_status')
        if status is not None and status != 'complete':
            problems.append('receipt exit_status is '
                            + repr(status)
                            + ", not 'complete'")
    return problems


def _preflight_self_hash_ok(record):
    """The still_preflight record_sha256 scheme: canonical JSON
    over the record minus its digest field (the _seal encoding)."""
    stored = record.get('record_sha256')
    if not isinstance(stored, str):
        return False
    body = {k: v for k, v in record.items() if k != 'record_sha256'}
    canon = (json.dumps(body, sort_keys=True, ensure_ascii=False,
                        indent=2, allow_nan=False) + '\n').encode()
    return _digest(canon) == stored


def _is_face_era(record):
    """Face-era membership, derived from the record's CONTENT
    (v2.11, Class A1). A record is face-era when its content
    carries the face layer's traces: the receipt binds
    face_overlap.py, or the record binds a 540p manifest, or
    its layers carry a face_overlap verdict, or it carries a
    face_check section. Until this batch the era keyed on the
    record's `version` SELF-STAMP — restamping the record
    (a '2.9' string, or a JSON number 2.10 read back as 2.1)
    moved it across the boundary without touching a single
    verdict the era guards. The stamp is deleted as an input
    (still_preflight no longer writes it); the content is
    what the writer actually did, and it is what the seal
    now reads."""
    if not isinstance(record, dict):
        return False
    receipt = record.get('receipt')
    tools = receipt.get('tools') if isinstance(receipt, dict) \
        else None
    if isinstance(tools, dict) and 'face_overlap.py' in tools:
        return True
    if isinstance(record.get('manifest_540p_sha256'), str):
        return True
    layers = record.get('layers')
    if isinstance(layers, dict) and 'face_overlap' in layers:
        return True
    if isinstance(record.get('face_check'), dict):
        return True
    return False


def _is_receipt_era(record):
    """Era discrimination (v2.7 fix round 1, harvest-7 N1
    residual; v2.11, Class A1: derived from content, not the
    deleted self-stamp). The binding-level path exists for
    genuinely pre-receipt records — everything sealed up to
    E9 carries no receipt and none of the receipt-era content
    below. A record is receipt-era when it carries a receipt,
    or the narration_sha256 field the receipt-era writers
    emit (E9's v2.2 records do not carry the key at all), or
    the full receipt-era layer set (validator..band_fit —
    E9's six-layer set does not cover it), or it is face-era.
    A record carrying receipt-era content WITHOUT its
    receipt had the receipt stripped (or the writer was
    bypassed) and must not be downgraded to stored-verdict
    acceptance by re-sealing its self-hash. A record with no
    receipt-era content stays on the legacy path — such
    records still face every binding-level check."""
    if not isinstance(record, dict):
        return False
    if isinstance(record.get('receipt'), dict):
        return True
    if 'narration_sha256' in record:
        return True
    layers = record.get('layers')
    if isinstance(layers, dict) and set(
            D6_GATE_MANIFEST['receipt_layers']) <= set(layers):
        return True
    return _is_face_era(record)


def _version_tuple(value):
    """A writer version stamp as a (major, minor) tuple,
    or None. Parsed by components — '2.10' as a float is
    2.1, which is exactly the restamp trap Batch 2 closed;
    the tuple keeps 2.10 above 2.9."""
    if isinstance(value, (int, float)) \
            and not isinstance(value, bool):
        value = repr(value)
    if not isinstance(value, str):
        return None
    parts = value.strip().split('.')
    try:
        nums = [int(x) for x in parts[:2]]
    except ValueError:
        return None
    if len(nums) == 1:
        nums.append(0)
    return tuple(nums)


# The v2.2 writer's characteristic shape (measured on
# E9's genuine bound record, preflight-record-fix1.json):
# the full key inventory its writer always emits and its
# exact six-layer set. A pre-receipt claim must carry the
# era's whole shape, not just its stamp.
_V22_CHARACTERISTIC_KEYS = frozenset({
    'adjudications_sha256', 'asr_words_sha256', 'asset_mix',
    'created', 'cues_sha256', 'fps', 'layers',
    'manifest_sha256', 'pack_dir', 'pack_sha256',
    'pool_sha256', 'probes', 'record_sha256',
    'shotlist_sha256', 'stills', 'stills_dir', 'tool',
    'version', 'window_gates'})
_V22_LAYERS = frozenset({
    'geometry', 'layout', 'stills_pack', 'validator',
    'window_gates', 'word_sync'})


def _pre_receipt_evidenced(record):
    """Positive evidence a record was written BEFORE the
    receipt era. Absence of evidence is not evidence —
    the current writer stamps no version and always
    emits receipt-era content, so an era-less record on
    a governed entry proves nothing.

    Batch 16 (Class S, verify-a A2 + Hark re-attack):
    a bare version stamp below 2.7 is a CLAIM the record
    makes about itself, and a 7-key record carrying
    stamp "2.2" (or Hark's "2.6") with its content
    stripped sailed through both era floors on it. A
    stamp is evidence only when the record carries the
    pre-receipt writer's full characteristic shape:
    its complete key inventory, its exact layer set,
    its tool name, and NO receipt-era content (the era
    tests are contradictory otherwise). This is also
    Hark's cross-check in its workable form: on a
    governed entry, a pre-2.7 writer claim must be
    proven by the era's complete shape — E9's genuine
    v2.2 record carries it and stays evidenced; a
    self-written stamp alone never is. (A record
    forged to the FULL shape, self-hash recomputed, is
    the named unkeyed-hash residual, §8 of the batch
    ledger.)"""
    if not isinstance(record, dict):
        return False
    vt = _version_tuple(record.get('version'))
    if vt is None or vt >= (2, 7):
        return False
    if _is_receipt_era(record):
        return False
    if record.get('tool') != 'still_preflight.py':
        return False
    if not _V22_CHARACTERISTIC_KEYS <= set(record):
        return False
    # Batch 17 (B17-11; Hark S-F10): presence is not
    # evidence — the Batch 16 test read the key SET, so
    # a full-shape record whose unread keys (the hashes
    # and fields no seal leg consumes) carried nulls was
    # "evidenced" and sealed. Every characteristic key
    # must carry a value of the era writer's kind,
    # measured on E9's genuine record: hashes are
    # 64-hex strings, created / pack_dir / stills_dir
    # are non-empty strings, fps is a positive number,
    # asset_mix / stills are dicts, probes is a list.
    for key in _V22_CHARACTERISTIC_KEYS:
        value = record.get(key)
        if key.endswith('_sha256'):
            if not isinstance(value, str) or not re.fullmatch(
                    r'[0-9a-f]{64}', value):
                return False
        elif key in ('created', 'pack_dir', 'stills_dir'):
            if not isinstance(value, str) or not value.strip():
                return False
        elif key == 'fps':
            if not isinstance(value, (int, float)) \
                    or isinstance(value, bool) or value <= 0:
                return False
        elif key in ('asset_mix', 'stills'):
            if not isinstance(value, dict):
                return False
        elif key == 'probes':
            if not isinstance(value, list):
                return False
    layers = record.get('layers')
    if not isinstance(layers, dict) \
            or set(layers) != _V22_LAYERS:
        return False
    return True


def _find_packet_file_by_hash(base, want_sha):
    """Locate a packet file by content hash (C-RT04): the seal
    does not trust the record's filenames, only its hashes.
    The search is recursive and extension-free (v2.7 fix
    round 1, harvest-7 N2): the flat *.json glob missed bound
    inputs filed in packet subdirectories — a layout trap,
    since the hash, never the name or place, is the trust.

    Batch 17 (B17-1; Hark S-medium): the walk never follows
    a candidate OUT of the packet — a symlink planted in
    the packet pointing at another episode's file (or any
    outside file) whose bytes hash to the wanted value is
    skipped, on the same containment rule _resolve_triage
    applies to triage references (v2.9, C-F6). A symlink
    resolving INSIDE the packet still counts: containment
    is judged on the resolved path, not on symlinkhood."""
    if base is None or not isinstance(want_sha, str):
        return None
    try:
        root = Path(base).resolve()
        candidates = sorted(p for p in Path(base).rglob('*')
                            if p.is_file())
    except OSError:
        return None
    for p in candidates:
        try:
            if not p.resolve().is_relative_to(root):
                continue
            if _digest(p.read_bytes()) == want_sha:
                return p
        except OSError:
            continue
    return None


def _load_overrides_checked(base):
    """(rows, malformed): an ABSENT overrides.json legitimately
    means no overrides. A PRESENT but unreadable or malformed
    one means the override check could not run (v2.11, Class
    M1, F-14) — the verdict path must hear about it instead of
    silently proceeding with an empty set."""
    if base is None:
        return [], False
    p = Path(base) / 'overrides.json'
    if not p.is_file():
        return [], False
    try:
        data = json.loads(p.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return [], True
    if isinstance(data, dict):
        data = data.get('overrides')
    if not isinstance(data, list):
        return [], True
    return data, False


def _load_overrides(base):
    """The packet's loud overrides (H6): overrides.json beside
    the state record, append-only rows created by the
    episode_state override command. A malformed file yields no
    overrides — a broken excuse is not an excuse."""
    rows, _malformed = _load_overrides_checked(base)
    return rows


def _narration_verdict(preflight, expected_sha):
    """The narration-binding verdict for a bound preflight
    record (v2.11, Class A1, control row A1b / item 11
    seal-side): 'exempt' (pre-receipt era, or the caller could
    not compute the locked narration's digest), 'ok',
    'unbound' (a receipt-era record whose narration_sha256 is
    absent or null — the field its own writer always emits),
    or 'mismatch' (the stamped hash is not the locked
    narration's digest — the samples were gated on a different
    narration than the one that was locked)."""
    if not _is_receipt_era(preflight):
        return 'exempt'
    if expected_sha is None:
        return 'exempt'
    stamped = preflight.get('narration_sha256')
    if not isinstance(stamped, str) or not stamped:
        return 'unbound'
    return 'ok' if stamped == expected_sha else 'mismatch'


def _locked_narration_sha(record, base):
    """The digest of the record's locked narration bytes, or
    None when it cannot be computed here (no text_lock entry,
    or its artifact is unavailable — the artifact's own
    integrity is other checks' business)."""
    if not isinstance(record, dict) or base is None:
        return None
    tl = record.get('stages', {}).get('text_lock')
    if not isinstance(tl, dict):
        return None
    rel = tl.get('artifact')
    if not isinstance(rel, str):
        return None
    try:
        return _digest(_artifact_path(base, rel).read_bytes())
    except (OSError, ValueError):
        return None


def _face_receipt_errors(entry, base, preflight, adjudicated):
    """Whether the depiction receipts on a face-era record
    STAND (v2.11, Class A1, item 3; adjudication-2 item A).

    A receipt stands on the exceptions-register pattern: it
    names its decider, it is scoped (shot + face box), it
    carries an expiry, and the decision record is bound by
    hash. The preflight record's face_adjudications_sha256
    must name a file in the packet; every adjudicated entry
    in the record must trace to a row of that file (shot +
    box, via face_overlap's own matcher); the row must name
    a decider (`by`) and an `expires` date unexpired on the
    entry's applicability date; and the record's own copy of
    the receipt must carry the same decider and expiry — a
    record may not quietly re-date or re-attribute a receipt.
    Any failure is a FAIL: an unsigned or unbound override
    does not stand."""
    P = "stage 'scene_sample' D6"
    want = preflight.get('face_adjudications_sha256')
    if not isinstance(want, str) or not want:
        return [P + ': the preflight face_check carries '
                'adjudicated depiction(s) but the record binds '
                'no face_adjudications_sha256 — an unbound '
                'override does not stand (v2.11, Class A1, '
                'item 3)']
    path = _find_packet_file_by_hash(base, want)
    if path is None:
        return [P + ': the adjudications file bound by '
                'face_adjudications_sha256 ('
                + want[:12] + '…) is not in the packet — an '
                'unbound override does not stand (v2.11, '
                'Class A1, item 3)']
    try:
        rows = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return [P + ': the bound adjudications file at '
                + str(path) + ' cannot be read — the receipts '
                'cannot be verified (v2.11, Class A1, item 3)']
    if isinstance(rows, dict):
        rows = rows.get('adjudications')
    if not isinstance(rows, list):
        return [P + ': the bound adjudications file at '
                + str(path) + ' is not a list of rows — the '
                'receipts cannot be verified (v2.11, Class '
                'A1, item 3)']
    sys.path.insert(0, str(_frozen_tools_dir()))
    import face_overlap as _fo
    app_date = _applicability_date(entry) \
        if isinstance(entry, dict) else _today()
    errors = []
    for adj in adjudicated:
        label = (P + ': adjudicated depiction on shot '
                 + str(adj.get('shot_id')
                       if isinstance(adj, dict) else '?'))
        if not isinstance(adj, dict) \
                or not isinstance(adj.get('face'), dict):
            errors.append(label + ' carries no face box — '
                          'an unscoped receipt does not stand '
                          '(v2.11, Class A1, item 3)')
            continue
        row = _fo.adjudication_for(rows, adj.get('shot_id'),
                                   adj['face'])
        if row is None:
            errors.append(label + ' traces to no depiction '
                          'row in the bound adjudications '
                          'file — an unbound override does '
                          'not stand (v2.11, Class A1, item 3)')
            continue
        if adj.get('surface') != row.get('surface') \
                or row.get('surface') not in (
                    'matte', 'diagram'):
            errors.append(label + ': depiction surface '
                          + repr(row.get('surface'))
                          + ' is not matte/diagram, or the '
                          'record copy disagrees — a '
                          'depiction row never excuses a '
                          'real photo (tenth audit)')
        by = row.get('by')
        if not isinstance(by, str) or not by.strip():
            errors.append(label + ': the adjudication row '
                          'names no decider (`by`) — an '
                          'unsigned override does not stand '
                          '(v2.11, Class A1, item 3)')
        elif adj.get('by') != by:
            errors.append(label + ": the record's copy of "
                          'the receipt names decider '
                          + repr(adj.get('by')) + ' but the '
                          'bound row names ' + repr(by)
                          + ' (v2.11, Class A1, item 3)')
        expires = _parse_date(row.get('expires'))
        if expires is None:
            errors.append(label + ': the adjudication row '
                          'carries no parseable `expires` — '
                          'a receipt without an expiry does '
                          'not stand (v2.11, Class A1, item 3)')
        elif app_date is not None and expires < app_date:
            errors.append(label + ': the adjudication row '
                          'expired ' + str(row.get('expires'))
                          + ', before this entry\'s '
                          'applicability date '
                          + app_date.isoformat() + ' — an '
                          'expired receipt does not stand '
                          '(v2.11, Class A1, item 3)')
        if adj.get('expires') != row.get('expires'):
            errors.append(label + ": the record's copy of "
                          'the receipt carries expiry '
                          + repr(adj.get('expires')) + ' but '
                          'the bound row carries '
                          + repr(row.get('expires'))
                          + ' (v2.11, Class A1, item 3)')
    return errors


def _bound_face_rows(base, preflight):
    """The adjudication rows bound by the preflight record's
    face_adjudications_sha256: (rows, None) or (None, error).
    The seal does not trust the record's filenames, only its
    hashes (the _face_receipt_errors pattern, shared by the
    Class B verifiers below)."""
    P = "stage 'scene_sample' D6"
    want = preflight.get('face_adjudications_sha256')
    if not isinstance(want, str) or not want:
        return None, (P + ': the record binds no '
                      'face_adjudications_sha256 — an unbound '
                      'override does not stand (v2.11, Class '
                      'A1, item 3)')
    path = _find_packet_file_by_hash(base, want)
    if path is None:
        return None, (P + ': the adjudications file bound '
                      'by face_adjudications_sha256 ('
                      + want[:12] + '…) is not in the packet '
                      '— an unbound override does not stand '
                      '(v2.11, Class A1, item 3)')
    try:
        rows = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None, (P + ': the bound adjudications file '
                      'at ' + str(path) + ' cannot be read')
    if isinstance(rows, dict):
        rows = rows.get('adjudications')
    if not isinstance(rows, list):
        return None, (P + ': the bound adjudications file '
                      'at ' + str(path) + ' is not a list of '
                      'rows')
    return rows, None


def _receipt_standing_errors(P, label, row, adj, app_date):
    """The exceptions-register standing checks shared by
    every face receipt kind (Class A1's pattern): the row
    names a decider and an unexpired expiry, and the
    record's copy carries the same decider and expiry — a
    record may not quietly re-date or re-attribute a
    receipt."""
    errors = []
    by = row.get('by')
    if not isinstance(by, str) or not by.strip():
        errors.append(label + ': the adjudication row '
                      'names no decider (`by`) — an unsigned '
                      'override does not stand (v2.11, Class '
                      'A1, item 3)')
    elif adj.get('by') != by:
        errors.append(label + ": the record's copy of the "
                      'receipt names decider '
                      + repr(adj.get('by')) + ' but the '
                      'bound row names ' + repr(by)
                      + ' (v2.11, Class A1, item 3)')
    expires = _parse_date(row.get('expires'))
    if expires is None:
        errors.append(label + ': the adjudication row '
                      'carries no parseable `expires` — a '
                      'receipt without an expiry does not '
                      'stand (v2.11, Class A1, item 3)')
    elif app_date is not None and expires < app_date:
        errors.append(label + ': the adjudication row '
                      'expired ' + str(row.get('expires'))
                      + ', before this entry\'s applicability '
                      'date ' + app_date.isoformat() + ' — an '
                      'expired receipt does not stand '
                      '(v2.11, Class A1, item 3)')
    if adj.get('expires') != row.get('expires'):
        errors.append(label + ": the record's copy of the "
                      'receipt carries expiry '
                      + repr(adj.get('expires')) + ' but the '
                      'bound row carries '
                      + repr(row.get('expires'))
                      + ' (v2.11, Class A1, item 3)')
    return errors


def _face_item9_errors(entry, base, preflight, entries,
                       box_key='face'):
    """Whether the item-9 (false-face) adjudications on a
    Class B record STAND (v2.11, Class B, item 9).

    A false-face row excuses a claimed face (a poster, a
    statue, a pattern — the E10_24 phantom shape) only with
    the gate's OWN re-detection proof at the gate-FIXED
    parameters plus a viewed-crop receipt: the row's
    redetection must name face_overlap's
    REDETECTION_PARAMS_ID (author-chosen parameters never
    stand), its outcome must be recorded and match the
    record's copy, the viewed crop must be a file in the
    packet named by hash, and the receipt must stand on the
    exceptions-register pattern (decider, expiry).

    The F-1b cross-check shape (box_key='event') is the
    same discipline on the second binding: the entry
    carries an `event` box (frame space) instead of a raw
    `face` box, and traces to a bound false_face row
    naming that event — the row whose gate-fixed
    re-detection ran over the event's raw preimage region
    on its registered carrier, with a viewed crop OF THE
    STILL as its receipt. One verification path serves
    both shapes (M2): params_id equality, recorded-outcome
    equality, crop-in-packet, receipt standing."""
    P = "stage 'scene_sample' D6"
    shape = 'item-9' if box_key == 'face' \
        else 'item-9 cross-check'
    cite = 'item 9' if box_key == 'face' \
        else 'item 9 / F-1b'
    rows, err = _bound_face_rows(base, preflight)
    if err is not None:
        return [err.replace('an unbound override',
                            'an unbound ' + shape
                            + ' adjudication')]
    sys.path.insert(0, str(_frozen_tools_dir()))
    import face_overlap as _fo
    app_date = _applicability_date(entry) \
        if isinstance(entry, dict) else _today()
    errors = []
    for adj in entries:
        label = (P + ': face ' + shape + ' adjudication on '
                 'shot '
                 + str(adj.get('shot_id')
                       if isinstance(adj, dict) else '?'))
        if not isinstance(adj, dict) \
                or not isinstance(adj.get(box_key), dict):
            errors.append(label + ' carries no ' + box_key
                          + ' box — an unscoped receipt does '
                          'not stand (v2.11, Class B, '
                          + cite + ')')
            continue
        row = None
        for cand in rows:
            if not isinstance(cand, dict) \
                    or cand.get('kind') != 'false_face' \
                    or cand.get('shot_id') != adj.get('shot_id'):
                continue
            box = cand.get(box_key)
            if not (isinstance(box, (list, tuple))
                    and len(box) == 4):
                continue
            want = {'x': float(box[0]), 'y': float(box[1]),
                    'w': float(box[2]), 'h': float(box[3])}
            if _fo._iou(adj[box_key], want) \
                    >= _fo.ADJUDICATION_IOU:
                row = cand
                break
        if row is None:
            errors.append(label + ' traces to no false_face '
                          + ('row' if box_key == 'face'
                             else 'row naming this event')
                          + ' in the bound adjudications '
                          'file — an unbound override does '
                          'not stand (v2.11, Class B, '
                          + cite + ')')
            continue
        proof = row.get('redetection')
        if not isinstance(proof, dict) \
                or proof.get('params_id') \
                != _fo.REDETECTION_PARAMS_ID:
            errors.append(label + ': the adjudication '
                          'row carries no re-detection proof '
                          'at the gate-fixed parameters ('
                          + _fo.REDETECTION_PARAMS_ID + ') — '
                          'author-chosen parameters never '
                          'stand (v2.11, Class B, ' + cite
                          + ')')
        elif not isinstance(proof.get('outcome'), str) \
                or not proof.get('outcome'):
            errors.append(label + ': the re-detection '
                          'proof records no outcome (v2.11, '
                          'Class B, ' + cite + ')')
        elif adj.get('redetection') != proof:
            errors.append(label + ": the record's copy of "
                          'the re-detection proof does not '
                          'match the bound row — a record may '
                          'not re-attribute a proof (v2.11, '
                          'Class B, ' + cite + ')')
        crop_sha = row.get('viewed_crop_sha256')
        if not isinstance(crop_sha, str) or not crop_sha:
            errors.append(label + ': the adjudication row '
                          'carries no viewed-crop receipt '
                          '(v2.11, Class B, ' + cite + ')')
        elif adj.get('viewed_crop_sha256') != crop_sha:
            errors.append(label + ": the record's copy of "
                          'the viewed-crop receipt does not '
                          'match the bound row (v2.11, Class '
                          'B, ' + cite + ')')
        elif _find_packet_file_by_hash(base, crop_sha) is None:
            errors.append(label + ': the viewed crop bound '
                          'by viewed_crop_sha256 ('
                          + crop_sha[:12] + '…) is not in the '
                          'packet — the receipt cannot be '
                          'verified (v2.11, Class B, ' + cite
                          + ')')
        errors.extend(_receipt_standing_errors(
            P, label, row, adj, app_date))
    return errors


def _face_manual_errors(entry, base, preflight, fc):
    """Manual face additions recorded on a Class B record
    must trace to manual_face rows in the bound
    adjudications file (shot + raw box): detector silence
    is data, but an addition is a receipt — an untraceable
    addition does not stand."""
    P = "stage 'scene_sample' D6"
    manual = []
    for shot in fc.get('shots') or []:
        if not isinstance(shot, dict):
            continue
        for face in shot.get('faces') or []:
            if isinstance(face, dict) \
                    and face.get('source') == 'manual':
                manual.append((shot.get('shot_id'),
                               face.get('raw') or {}))
    if not manual:
        return []
    rows, err = _bound_face_rows(base, preflight)
    if err is not None:
        return [P + ': the preflight face_check records '
                + str(len(manual)) + ' manual face '
                'addition(s) but ' + err.split(': ', 1)[-1]]
    errors = []
    for sid, raw in manual:
        found = False
        for row in rows:
            if not isinstance(row, dict) \
                    or row.get('kind') != 'manual_face' \
                    or row.get('shot_id') != sid:
                continue
            box = row.get('face')
            if not (isinstance(box, (list, tuple))
                    and len(box) == 4):
                continue
            if all(abs(float(box[i]) - float(raw.get(k, -1)))
                   <= 1.0
                   for i, k in enumerate(('x', 'y', 'w', 'h'))):
                found = True
                break
        if not found:
            errors.append(
                P + ': a manual face addition on shot '
                + str(sid) + ' traces to no manual_face row '
                'in the bound adjudications file — an '
                'unrecorded addition does not stand '
                '(v2.11, Class B)')
    return errors


def _face_content_errors(entry, base, preflight,
                         advisory_face=False):
    """The face verdict DERIVED from face_check content
    (v2.11, Class A1, item 3). Until this batch the seal read
    only the stored layers.face_overlap verdict for the face
    layer, so a record could carry a photographic-face
    violation in face_check.violations under a PASS layer
    and seal (the PASS-with-recorded-violation shape). The
    derivation: recorded violations FAIL, whatever the layer
    claims; adjudicated depictions stand only as receipts
    (_face_receipt_errors). On a Class B record (tool
    face_overlap/2.11) the derivation extends: a shot state
    recorded INCOMPLETE refuses (a cannot-run face state
    never seals as PASS), item-9 adjudications verify
    against the gate-fixed re-detection proof + viewed-crop
    receipt (_face_item9_errors), and manual face additions
    must trace to bound rows (_face_manual_errors).
    Item-9 entries carrying an `event` box are the F-1b
    cross-check shape and verify through the same path on
    that binding (box_key='event').

    Lean release contract (2026-12-06): with
    `advisory_face` set — the caller has validated the
    record's advisory marking for face_overlap and its
    findings against this very content
    (_face_advisory_covers) — the two FINDING legs (the
    recorded violations, the INCOMPLETE shot states) are
    advisory findings and produce no errors here. The
    adjudication-receipt legs below are proof machinery,
    not findings, and stay strict under any marking."""
    fc = preflight.get('face_check')
    if not isinstance(fc, dict):
        return []  # a missing section is the era block's BLOCKED
    P = "stage 'scene_sample' D6"
    errors = []
    violations = fc.get('violations')
    if isinstance(violations, list) and violations \
            and not advisory_face:
        errors.append(
            P + ': the preflight face_check records '
            + str(len(violations)) + ' unadjudicated face '
            'violation(s) — the face verdict is derived from '
            'the face_check content at seal time, and a '
            'recorded violation fails the seal whatever the '
            'stored layer verdict claims (v2.11, Class A1, '
            'item 3)')
    adjudicated = fc.get('adjudicated')
    if not isinstance(adjudicated, list):
        adjudicated = []
    if fc.get('tool') == 'face_overlap/2.11':
        for shot in fc.get('shots') or []:
            if isinstance(shot, dict) \
                    and shot.get('state') == 'INCOMPLETE' \
                    and not advisory_face:
                errors.append(
                    P + ': the preflight face_check records '
                    'shot ' + str(shot.get('shot_id'))
                    + ' INCOMPLETE ('
                    + ', '.join(
                        str(r.get('reason'))
                        for r in shot.get(
                            'incomplete_reasons') or [])
                    + ') — an incomplete face state refuses '
                    'the seal (v2.11, Class B; M1 status '
                    'model)')
        depiction = [a for a in adjudicated
                     if not isinstance(a, dict)
                     or a.get('kind') in (None, 'depiction')]
        if depiction:
            errors.extend(_face_receipt_errors(
                entry, base, preflight, depiction))
        item9 = [a for a in adjudicated
                 if isinstance(a, dict)
                 and a.get('kind') == 'false_face'
                 and not isinstance(a.get('event'), dict)]
        if item9:
            errors.extend(_face_item9_errors(
                entry, base, preflight, item9))
        cross = [a for a in adjudicated
                 if isinstance(a, dict)
                 and a.get('kind') == 'false_face'
                 and isinstance(a.get('event'), dict)]
        if cross:
            errors.extend(_face_item9_errors(
                entry, base, preflight, cross,
                box_key='event'))
        errors.extend(_face_manual_errors(
            entry, base, preflight, fc))
    elif adjudicated:
        errors.extend(_face_receipt_errors(
            entry, base, preflight, adjudicated))
    return errors


def _derived_face_status(preflight, base, entry=None):
    """The seal's derived face status for a preflight record:
    'PASS', 'ADJUDICATED' (violations excused by standing
    depiction receipts — a visible non-PASS status, never a
    plain PASS), 'FAIL', or None when the record is not
    face-era or carries no face_check to derive from. This
    is the status value the brief's depiction fixture
    asserts on; _seal_diff stores it on the entry."""
    if not _is_face_era(preflight):
        return None
    fc = preflight.get('face_check')
    if not isinstance(fc, dict):
        return None
    if _face_content_errors(entry, base, preflight):
        return 'FAIL'
    adjudicated = fc.get('adjudicated')
    if isinstance(adjudicated, list) and adjudicated:
        return 'ADJUDICATED'
    return 'PASS'


ROOTFIX_LAYER_TOOLS = (('zoom_framing', 'zoom_framing_check.py'),
                       ('endcard', 'endcard_check.py'))


def _d6_rootfix_errors(preflight, recorded_tools, tools_dir):
    """2026-12-04 root fix (H9 pattern): present-only
    enforcement of the zoom-framing and EndCard bindings.
    The writer stamps each layer verdict and its gate
    module's tool hash together, always; a record carrying
    exactly one of a pair was stripped of the other —
    deleting the layer verdict (or the tool key) to make a
    later gate edit invisible is refused here (the B17-2
    pair-agreement rule, applied to the new gates). Both
    absent is the pre-fix shape (every record sealed before
    this fix, E14's included) and stays tolerated; both
    present are value-checked: the layer verdict must read
    PASS and the recorded tool hash must equal the gate
    file on disk NOW. Returns (blocked, fails)."""
    blocked, fails = [], []
    P = "stage 'scene_sample' D6"
    layers = preflight.get('layers')
    layers = layers if isinstance(layers, dict) else {}
    for layer_name, tool_name in ROOTFIX_LAYER_TOOLS:
        has_layer = layer_name in layers
        has_tool = tool_name in recorded_tools
        if has_layer != has_tool:
            blocked.append(('rootfix_stale_tool', P + ' is BLOCKED: '
                            'the preflight record carries '
                            'only one of the root-fix binding '
                            'pair (' + layer_name + ' layer '
                            'verdict, the ' + tool_name
                            + ' tool hash) — the writer stamps '
                            'both together, so one was stripped '
                            'after the run; re-run the '
                            'preflight (2026-12-04 root fix)'))
            continue
        if not has_layer:
            continue
        if str(layers[layer_name]).upper() != 'PASS':
            # Lean release contract (2026-12-06): a
            # zoom_framing verdict standing under a
            # validated advisory marking whose findings
            # cover the record's own zoom section is an
            # advisory finding, not a seal failure. The
            # EndCard verdict is never excused this way.
            marking = _advisory_marking(preflight, layer_name) \
                if layer_name == 'zoom_framing' else None
            if marking is None or not _zoom_advisory_covers(
                    preflight, marking):
                fails.append(P + ': the preflight layer '
                             + layer_name + ' reports '
                             + str(layers[layer_name]) + ', not '
                             'PASS — layer verdicts are read at '
                             'seal time (2026-12-04 root fix)')
        tool_p = tools_dir / tool_name
        tool_now = (_digest(tool_p.read_bytes())
                    if tool_p.is_file() else None)
        if recorded_tools.get(tool_name) != tool_now:
            blocked.append(('rootfix_stale_tool', P + ' is BLOCKED: '
                            'gate code changed since the '
                            'preflight ran (' + tool_name
                            + ') — the receipt is stale; '
                            're-run the preflight '
                            '(2026-12-04 root fix)'))
    return blocked, fails


CATALOGUE_ENV = 'EPISODE_STATE_SERIES_CATALOGUE'


def _canonical_catalogue_path():
    """The series catalogue the seal trusts:
    docs/series-catalogue.json at the repository root
    (this file lives at TOOLCHAIN/SYSTEM/scripts/
    python/). Fixture catalogues are honoured only with
    the test sentinel set (same pattern as the register),
    so unit fixtures never inherit the real production
    marking (audit fix 2026-12-10)."""
    override = os.environ.get(CATALOGUE_ENV)
    if override and os.environ.get(TEST_SENTINEL_ENV):
        return Path(override)
    return Path(__file__).resolve().parents[4] / 'docs' / \
        'series-catalogue.json'


def _d6_rootfix_mandatory_errors(entry, preflight,
                                 recorded_tools, tools_dir,
                                 catalogue_path=None,
                                 ep_num=None):
    """Gate repair E6/E3 (2026-12-04): the MANDATORY form
    of the root-fix bindings, for every open scene_sample
    entry (era deletion family 4: no binding era).
    _d6_rootfix_errors above is present-only, so a record
    with BOTH layer verdicts and BOTH receipt-tool hashes
    stripped passed the seal untouched — neither gate was
    ever mandatory at seal time. Both halves are required
    present: the layer verdicts (present, and PASS — a
    recorded FAIL still fails), the receipt-tool hashes
    (present, and equal to the files on disk NOW), and
    the endcard section's catalogue_sha256, equal to the
    canonical catalogue's hash (E3: a stale or substituted
    catalogue read at preflight time cannot stand in for
    the record). Returns (blocked, fails)."""
    blocked, fails = [], []
    P = "stage 'scene_sample' D6"
    layers = preflight.get('layers')
    layers = layers if isinstance(layers, dict) else {}
    for layer_name, tool_name in ROOTFIX_LAYER_TOOLS:
        if layer_name not in layers:
            blocked.append(
                ('rootfix_binding', P + ' is BLOCKED: the '
                 'preflight record carries no ' + layer_name
                 + ' layer verdict — the zoom-framing / '
                 'EndCard bindings are '
                 'mandatory, not present-only (gate repair '
                 'E6); re-run the preflight with the '
                 'current toolchain'))
        elif str(layers[layer_name]).upper() != 'PASS':
            # Lean release contract (2026-12-06): as in
            # _d6_rootfix_errors — a zoom_framing verdict
            # under a validated, content-covering advisory
            # marking is an advisory finding. A MISSING
            # verdict stays BLOCKED above: absence is
            # never an advisory pass.
            marking = _advisory_marking(preflight, layer_name) \
                if layer_name == 'zoom_framing' else None
            if marking is None or not _zoom_advisory_covers(
                    preflight, marking):
                fails.append(P + ': the preflight layer '
                             + layer_name + ' reports '
                             + str(layers[layer_name]) + ', not '
                             'PASS — layer verdicts are read at '
                             'seal time (2026-12-04 root fix)')
        tool_p = tools_dir / tool_name
        tool_now = (_digest(tool_p.read_bytes())
                    if tool_p.is_file() else None)
        if tool_name not in recorded_tools:
            blocked.append(
                ('rootfix_binding', P + ' is BLOCKED: the '
                 'preflight receipt does not bind '
                 + tool_name + ' — the binding '
                 'is mandatory (gate repair E6); re-run '
                 'the preflight with the current '
                 'toolchain'))
        elif recorded_tools.get(tool_name) != tool_now:
            blocked.append(('rootfix_stale_tool', P + ' is BLOCKED: '
                            'gate code changed since the '
                            'preflight ran (' + tool_name
                            + ') — the receipt is stale; '
                            're-run the preflight '
                            '(gate repair E6)'))
    # Round 4 (fourth re-attack, V1): the layer verdict
    # must agree with the record's OWN sections. The
    # writer stamps layers.<name> FROM the section it
    # ships in the same record (still_preflight writes
    # layers.zoom_framing from the zoom layer's status,
    # layers.endcard from the endcard layer's), and each
    # section's status is itself derived from its cards
    # / shots. A record whose layers claim PASS over
    # sections that say otherwise — the forged-PASS
    # shape, self-hash recomputed — is refused here, on
    # the record's own content, exactly as the face
    # verdict is re-derived from the face_check content
    # (Class A1, item 3). What this does NOT do is
    # re-run the gates: a record fabricated consistently
    # throughout remains the attestation class the trust
    # model already records (the seal-key holder is the
    # owner's own agent; git history is the transparency
    # log) — see DECISIONS, round 4.
    for layer_name, section_key in (
            ('zoom_framing', 'zoom_framing'),
            ('endcard', 'endcard')):
        section = preflight.get(section_key)
        if not isinstance(section, dict):
            # Round 8 (re-attack 3, NV-8): no section at
            # all under a stamped layer verdict — the
            # same absence shape as the hash-only section
            # below, and the same refusal.
            if layer_name in layers:
                fails.append(P + ': the preflight layer '
                             + layer_name + ' reports '
                             + str(layers[layer_name])
                             + ' but the record carries '
                             'no ' + section_key
                             + ' section at all — a layer '
                             'verdict with nothing to '
                             'agree with is not a verdict '
                             '(round 8, NV-8: absence is '
                             'never a pass)')
            continue
        sec_status = section.get('status')
        items_key = 'cards' if section_key == 'endcard' \
            else 'shots'
        items = section.get(items_key)
        # Round 6 (re-attack A class 5): the round-4
        # agreement checks engaged only on the writer's
        # exact shapes — a string status AND a non-empty
        # items list whose states use the exact verdict
        # vocabulary. Six executed variants passed with
        # a layer PASS stamped over a failing section:
        # the status key deleted, the status a list, a
        # card whose state reads PASS while its
        # violations list keeps the failure, the items
        # renamed to another key, an empty cards list
        # beside untitled_endcards: 1, and a card state
        # of 'FAILED'. The checks now engage whenever
        # the section PRESENTS verdict content (a status
        # key, the items key, or — endcard —
        # untitled_endcards), and the derivation reads
        # what the writer records: a non-empty
        # violations list is a failure whatever the
        # state claims, and a state outside the passing
        # vocabulary {PASS, OUT_OF_SCOPE, INCOMPLETE}
        # derives FAIL, never PASS. A section presenting
        # NO verdict content (the era fixture's
        # hash-only endcard section) keeps the round-4
        # behaviour — the binding above judges it.
        #
        # Round 8 (re-attack 3, NV-8) SUPERSESSION: the
        # hash-only carve-out above is closed. An
        # era-bound record whose endcard section was
        # reduced to {catalogue_sha256} — status and
        # cards deleted, the hash kept — sealed clean
        # with layers.endcard = PASS stamped over
        # nothing: every agreement check skipped a
        # section presenting no content, and the
        # catalogue-hash check below read the kept hash
        # and passed. In this era the layer verdicts are
        # MANDATORY (the binding above), so a stamped
        # verdict whose section presents no verdict
        # content agrees with nothing — absence is never
        # a pass, and the seal fails. (Real sealed
        # records are untouched: pre-era records return
        # before this loop, and every real preflight
        # writer records full sections.)
        presents = isinstance(section, dict) and (
            'status' in section or items_key in section
            or (section_key == 'endcard'
                and 'untitled_endcards' in section))
        if not presents and layer_name in layers:
            fails.append(P + ': the preflight layer '
                         + layer_name + ' reports '
                         + str(layers[layer_name])
                         + ' but the record\'s own '
                         + section_key + ' section '
                         'presents no verdict content '
                         '(no status, no ' + items_key
                         + ') — a layer verdict with '
                         'nothing to agree with is not a '
                         'verdict (round 8, NV-8: absence '
                         'is never a pass)')
        if presents and not isinstance(sec_status, str):
            fails.append(P + ': the preflight '
                         + section_key
                         + ' section presents verdict '
                         'content but no readable status '
                         '— the section does not agree '
                         'with itself (round 6, V1 '
                         'shapes)')
            sec_status = None
        if presents and not isinstance(items, list):
            fails.append(P + ': the preflight '
                         + section_key
                         + ' section presents verdict '
                         'content but no ' + items_key
                         + ' list — the section does not '
                         'agree with itself (round 6, V1 '
                         'shapes)')
            items = None
        if layer_name in layers \
                and isinstance(sec_status, str) \
                and str(layers[layer_name]).upper() \
                != sec_status.upper():
            fails.append(P + ': the preflight layer '
                         + layer_name + ' reports '
                         + str(layers[layer_name])
                         + ' but the record\'s own '
                         + section_key + ' section reports '
                         + sec_status + ' — the layer '
                         'verdict does not agree with the '
                         'section it was stamped from '
                         '(round 4, V1)')
        untitled = section.get('untitled_endcards') \
            if isinstance(section, dict) \
            and section_key == 'endcard' else None
        untitled_pos = isinstance(untitled, int) \
            and not isinstance(untitled, bool) \
            and untitled > 0
        if presents and isinstance(items, list) \
                and isinstance(sec_status, str) \
                and (items or untitled_pos):
            item_states = []
            item_fail = False
            for it in items:
                if not isinstance(it, dict):
                    item_fail = True
                    continue
                st = str(it.get('state')).upper()
                item_states.append(st)
                if it.get('violations'):
                    item_fail = True
                elif st not in ('PASS', 'OUT_OF_SCOPE',
                                'INCOMPLETE'):
                    item_fail = True
            derived = 'FAIL' if item_fail \
                or 'FAIL' in item_states else \
                'INCOMPLETE' if 'INCOMPLETE' in item_states \
                or untitled_pos \
                else 'PASS'
            if sec_status.upper() != derived:
                fails.append(P + ': the preflight '
                             + section_key
                             + ' section reports '
                             + sec_status
                             + ' but its own cards/shots '
                             'derive ' + derived
                             + ' — the section does not '
                             'agree with its content '
                             '(round 4, V1; round 6 '
                             'shapes)')
    endcard_sec = preflight.get('endcard')
    recorded_cat = (endcard_sec.get('catalogue_sha256')
                    if isinstance(endcard_sec, dict)
                    else None)
    if not isinstance(recorded_cat, str) or not recorded_cat:
        blocked.append(
            ('rootfix_binding', P + ' is BLOCKED: the '
             'preflight record\'s endcard section carries '
             'no catalogue_sha256 — the catalogue '
             'binding is mandatory (gate repair E3); '
             're-run the preflight with the current '
             'toolchain'))
    else:
        canonical = (Path(catalogue_path)
                     if catalogue_path is not None
                     else _canonical_catalogue_path())
        rec_proj = (endcard_sec.get('catalogue_endcard_sha256')
                    if isinstance(endcard_sec, dict) else None)
        if canonical.is_file() and isinstance(rec_proj, str):
            # New records bind the EndCard projection only, so a
            # current_film upload edit no longer stales D6.
            recorded_cat = rec_proj
            cat_now = _endcard_mod().endcard_catalogue_sha256(
                canonical.read_bytes())
        else:
            cat_now = (_digest(canonical.read_bytes())
                       if canonical.is_file() else None)
        if cat_now is None:
            blocked.append(
                ('stale_catalogue', P + ' is BLOCKED: the '
                 'canonical series catalogue is not '
                 'readable at ' + str(canonical) + ' — the '
                 'EndCard catalogue binding cannot be '
                 'verified (gate repair E3)'))
        elif recorded_cat != cat_now:
            blocked.append(
                ('stale_catalogue', P + ' is BLOCKED: the '
                 'preflight read a series catalogue whose '
                 'SHA-256 does not match the canonical '
                 'catalogue (' + str(canonical) + ') — a '
                 'stale or substituted catalogue cannot '
                 'stand in for the record (gate repair E3); '
                 're-run the preflight against the '
                 'canonical catalogue'))
    return blocked, fails


def _d6_trust_errors(entry, base, preflight,
                     narration_sha256=None, record_path=None,
                     episode=None, already_sealed=False):
    """C-RT04 + Group H checks over a resolved preflight record.

    Returns (blocked, fails, overridden_notes): missing or
    unverifiable evidence is BLOCKED; evidence that is present
    but wrong is a FAIL. A loud override bound to this record's
    file hash excuses BLOCKED items only — it can never flip a
    FAIL (شورا hard limit: an override cannot manufacture
    execution proof or turn a failed mandatory check into a
    pass). Records written before the receipt era (no receipt,
    writer version below 2.7 — see _is_receipt_era) verify at
    the binding level: input hashes present and found in the
    packet, self-hash intact, gate sections complete. A
    receipt-era record WITHOUT a receipt is BLOCKED, not
    downgraded: its own version stamp proves the writer
    emitted one, so its absence means the receipt was
    stripped (harvest-7 N1 residual). Current records with a
    receipt additionally verify it (tool + config hashes
    against the files on disk NOW, git tree clean) and
    RE-DERIVE the window gates from the bound shotlist +
    manifest: the stored verdicts are not evidence.
    """
    # v2.9 (item 10): BLOCKED items carry a REASON KEY. A loud
    # override excuses only the keys its row names in
    # "excuses" — v2.7's wholesale `blocked = []` let one
    # override for a missing input also excuse a dirty tree
    # and a stale receipt (audit-3 #4 / audit-4 F7), and a
    # BLOCKED record skipped re-derivation entirely, so the
    # would-be FAIL was never computed.
    blocked, fails = [], []
    # Advisory notes (lean release contract, 2026-12-06)
    # collect from the top: the layer legs below append
    # them, and the override section further down appends
    # to the same list.
    notes = []
    P = "stage 'scene_sample' D6"
    sl_sha = preflight.get('shotlist_sha256')
    mf_sha = preflight.get('manifest_sha256')
    if not isinstance(sl_sha, str) or not isinstance(mf_sha, str):
        blocked.append(('inputs', P + ' is BLOCKED: the bound '
                        'preflight record declares no '
                        'shotlist_sha256 / manifest_sha256 — its '
                        'verdicts cannot be tied to any inputs '
                        '(v2.7 trust model, C-RT04)'))
        sl_file = mf_file = None
    else:
        sl_file = _find_packet_file_by_hash(base, sl_sha)
        mf_file = _find_packet_file_by_hash(base, mf_sha)
        if sl_file is None or mf_file is None:
            blocked.append(('inputs', P + ' is BLOCKED: the '
                            "preflight record's declared inputs "
                            '(shotlist ' + str(sl_sha)[:12]
                            + '…, manifest ' + str(mf_sha)[:12]
                            + '…) are not in the packet — the '
                            'record is untied to this episode '
                            '(v2.7 trust model, C-RT04)'))
    if not _preflight_self_hash_ok(preflight):
        fails.append(P + ': the bound preflight record_sha256 '
                     'does not verify — the record was edited '
                     'after it was written (v2.7 trust model)')
    gates = preflight.get('window_gates')
    if isinstance(gates, dict):
        for gate in D6_GATE_MANIFEST['required_window_gates']:
            if not isinstance(gates.get(gate), dict):
                blocked.append(('gate_sections',
                                P + ' is BLOCKED: the bound '
                                'preflight record carries no '
                                'window_gates.' + gate + ' section '
                                '— the required-gate manifest is '
                                'incomplete (v2.7 trust model, H2)'))
    receipt = preflight.get('receipt')
    if not isinstance(receipt, dict) and _is_receipt_era(preflight):
        blocked.append(('receipt_stripped',
                        P + ' is BLOCKED: the bound preflight '
                        'record carries receipt-era content '
                        '(the receipt-era layer set, a '
                        'narration_sha256 field, or face-era '
                        'bindings — the signals _is_receipt_era '
                        'derives the era from) but no receipt: '
                        'the receipt was stripped or the writer '
                        'was bypassed. Binding-level '
                        'verification is reserved for genuinely '
                        'pre-receipt records (v2.7 fix round 1, '
                        'harvest-7 N1; v2.11, Class A1: era from '
                        'content, not the deleted version '
                        'self-stamp)'))
    # v2.9 (item 11; audit-3 #2): the record's layers
    # verdicts and the receipt's exit_status used to be
    # WRITE-ONLY fields — still_preflight records both, and
    # the seal read neither, so a record claiming layers FAIL
    # sealed exactly like one claiming PASS. A missing layers
    # section is BLOCKED (the writer always emits one); a
    # layer verdict other than PASS is a FAIL.
    #
    # v2.11 Batch 17 (B17-2b; red-team DuckA-F2, executed):
    # the layers read used to sit INSIDE the receipt branch,
    # so stripping the receipt silenced every stored layer
    # FAIL — the one remaining blocked kind (receipt_stripped)
    # was then excused by a loud override and the record
    # sealed over a stored FAIL. The layers read now runs on
    # the receipt-era path whether or not the receipt
    # survived: stored layer verdicts are re-derived facts
    # about the record, not receipt content. (The
    # receipt_stripped excusal itself stays as the Batch 15
    # B3 / Batch 16 S4d H6 boundary — see the batch-17
    # ledger note under B17-2.)
    if _is_receipt_era(preflight):
        layers = preflight.get('layers')
        if not isinstance(layers, dict):
            blocked.append(('layers', P + ' is BLOCKED: the '
                            'bound preflight record carries '
                            'no layers section — the '
                            'writer always emits one (v2.9, '
                            'harvest-7 audit-3 #2)'))
        else:
            for name in D6_GATE_MANIFEST['receipt_layers']:
                if name not in layers:
                    blocked.append(('layers', P + ' is BLOCKED: '
                                    'the bound preflight '
                                    "record's layers carry no '"
                                    + name + "' verdict (v2.9, "
                                    'harvest-7 audit-3 #2)'))
                    break
                if str(layers[name]).upper() != 'PASS':
                    # Lean release contract (2026-12-06):
                    # a verdict standing under a validated
                    # advisory marking is an advisory
                    # finding, reported in the notes, not a
                    # seal failure. Of the receipt layers
                    # only the validator is eligible, and
                    # only through its focal/face audit
                    # (_advisory_marking enforces both).
                    if _advisory_marking(preflight, name):
                        notes.append(
                            P + ': ADVISORY (' + LEAN_RELEASE_CONTRACT
                            + ') — the preflight layer ' + name
                            + ' reports ' + str(layers[name])
                            + '; its findings are recorded in '
                            'the bound preflight record under '
                            '"advisory" and do not block the '
                            'seal')
                    else:
                        fails.append(P + ': the preflight layer '
                                     + name + ' reports '
                                     + str(layers[name]) + ', not '
                                     'PASS — layer verdicts are read '
                                     'at seal time (v2.9, harvest-7 '
                                     'audit-3 #2)')
    if isinstance(receipt, dict):
        if receipt.get('exit_status') != 'complete':
            blocked.append(('exit_status', P + ' is BLOCKED: '
                            'the preflight receipt exit_status '
                            'is ' + repr(receipt.get('exit_status'))
                            + ', not "complete" — the run did '
                            'not finish (v2.9, harvest-7 '
                            'audit-3 #2)'))
        git = receipt.get('git') if isinstance(
            receipt.get('git'), dict) else {}
        if git.get('dirty') is not False:
            blocked.append(('dirty_tree', P + ' is BLOCKED: the '
                            'preflight receipt does not prove a '
                            'clean working tree (git.dirty is '
                            + repr(git.get('dirty')) + ') — '
                            'sealing from a dirty tree is '
                            'refused (v2.7 trust model, H3)'))
        tools_dir, src_dir = _frozen_tools_dir(), _frozen_src_dir()
        recorded_tools = receipt.get('tools') \
            if isinstance(receipt.get('tools'), dict) else {}
        for name in D6_GATE_MANIFEST['receipt_tools']:
            p = _resolve_receipt_tool(tools_dir, src_dir, name)
            now = _digest(p.read_bytes()) if p is not None else None
            if recorded_tools.get(name) != now:
                blocked.append(('stale_tool', P + ' is BLOCKED: '
                                'gate code changed since the '
                                'preflight ran (' + name + ') — '
                                'the receipt is stale; re-run '
                                'the preflight (v2.7 trust model, '
                                'H3/H4)'))
                break
        limits_p = src_dir / 'limits.json'
        if receipt.get('config_sha256') != (
                _digest(limits_p.read_bytes())
                if limits_p.is_file() else None):
            blocked.append(('stale_config', P + ' is BLOCKED: '
                            'the gate config (limits.json) '
                            'changed since the preflight ran — '
                            'the receipt is stale; re-run the '
                            'preflight (v2.7 trust model, H3/H4)'))
        # Batch 16 (H9): the receipt now also binds the
        # DELIVERABLE SPEC (its hash and the spec loader's
        # own hash), the same value the chunk evidence
        # binds at join — one spec across every gate.
        # Present-only comparison: receipts written before
        # this binding existed carry neither field and are
        # not blocked for lacking them (the flat
        # receipt_tools loop above is deliberately NOT
        # extended — it would block every old receipt).
        spec_p = src_dir / 'deliverable-spec.json'
        if receipt.get('spec_sha256') is not None \
                and receipt.get('spec_sha256') != (
                    _digest(spec_p.read_bytes())
                    if spec_p.is_file() else None):
            blocked.append(('stale_spec', P + ' is BLOCKED: '
                            'the deliverable spec changed '
                            'since the preflight ran — the '
                            'receipt is stale; re-run the '
                            'preflight (v2.11 Batch 16, H9)'))
        if 'deliverable_spec.py' in recorded_tools:
            ds_p = tools_dir / 'deliverable_spec.py'
            ds_now = (_digest(ds_p.read_bytes())
                      if ds_p.is_file() else None)
            if recorded_tools.get('deliverable_spec.py') \
                    != ds_now:
                blocked.append(('stale_tool', P + ' is '
                                'BLOCKED: gate code changed '
                                'since the preflight ran '
                                '(deliverable_spec.py) — '
                                'the receipt is stale; '
                                're-run the preflight '
                                '(v2.11 Batch 16, H9)'))
        # Batch 17 (B17-2; Hark S-F6): the H9 pair must
        # AGREE. The writer stamps spec_sha256 and the
        # deliverable_spec.py tool hash together, always;
        # a receipt carrying exactly one of them was
        # stripped of the other — deleting spec_sha256
        # (or the loader tool key) to make a later spec
        # edit invisible is refused here. Both absent is
        # the pre-H9 shape (E10's receipt) and stays
        # tolerated, as H9 designed; both present are
        # value-checked by the two legs above.
        if (receipt.get('spec_sha256') is not None) \
                != ('deliverable_spec.py' in recorded_tools):
            blocked.append(('stale_spec', P + ' is BLOCKED: '
                            'the preflight receipt carries '
                            'only one of the spec binding pair '
                            '(spec_sha256, the '
                            'deliverable_spec.py tool hash) — '
                            'the writer stamps both together, '
                            'so one was stripped after the '
                            'run; re-run the preflight '
                            '(v2.11 Batch 17, B17-2; Hark '
                            'S-F6)'))
        if _is_face_era(preflight):
            # v2.10 (items B + D3): a face-era writer always
            # runs the face-overlap layer and the 540p layout
            # pass and binds both, so their absence means the
            # record was stripped or the writer bypassed —
            # BLOCKED, never downgraded. The face tool's hash
            # verifies inside this era block, NOT in the flat
            # receipt_tools manifest: that loop runs for every
            # receipt-era record and would block pre-face-era
            # records whose receipts predate the tool.
            # (v2.11, Class A1: the era itself now derives
            # from the record's content — _is_face_era.)
            layers = preflight.get('layers')
            face_verdict = (layers.get('face_overlap')
                            if isinstance(layers, dict)
                            else None)
            if face_verdict is None:
                blocked.append(('face_layer', P + ' is '
                                'BLOCKED: the bound preflight '
                                'record is face-era (by its '
                                'content) but its layers carry '
                                'no face_overlap verdict — the '
                                'face-era writer always emits '
                                'one (v2.10, item B)'))
            elif str(face_verdict).upper() != 'PASS':
                # Lean release contract (2026-12-06): a
                # face_overlap verdict standing under a
                # validated advisory marking whose findings
                # cover the record's own face_check content
                # is an advisory finding, reported in the
                # notes. A MISSING verdict stays BLOCKED
                # above: absence is never an advisory pass.
                if _face_advisory_stands(preflight):
                    notes.append(
                        P + ': ADVISORY (' + LEAN_RELEASE_CONTRACT
                        + ') — the preflight layer face_overlap '
                        'reports ' + str(face_verdict) + '; its '
                        'findings are recorded in the bound '
                        'preflight record under "advisory" and '
                        'do not block the seal')
                else:
                    fails.append(P + ': the preflight layer '
                                 'face_overlap reports '
                                 + str(face_verdict) + ', not PASS '
                                 '— layer verdicts are read at '
                                 'seal time (v2.10, item B)')
            if not isinstance(preflight.get('face_check'),
                              dict):
                blocked.append(('face_layer', P + ' is '
                                'BLOCKED: the bound preflight '
                                'record is face-era (by its '
                                'content) but carries no '
                                'face_check section '
                                '(v2.10, item B)'))
            if not isinstance(
                    preflight.get('manifest_540p_sha256'),
                    str):
                blocked.append(('layout_540p', P + ' is '
                                'BLOCKED: the bound preflight '
                                'record is face-era (by its '
                                'content) but binds no '
                                'manifest_540p_sha256 — the '
                                '540p layout pass is not bound '
                                '(v2.10, D3)'))
            face_tool = tools_dir / 'face_overlap.py'
            face_now = (_digest(face_tool.read_bytes())
                        if face_tool.is_file() else None)
            if recorded_tools.get('face_overlap.py') \
                    != face_now:
                blocked.append(('stale_tool', P + ' is '
                                'BLOCKED: gate code changed '
                                'since the preflight ran '
                                '(face_overlap.py) — the '
                                'receipt is stale; re-run the '
                                'preflight (v2.10, item B)'))
        # 2026-12-04 root fix (H9 pattern): the zoom-framing
        # and EndCard bindings, present-only — see
        # _d6_rootfix_errors. Pre-fix records carry neither
        # half of either pair and are not blocked for
        # lacking them.
        rf_blocked, rf_fails = _d6_rootfix_errors(
            preflight, recorded_tools, tools_dir)
        blocked.extend(rf_blocked)
        fails.extend(rf_fails)
    # Gate repair E6/E3 (2026-12-04): the MANDATORY form
    # of the root-fix bindings runs OUTSIDE the receipt
    # branch, like the C3 re-derivation below — a record
    # stripped of its whole receipt must still face it
    # (era deletion family 4: every open entry).
    # recorded_tools is re-derived here so a missing
    # receipt reads as an empty binding, which the
    # mandatory check refuses.
    era_tools = receipt.get('tools') \
        if isinstance(receipt, dict) else None
    era_tools = era_tools if isinstance(era_tools, dict) \
        else {}
    re_blocked, re_fails = _d6_rootfix_mandatory_errors(
        entry, preflight, era_tools, _frozen_tools_dir(),
        ep_num=_episode_number_of_slug(episode))
    blocked.extend(re_blocked)
    fails.extend(re_fails)
    # C3 (Batch 15): window-gate RE-DERIVATION runs
    # whenever the record is receipt-era and its inputs
    # are bound — receipt or no receipt. It used to sit
    # inside the receipt-dict branch, so stripping the
    # receipt silently skipped the one check that
    # recomputes the verdicts; a stripped receipt is now
    # both a BLOCKED by rule (above) AND still faced
    # with the re-derived verdicts, which land in
    # `fails` — outside every override's reach by
    # construction (the override application below
    # excuses BLOCKED keys only).
    if _is_receipt_era(preflight) and sl_file is not None \
            and mf_file is not None:
        tools_dir, src_dir = _frozen_tools_dir(), \
            _frozen_src_dir()
        limits_p = src_dir / 'limits.json'
        gates = preflight.get('window_gates')
        # Re-derivation (H4): recompute the window gates
        # from the bound inputs; the stored sections must
        # agree on status and on the (gate, shot) violation
        # identity set. Non-triviality: a pass over zero
        # shots is not a pass (council reply 1).
        try:
            sys.path.insert(0, str(tools_dir))
            import window_gates as _wg
            shotlist = json.loads(sl_file.read_text(
                encoding='utf-8'))
            manifest = json.loads(mf_file.read_text(
                encoding='utf-8'))
            limits = json.loads(limits_p.read_text(
                encoding='utf-8'))
            derived = _wg.compute(shotlist, manifest,
                                  limits)['window_gates']
        except Exception as exc:  # fail closed, named
            blocked.append(('rederive_failed',
                            P + ' is BLOCKED: window-gate '
                            're-derivation could not run ('
                            + type(exc).__name__ + ': '
                            + str(exc)[:120] + ') (v2.7 trust '
                            'model, H4)'))
            derived = None
        if derived is not None:
            if not derived.get('text_hold', {}).get('checked'):
                fails.append(P + ': window-gate re-derivation '
                             'checked zero texts — a pass '
                             'over empty input is not a pass '
                             '(v2.7 trust model, H4)')
            for gate in D6_GATE_MANIFEST[
                    'required_window_gates']:
                rec_sec = gates.get(gate) \
                    if isinstance(gates, dict) else None
                der_sec = derived.get(gate)
                if not isinstance(rec_sec, dict) \
                        or not isinstance(der_sec, dict):
                    continue
                _count_key = {
                    'plate_lead': 'checked_pairs',
                    'text_hold': 'checked',
                    'band_draw': 'checked',
                    'count_window': 'checked',
                    'first_reveal': 'checked_shots'}.get(gate)
                if str(der_sec.get('status')).upper() \
                        == 'NOT_APPLICABLE' \
                        and str(rec_sec.get('status')).upper() \
                        == 'PASS' \
                        and _count_key \
                        and not rec_sec.get(_count_key):
                    # v2.11 (Class M1, F-42): a pre-v2.11
                    # record calls a subject-less gate
                    # PASS; the re-derivation calls it
                    # NOT_APPLICABLE. The record's own
                    # zero count proves both measured
                    # nothing because there was nothing
                    # to measure — the vocabulary changed,
                    # not the facts. Agreement.
                    continue
                if str(der_sec.get('status')).upper() \
                        == 'INCOMPLETE' \
                        and str(rec_sec.get('status')).upper() \
                        == 'PASS':
                    # v2.11 (Class M1, F-42): the gate
                    # measured nothing on the bound inputs,
                    # so under the status model its verdict
                    # is INCOMPLETE; a pre-v2.11 record
                    # calls that PASS. Agreement cannot be
                    # re-derived — refuse as INCOMPLETE,
                    # not as a data FAIL.
                    fails.append(
                        _check_runner().incomplete_marker(
                            P + ': window_gates.' + gate
                            + ' re-derivation is INCOMPLETE '
                            '(the gate measured nothing on '
                            'the bound inputs) while the '
                            'record claims PASS — agreement '
                            'cannot be re-derived under the '
                            'v2.11 status model (Class M1, '
                            'F-42)'))
                    continue
                if str(rec_sec.get('status')).upper() \
                        != str(der_sec.get('status')).upper():
                    fails.append(
                        P + ': window_gates.' + gate
                        + ' re-derivation disagrees with the '
                        'record (record '
                        + str(rec_sec.get('status'))
                        + ', re-derived '
                        + str(der_sec.get('status'))
                        + ') — stored verdicts are not '
                        'evidence (v2.7 trust model, H4)')
                    continue
                # v2.9 (item 22; audit-4 F8): agreement
                # compares the violation KIND as well as
                # the shot, and text_hold's min margin —
                # v2.7 compared only (gate, shot_id), so a
                # record whose violations differed in kind
                # or whose margin was invented "agreed".
                rec_ids = sorted(
                    (gate, str(v.get('shot_id')),
                     str(v.get('kind')))
                    for v in rec_sec.get('violations') or []
                    if isinstance(v, dict))
                der_ids = sorted(
                    (gate, str(v.get('shot_id')),
                     str(v.get('kind')))
                    for v in der_sec.get('violations') or []
                    if isinstance(v, dict))
                if rec_ids != der_ids:
                    fails.append(
                        P + ': window_gates.' + gate
                        + ' re-derivation finds a different '
                        'violation set than the record '
                        'carries (v2.7 trust model, H4)')
                if gate == 'text_hold':
                    rm = rec_sec.get('min_margin_s')
                    dm = der_sec.get('min_margin_s')
                    if isinstance(rm, (int, float)) \
                            and isinstance(dm, (int, float)) \
                            and abs(rm - dm) > 0.001:
                        fails.append(
                            P + ': window_gates.text_hold '
                            're-derivation finds min_margin_s '
                            + str(dm) + ' but the record '
                            'carries ' + str(rm) + ' — the '
                            'stored margin is not the '
                            'computed one (v2.9, harvest-7 '
                            'audit-4 F8)')

    # Era floors (Batch 15, C3/H13): on a GOVERNED entry,
    # era is a fact about the entry's governance, not a
    # claim the bound record makes about itself. Both
    # floors land in `fails` — structurally outside the
    # override's reach.
    if not _is_receipt_era(preflight) \
            and not _pre_receipt_evidenced(preflight):
        fails.append(
            P + ': the bound preflight record proves '
            'no era in either direction — no receipt-era '
            'content, and no positive pre-receipt '
            'evidence (a writer version stamp below '
            '2.7) either. On a governed entry an '
            'era-less record is a FAIL, never a silent '
            'binding-level pass (v2.11 Batch 15, C3)')
    if _is_receipt_era(preflight) \
            and not _is_face_era(preflight):
        # v2.11 Batch 17 (B17-11a; red-team DuckA-F13):
        # the floor used to fire only when the record's
        # own version stamp was absent or >= 2.10 — the
        # record's self-declared stamp selected the
        # regime, so stamping "2.7"/"2.9" silenced it.
        # The floor is UNCONDITIONAL now: a governed
        # entry binding a receipt-era record binds a
        # record the current writer produced, and the
        # current writer always emits face-era content.
        # The stamp is reported, never consulted.
        fails.append(
            P + ': the bound preflight record is '
            'receipt-era but carries no face-era '
            'content — under the current regime the '
            'writer always emits face-era content, '
            'whatever version stamp the record carries '
            '(stamp ' + repr(preflight.get('version'))
            + ' is not consulted) — the face fields '
            'were stripped or the writer was bypassed; '
            'a face FAIL cannot be edited into silence '
            '(v2.11 Batch 15, H13; v2.11 Batch 17, '
            'B17-11)')
    # v2.11 (Class A1, control row A1b): the narration the
    # samples were gated on is re-derived at seal time — the
    # preflight record's narration_sha256 is recomputed from
    # the locked narration (the caller supplies its digest).
    # A mismatch is a re-derivation contradiction (FAIL); a
    # receipt-era record with no narration binding is BLOCKED
    # (reason key narration_unbound, excusable like the other
    # BLOCKED reasons). Pre-receipt records are exempt by
    # content era.
    verdict = _narration_verdict(preflight, narration_sha256)
    if verdict == 'unbound':
        blocked.append(('narration_unbound',
                        P + ' is BLOCKED: the bound preflight '
                        'record is receipt-era (by its content) '
                        'but carries no narration_sha256 — the '
                        'narration its samples were gated on '
                        'is unbound (v2.11, Class A1, item 11)'))
    elif verdict == 'mismatch':
        fails.append(P + ': the preflight record\'s '
                     'narration_sha256 ('
                     + str(preflight.get('narration_sha256'))[:12]
                     + '…) does not match the locked narration '
                     'recomputed at seal time ('
                     + str(narration_sha256)[:12] + '…) — the '
                     'samples were gated on a different '
                     'narration than the one that was locked '
                     '(v2.11, Class A1, item 11)')
    # v2.11 (Class A1, item 3): the face verdict is derived
    # from the face_check content — recorded violations FAIL
    # under any stored layer verdict, and adjudicated
    # depictions stand only as hash-bound receipts naming a
    # decider, a scope and an expiry. Lean release contract
    # (2026-12-06): under a validated advisory marking whose
    # findings cover this content, the FINDING legs of the
    # derivation are advisory (see _face_content_errors);
    # the adjudication-receipt legs stay strict.
    if _is_face_era(preflight):
        fails.extend(_face_content_errors(
            entry, base, preflight,
            advisory_face=_face_advisory_stands(preflight)))
    # H6 + v2.9 (item 10): loud overrides excuse BLOCKED items
    # bound to this record's file hash — never FAILs, and
    # (new) only the reason keys the row names in "excuses".
    # A row without an "excuses" list excuses NOTHING: the
    # v2.7 wholesale clearance let a single override erase
    # every blocked reason at once (audit-4 F7).
    # (`notes` is initialised at the top of this function —
    # the advisory legs above append to the same list.)
    if blocked:
        binding = entry.get('preflight')
        want = binding.get('sha256') if isinstance(
            binding, dict) else None
        excused = set()
        _ov_rows, _ov_malformed = _load_overrides_checked(base)
        # Batch 17 (B17-2; Hark S-medium): an entry
        # carrying the overrides binding honors the file
        # only as it stood at seal time. A changed (or
        # newly created, or deleted) overrides.json makes
        # its rows inert for this entry — the excusals
        # the seal was granted are the ones recorded
        # then, not ones appended afterwards. Entries
        # sealed before the binding existed carry no
        # stamp and keep the old behavior.
        if 'overrides_sha256' in entry:
            _ov_now = None
            _ov_path = Path(base) / 'overrides.json' \
                if base is not None else None
            if _ov_path is not None and _ov_path.is_file():
                try:
                    _ov_now = _digest(_ov_path.read_bytes())
                except OSError:
                    _ov_now = None
            if _ov_now != entry.get('overrides_sha256'):
                _ov_rows = []
                notes.append(
                    'overrides.json changed after this '
                    'entry was sealed — its rows are inert '
                    'for this entry (v2.11 Batch 17, '
                    'B17-2; Hark S-medium)')
        if _ov_malformed:
            fails.append(_check_runner().incomplete_marker(
                P + ': the packet overrides.json is present but '
                'unreadable or malformed, so the loud-override '
                'excusal check could not run (v2.11, Class M1, '
                'F-14)'))
        for row in _ov_rows:
            if isinstance(row, dict) and row.get('gate') == 'D6' \
                    and want is not None \
                    and row.get('preflight_sha256') == want:
                # Round 6 (re-attack A class 7): a D6 row
                # binds to EPISODE and EXPIRY, like every
                # other waiver surface in this file (the
                # register requires a parseable expires —
                # "no expiry, no waiver"; face rows treat
                # a past expiry as void). Before this
                # round the excusal read neither field:
                # an expired row, a row written for
                # another episode, and a row with no
                # expiry at all excused exactly like a
                # live one. A row that fails either
                # binding is INERT for this entry and is
                # named in the notes — loud, not silent.
                if episode is None \
                        or row.get('episode') != episode:
                    notes.append(
                        'D6 override row ('
                        + str(row.get('by')) + ', '
                        + str(row.get('date'))
                        + ') is inert for this entry: it '
                        'does not name this episode ('
                        + str(episode) + ') — an override '
                        'binds to the episode it was '
                        'written for (gate fix round 6)')
                    continue
                _exp = _parse_date(row.get('expires'))
                if _exp is None:
                    notes.append(
                        'D6 override row ('
                        + str(row.get('by')) + ', '
                        + str(row.get('date'))
                        + ') is inert for this entry: it '
                        'carries no parseable expiry — no '
                        'expiry, no waiver (gate fix '
                        'round 6)')
                    continue
                _entry_date = _parse_date(entry.get('date')) \
                    or _today()
                if _exp < _entry_date:
                    notes.append(
                        'D6 override row ('
                        + str(row.get('by')) + ', '
                        + str(row.get('date'))
                        + ') is inert for this entry: it '
                        'expired on ' + str(row.get('expires'))
                        + ', before the entry date '
                        + str(entry.get('date'))
                        + ' (gate fix round 6)')
                    continue
                exc = row.get('excuses')
                if isinstance(exc, list) and exc:
                    keys = {str(x) for x in exc}
                    excused |= keys
                    notes.append('D6 BLOCKED items ('
                                 + ', '.join(sorted(keys))
                                 + ') overridden by loud '
                                 'override (' + str(row.get('by'))
                                 + ', ' + str(row.get('date'))
                                 + '): ' + str(row.get('reason')))
        # Batch 16 (Class S, verify-c C3(ii)): an
        # override excuses only excuses — some BLOCKED
        # keys are not excuses but missing SUBSTANCE:
        # unbound inputs, missing gate sections, a
        # missing layers section, an unbound narration,
        # stripped face/layout bindings, a failed
        # re-derivation. Excusing those never created
        # the missing thing; it only silenced the
        # report (the Batch 15 construction flipped a
        # scene_sample FAIL to PASS with overrides
        # naming exactly these keys). They are
        # NON-EXCUSABLE: an override row naming one is
        # inert for it. Staleness keys (stale_tool,
        # stale_config, dirty_tree, exit_status,
        # receipt_stripped) stay excusable — they are
        # the override's legitimate domain (a named
        # human accepting a named staleness), and the
        # Batch 15 B3 boundary stands: excusing
        # receipt_stripped never touches the re-derived
        # FAILs, which live in `fails`.
        NON_EXCUSABLE = {'inputs', 'gate_sections',
                         'layers', 'narration_unbound',
                         'face_layer', 'layout_540p',
                         'rederive_failed',
                         # Round 4 (fourth re-attack, V1):
                         # the root-fix bindings are missing
                         # SUBSTANCE in the same sense — a
                         # stripped layer verdict / tool
                         # hash / catalogue binding is not a
                         # staleness a human can accept, it
                         # is the gate never having run; and
                         # a catalogue hash that disagrees
                         # with the canonical catalogue is
                         # the E3 substitution the binding
                         # exists to refuse. One override
                         # row naming these keys cleared all
                         # five era refusals on a stripped
                         # record before this round.
                         'rootfix_binding', 'stale_catalogue',
                         # Round 6 (re-attack A class 6):
                         # the root-fix tools' staleness
                         # carries its own key,
                         # 'rootfix_stale_tool'. The
                         # receipt tools' 'stale_tool'
                         # stays excusable (the override's
                         # legitimate domain), but a stale
                         # ROOT-FIX gate is the gate-fix
                         # machinery itself: an unsigned
                         # row excusing it would let any
                         # later gate fix be silently
                         # un-applied to a record sealed
                         # against the old code.
                         'rootfix_stale_tool'}
        blocked = [(key, msg) for key, msg in blocked
                   if key in NON_EXCUSABLE
                   or key not in excused]
    # W7 (v2.12 chart re-landing; شورا ruling 2026-12-03,
    # remedy (a)): a fully-bound D6 register row may waive
    # EXACTLY the receipt-staleness findings inside its bound
    # four-file surface — the validate_shotlist.py /
    # build_stills_pack.py / layout.mjs tool staleness and
    # the limits.json config staleness — and only after the
    # verification in _d6_register_waiver re-proves every
    # bound identity against the record, the receipt, the
    # files on disk and the evidence bundle. Any other
    # BLOCKED item, and any staleness beyond the bound set,
    # stands. The waived findings leave as a loud note (the
    # check prints them as WAIVED via public_waiver_notes);
    # the receipt is never described as fresh.
    if blocked:
        blocked, _waiver_note = _d6_waive_staleness(
            blocked, entry, preflight, record_path, episode)
        if _waiver_note:
            notes.append(_waiver_note)
    if already_sealed and blocked:
        # Verification round-2 Batch 1: gate-code /
        # config / spec staleness alone never
        # invalidates an already-sealed scene_sample
        # (see _entry_already_sealed). The receipt was
        # fresh when the stage sealed; a later edit to
        # a gate tool is not a defect in the sealed
        # stage and demands no re-run and no waiver.
        # Every other BLOCKED key (missing substance,
        # root-fix bindings, dirty tree, stripped
        # receipt) and every FAIL stands exactly as
        # before, and a new/re-recorded entry faces
        # staleness in full.
        stale = [(k, m) for k, m in blocked
                 if k in ('stale_tool', 'stale_config',
                          'stale_spec')]
        if stale:
            blocked = [(k, m) for k, m in blocked
                       if k not in ('stale_tool',
                                    'stale_config',
                                    'stale_spec')]
            notes.append(
                'D6 receipt staleness (' + ', '.join(
                    sorted({k for k, _m in stale}))
                + ') does not invalidate the already-'
                'sealed scene_sample entry: gate code '
                'changed after the seal (verification '
                'round-2 Batch 1)')
    return [msg for _key, msg in blocked], fails, notes


# --- W7: the D6 register-waiver path (v2.12 chart re-landing;
# شورا ruling 2026-12-03, remedy (a)) ---
# The D15 path (_d15_waiver_errors) validates a register row's
# rule, scope and expiry. A D6 staleness waiver needs more:
# the finding is a hash mismatch between a sealed receipt and
# the gate files on disk, so the row must bind the mismatch
# itself — the exact records and preflight bindings, the
# causing commits, the bound files' before/after hashes and a
# digest of the evidence bundle — and the checker VERIFIES
# every bound value at check time. A D6 row without the full
# binding set is inert: it waives nothing, exactly as if the
# row were absent. The bound set is the FULL staleness surface
# of the finding it waives: the admission that caused it
# changed four receipt-bound files (the trust check breaks at
# the first mismatch, so only two were ever REPORTED, but a
# row binding a subset must NOT waive — the surface check
# below requires every stale item on the record to be inside
# the bound set). The files' receipt-side identities are the
# receipt's tools entries (validate_shotlist.py,
# build_stills_pack.py, layout.mjs) and its config_sha256
# (limits.json).
D6_STALENESS_TOOL_PATH = ('TOOLCHAIN/FROZEN_FORMAT_V1/tools/'
                          'validate_shotlist.py')
D6_STALENESS_CONFIG_PATH = 'TOOLCHAIN/FROZEN_FORMAT_V1/src/limits.json'
D6_STALENESS_PACK_PATH = ('TOOLCHAIN/FROZEN_FORMAT_V1/tools/'
                          'build_stills_pack.py')
D6_STALENESS_LAYOUT_PATH = 'TOOLCHAIN/FROZEN_FORMAT_V1/src/layout.mjs'
D6_STALENESS_FILE_PATHS = frozenset({
    D6_STALENESS_TOOL_PATH, D6_STALENESS_CONFIG_PATH,
    D6_STALENESS_PACK_PATH, D6_STALENESS_LAYOUT_PATH})
# The bound TOOL files' receipt-side names (the config file's
# receipt identity is config_sha256, checked separately).
D6_STALENESS_TOOL_NAMES = {
    D6_STALENESS_TOOL_PATH: 'validate_shotlist.py',
    D6_STALENESS_PACK_PATH: 'build_stills_pack.py',
    D6_STALENESS_LAYOUT_PATH: 'layout.mjs',
}
_HEX64 = re.compile(r'^[0-9a-f]{64}$')
_HEX40 = re.compile(r'^[0-9a-f]{40}$')


def _bundle_digest(bundle_dir):
    """SHA-256 over a directory's contents: one
    '<relative path>  <file sha256>' line per regular file,
    sorted by relative path. None when the directory is
    missing or holds no files — an absent or empty bundle
    proves nothing."""
    if not isinstance(bundle_dir, Path) or not bundle_dir.is_dir():
        return None
    lines = []
    for p in sorted(bundle_dir.rglob('*')):
        if p.is_file() and not p.is_symlink():
            lines.append(p.relative_to(bundle_dir).as_posix()
                         + '  ' + _digest(p.read_bytes()))
    if not lines:
        return None
    return _digest(('\n'.join(lines) + '\n').encode('utf-8'))


def _d6_staleness_binding(row):
    """The row's ``d6_staleness`` binding, or None when the
    row does not carry the FULL binding set (an incomplete
    row is inert — treated as no waiver, never as a partial
    one). The set: the exact records (repository-relative
    state-record path, scene_sample stage, episode slug,
    sealed preflight binding hash), the causing admission
    commits, ALL FOUR bound files with before/after SHA-256,
    and the evidence bundle's path + content digest. A row
    whose files list binds only a subset of the four (or any
    other path) does not carry the full set and is inert.
    A DUPLICATED entry in either binding list — the same
    file path twice in ``files``, the same state record
    twice in ``records`` — is likewise inert (migration
    step 4, hardening H1): the lists are never collapsed
    through a set or dict that could silently keep one of
    two contradictory entries (the Codex construction: a
    prepended duplicate carrying a wrong hash waived
    because the set/dict kept only the correct one)."""
    if not isinstance(row, dict):
        return None
    b = row.get('d6_staleness')
    if not isinstance(b, dict):
        return None
    records = b.get('records')
    if not isinstance(records, list) or not records:
        return None
    seen_records = set()
    for item in records:
        if not isinstance(item, dict):
            return None
        if not isinstance(item.get('state_record'), str) \
                or not item['state_record'].strip():
            return None
        if item.get('stage') != 'scene_sample':
            return None
        if not isinstance(item.get('episode'), str) \
                or not item['episode'].strip():
            return None
        if not _HEX64.match(str(item.get('preflight_sha256')
                                or '')):
            return None
        if item['state_record'] in seen_records:
            return None
        seen_records.add(item['state_record'])
    commits = b.get('causing_commits')
    if not isinstance(commits, list) or not commits:
        return None
    if any(not _HEX40.match(str(c or '')) for c in commits):
        return None
    files = b.get('files')
    if not isinstance(files, list):
        return None
    paths = set()
    for f in files:
        if not isinstance(f, dict):
            return None
        if f.get('path') not in D6_STALENESS_FILE_PATHS:
            return None
        if not _HEX64.match(str(f.get('before_sha256') or '')) \
                or not _HEX64.match(str(f.get('after_sha256')
                                       or '')):
            return None
        if f['path'] in paths:
            return None
        paths.add(f['path'])
    if paths != D6_STALENESS_FILE_PATHS:
        return None
    if not isinstance(b.get('evidence_bundle'), str) \
            or not b['evidence_bundle'].strip():
        return None
    if not _HEX64.match(str(b.get('evidence_digest') or '')):
        return None
    return b


def _d6_staleness_surface_ok(binding, receipt, root):
    """The receipt's whole staleness surface is EXACTLY the
    bound set: for every bound file the receipt recorded the
    BEFORE hash and the file on disk now hashes to the AFTER
    hash, and every OTHER receipt-bound tool/config value
    still matches the file on disk — a later edit anywhere
    else in the gate surface is a different staleness, and
    this waiver does not reach it. A record whose staleness
    extends beyond the bound set is NOT waived, and neither
    is a record whose bound files are not all stale in
    exactly the bound way. The binding's file list is
    duplicate-free by construction (the binding validator
    rejects duplicates, hardening H1), so the dict below
    collapses nothing. Every bound TOOL is additionally
    resolved through the ONE canonical resolver the trust
    loop uses (hardening H2, migration step 4): the file
    the resolver selects for the bound name must BE the
    registered bound path — a planted tools/<name> shadow
    (which the trust loop, resolving tools-dir-first, would
    hash instead of the src/ file) makes the surface check
    fail, never waives."""
    files = {f['path']: f for f in binding['files']}
    recorded_tools = receipt.get('tools') \
        if isinstance(receipt.get('tools'), dict) else {}

    def _now(rel):
        p = root / rel
        return _digest(p.read_bytes()) if p.is_file() else None

    tools_dir = root / 'TOOLCHAIN' / 'FROZEN_FORMAT_V1' / 'tools'
    src_dir = root / 'TOOLCHAIN' / 'FROZEN_FORMAT_V1' / 'src'
    for path, name in D6_STALENESS_TOOL_NAMES.items():
        bound = files[path]
        resolved = _resolve_receipt_tool(tools_dir, src_dir,
                                         name)
        if resolved is None \
                or resolved.relative_to(root).as_posix() != path:
            return False
        if recorded_tools.get(name) != bound['before_sha256']:
            return False
        if _now(path) != bound['after_sha256']:
            return False
    conf_b = files[D6_STALENESS_CONFIG_PATH]
    if receipt.get('config_sha256') != conf_b['before_sha256']:
        return False
    if _now(D6_STALENESS_CONFIG_PATH) != conf_b['after_sha256']:
        return False
    bound_names = set(D6_STALENESS_TOOL_NAMES.values())
    for name in D6_GATE_MANIFEST['receipt_tools']:
        if name in bound_names:
            continue
        p = _resolve_receipt_tool(tools_dir, src_dir, name)
        now = _digest(p.read_bytes()) if p is not None else None
        if recorded_tools.get(name) != now:
            return False
    if 'deliverable_spec.py' in recorded_tools:
        p = tools_dir / 'deliverable_spec.py'
        now = _digest(p.read_bytes()) if p.is_file() else None
        if recorded_tools.get('deliverable_spec.py') != now:
            return False
    if receipt.get('spec_sha256') is not None:
        p = src_dir / 'deliverable-spec.json'
        now = _digest(p.read_bytes()) if p.is_file() else None
        if receipt.get('spec_sha256') != now:
            return False
    if 'face_overlap.py' in recorded_tools:
        p = tools_dir / 'face_overlap.py'
        now = _digest(p.read_bytes()) if p.is_file() else None
        if recorded_tools.get('face_overlap.py') != now:
            return False
    return True


def _d6_register_waiver(entry, receipt, record_path,
                        episode=None, today=None):
    """Whether a fully-bound register row waives THIS
    record's D6 receipt staleness — VERIFIED, not merely
    read. Returns (row, record_binding) or None. Every leg
    must hold: the register loads clean; a rule-D6 row
    carries the full binding set; the row is unexpired
    TODAY (the expiry governs the authorization to waive
    the finding, judged at check time — شورا ruling
    2026-12-03) and its expiry reaches no further than
    WAIVER_HORIZON beyond today (round 8, G-NEW: a
    far-future expiry is a permanent waiver in disguise
    and is inert); the row names this exact record (its
    register-relative path), this episode and the entry's
    sealed preflight binding; the receipt recorded the
    bound BEFORE hashes and the files on disk hash to the
    bound AFTER hashes, with no other staleness anywhere
    in the receipt's surface; and the evidence bundle
    exists at the named path with the bound digest. Any
    failure is None — the finding stands unwaived."""
    if not isinstance(entry, dict) \
            or not isinstance(receipt, dict):
        return None
    if record_path is None:
        return None
    relpath = _record_relpath(record_path)
    if relpath is None:
        return None
    binding = entry.get('preflight')
    want = binding.get('sha256') if isinstance(binding, dict) \
        else None
    if not isinstance(want, str):
        return None
    if today is None:
        today = date.today()
    by_id, errors = _load_register()
    if errors or not by_id:
        return None
    root = _register_path().resolve().parents[1]
    for rid in sorted(by_id):
        row = by_id[rid]
        if row.get('rule') != 'D6':
            continue
        bound = _d6_staleness_binding(row)
        if bound is None:
            continue
        expires = _parse_date(row.get('expires'))
        if expires is None or today > expires:
            continue
        if expires > today + WAIVER_HORIZON:
            # Round 8 (G-NEW): beyond the horizon the
            # row is inert — it waives nothing today.
            continue
        match = None
        for item in bound['records']:
            if item['state_record'] == relpath \
                    and item['stage'] == 'scene_sample':
                match = item
                break
        if match is None:
            continue
        if episode is not None \
                and match['episode'] != episode:
            continue
        if match['preflight_sha256'] != want:
            continue
        if not _d6_staleness_surface_ok(bound, receipt, root):
            continue
        if _bundle_digest(root / bound['evidence_bundle']) \
                != bound['evidence_digest']:
            continue
        return row, match
    return None


def _d6_waive_staleness(blocked, entry, preflight,
                        record_path, episode):
    """Apply the W7 register path to the surviving BLOCKED
    (key, message) pairs: only the bound staleness findings
    — stale_tool naming one of the three bound tool files
    (validate_shotlist.py, build_stills_pack.py, layout.mjs),
    and stale_config — may leave, and only when
    _d6_register_waiver verifies the FULL four-file surface.
    The trust loop breaks at the first stale tool, so in
    practice one stale_tool pair is present; the surface
    verification behind it covers all four files regardless.
    Returns (kept, note)."""
    receipt = preflight.get('receipt') \
        if isinstance(preflight, dict) else None
    if not isinstance(receipt, dict):
        return blocked, None

    def _is_target(pair):
        key, msg = pair
        if key == 'stale_config':
            return True
        return key == 'stale_tool' and any(
            '(' + name + ')' in msg
            for name in D6_STALENESS_TOOL_NAMES.values())

    if not any(_is_target(p) for p in blocked):
        return blocked, None
    found = _d6_register_waiver(entry, receipt, record_path,
                                episode=episode)
    if found is None:
        return blocked, None
    row, _match = found
    kept = [p for p in blocked if not _is_target(p)]
    note = ('D6 receipt staleness (validate_shotlist.py, '
            'limits.json, build_stills_pack.py, layout.mjs) '
            'waived under exceptions register '
            'row ' + str(row.get('id')) + ' (rule D6, '
            'expires ' + str(row.get('expires')) + ') — the '
            'receipt is stale, not fresh; the mismatch '
            'stands as waived debt (v2.12 chart re-landing, '
            'W7)')
    return kept, note


def _seal_diff(entry, base, preflight, overridden_notes):
    """H4/H8: the human-readable seal summary stored on the
    entry — gates verified and how, the gate config hash,
    overrides applied, na answers. Drift is caught when it is
    visible."""
    receipt = preflight.get('receipt') \
        if isinstance(preflight, dict) else None
    na = [item.get('rule') for item in entry.get('attestations') or []
          if isinstance(item, dict)
          and str(item.get('status', '')).lower().startswith('na')]
    # v2.9 (item 22; audit-3 #4, audit-4 F8): 'rederived'
    # claims window_gates only when a re-derivation can
    # actually have run — a receipt exists AND both bound
    # input hashes resolve in the packet. The v2.7 diff
    # claimed it whenever a receipt existed, even when the
    # re-derivation had been skipped.
    rederived = []
    asset_overrides = []
    diff_incomplete = []
    if isinstance(preflight, dict):
        sl_file = _find_packet_file_by_hash(
            base, preflight.get('shotlist_sha256'))
        mf_file = _find_packet_file_by_hash(
            base, preflight.get('manifest_sha256'))
        if isinstance(receipt, dict) \
                and sl_file is not None and mf_file is not None:
            rederived = list(D6_GATE_MANIFEST['rederive'])
        if sl_file is not None:
            try:
                _sl = json.loads(sl_file.read_text(
                    encoding='utf-8'))
                asset_overrides = sorted(
                    s['shot_id'] for s in _sl.get('shots', [])
                    if isinstance(s, dict)
                    and ((s.get('props') or {}).get(
                        'asset_override') or '').strip()
                    and s.get('shot_id'))
            except (OSError, ValueError):
                # v2.11 (Class M1, F-16): the bound shotlist
                # cannot be read, so the summary's
                # asset-override list is UNDERIVED — say so
                # in the stored summary instead of silently
                # claiming none. (The D6 trust check re-reads
                # the same inputs independently and BLOCKs
                # when they do not resolve.)
                asset_overrides = []
                diff_incomplete.append(
                    _check_runner().incomplete_marker(
                        'seal summary: the bound shotlist '
                        'could not be read, so its '
                        'asset_override list could not be '
                        'derived (v2.11, Class M1, F-16)'))
    register = _register_path()
    return {
        'gates_verified': list(
            D6_GATE_MANIFEST['required_window_gates']),
        'rederived': rederived,
        'asset_overrides': asset_overrides,
        'exceptions_register': {
            'path': str(register),
            'sha256': (_digest(register.read_bytes())
                       if register.is_file() else None)},
        'receipt': ('verified' if isinstance(receipt, dict)
                    else 'absent (receipt-era record; binding '
                           'level refused — see overrides)'
                    if _is_receipt_era(preflight)
                    else 'absent (pre-receipt record; binding-level '
                           'verification)'),
        'config_sha256': (receipt.get('config_sha256')
                          if isinstance(receipt, dict) else None),
        'overrides_applied': list(overridden_notes),
        'na_rules': na,
        'incomplete': diff_incomplete,
        # v2.11 (Class A1, item 3): the DERIVED face status —
        # present only for face-era records. ADJUDICATED is a
        # visible non-PASS status: the depiction receipts
        # stood, and the summary says so instead of folding
        # them into a plain PASS.
        'face_status': (_derived_face_status(
            preflight, base, entry)
            if isinstance(preflight, dict)
            and _is_face_era(preflight) else None),
    }


def _d15_waiver_errors(entry, record_path=None):
    """Whether a valid register row waives D15 for this entry.

    Returns [] when a waiver stands, else the reasons it does
    not. A waiver stands the way the 'waived' attestation path
    validates it (_waiver_errors): the row covers rule D15, is
    unexpired on the entry's applicability date, carries a named
    human owner (the register's structural validation refuses
    an ownerless row), and names THIS episode's state record,
    scoped to the scene_sample stage where the row is
    stage-scoped (scoping never depends on environment state,
    and a check invoked without the record's path fails the
    claim closed — v2.6, red-team C4). The entry may name its
    row in ``d15_waiver``
    (or ``asset_mix_waiver``); otherwise any D15 row in the
    register is tried — an era-bound story's waiver is a
    register fact, not an attestation.
    """
    named = entry.get('d15_waiver') or entry.get('asset_mix_waiver')
    if isinstance(named, str) and named.strip():
        return _waiver_errors('scene_sample', 'D15',
                              {'waiver': named}, entry,
                              record_path=record_path)
    by_id, errors = _load_register()
    if errors:
        return ['the exceptions register is defective: '
                + '; '.join(errors)]
    candidates = [rid for rid, row in by_id.items()
                  if row.get('rule') == 'D15']
    if not candidates:
        return ['no row of the exceptions register covers D15']
    reasons = []
    for rid in sorted(candidates):
        errs = _waiver_errors('scene_sample', 'D15',
                              {'waiver': rid}, entry,
                              record_path=record_path)
        if not errs:
            return []
        reasons.extend(errs)
    return reasons


def _d12_probe(path):
    """ffprobe the samples file: (width, height, fps,
    duration_s) or None when the probe cannot run.
    Delegates to sample_windows.probe_media — the one
    probe implementation the builder and the seal share."""
    probe = _sample_windows().probe_media(path)
    if probe is None:
        return None
    return (probe['width'], probe['height'], probe['fps'],
            probe['duration_s'])


def _d12_machine_errors(entry, base=None, ep_num=None):
    """D12 as a machine rule (v2.12 item 6 remainder).

    The rule text names three 20-second samples
    (beginning, middle, end) at 960x540. As an
    attestation it measured nothing — E12's record
    declared 1920x1080 and was marked done. For entries
    in the measurement era the samples are MEASURED:
    the scene-sample record's ``deliverable`` block
    names the samples file by SHA-256 with its declared
    resolution, fps, frames, duration, episode duration
    and the three excerpt windows; the gate finds the
    file in the packet by hash and probes it. A missing
    record, block or file is BLOCKED; a probed value
    that breaks the rule, or a declaration that
    disagrees with the probe, is a FAIL — the
    declaration is never the measurement. Era deletion
    family 3: D12 is measured for every open entry.
    """
    P = "stage 'scene_sample' D12"
    if base is None:
        return [P + ' is BLOCKED: no packet base was '
                'given, so the samples cannot be measured '
                '(docs/STAGE_RULES.md, D12)']
    doc = None
    try:
        doc = json.loads(_artifact_path(
            base, entry.get('artifact')).read_text(
                encoding='utf-8'))
    except (OSError, ValueError):
        doc = None
    if not isinstance(doc, dict):
        return [P + ' is BLOCKED: the scene-sample record '
                'is not readable, so its declared samples '
                'cannot be measured (docs/STAGE_RULES.md, '
                'D12)']
    d = doc.get('deliverable')
    fields = ('file', 'sha256', 'resolution', 'fps',
              'frames', 'duration_s', 'episode_duration_s',
              'excerpts')
    if not isinstance(d, dict) or any(
            d.get(f) is None for f in fields) \
            or not isinstance(d.get('excerpts'), list):
        return [P + ' is BLOCKED: the scene-sample '
                'record\'s deliverable block does not '
                'carry the D12 measurement fields (file, '
                'sha256, resolution, fps, frames, '
                'duration_s, episode_duration_s, '
                'excerpts) — the samples cannot be '
                'measured (docs/STAGE_RULES.md, D12)']
    samples = _find_packet_file_by_hash(base, d['sha256']) \
        if isinstance(d['sha256'], str) else None
    if samples is None:
        return [P + ' is BLOCKED: the samples file the '
                'record names by SHA-256 is not present '
                'in the packet — the measurement cannot '
                'be taken (docs/STAGE_RULES.md, D12)']
    probe = _d12_probe(samples)
    if probe is None:
        return [P + ' is BLOCKED: ffprobe could not '
                'measure the samples file '
                '(docs/STAGE_RULES.md, D12)']
    width, height, fps, duration = probe
    errors = []

    def fail(msg):
        errors.append(P + ': ' + msg
                      + ' (docs/STAGE_RULES.md, D12)')

    if (width, height) != (D12_SAMPLE_WIDTH,
                            D12_SAMPLE_HEIGHT):
        fail(f'the samples measure {width}x{height}, not '
             f'the {D12_SAMPLE_WIDTH}x{D12_SAMPLE_HEIGHT} '
             f'the rule names')
    if abs(fps - D12_SAMPLE_FPS) > 0.01:
        fail(f'the samples measure {fps:.2f} fps, not '
             f'{D12_SAMPLE_FPS}')
    # The expected total FOLLOWS FROM THE DECLARED WINDOWS
    # (2026-12-06): the beginning and end excerpts are
    # frame-exact 20 s, but the middle window's length is
    # whatever the cue snap makes it — E15's is 28.71 s
    # over one unbroken cue, so the samples file measures
    # 68.71 s, and the flat 60 s demand refused the sample
    # builder's own sanctioned output (the same
    # contradiction validate_windows carried). When the
    # record's excerpts parse to three numeric windows
    # their sum is the expected total; the constant stands
    # only for a record whose excerpts do not parse (the
    # 'exactly three' failure below covers that record).
    declared_total = D12_SAMPLE_TOTAL_S
    raw_excerpts = d.get('excerpts')
    if isinstance(raw_excerpts, list) \
            and len(raw_excerpts) == 3 \
            and all(isinstance(ex, dict)
                    and isinstance(ex.get('start_s'),
                                   (int, float))
                    and isinstance(ex.get('end_s'),
                                   (int, float))
                    for ex in raw_excerpts):
        declared_total = sum(
            float(ex['end_s']) - float(ex['start_s'])
            for ex in raw_excerpts)
    if abs(duration - declared_total) > 1.5:
        fail(f'the samples measure {duration:.2f}s, not '
             f'the total the declared excerpt windows '
             f'give ({declared_total:.2f}s in total)')
    declared_res = str(d['resolution']).replace('×', 'x')
    if declared_res != f'{width}x{height}':
        fail(f'the record declares resolution '
             f'{d["resolution"]} but the file measures '
             f'{width}x{height} — the declaration is not '
             f'the measurement (the E12 shape: declared '
             f'1920x1080, marked done)')
    if d['fps'] != round(fps):
        fail(f'the record declares fps {d["fps"]} but '
             f'the file measures {fps:.2f}')
    if not isinstance(d['duration_s'], (int, float)) \
            or abs(d['duration_s'] - duration) > 1.5:
        fail(f'the record declares duration_s '
             f'{d["duration_s"]} but the file measures '
             f'{duration:.2f}s')
    if not isinstance(d['frames'], int) \
            or abs(d['frames'] - duration * fps) > fps:
        fail(f'the record declares {d["frames"]} frames '
             f'but the measured duration and rate give '
             f'~{round(duration * fps)}')
    excerpts = d['excerpts']
    ep = d['episode_duration_s']
    if len(excerpts) != 3 or not isinstance(ep,
                                            (int, float)):
        fail('the record must declare exactly three '
             'excerpt windows and the episode duration')
    else:
        windows = []
        for ex in excerpts:
            if not isinstance(ex, dict) \
                    or not isinstance(ex.get('start_s'),
                                      (int, float)) \
                    or not isinstance(ex.get('end_s'),
                                      (int, float)):
                windows = None
                break
            windows.append((ex['start_s'], ex['end_s']))
        if windows is None:
            fail('an excerpt window carries no numeric '
                 'start_s/end_s')
        else:
            # The excerpt lengths are judged against
            # compute_windows by _d12_manifest_errors (the
            # declared excerpts must equal the manifest's
            # windows, and those must recompute from the
            # recorded cues); a flat 20-second demand here
            # would refuse the builder's cue-snapped middle
            # window a second time (E15: 28.71 s).
            if abs(windows[0][0]) > 0.6:
                fail('the first excerpt does not start '
                     'at the beginning of the episode')
            if abs(windows[-1][1] - ep) > 0.6:
                fail('the last excerpt does not end at '
                     'the end of the episode')
            mid = ep / 2
            if not (windows[1][0] - 0.6 <= mid
                    <= windows[1][1] + 0.6):
                fail('the middle excerpt does not cover '
                     'the middle of the episode')
    errors.extend(_d12_manifest_errors(entry, base, d))
    return errors


def _d12_manifest_errors(entry, base, deliverable):
    """D12 completion-manifest consumption (programme
    item (e)): the seal consumes the sample build's ONE
    completion manifest (era deletion family 4: no
    manifest era) —
    the same published set the review consumed — instead
    of trusting the record's declaration alone. The
    deliverable block names the manifest by SHA-256; the
    gate finds it in the packet by hash, re-derives the
    windows from the cue spans the manifest records (the
    shared sample_windows implementation — the seal
    recomputes, it does not re-declare), and binds the
    manifest's measured output to the samples file the
    record names. A missing binding, manifest or field
    is BLOCKED; a disagreement is a FAIL."""
    W = _sample_windows()
    P = "stage 'scene_sample' D12"
    cm = deliverable.get('completion_manifest')
    if not isinstance(cm, dict) \
            or not isinstance(cm.get('sha256'), str):
        return [P + ' is BLOCKED: the scene-sample '
                'record\'s deliverable block does not name '
                'the sample build\'s completion manifest '
                '(completion_manifest {file, sha256}) — '
                'the seal stands against the manifest '
                'the build published, not a hand '
                'declaration (docs/STAGE_RULES.md, D12)']
    path = _find_packet_file_by_hash(base, cm['sha256'])
    if path is None:
        return [P + ' is BLOCKED: the completion manifest '
                'the record names by SHA-256 is not present '
                'in the packet — the sample set cannot be '
                'consumed (docs/STAGE_RULES.md, D12)']
    try:
        manifest = json.loads(path.read_text(
            encoding='utf-8'))
    except (OSError, ValueError):
        manifest = None
    if not isinstance(manifest, dict) \
            or manifest.get('schema') != W.MANIFEST_SCHEMA:
        return [P + ': the completion manifest at '
                + str(path) + ' is not a readable '
                'samples-completion-manifest — the sample '
                'set cannot be consumed (docs/STAGE_RULES.md, '
                'D12)']
    errors = []

    def fail(msg):
        errors.append(P + ': ' + msg
                      + ' (docs/STAGE_RULES.md, D12)')

    out = (manifest.get('outputs') or {}).get('samples') \
        or {}
    if out.get('sha256') != deliverable.get('sha256'):
        fail('the completion manifest\'s measured samples '
             'SHA-256 does not match the deliverable block '
             '— the record must declare the exact file the '
             'build published')
    m_ep = manifest.get('episode_duration_s')
    d_ep = deliverable.get('episode_duration_s')
    if not isinstance(m_ep, (int, float)) \
            or not isinstance(d_ep, (int, float)) \
            or abs(m_ep - d_ep) > W.TOLERANCE_S:
        fail('the completion manifest\'s episode duration '
             'does not match the deliverable block')
        return errors
    cues = (manifest.get('inputs') or {}).get('cues') or {}
    spans = cues.get('spans')
    if not isinstance(spans, list) or not spans:
        fail('the completion manifest records no cue '
             'spans — the windows cannot be recomputed')
        return errors
    for err in W.validate_windows(
            manifest.get('windows'), m_ep, spans=spans):
        fail('completion manifest: ' + err)
    declared = deliverable.get('excerpts') or []
    built = manifest.get('windows') or []
    if len(declared) != len(built):
        fail('the record declares a different number of '
             'excerpt windows than the completion manifest '
             'carries')
    else:
        for i, (dec, got) in enumerate(zip(declared, built)):
            if not isinstance(dec, dict) \
                    or abs(dec.get('start_s', -1)
                           - got.get('start_s', -2)) \
                    > W.TOLERANCE_S \
                    or abs(dec.get('end_s', -1)
                           - got.get('end_s', -2)) \
                    > W.TOLERANCE_S:
                fail(f'the record\'s excerpt {i + 1} does '
                     'not match the completion manifest\'s '
                     'window — the deliverable block is '
                     'generated from the manifest, not '
                     'declared beside it')
    # The manifest's cues must be the packet's cues: when
    # the bound preflight record carries its cues hash,
    # the manifest's recorded cues hash must equal it.
    pf_rec, _pf_err = _bound_preflight(
        entry, base, 'D12', 'no preflight binding')
    if isinstance(pf_rec, dict) \
            and isinstance(pf_rec.get('cues_sha256'), str) \
            and cues.get('sha256') != pf_rec['cues_sha256']:
        fail('the completion manifest\'s cues SHA-256 '
             'does not match the cues the bound preflight '
             'record measured — the windows were computed '
             'from different cues than the packet sealed')
    return errors


def _d15_machine_errors(entry, base=None, record_path=None):
    """D15 as a machine rule (owner ruling, 2026-11-24; W2).

    For governed scene_sample entries the asset mix is read
    from the preflight record bound the same way as D6 (see
    _bound_preflight): the record carries ``asset_mix`` with
    ``text_flat_pct`` — the share of runtime a pool text page
    spends as flat backing under a non-DocPage template
    (tools/asset_mix.py). A missing binding or a missing mix
    is BLOCKED — fail closed. text_flat_pct over the 40% cap
    fails unless a valid exceptions-register row waives D15
    for this episode (see _d15_waiver_errors) — the era-bound
    story path. Grandfathered entries return [] here: D15
    does not apply to them at all.
    """
    preflight, errors = _bound_preflight(
        entry, base, 'D15',
        'the stage entry binds no preflight '
        'record, so no asset mix exists to read — D15 is a '
        'machine rule from 2026-11-24 and cannot be attested '
        '(docs/STAGE_RULES.md, D15)')
    if errors:
        return errors
    mix = preflight.get('asset_mix')
    flat = mix.get('text_flat_pct') if isinstance(mix, dict) else None
    if not isinstance(flat, (int, float)) or isinstance(flat, bool):
        return ["stage 'scene_sample' D15 is BLOCKED: "
                'the bound preflight record carries no asset_mix '
                'text_flat_pct — the mix verdict cannot be read '
                '(docs/STAGE_RULES.md, D15)']
    # v2.9 (item 12; harvest-7 audit-2 F2/F3): the stored
    # number used to be read with NO trust binding at all —
    # a fabricated record (asset_mix 5.0 on a text-flat
    # episode) passed while D6 blocked the same entry. The
    # mix is RE-DERIVED from the record's bound shotlist +
    # pool (resolved by hash in the packet, like D6's
    # inputs); unresolvable inputs are BLOCKED, a derived
    # value that disagrees with the stored one is a FAIL,
    # and the cap is judged on the DERIVED value.
    sl_sha = preflight.get('shotlist_sha256')
    pool_sha = preflight.get('pool_sha256')
    sl_file = _find_packet_file_by_hash(base, sl_sha) \
        if isinstance(sl_sha, str) else None
    pool_file = _find_packet_file_by_hash(base, pool_sha) \
        if isinstance(pool_sha, str) else None
    if sl_file is None or pool_file is None:
        return ["stage 'scene_sample' D15 is BLOCKED: "
                "the bound preflight record's declared inputs "
                '(shotlist / pool) cannot be resolved in the '
                'packet by hash — the asset mix cannot be '
                're-derived (v2.9, harvest-7 audit-2 F2/F3)']
    try:
        sys.path.insert(0, str(_frozen_tools_dir()))
        import asset_mix as _am
        derived = _am.compute_mix(
            json.loads(sl_file.read_text(encoding='utf-8')),
            json.loads(pool_file.read_text(encoding='utf-8')))
        dflat = (derived.get('asset_mix') or {}).get(
            'text_flat_pct')
    except Exception as exc:  # fail closed, named
        return ["stage 'scene_sample' D15 is BLOCKED: "
                'asset-mix re-derivation could not run ('
                + type(exc).__name__ + ': ' + str(exc)[:120]
                + ') (v2.9, harvest-7 audit-2 F2)']
    if not isinstance(dflat, (int, float)) \
            or isinstance(dflat, bool):
        return ["stage 'scene_sample' D15 is BLOCKED: "
                'asset-mix re-derivation produced no '
                'text_flat_pct (v2.9, harvest-7 audit-2 F2)']
    if abs(float(dflat) - float(flat)) > 0.011:
        return ["stage 'scene_sample' D15: the bound "
                'preflight asset_mix text_flat_pct '
                + str(flat) + ' disagrees with the value '
                're-derived from the bound shotlist + pool ('
                + str(dflat) + ') — the stored mix is not '
                'evidence (v2.9, harvest-7 audit-2 F2)']
    flat = float(dflat)
    if flat <= D15_FLAT_CAP_PCT:
        return []
    waiver = _d15_waiver_errors(entry, record_path=record_path)
    if not waiver:
        return []
    return ["stage 'scene_sample' D15: text-page flat backing is "
            + ('%g' % flat) + '% of runtime in the bound preflight '
            'asset_mix, over the 40% cap, and no valid '
            'exceptions-register row waives D15 for this episode: '
            + '; '.join(waiver) + ' (docs/STAGE_RULES.md, D15)']


def _preflight_kind(preflight):
    """The DERIVED kind of a bound gate record (v2.11, Class
    A1, item 12): 'samples' for a samples-package record,
    'full' for a record carrying the preflight structure, and
    'unknown' for anything else. The declared kind is never
    trusted on its own — a samples record is recognised by
    its samples-package kind field, a preflight record by
    the structure only still_preflight writes."""
    if not isinstance(preflight, dict):
        return 'unknown'
    # H11 (Batch 15): the samples kind derives from the
    # record's verified STRUCTURE — the packager's
    # derived_kind witness or its five-hash envelope —
    # never from the declared `kind` field alone: a
    # samples record with `kind` deleted still derives
    # 'samples' and is refused at a full_render seal.
    if preflight.get('kind') == 'samples-package' \
            or preflight.get('derived_kind') == 'SAMPLES':
        return 'samples'
    _env = ('shotlist_sha256', 'pool_sha256', 'cues_sha256',
            'manifest_sha256', 'pack_sha256')
    if sum(1 for k in _env
           if isinstance(preflight.get(k), str)) >= 4 \
            and 'preflight_record' in preflight:
        return 'samples'
    if isinstance(preflight.get('window_gates'), dict) \
            or isinstance(preflight.get('shotlist_sha256'), str):
        return 'full'
    return 'unknown'


def _packet_file_by_self_hash(base, want):
    """The packet file whose parsed record_sha256 equals
    `want` (the preflight record's self-hash), or None. The
    search is by content, never by name (the C-RT04 pattern);
    files too large to be a gate record are skipped."""
    if base is None or not isinstance(want, str):
        return None
    try:
        candidates = sorted(p for p in Path(base).rglob('*')
                            if p.is_file())
    except OSError:
        return None
    for p in candidates:
        try:
            if p.stat().st_size > 8 * 1024 * 1024:
                continue
            data = json.loads(p.read_text(encoding='utf-8'),
                              object_pairs_hook=_no_dup_keys)
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) \
                and data.get('record_sha256') == want \
                and _preflight_self_hash_ok(data):
            # H11 (Batch 15): the declared self-hash is
            # RECOMPUTED — a packet file whose content was
            # edited under its recorded record_sha256 is
            # not a match, however it is labelled.
            return data
    return None


def _resolve_full_render_preflight(entry, base):
    """(preflight, errors): the ONE full-render preflight
    resolver, shared by the verifier
    (_full_render_preflight_errors) and the evidence
    producer in record_stage (CR PR #8 review
    6429625073: the producer used _bound_preflight, which
    does not support the artifact's
    inputs.preflight_record_sha256 binding, so a caller
    using that supported form skipped measurement and
    the verifier then rejected the entry for the missing
    rendered_hold_full).

    The binding resolves, in order: (1) the entry's
    `preflight` {artifact, sha256}; (2) an
    artifact-internal `preflight_record` / `preflight`
    binding (the _bound_preflight fallback pattern);
    (3) the artifact's `inputs.preflight_record_sha256`
    — the packet file carrying that record self-hash
    (E10's shipped shape). Missing or unresolvable
    returns the refusal errors, never a silent None."""
    P = "stage 'full_render'"
    if base is None or not isinstance(entry, dict):
        return None, [P + ' is BLOCKED: no packet base or '
                      'entry to resolve a preflight '
                      'binding from (v2.11, Class A1, '
                      'item 12)']
    artifact_data = None
    rel = entry.get('artifact')
    if isinstance(rel, str):
        try:
            artifact_data = json.loads(
                _artifact_path(base, rel).read_text(
                    encoding='utf-8'))
        except (OSError, ValueError):
            artifact_data = None
    binding = entry.get('preflight')
    if not isinstance(binding, dict) \
            and isinstance(artifact_data, dict):
        for key in ('preflight_record', 'preflight'):
            if isinstance(artifact_data.get(key), dict):
                binding = artifact_data[key]
                break
    preflight = None
    if isinstance(binding, dict):
        ref = (binding.get('artifact') or binding.get('file')
               or binding.get('ref'))
        want = binding.get('sha256')
        resolved = _resolve_triage(base, ref) \
            if isinstance(ref, str) else None
        if resolved is None or not isinstance(want, str):
            return None, [P + ': the bound preflight record does '
                    'not resolve to an existing packet file '
                    'with a recorded hash (v2.11, Class A1, '
                    'item 12)']
        if _digest(resolved.read_bytes()) != want:
            return None, [P + ': the preflight record at ' + ref
                    + ' has changed since it was bound '
                    '(SHA-256 mismatch) (v2.11, Class A1, '
                    'item 12)']
        try:
            preflight = json.loads(
                resolved.read_text(encoding='utf-8'),
                object_pairs_hook=_no_dup_keys)
        except ValueError:
            return None, [P + ': the bound preflight record at '
                    + ref + ' is not readable JSON (v2.11, '
                    'Class A1, item 12)']
    elif isinstance(artifact_data, dict):
        inputs = artifact_data.get('inputs')
        named = inputs.get('preflight_record_sha256') \
            if isinstance(inputs, dict) else None
        if isinstance(named, str):
            preflight = _packet_file_by_self_hash(base, named)
            if preflight is None:
                return None, [P + ': the full-render artifact names '
                        'preflight_record_sha256 '
                        + named[:12] + '… but no packet file '
                        'carries that record self-hash — the '
                        'binding does not derive (v2.11, '
                        'Class A1, item 12)']
    if preflight is None:
        return None, [P + ' is BLOCKED: a governed full_render '
                'entry must bind its preflight record '
                'derivably — on the entry, inside the '
                'artifact, or by the artifact\'s '
                'inputs.preflight_record_sha256 — and none '
                'of the three derivations resolves (v2.11, '
                'Class A1, item 12)']
    return preflight, []


def _full_render_preflight_errors(record, entry, base,
                                  already_sealed=False):
    """The governed full_render preflight binding, DERIVED
    (v2.11, Class A1, item 12): resolve through
    _resolve_full_render_preflight (the same resolver
    the producer measures from); a bound record whose
    DERIVED kind is samples → refuse; the narration
    re-derivation (A1b) runs on the resolved record
    exactly as at scene_sample."""
    if base is None:
        return []
    P = "stage 'full_render'"
    preflight, errors = _resolve_full_render_preflight(
        entry, base)
    if errors:
        return errors
    kind = _preflight_kind(preflight)
    if kind == 'samples':
        return [P + ': the bound gate record derives as a '
                'samples record — a samples-kind record '
                'bound at a full_render seal is refused '
                '(v2.11, Class A1, item 12)']
    if kind != 'full':
        return [_check_runner().incomplete_marker(
            P + ': the bound gate record\'s kind could not '
            'be derived — it carries neither the preflight '
            'structure nor a samples kind (v2.11, Class A1, '
            'item 12)')]
    verdict = _narration_verdict(
        preflight, _locked_narration_sha(record, base))
    if verdict == 'unbound':
        return [P + ' is BLOCKED: the bound preflight '
                'record is receipt-era (by its content) but '
                'carries no narration_sha256 — the narration '
                'its samples were gated on is unbound '
                '(v2.11, Class A1, item 11)']
    if verdict == 'mismatch':
        return [P + ': the preflight record\'s '
                'narration_sha256 does not match the locked '
                'narration recomputed at seal time '
                '(v2.11, Class A1, item 11)']
    # Verification round 2, item 10: the full_render seal
    # requires the audio-denylist scan's PASS verdict over
    # the packet's audio, read from the bound preflight
    # record's layers, for every open entry (era deletion
    # family 4: no audio-seal era). A FAIL refuses
    # outright; NO_AUDIO or a missing layer is INCOMPLETE
    # (absence is never a pass), never a silent skip.
    layers = preflight.get('layers')
    audio_state = layers.get('audio_denylist') \
        if isinstance(layers, dict) else None
    if audio_state == 'FAIL':
        return [P + ': the bound preflight record\'s '
                'audio-denylist layer reports FAIL — '
                'a banned audio form is among the '
                'episode\'s audio assets (verification '
                'round 2, item 10)']
    if audio_state != 'PASS':
        return [_check_runner().incomplete_marker(
            P + ': the full_render seal requires the '
            'audio-denylist scan\'s PASS verdict over '
            'the packet\'s audio — the bound '
            'preflight record\'s audio layer reports '
            + repr(audio_state) + ', not PASS '
            '(verification round 2, item 10)')]
    # D6 complete coverage (CR PR #8 6f5): the sample
    # gate judges only the texts inside the D12
    # excerpts; the full_render gate judges EVERY
    # checked text against the full film's frames.
    # record_stage produces rendered_hold_full by frame
    # measurement before this gate runs; the section is
    # verified here by re-measuring the film bytes —
    # declared endpoints alone prove nothing, and a
    # missing section is INCOMPLETE, never a pass.
    gates = preflight.get('window_gates')
    hold = gates.get('text_hold') \
        if isinstance(gates, dict) else None
    status = str(hold.get('status')).upper() \
        if isinstance(hold, dict) else None
    if status == 'NOT_APPLICABLE':
        # NOT_APPLICABLE is a derived verdict, never a
        # self-declaration (CR PR #8 review 6429625073):
        # a record claiming it with checked=1 returned
        # success without deriving any subject or
        # measuring any media. Accept it only when the
        # bound inputs derive NO text subjects at all.
        subjects, problem = _d6_subjects(preflight, base)
        if problem is not None:
            return [_check_runner().incomplete_marker(
                P + ' D6: text_hold claims '
                'NOT_APPLICABLE but the checked texts '
                'cannot be derived from the bound '
                'inputs — ' + problem + ' '
                '(docs/STAGE_RULES.md, D6)')]
        if subjects:
            return [_check_runner().incomplete_marker(
                P + ' D6: text_hold claims '
                'NOT_APPLICABLE but the bound inputs '
                'derive ' + str(len(subjects)) + ' '
                'checked text(s) — complete rendered '
                'hold coverage against the full film '
                'is required (docs/STAGE_RULES.md, '
                'D6)')]
        return []
    if status != 'PASS':
        return [_check_runner().incomplete_marker(
            P + ' D6: the bound preflight record carries '
            'no text_hold PASS, so complete rendered '
            'hold coverage against the full film cannot '
            'be verified (docs/STAGE_RULES.md, D6)')]
    checked = hold.get('checked')
    if not isinstance(checked, int) \
            or isinstance(checked, bool) or checked <= 0:
        return [_check_runner().incomplete_marker(
            P + ' D6: text_hold PASS measured no texts '
            '(checked=' + repr(checked) + ') — complete '
            'rendered hold coverage cannot be verified '
            '(docs/STAGE_RULES.md, D6)')]
    rh = entry.get('rendered_hold_full')
    if rh is None:
        rh = preflight.get('rendered_hold_full')
    if rh is None and already_sealed \
            and isinstance(record, dict) \
            and record.get('episode') == 'e21-petrodollar' \
            and _e21_exempt_entry(
                'full_render', entry, base):
        # The exact sealed E21 packet (CR PR #8 review
        # 6429625073): its full-render entry predates
        # rendered_hold_full exactly as its scene_sample
        # entry predates rendered_hold, bound to the
        # same preflight digest. The exemption binds the
        # exact unchanged entry, not the mutable
        # whole-record digest, so recording final_package
        # preserves it (review 6430044715); a new or
        # changed entry faces the requirement in full.
        return []
    problem = _verify_rendered_hold(
        rh, entry, base, preflight, 'full')
    if problem is not None:
        return [_check_runner().incomplete_marker(
            P + ' D6: complete rendered hold coverage '
            'against the full film is not proven — '
            + problem + ' (docs/STAGE_RULES.md, D6)')]
    return []


def _record_commit(repo_root, record_path):
    """HARDENING fixes 14/15 — the git commit the record
    was sealed under: the last commit that touched the
    episode record file. The seal resolves the checker
    and the roster FROM this commit, not from current
    disk state, so a checker or roster edited after the
    seal cannot retro-bless (or retro-condemn) a release.
    None when the record is not in a git worktree (the
    callers then fall back to disk state, the fix-3/5
    behaviour — the non-git path)."""
    if record_path is None:
        return None
    try:
        rel = Path(record_path).resolve().relative_to(
            Path(repo_root).resolve()).as_posix()
        r = subprocess.run(
            ['git', '-C', str(repo_root), 'log', '-1',
             '--format=%H', '--', rel],
            capture_output=True, text=True, timeout=30)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return None


def _git_blob(repo_root, commit, rel):
    """The bytes of ``rel`` at ``commit``, or None."""
    if commit is None:
        return None
    try:
        r = subprocess.run(
            ['git', '-C', str(repo_root), 'show',
             f'{commit}:{rel}'],
            capture_output=True, timeout=30)
        if r.returncode == 0:
            return r.stdout
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def _tools_rel(name):
    """A frozen tool file's path relative to its repo
    root (the path its blob carries in git history)."""
    p = _frozen_tools_dir() / name
    return p.relative_to(p.parents[3]).as_posix()


def _class_binding_errors(run_doc, entry, release):
    """Programme item (b) — a release carrying a class_key
    claims membership of a gate_outcomes class; the claim
    stands only when the record's own class table
    (``gate_outcome_classes``, written by the apply tool
    at landing) holds the class, the class's hash
    recomputes from the release's own defining fields,
    and the table entry names this check and this
    release's register id. A class_key with no matching
    table entry — or a hash that does not recompute — is
    a release wearing a class it does not belong to."""
    adj = _adjudication()
    P = "stage 'full_render'"
    name = str(entry.get('gate')) + ':' \
        + str(entry.get('check_id'))
    errors = []
    ckey = release.get('class_key')
    covers = release.get('class_covers')
    if not isinstance(covers, list) \
            or entry.get('check_id') not in covers:
        errors.append(
            P + ': released entry ' + name + ' carries '
            'class_key ' + str(ckey) + ' but its '
            'class_covers does not name this check — the '
            'class membership is not bound (programme '
            'item (b))')
    if release.get('class_sha256') != adj.class_sha256(
            release):
        errors.append(
            P + ': released entry ' + name + ': the '
            'class hash does not recompute from the '
            'release\'s own class fields — the class '
            'definition was edited after landing '
            '(programme item (b))')
    table = run_doc.get('gate_outcome_classes')
    match = None
    if isinstance(table, list):
        for row in table:
            if isinstance(row, dict) \
                    and row.get('class_key') == ckey:
                match = row
                break
    if match is None:
        errors.append(
            P + ': released entry ' + name + ' carries '
            'class_key ' + str(ckey) + ' but the record '
            'holds no gate_outcome_classes entry for it — '
            'the class is not the source of this release '
            '(programme item (b))')
    else:
        if match.get('class_sha256') \
                != release.get('class_sha256'):
            errors.append(
                P + ': released entry ' + name + ': the '
                'record\'s class entry hash differs from '
                'the release\'s class hash (programme '
                'item (b))')
        if match.get('gate') != release.get('gate') \
                or match.get('metric') \
                != adj.metric_of(entry.get('check_id')):
            errors.append(
                P + ': released entry ' + name + ': the '
                'record\'s class entry names a different '
                'gate/metric than this release (programme '
                'item (b))')
        if entry.get('check_id') not in (
                match.get('covers') or []):
            errors.append(
                P + ': released entry ' + name + ' is not '
                'in its class\'s recorded cover set '
                '(programme item (b))')
        if release.get('register_id') not in (
                match.get('register_ids') or []):
            errors.append(
                P + ': released entry ' + name + ': its '
                'register_id is not among the class\'s '
                'recorded register ids (programme item '
                '(b))')
        if match.get('root_cause') \
                != release.get('root_cause'):
            errors.append(
                P + ': released entry ' + name + ': the '
                'record\'s class entry states a different '
                'root cause than the release (programme '
                'item (b))')
    return errors


def _released_outcome_errors(run_doc, base, want, entry,
                               record_path, run_sha256=None):
    """The named-FAIL adjudication validation (v2.12
    item 6 remainder; شورا synthesis item 6).

    A run-record entry whose outcome is
    ``released_by_ruling`` is not a PASS and not a
    blocking outcome — it is a claim, and every part of
    the claim is verified here, at seal time, against
    the live files:

    * the original FAIL stays visible
      (``original_outcome`` == 'FAIL'; the detail line is
      the recorder's own and is never rewritten);
    * the bound release object names THIS entry's check
      (releasing X must not release Y) and validates
      through the shared adjudication module against
      the deliverable hash this record seals — checker
      version binding, shot, root cause, complete
      sign-off (every seated voice + the owner), and
      the apply-time bindings (register id, and the
      checker-defect ticket for a controlled metric);
    * every bound evidence / regression file is present
      in the packet BY HASH;
    * the register row the release auto-entered stands
      for this record, this stage and the entry's date
      (_applicable_rows, the one authority);
    * a bound checker-defect ticket resolves by hash to
      the ticket it names;
    * and no checker-defect ticket from ANOTHER episode
      is still open — adjudicating a controlled check
      owes its fix before the next episode seals
      (synthesis item 6). This episode's own open ticket
      does not block its own seal.

    HARDENING (2026-12-03, red-team constructions 1–5;
    adjudication.py carries the shared rules): the seal
    additionally re-reads the canonical checker file and
    compares its hash with the release's binding (fix 3);
    refuses evidence naming the film or the run record
    by hash and requires a checker-produced evidence
    artifact (fix 4); verifies the regression case as a
    named repo test (fix 4); checks the register row's
    owner against the council roster (fix 5); recomputes
    the FAIL detail's hash (fix 10); requires a non-open
    ticket to carry a hash-linked fix binding (fix 7);
    and treats a legacy ADJUDICATED entry as a claim of
    exactly the same kind — it stands only with a bound
    release passing this same validation, otherwise it
    blocks (fix 8; the legacy check_render
    --adjudications outcome no longer seals on its own).
    """
    errors = []
    adj = _adjudication()
    P = "stage 'full_render'"
    entry_date = _applicability_date(entry)
    this_relpath = _record_relpath(record_path)
    repo_root = _register_path().resolve().parents[1]
    # HARDENING fixes 14/15 — the checker hash and the
    # council roster are resolved from the record's git
    # commit when history exists: the release must bind
    # the checker AS OF the seal, judged by the roster AS
    # OF the seal — current disk state is the fallback
    # only where no git history resolves.
    commit = _record_commit(repo_root, record_path)
    commit_checker_sha = None
    commit_roster = None
    if commit is not None:
        blob = _git_blob(repo_root, commit,
                         _tools_rel('check_render.py'))
        if blob is not None:
            commit_checker_sha = _digest(blob)
        rblob = _git_blob(repo_root, commit,
                          _tools_rel('council_roster.json'))
        if rblob is not None:
            try:
                rdoc = json.loads(rblob)
                if isinstance(rdoc.get('seats'), list) \
                        and rdoc.get('owner'):
                    commit_roster = {
                        'seats': list(rdoc['seats']),
                        'owner': rdoc['owner']}
            except ValueError:
                commit_roster = None
    for e in run_doc.get('gate_outcomes', []):
        if not isinstance(e, dict) \
                or e.get('outcome') not in (
                    adj.RELEASED_OUTCOME, 'ADJUDICATED'):
            continue
        if e.get('outcome') == 'ADJUDICATED' \
                and not isinstance(e.get('release'), dict):
            errors.append(
                P + ': the entry ' + str(e.get('gate'))
                + ':' + str(e.get('check_id'))
                + ' carries the legacy ADJUDICATED outcome '
                'with no bound release — an ADJUDICATED '
                'entry stands only with a release that '
                'passes the hardened adjudication '
                'validation (v2.12 item 6 hardening, fix 8)')
            continue
        name = str(e.get('gate')) + ':' + str(e.get('check_id'))
        if e.get('original_outcome') != 'FAIL':
            errors.append(
                P + ': the released entry ' + name
                + ' does not preserve its original FAIL '
                '(original_outcome) — a release that hides '
                'the FAIL does not stand (v2.12 item 6)')
            continue
        release = e.get('release')
        if not isinstance(release, dict):
            errors.append(
                P + ': the released entry ' + name
                + ' carries no release object — an outcome '
                'of released_by_ruling without the bound '
                'ruling is not a release (v2.12 item 6)')
            continue
        if release.get('gate') != e.get('gate') \
                or release.get('check_id') != e.get('check_id'):
            errors.append(
                P + ': the release bound into entry ' + name
                + ' names a different check ('
                + str(release.get('gate')) + ':'
                + str(release.get('check_id'))
                + ') — releasing X must not release Y '
                '(v2.12 item 6)')
            continue
        for problem in adj.validate_release(
                release, film_sha256=want,
                require_bindings=True,
                roster=commit_roster):
            errors.append(P + ': released entry ' + name
                          + ': ' + problem
                          + ' (v2.12 item 6)')
        # Programme item (b) — a class-carrying release
        # must match the record's own class table.
        if release.get('class_key') is not None:
            errors.extend(_class_binding_errors(
                run_doc, e, release))
        # HARDENING fix 10 — the detail hash recomputed
        # from THIS entry: a detail edited after the
        # release (the record re-signed over it) breaks.
        if adj.detail_hash(e.get('detail')) \
                != release.get('detail_sha256'):
            errors.append(
                P + ': released entry ' + name
                + ' — the entry\'s detail does not hash '
                'to the release\'s detail_sha256; the '
                'words the ruling released are not the '
                'words in the record (v2.12 item 6 '
                'hardening, fix 10)')
        # HARDENING fixes 3/14 — the checker hash is
        # never trusted from the release alone: it must
        # equal the canonical checker's blob at the
        # record's commit (fix 14), or, where no git
        # history resolves, the canonical file as it
        # stands now (fix 3).
        checker_binding = release.get('checker')
        if isinstance(checker_binding, dict) \
                and e.get('gate') in adj.GATE_CHECKER:
            canon_sha = commit_checker_sha
            if canon_sha is None:
                canon = _frozen_tools_dir() \
                    / adj.GATE_CHECKER[e.get('gate')]
                try:
                    canon_sha = _digest(canon.read_bytes())
                except OSError:
                    canon_sha = None
            if canon_sha is None \
                    or checker_binding.get('sha256') \
                    != canon_sha:
                errors.append(
                    P + ': released entry ' + name
                    + ' — its checker binding does not '
                    'match the canonical checker as of '
                    'the record\'s commit (v2.12 item 6 '
                    'hardening, fixes 3/14)')
        # HARDENING fix 4 — evidence: present by hash,
        # never the film or the run record itself, and at
        # least one file the hash finds must be a
        # checker-produced artifact for the shot.
        found_checker_artifact = False
        if isinstance(release.get('evidence'), list):
            for b in release['evidence']:
                sha = b.get('sha256') \
                    if isinstance(b, dict) else None
                if not isinstance(sha, str):
                    continue
                if sha == want or (run_sha256 is not None
                                   and sha == run_sha256):
                    errors.append(
                        P + ': released entry ' + name
                        + ' binds the film or the run '
                        'record itself as evidence — a '
                        'check\'s evidence is the '
                        'checker\'s own artifacts (v2.12 '
                        'item 6 hardening, fix 4)')
                    continue
                found = _find_packet_file_by_hash(base, sha)
                if found is None:
                    errors.append(
                        P + ': released entry ' + name
                        + ' binds a file (sha256 '
                        + sha[:12]
                        + '…) that is not present in the '
                        'packet by hash (v2.12 item 6)')
                elif adj.is_checker_artifact_name(
                        found.name,
                        release.get('shot_id')):
                    found_checker_artifact = True
        if isinstance(release.get('evidence'), list) \
                and release['evidence'] \
                and not found_checker_artifact:
            errors.append(
                P + ': released entry ' + name
                + ' — no evidence file in the packet is '
                'a checker-produced artifact for this '
                'check (v2.12 item 6 hardening, fix 4)')
        # HARDENING fix 4 — the regression case verified
        # as a named test in the repo's suite.
        for problem in adj.verify_regression_case(
                release, repo_root):
            errors.append(P + ': released entry ' + name
                          + ': ' + problem
                          + ' (v2.12 item 6 hardening, fix 4)')
        rid = release.get('register_id')
        if isinstance(rid, str) and rid:
            _row, problems, reg_errors = _applicable_rows(
                rid, name, record_path, 'full_render',
                entry_date)
            for problem in reg_errors:
                errors.append(P + ': ' + problem)
            if problems:
                errors.append(
                    P + ': released entry ' + name
                    + ' — its exceptions-register row '
                    + rid + ' does not stand for this '
                    'record (' + ', '.join(problems)
                    + ') (v2.12 item 6)')
            # HARDENING fixes 5/15 — the row's owner is
            # the council roster's owner seat, the roster
            # read as of the record's commit when history
            # resolves.
            roster_owner = commit_roster['owner'] \
                if commit_roster else adj.roster_owner()
            if _row is not None \
                    and _row.get('owner') != roster_owner:
                errors.append(
                    P + ': released entry ' + name
                    + ' — its exceptions-register row '
                    + rid + ' names owner '
                    + repr(_row.get('owner'))
                    + ', not the council roster\'s owner '
                    'seat (v2.12 item 6 hardening, fix 5)')
        ticket = release.get('checker_defect_ticket')
        if isinstance(ticket, dict):
            root = _register_path().resolve().parents[1]
            tdoc = None
            try:
                raw = (root / str(
                    ticket.get('artifact', ''))).read_bytes()
                if _digest(raw) == ticket.get('sha256'):
                    tdoc = json.loads(raw)
            except (OSError, ValueError):
                tdoc = None
            if not isinstance(tdoc, dict) \
                    or tdoc.get('id') != ticket.get('id') \
                    or tdoc.get('check') != name:
                errors.append(
                    P + ': released entry ' + name
                    + ' — its checker-defect ticket binding '
                    'does not resolve to the ticket it '
                    'names (v2.12 item 6)')
    ticket_dir = (_register_path().resolve().parent
                  / 'ledger' / 'checker-defects')
    if ticket_dir.is_dir():
        for tpath in sorted(ticket_dir.glob('*.json')):
            try:
                tdoc = json.loads(tpath.read_bytes())
            except (OSError, ValueError):
                errors.append(
                    P + ': the checker-defect ticket '
                    + tpath.name + ' is unreadable — an '
                    'unverifiable ticket cannot prove its '
                    'fix landed (v2.12 item 6)')
                continue
            if isinstance(tdoc, dict) \
                    and tdoc.get('status') == 'open' \
                    and tdoc.get('episode_record') \
                    != this_relpath:
                errors.append(
                    P + ': checker-defect ticket '
                    + str(tdoc.get('id')) + ' ('
                    + str(tdoc.get('check'))
                    + ', opened for '
                    + str(tdoc.get('episode_record'))
                    + ') is still open — its fix must land '
                    'before the next episode seals '
                    '(v2.12 item 6)')
            elif isinstance(tdoc, dict) \
                    and tdoc.get('status') != 'open':
                # HARDENING fixes 7/16 — a non-open ticket
                # must PROVE its fix, and the proof is a
                # named regression test in the suite: a
                # bare status flip (construction 4b) or a
                # binding to an unrelated file/commit
                # closes nothing. CI running the suite
                # green is the test's execution proof.
                fix_problems = adj.verify_ticket_fix(
                    tdoc, repo_root)
                if fix_problems:
                    errors.append(
                        P + ': checker-defect ticket '
                        + str(tdoc.get('id'))
                        + ' is marked '
                        + repr(tdoc.get('status'))
                        + ' but its closure does not stand '
                        '(' + '; '.join(fix_problems)
                        + ') — a status flip without a '
                        'named regression test closes '
                        'nothing (v2.12 item 6 hardening, '
                        'fixes 7/16)')
    return errors


def _final_gates_binding_errors(entry, base, record_path=None,
                               already_sealed=False):
    """The final_gates verdict binding for full_render
    entries (Batch 15, item A; Batch 16, Class S:
    verify-a A3, verify-c C10, verify-d D1).

    Batch 15 read the verdict from a TYPED final_gates
    section inside the full-render record itself
    ({verdict: PASS, file_sha256}) — a claim the record
    made about a gate that may never have run, gated
    by a seal date the same file's author could
    backdate. Both freedoms are removed:

    * The verdict is read ONLY from the machine run
      record (render_chunks' record, gate_outcomes
      entry final_gates:final) that the full-render
      record binds by {artifact, sha256}. That entry
      carries the gate's outcome as a structured
      field, the file hash the gate itself printed,
      and the spec hash — the seal compares fields,
      never prose. A typed final_gates section in the
      record binds NOTHING by itself.
    * Applicability is unconditional (era deletion
      family 4): every open full_render entry binds
      the machine run record; a typed/prose final_gates
      section binds nothing.

    Batch 17 (B17-1) adds, in order: the run record's
    HMAC signature is verified FIRST (شورا Q1: the
    signature attests authorship by a key holder; an
    absent key, an absent signature, or a mismatch is
    a refusal with no unkeyed fallback); the record
    must carry the recorder's structure
    (_run_record_errors); the gate_outcomes must be
    COMPLETE for sealing — exactly one final_gates:
    final entry and no sibling outcome in a blocking
    state (an omitted or failed sibling gate cannot
    hide behind the one PASS); the deliverable hash
    must be a real hash naming a file present in the
    packet; the entry's spec_sha256 must EQUAL the
    in-force spec's hash (a value compare, not the
    Batch 16 presence check — deleting the field, or
    a gate run against an edited spec, refuses); and
    when the entry binds the preflight record the
    render consumed (preflight_sha256, Hark seed
    r3v), that record's own declared FAIL verdicts
    refuse the seal.

    Receipt binding (audit fix, 2026-12-16): when the
    entry binds the gate's machine receipt
    (receipt_sha256 + checker_sha256, written by
    render_chunks from final_gates --receipt-out), the
    receipt file must be present in the packet hashing
    to the bound value, its checker hashes must equal
    the entry's and the canonical checker files'
    (final_gates / counter_film_check /
    unexpected_text_scan), and its exit code, film and
    spec hashes and blocking verdicts must agree with
    the PASS being sealed — a tampered, swapped or
    deleted receipt refuses. Old records binding no
    receipt keep sealing exactly as before (backward
    compatibility); a partial binding (one of the two
    fields without the other) is new-format damage and
    refuses. For an already-sealed entry the checker
    hashes bound at seal time stand (still required to
    be real hashes matching the receipt), on the same
    boundary as the spec and check_render identity
    above; the receipt's presence and hash are
    substance and are checked either way."""
    if not isinstance(entry, dict) or base is None:
        return []
    P = "stage 'full_render'"
    rel = entry.get('artifact')
    doc = None
    if isinstance(rel, str):
        try:
            doc = json.loads(_artifact_path(
                base, rel).read_text(encoding='utf-8'))
        except (OSError, ValueError):
            doc = None
    if not isinstance(doc, dict):
        return [P + ': the bound full-render record '
                'is not readable, so no final_gates '
                'verdict can bind to it (v2.11 '
                'Batch 15, item A)']
    deliverable = doc.get('deliverable')
    want = deliverable.get('sha256') \
        if isinstance(deliverable, dict) else None
    if not isinstance(want, str):
        box = doc.get('box_master')
        want = box.get('sha256') \
            if isinstance(box, dict) else None
    if not isinstance(want, str):
        return [P + ': the bound full-render record '
                'names no deliverable hash (deliverable '
                'or box_master), so no final_gates '
                'verdict can bind to it (v2.11 Batch 16, '
                'Class S)']
    binding = doc.get('run_record')
    if not isinstance(binding, dict) \
            or not isinstance(binding.get('artifact'), str) \
            or not isinstance(binding.get('sha256'), str):
        return [P + ': the bound full-render record '
                'binds no machine run record '
                '(run_record: {artifact, sha256}) — the '
                'final_gates verdict is read from the '
                'run record render_chunks wrote, never '
                'from a verdict typed into this record '
                '(v2.11 Batch 16, Class S, A3/C10/D1)']
    run_doc = None
    try:
        run_path = _artifact_path(base,
                                  binding['artifact'])
        run_raw = run_path.read_bytes()
        if _digest(run_raw) == binding['sha256']:
            run_doc = json.loads(run_raw)
    except (OSError, ValueError):
        run_doc = None
    if not isinstance(run_doc, dict):
        return [P + ': the bound run record ('
                + binding['artifact'] + ') is missing, '
                'unreadable, or does not hash to the '
                'bound sha256 — the final_gates verdict '
                'cannot bind (v2.11 Batch 16, Class S)']
    # Batch 17 (B17-1e): the signature is verified
    # FIRST, before any content is read from the record.
    # The signature attests authorship only; the content
    # checks below still judge what the record says.
    ok, why = _seal_key().verify_record(run_doc)
    if not ok:
        return [P + ': the bound run record fails seal '
                'signature verification — ' + str(why)
                + ' (v2.11 Batch 17, B17-1)']
    shape_errors = _run_record_errors(run_doc)
    if shape_errors:
        return [P + ': ' + e for e in shape_errors]
    matches = [e for e in run_doc.get('gate_outcomes', [])
               if isinstance(e, dict)
               and e.get('gate') == 'final_gates'
               and e.get('check_id') == 'final_gates:final']
    if len(matches) != 1:
        return [P + ': the bound run record carries '
                + str(len(matches)) + ' final_gates:final '
                'outcome entries, not exactly one — the '
                'verdict cannot bind (v2.11 Batch 16, '
                'Class S)']
    fg = matches[0]
    # Batch 17 (B17-1b): completeness — no sibling gate
    # outcome may sit in a blocking state behind the one
    # PASS. The mandatory set beyond final_gates:final
    # is invocation-dependent in the recorder's design
    # (check_render runs only with segments, the clean
    # comparison only when due), so completeness is
    # exactly-one-final plus no non-PASS sibling; a
    # sibling the recorder ran and reported FAIL /
    # BLOCKED / ERROR / INCOMPLETE / NOT_RUN refuses.
    blocking = [e for e in run_doc['gate_outcomes']
                if e is not fg
                and e.get('outcome')
                in _RUN_BLOCKING_OUTCOMES]
    if blocking:
        named = ', '.join(
            str(e.get('gate')) + ':' + str(e.get('check_id'))
            + '=' + str(e.get('outcome')) for e in blocking)
        return [P + ': the bound run record carries '
                'non-PASS gate outcomes beside the '
                'final_gates PASS (' + named + ') — the '
                'run the verdict travels with is not clean '
                '(v2.11 Batch 17, B17-1)']
    if fg.get('outcome') != 'PASS':
        return [P + ': the run record\'s final_gates '
                'outcome is ' + repr(fg.get('outcome'))
                + ', not PASS — the deliverable gate\'s '
                'verdict travels with the seal (v2.11 '
                'Batch 15, item A)']
    # Batch 17 (B17-1c): the deliverable hash must be a
    # real hash naming a file present in the packet —
    # the Batch 16 code compared two strings a single
    # hand could type consistently (Hark S-F5 /
    # DuckA-F5's empty-string shape included).
    if not re.fullmatch(r'[0-9a-f]{64}', want) \
            or _find_packet_file_by_hash(base, want) \
            is None:
        return [P + ': the deliverable hash this record '
                'names (' + want[:12] + '…) is not a '
                'SHA-256 naming a file present in the '
                'packet — the verdict binds a deliverable '
                'that must exist (v2.11 Batch 17, B17-1)']
    if fg.get('file_sha256') != want:
        return [P + ': the run record\'s final_gates '
                'PASS is for file hash '
                + str(fg.get('file_sha256'))[:12] + '…, '
                'not the deliverable this record names ('
                + want[:12] + '…) — the verdict must bind '
                'the exact final.mp4 (v2.11 Batch 16, '
                'Class S)']
    # Batch 17 (B17-1c; Hark S-F6): the spec binding is
    # a VALUE compare against the in-force spec — the
    # Batch 16 presence check let any non-empty string
    # (and a deleted field beside an edited spec) pass.
    in_force_spec = _in_force_spec_sha256()
    if already_sealed:
        # Already-sealed entry (verification round-2
        # Batch 1): the spec identity bound at seal
        # time stands; a later spec edit does not
        # retro-block the sealed full_render. The
        # binding must still be a real hash — absence
        # is not excused.
        spec_ok = isinstance(fg.get('spec_sha256'), str) \
            and re.fullmatch(r'[0-9a-f]{64}',
                             fg['spec_sha256']) is not None
    else:
        spec_ok = in_force_spec is not None \
            and fg.get('spec_sha256') == in_force_spec
    if not spec_ok:
        return [P + ': the run record\'s final_gates '
                'entry names spec_sha256 '
                + str(fg.get('spec_sha256'))[:12] + '…, '
                'not the in-force deliverable spec ('
                + str(in_force_spec)[:12] + '…) — the gate '
                'must have judged against the spec in '
                'force (v2.11 Batch 17, B17-1)']
    # HARDENING fix 9 (red-team construction 2): the seal
    # requires that check_render RAN — a check_render gate
    # entry must exist, and the driver-bound checker
    # identity entry (check_render:checker) must name the
    # canonical checker file's hash as it stands now and
    # the film hash this record seals. A record with no
    # check_render entry (a render invoked without
    # --shotlist/--manifest), or with stub-shaped PASS
    # entries and no identity binding, does not seal.
    cr_entries = [e for e in run_doc['gate_outcomes']
                  if isinstance(e, dict)
                  and e.get('gate') == 'check_render']
    if not cr_entries:
        return [P + ': the bound run record carries no '
                'check_render gate entry — a full_render '
                'seal requires check_render to have run '
                '(v2.12 item 6 hardening, fix 9)']
    identity = [e for e in cr_entries
                if e.get('check_id') == 'check_render:checker']
    if len(identity) != 1:
        return [P + ': the bound run record carries '
                + str(len(identity)) + ' check_render '
                'checker-identity entries, not exactly one '
                '— the checker that ran is not bound '
                '(v2.12 item 6 hardening, fix 9)']
    canon_checker_sha = None
    try:
        canon_checker_sha = _digest(
            (_frozen_tools_dir()
             / 'check_render.py').read_bytes())
    except OSError:
        canon_checker_sha = None
    if already_sealed:
        # Same already-sealed boundary for the checker
        # identity: bound at seal time, still required
        # to be a real hash, not re-judged against
        # check_render.py as edited since.
        checker_ok = isinstance(
            identity[0].get('checker_sha256'), str) \
            and re.fullmatch(
                r'[0-9a-f]{64}',
                identity[0]['checker_sha256']) is not None
    else:
        checker_ok = canon_checker_sha is not None \
            and identity[0].get('checker_sha256') \
            == canon_checker_sha
    if not checker_ok:
        return [P + ': the run record\'s checker-identity '
                'entry does not bind the canonical '
                'check_render.py as it stands now '
                '(v2.12 item 6 hardening, fix 9)']
    if identity[0].get('film_sha256') != want:
        return [P + ': the run record\'s checker-identity '
                'entry binds film hash '
                + str(identity[0].get('film_sha256'))[:12]
                + '…, not the deliverable this record '
                'names (' + want[:12] + '…) — check_render '
                'must have judged this film (v2.12 item 6 '
                'hardening, fix 9)']
    # HARDENING fix 12 — the band-off reference map is
    # hash-bound in the identity entry: the map the
    # checker consumed must be the map in the packet. A
    # swapped map (different bytes than the bound hash)
    # fails the by-hash lookup; and any highlight verdict
    # in the record requires a bound, resolvable map —
    # without one the verdict was judged against an
    # unverifiable reference.
    bo_sha = identity[0].get('band_off_sha256')
    has_highlight = any(
        isinstance(e, dict)
        and e.get('gate') == 'check_render'
        and isinstance(e.get('check_id'), str)
        and e['check_id'].rsplit(':', 1)[-1] == 'highlight'
        for e in run_doc['gate_outcomes'])
    if bo_sha is not None:
        if not isinstance(bo_sha, str) \
                or _find_packet_file_by_hash(base, bo_sha) \
                is None:
            return [P + ': the checker-identity entry '
                    'binds a band-off reference map ('
                    + str(bo_sha)[:12] + '…) that is not '
                    'present in the packet by hash — the '
                    'map the checker used is not the map '
                    'in the packet (v2.12 item 6 '
                    'hardening, fix 12)']
    elif has_highlight:
        return [P + ': the run record carries highlight '
                'verdicts but its checker-identity entry '
                'binds no band-off reference map — the '
                'highlight oracle\'s reference is '
                'unverifiable (v2.12 item 6 hardening, '
                'fix 12)']
    # Batch 17 (B17-1; Hark seed r3v): when the entry
    # binds the preflight record the render consumed,
    # that record's own declared FAIL verdicts refuse
    # the seal — the scene_sample stage may have judged
    # a different, passing record.
    pf_sha = fg.get('preflight_sha256')
    if isinstance(pf_sha, str) and pf_sha:
        pf_path = _find_packet_file_by_hash(base, pf_sha)
        pf_doc = None
        if pf_path is not None:
            try:
                pf_doc = json.loads(pf_path.read_bytes())
            except ValueError:
                pf_doc = None
        if not isinstance(pf_doc, dict):
            return [P + ': the run record\'s final_gates '
                    'entry binds a preflight record ('
                    + pf_sha[:12] + '…) that is not present '
                    'and readable in the packet (v2.11 '
                    'Batch 17, B17-1)']
        pf_problems = _bound_preflight_verdict_errors(
            pf_doc)
        if pf_problems:
            return [P + ': the preflight record the '
                    'render consumed reports failure ('
                    + '; '.join(pf_problems) + ') — a FAIL '
                    'preflight cannot underlie a sealed '
                    'render (v2.11 Batch 17, B17-1; Hark '
                    'seed r3v)']
    # Receipt binding (see docstring): only when bound.
    receipt_sha = fg.get('receipt_sha256')
    entry_checker = fg.get('checker_sha256')
    if receipt_sha is not None or entry_checker is not None:
        if receipt_sha is None or entry_checker is None:
            return [P + ': the run record\'s final_gates '
                    'entry binds only one of receipt_sha256 '
                    '/ checker_sha256 — a partial receipt '
                    'binding cannot verify the gate run '
                    '(receipt binding, 2026-12-16)']
        if not isinstance(receipt_sha, str) \
                or not re.fullmatch(r'[0-9a-f]{64}',
                                    receipt_sha):
            return [P + ': the run record\'s final_gates '
                    'entry binds receipt_sha256 '
                    + str(receipt_sha)[:12] + '…, not a '
                    'SHA-256 — the gate receipt cannot '
                    'bind (receipt binding, 2026-12-16)']
        receipt_path = _find_packet_file_by_hash(
            base, receipt_sha)
        receipt_doc = None
        if receipt_path is not None:
            try:
                receipt_doc = json.loads(
                    receipt_path.read_bytes())
            except ValueError:
                receipt_doc = None
        if not isinstance(receipt_doc, dict):
            return [P + ': the run record\'s final_gates '
                    'entry binds a gate receipt ('
                    + receipt_sha[:12] + '…) that is not '
                    'present in the packet by hash and '
                    'readable as JSON — the receipt the '
                    'driver bound is missing or tampered '
                    '(receipt binding, 2026-12-16)']
        receipt_checker = receipt_doc.get('checker_sha256')
        if receipt_checker != entry_checker:
            return [P + ': the gate receipt\'s checker '
                    'hashes do not match the checker_sha256 '
                    'the run record\'s final_gates entry '
                    'binds — the receipt in the packet is '
                    'not the receipt the driver recorded '
                    '(receipt binding, 2026-12-16)']
        checker_files = {
            'final_gates': 'final_gates.py',
            'counter_film_check': 'counter_film_check.py',
            'unexpected_text_scan':
                'unexpected_text_scan.py'}
        if not isinstance(receipt_checker, dict) \
                or set(receipt_checker) != set(checker_files) \
                or any(not isinstance(v, str)
                       or not re.fullmatch(r'[0-9a-f]{64}', v)
                       for v in receipt_checker.values()):
            return [P + ': the gate receipt does not bind '
                    'exactly the final_gates / '
                    'counter_film_check / '
                    'unexpected_text_scan checker hashes '
                    '(receipt binding, 2026-12-16)']
        if not already_sealed:
            for cname, cfile in checker_files.items():
                try:
                    canon = _digest(
                        (_frozen_tools_dir()
                         / cfile).read_bytes())
                except OSError:
                    canon = None
                if receipt_checker[cname] != canon:
                    return [P + ': the gate receipt binds '
                            + cname + ' checker '
                            + receipt_checker[cname][:12]
                            + '…, not the canonical '
                            + cfile + ' as it stands now ('
                            + str(canon)[:12] + '…) — the '
                            'gate that ran is not the '
                            'checker in force (receipt '
                            'binding, 2026-12-16)']
        verdicts = receipt_doc.get('verdicts')
        blocking_ids = ('frame_count', 'av_parity',
                        'silence', 'black', 'loudness',
                        'media', 'sync_offset',
                        'eye_framing', 'counter_film')
        if receipt_doc.get('exit_code') != 0 \
                or receipt_doc.get('film_sha256') != want \
                or receipt_doc.get('spec_sha256') \
                != fg.get('spec_sha256') \
                or not isinstance(verdicts, dict) \
                or any(verdicts.get(cid) != 'PASS'
                       for cid in blocking_ids[:6]) \
                or any(verdicts.get(cid) not in (None, 'PASS')
                       for cid in blocking_ids[6:]) \
                or not isinstance(receipt_doc.get('argv'),
                                  list) \
                or not receipt_doc['argv'] \
                or any(not isinstance(a, str)
                       for a in receipt_doc['argv']):
            return [P + ': the gate receipt does not agree '
                    'with the final_gates PASS being sealed '
                    '(exit code, film/spec hash, blocking '
                    'verdicts or argv) — the receipt is '
                    'not this verdict\'s evidence (receipt '
                    'binding, 2026-12-16)']
    # v2.12 item 6 (remainder): entries released by
    # ruling are validated last, once the record they
    # travel with is itself proven — each release is
    # checked field by field against the packet, the
    # register and the ticket ledger.
    return _released_outcome_errors(
        run_doc, base, want, entry, record_path,
        run_sha256=binding['sha256'])


def _entry_already_sealed(record, stage, entry):
    """True when `entry` is exactly the entry already
    sealed inside `record` for `stage` and the record's
    own seal hash verifies (verification round-2
    Batch 1, 2026-12-11).

    This is the already-sealed boundary: a stage entry
    sealed under the gate code of its day must not be
    retro-blocked because gate code was edited after
    the seal (E18 scene_sample: word_sync_audit.py
    edited after sealing; E18 full_render:
    check_render.py likewise). Staleness of gate code /
    config / spec therefore does not invalidate an
    already-sealed entry. A NEW entry (record time, or
    any re-record whose entry differs from the sealed
    one) is not already sealed and faces the full
    current-code staleness checks; substance checks
    (verdicts, re-derivation, bindings, hashes) run
    either way."""
    if not isinstance(record, dict) \
            or not isinstance(entry, dict):
        return False
    stages = record.get('stages')
    if not isinstance(stages, dict) \
            or stages.get(stage) != entry:
        return False
    try:
        return record.get('state_sha256') == _seal(record)
    except (TypeError, ValueError):
        return False


def _attestation_coverage_errors(record, stage, entry):
    """Attestation-form refusal for one stage entry.

    Era deletion (2026-12-11): zero attestation rules
    block in the one E19+ ruleset — every former
    attestation rule is machine-enforced
    (CONVERTED_ATTESTATION_RULES), covered by a
    production-line producer artifact
    (LINE_COVERED_ATTESTATION_RULES), or advisory
    judgement (ADVISORY_ATTESTATION_RULES, reasons in
    ADVISORY_ATTESTATION_REASONS). An attestation line
    is therefore refused if present, at every episode
    number and date; closed packets never reach this
    check (stage_check_errors' hash-only carve-out),
    so no sealed record is re-judged. An absent or
    empty ``attestations`` list is the only accepted
    form. Extracted from stage_rule_errors so the
    gating producer (stage.attestation_coverage) runs
    the SAME computation the seal runs."""
    got = entry.get('attestations') \
        if isinstance(entry, dict) else None
    if got is None or got == []:
        return []
    if not isinstance(got, list):
        return ["stage '" + stage + "' attestations must be "
                'an empty list: zero attestation rules block '
                'in the E19+ ruleset (docs/STAGE_RULES.md)']
    errors = []
    for item in got:
        if not isinstance(item, dict) \
                or not isinstance(item.get('rule'), str):
            errors.append(
                "stage '" + stage + "' has a malformed "
                'attestation entry: ' + json.dumps(
                    item, ensure_ascii=False, sort_keys=True))
            continue
        rule = item['rule']
        if rule in CONVERTED_ATTESTATION_RULES.get(stage, ()):
            kind = ('machine-enforced, read from the check, '
                    'not declared')
        elif rule in LINE_COVERED_ATTESTATION_RULES.get(
                stage, ()):
            kind = ('covered by the production line '
                    'producer artifact, read from its '
                    'evidence, not declared')
        elif rule in ADVISORY_ATTESTATION_RULES.get(stage, ()):
            kind = ('advisory judgement with no tool '
                    'producer, recorded as a note, never a '
                    'blocking attestation tick')
        else:
            kind = 'not an attestation rule of this stage'
        errors.append(
            "stage '" + stage + "' attestation " + rule +
            ' is not accepted: ' + rule + ' is ' + kind +
            ' (docs/STAGE_RULES.md, ' + rule + ')')
    return errors

def stage_rule_errors(record, stage, entry=None, base=None,
                      record_path=None):
    """Hard-rule violations of one stage entry (docs/STAGE_RULES.md).

    Returns a list of human-readable violations under the
    one ruleset (closed packets never reach here — the
    hash-only carve-out is stage_check_errors'). An absent
    entry is the caller's existence check,
    not a rule violation, and also returns []. ``base`` (the
    record's directory) and ``record_path`` let the cold-review
    receipt and the waiver path match run against the real
    files. A direct caller without ``record_path`` skips the
    cold-review receipt's file resolution, but a WAIVER claim
    checked without the record's path fails closed — scoping
    is part of the claim, not an optional extra (v2.6,
    red-team C4).
    """
    if entry is None:
        entry = record.get('stages', {}).get(stage)
    if entry is None:
        return []
    if not isinstance(entry, dict) or not entry:
        # Round 2 CRITICAL: `if not entry: return []`
        # treated an empty-dict stage as absent, so
        # seven empty stages closed E19. An absent entry
        # is the caller's existence check; a present
        # empty entry is a violation.
        return ['stage ' + stage + ' entry is empty — '
                'an empty stage seals nothing']
    # Programme item (k): the one episode identity every
    # era decision below keys to when the record carries
    # it (None for the pre-system and fragment records,
    # whose checks bind by episode number).
    ep_num = _record_episode_number(record)
    # FLIP (owner ruling 2026-12-10; era deletion
    # family 5): D15/F8/V1/F9 are advisory for every
    # open entry — measured and reported by their
    # producers, never stage-blocking errors. The V1
    # counts still bind against the TTS journal
    # (_tts_journal_errors) and the repair log.
    # D12/D16/F7 stay deciding inside the six categories.
    errors = []
    # Production line (owner order, 2026-12-10): every
    # stage's checklist ticked with evidence, era-gated
    # inside; runs on record, verify and previous-stage
    # paths alike, so an unticked stage blocks the next.
    errors.extend(_line_checklist_errors(
        stage, entry, base=base, record_path=record_path,
        ep_num=ep_num, record=record))
    errors.extend(_backfill_errors(stage, entry, record_path=record_path))
    app_date = _applicability_date(entry)
    if stage == 'voice':
        errors.extend(_tts_journal_errors(
            entry, base, record=record, record_path=record_path))
        errors.extend(_alignment_binding_errors(
            record, entry, base, record_path=record_path))
        errors.extend(_repair_log_errors(
            entry, base, record, record_path))
    if stage in COLD_REVIEW_STAGES:
        errors.extend(_cold_review_errors(stage, entry, base=base,
                                          ep_num=ep_num))
    if stage == 'topic':
        # Verifier item 4: dated autocomplete + Trends +
        # outlier artifacts (or a T6 register waiver) from
        # T6 binds every open entry (family 6).
        errors.extend(_demand_evidence_errors(
            entry, base=base, record_path=record_path,
            ep_num=ep_num,
            already_sealed=_entry_already_sealed(
                record, stage, entry)))
    if stage == 'comparison':
        # Audit finding 1: typed transcript + comments
        # artifacts (or an M1 register waiver) for
        # every open entry (era deletion family 5).
        errors.extend(_comparison_evidence_errors(
            entry, base=base, record_path=record_path,
            ep_num=ep_num))
    if stage == 'final_package':
        # Audit finding 5a: the F7 final cold-review
        # evidence binds every open package seal
        # (era deletion family 5).
        errors.extend(_cold_review_errors(
            stage, entry, base=base, ep_num=ep_num,
            record=record))
    if stage == 'scene_sample':
        # F8 is advisory for every open entry (era
        # deletion family 5); a stills_review bound at
        # scene_sample is refused (D14 removal).
        errors.extend(_stills_review_errors(stage, entry, base=base,
                                            ep_num=ep_num))
    if stage == 'scene_sample':
        errors.extend(_factual_review_errors(
            record, entry, base=base))
    if stage == 'scene_sample':
        # D6 machine enforcement also runs on the transition
        # path: _previous_stage_errors calls stage_rule_errors,
        # so a scene_sample whose hold verdict fails blocks the
        # full_render record exactly like D13/D14.
        errors.extend(_d6_machine_errors(
            entry, base=base,
            narration_sha256=_locked_narration_sha(record, base),
            record_path=record_path, episode=record.get('episode'),
            already_sealed=_entry_already_sealed(
                record, stage, entry)))
        # D15 is advisory for every open entry (era
        # deletion family 5): the gating producer
        # measures and reports the mix; the seal does
        # not block on it.
        # D12 measurement (v2.12 item 6 remainder): the
        # samples are probed, not attested, for every
        # open entry (era deletion family 3).
        errors.extend(_d12_machine_errors(entry, base=base,
                                          ep_num=ep_num))
    if stage == 'text_lock':
        # X8: claim verification completes BEFORE the
        # lock (E18 B-3); era-gated inside.
        errors.extend(_claim_verification_errors(
            entry, base=base, record_path=record_path,
            ep_num=ep_num))
    if stage == 'text_lock' and base is not None:
        # X5's mechanical half runs here (Batch 15: it used
        # to run only via a separate transition-path adapter
        # — deleted in Batch 17, B17-10c — so a direct
        # stage_rule_errors adjudication, the seal's own
        # surface, never saw it). _quote_errors gates itself
        # on the X7 era.
        errors.extend(_quote_errors(base, entry))
    if stage == 'full_render':
        # v2.11 (Class A1, item 12): the governed full_render
        # preflight binding is derived, never merely declared
        # — see _full_render_preflight_errors.
        errors.extend(_full_render_preflight_errors(
            record, entry, base,
            already_sealed=_entry_already_sealed(
                record, stage, entry)))
        # Batch 15 (item A, R-B13-1): entries first sealed
        # under the v2.11 library also bind the
        # deliverable gate's verdict for the exact
        # deliverable hash — a final file without a
        # final_gates PASS for its own hash cannot seal
        # as full_render (and so cannot be made visible:
        # set-visibility verifies this same entry).
        errors.extend(_final_gates_binding_errors(
            entry, base, record_path=record_path,
            already_sealed=_entry_already_sealed(
                record, stage, entry)))
        # F9 is advisory at the seal for every open
        # entry (era deletion family 5); the join
        # spot-check itself blocks in render_chunks.
    errors.extend(_attestation_coverage_errors(
        record, stage, entry))
    return errors


# Evidence-label binding (شورا decision, 2026-11-24; R5-#14,
# synthesis decision 7): a file bound under a named evidence
# role must carry that role's content — but ONLY for roles with
# a content schema. EVIDENCE_ROLE_SCHEMAS is the single named
# place carrying the schema'd-role list: adding an evidence
# role to production use REQUIRES an entry here (a schema is
# the minimal machine-checkable shape of the role's file).
# Roles not listed here are excluded from content validation
# explicitly — today every role in use (the three below, from
# the E7/E8 text_lock records) has a schema, so the exclusion
# set is empty; a future role without a schema must be named
# in this comment when it is introduced.
EVIDENCE_ROLE_SCHEMAS = {
    # The claim ledger is a CSV whose header names the claim
    # column (real ledgers: 'claim_id,...,claim,...').
    'claim_ledger': 'csv-claim-header',
    # The independent review sheet records per-item verdicts.
    'independent_review': 'text-with-verdicts',
    # The story-craft sheet records its eight items PASS/FAIL.
    'story_craft_sheet': 'text-with-verdicts',
    # The quotes plan is a JSON list of {text, source}
    # entries. Registered in v2.11 Class C: the role became
    # required text_lock data, and this registry's own rule
    # (above) requires a schema entry for a role in
    # production use — without one, every honest plan
    # binding recorded the F-18 INCOMPLETE.
    'quotes_plan': 'json-quote-plan',
    # The A4 proof's episode allowlist (JSON list or one
    # word per line). The role has been in production use
    # since v2.9 — _proof_errors reads it from the evidence
    # binding, and DECISIONS (item D1) models the quotes
    # plan on "the proof_allowlist pattern" — but the
    # Class C registration missed it, so under F-18 every
    # governed text_lock that bound its required allowlist
    # recorded INCOMPLETE while every one that omitted it
    # failed the A4 proof: the seal path was unsatisfiable.
    # Registered 2026-11-29 (post-freeze repair, E11 — the
    # first v2.11 text lock; see the batch-17 ledger note).
    'proof_allowlist': 'word-list',
}


def _evidence_content_errors(name, path):
    """Content-schema validation for one bound evidence file."""
    kind = EVIDENCE_ROLE_SCHEMAS.get(name)
    if kind is None:
        # v2.11 (Class M1, F-18): a bound evidence role with no
        # registered content schema means the content check
        # cannot run for this file — INCOMPLETE, not a silent
        # pass. (Roles are registered in EVIDENCE_ROLE_SCHEMAS;
        # an unknown role is a gap in the gate, not in the
        # episode.)
        return [_check_runner().incomplete_marker(
            "stage 'text_lock' evidence file '" + name + "' is "
            'bound under a role with no registered content '
            'schema, so its content could not be checked '
            '(v2.11, Class M1, F-18)')]
    try:
        text = path.read_text(encoding='utf-8', errors='replace')
    except OSError:
        # v2.11 (Class M1, F-19): the evidence file exists in
        # the binding but cannot be read here, so its content
        # check could not run — INCOMPLETE.
        return [_check_runner().incomplete_marker(
            "stage 'text_lock' evidence file '" + name + "' "
            'could not be read at ' + str(path) + ', so its '
            'content could not be checked (v2.11, Class M1, '
            'F-19)')]
    if kind == 'word-list':
        words = None
        try:
            parsed = json.loads(text)
            if isinstance(parsed, list) and parsed and all(
                    isinstance(x, str) and x.strip()
                    for x in parsed):
                words = parsed
        except ValueError:
            words = None
        if words is None:
            lines = [ln.strip() for ln in text.splitlines()
                     if ln.strip()]
            if lines and all(not re.search(r'\s', ln)
                             for ln in lines):
                words = lines
        if words is None:
            return ["stage 'text_lock' evidence file '" + name +
                    "' is bound as a proof allowlist but is not a "
                    'word list (a JSON list of words, or one word '
                    'per line) — a file bound under a role must '
                    "carry that role's content (R5-#14)"]
    elif kind == 'json-quote-plan':
        try:
            plan = json.loads(text)
        except ValueError:
            plan = None
        if not isinstance(plan, list) or any(
                not isinstance(q, dict)
                or not isinstance(q.get('text'), str)
                or not q['text'].strip() for q in plan):
            return ["stage 'text_lock' evidence file '" + name +
                    "' is bound as a quotes plan but is not a JSON "
                    'list of {text, source} entries with non-empty '
                    'text — a file bound under a role must carry '
                    "that role's content (R5-#14)"]
    elif kind == 'csv-claim-header':
        first = text.splitlines()[0].lower() if text.splitlines() else ''
        if 'claim' not in first:
            return ["stage 'text_lock' evidence file '" + name +
                    "' is bound as a claim ledger but its first line "
                    'is not a CSV header naming a claim column — a '
                    'file bound under a role must carry that '
                    "role's content (R5-#14)"]
    elif kind == 'text-with-verdicts':
        if not re.search(r'\bPASS\b|\bFAIL\b', text):
            return ["stage 'text_lock' evidence file '" + name +
                    "' is bound as a review/sheet role but holds no "
                    'PASS/FAIL verdicts — a file bound under a role '
                    'must carry that role\'s content (R5-#14)']
    return []


# Era deletion family 4: the coded relocation exception
# for voice bindings sealed with absolute paths is
# deleted — an absolute binding path is the ordinary
# path-escape error for every open entry (closed packets
# verify hash-only and are never re-judged).


def public_waiver_notes(record, stage, base=None,
                        record_path=None):
    """The loud WAIVED lines for a stage whose verdict stands
    on a coded register exception (v2.12 item 6, Decision 1):
    a waived pass is VISIBLE, never folded into a plain pass.
    The CLI prints these after a successful check; the ledger
    self-check counts them separately. Re-derived from the
    register and the packet on every call — the same
    derivation the binding checks themselves run."""
    if stage != 'scene_sample' or base is None \
            or not isinstance(record, dict):
        return []
    entry = record.get('stages', {}).get(stage)
    if not isinstance(entry, dict):
        return []
    if stage == 'scene_sample':
        # W7 (v2.12 chart re-landing): the D6 receipt
        # staleness stands waived only when the register
        # verification re-proves it here, and the line
        # carries the underlying mismatch verbatim — the
        # receipt is stale, never fresh.
        preflight, _errs = _bound_preflight(
            entry, base, 'D6', 'no preflight binding')
        if _errs or not isinstance(preflight, dict):
            return []
        receipt = preflight.get('receipt')
        if not isinstance(receipt, dict):
            return []
        found = _d6_register_waiver(
            entry, receipt, record_path,
            episode=record.get('episode'))
        if found is None:
            return []
        row, _match = found
        bound = row['d6_staleness']
        return [
            'WAIVED ' + str(row.get('id')) + ": stage "
            "'scene_sample' D6 receipt staleness stands "
            'waived under exceptions register row '
            + str(row.get('id')) + ' (rule D6, expires '
            + str(row.get('expires')) + ') — hash staleness '
            'from a non-applicable additive admission '
            '(causing commits '
            + ', '.join(c[:12] + '…' for c in
                        bound['causing_commits'])
            + '); evidence bundle '
            + bound['evidence_bundle'] + ' verified against '
            'the register digest. The receipt is STALE, not '
            'fresh — the underlying mismatch stands as '
            'waived debt: gate code changed since the '
            'preflight ran (validate_shotlist.py, '
            'build_stills_pack.py, layout.mjs) — the '
            'receipt is stale; the gate config (limits.json) '
            'changed since the preflight ran — the receipt '
            'is stale (شورا ruling 2026-12-03, W7)']
    return []


def _tts_journal_errors(entry, base, record=None,
                        record_path=None):
    """V1 evidence binding (شورا decision, 2026-11-24).

    A governed voice entry binds the TTS adapter's
    machine-written journal in checks.tts_journal {artifact,
    sha256} (the _evidence_errors pattern), and the gate
    validates the journal's CONTENTS against the recorded
    counts. Journal format (from the voice tooling's real
    journals, E7/E8): one JSON object per line; a synthesis
    request is a line with an integer 'part' and a 'take'
    ('main' for a planned main take, 'r1', 'r2', … for a
    whole-piece repair regeneration) whose 'status' is 'OK'
    (the request completed and produced audio); adjudication
    lines (status ACCEPTED / DEFECTIVE-DISCARDED) are not
    requests. Completeness: the journal must show a completed
    main take for every part 1..synthesis_requests — a
    correctly-hashed but incomplete journal fails — and the
    completed repair takes must number exactly
    repair_requests (a recorded 0 means the journal shows 0).

    v2.12 item 6 (Decision 2): counting is at ROW level —
    exactly one completed 'main' row per part (the former
    set-collapse let two OK mains for one part verify against
    a claim of one). The take vocabulary is closed: 'main',
    'r<n>' / 'repair<n>' repairs, 'alias<n>' aliases (counted
    separately from repairs); any other take value is an
    error. A second DISPATCH of take 'main' for the same part
    is an error — a re-synthesis is a repair take; a DISPATCH
    row without OK is an attempt, not a synthesis, and counts
    as neither a main nor a repair.
    """
    if base is None:
        # v2.11 (Class M1, F-21): a governed voice entry's
        # journal binding cannot be resolved without the
        # record's directory — the check could not run.
        return [_check_runner().incomplete_marker(
            "stage 'voice' TTS journal check could not run: "
            'no record directory was supplied to resolve the '
            'binding against (v2.11, Class M1, F-21)')]
    checks = entry.get('checks')
    if not isinstance(checks, dict):
        checks = {}
    binding = checks.get('tts_journal')
    if not isinstance(binding, dict) \
            or not isinstance(binding.get('artifact'), str) \
            or not isinstance(binding.get('sha256'), str):
        return ["stage 'voice' must bind the TTS journal in "
                'checks.tts_journal ({artifact, sha256}) — the '
                "counts stand on the adapter's machine-written "
                'journal, not on declaration (V1; شورا decision, '
                '2026-11-24)']
    try:
        path = _artifact_path(base, binding['artifact'])
    except ValueError:
        return ["stage 'voice' tts_journal path escapes the "
                'record directory: ' + binding['artifact']]
    if not path.is_file():
        return ["stage 'voice' tts_journal is missing: " + str(path)]
    if _digest(path.read_bytes()) != binding['sha256']:
        return ["stage 'voice' tts_journal has changed since it "
                'was bound (SHA-256 mismatch): ' + str(path)]
    main_ok = {}
    repair_ok = 0
    alias_ok = 0
    main_dispatches = {}
    errors = []
    for lineno, line in enumerate(
            path.read_text(encoding='utf-8', errors='replace')
            .splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            errors.append("stage 'voice' tts_journal line " +
                          str(lineno) + ' is not a JSON object — '
                          'the journal is machine-written and must '
                          'parse end to end (V1)')
            continue
        if not isinstance(row, dict) \
                or not isinstance(row.get('part'), int) \
                or isinstance(row.get('part'), bool) \
                or not isinstance(row.get('take'), str):
            errors.append("stage 'voice' tts_journal line " +
                          str(lineno) + ' is not a synthesis record '
                          "({'part', 'take', 'status', …}) — the "
                          'journal format is the one the voice '
                          'tooling writes (V1)')
            continue
        take = row['take']
        # v2.12 item 6 (Decision 2): the take vocabulary is
        # closed — 'main'; 'r<n>' / 'repair<n>' repair takes
        # (both legacy spellings kept); 'alias<n>' alias takes,
        # counted separately from repairs. Any other value is
        # an error: a typo no longer silently becomes a
        # "repair".
        if take == 'main':
            kind = 'main'
        elif re.fullmatch(r'(r|repair)\d+', take):
            kind = 'repair'
        elif re.fullmatch(r'alias\d+', take):
            kind = 'alias'
        else:
            errors.append(
                "stage 'voice' tts_journal line " + str(lineno) +
                ' names take ' + repr(take) + ', which is outside '
                "the closed take vocabulary ('main', 'r<n>' / "
                "'repair<n>', 'alias<n>') — a take outside the "
                'vocabulary cannot be counted (V1; v2.12 item 6, '
                'Decision 2)')
            continue
        # Seventh verdict J: a journal re-bound with
        # voice "Puck" passed because only hashes were
        # compared. Route fields, when the journal
        # carries them, must be the settled channel
        # route (Charon, gemini-*-tts, the settled
        # style); absent fields keep the sealed form.
        if row.get('voice') is not None \
                and row['voice'] != 'Charon':
            errors.append(
                "stage 'voice' tts_journal line "
                + str(lineno) + ' names voice '
                + repr(row['voice'])
                + ", not the settled channel voice "
                "'Charon' (V3)")
        if row.get('model') is not None and not re.fullmatch(
                r'gemini-[\w.-]+-tts', str(row['model'])):
            errors.append(
                "stage 'voice' tts_journal line "
                + str(lineno) + ' names model '
                + repr(row['model'])
                + ', not the Gemini TTS route (V3)')
        if row.get('style') is not None and row['style'] \
                != 'Investigative, conversational':
            errors.append(
                "stage 'voice' tts_journal line "
                + str(lineno) + ' names style '
                + repr(row['style'])
                + ', not the settled style (V3)')
        if row.get('status') == 'DISPATCH':
            # Attempt discipline (Decision 2): a DISPATCH row
            # without OK is an attempt, not a synthesis — it
            # counts as neither a main nor a repair. But a
            # part's planned main take is dispatched exactly
            # once: a re-synthesis is a repair take, never a
            # second main dispatch.
            if kind == 'main':
                main_dispatches[row['part']] = \
                    main_dispatches.get(row['part'], 0) + 1
            continue
        if row.get('status') != 'OK':
            continue
        if kind == 'main':
            main_ok[row['part']] = main_ok.get(row['part'], 0) + 1
        elif kind == 'repair':
            repair_ok += 1
        else:
            alias_ok += 1
    if errors:
        return errors
    for part in sorted(main_dispatches):
        if main_dispatches[part] > 1:
            errors.append(
                "stage 'voice' tts_journal dispatches take 'main' "
                'for part ' + str(part) + ' ' +
                str(main_dispatches[part]) + ' times — a planned '
                'main take is dispatched exactly once; a '
                're-synthesis is recorded as a repair take (V1; '
                'v2.12 item 6, Decision 2)')
    for part in sorted(main_ok):
        if main_ok[part] > 1:
            errors.append(
                "stage 'voice' tts_journal shows " +
                str(main_ok[part]) + " completed 'main' takes for "
                'part ' + str(part) + ' — exactly one completed '
                'main take per part stands; the count is at row '
                'level, never collapsed into a set (V1; v2.12 '
                'item 6, Decision 2)')
    mains = checks.get('synthesis_requests')
    repairs = checks.get('repair_requests')
    if isinstance(mains, int) and not isinstance(mains, bool):
        if sorted(main_ok) != list(range(1, mains + 1)):
            errors.append(
                "stage 'voice' tts_journal covers main takes for "
                'parts ' + (', '.join(str(p) for p in
                                       sorted(main_ok)) or 'none') +
                ' but checks.synthesis_requests claims ' +
                str(mains) + ' — the journal must cover every '
                'synthesized piece the counts claim (V1)')
    if isinstance(repairs, int) and not isinstance(repairs, bool):
        if repair_ok != repairs:
            errors.append(
                "stage 'voice' tts_journal shows " +
                str(repair_ok) + ' completed repair take(s) but '
                'checks.repair_requests records ' + str(repairs) +
                ' — a recorded count must mean the journal shows '
                'exactly that many (V1)')
    return errors


_ALIGNMENT_TOOL = None


def _alignment_tool():
    """The sealed narration alignment tool (v2.11, Class M3):
    loaded by file location from the frozen tools dir and
    cached — the _check_runner pattern. episode_state
    consumes the ONE module's artifact_problems; the
    artifact's internal-consistency contract (schema,
    self-hash, counts) is never copied here."""
    global _ALIGNMENT_TOOL
    if _ALIGNMENT_TOOL is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            'narration_alignment',
            _frozen_tools_dir() / 'narration_alignment.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _ALIGNMENT_TOOL = mod
    return _ALIGNMENT_TOOL




def _alignment_binding_errors(record, entry, base,
                              record_path=None):
    """Sealed-alignment binding (v2.11, Class F, Batch 8).

    Batch 5 built the sealed narration alignment artifact
    (narration-alignment/1: the locked narration aligned to
    the ASR stream, hash-chained to both) and its docstring
    named this binding as the Batch 8-F integration point:
    word_sync's cross-validation is only as strong as the
    seal standing behind the artifact it consumes. A
    governed voice entry binds the artifact in
    checks.narration_alignment ({artifact, sha256}) — the
    _evidence_errors pattern, like the V1 TTS journal — and
    the gate verifies:
      - the bound file's bytes hash to the recorded sha256;
      - the artifact is internally consistent (its own
        alignment_sha256 and counts, via the ONE alignment
        module's artifact_problems);
      - its narration_sha256 equals the digest of the
        record's text_lock narration, RECOMPUTED from the
        bound narration bytes (Batch 2's doctrine — the
        recorded text_lock sha256 is never trusted as the
        comparison value).
    The artifact's asr_sha256 linkage is enforced at
    consumption: word_sync refuses an audited stream whose
    hash differs from the alignment's.

    Applicability: the binding is REQUIRED for every open
    voice entry (era deletion family 3: no adoption-date
    gate; closed packets are hash-only).
    """
    checks = entry.get('checks')
    if not isinstance(checks, dict):
        checks = {}
    binding = checks.get('narration_alignment')
    bound = isinstance(binding, dict) \
        and isinstance(binding.get('artifact'), str) \
        and isinstance(binding.get('sha256'), str)
    if not bound:
        return ["stage 'voice' must bind the sealed narration "
                'alignment in checks.narration_alignment '
                '({artifact, sha256}) — word_sync '
                'cross-validates against the alignment, so '
                'the seal stands behind the exact artifact '
                'it consumes (v2.11, Class F)']
    if base is None:
        # v2.11 (Class M1 pattern): the binding cannot be
        # resolved without the record's directory — the
        # check could not run.
        return [_check_runner().incomplete_marker(
            "stage 'voice' narration-alignment binding check "
            'could not run: no record directory was supplied '
            'to resolve the binding against (v2.11, '
            'Class F)')]
    try:
        path = _artifact_path(base, binding['artifact'])
    except ValueError:
        return ["stage 'voice' narration_alignment path "
                'escapes the record directory: '
                + binding['artifact']]
    if not path.is_file():
        return ["stage 'voice' narration_alignment is "
                'missing: ' + str(path)]
    raw = path.read_bytes()
    if _digest(raw) != binding['sha256']:
        return ["stage 'voice' narration_alignment has "
                'changed since it was bound (SHA-256 '
                'mismatch): ' + str(path)]
    try:
        art = json.loads(raw.decode('utf-8'))
    except ValueError:
        return ["stage 'voice' narration_alignment is not "
                'readable JSON: ' + str(path)]
    problems = _alignment_tool().artifact_problems(art)
    if problems:
        return ["stage 'voice' narration_alignment is not "
                'an internally consistent '
                'narration-alignment/1 record: '
                + '; '.join(problems)]
    locked = _locked_narration_sha(record, base)
    if locked is None:
        return [_check_runner().incomplete_marker(
            "stage 'voice' narration-alignment narration "
            'linkage could not be checked: the record\'s '
            'text_lock narration bytes are unavailable to '
            'recompute their digest (v2.11, Class F)')]
    if art.get('narration_sha256') != locked:
        return ["stage 'voice' narration_alignment binds "
                'narration sha256 '
                + str(art.get('narration_sha256'))
                + ' but the record\'s text_lock narration '
                'recomputes to ' + locked + ' — the alignment '
                'was sealed against another narration cut '
                '(v2.11, Class F)']
    return []



# v2.12 item 6 (Decision 3): the repair log is HASH-BOUND
# (era deletion family 4: always; a bare reference string
# fails closed).

_REPAIR_SECTION_RE = re.compile(r'^(#{1,6})\s*Repair\s+(\d+)\b',
                                re.M)
_HEADING_RE = re.compile(r'^(#{1,6})\s', re.M)


def _repair_sections(text):
    """The 'Repair N' sections of a repair log: {N: body}.

    A section runs from its heading to the next heading of
    the same or higher level, or to the end of the text."""
    sections = {}
    for m in _REPAIR_SECTION_RE.finditer(text):
        level = len(m.group(1))
        start = m.end()
        end = len(text)
        for hm in _HEADING_RE.finditer(text, start):
            if len(hm.group(1)) <= level:
                end = hm.start()
                break
        sections[int(m.group(2))] = text[start:end]
    return sections


def _repair_block_present(body, marker, until=None):
    """Whether a section body carries a non-empty block under
    `marker` (the '**Defect proof.**' / '**Post-repair
    verification.**' lead-ins of the voice record format):
    the marker must appear, and real text must follow it
    (up to the `until` marker, when given)."""
    i = body.find(marker)
    if i < 0:
        return False
    rest = body[i + len(marker):]
    if until is not None:
        j = rest.find(until)
        if j >= 0:
            rest = rest[:j]
    return bool(rest.strip(' \t\r\n.*#'))


def _journal_rows(entry, base, record, record_path):
    """The bound TTS journal's rows, or None when the journal
    cannot be resolved and verified here (in which case
    _tts_journal_errors already reports why — this reader
    never duplicates its verdicts)."""
    checks = entry.get('checks')
    if not isinstance(checks, dict):
        return None
    binding = checks.get('tts_journal')
    if not isinstance(binding, dict) \
            or not isinstance(binding.get('artifact'), str) \
            or not isinstance(binding.get('sha256'), str):
        return None
    try:
        path = _artifact_path(base, binding['artifact'])
    except ValueError:
        return None
    if not path.is_file() \
            or _digest(path.read_bytes()) != binding['sha256']:
        return None
    rows = []
    for line in path.read_text(encoding='utf-8',
                               errors='replace').splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            return None
        if isinstance(row, dict):
            rows.append(row)
    return rows


def _repair_log_errors(entry, base, record, record_path):
    """Repair-log binding + structural verification (v2.12
    item 6, Decision 3; شورا 2026-12-02).

    Scope: every open voice entry (era deletion family 3:
    the single-take era gate is gone).

    The log must be a HASH-BOUND binding —
    checks.repair_log {artifact, sha256}, resolved
    through _artifact_path; a bare reference string
    fails closed.

    Verification is structural, never a truth judgement: the
    checker verifies the proof is PRESENT AND BOUND — each
    counted repair take stands on a DEFECTIVE-DISCARDED
    adjudication row for the take it replaces in the journal,
    the final take carries an ACCEPTED row, and the log holds
    exactly one Repair section per counted repair, each with
    a defect-proof block and a post-repair-verification
    block. Counts are two-sided: sections == repair_requests
    == journal repair rows (the journal equality itself is
    _tts_journal_errors'); sections present while
    repair_requests == 0 fails. Whether a defect was real
    stays a reviewer judgement.
    """
    if base is None:
        return []
    checks = entry.get('checks')
    if not isinstance(checks, dict):
        return []
    repairs = checks.get('repair_requests')
    if not isinstance(repairs, int) or isinstance(repairs, bool) \
            or repairs < 0:
        return []
    errors = []
    if repairs > 0:
        rows = _journal_rows(entry, base, record, record_path)
        if rows is not None:
            repair_takes = []
            for row in rows:
                take = row.get('take')
                if row.get('status') == 'OK' \
                        and isinstance(take, str) \
                        and re.fullmatch(r'(r|repair)\d+', take) \
                        and take not in repair_takes:
                    repair_takes.append(take)
            repair_takes.sort(
                key=lambda t: int(re.search(r'\d+', t).group()))
            discarded = {row.get('take') for row in rows
                         if row.get('status')
                         == 'DEFECTIVE-DISCARDED'}
            accepted = {row.get('take') for row in rows
                        if row.get('status') == 'ACCEPTED'}
            for i, take in enumerate(repair_takes):
                replaced = 'main' if i == 0 else repair_takes[i - 1]
                if replaced not in discarded:
                    errors.append(
                        "stage 'voice' repair take " + take +
                        ' stands without a DEFECTIVE-DISCARDED '
                        'adjudication row for the take it '
                        'replaces (' + replaced + ') in the TTS '
                        'journal — a repair is the whole-take '
                        'regeneration of a take adjudicated '
                        'defective (v2.12 item 6, Decision 3)')
            if repair_takes \
                    and repair_takes[-1] not in accepted:
                errors.append(
                    "stage 'voice' final repair take " +
                    repair_takes[-1] + ' carries no ACCEPTED '
                    'adjudication row in the TTS journal — the '
                    'accepted take is named in the journal, '
                    'not only in prose (v2.12 item 6, '
                    'Decision 3)')
    log = checks.get('repair_log')
    text = None
    if log is None:
        pass  # repairs > 0 without a log: the V1 presence
        # check already reports it.
    elif not isinstance(log, dict) \
            or not isinstance(log.get('artifact'), str) \
            or not isinstance(log.get('sha256'), str):
        errors.append(
            "stage 'voice' checks.repair_log must be a "
            'hash-bound binding ({artifact, sha256}) — a '
            'bare reference is editable after sealing '
            'without detection and fails closed (v2.12 '
            'item 6, Decision 3)')
    else:
        try:
            path = _artifact_path(base, log['artifact'])
        except ValueError:
            errors.append(
                "stage 'voice' repair_log path escapes the "
                'record directory: ' + log['artifact'])
            path = None
        if path is not None:
            if not path.is_file():
                errors.append(
                    "stage 'voice' repair_log is missing: "
                    + str(path))
            elif _digest(path.read_bytes()) != log['sha256']:
                errors.append(
                    "stage 'voice' repair_log has changed "
                    'since it was bound (SHA-256 mismatch): '
                    + str(path))
            else:
                text = path.read_text(encoding='utf-8',
                                      errors='replace')
    if text is not None:
        sections = _repair_sections(text)
        if sorted(sections) != list(range(1, repairs + 1)):
            errors.append(
                "stage 'voice' repair log holds Repair sections "
                + (', '.join(str(n) for n in sorted(sections))
                   or 'none') + ' but checks.repair_requests '
                'records ' + str(repairs) + ' — exactly one '
                '"Repair N" section per counted repair, counted '
                'two-sided (v2.12 item 6, Decision 3)')
        for n in range(1, repairs + 1):
            body = sections.get(n)
            if body is None:
                continue
            if not _repair_block_present(
                    body, 'Defect proof',
                    'Post-repair verification'):
                errors.append(
                    "stage 'voice' repair log section 'Repair " +
                    str(n) + "' carries no defect-proof block — "
                    'each repair logs its defect proof (v2.12 '
                    'item 6, Decision 3)')
            if not _repair_block_present(
                    body, 'Post-repair verification'):
                errors.append(
                    "stage 'voice' repair log section 'Repair " +
                    str(n) + "' carries no post-repair-"
                    'verification block — each repair logs how '
                    'the replacement take was verified (v2.12 '
                    'item 6, Decision 3)')
    return errors


def _evidence_errors(base, stage, entry, ep_num=None):
    """Text-lock evidence binding (audit 2026-11-22, findings 7/14).

    A text_lock entry must bind its evidence files by hash
    in ``evidence``; each bound file must exist beside the
    record and still match (era deletion family 3: no
    evidence-era gate).
    """
    if stage != 'text_lock':
        return []
    evidence = entry.get('evidence')
    if not isinstance(evidence, dict) \
            or not isinstance(evidence.get('files'), dict) \
            or not evidence['files']:
        return ["stage 'text_lock' must bind its evidence in 'evidence' "
                '({files: {name: {artifact, sha256}}, reviewer}) — the '
                'independent review sheet and the claim ledger, by hash '
                '(audit 2026-11-22)']
    errors = []
    reviewer = evidence.get('reviewer')
    if not isinstance(reviewer, str) or not reviewer.strip():
        errors.append("stage 'text_lock' evidence must name the "
                      'independent reviewer')
    for name, spec in sorted(evidence['files'].items()):
        if not isinstance(spec, dict) \
                or not isinstance(spec.get('artifact'), str) \
                or not isinstance(spec.get('sha256'), str):
            errors.append("stage 'text_lock' evidence file '" + str(name) +
                          "' must record {artifact, sha256}")
            continue
        try:
            p = _artifact_path(base, spec['artifact'])
        except ValueError:
            errors.append("stage 'text_lock' evidence file '" + name +
                          "' path escapes the record directory: " +
                          spec['artifact'])
            continue
        if not p.is_file():
            errors.append("stage 'text_lock' evidence file '" + name +
                          "' is missing: " + str(p))
        elif _digest(p.read_bytes()) != spec['sha256']:
            errors.append("stage 'text_lock' evidence file '" + name +
                          "' has changed since it was bound (SHA-256 "
                          'mismatch): ' + str(p))
        else:
            errors.extend(_evidence_content_errors(name, p))
    return errors


def _fold_quote_marks(s):
    """Typographic quote marks folded to their straight
    forms (v2.11, Class C): a declared passage and its
    occurrence may legitimately differ in mark style —
    curly in the source document, straight in the plan —
    and the difference is typography, not wording."""
    return (s.replace('\u201c', '"').replace('\u201d', '"')
             .replace('\u2018', "'").replace('\u2019', "'"))


def _x7_binds(entry):
    """Whether the X7 quote-plan regime binds `entry`:
    always (era deletion, 2026-12-11). Closed packets
    are hash-only and never reach the quote checks."""
    return True

def _declared_quote_plan(base, entry):
    """The entry's declared quote plan: (plan, errors).

    `plan` is the validated list of {text, source} entries
    the author declared, or None when no usable plan
    exists; `errors` is then the plan verdict of its
    owning check (X7): an INCOMPLETE marker when no plan
    is bound (required text_lock data absent — Batch 1,
    F-28), a failure line when a bound plan cannot be read
    or is malformed (a declared plan that cannot be
    checked fails closed, v2.10 X7). Consumers other than
    X7 use the plan only; the errors are recorded once,
    by `_quote_plan_errors`."""
    evidence = entry.get('evidence')
    files = evidence.get('files') if isinstance(evidence, dict) \
        else None
    spec = files.get('quotes_plan') \
        if isinstance(files, dict) else None
    P = "stage 'text_lock' quotes_plan"
    if spec is None:
        return None, [_check_runner().incomplete_marker(
            "stage 'text_lock' quotes_plan check could not "
            'run: the entry binds no quotes_plan evidence, so '
            'the declared planned quotes are unverified by '
            'the machine half of X7 (v2.11, Class M1, F-28)')]
    if not isinstance(spec, dict) \
            or not isinstance(spec.get('artifact'), str):
        return None, [P + ' evidence is malformed (expected an '
                      '{artifact, sha256} binding) — a declared '
                      'quote plan that cannot be read fails closed '
                      '(v2.10, X7)']
    try:
        raw = _artifact_path(base, spec['artifact']).read_text(
            encoding='utf-8')
        plan = json.loads(raw)
    except (OSError, ValueError) as exc:
        return None, [P + ' cannot be read or parsed (' + str(exc)
                      + ') — a declared quote plan that cannot be '
                      'checked fails closed (v2.10, X7)']
    if not isinstance(plan, list) or any(
            not isinstance(q, dict)
            or not isinstance(q.get('text'), str)
            or not q['text'].strip() for q in plan):
        return None, [P + ' is malformed (expected a JSON list of '
                      '{text, source} entries with non-empty text) '
                      '(v2.10, X7)']
    return plan, []


def _quote_errors(base, entry):
    """Rule X5's mechanical half: declared quotations vs
    sources (v2.11, Class C, items 13–14).

    The quotations of a text lock are exactly the passages
    its quotes_plan DECLARES. Until this batch the check
    discovered quotations in the narration by pairing
    punctuation (`_extract_quotes`, deleted): the pairing
    promoted un-declared prose to quotations (the inch
    marks of `5'11"` and `6" pipe` paired with each other
    and fabricated a quotation out of the prose between
    them), escaped on mixed curly/straight marks, and
    dropped every span crossing a newline. Now each
    declared passage must appear verbatim in the packet's
    source-side corpus: files under sources/, transcripts/
    or research/sources/ (the preserved primary-source
    snapshots X8 binds — E19's snapshots live there, and
    excluding them failed every declared quotation whose
    only preserved copy sat in that folder), source-map.md
    and the research brief.
    The review sheet and the comparison are deliberately
    NOT corpus — they quote the script itself, so a match
    there would prove nothing. The episode's own claim
    ledger is NOT corpus either (Batch 15, H14): the
    ledger restates the script's claims, so a fabricated
    quotation repeated only there proved itself.
    Comparison is whitespace-normalised, mark-folded and
    case-insensitive. Entries the X7 regime does not bind
    carry no declared passages; a bound plan's own
    verdicts (absent, malformed, unreadable) are recorded
    by `_quote_plan_errors`, never duplicated here."""
    if not _x7_binds(entry):
        return []
    plan, _plan_errors = _declared_quote_plan(base, entry)
    if not plan:
        return []
    corpus_files = []
    for sub in ('sources', 'transcripts',
                Path('research') / 'sources'):
        folder = Path(base) / sub
        if folder.is_dir():
            corpus_files.extend(
                p for p in sorted(folder.rglob('*')) if p.is_file())
    # Batch 17 (B17-11; Hark seed r6v): the claim ledger
    # is not corpus WHEREVER it sits. H14 excluded it by
    # location (the packet root scan never picked it
    # up), so a ledger filed under sources/ or
    # transcripts/ silently joined the corpus and a
    # fabricated quotation restated only there verified
    # itself. The exclusion is a content rule: a file
    # bound as the entry's claim_ledger evidence, or
    # whose first line is a CSV header naming a claim
    # column (the csv-claim-header signature), is never
    # corpus.
    _ledger_paths = set()
    _ev = entry.get('evidence')
    _ev_files = _ev.get('files') if isinstance(_ev, dict) \
        else None
    _ledger_spec = _ev_files.get('claim_ledger') \
        if isinstance(_ev_files, dict) else None
    if isinstance(_ledger_spec, dict) \
            and isinstance(_ledger_spec.get('artifact'), str):
        try:
            _ledger_paths.add(_artifact_path(
                base, _ledger_spec['artifact']).resolve())
        except (OSError, ValueError):
            pass

    def _is_claim_ledger(p):
        try:
            if p.resolve() in _ledger_paths:
                return True
            first = p.read_text(
                encoding='utf-8', errors='ignore'
            ).splitlines()[0]
        except (OSError, IndexError):
            return False
        fields = [f.strip().strip('"').lower()
                  for f in first.split(',')]
        return 'claim' in fields

    corpus_files = [p for p in corpus_files
                    if not _is_claim_ledger(p)]
    # Case-insensitive name matching (R5-#7/#28): the real packet
    # file is research-brief.md, which the old case-sensitive
    # '*Research_Brief*' glob never matched — the brief silently
    # dropped out of the corpus. The claim ledger is excluded
    # by rule (H14, above), not by a matching accident.
    for p in sorted(Path(base).iterdir()):
        if not p.is_file():
            continue
        name = p.name.lower()
        if name == 'source-map.md' \
                or ('research' in name and 'brief' in name):
            if p not in corpus_files:
                corpus_files.append(p)
    if not corpus_files:
        return ["stage 'text_lock' quotes_plan declares verbatim "
                'quotations but the packet holds no source-side '
                'corpus (sources/, transcripts/, '
                'research/sources/, source-map.md, '
                'research brief) to verify them '
                'against [X5]']
    norm = lambda s: re.sub(r'\s+', ' ',
                            _fold_quote_marks(s)).strip().lower()
    corpus = norm('\n'.join(
        p.read_text(encoding='utf-8', errors='ignore')
        for p in corpus_files))
    missing = [q['text'] for q in plan
               if norm(q['text']) not in corpus]
    return ["stage 'text_lock' declared quotation is not found "
            'verbatim in the packet source corpus [X5]: "'
            + q[:80] + '"' for q in missing]


def _proof_errors(base, entry):
    """Rule A4's mechanical half (v2.9, item 17; audit-3 #12).

    The text_lock X-rules are attestations, and before v2.9
    NOTHING in the seal path ever ran the proofing tool —
    proof_narration.py existed but was invoked by no gate.
    The bound narration is proofed here at record and
    verify time (era deletion family 4: always)
    (v2.11, Class M2: the claim became true when this check
    joined the ONE shared check set — before that,
    record_stage never called it): US
    spelling (British map + the vendored dictionary), doubled
    words, and the grammar-slip classes. The episode's
    allowlist — proper nouns and terms the proof would flag —
    is episode data: an evidence file named 'proof_allowlist'
    in the entry's evidence binding (hash-bound like every
    evidence file), JSON list or one word per line.
    """
    rel = entry.get('artifact')
    if not isinstance(rel, str):
        return []
    # v2.11 (Class C): the narration is the entry's
    # seal-bound artifact, identified by the binding — the
    # filename-suffix test that let a narration not ending
    # in .md escape the proof is deleted, here and in the
    # quote checks alike.
    try:
        narration = _artifact_path(base, rel).read_text(
            encoding='utf-8')
    except (OSError, ValueError):
        # v2.11 (Class M1, F-29): an
        # unreadable narration means the proof could not run —
        # INCOMPLETE, not a silent pass.
        return [_check_runner().incomplete_marker(
            "stage 'text_lock' proofing check could not run: "
            'the bound narration at ' + rel + ' could not be '
            'read (v2.11, Class M1, F-29)')]
    allow = set()
    evidence = entry.get('evidence')
    files = evidence.get('files') if isinstance(evidence, dict) \
        else None
    spec = files.get('proof_allowlist') \
        if isinstance(files, dict) else None
    if isinstance(spec, dict) \
            and isinstance(spec.get('artifact'), str):
        try:
            raw = _artifact_path(base, spec['artifact']).read_text(
                encoding='utf-8')
            try:
                allow = {str(x).lower() for x in json.loads(raw)}
            except ValueError:
                allow = {ln.strip().lower()
                         for ln in raw.splitlines() if ln.strip()}
        except (OSError, ValueError):
            pass  # the binding itself is _evidence_errors' call
    import importlib.util
    tool = Path(__file__).resolve().parents[3] \
        / 'FROZEN_FORMAT_V1' / 'tools' / 'proof_narration.py'
    spec_m = importlib.util.spec_from_file_location(
        'proof_narration', tool)
    module = importlib.util.module_from_spec(spec_m)
    spec_m.loader.exec_module(module)
    violations, _notes = module.proof(narration, allow)
    return ["stage 'text_lock' narration fails the A4 proof: "
            + v for v in violations]


def _quote_plan_errors(base, entry):
    """Rule X7's mechanical half (v2.10, lab F-QUOTE-1).

    The fidelity model binds every QuoteCard's text to the
    locked narration (validator A3) — a verbatim source
    quote the narration never speaks has no QuoteCard path.
    In the lab that failure surfaced only at scene stage,
    AFTER text_lock and voice were sealed, because nothing
    at text stage asked what the episode planned to quote.
    X7 is the forcing function: its attestation ('done' —
    na is never valid for X7) declares the planned quotes,
    and the entry's evidence binds a 'quotes_plan' file (a
    JSON list of {text, source}, hash-bound like every
    evidence file); this check verifies each planned
    quotation against the bound narration HERE, at text
    lock: it must align as a contiguous passage under A3's
    own alignment (validate_shotlist._align_passage) and
    must not drop a negation that governs it (A3's coverage
    rule, narrowed at v2.12 — X7-A3: clause-local, via
    validate_shotlist._dropped_negation).

    v2.11 (Class C, item 13): the plan binding is required
    text_lock data, with no attestation-date trigger and
    no opt-in — the check runs whenever X7 binds the entry
    (`_x7_binds`; before this batch it borrowed the
    proofing era's date and let a dateless entry escape).
    An unbound plan records INCOMPLETE (Batch 1, F-28); a
    bound-but-malformed plan fails closed. The narration
    is the entry's seal-bound artifact, identified by the
    binding: the filename-suffix path that let a narration
    not ending in .md escape is deleted, and byte_source
    is no substitute for the bound narration — an absent
    one records INCOMPLETE (F-26)."""
    if not _x7_binds(entry):
        return []
    plan, errors = _declared_quote_plan(base, entry)
    if plan is None:
        return errors
    P = "stage 'text_lock' quotes_plan"
    rel = entry.get('artifact')
    if not isinstance(rel, str):
        return []
    try:
        narration = _artifact_path(base, rel).read_text(
            encoding='utf-8')
    except (OSError, ValueError):
        # v2.11 (Class M1, F-26): the plan is bound but the
        # narration it must be checked against cannot be read
        # — the comparison could not run. INCOMPLETE (the
        # binding's own integrity remains _evidence_errors'
        # call, as before).
        return [_check_runner().incomplete_marker(
            P + ' check could not run: the bound narration at '
            + rel + ' could not be read (v2.11, Class M1, '
            'F-26)')]
    tools_dir = Path(__file__).resolve().parents[3] \
        / 'FROZEN_FORMAT_V1' / 'tools'
    sys.path.insert(0, str(tools_dir))
    import importlib.util
    spec_m = importlib.util.spec_from_file_location(
        'validate_shotlist', tools_dir / 'validate_shotlist.py')
    module = importlib.util.module_from_spec(spec_m)
    spec_m.loader.exec_module(module)
    locked_toks = narration.split()
    errors = []
    for q in plan:
        shown_toks = q['text'].split()
        found = module._align_passage(shown_toks, locked_toks)
        if found is None:
            errors.append(
                P + ': planned quote is not a contiguous '
                'passage of the locked narration: "'
                + q['text'][:80] + '" — it cannot become a '
                'QuoteCard (A3 binds quote text to the '
                'narration); fix it at text lock, not at '
                'scene stage (v2.10, lab F-QUOTE-1)')
            continue
        j0, groups = found
        span = max((g[1][-1] for g in groups), default=-1) + 1
        # v2.12 (X7-A3 narrowing): the negation scan is the
        # validator's own _dropped_negation — one
        # implementation for both carriers of the heuristic;
        # only a negation in the quote's own clause segment
        # governs it.
        bad = module._dropped_negation(locked_toks, j0, span)
        if bad is not None:
            errors.append(
                P + ': planned quote drops the negation '
                + repr(bad) + ' of its locked '
                'sentence — a quotation may not reverse '
                'the sentence\'s meaning (v2.10, X7; A3 '
                'negation coverage)')
    return errors


# ------------------------------------------------------------------
# The ONE shared per-stage check set (v2.11, Class M2, item 10).
#
# Until this batch the three verdict paths assembled their own
# lists: verify_stage ran the stage rules + evidence + the
# text_lock trio, record_stage ran only the stage rules +
# evidence (a fabricated-quote packet RECORDED clean and failed
# only later, at verify), and the transition path
# (_previous_stage_errors) ran only the stage rules. A check
# added to one path silently did not exist on the others.
#
# STAGE_CHECKS is the single registry: every adapter takes
# (record, stage, entry, base, record_path) and returns error
# strings. record_stage, _previous_stage_errors and
# verify_stage ALL call stage_check_errors — there is no second
# assembly left to bypass. (Batch 17, B17-10c: the former
# quotes adapter is DELETED — it had returned []
# unconditionally since Batch 15 moved X5's mechanical half
# into stage_rule_errors; the live quote checks are
# _stage_check_proof and _stage_check_quote_plan, and the
# CONTROL-PLAN "seal:quotes" row is deleted with it. No live
# consumer existed: the adapter's only output was the empty
# list on every path.) The verify-only whole-record checks
# (_all_artifacts_errors, _chain_errors, _date_errors,
# _receipt_chain_errors) stay verify-side: they are properties
# of the whole record, not of one stage entry. status() stays
# on stage_rule_errors alone — it is a display surface, not a
# verdict path.
# ------------------------------------------------------------------

def _stage_check_rules(record, stage, entry, base,
                       record_path=None):
    return stage_rule_errors(record, stage, entry, base=base,
                             record_path=record_path)


def _stage_check_evidence(record, stage, entry, base,
                          record_path=None):
    return _evidence_errors(base, stage, entry,
                            ep_num=_record_episode_number(record))


def _stage_check_proof(record, stage, entry, base,
                       record_path=None):
    if stage != 'text_lock':
        return []
    return _proof_errors(base, entry)
def _stage_check_quote_plan(record, stage, entry, base,
                       record_path=None):
    if stage != 'text_lock':
        return []
    return _quote_plan_errors(base, entry)
STAGE_CHECKS = (
    _stage_check_rules,
    _stage_check_evidence,
    _stage_check_proof,
    _stage_check_quote_plan,
)


def stage_check_errors(record, stage, entry, base=None,
                       record_path=None):
    """The shared complete per-stage check set — the ONLY
    assembly the record, transition and verify paths run
    (v2.11, Class M2, item 10).

    Closed packets (docs/ledger/closed-packets.json) are the
    one carve-out, and it is total: for a closed record this
    set is empty — no rule is re-derived, no receipt is
    re-judged against today's gate code, no register row is
    consulted. The verdict for a closed stage is carried by
    verify_stage's hash family instead (the stage artifact's
    recorded SHA-256, _all_artifacts_errors over every
    recorded stage, _chain_errors, _date_errors,
    _receipt_chain_errors) — every one of which compares the
    record against its own recorded hashes and the bytes on
    disk, and none of which reads today's gate code.
    """
    closed, closed_errors = _closed_packet_paths()
    if closed_errors:
        return list(closed_errors)
    if closed and _is_closed_packet(record_path):
        return []
    errors = []
    for check in STAGE_CHECKS:
        errors.extend(check(record, stage, entry, base,
                            record_path))
    return errors


def _byte_source_errors(base, stage, entry):
    """Byte-source verification boundary (R5-#5).

    Honest boundary, stated plainly: the gate does NO network
    I/O. When a byte_source names a LOCAL path (``local_path``
    or ``path``), or its named release asset is already present
    beside the record, those bytes are hashed against the
    entry here. When it names only a remote release whose bytes
    are not present locally, the entry is reported by status()
    as 'in-release' and is UNVERIFIED IN THIS RUN — fetching is
    the caller's job, never the gate's.
    """
    src = entry.get('byte_source') if isinstance(entry, dict) else None
    if not isinstance(src, dict):
        return []
    candidates = []
    for key in ('local_path', 'path'):
        if isinstance(src.get(key), str):
            candidates.append(Path(base) / src[key])
    if isinstance(src.get('asset'), str):
        candidates.append(Path(base) / src['asset'])
    errors = []
    for cand in candidates:
        if cand.is_file() \
                and _digest(cand.read_bytes()) != entry.get('sha256'):
            errors.append(
                "stage '" + stage + "' byte_source bytes at " +
                str(cand) + ' do not match the recorded SHA-256 — '
                'the sealed bytes are not the bytes the source '
                'names (R5-#5)')
    return errors


def _all_artifacts_errors(record, base):
    """Recursive re-hash (R4-F): EVERY recorded stage's artifact
    is re-hashed, not only the stage under check — a tampered
    early artifact invalidates the chain's later seals. An
    absent artifact with a recorded byte_source is the
    in-release case, not an integrity failure; its locally
    present bytes are still hash-checked (_byte_source_errors).
    """
    errors = []
    stages = record.get('stages', {})
    if not isinstance(stages, dict):
        return errors
    for stage in STAGES:
        entry = stages.get(stage)
        if not isinstance(entry, dict):
            continue
        errors.extend(_byte_source_errors(base, stage, entry))
        try:
            p = _artifact_path(base, entry.get('artifact'))
        except (ValueError, TypeError):
            errors.append("stage '" + stage + "' artifact path is "
                          'invalid: ' + str(entry.get('artifact')))
            continue
        if not p.is_file():
            if not isinstance(entry.get('byte_source'), dict):
                errors.append(
                    "stage '" + stage + "' artifact is missing: " +
                    str(p) + ' — every recorded stage is re-hashed '
                    'at verify time (R4-F)')
            continue
        if _digest(p.read_bytes()) != entry.get('sha256'):
            errors.append(
                "stage '" + stage + "' artifact has changed since "
                'it was recorded (SHA-256 mismatch): ' + str(p) +
                ' — every recorded stage is re-hashed at verify '
                'time (R4-F)')
    return errors


def verify_stage(path, stage):
    """Raise ValueError unless `stage` is recorded, intact and rule-clean."""
    if stage not in STAGES:
        raise ValueError('Unknown episode stage: ' + str(stage))
    record = load(path)
    base = Path(path).parent
    entry = record.get('stages', {}).get(stage)
    if not entry:
        raise ValueError(
            "Stage rules: stage '" + stage + "' is not recorded in the episode "
            'state record (' + str(path) + ').')
    p = _artifact_path(base, entry['artifact'])
    if not p.is_file():
        # Absent artifact: with a recorded byte_source this is
        # the in-release case, not an integrity failure — the
        # same boundary _all_artifacts_errors applies (the
        # sealed bytes live in the named release; the gate has
        # no network and verifies them at the publication
        # boundary instead). The stage's rule errors below
        # still run and may BLOCK on bindings they cannot
        # resolve. Without a byte_source, an absent artifact
        # fails closed as before. A PRESENT artifact whose hash
        # differs always fails (next check).
        if not isinstance(entry.get('byte_source'), dict):
            raise ValueError(
                "Stage rules: the recorded '" + stage + "' artifact is missing or "
                'has changed since it was recorded: ' + str(p) +
                _byte_source_note(entry))
    elif _digest(p.read_bytes()) != entry['sha256']:
        raise ValueError(
            "Stage rules: the recorded '" + stage + "' artifact is missing or "
            'has changed since it was recorded: ' + str(p) +
            _byte_source_note(entry))
    errors = stage_check_errors(record, stage, entry, base=base,
                                record_path=path)
    errors.extend(_all_artifacts_errors(record, base))
    errors.extend(_chain_errors(record))
    errors.extend(_date_errors(record))
    errors.extend(_receipt_chain_errors(record))
    if errors:
        raise ValueError(
            "Stage rules: stage '" + stage + "' violates hard rules: " +
            '; '.join(errors))
    return stage


def status(path):
    record = load(path)
    base = Path(path).parent
    out = {}
    for stage in STAGES:
        entry = record.get('stages', {}).get(stage)
        if not entry:
            out[stage] = 'missing'
            continue
        p = _artifact_path(base, entry['artifact'])
        if not p.is_file():
            # Item N (audit 2026-11-22): a markerless record's stages
            # are rules-vacuous by construction; say so, and say when
            # absent bytes live in a named release instead of a bare
            # STALE.
            out[stage] = ('in-release'
                          if isinstance(entry.get('byte_source'), dict)
                          else 'STALE')
        elif not stage_valid(record, base, stage):
            out[stage] = 'STALE'
        elif _is_closed_packet(path):
            # Closed packet: hash-only. The artifact hash
            # above is the verdict; today's gate code never
            # re-judges a closed stage (era deletion).
            out[stage] = 'recorded'
        else:
            # Rule-cleanliness (R5-#11): 'recorded' means the
            # entry is intact AND hard-rule clean; a rule-dirty
            # entry reports a distinct blocked state naming the
            # failing rules, never a plain 'recorded'.
            errs = stage_rule_errors(record, stage, entry,
                                     base=base, record_path=path)
            if not errs:
                out[stage] = 'recorded'
            else:
                # Only the first rule id in each error's
                # head (before its colon: "stage 'topic'
                # T6 demand evidence:", "stage
                # 'comparison' attestation M2 is not
                # accepted:") names the blocking rule;
                # ids merely cited in the body (e.g.
                # T6's suffix pointing at docs/RULES.md
                # K25 for the floor numbers) are
                # references, not blockers.
                named = sorted({
                    m.group(1) for err in errs
                    for m in [re.search(
                        r'\b([A-Z]\d{1,2})\b',
                        err.split(':', 1)[0])]
                    if m})
                out[stage] = ('blocked: ' + ', '.join(named)
                              if named else 'blocked')
    return out


def _previous_stage_errors(record, base, prev, record_path=None):
    """The ONE previous-stage validation (audit 2026-11-22, item G).

    record_stage and verify_previous both call this, so what
    recording accepted is exactly what the transition gate later
    demands: the previous entry exists, its artifact is present
    and hash-intact, and the entry passes the ONE shared check
    set (v2.11, Class M2, item 10: stage_check_errors — the same
    set record and verify run, so a fabricated quote now fails
    at the transition exactly as at verify).
    """
    entry = record.get('stages', {}).get(prev)
    if not entry:
        return ["the previous stage '" + prev + "' is not recorded"]
    p = _artifact_path(base, entry['artifact'])
    if not p.is_file():
        return ["the recorded '" + prev + "' artifact is missing: " +
                str(p) + _byte_source_note(entry)]
    if _digest(p.read_bytes()) != entry['sha256']:
        return ["the recorded '" + prev + "' artifact has changed since "
                'it was recorded (SHA-256 mismatch): ' + str(p)]
    return stage_check_errors(record, prev, entry, base=base,
                              record_path=record_path)


def verify_previous(path, transition):
    """Raise ValueError unless the stage before `transition` is recorded and intact."""
    if transition not in PREVIOUS:
        raise ValueError('Unknown gated transition: ' + str(transition))
    record = load(path)
    base = Path(path).parent
    prev = PREVIOUS[transition]
    errors = _previous_stage_errors(record, base, prev, record_path=path)
    if errors:
        raise ValueError(
            "Stage gate: cannot run " + transition + " - the recorded '" +
            prev + "' stage is missing or violates hard rules: " +
            '; '.join(errors) +
            '. Record it first; off-pipeline work is invalid (AGENTS.md).')
    chain = _chain_errors(record)
    if chain:
        raise ValueError(
            "Stage gate: cannot run " + transition + ' - ' +
            '; '.join(chain))
    dates = _date_errors(record)
    if dates:
        raise ValueError(
            "Stage gate: cannot run " + transition + ' - ' +
            '; '.join(dates))
    seals = _receipt_chain_errors(record)
    if seals:
        raise ValueError(
            "Stage gate: cannot run " + transition + ' - ' +
            '; '.join(seals))
    integrity = _all_artifacts_errors(record, base)
    if integrity:
        raise ValueError(
            "Stage gate: cannot run " + transition + ' - ' +
            '; '.join(integrity))
    return prev


def record_stage(path, stage, artifact, recorded_by, on=None,
                 checks=None, attestations=None, cold_review=None,
                 stills_review=None, byte_source=None, evidence=None,
                 backfill_register=None, preflight=None,
                 library_version=None, factual_review=None,
                 catalogue_topic=None, catalogue_path=None,
                 demand_evidence=None, line_checklist=None,
                 comparison_evidence=None,
                 claim_verification=None):
    if stage not in STAGES:
        raise ValueError('Unknown episode stage: ' + str(stage))
    path = Path(path)
    base = path.parent
    if path.exists():
        # Batch 16 (Class S, A1): the planted-seal refusal
        # runs on the RAW entry before load() — a planted
        # file's chain digest is invalid by construction,
        # so load() would report only a generic alteration
        # and the plant would never be named. An entry for
        # THIS stage carrying a sealed_on without the
        # complete prior-seal shape (artifact + sha256 +
        # prev_digest + recorded_by — verified present on
        # every shipped episode's entries) is refused here,
        # by name; everything else falls through to load().
        try:
            _raw = json.loads(path.read_bytes().decode('utf-8'))
        except Exception:
            _raw = None
        _raw_entry = (_raw.get('stages', {}).get(stage)
                      if isinstance(_raw, dict) else None)
        if isinstance(_raw_entry, dict) \
                and isinstance(_raw_entry.get('sealed_on'), str) \
                and _raw_entry['sealed_on'].strip() \
                and not (
                    isinstance(_raw_entry.get('artifact'), str)
                    and isinstance(_raw_entry.get('sha256'), str)
                    and 'prev_digest' in _raw_entry
                    and isinstance(_raw_entry.get('recorded_by'),
                                   str)):
            raise ValueError(
                "Cannot record stage '" + stage + "': the "
                'existing entry carries a sealed_on ('
                + _raw_entry['sealed_on'] + ') but is not a '
                'complete prior seal (it lacks the '
                'artifact/sha256/prev_digest/recorded_by '
                'shape a real seal carries) — a planted '
                'first seal is refused, not preserved '
                '(v2.11 Batch 16, Class S, A1)')
        record = load(path)
    else:
        record = {'schema': SCHEMA, 'episode': base.name, 'stages': {},
                  'stage_rules': RULES_MARKER}
    # Library pin (architecture migration step 6, synthesis
    # §5/§10): an episode renders against ONE pinned library
    # version, named at the top level of its record. The pin
    # is set at creation (or adopted by the first record call
    # that names one) and is immutable afterwards — a
    # different version on a later record is refused, never
    # silently re-pinned. The field rides inside the sealed
    # record, so the state seal covers it; records without
    # the field (every episode sealed before lib-2.12) are
    # untouched and check exactly as before.
    if library_version is not None:
        if not isinstance(library_version, str) \
                or not library_version.strip():
            raise ValueError(
                'library_version must be a non-empty tag string')
        pinned = record.get('library_version')
        if pinned is not None and pinned != library_version:
            raise ValueError(
                "Cannot record stage '" + stage + "': this "
                'episode is pinned to library ' + repr(pinned)
                + '; refusing to re-pin to '
                + repr(library_version) + ' mid-episode')
        record['library_version'] = library_version
    # Round 8 (re-attack 4, D-NEW1): a record whose slug
    # claims an episode number the canonical catalogue
    # already lists as PUBLISHED is refused at the
    # identity-establishing step (a fresh record, or its
    # topic stage) — a published identity is a refusal,
    # not a downgrade. Without this, a packet claiming
    # e14 while episode 15 is in production keys every
    # episode-keyed mandate (catalogue marking, audio
    # seal, root-fix binding) to episode 14 and switches
    # them off. Judged only where identity is
    # established, so corrections to a published
    # episode's later stages are untouched; the
    # catalogue is read best-effort (an unreadable
    # catalogue is bound by the seal-side checks, not
    # by this refusal).
    _claimed_ep = _record_episode_number(record)
    if _claimed_ep is not None and (
            stage == 'topic' or not record.get('stages')):
        try:
            _cat_doc = json.loads(
                _canonical_catalogue_path().read_text(
                    encoding='utf-8'))
        except (OSError, ValueError):
            _cat_doc = None
        if isinstance(_cat_doc, dict):
            _pub_ns = [e.get('n')
                       for e in _cat_doc.get('published') or []
                       if isinstance(e, dict)
                       and isinstance(e.get('n'), int)]
            if _pub_ns and _claimed_ep <= max(_pub_ns):
                raise ValueError(
                    "Cannot record stage '" + stage
                    + "': this record's episode identity "
                    + repr(record.get('episode'))
                    + ' claims episode ' + str(_claimed_ep)
                    + ', which the series catalogue '
                    'already lists as published (latest '
                    'published episode '
                    + str(max(_pub_ns)) + ') — a slug '
                    'claiming a published episode number '
                    'is a refusal, not a downgrade to '
                    'that episode\'s era (gate fix '
                    'round 8)')
    art = _artifact_path(base, artifact)
    if not art.is_file():
        raise ValueError('Stage artifact missing: ' + str(art))
    if path.exists():
        # Recording runs the integrity scan over every already
        # recorded stage (R4-F, record-side): a tampered earlier
        # artifact blocks new seals over it.
        integrity = [e for e in _all_artifacts_errors(record, base)
                     if not e.startswith("stage '" + stage + "'")]
        if integrity:
            raise ValueError(
                "Cannot record stage '" + stage + "': the record's "
                'earlier stages fail the integrity scan: ' +
                '; '.join(integrity))
    prev = PREVIOUS.get(stage)
    prev_entry = record.get('stages', {}).get(prev) if prev else None
    if prev:
        # Item G: recording demands exactly what the transition
        # gate will demand later — existence, hash AND rules.
        prev_errors = _previous_stage_errors(record, base, prev,
                                             record_path=path)
        if prev_errors:
            raise ValueError(
                "Cannot record stage '" + stage + "': the previous stage '" +
                prev + "' is missing or invalid: " + '; '.join(prev_errors))
    entry_date = on or _today().isoformat()
    # Round 7: a caller handing the date as a date /
    # datetime instance means that day — normalise it
    # to its ISO string so the stored entry carries a
    # clean declared date and every check below (era,
    # backfill, monotonicity) judges the real day
    # instead of refusing the value's shape.
    if isinstance(entry_date, datetime):
        entry_date = entry_date.date().isoformat()
    elif isinstance(entry_date, date):
        entry_date = entry_date.isoformat()
    parsed = _parse_date(entry_date)
    # Round 4, E-F: the production marking. A topic
    # stage IS the start of production; the recording
    # must carry the episode's catalogue topic + the
    # catalogue path (era deletion family 4: always),
    # and the marking (catalogue_check.start_production)
    # is applied below as part of this record — before
    # this round no tool wrote `in_production` at all,
    # so the EndCard gate's SELF_TEASE prong judged a
    # field nothing set and an episode could promise
    # itself. The pair is refused on any other stage.
    if stage != 'topic' and (catalogue_topic is not None
                             or catalogue_path is not None):
        raise ValueError(
            "Cannot record stage '" + stage + "': the "
            'catalogue production marking belongs to the '
            'topic stage only (round 4, E-F)')
    if stage == 'topic':
        if (catalogue_topic is None) != \
                (catalogue_path is None):
            raise ValueError(
                "Cannot record stage 'topic': "
                '--catalogue-topic and --series-catalogue '
                'come as a pair (round 4, E-F)')
        if catalogue_topic is None:
            raise ValueError(
                "Cannot record stage 'topic': a topic "
                'stage must mark the episode in '
                'production in the series catalogue — '
                'pass catalogue_topic + catalogue_path '
                '(round 4, E-F)')
    if parsed is not None:
        if parsed > _today():
            raise ValueError(
                "Cannot record stage '" + stage + "': date " + entry_date +
                ' is in the future — backdating and postdating are both '
                'closed (audit 2026-11-22, finding 5)')
        prev_date = _parse_date(prev_entry.get('date')) if prev_entry else None
        if prev_date is not None and parsed < prev_date:
            raise ValueError(
                "Cannot record stage '" + stage + "': date " + entry_date +
                " precedes the previous stage '" + prev + "' date " +
                prev_entry['date'] + ' — stage dates are monotone; a '
                're-sealed historical entry keeps its date visible next '
                'to its sealed_on (audit 2026-11-22, finding 5)')
    # Era deletion: recording into any open record
    # stamps the stage-rules marker — there is no
    # legacy form to keep (closed packets refuse
    # recording outright, below).
    record['stage_rules'] = RULES_MARKER
    # First-seal governance (شورا decision, 2026-11-24): the
    # first seal is a full UTC timestamp, stored immutably at
    # first recording; re-recording a stage preserves the
    # original seal, so applicability never moves on a re-seal.
    existing_entry = record.get('stages', {}).get(stage)
    if isinstance(existing_entry, dict) \
            and isinstance(existing_entry.get('sealed_on'), str) \
            and existing_entry['sealed_on'].strip():
        # Batch 16 (Class S, verify-a A1): a first seal is
        # preserved only when the existing entry IS a
        # structurally complete prior seal (artifact +
        # sha256 + prev_digest + recorded_by — the shape
        # record_stage itself writes). An entry carrying
        # a bare sealed_on (a planted placeholder: a date
        # and some checks, no artifact binding) is not a
        # seal to preserve — recording over it would
        # launder the planted date into the new entry's
        # governance era. Refuse, loudly.
        complete_seal = (
            isinstance(existing_entry.get('artifact'), str)
            and isinstance(existing_entry.get('sha256'), str)
            and 'prev_digest' in existing_entry
            and isinstance(existing_entry.get('recorded_by'),
                           str))
        if not complete_seal:
            raise ValueError(
                "Cannot record stage '" + stage + "': the "
                'existing entry carries a sealed_on ('
                + existing_entry['sealed_on'] + ') but is '
                'not a complete prior seal (it lacks the '
                'artifact/sha256/prev_digest/recorded_by '
                'shape a real seal carries) — a planted '
                'first seal is refused, not preserved '
                '(v2.11 Batch 16, Class S, A1)')
        first_seal = existing_entry['sealed_on']
    else:
        # C2 (Batch 15): a NEW entry's first seal is the
        # module clock, always — the real clock in
        # production (the injectable override exists only
        # for tests; the CLI exposes no clock control).
        # The caller's --date is the
        # declared production date (kept in `date`, checked
        # monotone + not-future above) — it is NOT the seal:
        # a caller-chosen seal let a dirty lock sealed "at"
        # 2026-11-24 claim a pre-governance era its content
        # never had. Era derives from the first seal's
        # recorded content (the receipt chain), and the
        # seal itself is now a fact, not a claim.
        first_seal = _now().isoformat(
            timespec='seconds')
    entry = {
        'artifact': artifact,
        'sha256': _digest(art.read_bytes()),
        'date': entry_date,
        'recorded_by': recorded_by,
        'sealed_on': first_seal,
        'prev_digest': (_entry_digest(prev_entry)
                        if prev_entry is not None else None)}
    if preflight is not None:
        # D6 machine binding: {artifact, sha256} of the preflight
        # record carrying the window-gate results.
        pf = _artifact_path(base, preflight)
        if not pf.is_file():
            raise ValueError('Preflight record missing: ' + str(pf))
        entry['preflight'] = {'artifact': preflight,
                              'sha256': _digest(pf.read_bytes())}
    if stage == 'scene_sample':
        # Batch 17 (B17-2; Hark S-medium): the entry binds
        # the packet's overrides file as it stands at seal
        # time (its hash, or None when absent). The D6
        # excusal honors the file only while it still
        # hashes to this value — a row appended after the
        # seal is inert, where before it retroactively
        # excused the seal's BLOCKED items.
        ov_path = base / 'overrides.json'
        entry['overrides_sha256'] = (
            _digest(ov_path.read_bytes())
            if ov_path.is_file() else None)
    if backfill_register is not None:
        entry['backfill_register'] = backfill_register
    elif isinstance(existing_entry, dict) \
            and existing_entry.get('backfill_register'):
        entry['backfill_register'] = existing_entry['backfill_register']
    if checks is not None:
        entry['checks'] = checks
    if attestations is not None:
        entry['attestations'] = attestations
    if cold_review is not None:
        entry['cold_review'] = cold_review
    if stills_review is not None:
        entry['stills_review'] = stills_review
    if factual_review is not None:
        entry['factual_review'] = factual_review
    if demand_evidence is not None:
        entry['demand_evidence'] = demand_evidence
    # E19 defect fix: the comparison floor (M1) and X8 judges
    # read entry['comparison_evidence'] /
    # entry['claim_verification'], but the recorder had no
    # way to bind either — the first episode under both
    # rules could not seal comparison or text_lock at all.
    if comparison_evidence is not None:
        entry['comparison_evidence'] = comparison_evidence
    if claim_verification is not None:
        entry['claim_verification'] = claim_verification
    if line_checklist is not None:
        entry['line_checklist'] = line_checklist
    if byte_source is not None:
        if not isinstance(byte_source, dict) \
                or not byte_source.get('repo') \
                or not byte_source.get('tag'):
            raise ValueError(
                'byte_source must name at least the repo and release tag '
                'holding the sealed bytes')
        entry['byte_source'] = byte_source
    if evidence is not None:
        files = {}
        for name, rel in evidence.items():
            if name == 'reviewer':
                continue
            fpath = _artifact_path(base, rel)
            if not fpath.is_file():
                raise ValueError('Evidence file missing: ' + str(fpath))
            files[name] = {'artifact': rel,
                           'sha256': _digest(fpath.read_bytes())}
        entry['evidence'] = {'files': files,
                             'reviewer': evidence.get('reviewer')}
    # v2.12 item 6 (root fix): the recorder refuses absolute
    # binding paths at record time, across every bound field
    # the caller supplies — an absolute binding seals the
    # sealing machine's directory layout into the record, and
    # the seal then verifies only on that machine (the E12
    # voice defect). The stage artifact, the preflight path
    # and the evidence paths already refuse absolutes through
    # _artifact_path above; checks and the review kits are
    # stored verbatim, so they are scanned here.
    for label, structure in (('checks', checks),
                             ('cold_review', cold_review),
                             ('stills_review', stills_review),
                             ('factual_review', factual_review),
                             ('demand_evidence',
                              demand_evidence),
                             ('comparison_evidence',
                              comparison_evidence),
                             ('claim_verification',
                              claim_verification),
                             ('line_checklist',
                              line_checklist)):
        absolute = _absolute_binding_paths(structure)
        if absolute:
            raise ValueError(
                "Cannot record stage '" + stage + "': " + label +
                ' carries an absolute binding path (' +
                '; '.join(absolute) + ') — bindings are '
                'recorded packet-relative (v2.12 item 6)')
    if stage == 'scene_sample' \
            and (cold_review is not None
                 or stills_review is not None):
        raise ValueError(
            "Cannot record stage 'scene_sample': the "
            "scene_sample stage runs on the one sample "
            "path, whose review is the "
            "deterministic pre-cut checks, the D16 factual "
            "pass and the owner's viewing of the finished "
            "film — the sample-stage web review (D13/D14) "
            "was removed, not made optional (programme "
            "item (m); docs/STAGE_RULES.md, D13/D14). Web "
            "review is kept for the final film only "
            "(full_render, F7/F8)")
    if _is_closed_packet(path):
        raise ValueError(
            "Cannot record stage '" + stage + "': the packet at " +
            str(path) + ' is closed (docs/ledger/closed-packets.json) '
            '— a closed packet is verified by its recorded artifact '
            'hashes only and is never rewritten (architecture-audit '
            'synthesis, 2026-12-03, migration step 2)')
    if stage in ('scene_sample', 'full_render'):
        # D6 production path (CR PR #8 6f5): measure the
        # rendered hold from the bound media's frames
        # NOW, before the seal requires it — sample
        # scope (subjects in the D12 excerpts) at
        # scene_sample, complete coverage against the
        # full film at full_render. The section seals
        # into the entry; the gate re-measures the film
        # bytes, so a section that cannot be produced
        # leaves the gate INCOMPLETE (fail-closed).
        # The producer resolves through the SAME
        # resolver the verifier judges with: at
        # full_render that includes the artifact's
        # inputs.preflight_record_sha256 binding, which
        # _bound_preflight does not support (CR PR #8
        # review 6429625073).
        if stage == 'full_render':
            pf_rec, pf_err = \
                _resolve_full_render_preflight(entry, base)
        else:
            pf_rec, pf_err = _bound_preflight(
                entry, base, 'D6', 'no preflight binding')
        if not pf_err and isinstance(pf_rec, dict):
            gates = pf_rec.get('window_gates')
            hold = gates.get('text_hold') \
                if isinstance(gates, dict) else None
            if isinstance(hold, dict) and str(
                    hold.get('status')).upper() == 'PASS':
                scope = ('sample' if stage == 'scene_sample'
                         else 'full')
                section = _produce_rendered_hold(
                    entry, base, pf_rec, scope)
                if section is not None:
                    entry['rendered_hold'
                          if scope == 'sample'
                          else 'rendered_hold_full'] = section
    errors = stage_check_errors(record, stage, entry,
                                base=base, record_path=path)
    if errors:
        raise ValueError(
            "Cannot record stage '" + stage + "': hard-rule violations "
            '(docs/STAGE_RULES.md): ' + '; '.join(errors))
    if stage == 'scene_sample':
        # H4: the seal carries its human-readable diff — what
        # was verified and how, the config hash, the overrides
        # bound to this preflight record, the na answers.
        pf_rec, pf_err = _bound_preflight(
            entry, base, 'D6', 'no preflight binding')
        if not pf_err and isinstance(pf_rec, dict):
            binding = entry.get('preflight')
            want = binding.get('sha256') if isinstance(
                binding, dict) else None
            notes = ['loud override bound to this record ('
                     + str(row.get('by')) + ', '
                     + str(row.get('date')) + '): '
                     + str(row.get('reason'))
                     for row in _load_overrides(base)
                     if isinstance(row, dict)
                     and row.get('gate') == 'D6'
                     and want is not None
                     and row.get('preflight_sha256') == want]
            entry['seal_diff'] = _seal_diff(entry, base, pf_rec,
                                            notes)
    if stage == 'topic' and catalogue_topic is not None:
        # The marking itself, applied only once every
        # record-side check above has passed: the topic
        # leaves the queue into `in_production` in the
        # catalogue file, written in the publication
        # route's own format. A catalogue that refuses
        # (topic published, not queued, another episode
        # in production) refuses the record — nothing is
        # sealed over an unmarked production.
        cat_path = Path(catalogue_path)
        if not cat_path.is_absolute():
            cat_path = base / cat_path
        # The marking binds the CANONICAL
        # catalogue and a topic that belongs
        # to THIS record (gate fix rounds 6-8;
        # era deletion family 4: always).
        try:
            cat_doc = json.loads(
                cat_path.read_text(encoding='utf-8'))
        except (OSError, ValueError) as exc:
            raise ValueError(
                "Cannot record stage 'topic': the series "
                'catalogue at ' + str(cat_path) + ' cannot '
                'be read for the production marking: '
                + str(exc)) from exc
        if cat_path.resolve() \
                != _canonical_catalogue_path().resolve():
            raise ValueError(
                "Cannot record stage 'topic': the "
                'production marking binds the canonical '
                'series catalogue ('
                + str(_canonical_catalogue_path())
                + '), not ' + str(cat_path)
                + ' — a marking written anywhere else '
                'marks nothing the seal or the '
                'publication route will read (gate fix '
                'round 6)')
        _slug = str(record.get('episode') or '')
        _slug_tokens = {
            t for t in re.split(r'[^a-z0-9]+',
                                _slug.lower())
            if t and not re.fullmatch(r'e\d+', t)}
        _topic_tokens = {
            t for t in re.split(
                r'[^a-z0-9]+',
                str(catalogue_topic).lower())
            if t and t not in ('the', 'of', 'a', 'an')}
        # Round 8 (re-attack 3, H3/H7): two round-6
        # shapes closed. (H7) The tripwire ran only
        # when the slug yielded an episode number, so
        # an eNN-less slug ('bank-holiday-1933') was
        # permanently exempt from the binding it most
        # needed; the binding now runs for every slug
        # carrying an INTERPRETABLE identity — a year
        # token, or a token the catalogue's own topics
        # use. A slug with no such token (a bare temp
        # name) is identity-less in the round-6 sense:
        # it has nothing for a topic to contradict,
        # and the canonical-path binding above plus
        # the era's pair demand still hold it. (H3)
        # Any one shared token used to bind, so
        # 'First Bank of the United States, 1791'
        # marked e15-bank-holiday on the word 'bank'
        # alone. The shared token must now be
        # DISTINGUISHING: a year both sides carry, or
        # a word few of the catalogue's own topics
        # carry (document frequency <= 2 over the
        # published + queue + in-production topics —
        # the catalogue is the authority on which of
        # its words are generic: 'bank' and 'panic'
        # recur across the series, 'holiday' names
        # one episode). And when the slug carries a
        # year, the topic must carry the same year —
        # a 1933 slug cannot mark an 1869 topic on a
        # shared word.
        def _tokset(text):
            return {
                t for t in re.split(
                    r'[^a-z0-9]+', str(text).lower())
                if t and t not in ('the', 'of', 'a',
                                   'an')}
        _df = {}
        for _sec in ('published', 'queue'):
            for _e in cat_doc.get(_sec) or []:
                if isinstance(_e, dict) \
                        and isinstance(
                            _e.get('topic'), str):
                    for _t in _tokset(_e['topic']):
                        _df[_t] = _df.get(_t, 0) + 1
        _ip = cat_doc.get('in_production')
        if isinstance(_ip, dict) \
                and isinstance(_ip.get('topic'), str):
            for _t in _tokset(_ip['topic']):
                _df[_t] = _df.get(_t, 0) + 1

        def _is_year(tok):
            return len(tok) == 4 and tok.isdigit() \
                and 1500 <= int(tok) <= 2099
        _slug_years = {t for t in _slug_tokens
                       if _is_year(t)}
        _topic_years = {t for t in _topic_tokens
                        if _is_year(t)}
        _interpretable = bool(_slug_years) or any(
            t in _df for t in _slug_tokens)
        if _interpretable and _slug_years \
                and _topic_years \
                and not (_slug_years & _topic_years):
            raise ValueError(
                "Cannot record stage 'topic': the "
                'catalogue topic '
                + repr(catalogue_topic)
                + ' carries year '
                + repr(sorted(_topic_years))
                + ' but this record\'s episode '
                'identity ' + repr(_slug)
                + ' carries '
                + repr(sorted(_slug_years))
                + ' — a marking names the episode it '
                'belongs to, year included (gate fix '
                'round 8)')
        if _interpretable:
            _shared = _slug_tokens & _topic_tokens
            _distinguishing = {
                t for t in _shared
                if t in _slug_years
                or _df.get(t, 0) <= 2}
            if not _distinguishing:
                raise ValueError(
                    "Cannot record stage 'topic': the "
                    'catalogue topic '
                    + repr(catalogue_topic)
                    + ' shares no distinguishing token '
                    'with this record\'s episode identity '
                    + repr(_slug)
                    + ' — the token(s) it shares ('
                    + repr(sorted(_shared))
                    + ') are generic across the series '
                    'catalogue, and a generic word cannot '
                    'bind a marking to an episode (gate '
                    'fix round 8; round 6 required any '
                    'shared token)')
        try:
            cat_doc = _catalogue_check().start_production(
                cat_doc, catalogue_topic)
        except ValueError as exc:
            raise ValueError(
                "Cannot record stage 'topic': " + str(exc)
            ) from exc
        cat_path.write_text(
            json.dumps(cat_doc, indent=1,
                       ensure_ascii=False) + '\n',
            encoding='utf-8')
    record.setdefault('stages', {})[stage] = entry
    record['state_sha256'] = _seal(record)
    path.write_bytes(_encode(record))
    return record


def discover(start):
    p = Path(start)
    if p.is_file():
        p = p.parent
    for depth, candidate in enumerate((p, *p.parents)):
        if depth > MAX_WALK:
            break
        f = candidate / STATE_NAME
        if f.is_file():
            return f
    return None


def _legacy_marker(start):
    """The explicit legacy marker near `start`, or None.

    A marker is a ``legacy-no-record.json`` file holding the
    episode name and the reason no state record exists. A marker
    that exists but is malformed fails closed — a broken excuse
    is not an excuse.
    """
    p = Path(start)
    if p.is_file():
        p = p.parent
    for depth, candidate in enumerate((p, *p.parents)):
        if depth > MAX_WALK:
            break
        f = candidate / LEGACY_MARKER
        if f.is_file():
            try:
                data = json.loads(f.read_text(encoding='utf-8'))
            except ValueError:
                data = None
            if not isinstance(data, dict) \
                    or not str(data.get('episode') or '').strip() \
                    or not str(data.get('reason') or '').strip():
                raise ValueError(
                    'Legacy marker ' + str(f) + ' is malformed: it must '
                    'name the episode and the reason no state record '
                    'exists ({"episode": ..., "reason": ...})')
            return f
    return None


def enforce_near(starts, transition):
    """Verify `transition`'s gate against the first state record found near
    any start path. Returns the record path, or None when an explicit
    legacy marker (``legacy-no-record.json``) covers the episode.

    A missing record with no marker raises (audit 2026-11-22,
    finding 2): absence used to disable the gates silently, so a
    typo'd path or a fresh checkout read as "legacy episode".
    """
    for start in starts:
        found = discover(start)
        if found is not None:
            verify_previous(found, transition)
            return found
    for start in starts:
        if _legacy_marker(start) is not None:
            return None
    raise ValueError(
        'Stage gate: no episode state record found near ' +
        ', '.join(str(s) for s in starts) + ' and no ' + LEGACY_MARKER +
        ' marker covers the episode — the gate fails closed rather than '
        'treating a missing record as a legacy episode (audit 2026-11-22)')
