#!/usr/bin/env python3
"""Lean release contract (شورا decision, 2026-12-06) — the ONE
advisory predicate every consumer applies.

Fifteen tier-1 checks block a release (owner-approved
شورا ruling 2026-12-16): only viewer-breaking, factual,
legal or broken-audio/video failures decide; every other
registry check is advisory at release — executed,
reported, fix-next-time. The six categories remain the
reporting shape the tier-1 members sit in. The zoom-framing layer is
ADVISORY: executed and reported, never blocking. Face
occlusion (landmark-eye / landmark-mouth / area /
unregistered / no-face-registered) was advisory until
E21 correction round 2 (owner 2026-12-15, quote plates
over Nixon's eyes/mouth shipped under the advisory
marking): from Episode 21 it BLOCKS. Sealed records of
episodes < 21 keep the advisory excuse they were sealed
under (closed packets are never re-judged); an E21+
record carrying a face_overlap advisory marking excuses
nothing. A preflight record carries
those layers' REAL verdicts plus an `advisory` section
naming the contract; a consumer reads a non-PASS verdict
on such a layer as an advisory finding ONLY when the
marking validates here — contract id, non-empty findings,
the focal/face audit's stamp on every validator finding,
findings covering the record's own sections.

The validator's stamp is matched by its EMISSION SHAPE
(fix round 2, 2026-12-08): the audit's only stamped
emitter (validate_shotlist.py's check_focal_face) ends
each stamped finding with a parenthesised group opening
with the stamp. The original plain-substring test
excused any finding whose text merely CONTAINED the
stamp — a blocking finding naming an asset file
"gone (focal/face audit).jpg" was excused, defeating
the gate (external audit; executed reproduction in
lean_contract_registry_tests.py).

This module is the single definition, by design. It lives
in the frozen tools so both directions can reach it
without crossing the tree boundary either way: the
render path (render_chunks' B17-1 preflight-record check)
imports it as a sibling, and the seal
(TOOLCHAIN/SYSTEM/scripts/python/episode_state.py) loads
it lazily through the same frozen-tools path pattern as
the check runner. The frozen tools never import the
SYSTEM tree, and the seal never re-defines this
predicate — a second definition is how the two
consumers drifted apart in the first place (the seal
excused advisory layers from c7bb683 while the render
path kept refusing them, which blocked the E15 Gate 5
smoke). No checker logic, threshold or audit lives
here: this module only reads a record's `advisory`
section against the record's own sections."""

import re

LEAN_RELEASE_CONTRACT = 'lean-release-contract/2026-12-06'
# WS3 structured record shape marker (red-team landed 1,
# 2026-12-10): the current still_preflight writer stamps
# every seal record with this shape id. Its presence is
# what separates a NEW record (structured findings,
# validator section required, FAIL-only advisory excuse)
# from sealed pre-WS3 history, which keeps the legacy
# stamp path exactly as written. A record without the
# marker is judged as history; a record WITH it may not
# fall back to legacy shapes.
RECORD_SHAPE_STRUCTURED = 'ws3-structured/1'
ADVISORY_LAYERS = frozenset({'zoom_framing'})
# Face occlusion blocks from this episode (E21 round 2).
FACE_OCCLUSION_BLOCKING_FROM_EPISODE = 21
# Layers advisory only in sealed history (< the blocking
# episode); never advisory for a current record.
LEGACY_ADVISORY_LAYERS = frozenset({'face_overlap'})
FOCAL_AUDIT_STAMPS = ('focal/face audit', 'focal-face audit')
# The stamp as the audit actually emits it
# (validate_shotlist.py, check_focal_face — the only
# stamped emitter): a parenthesised group OPENING with
# the stamp at the very END of the finding:
#   "(focal/face audit)"
#   "(focal/face audit, root-fix build)"
#   "(focal/face audit, root-fix build; the E1 Fisher
#    class)"
#   "(focal-face audit, post-E8 fix build; the E8_11
#    class)"
# Anchored to that shape (fix round 2, 2026-12-08): the
# stamp appearing anywhere else — inside a filename,
# in prose, mid-finding — does not mark a finding.
# The qualifier after the comma must be the emitter's
# own shape (', ' + words, ending on a word character):
# punctuation drift — '(focal/face audit,)',
# '(focal/face audit.)', '(focal/face audit; x)' — is
# not an emitted stamp (WS6 punctuation-drift corpus,
# 2026-12-10; the four real forms above are pinned in
# adversarial_corpus_negative_tests.py).
FOCAL_AUDIT_STAMP_RE = re.compile(
    r'\((?:focal/face audit|focal-face audit)'
    r'(?:, [^()]*[^\s(),])?\)$')


def _focal_stamped(finding):
    """Whether `finding` carries the focal/face audit's
    stamp in its emitted shape (see FOCAL_AUDIT_STAMP_RE).
    Legacy string findings only (sealed records written
    before WS3); new findings carry a structural kind.
    """
    return bool(FOCAL_AUDIT_STAMP_RE.search(
        finding.strip()))


# WS3 honest producer (2026-12-10): a finding's advisory
# eligibility is decided on its emitter-set structural
# `kind` + registry `check_id`, NEVER on message text.
# The stamp in the text is now only a human-readable
# label; a filename or shot id that happens to contain
# the stamp words cannot steer the verdict (K3), and the
# writer/consumer shape disagreement verdict 8 proved is
# deleted with the writer's private stamp copy.
ADVISORY_FINDING_KIND = 'focal_face_advisory'
ADVISORY_FINDING_CHECK_IDS = frozenset({
    'focal_face.face_box_shape',
    'focal_face.face_in_frame',
    'focal_face.focal_face_proximity',
})


def finding_advisory_eligible(finding):
    """Whether one validator finding is advisory-eligible.

    A structured finding ({check_id, kind, text}) is
    eligible only when the EMITTER set kind to
    ADVISORY_FINDING_KIND at an advisory-eligible check
    site; its text is never consulted. A legacy string
    finding (sealed pre-WS3 records) keeps the stamp
    shape test so history is judged as it was written.
    Anything else — missing kind, unknown id, wrong
    shape — is blocking."""
    if isinstance(finding, dict):
        return finding.get('kind') == ADVISORY_FINDING_KIND \
            and finding.get('check_id') \
            in ADVISORY_FINDING_CHECK_IDS \
            and isinstance(finding.get('text'), str) \
            and bool(finding['text'].strip())
    if isinstance(finding, str):
        return _focal_stamped(finding)
    return False
# The layers whose FAIL verdict can stand under a
# validated advisory marking. The validator is eligible
# only through its focal/face audit (advisory_marking
# enforces that); every other layer keeps its full force.
ADVISORY_CAPABLE_LAYERS = frozenset(
    {'validator'} | ADVISORY_LAYERS
    | LEGACY_ADVISORY_LAYERS)


def record_episode(record):
    """The episode number a preflight record declares
    (int, or 'e21...' string), else None."""
    ep = record.get('episode') if isinstance(record, dict) \
        else None
    if isinstance(ep, int) and not isinstance(ep, bool):
        return ep
    if isinstance(ep, str):
        m = re.match(r'e(\d+)(?![a-z0-9])',
                     ep.strip().lower())
        if m:
            return int(m.group(1))
    return None


def face_occlusion_blocking(record):
    """Whether face occlusion blocks for this record:
    episode >= 21, or episode undeclared on a new-shape
    record (fail closed — an undeclared current record
    may not buy the legacy excuse). Markerless history
    with no episode keeps its sealed excuse."""
    ep = record_episode(record)
    if ep is not None:
        return ep >= FACE_OCCLUSION_BLOCKING_FROM_EPISODE
    return _new_shape(record)


def advisory_marking(record, layer):
    """The validated lean-contract advisory marking for
    `layer` in a preflight record, or None.

    A marking validates when the record's `advisory`
    section names the lean release contract and carries,
    for this layer, a non-empty findings list of non-empty
    strings. The validator additionally requires every
    listed finding to carry the focal/face audit's own
    stamp in its emitted shape (a parenthesised group
    opening with the stamp at the finding's end —
    _focal_stamped) — the audit's geometric judgements
    are the advisory class; its absence shapes (a
    malformed focal, a dead map focal, an unreadable
    image) carry no stamp and stay blocking, as does
    every other validator check. A finding that merely
    mentions the stamp — inside a filename or in
    prose — is not stamped and stays blocking."""
    if not isinstance(record, dict):
        return None
    adv = record.get('advisory')
    if not isinstance(adv, dict) \
            or adv.get('contract') != LEAN_RELEASE_CONTRACT:
        return None
    layers = adv.get('layers')
    if not isinstance(layers, dict):
        return None
    marking = layers.get(layer)
    if not isinstance(marking, dict):
        return None
    findings = marking.get('findings')
    if not isinstance(findings, list) or not findings:
        return None
    if layer == 'validator':
        # WS3: eligibility on the emitter-set kind +
        # check_id (finding_advisory_eligible); legacy
        # string findings keep the stamp shape test ONLY
        # on markerless (sealed-history) records — a
        # new-shape record carrying string findings is
        # malformed, not legacy (red-team landed 1).
        if _new_shape(record) and not all(
                    isinstance(f, dict) for f in findings):
            return None
        if not all(finding_advisory_eligible(f)
                   for f in findings):
            return None
    elif layer in ADVISORY_LAYERS \
            or layer in LEGACY_ADVISORY_LAYERS:
        if not all(isinstance(f, str) and f.strip()
                   for f in findings):
            return None
    else:
        return None
    # Canonical count (E21 round 2): the writer stamps
    # `count` = len(findings) — the ONE number defects /
    # triage consume (the 95-vs-98 divergence was two
    # hand counts of the same list). A marking whose
    # count disagrees with its own findings is void.
    count = marking.get('count')
    if count is not None and count != len(findings):
        return None
    return marking


def _new_shape(record):
    """A record is new-shape when it carries the writer's
    marker, OR any WS3 structured field (check_verdicts /
    validator.findings — omitting the marker must not
    buy the legacy path back), OR it belongs to an
    episode from the structured era (18+: legacy shape
    is closed-episode history only)."""
    if not isinstance(record, dict):
        return False
    if record.get('record_shape') == RECORD_SHAPE_STRUCTURED:
        return True
    if 'check_verdicts' in record:
        return True
    section = record.get('validator')
    if isinstance(section, dict) \
            and 'findings' in section:
        return True
    episode = record.get('episode')
    if isinstance(episode, int) \
            and not isinstance(episode, bool) \
            and episode >= 18:
        return True
    if isinstance(episode, str):
        m = re.match(r'e(\d+)(?![a-z0-9])',
                     episode.strip().lower())
        if m and int(m.group(1)) >= 18:
            return True
    return False


def validator_advisory_covers(record, marking):
    """Whether a validator advisory marking's findings
    account for the record's OWN validator section exactly.

    New-shape records (RECORD_SHAPE_STRUCTURED marker,
    red-team landed 1): the validator section must be a
    dict carrying a NON-EMPTY structured findings list;
    an absent/null/list section, an empty findings list,
    or string findings excuse nothing and never fall
    through to the legacy text path. `violations`, when
    present, must be exactly the texts derived from the
    structured findings (writer/consumer agreement — a
    second, divergent violation list is a second record
    hiding inside the first).

    Markerless records are sealed history: the legacy
    string path (marking findings == recorded violations,
    every one stamp-shaped) judges them as written. A
    markerless record with no validator section returns
    False here; excused_layers keeps its marking-only
    excuse for exactly those records."""
    section = record.get('validator') \
        if isinstance(record, dict) else None
    if marking is None:
        return False
    findings = marking.get('findings')
    if _new_shape(record):
        if not isinstance(section, dict):
            return False
        structured = section.get('findings')
        if not isinstance(structured, list) \
                or not structured \
                or not all(isinstance(f, dict)
                           for f in structured):
            return False
        if 'violations' in section:
            derived = [f.get('text') for f in structured]
            if section.get('violations') != derived:
                return False
        if not isinstance(findings, list) \
                or len(findings) != len(structured):
            return False

        def key(f):
            if not isinstance(f, dict):
                return None
            return (f.get('check_id'), f.get('kind'),
                    f.get('text'))
        if sorted(map(key, findings), key=repr) \
                != sorted(map(key, structured), key=repr):
            return False
        return all(finding_advisory_eligible(f)
                   for f in structured)
    if not isinstance(section, dict):
        return False
    structured = section.get('findings')
    if isinstance(structured, list) and structured:
        if not isinstance(findings, list) \
                or len(findings) != len(structured):
            return False

        def key(f):
            if not isinstance(f, dict):
                return None
            return (f.get('check_id'), f.get('kind'),
                    f.get('text'))
        if sorted(map(key, findings), key=repr) \
                != sorted(map(key, structured), key=repr):
            return False
        return all(finding_advisory_eligible(f)
                   for f in structured)
    violations = section.get('violations')
    if not isinstance(violations, list) or not violations \
            or not all(isinstance(v, str) and v.strip()
                       for v in violations) \
            or not isinstance(findings, list) \
            or not all(isinstance(f, str) for f in findings):
        return False
    if sorted(findings) != sorted(violations):
        return False
    return all(_focal_stamped(v) for v in violations)


def _face_derived_findings(fc):
    """The marking strings the writer derives from a
    face_check section (still_preflight.
    _face_advisory_findings, mirrored): one per violation
    plus one per incomplete reason, content included."""
    out = []
    for v in fc.get('violations') or []:
        if not isinstance(v, dict):
            return None
        out.append(
            f"{v.get('shot_id')}: rule {v.get('rule')} at "
            f"frame {v.get('frame')} \u2014 "
            f"{v.get('detail', '')}")
    for s in fc.get('shots') or []:
        if not isinstance(s, dict):
            return None
        for r in s.get('incomplete_reasons') or []:
            if not isinstance(r, dict):
                return None
            out.append(f"{s.get('shot_id')}: "
                       f"{r.get('reason')}")
    return out


def face_advisory_covers(record, marking):
    """Whether a face_overlap marking accounts for the
    record's OWN face_check content. New-shape records:
    the section status must be FAIL (an INCOMPLETE face
    layer is absence, never an excused pass) and the
    marking must equal the findings derived from the
    section, content for content — count alone let any
    same-length list excuse any violations (red-team
    landed 1). Markerless history keeps the count rule
    it was sealed under."""
    fc = record.get('face_check') \
        if isinstance(record, dict) else None
    if not isinstance(fc, dict) or marking is None:
        return False
    findings = marking.get('findings')
    if _new_shape(record):
        if str(fc.get('status')).upper() != 'FAIL':
            return False
        derived = _face_derived_findings(fc)
        return bool(derived) and findings == derived
    want = 0
    violations = fc.get('violations')
    if isinstance(violations, list):
        want += len(violations)
    for shot in fc.get('shots') or []:
        if isinstance(shot, dict):
            reasons = shot.get('incomplete_reasons')
            if isinstance(reasons, list):
                want += len(reasons)
    return want > 0 and len(findings or []) == want


def _zoom_derived_findings(section):
    out = []
    for v in section.get('violations') or []:
        if not isinstance(v, dict):
            return None
        out.append(
            f"{v.get('shot_id')}: rule {v.get('rule')} "
            f"(dy={v.get('dy')}, "
            f"end_h_frac={v.get('end_h_frac')}, "
            f"asset_share={v.get('asset_share')})")
    return out


def zoom_advisory_covers(record, marking):
    """Whether a zoom_framing marking accounts for the
    record's OWN zoom section. New-shape records: only a
    FAIL section can be excused, and the marking must
    equal the findings derived from its violations —
    the old rule returned True for ANY non-FAIL status,
    so an INCOMPLETE zoom layer (the check did not
    judge) was excused by any marking: absence-as-pass
    (red-team landed 1). Markerless history keeps the
    rule it was sealed under."""
    section = record.get('zoom_framing') \
        if isinstance(record, dict) else None
    if not isinstance(section, dict) or marking is None:
        return False
    findings = marking.get('findings')
    if _new_shape(record):
        if str(section.get('status')).upper() != 'FAIL':
            return False
        derived = _zoom_derived_findings(section)
        return bool(derived) and findings == derived
    if str(section.get('status')).upper() == 'FAIL':
        violations = section.get('violations')
        want = len(violations) if isinstance(
            violations, list) else 0
        return want > 0 and len(findings or []) == want
    return True


def excused_layers(record):
    """The advisory-capable layers whose FAIL verdict in
    `record` stands under a validated advisory marking.

    New-shape records (marker present): the layer's own
    recorded verdict must be FAIL, and the marking must
    cover the record's own section exactly
    (validator/face/zoom covers above) — a missing,
    null or list validator section excuses nothing.
    Markerless records are sealed history and keep the
    legacy excuse exactly as written, including the
    marking-only validator excuse for records written
    before the validator section existed. Window gates
    and the receipt exit_status are never excused."""
    if not isinstance(record, dict):
        return []
    excused = []
    layers = record.get('layers')
    for layer in ('validator', 'face_overlap',
                  'zoom_framing'):
        if layer == 'face_overlap' \
                and face_occlusion_blocking(record):
            continue  # E21+: occlusion blocks, no excuse
        marking = advisory_marking(record, layer)
        if marking is None:
            continue
        if _new_shape(record):
            if not isinstance(layers, dict) \
                    or layers.get(layer) != 'FAIL':
                continue
            covers = {
                'validator': validator_advisory_covers,
                'face_overlap': face_advisory_covers,
                'zoom_framing': zoom_advisory_covers,
            }[layer]
            if not covers(record, marking):
                continue
        else:
            if layer == 'validator' \
                    and isinstance(
                        record.get('validator'), dict) \
                    and not validator_advisory_covers(
                        record, marking):
                continue
            if layer == 'face_overlap' and not \
                    face_advisory_covers(record, marking):
                continue
            if layer == 'zoom_framing' and not \
                    zoom_advisory_covers(record, marking):
                continue
        excused.append(layer)
    return excused


# ---------------------------------------------------------------------
# Stage 1 of the lean-contract migration (2026-12-08): the
# central check registry + the category report.
#
# CHECK_REGISTRY names every production check in the settled
# Step 0 inventory (93 checks; the inventory and its counting
# rule — each named check once, at its home — are recorded in
# docs/DECISIONS.md), PLUS the four checks the inventory
# missed, added by fix round 2 (2026-12-08): A4
# proof_narration (machine-enforced at text_lock; in no
# prior count — no STAGE_RULES line, not in
# ATTESTATION_RULES) and the three preflight runner guards
# (missing --narration, missing --alignment, empty
# shotlist). The registry held 97 entries then; WS2-WS6 conversions,
# shadow checks and the face_box_shape site split
# (red-team landed 1, sixth verdict) brought it to 127
# entries; tool.quota_guard was deleted with the dead
# dispatch cluster 2026-12-10 (no production consumer),
# leaving 126 entries; stage.m1_comparison_evidence
# (verifier item 8, 2026-12-10) brought it to 127;
# Batch C item 12 (2026-12-10) registered the four
# seals that had no row — T6 demand, X8 claim
# verification, the typed production line, and the M1
# per-competitor floor — bringing it to 131. The counts are
# pinned by lean_contract_registry_tests.py (AST
# duplicate-key test: a duplicated dict key would
# silently drop an entry).
# Era-window-only rules (D13/D14, which bind no current
# entry) are NOT registry entries: this registry adopts
# the inventory's convention explicitly.
#
# Registry id scheme: "<prefix>.<slug>", where the prefix
# names the check's home surface:
#   preflight.    a still_preflight.py layer
#   validator.    an internal check of validate_shotlist.py
#   focal_face.   one of the validator's 7 focal/face-family
#                 checks (check_focal_face and its mandate /
#                 contract sites in validate_shotlist.py)
#   check_render. a check_render.py section (A-K)
#   final_gates.  a final_gates.py gate
#   stage.        a [machine] stage rule (docs/STAGE_RULES.md,
#                 enforced by episode_state.py /
#                 render_chunks.py); A4 is the one stage
#                 entry with no STAGE_RULES line — it
#                 lives only in episode_state.py's code
#                 (fix round 2)
#   layer.        a still_preflight layer the lean contract
#                 makes advisory (ADVISORY_LAYERS above)
#   parity.       the film parity measurement
#   tool.         a standalone tool (the asset-mix measurement
#                 + the standalone tools; of these,
#                 catalogue_check's comparison verdict IS
#                 consumed by its production route — see its
#                 entry — and the other seven tools'
#                 verdicts no production consumer reads)
#
# Entry fields:
#   home         repo-relative path of the check's home file
#   category     one of the six lean-contract categories, or
#                None when the check belongs to no category
#   role         core | subordinate | advisory | shadow |
#                precondition | operational — the design
#                class settled by the simplification round
#   tier         1 on the fifteen viewer-breaking /
#                factual / legal / broken-audio-video
#                checks that block RELEASE (owner-approved
#                شورا ruling 2026-12-16, «تاییده»); absent
#                on every other row. Tier is the single
#                home of the release decision:
#                category_report/release_ready/
#                release_blocking_ids consult it, and a
#                non-tier-1 FAIL/INCOMPLETE is reported
#                (advisory_findings / advisory_incomplete /
#                non_category), fix-next-time, never
#                release-deciding. Each tier-1 row names
#                its viewer-breaking reason inline.
#   blocks_today whether the check's failure blocks
#                SOMETHING today in the code as it stands
#                (release, a stage seal, the render or
#                upload route, a channel operation) —
#                an honest inventory field, NOT the
#                release decision since tiering. Upstream
#                producers/seals that still refuse on a
#                demoted check keep blocks_today=True
#                until that consumer is rewired to tier;
#                the registry must not claim a demotion
#                the code has not made.
#   note         the settled evidence for the entry
#
# The focal/face family's blocks_today records finding-level
# behaviour per the inventory's per-site split: unstamped
# findings block — but they block THROUGH the validator
# layer, which the inventory counts once, at
# preflight.validator. The settled blocking total (79,
# as corrected by the audit fix rounds of 2026-12-08 —
# the Stage 1 landing first recorded 74, carrying the
# Step 0 inventory's misreading of catalogue_check as
# verdict-consumer-less; fix round 1 corrected that entry,
# 75; fix round 2 added A4 and the three preflight runner
# guards, 79) therefore counts the family's force at the
# validator entry, not per family entry. Per-entry
# blocks_today=True totals 85 (111 after WS2-WS6; 92
# after the flip demoted the advisory/shadow
# blockers; 93 with stage.m1_comparison_evidence; 96
# after Batch C item 12 — X8 deciding, T6 + line
# bookkeeping stage-seal blockers, comparison floor
# counted at M1; 95 after final_gates.flash became
# advisory on main, owner ruling 2026-11-30; 99 at
# 2026-12-16 before tiering; 100 with tiering, when
# upload.caption_binding's upload-route refusal was
# recorded truthfully as blocks_today=True). The ONE
# published release-blocking number is
# release_blocking_ids(): 15 tier-1 checks block
# release (owner-approved شورا ruling 2026-12-16,
# superseding the 92 deciding/precondition/carve-out
# set), stated in docs/RULES.md C03 alongside the
# honest all-blocks_today number (100: every registry
# row whose failure blocks something today — release,
# a stage seal, the render/upload route, or a channel
# operation), both pinned against the code by the
# registry tests. A blocks_today=True row outside
# tier 1 still refuses in its own upstream consumer;
# rewiring those consumers to tier is the named
# follow-up, not a claim this registry makes.
#
# Consumers today (flip, 2026-12-10): release_check
# recomputes category_report/release_ready and DECIDES
# the release/upload route for episode 18+ (and unknown
# identity); still_preflight owns producer ids,
# render_chunks/package_render_inputs validate producer
# verdicts and advisory excuses, episode_state shares the
# excuse predicate and remains the evidence/record
# machinery the gating producers compute from. The old
# seal decides nothing new: pre-flip closed packets stay
# hash-only verifiable on the legacy route.

_TOOLS = 'TOOLCHAIN/FROZEN_FORMAT_V1/tools/'

CHECK_REGISTRY = {
    # --- still_preflight layers (inventory 1-15) ---
    'preflight.input_type': {
        'home': _TOOLS + 'still_preflight.py', 'category': None,
        'role': 'precondition', 'blocks_today': True,
        'note': 'Fails closed before any layer runs when an '
                'input path has the wrong type; a precondition '
                'of every later verdict.'},
    'preflight.asr_binding': {
        'home': _TOOLS + 'still_preflight.py',
        'category': 'word_sync',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'verify_asr_binding: the ASR, alignment and '
                'log documents must bind to each other before '
                'word-sync is judged.'},
    'preflight.face_stage': {
        'home': _TOOLS + 'still_preflight.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'run_face_stage: face detection over the pool; '
                'the design-time framing evidence the face '
                'checks judge.'},
    'preflight.validator': {
        'home': _TOOLS + 'still_preflight.py', 'category': None,
        'role': 'precondition', 'blocks_today': True,
        'note': 'Umbrella layer: runs validate_shotlist.py; '
                'its 33 internal checks and 7 focal/face '
                'checks carry their own entries. A validator '
                'FAIL blocks unless every finding is '
                'focal/face-stamped (advisory_marking).'},
    'preflight.layout': {
        'home': _TOOLS + 'still_preflight.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Layout manifest at 1080p + 540p must build '
                'and agree.'},
    'preflight.geometry': {
        'home': _TOOLS + 'still_preflight.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Derived-geometry check over the layout.'},
    'preflight.word_sync': {
        'tier': 1,  # reveals/numbers must land on the spoken word
        'home': _TOOLS + 'still_preflight.py',
        'category': 'word_sync',
        'role': 'core', 'blocks_today': True,
        'note': 'word_sync_audit + acoustic_onsets, one layer '
                '(the inventory counts it once): sealed '
                'narration timing against acoustic onsets.'},
    'preflight.assembly': {
        'home': _TOOLS + 'still_preflight.py',
        'category': 'word_sync',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Narration assembly: sections assemble into '
                'the sealed timeline word-sync judges.'},
    'preflight.window_gates': {
        'home': _TOOLS + 'still_preflight.py',
        'category': 'render_integrity',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Sample window gates, including the D6 '
                'text-hold sub-gate over the same sealed '
                'shotlist (D6 is counted here, per the '
                'inventory).'},
    'preflight.chart_plate_margin': {
        'home': _TOOLS + 'still_preflight.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Chart edge labels must sit fully inside the '
                'plate (the chart_plate_margin standing '
                'check).'},
    'preflight.spec_parity': {
        'home': _TOOLS + 'still_preflight.py',
        'category': 'render_integrity',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Era-keyed: blocking for episodes >= 15 '
                '(PARITY_FROM_EPISODE = 15); findings-only '
                'earlier.'},
    'preflight.stills_pack': {
        'home': _TOOLS + 'still_preflight.py',
        'category': 'render_integrity',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'The rendered stills pack must exist and '
                'match the manifest.'},
    'preflight.band_fit': {
        'home': _TOOLS + 'still_preflight.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Highlight band fits the document text it '
                'marks (one clean band).'},
    'preflight.endcard': {
        'home': _TOOLS + 'still_preflight.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'EndCard layer: the card names the next '
                'unproduced backlog item, checked against '
                'the catalogue.'},
    'preflight.audio_denylist': {
        'home': _TOOLS + 'still_preflight.py',
        'category': 'render_integrity',
        'role': 'subordinate', 'blocks_today': True,
        'na_allowed': 'NO_AUDIO: the episode presented no audio file to hash',
        'note': 'The sealed narration must clear the audio '
                'denylist.'},
    # --- preflight runner guards (fix round 2: NOT layers
    # — each aborts the run with PREFLIGHT INCOMPLETE /
    # exit 3 BEFORE any layer runs and writes no record;
    # unlisted by the Step 0 inventory) ---
    'preflight.missing_narration': {
        'home': _TOOLS + 'still_preflight.py',
        'category': None,
        'role': 'precondition', 'blocks_today': True,
        'note': 'Runner guard: no --narration supplied —'
                'the narration-binding check cannot run and '
                'no narration hash can be bound; the run '
                'aborts INCOMPLETE (exit 3) before any layer '
                'runs and writes no record (v2.11, Class '
                'M1, F-39).'},
    'preflight.missing_alignment': {
        'home': _TOOLS + 'still_preflight.py',
        'category': None,
        'role': 'precondition', 'blocks_today': True,
        'note': 'Runner guard: no --alignment supplied —'
                'the ASR stream cannot be bound to the '
                'sealed narration alignment; the run aborts '
                'INCOMPLETE (exit 3) before any layer runs '
                'and writes no record (v2.12 item 9).'},
    'preflight.empty_shotlist': {
        'home': _TOOLS + 'still_preflight.py',
        'category': None,
        'role': 'precondition', 'blocks_today': True,
        'note': 'Runner guard: the shotlist carries no '
                'shots — every layer would measure '
                'nothing; the run aborts INCOMPLETE '
                '(exit 3) before any layer runs and writes '
                'no record (v2.11, Class M1, F-38).'},
    # --- validator internal checks (inventory 16-48) ---
    'validator.input_load': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': None,
        'role': 'precondition', 'blocks_today': True,
        'note': 'Input/spec/contracts load: the validator '
                'cannot judge what it cannot load.'},
    'validator.episode_identity': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': None,
        'role': 'precondition', 'blocks_today': True,
        'note': 'Episode identity binding of the packet '
                'under judgement.'},
    'validator.licence_allowlist': {
        'tier': 1,  # unlicensed asset use is a legal exposure
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'licence_record',
        'role': 'core', 'blocks_today': True,
        'note': 'Every asset licence must be on the '
                'allowlist, bound from the original source '
                'page. Matcher semantics (WS6, 2026-12-10): '
                'exact-token after normalisation (NFKC, '
                'format chars stripped, case folded, '
                'separators unified) and qualifier-aware '
                '(the one trailing parenthetical must be '
                'provenance; a rights/uncertainty '
                'qualifier refuses) — never a prefix or '
                'substring match. Adversarial corpus: '
                'adversarial_corpus_negative_tests.py.'},
    'validator.claim_value_binding': {
        'tier': 1,  # on-screen numbers must equal the verified ledger
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'claim_binding',
        'role': 'core', 'blocks_today': True,
        'note': 'On-screen values bind to the claim ledger.'},
    'validator.claim_coverage': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'claim_binding',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Every ledger claim is covered or accounted '
                'for.'},
    'validator.banned_claims_scan': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'claim_binding',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Banned claims never reach the screen.'},
    'validator.duplicate_claim_ids': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'claim_binding',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Claim ids are unique.'},
    'validator.narration_binding': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'word_sync',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Narration binding of cues.'},
    'validator.text_fidelity': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'word_sync',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Rendered text is faithful to the sealed '
                'narration text.'},
    'validator.narration_coverage_tiling': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'word_sync',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Narration coverage + timeline tiling.'},
    'validator.duplicate_unknown_references': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'claim_binding',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Duplicate/unknown references refuse.'},
    'validator.template_contracts': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'core', 'blocks_today': True,
        'note': 'Template contracts hold for every shot.'},
    'validator.contract_aspect_envelope': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'core', 'blocks_today': True,
        'note': 'Contract aspect envelope.'},
    'validator.barchart_ban_superseded': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Frozen BarChart ban + superseded templates '
                'never render.'},
    'validator.motion_checklist': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Owner 2026-12-13 motion checklist from E21: animated SVG/data-viz reuse, no decorative-photo dominance, no PowerPoint run.'},
    'validator.mechanism_bindings': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'claim_binding',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Mechanism bindings between claims and '
                'shots.'},
    'validator.value_valuetext_binding': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'claim_binding',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Value <-> valueText binding.'},
    'validator.display_precision': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'claim_binding',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Display precision matches the bound value.'},
    'validator.mandatory_by_condition': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'claim_binding',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Mandatory-by-condition fields are present '
                'when their condition holds.'},
    'validator.s6_plate_over_numeric': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'S6 plate-over-numeric gate.'},
    'validator.dual_resolution': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'core', 'blocks_today': True,
        'note': 'Dual resolution (1080p + 540p) agreement.'},
    'validator.rendered_string_audit': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'claim_binding',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Rendered-string audit: no production notes '
                'or internal text on screen.'},
    'validator.asset_existence': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'licence_record',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Asset existence/identity/no-reuse.'},
    'validator.asset_binding_audit': {
        'tier': 1,  # shown asset must be the audited/licensed asset (wrong person/photo)
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'licence_record',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Each shot binds the asset its pool record '
                'audited.'},
    'validator.real_backing_rule': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Real-backing rule for document shots.'},
    'validator.credit_checks': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'licence_record',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'On-screen credits match the bound source.'},
    'validator.document_content_policy': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'claim_binding',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Document-content policy for shown pages.'},
    'validator.docpage_band_derivation': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'core', 'blocks_today': True,
        'note': 'DocPage band derivation from the page '
                'geometry.'},
    'validator.mapshot_path_points': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'na_allowed': 'no MapShot in the shotlist — '
                      'nothing to judge (vacuity, '
                      'derived by the validator runner; '
                      'writer/consumer alignment, '
                      'red-team landed 1 seventh verdict F)',
        'note': 'MapShot path points.'},
    'validator.camera_limits': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Camera limits.'},
    'validator.template_caps_totals': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'claim_binding',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Per-template caps + totals invariants.'},
    'validator.endcard_position': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'EndCard position in the timeline.'},
    'validator.first_reveal_offset': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'word_sync',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'First-reveal offset against the narration.'},
    'validator.complexity_budgets': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Complexity budgets + static-first.'},
    # --- check_render sections (inventory 49-59) ---
    'check_render.a_manifest': {
        'home': _TOOLS + 'check_render.py',
        'category': 'render_integrity',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Section A: render manifest.'},
    'check_render.b_pixel_probe': {
        'home': _TOOLS + 'check_render.py',
        'category': 'render_integrity',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Section B: pixel probe.'},
    'check_render.c_black_screen': {
        'home': _TOOLS + 'check_render.py',
        'category': 'render_integrity',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Section C: black-screen gate.'},
    'check_render.d_highlight_proof': {
        'home': _TOOLS + 'check_render.py',
        'category': 'render_integrity',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Section D: highlight proof. Yield record: '
                'fired-but-always-false (a false-positive '
                'history); kept blocking today under the '
                'current-behaviour rule.'},
    'check_render.e_photo_motion_floor': {
        'home': _TOOLS + 'check_render.py',
        'category': 'render_integrity',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Section E: photo motion floor.'},
    'check_render.f_credit_legibility': {
        'home': _TOOLS + 'check_render.py',
        'category': 'render_integrity',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Section F: credit legibility.'},
    'check_render.g_docpage_content_floor': {
        'home': _TOOLS + 'check_render.py',
        'category': 'render_integrity',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Section G: DocPage content floor.'},
    'check_render.h_centre_content_backstop': {
        'home': _TOOLS + 'check_render.py',
        'category': 'render_integrity',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Section H: centre-content backstop.'},
    'check_render.i_mapshot_route_registration': {
        'home': _TOOLS + 'check_render.py',
        'category': 'render_integrity',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Section I: MapShot route registration.'},
    'check_render.j_single_line_text': {
        'tier': 1,  # clipped/incomplete on-screen text is viewer-breaking (شورا 2026-12-17)
        'home': _TOOLS + 'check_render.py',
        'category': 'render_integrity',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Section J: single-line text completeness. '
                'Tier 1 from 2026-12-17 (شورا, Opus+Gemini '
                'converged): text clipped by the frame edge '
                'is viewer-breaking, so its FAIL blocks '
                'release; verdict counts only from '
                'check_render outcomes (producer ids).'},
    'check_render.k_mech_proofs': {
        'home': _TOOLS + 'check_render.py',
        'category': 'render_integrity',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Section K: mech proofs.'},
    # --- final_gates gates (inventory 60-67) ---
    'final_gates.frame_count': {
        'home': _TOOLS + 'final_gates.py',
        'category': 'render_integrity',
        'role': 'core', 'blocks_today': True,
        'note': 'Default CHECK_IDS member; any failure '
                'exits final_gates 1. Demoted from tier 1 '
                '2026-12-17 by MERGE, not by losing the '
                'protection: final_gates writes a frame-count '
                'mismatch into the tier-1 final_gates.media '
                'verdict too, so a truncated/over-long film '
                'still blocks release through media; this row '
                'stays as the named advisory detail.'},
    'final_gates.av_parity': {
        'home': _TOOLS + 'final_gates.py',
        'category': 'render_integrity',
        'role': 'core', 'blocks_today': True,
        'note': 'Default CHECK_IDS member; the parity bound '
                'is the code constant AV_PARITY_MAX_ABS_S '
                '(0.05 s).'},
    'final_gates.silence': {
        'tier': 1,  # no dead-air run in the narration track
        'home': _TOOLS + 'final_gates.py',
        'category': 'render_integrity',
        'role': 'core', 'blocks_today': True,
        'note': 'Default CHECK_IDS member.'},
    'final_gates.black': {
        'tier': 1,  # no black/broken video run
        'home': _TOOLS + 'final_gates.py',
        'category': 'render_integrity',
        'role': 'core', 'blocks_today': True,
        'note': 'Default CHECK_IDS member.'},
    'final_gates.loudness': {
        'home': _TOOLS + 'final_gates.py',
        'category': 'render_integrity',
        'role': 'core', 'blocks_today': True,
        'note': 'Default CHECK_IDS member; the band is the '
                'code constants LOUDNESS_MIN_LUFS / '
                'LOUDNESS_MAX_LUFS (-15.5 / -14.5).'},
    'final_gates.media': {
        'tier': 1,  # stream/codec/resolution/fps contract + decoded frame count vs plan, exact film bytes
        'home': _TOOLS + 'final_gates.py',
        'category': 'render_integrity',
        'role': 'core', 'blocks_today': True,
        'note': 'Default CHECK_IDS member. Since '
                '2026-12-17 its verdict also carries the '
                'frame-count-vs-plan mismatch (merged from '
                'final_gates.frame_count, demoted that day '
                'to keep tier 1 at fifteen when clipped-text '
                'was promoted).'},
    'final_gates.eye_framing': {
        'tier': 1,  # final-film face/eye occlusion on sampled frames
        'home': _TOOLS + 'final_gates.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'BLOCKING final-film eye framing (E20_90) '
                '+ face occlusion (audit 2026-12-15): '
                'sampled final frames, detected face top/'
                'eye landmarks inside frame with margin, '
                'and no manifest occluder over eye/mouth '
                'landmarks; render_chunks always forwards '
                '--eye-shotlist/--eye-pool/--eye-manifest '
                'on a full join.'},
    'final_gates.sync_offset': {
        'tier': 1,  # audio offset against the sealed master
        'home': _TOOLS + 'final_gates.py',
        'category': 'render_integrity',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Runs only with --audio-master — and every '
                'production call passes it (migration '
                'red-team verdict 5, executed 2026-12-10: '
                'with audio shifted 0.4 s, av_parity passes '
                'at 0.0000 s while this gate fails 8 of 8 '
                'windows; it is the ONLY audio-position '
                'check). The 8 SYNC_* constants serve this '
                'gate. NOT retired.'},
    # --- stage machine rules (inventory 68-74) ---
    'stage.d12_samples_measurement': {
        'home': 'docs/STAGE_RULES.md',
        'category': 'render_integrity',
        'role': 'subordinate', 'blocks_today': True,
        'stages': ('scene_sample',),
        'note': 'D12 [machine]: samples measurement — one '
                'window implementation, one completion '
                'manifest the seal consumes. Categorised '
                'render_integrity DECIDING at the migration '
                'round (2026-12-10, in-house position: the '
                'sample\u2019s measured conformance is that '
                'stage\u2019s render-integrity fact; external '
                'audits said advisory — disagreement '
                'recorded in the placement synthesis). '
                'Producer (2026-12-10): gating_producers.py '
                'emits the bound verdict from '
                '_d12_machine_errors; authority still moves '
                'only in the flip per-check atomic swap '
                '(scene_sample consumer + seal removal in '
                'one commit) — half a move silently demotes '
                'a deciding check.'},
    'stage.d15_asset_mix_cap': {
        'sunset_keep': 'seal machine rule measured/reported; row deletion does not remove the seal rule',
        'home': 'docs/STAGE_RULES.md', 'category': None,
        'role': 'advisory', 'blocks_today': False,
        'disposition': 'advisory',
        'note': 'D15 [machine]: the asset-mix cap over '
                'tool.asset_mix\u2019s measurement. Design '
                'consensus: advisory at the seal for '
                'every open entry (era deletion family '
                '5); the gating producer measures and '
                'reports it, blocks_today=False.'},
    'stage.d16_fresh_eyes_factual': {
        'tier': 1,  # independent factual pass on the final film
        'home': 'docs/STAGE_RULES.md',
        'category': 'claim_binding',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'D16 [machine]: fresh-eyes factual pass on '
                'the final film. Relabelled final_viewing '
                '\u2192 claim_binding at the migration round '
                '(2026-12-10; placement audit #3, '
                'uncontradicted: what it judges is whether '
                'the film\u2019s claims bind to their '
                'sources).'},
    'stage.m1_comparison_evidence': {
        'home': 'docs/STAGE_RULES.md',
        'category': 'claim_binding',
        'role': 'subordinate', 'blocks_today': True,
        'stages': ('comparison', 'final_package'),
        'note': 'M1 comparison evidence (verifier item 8, '
                '2026-12-10): the typed transcript artifact '
                '(origin/method/date/SHA-256, hash-true) + '
                'comments artifact, or an M1 register '
                'waiver, for every open entry (era deletion '
                'family 5). The comparison '
                'seal machine-checked it (audit finding 1) '
                'but the flipped release recompute never '
                're-derived it — attestation coverage read '
                'only the M1 attestation line, so a packet '
                'whose transcripts/comments were missing or '
                'deleted after sealing could release. The '
                'gating producer now emits this verdict '
                'from _comparison_evidence_errors and '
                'release_check accepts it only from that '
                'document, so missing comparison evidence '
                'blocks release independently of the seal. '
                'Categorised claim_binding: the competitor '
                'evidence is what the gap/claim treatment '
                'binds to (the D16 placement pattern).'},
    'stage.t6_demand_evidence': {
        'home': 'docs/STAGE_RULES.md', 'category': None,
        'role': 'operational', 'blocks_today': True,
        'disposition': 'bookkeeping',
        'stages': ('topic',),
        'note': 'T6 [machine] demand evidence (Batch C '
                'item 12 registration): dated typed '
                'Gate-1 autocomplete/Trends/outlier '
                'artifacts for the exact query gate the '
                'topic seal for every open entry (era '
                'deletion family 6). Demand is '
                'not one of the six release facts, so '
                'bookkeeping: blocks the topic seal, '
                'reported, never decides release.'},
    'stage.x8_claim_verification': {
        'tier': 1,  # claims verified before text lock; a false claim is the product failing
        'home': 'docs/STAGE_RULES.md',
        'category': 'claim_binding',
        'role': 'subordinate', 'blocks_today': True,
        'stages': ('text_lock', 'final_package'),
        'note': 'X8 [machine] claim verification before '
                'text lock (Batch C items 10+12): typed '
                'artifact bound to narration + claim '
                'ledger, every ledger claim accounted, '
                'every narration figure bound, sources '
                'real locators. Deciding claim_binding '
                'member for every open entry (era '
                'deletion family 6); the gating '
                'producer emits its verdict from '
                '_claim_verification_errors '
                '.'},
    'stage.production_line': {
        'home': 'docs/PRODUCTION-LINE.md',
        'category': None, 'role': 'operational',
        'blocks_today': True,
        'disposition': 'carve_out',
        'stages': ('topic', 'comparison', 'text_lock',
                   'voice', 'scene_sample',
                   'full_render', 'final_package'),
        'note': 'Production line (Batch C item 9; '
                'Batch 3): 19 enforced items, each '
                'binding its producer/read-back '
                'artifact directly (no agent-authored '
                'line receipts; judgement items are '
                'advisory notes), gate every stage '
                'seal for every open entry (era '
                'deletion family 6) — and, since '
                'Batch 3, publication itself: '
                'set-visibility refuses unless '
                'every stage passes episode_state '
                'check under current rules. Classified '
                'truthfully as a release carve-out, '
                'not bookkeeping.'},
    'stage.f7_final_film_cold_review': {
        'tier': 1,  # cold pass + owner approval bound to the film hash
        'home': 'docs/STAGE_RULES.md',
        'category': 'final_viewing',
        'role': 'core', 'blocks_today': True,
        'stages': ('full_render', 'final_package'),
        'note': 'F7 [machine]: final-film cold review '
                'record.'},
    'stage.f8_stills_pack_review': {
        'sunset_keep': 'seal machine rule measured/reported; row deletion does not remove the seal rule',
        'home': 'docs/STAGE_RULES.md',
        'category': 'final_viewing',
        'role': 'advisory', 'blocks_today': False,
        'disposition': 'advisory',
        'note': 'F8 [machine]: stills-pack review record. '
                'Advisory at the seal for every open '
                'entry (era deletion family 5); the '
                'producer check still measures/reports, '
                'blocks_today=False.'},
    'stage.v1_voice_synthesis_take_count': {
        'sunset_keep': 'seal machine rule measured/reported; row deletion does not remove the seal rule',
        'home': 'docs/STAGE_RULES.md', 'category': None,
        'role': 'advisory', 'blocks_today': False,
        'disposition': 'advisory',
        'note': 'V1 [machine]: voice synthesis take count '
                '(episode_state MACHINE_RULES; front_audio '
                'synthesis_ceiling). Missing from the '
                'register\u2019s 91; settled into the 93 by '
                'Step 0. Placement (2026-12-09 synthesis, '
                'multi-audit weight): ADVISORY — the take '
                'count is an operational fact, not one of '
                'the six release facts; advisory at the '
                'seal for every open entry (era deletion '
                'family 5), blocks_today=False. Journal/ '
                'count agreement and adjudication still '
                'bind; the production line narration_two_part '
                'item is the deciding form.'},
    'stage.f9_join_determinism': {
        'sunset_keep': 'render_chunks join gate blocks every record; enforcement live',
        'home': 'docs/STAGE_RULES.md',
        'category': 'render_integrity',
        'role': 'shadow', 'blocks_today': False,
        'disposition': 'advisory',
        'stages': ('full_render', 'final_package'),
        'note': 'F9 [machine]: join determinism spot-check '
                '(render_chunks.py; advisory at the seal '
                'for every open entry since era deletion '
                'family 5, blocking at the render join). '
                'Missing from the register\u2019s 91; '
                'settled into the 93 by Step 0. Disposition '
                'at the migration round (2026-12-10): '
                'SHADOW + recalibrate, never retired on '
                'its current record (49/76 probes over '
                'threshold on E14 with no wrong content; '
                'E11\u2013E13 NOT_APPLICABLE). Era deletion '
                'family 4 deleted the era keying in '
                'render_chunks; the spot-check blocks '
                'every open join; family 5 made the seal '
                'form advisory.'},
    'stage.a4_proof_narration': {
        'home': _TOOLS + 'proof_narration.py',
        'category': None,
        'role': 'operational', 'blocks_today': True,
        'disposition': 'carve_out',
        'note': 'A4 [machine, code-only]: the narration '
                'proof \u2014 US spelling, doubled words and '
                'the grammar-slip classes \u2014 run by '
                'episode_state.py (_proof_errors, via '
                '_stage_check_proof) on the bound narration '
                'at text_lock record AND verify; violations '
                'block (era deletion family 4: every open '
                'entry). In NO prior '
                'count (fix round 2): no STAGE_RULES.md '
                'line and not in ATTESTATION_RULES \u2014 '
                'episode_state calls it rule A4\u2019s '
                'mechanical half (v2.9, item 17). Category '
                'is None, deliberately: the six categories '
                'judge claims against sources, licences, '
                'framing, speech-to-text sync, the render '
                'and the final viewing, and the proof '
                'judges none of those \u2014 it judges the '
                'locked narration text\u2019s own spelling '
                'and grammar, consulting no source and no '
                'audio. Forcing it into claim_binding or '
                'word_sync would misrecord what it checks; '
                'the assignment is flagged for the '
                'authority stage. Migration round '
                '(2026-12-10): named CARVE-OUT — it stays '
                'blocking and is REPORTED by '
                'category_report (never silently '
                'invisible); the release predicate '
                'requires it PASS. Settled at the flip '
                'by yield evidence (the captions-surface '
                'question), not by vote.'},
    # --- advisory layers (inventory 75-76) ---
    'layer.face_overlap': {
        'tier': 1,  # plates over eyes/mouth (E21+; legacy <E21 advisory)
        'home': _TOOLS + 'face_overlap.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'BLOCKING from Episode 21 (E21 round 2): '
                'landmark-eye/mouth, area, unregistered '
                'and no-face-registered violations refuse '
                'the release; sealed <E21 records keep '
                'the legacy advisory excuse.'},
    'layer.zoom_framing': {
        'home': _TOOLS + 'zoom_framing_check.py',
        'category': 'design_framing',
        'role': 'advisory', 'blocks_today': False,
        'note': 'ADVISORY_LAYERS member: executed and '
                'reported, never blocking, under a '
                'validated advisory marking.'},
    # --- focal/face family (inventory 77-83; the per-site
    # split settled by Step 0 section (d)) ---
    'focal_face.focal_range_shape': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'check_focal_face, first branch: a '
                'malformed props.focal carries NO stamp — '
                'blocking. Its force is exercised through '
                'preflight.validator (counted there).'},
    'focal_face.mapshot_dead_focal': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'check_focal_face, MapShot branch: dead '
                'focal data carries no stamp — blocking, '
                'through preflight.validator.'},
    'focal_face.face_box_shape': {
        'sunset_keep': 'validator verdict producer emits this id; owner-caught face defect class',
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'advisory', 'blocks_today': False,
        'disposition': 'advisory',
        'note': 'Advisory site only (split by site, '
                'red-team landed 1 sixth verdict): a '
                'malformed pool face box inside '
                'check_focal_face, kind '
                'focal_face_advisory. The mandate site '
                'is focal_face.face_box_shape_mandate — '
                'one id no longer covers both, so the '
                'eligible set names only advisory sites.'},
    'focal_face.face_box_shape_mandate': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Blocking site: an invalid face box at '
                'the scoped face-box mandate '
                '(check_face_record) carries no advisory '
                'kind and blocks through '
                'preflight.validator.'},
    'focal_face.face_in_frame': {
        'sunset_keep': 'validator verdict producer emits this id; owner-caught face defect class',
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'advisory', 'blocks_today': False,
        'disposition': 'advisory',
        'note': 'SPLIT: the geometric finding (face leaves '
                'the frame under cover crop + camera) and '
                'the no-assets-dir finding are stamped — '
                'advisory-eligible; the unreadable-image '
                'finding carries no stamp — blocking, '
                'through preflight.validator.'},
    'focal_face.eye_top_containment': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'BLOCKING design-time eye/top containment '
                '(E20_90, 2026-12-12): recorded face top and '
                'eye line inside frame with margin at both '
                'camera ends; no advisory kind.'},
    'focal_face.focal_face_proximity': {
        'sunset_keep': 'validator verdict producer emits this id; owner-caught face defect class',
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'advisory', 'blocks_today': False,
        'note': 'Stamped (focal-face audit) at its only '
                'site — advisory-eligible throughout; '
                'never blocks on its own.'},
    'focal_face.scoped_face_box_mandate': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Scoped-mandate function: no face box and '
                'no face_none carries no stamp — '
                'blocking, through preflight.validator.'},
    'focal_face.contract_focal_required': {
        'home': _TOOLS + 'validate_shotlist.py',
        'category': 'design_framing',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Template-contract check: a contract '
                'requiring props.focal with none recorded '
                'carries no stamp — blocking, through '
                'preflight.validator.'},
    # --- WS5 conversions (2026-12-10): the mechanical
    # halves of attestation rules X5/X3/T5/V3/P2, built
    # BEFORE any attestation deletion. Shadow probation:
    # role 'shadow' (P2 precondition, T5 bookkeeping) —
    # deciding-in-report at the flip, enforcement only
    # after E18's shadow run agrees; the old halves keep
    # deciding meanwhile. blocks_today records the OLD
    # half's force where one exists. ---
    'stage.x5_exact_quote': {
        'home': _TOOLS + 'conversion_checks.py',
        'category': 'claim_binding',
        'role': 'shadow', 'blocks_today': False,
        'na_allowed': 'empty quotes plan AND no on-screen QuoteCard (conversion check enforces both)',
        'note': 'X5 conversion: every declared quote exact '
                'in its CITED source (whitespace/quote-mark '
                'folding only). episode_state._quote_errors '
                'checks the packet corpus normalised and '
                'corpus-wide — the cited source is never '
                'consulted there (executed gap: V4 binds '
                'values, V9 negation, neither exactness). '
                'Shadow until the flip.'},
    'stage.x3_narration_numbers': {
        'home': _TOOLS + 'conversion_checks.py',
        'category': 'claim_binding',
        'role': 'shadow', 'blocks_today': False,
        'note': 'X3 missing half: narration-text digit '
                'figures bind the claim ledger directly or '
                'through a declared rounding whose exact '
                'value binds. On-screen figures were '
                'already bound (validator claim binding); '
                'the narration scan was not. Shadow until '
                'the flip.'},
    'stage.t5_catalogue_maintenance': {
        'sunset_keep': 'conversion producer emits this id; catalogue-state judgement has no other home',
        'home': _TOOLS + 'conversion_checks.py',
        'category': None,
        'role': 'operational', 'blocks_today': False,
        'disposition': 'bookkeeping',
        'note': 'T5 conversion: catalogue state at topic '
                'commit/publication (topic out of queue, '
                'no duplicate, no queue/published '
                'overlap). Bookkeeping like '
                'tool.catalogue_check: named and reported, '
                'never gating visibility.'},
    'stage.v3_tts_route': {
        'sunset_keep': 'conversion producer emits this id; TTS route judgement has no other home',
        'home': _TOOLS + 'conversion_checks.py',
        'category': 'word_sync',
        'role': 'shadow', 'blocks_today': False,
        'na_allowed': 'explicit owner-manual audio alternative, named',
        'note': 'V3 conversion: TTS journal DISPATCH rows '
                'carry model/voice/style; judged against '
                'the channel route (Gemini TTS, Charon, '
                'settled style, groq_whisper) with '
                'owner-manual as named NOT_APPLICABLE. '
                'Shadow until the flip.'},
    'stage.p2_channel_identity': {
        'home': _TOOLS + 'conversion_checks.py',
        'category': None,
        'role': 'precondition', 'blocks_today': True,
        'note': 'P2 conversion: youtube_upload.'
                'verify_channel already refuses a '
                'wrong-channel token before any upload '
                '(channels.list, exactly Time And '
                'Ledger); registered so the fact is '
                'reported as a precondition verdict, not '
                'only enforced inside the upload route.'},
    # --- WS5 dispositions (2026-12-10): every
    # un-inventoried refusal group gets a row BEFORE
    # episode_state.py is touched. Grouped by mechanism;
    # full inventory in docs/audit/
    # migration-ws5-dispositions-2026-12-10.md. Category
    # members without a verdict producer are shadow;
    # trust/attestation/adjudication are named carve-outs;
    # scheduling/register/catalogue are bookkeeping.
    'stage.record_integrity': {
        'home': 'TOOLCHAIN/SYSTEM/scripts/python/episode_state.py',
        'category': None,
        'role': 'precondition', 'blocks_today': True,
        'note': 'Seal record load/schema/self-hash, artifact path containment, previous-stage + every-artifact re-hash, prev_digest chain (episode_state.py:743-912,8450-8660). Producer (2026-12-10): gating_producers.py emits the bound verdict from load + chain/date/receipt/all-artifacts errors.'},
    'stage.attestation_coverage': {
        'home': 'TOOLCHAIN/SYSTEM/scripts/python/episode_state.py',
        'category': None,
        'role': 'operational', 'blocks_today': True,
        'disposition': 'carve_out',
        'note': 'Attestation-form refusal (era deletion, 2026-12-11): zero attestation rules block in the one E19+ ruleset; every former rule is machine-enforced, line-covered or advisory, and an attestation line is refused if present. Carve-out: gates release_ready.'},
    'stage.exceptions_register': {
        'home': 'TOOLCHAIN/SYSTEM/scripts/python/episode_state.py',
        'category': None,
        'role': 'operational', 'blocks_today': True,
        'disposition': 'bookkeeping',
        'note': 'Waiver register structure/applicability (episode_state.py:1199-1450). Bookkeeping: reported, never a release fact.'},
    'stage.closed_packet_list': {
        'home': 'TOOLCHAIN/SYSTEM/scripts/python/episode_state.py',
        'category': None,
        'role': 'operational', 'blocks_today': True,
        'disposition': 'bookkeeping',
        'note': 'Closed-packets list integrity + closed rewrite refusal (episode_state.py:1307,8420,9075). Closed = owner-approved + scheduled (owner 2026-12-14); publication does not keep a file open.'},
    'stage.topic_catalogue_marking': {
        'home': 'TOOLCHAIN/SYSTEM/scripts/python/episode_state.py',
        'category': None,
        'role': 'operational', 'blocks_today': True,
        'disposition': 'bookkeeping',
        'note': 'Topic catalogue marking refusals incl. start_production (episode_state.py:8834-9300, catalogue_check.py:400). Bookkeeping with T5.'},
    'stage.text_lock_evidence': {
        'home': 'TOOLCHAIN/SYSTEM/scripts/python/episode_state.py',
        'category': 'claim_binding',
        'role': 'shadow', 'blocks_today': False,
        'disposition': 'advisory',
        'note': 'Text-lock evidence binding + content schemas (episode_state.py:7033-7300,7908). Shadow: error-list producer, no registry verdict yet.'},
    'stage.x7_quote_plan': {
        'home': 'TOOLCHAIN/SYSTEM/scripts/python/episode_state.py',
        'category': 'claim_binding',
        'role': 'shadow', 'blocks_today': False,
        'disposition': 'advisory',
        'note': 'X7 quote plan: declared quotes contiguous in locked narration, no dropped governing negation (episode_state.py:8234). Machine today via seal; shadow in report until producer emits verdict.'},
    'stage.tts_journal_binding': {
        'sunset_keep': 'episode_state seal enforcement live; row deletion does not remove it',
        'home': 'TOOLCHAIN/SYSTEM/scripts/python/episode_state.py',
        'category': 'word_sync',
        'role': 'shadow', 'blocks_today': False,
        'disposition': 'advisory',
        'note': 'TTS journal binding + take counts vs recorded counts (episode_state.py:7293). Beside V1 take-count (advisory) and V3 route (shadow).'},
    'stage.voice_alignment_binding': {
        'sunset_keep': 'episode_state seal enforcement live; row deletion does not remove it',
        'home': 'TOOLCHAIN/SYSTEM/scripts/python/episode_state.py',
        'category': 'word_sync',
        'role': 'shadow', 'blocks_today': False,
        'disposition': 'advisory',
        'note': 'Sealed narration alignment binding: hash, internal consistency, narration/ASR chains (episode_state.py:7511).'},
    'stage.voice_repair_log': {
        'sunset_keep': 'episode_state seal enforcement live; row deletion does not remove it',
        'home': 'TOOLCHAIN/SYSTEM/scripts/python/episode_state.py',
        'category': 'word_sync',
        'role': 'advisory', 'blocks_today': False,
        'disposition': 'advisory',
        'note': 'Repair log binding/sections/journal cross-count (episode_state.py:7734). Proof presence machine, proof truth human.'},
    'stage.seal_trust_bindings': {
        'home': 'TOOLCHAIN/SYSTEM/scripts/python/episode_state.py',
        'category': None,
        'role': 'operational', 'blocks_today': True,
        'disposition': 'carve_out',
        'note': 'Bound-preflight trust complex: D6/D15 resolution, input/self hashes, receipt, staleness, face derivation, root-fix bindings, full_render + final_gates bindings (episode_state.py:2089-6400). Largest unregistered block; one entry, not split per sub-check. Carve-out gates release_ready.'},
    'stage.adjudication_release': {
        'home': 'TOOLCHAIN/SYSTEM/scripts/python/episode_state.py',
        'category': None,
        'role': 'operational', 'blocks_today': True,
        'disposition': 'carve_out',
        'note': 'Named-FAIL adjudication release + class binding (episode_state.py:5976-6400). Carve-out: a released FAIL must stay visible.'},
    'upload.package_metadata': {
        'home': 'TOOLCHAIN/SYSTEM/scripts/python/youtube_upload.py',
        'category': None,
        'role': 'precondition', 'blocks_today': True,
        'note': 'Publication package titles/description/tags presence + YouTube limits (youtube_upload.py:131).'},
    'upload.publish_slot': {
        'home': 'TOOLCHAIN/SYSTEM/scripts/python/youtube_upload.py',
        'category': None, 'role': 'operational',
        'blocks_today': True,
        'disposition': 'bookkeeping',
        'note': 'Two lanes (Batch 3 wording fix): '
                'long episodes Tue/Thu/Sat 16:00 '
                'America/New_York, one per such date; '
                'Shorts two per date in the C16 cadence '
                'slots (docs/RULES.md C16, the one home of '
                'the times); '
                'lanes never consume each other '
                '(validate_publish_slot). Scheduling '
                'bookkeeping, not a release fact '
                '(P1 machine half).'},
    'upload.rights_status': {
        'home': 'TOOLCHAIN/SYSTEM/scripts/python/youtube_upload.py',
        'category': 'licence_record',
        'role': 'shadow', 'blocks_today': False,
        'disposition': 'advisory',
        'note': 'Per-asset rights_status declared and acceptable; absent/unreviewed refuses (youtube_upload.py:566-596). Shadow until verdict producer.'},
    'upload.repair_note': {
        'home': 'TOOLCHAIN/SYSTEM/scripts/python/youtube_upload.py',
        'category': None,
        'role': 'operational', 'blocks_today': True,
        'disposition': 'bookkeeping',
        'note': 'repair_note required at >=10 repairs (youtube_upload.py:597). Bookkeeping.'},
    'upload.caption_binding': {
        'tier': 1,  # captions bound to the sealed record, inserted and read back
        'sunset_keep': 'youtube_upload caption refusal enforcement live; row deletion does not remove it',
        'home': 'TOOLCHAIN/SYSTEM/scripts/python/youtube_upload.py',
        'category': 'word_sync',
        'role': 'subordinate', 'blocks_today': True,
        'note': 'Caption hash binding + alignment chain + SRT validation vs locked narration + insert/read-back (youtube_upload.py:1199-1700). Tier 1 from 2026-12-16: verdict producer is gating_producers.py (caption bytes hash to the bound hash in the sealed final_package record and pass validate_srt against the sealed narration alignment; a bound hash alone reads INCOMPLETE, conflicting spellings FAIL — review 13); duration bound and insert/read-back still refuse on the upload route.'},
    'render.preflight_binding': {
        'home': 'TOOLCHAIN/FROZEN_FORMAT_V1/tools/render_chunks.py',
        'category': None,
        'role': 'precondition', 'blocks_today': True,
        'note': 'Render-route preflight binding + package verify-inputs in every job (render_chunks.py:3823-4023, package_render_inputs.py:415, render.yml).'},
    'render.chunk_evidence': {
        'sunset_keep': 'render_chunks join refusal enforcement live; row deletion does not remove it',
        'home': 'TOOLCHAIN/FROZEN_FORMAT_V1/tools/render_chunks.py',
        'category': 'render_integrity',
        'role': 'shadow', 'blocks_today': False,
        'disposition': 'advisory',
        'note': 'Chunk evidence carry/load bindings: spec/input/env/plan/file/frame/dims/codec (render_chunks.py:1599,4155-4400).'},
    'render.encode_floor': {
        'sunset_keep': 'render_chunks join refusal enforcement live; row deletion does not remove it',
        'home': 'TOOLCHAIN/FROZEN_FORMAT_V1/tools/render_chunks.py',
        'category': 'render_integrity',
        'role': 'shadow', 'blocks_today': False,
        'disposition': 'advisory',
        'note': 'Encode-floor bitrate: unmeasurable/filler/frames-dims/below-floor refusals (render_chunks.py:1185).'},
    'render.join_proof': {
        'sunset_keep': 'render_chunks join refusal enforcement live; row deletion does not remove it',
        'home': 'TOOLCHAIN/FROZEN_FORMAT_V1/tools/render_chunks.py',
        'category': 'render_integrity',
        'role': 'shadow', 'blocks_today': False,
        'disposition': 'advisory',
        'note': 'Join proof: packet-identity, seams, chunk-contract, parameter sets, container (render_chunks.py:2502). Gate outcomes exist, no registry id until now.'},
    'render.assembly': {
        'sunset_keep': 'render_chunks join refusal enforcement live; row deletion does not remove it',
        'home': 'TOOLCHAIN/FROZEN_FORMAT_V1/tools/render_chunks.py',
        'category': 'render_integrity',
        'role': 'shadow', 'blocks_today': False,
        'disposition': 'advisory',
        'note': 'Assembly: gate-trio binding, segment dims, concat/mux, audio bake refusals (render_chunks.py:3078-3300).'},
    # --- shadow + measurement (inventory 84-85) ---
    'parity.film_parity_check': {
        'sunset_keep': 'RUNBOOK backup-route comparison tool; manual consumer named',
        'home': _TOOLS + 'film_parity_check.py',
        'category': 'render_integrity',
        'role': 'shadow', 'blocks_today': False,
        'note': 'No baked-in floor, no production consumer; '
                'measures only (parity calibration in '
                'progress).'},
    'tool.asset_mix': {
        'sunset_keep': 'measurement feeding the D15 cap; deleting the row deletes no cost',
        'home': _TOOLS + 'asset_mix.py', 'category': None,
        'role': 'operational', 'blocks_today': False,
        'note': 'Measurement only; its cap is '
                'stage.d15_asset_mix_cap.'},
    # --- standalone tools (inventory 86-93): seven have
    # no production consumer of their verdict;
    # catalogue_check's verdict IS consumed (its entry) ---
    'tool.design_precheck': {
        'sunset_keep': 'RUNBOOK design-authoring step before scene seal; named consumer',
        'home': _TOOLS + 'design_precheck.py',
        'category': None,
        'role': 'operational', 'blocks_today': False,
        'note': 'No production consumer of its verdict.'},
    'tool.catalogue_check': {
        'home': _TOOLS + 'catalogue_check.py',
        'category': None,
        'role': 'operational', 'blocks_today': True,
        'disposition': 'bookkeeping',
        'note': 'CORRECTION (audit fix round, 2026-12-08; '
                'supersedes the Stage 1 note, which said no '
                'verdict is consumed): the consumer DOES '
                'consume the comparison verdict. '
                'youtube_upload.py loads catalogue_check; '
                '_catalogue_step sets its verdict ok = '
                'appended AND compare_catalogue(...)["ok"], '
                'and cmd_set_visibility raises UploadError '
                'BEFORE any visibility change when that '
                'verdict is not ok. The step is mandatory '
                'for every packet (era deletion family 5) '
                'on the set-visibility route; a '
                'mismatch blocks every packet (era '
                'deletion family 6). '
                'Migration round (2026-12-10): disposition '
                'BOOKKEEPING (placement synthesis + '
                'executed red-team verdict 6: catalogue '
                'reconciliation is a post-release channel '
                'operation, not one of the six release '
                'facts). It stays named and REPORTED; at '
                'the authority flip its consumer stops '
                'gating visibility. The coordinator\u2019s '
                '2026-12-09 keep-blocking recommendation '
                'is superseded; the owner may overrule.'},
    'tool.docpage_readability': {
        'sunset_keep': 'standalone readability tool with negative suite; no verdict cost on release path',
        'home': _TOOLS + 'docpage_readability.py',
        'category': None,
        'role': 'operational', 'blocks_today': False,
        'note': 'No production consumer of its verdict.'},
    'tool.small_speaker_check': {
        'sunset_keep': 'final_gates advisory leg runs every final-gates run; reporting live',
        'home': _TOOLS + 'small_speaker_check.py',
        'category': None,
        'role': 'operational', 'blocks_today': False,
        'note': 'No production consumer of its verdict.'},
    'tool.unexpected_text_scan': {
        'sunset_keep': 'final_gates advisory leg runs every final-gates run; reporting live',
        'home': _TOOLS + 'unexpected_text_scan.py',
        'category': None,
        'role': 'operational', 'blocks_today': False,
        'note': 'Verdict consumed by final_gates: since '
                'audit 2026-12-15 untriaged/undeclared-'
                'overlay flags (hash-bound triage) are a '
                'blocking-class FAIL under '
                '--require-film-checks.'},
    'tool.golden_diff': {
        'sunset_keep': 'golden comparison tool used by gate_negative_tests; manual consumer named',
        'home': _TOOLS + 'golden_diff.py',
        'category': None,
        'role': 'operational', 'blocks_today': False,
        'note': 'No production consumer of its verdict.'},
    'tool.music_bed': {
        'sunset_keep': 'hash-verified music bank verification on production path; enforcement live',
        'home': _TOOLS + 'music_bed.py', 'category': None,
        'role': 'operational', 'blocks_today': False,
        'note': 'Verification half: the hash-verified track '
                'bank + seeded pick. First production use '
                'is E16.'},
}


CATEGORIES = ('claim_binding', 'licence_record',
              'design_framing', 'word_sync',
              'render_integrity', 'final_viewing')
_VERDICTS = frozenset({'PASS', 'FAIL', 'INCOMPLETE',
                       'NOT_APPLICABLE'})
_DECIDING_ROLES = frozenset({'core', 'subordinate'})
_FINDING_ROLES = frozenset({'advisory', 'shadow'})


def _class_outcome(member_ids, verdicts):
    """The outcome of one class of members: FAIL when any
    member FAILs; INCOMPLETE when any member is missing,
    INCOMPLETE, or NOT_APPLICABLE without a registry
    `na_allowed` grandfather entry for that check, and
    none FAIL (absence is never a pass); PASS only when
    every member is present and PASS, or NOT_APPLICABLE
    under its named grandfather entry (era predicates
    and vacuous-scope checks — the registry names each
    one and why). Red-team landed 1 (2026-12-10,
    executed): the previous rule accepted ANY deciding
    NOT_APPLICABLE as satisfied, so a verdict map with
    every check NOT_APPLICABLE (carve-outs PASS) read
    all six categories PASS and release_ready True —
    unjudged content as a clean release. Grandfathered
    NA members are still NAMED in `na_members`; refused
    ones are named in `na_refused`."""
    outcome = 'PASS'
    for rid in member_ids:
        verdict = verdicts.get(rid)
        if verdict == 'FAIL':
            return 'FAIL'
        if verdict is None or verdict == 'INCOMPLETE':
            outcome = 'INCOMPLETE'
        elif verdict == 'NOT_APPLICABLE' and not \
                CHECK_REGISTRY[rid].get('na_allowed'):
            outcome = 'INCOMPLETE'
    return outcome


def _entry_stages(rid, entry):
    """The episode stages at which an entry can run, or
    None when it can run at any stage. An entry may carry
    an explicit 'stages' tuple; the check_render and
    final_gates families are bound to the render stages
    by prefix (they judge the rendered film, which does
    not exist before full_render)."""
    stages = entry.get('stages')
    if stages is not None:
        return stages
    if rid.startswith(('check_render.', 'final_gates.')):
        return ('full_render', 'final_package')
    return None


def tier1_ids():
    """The fifteen tier-1 registry ids (owner-approved
    شورا ruling 2026-12-16): the only checks whose
    FAIL/INCOMPLETE/missing verdict blocks release.
    Derived from the registry rows' `tier` field — the
    single home; no second list exists to drift."""
    return frozenset(
        rid for rid, entry in CHECK_REGISTRY.items()
        if entry.get('tier') == 1)


def is_tier1(rid):
    return CHECK_REGISTRY.get(rid, {}).get('tier') == 1


def category_report(record_verdicts, stage=None,
                    episode=None):
    """The six lean-contract category outcomes for one
    record's per-check verdicts.

    `record_verdicts` maps registry id -> verdict, one of
    PASS / FAIL / INCOMPLETE / NOT_APPLICABLE. An unknown
    id or an invalid verdict raises ValueError — the
    report fails closed rather than guessing.

    A category is decided ONLY by its tier-1 members
    (check tiering, owner-approved شورا ruling
    2026-12-16): FAIL if any of them FAILs; INCOMPLETE
    if any is missing or INCOMPLETE and none FAIL; PASS
    only when every one is present and PASS (or
    NOT_APPLICABLE under a registry na_allowed entry —
    see _class_outcome; those members are named in
    `na_members`). Every non-tier-1 verdict is advisory
    at release: a FAIL is named in `advisory_findings`,
    a present INCOMPLETE in `advisory_incomplete`, and
    neither decides a category nor release_ready —
    fix-next-time, never holding publication.

    `stage` scopes the report to one episode stage: a
    deciding member that cannot run at that stage is
    NOT_RUN — excluded from its category, never counted
    INCOMPLETE and never PASS. (Before the migration
    round the report was stage-blind: a scene_sample
    record read INCOMPLETE on render_integrity and
    final_viewing simply because the film did not exist
    yet — executed finding, red-team verdict 3.)

    Role/disposition/blocks_today no longer decide
    release (tier does); they remain the honest
    inventory of what each check is and where else it
    still refuses. Entries carrying a `disposition`
    are reported in `non_category`, each with its
    verdict (missing = INCOMPLETE): bookkeeping and
    demoted carve-outs alike are reported, not gated —
    only a tier-1 carve-out would gate, and none is
    tier 1. `preconditions` reports the tier-1
    precondition outcome (none is tier 1, so PASS);
    demoted precondition FAILs land in
    `advisory_findings` like every other demoted FAIL.
    `blocking_today`/`blocking_today_members` stay in
    the report shape for consumers, always PASS/empty
    under tiering: no non-tier-1 row decides release
    through a side class.

    This report, recomputed by release_check, IS the
    release decision for episode 18+."""
    if stage is not None and stage not in (
            'topic', 'comparison', 'text_lock', 'voice',
            'scene_sample', 'full_render',
            'final_package'):
        # Seventh verdict J: an unvalidated stage name
        # (a typo) scoped every deciding member out and
        # read NOT_RUN/PASS.
        raise ValueError(f'unknown stage: {stage!r}')
    if not isinstance(record_verdicts, dict):
        raise ValueError(
            'record_verdicts must be a mapping of registry '
            'id -> verdict')
    for rid, verdict in record_verdicts.items():
        if not isinstance(rid, str) \
                or rid not in CHECK_REGISTRY:
            raise ValueError(f'unknown registry id: {rid!r}')
        if not isinstance(verdict, str) \
                or verdict not in _VERDICTS:
            raise ValueError(
                f'invalid verdict for {rid!r}: {verdict!r}')

    def in_stage(rid, entry):
        # Neon verdict: an explicit FAIL is never
        # stage-dropped — a D12 FAIL at final_package
        # decides even though D12 runs at scene_sample.
        if record_verdicts.get(rid) == 'FAIL':
            return True
        stages = _entry_stages(rid, entry)
        return stage is None or stages is None \
            or stage in stages

    # Face occlusion blocks only from Episode 21 (round 2);
    # a sealed <E21 record keeps its legacy advisory excuse
    # and is never re-judged under the new role. Episode
    # undeclared fails closed (blocking), matching
    # face_occlusion_blocking.
    face_legacy = (isinstance(episode, int)
                   and not isinstance(episode, bool)
                   and episode
                   < FACE_OCCLUSION_BLOCKING_FROM_EPISODE)
    categories = {}
    na_members = {}
    na_refused = []
    for category in CATEGORIES:
        members = [rid for rid, entry in CHECK_REGISTRY.items()
                   if entry['category'] == category
                   and entry.get('tier') == 1
                   and in_stage(rid, entry)
                   and not (face_legacy
                            and rid == 'layer.face_overlap')]
        if stage is not None and not members:
            categories[category] = 'NOT_RUN'
        else:
            categories[category] = _class_outcome(
                members, record_verdicts)
        na = [rid for rid in members
              if record_verdicts.get(rid) == 'NOT_APPLICABLE']
        if na:
            na_members[category] = na
        na_refused += [rid for rid in na
                       if not CHECK_REGISTRY[rid]
                       .get('na_allowed')]
    preconditions = [rid for rid, entry in CHECK_REGISTRY.items()
                     if entry['role'] == 'precondition'
                     and entry.get('tier') == 1]
    findings = [rid for rid, entry in CHECK_REGISTRY.items()
                if (entry.get('tier') != 1
                    or (face_legacy
                        and rid == 'layer.face_overlap'))
                and record_verdicts.get(rid) == 'FAIL']
    advisory_incomplete = [
        rid for rid, entry in CHECK_REGISTRY.items()
        if entry.get('tier') != 1
        and record_verdicts.get(rid) == 'INCOMPLETE']
    non_category = {}
    for rid, entry in CHECK_REGISTRY.items():
        disposition = entry.get('disposition')
        if disposition is None:
            continue
        non_category[rid] = {
            'disposition': disposition,
            'verdict': record_verdicts.get(rid, 'INCOMPLETE')}
    na_refused += [
        rid for rid in preconditions
        if record_verdicts.get(rid) == 'NOT_APPLICABLE'
        and not CHECK_REGISTRY[rid].get('na_allowed')]
    # Tiering: no side class decides release. The
    # blocking_today report fields stay for shape
    # compatibility, always empty/PASS.
    blocking_today = []
    # A tier-1 carve-out NOT_APPLICABLE stands only
    # under a registry na_allowed entry (no carve-out
    # is tier 1 today; demoted carve-out NA is
    # advisory, reported in non_category).
    na_refused += [
        rid for rid, entry in non_category.items()
        if entry['disposition'] == 'carve_out'
        and is_tier1(rid)
        and entry['verdict'] == 'NOT_APPLICABLE'
        and not CHECK_REGISTRY[rid].get('na_allowed')]
    return {'categories': categories,
            'preconditions': _class_outcome(
                preconditions, record_verdicts),
            'blocking_today': _class_outcome(
                blocking_today, record_verdicts),
            'blocking_today_members': blocking_today,
            'advisory_findings': findings,
            'advisory_incomplete': advisory_incomplete,
            'tier1_members': sorted(tier1_ids()),
            'non_category': non_category,
            'na_members': na_members,
            'na_refused': sorted(set(na_refused))}


def release_ready(report):
    """The lean-contract release predicate over a
    category_report: every category PASS (decided by
    tier-1 members only since the 2026-12-16 tiering),
    tier-1 preconditions PASS, no refused tier-1
    NOT_APPLICABLE, and every tier-1 carve-out PASS
    (none today). Advisory findings/incomplete and
    bookkeeping/demoted-carve-out entries are
    reported, never gated. A report missing the
    blocking_today outcome is not a category_report
    this predicate can trust — absence is never a
    pass."""
    if any(outcome != 'PASS'
           for outcome in report['categories'].values()):
        return False
    if report['preconditions'] != 'PASS':
        return False
    if report.get('blocking_today') != 'PASS':
        return False
    if report.get('na_refused'):
        return False
    return all(entry['verdict'] in (
                   'PASS', 'NOT_APPLICABLE')
               for rid, entry
               in report['non_category'].items()
               if entry['disposition'] == 'carve_out'
               and is_tier1(rid))


def _no_duplicate_keys(pairs):
    """json object_pairs_hook (fix round 2, 2026-12-08):
    a record carrying the same id twice is refused — a
    plain dict load silently kept the LAST value, so a
    core FAIL followed by a PASS reported PASS and
    exited 0."""
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(
                f'duplicate key in record JSON: {key!r}')
        out[key] = value
    return out


def release_blocking_ids():
    """Checks whose failure blocks RELEASE — the
    fifteen tier-1 rows (owner-approved شورا ruling
    2026-12-16, superseding the 92 deciding/
    precondition/carve-out set). Published in
    docs/RULES.md C03 alongside the all-blocks_today
    number (blocking_today_ids), both pinned against
    this computation by the registry tests so neither
    can drift silently. Rows outside tier 1 may still
    refuse in an upstream consumer (blocks_today);
    at release they are advisory and reported.
    layer.face_overlap is tier 1 from Episode 21;
    sealed <E21 records keep its legacy advisory
    excuse in category_report."""
    return tier1_ids()


def blocking_today_ids():
    """Every registry row whose failure blocks
    SOMETHING today (all blocks_today=True rows):
    release (tier 1), a stage seal, the render/upload
    route, or a channel operation.
    Published beside release_blocking_ids() in
    docs/RULES.md C03 (Batch 3 honest numbers) and
    pinned by the registry tests."""
    return frozenset(
        rid for rid, entry in CHECK_REGISTRY.items()
        if entry['blocks_today'])


def flip_blockers():
    """Checks still blocking the authority flip: every
    blocks_today=True shadow/advisory entry without a
    disposition, plus every producer-less gating id.
    Empty since the flip (owner ruling 2026-12-10): the
    eighteen advisory/shadow blockers (nineteen at
    the flip, minus the deleted upload.qc_block)
    gained disposition
    'advisory', check_render.* + F7 resolved as derived
    producer records. A future entry that re-opens either
    class re-appears here by construction."""
    out = [rid for rid, entry in CHECK_REGISTRY.items()
           if entry['blocks_today']
           and entry['role'] in ('advisory', 'shadow')
           and not entry.get('disposition')]
    out += sorted(NO_PRODUCER_GATING_IDS)
    return sorted(set(out))


def merge_check_verdicts(*maps):
    """Merge producers' per-check verdict maps into one.

    WS3 (K5): a duplicate id is REFUSED, never last-wins —
    a FAIL followed by a PASS must not release. Unknown
    ids and invalid verdicts raise too: the merged map is
    exactly what category_report judges, so it fails
    closed at construction."""
    out = {}
    for verdicts in maps:
        if not isinstance(verdicts, dict):
            raise ValueError(
                'check verdicts must be a mapping of '
                'registry id -> verdict')
        for rid, verdict in verdicts.items():
            if rid not in CHECK_REGISTRY:
                raise ValueError(
                    f'unknown registry id: {rid!r}')
            if not isinstance(verdict, str) \
                    or verdict not in _VERDICTS:
                raise ValueError(
                    f'invalid verdict for {rid!r}: '
                    f'{verdict!r}')
            if rid in out:
                raise ValueError(
                    f'duplicate verdict for {rid!r}: '
                    f'{out[rid]!r} then {verdict!r} — '
                    'refused, never last-wins')
            out[rid] = verdict
    return out


def load_verdicts_doc(text):
    """Parse a producer verdict document (the validator's
    --verdicts-out JSON) with duplicate keys refused at
    every level, then validate its shape AND its internal
    consistency: {verdicts: {registry id: verdict},
    findings: [{check_id, kind, text}], incomplete: [...],
    unmapped: [text]}.

    Consistency (red-team landed 1, executed at the
    release consumer): a finding/incomplete row with a
    null check_id is refused outright — the producer's
    own writer derives `unmapped` from exactly those
    rows, so a null-id row beside `unmapped: []` is a
    forged or corrupted document, and it previously
    coexisted with all-PASS verdicts through
    release_check. `unmapped` must equal the derived
    null-id set (empty, since null ids refuse). Every
    finding's check_id must carry a FAIL verdict and
    every incomplete row's an INCOMPLETE verdict — a
    blocking finding under a PASS verdict is the same
    forgery in tagged form. Raises ValueError on any
    doubt — the consumer fails closed."""
    import json
    doc = json.loads(text,
                     object_pairs_hook=_no_duplicate_keys)
    if not isinstance(doc, dict):
        raise ValueError('verdict document is not an object')
    verdicts = doc.get('verdicts')
    merge_check_verdicts(verdicts)  # validates ids/verdicts
    for field, want in (('findings', 'FAIL'),
                        ('incomplete', 'INCOMPLETE')):
        rows = doc.get(field)
        if not isinstance(rows, list) or not all(
                isinstance(r, dict)
                and isinstance(r.get('text'), str)
                and r['text'].strip()
                and r.get('check_id') in CHECK_REGISTRY
                and isinstance(r.get('kind'), str)
                for r in rows):
            raise ValueError(
                f'verdict document {field} is malformed '
                '(null or unknown check_id rows refuse — '
                'an untagged finding fails closed)')
        for r in rows:
            if verdicts.get(r['check_id']) != want:
                raise ValueError(
                    f"verdict document {field} row for "
                    f"{r['check_id']!r} stands under verdict "
                    f"{verdicts.get(r['check_id'])!r}, not "
                    f"{want} — findings and verdicts "
                    'disagree, refused')
    unmapped = doc.get('unmapped')
    if not isinstance(unmapped, list) or not all(
            isinstance(u, str) and u.strip()
            for u in unmapped):
        raise ValueError(
            'verdict document unmapped is malformed')
    if unmapped:
        raise ValueError(
            'verdict document carries unmapped findings '
            f'({unmapped!r}) — a finding with no call-site '
            'check id fails closed (WS3)')
    return doc


PRODUCER_CHECK_IDS = tuple(sorted(
    rid for rid in CHECK_REGISTRY
    if rid.startswith(('preflight.', 'layer.', 'validator.',
                       'focal_face.'))))

# Gating ids whose producer is the gating-producers
# document (TOOLCHAIN/SYSTEM/scripts/python/
# gating_producers.py, 2026-12-10): the nine ids that
# were producer-less and underived after red-team
# landed 1 (seventh verdict A pinned 21 producer-less
# gating ids; check_render.* and stage.f7 were the
# derivable ones, these nine were not), plus
# stage.m1_comparison_evidence (verifier item 8: the
# comparison evidence the release recompute never
# re-derived), stage.x8_claim_verification (Batch
# C item 12: the deciding claim-binding seal the
# recompute now re-derives) and, from the 2026-12-16
# tiering, upload.caption_binding (tier 1: the bound
# caption hash in the sealed record). The producer
# runs the existing computations — episode_state's
# seal/D12/D16/A4/attestation/trust/adjudication/M1 error
# functions, youtube_upload.parse_publication_package,
# package_render_inputs.verify_inputs — and emits ONE
# bound verdict document (kind 'gating_verdicts')
# carrying exactly this id set plus the evidence
# hashes it judged. release_check accepts these ids
# ONLY from that document shape; a verdict for one of
# them declared in any other document reads
# INCOMPLETE — never silently declarable.
GATING_PRODUCER_IDS = frozenset({
    'stage.d12_samples_measurement',
    'stage.d16_fresh_eyes_factual',
    'stage.a4_proof_narration',
    'stage.record_integrity',
    'stage.attestation_coverage',
    'stage.seal_trust_bindings',
    'stage.adjudication_release',
    'stage.m1_comparison_evidence',
    'stage.x8_claim_verification',
    'stage.production_line',
    'upload.package_metadata',
    'upload.caption_binding',
    'render.preflight_binding',
})
# Conversion-check ids whose producer is
# conversion_checks.py (kind 'conversion_verdicts').
# stage.p2_channel_identity's verdict counts only from
# the producer document, bound to the packet (demoted
# from release-deciding by the 2026-12-16 tiering; the
# upload route still refuses a wrong channel).
CONVERSION_PRODUCER_IDS = frozenset({
    'stage.x5_exact_quote',
    'stage.x3_narration_numbers',
    'stage.t5_catalogue_maintenance',
    'stage.v3_tts_route',
    'stage.p2_channel_identity',
})
# FLIP (owner ruling 2026-12-10): check_render.* and
# stage.f7 are RESOLVED, not producer-less. Their
# producer records exist and release_check consumes
# them as the only evidence: check_render verdicts
# count ONLY from check_render.py's outcomes document
# (origin 'check_render'; a declared PASS in any other
# document reads INCOMPLETE, closed at the flip), and
# F7 is derived by release_check itself from the
# validated cold_pass/owner_view record bound to the
# film hash (any declared F7 verdict is overwritten).
CHECK_RENDER_PRODUCER_IDS = frozenset(
    rid for rid in CHECK_REGISTRY
    if rid.startswith('check_render.'))
DERIVED_GATING_IDS = CHECK_RENDER_PRODUCER_IDS | {
    'stage.f7_final_film_cold_review'}
# Gating ids with NO producer and NO derivable producer
# record: none. Kept as the named empty set so
# flip_blockers() and the release consumer's rule stay
# explicit — a future gating id added without a
# producer must be named here and will block the flip
# predicate again.
NO_PRODUCER_GATING_IDS = frozenset()
UNDERIVED_GATING_IDS = frozenset()


def producer_verdict_problems(record):
    """WS4: validate a preflight record's WS3 check_verdicts
    shape for the render consumers (package_render_inputs
    --verify-inputs in every render job, and the join in
    render_chunks). A record carrying the field must carry
    exactly the producer-owned id set (count equality —
    absence is never a pass), valid verdicts, and no
    recorded conflicts. A legacy record without the field
    is judged as written (sealed history); the new shape is
    accepted, never refused for being new, and never
    trusted unvalidated."""
    if not isinstance(record, dict) \
            or 'check_verdicts' not in record:
        return []
    problems = []
    # F5 (sixth verdict): one loader discipline for
    # every shape — a check_verdicts record carrying
    # unmapped/findings/incomplete rows is refused
    # exactly as the verdicts document is. The writer
    # emits none of these keys; their presence is a
    # forged or corrupted record.
    for field in ('unmapped', 'findings', 'incomplete'):
        rows = record.get(field)
        if rows:
            problems.append(
                f'check_verdicts record carries {field} '
                f'rows ({rows!r}) — refused, as in the '
                'verdicts document shape')
    conflicts = record.get('check_verdict_conflicts')
    if conflicts:
        problems.append(
            f'check_verdict_conflicts recorded: {conflicts!r}')
    verdicts = record.get('check_verdicts')
    try:
        merged = merge_check_verdicts(verdicts)
    except ValueError as exc:
        return problems + [str(exc)]
    # Seventh verdict J: chunk jobs checked only the
    # record's shape — mutated FAIL verdicts exited 0.
    # Tiering (2026-12-16): a FAIL/INCOMPLETE producer
    # verdict is a render problem here ONLY for tier-1
    # ids (minus excused legacy layers); demoted
    # verdicts are advisory — reported through
    # category_report, never refusing the render.
    # Record-shape completeness below is unchanged: a
    # record missing producer ids is malformed, not
    # advisory.
    excused = {f'layer.{layer}'
               for layer in excused_layers(record)}
    for rid, verdict in sorted(merged.items()):
        if not is_tier1(rid):
            continue
        if verdict == 'FAIL' and rid not in \
                ADVISORY_FINDING_CHECK_IDS \
                and rid not in excused:
            problems.append(
                f'check_verdicts {rid} is FAIL')
        elif verdict == 'INCOMPLETE':
            problems.append(
                f'check_verdicts {rid} is INCOMPLETE')
    missing = [rid for rid in PRODUCER_CHECK_IDS
               if rid not in merged]
    extra = [rid for rid in merged
             if rid not in PRODUCER_CHECK_IDS]
    if missing:
        problems.append(
            'check_verdicts missing producer ids: '
            + ', '.join(missing))
    if extra:
        problems.append(
            'check_verdicts carries ids the producer does '
            'not own: ' + ', '.join(extra))
    return problems


def _report_cli(argv):
    import json
    import sys
    if len(argv) != 2 or argv[0] != 'report':
        print('usage: lean_contract.py report <record.json>',
              file=sys.stderr)
        return 2
    with open(argv[1], encoding='utf-8') as fh:
        try:
            verdicts = json.load(
                fh, object_pairs_hook=_no_duplicate_keys)
        except ValueError as exc:
            print(f'refusing the record: {exc}',
                  file=sys.stderr)
            return 2
    report = category_report(verdicts)
    print(json.dumps(report, indent=2, sort_keys=True))
    # Seventh verdict J: the report CLI exited 0 on FAIL.
    return 0 if release_ready(report) else 1


if __name__ == '__main__':
    import sys
    raise SystemExit(_report_cli(sys.argv[1:]))
