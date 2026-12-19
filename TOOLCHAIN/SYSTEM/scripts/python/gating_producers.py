#!/usr/bin/env python3
"""Gating producers (lean-contract migration, 2026-12-10).

The thirteen gating registry ids: the nine that had no producer after
red-team landed 1 (seventh verdict A) — their verdicts
could only be declared, so release_check read them
INCOMPLETE and no complete packet could release:

  stage.d12_samples_measurement   _d12_machine_errors
  stage.d16_fresh_eyes_factual    _factual_review_errors
  stage.a4_proof_narration        _stage_check_proof
  stage.record_integrity          load + chain/date/
                                  receipt/all-artifacts
  stage.attestation_coverage      _attestation_coverage_
                                  errors, every stage
  stage.seal_trust_bindings       _d6_machine_errors +
                                  _full_render_preflight_
                                  errors + _final_gates_
                                  binding_errors
  stage.adjudication_release      derived from the
                                  final-gates binding run
                                  (its tail IS
                                  _released_outcome_
                                  errors; see below)
  stage.m1_comparison_evidence    _comparison_evidence_
                                  errors (verifier item 8:
                                  the flipped release
                                  recompute re-derives the
                                  comparison evidence, not
                                  only the comparison seal)
  stage.x8_claim_verification     _claim_verification_
                                  errors (Batch C item 12:
                                  deciding claim_binding
                                  member, every open entry)
  stage.production_line           _line_checklist_
                                  errors, every stage
                                  (Batch 3 carve-out,
                                  every open entry)
  upload.package_metadata         youtube_upload.
                                  parse_publication_package
  upload.caption_binding          caption bytes hash to
                                  the sealed bound hash
                                  and validate_srt vs the
                                  sealed alignment (tier
                                  1, 2026-12-16 tiering;
                                  review 13)
  render.preflight_binding        package_render_inputs.
                                  verify_inputs

Cutover (review 12): the schema-2 gating document
is regenerated from the packet by this producer at
seal/schedule time, never carried across a code
rollback — a verifier taking over regenerates it
with its matching producer and rechecks the packet
it is judging; a prior artifact is evidence only
for the packet it still matches.

This module invents no check: every verdict is the
existing computation's error list, mapped honestly —
errors present = FAIL, computation ran clean = PASS,
input missing / entry absent / closed-packet
hash-only = INCOMPLETE. Absence is never a pass.

Adjudication derivation (exact, recorded in
lean_contract.GATING_PRODUCER_IDS): _final_gates_
binding_errors validates the run record first and
returns _released_outcome_errors(...) as its tail.
So: binding run clean => every released outcome was
validated => PASS. Binding errors naming a released
entry / class binding / checker-defect ticket => the
adjudication claim itself failed => FAIL. Binding
errors of any other kind => the run record never
reached adjudication validation => INCOMPLETE, never
a guessed PASS or FAIL.

Output: ONE verdict document, kind 'gating_verdicts',
schema 2 (schema 1 was the twelve-id pre-tiering shape;
release_check still consumes it for those twelve, with
the absent caption verdict INCOMPLETE), carrying
exactly the thirteen ids, the packet
binding {episode, inputs_sha256, tool_commit} and the
evidence hashes of the bytes judged {state_sha256,
package_sha256, render_inputs_sha256,
final_package_sha256, captions_sha256,
alignment_sha256} (null where the
input was absent — release_check refuses a PASS whose
evidence hash is missing). release_check accepts
these ids only from this document shape.

CLI:
  gating_producers.py --state episode-state.json
      --package publication-package.md
      --render-inputs inputs-tree
      --captions captions.srt
      --alignment narration-alignment.json
      --episode 18 --inputs-sha256 HEX --tool-commit SHA
      [--out gating-verdicts.json]

Every input flag is optional at the CLI so a partial
packet still gets an honest document (missing input =
INCOMPLETE for its ids); the binding flags are
required — an unbound document is declaration.
Exit: 0 all PASS, 1 any FAIL/INCOMPLETE, 2 binding
refused (no document emitted). The document is
written on exit 1 as well: exit 1 means "not
release-ready", not "no usable document" — before
the final_package seal the caption verdict is
INCOMPLETE by design, so a pre-final invocation
writes an honest intermediate document and exits 1;
callers that need a release-ready verdict run it
after sealing, and the private viewing upload does
not require this producer to pass.
"""
import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import episode_state as E  # noqa: E402
import youtube_upload as Y  # noqa: E402

GATING_IDS = (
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
)
# Stages a release packet must carry before upload.
# final_package is recorded at publication, after the
# release recompute, so it is judged when present and
# not demanded here.
REQUIRED_STAGES = ('topic', 'comparison', 'text_lock',
                   'voice', 'scene_sample', 'full_render')
_ADJUDICATION_MARKERS = ('released entry',
                         'release bound into entry',
                         'checker-defect ticket',
                         'ADJUDICATED')


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _verdict(errors, incomplete_reason=None):
    """(verdict, findings) from an error list. A named
    incomplete reason outranks PASS but never hides a
    FAIL the computation actually found. Errors that
    ALL carry the seal's own cannot-judge markers
    ('INCOMPLETE: ' prefix, D12 'is BLOCKED:') read
    INCOMPLETE, not FAIL — the computation could not
    run, and release_check refuses a gating INCOMPLETE
    by name, so nothing is excused by the distinction."""
    errors = [str(e) for e in errors]
    if errors and all(
            e.startswith('INCOMPLETE: ')
            or ' is BLOCKED:' in e for e in errors):
        return 'INCOMPLETE', errors
    if errors:
        return 'FAIL', errors
    if incomplete_reason:
        return 'INCOMPLETE', [incomplete_reason]
    return 'PASS', []


def _package_render_inputs():
    tools = (HERE.parents[2] / 'FROZEN_FORMAT_V1'
             / 'tools')
    spec = importlib.util.spec_from_file_location(
        'package_render_inputs',
        tools / 'package_render_inputs.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _render_inputs_digest(inputs):
    """Digest of the exact files verify_inputs judges:
    the gate record, the bound shotlist and data.json,
    name-bound so a swap changes the digest."""
    digest = hashlib.sha256()
    found = False
    for rel in ('gates/preflight-record.json',
                'gates/samples-record.json',
                'gates/shotlist.json',
                'gates/manifest.json',
                'project/src/data.json'):
        path = Path(inputs) / rel
        if path.is_file():
            found = True
            digest.update(rel.encode())
            digest.update(b'\0')
            digest.update(path.read_bytes())
            digest.update(b'\0')
    return digest.hexdigest() if found else None


_STATE_ABSENT = object()


def _strict_json_loads(text):
    """json.loads rejecting duplicate keys at every
    object level (review 12): a duplicated caption
    spelling must not silently resolve to the last
    value before the conflict check sees it."""
    def no_dupes(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(
                    f'duplicate JSON key {key!r} — '
                    'ambiguous bindings refuse, never '
                    'resolve to the last value')
            obj[key] = value
        return obj
    return json.loads(text, object_pairs_hook=no_dupes)


def _state_snapshot(state_path):
    """One read of the state record (review 11):
    (evidence_sha256, record|None, load_error|None).
    The stage verdicts and the caption verdict judge
    this single snapshot, so state_sha256 and
    final_package_sha256 always describe the same
    record even if record_stage replaces the file
    between the two computations. Validation mirrors
    episode_state.load on the bytes actually read."""
    if state_path is None:
        return None, None, _STATE_ABSENT
    state_path = Path(state_path)
    if state_path.is_symlink():
        return None, None, ValueError(
            'Episode state record missing or unsafe: '
            + str(state_path))
    try:
        data = state_path.read_bytes()
    except FileNotFoundError:
        # Absent at the one snapshot (review 12): the
        # verdicts stay INCOMPLETE even if the record
        # appears a moment later — no helper re-checks
        # existence and judges a different record.
        return None, None, _STATE_ABSENT
    except OSError as exc:
        return None, None, ValueError(
            'Episode state record unreadable: '
            + str(state_path) + ': ' + str(exc))
    evidence_sha = _sha256_bytes(data)
    try:
        record = json.loads(data.decode('utf-8'))
    except (ValueError, UnicodeDecodeError) as exc:
        return evidence_sha, None, ValueError(
            'Episode state record unreadable: '
            + str(state_path) + ': ' + str(exc))
    if not isinstance(record, dict) \
            or record.get('schema') != E.SCHEMA:
        return evidence_sha, None, ValueError(
            'Unknown episode state schema: '
            + str(state_path))
    if record.get('state_sha256') != E._seal(record):
        return evidence_sha, None, ValueError(
            'Episode state record has been altered '
            'since it was sealed: ' + str(state_path))
    return evidence_sha, record, None


def _state_verdicts(state_path, episode, snapshot=None):
    """The eight stage.* verdicts + state evidence hash.
    Returns ({rid: (verdict, findings)}, sha|None).
    Raises ValueError when the record's episode identity
    contradicts the binding episode — no document may
    bind verdicts to the wrong episode."""
    ids = [r for r in GATING_IDS if r.startswith('stage.')]
    if snapshot is None:
        snapshot = _state_snapshot(state_path)
    evidence_sha, record, load_exc = snapshot
    if load_exc is _STATE_ABSENT:
        reason = ('no episode-state record supplied — '
                  'the seal computations cannot run')
        return {r: ('INCOMPLETE', [reason]) for r in ids}, None
    state_path = Path(state_path)
    base = state_path.parent
    if load_exc is not None:
        exc = load_exc
        # Present but unreadable / schema / self-hash:
        # judged, and bad. Record integrity FAILs; the
        # computations that need a loaded record cannot
        # run at all.
        out = {r: ('INCOMPLETE',
                   ['episode-state record did not load: '
                    + str(exc)]) for r in ids}
        out['stage.record_integrity'] = (
            'FAIL', ['episode-state record did not load: '
                     + str(exc)])
        return out, evidence_sha
    ep_num = E._record_episode_number(record)
    if ep_num is not None and episode is not None \
            and ep_num != episode:
        raise ValueError(
            f'episode-state record is episode {ep_num}, '
            f'not the binding episode {episode} — '
            'verdicts for one episode must not bind '
            'another')
    stages = record.get('stages', {})
    if not isinstance(stages, dict):
        stages = {}
    entries = {s: stages.get(s) for s in E.STAGES}
    missing = [s for s in REQUIRED_STAGES
               if not isinstance(entries.get(s), dict)]
    closed_list, closed_errors = E._closed_packet_paths()
    closed = bool(closed_list) and E._is_closed_packet(
        str(state_path))
    # Why a stage computation may not read PASS even
    # when its error list is empty: the [] would be
    # vacuous (closed / entry absent), and vacuity is
    # not a judgement.
    def vacuity(stage):
        if closed:
            return ('closed packet: hash-only, the stage '
                    'rules are not re-derived — no current '
                    'verdict exists to emit')
        if not isinstance(entries.get(stage), dict):
            return (f"stage '{stage}' is not recorded — "
                    'the computation has nothing to judge')
        return None

    out = {}
    # record_integrity: the hash family judges every
    # record, closed included — that is its
    # doctrine. A packet missing required stages is
    # incomplete, not intact-for-release.
    errors = []
    errors.extend(E._all_artifacts_errors(record, base))
    errors.extend(E._chain_errors(record))
    errors.extend(E._date_errors(record))
    errors.extend(E._receipt_chain_errors(record))
    if closed_errors:
        errors.extend(closed_errors)
    out['stage.record_integrity'] = _verdict(
        errors,
        'required stage(s) not recorded: '
        + ', '.join(missing) if missing else None)
    # d12 / d16 / a4: direct computations.
    entry = entries.get('scene_sample')
    out['stage.d12_samples_measurement'] = _verdict(
        E._d12_machine_errors(entry, base=base,
                              ep_num=ep_num)
        if isinstance(entry, dict) and not vacuity(
            'scene_sample') else [],
        vacuity('scene_sample'))
    out['stage.d16_fresh_eyes_factual'] = _verdict(
        E._factual_review_errors(record, entry, base=base)
        if isinstance(entry, dict) and not vacuity(
            'scene_sample') else [],
        vacuity('scene_sample'))
    entry = entries.get('text_lock')
    out['stage.a4_proof_narration'] = _verdict(
        E._stage_check_proof(record, 'text_lock', entry,
                             base,
                             record_path=str(state_path))
        if isinstance(entry, dict) and not vacuity(
            'text_lock') else [],
        vacuity('text_lock'))
    # attestation_coverage: every recorded stage, the
    # seal's own extracted computation. Missing required
    # stages read INCOMPLETE.
    errors = []
    for stage in E.STAGES:
        entry = entries.get(stage)
        if not isinstance(entry, dict):
            continue
        errors.extend(E._attestation_coverage_errors(
            record, stage, entry))
    incomplete = vacuity('topic') if closed \
        else ('required stage(s) not recorded: '
              + ', '.join(missing) if missing else None)
    out['stage.attestation_coverage'] = _verdict(
        errors if not closed else [],
        incomplete)
    # m1_comparison_evidence (verifier item 8): the
    # comparison evidence recomputed for release, the
    # same computation the comparison seal runs. The
    # check binds every open entry (era deletion
    # family 5); only a missing/closed comparison
    # stage is vacuity, never a PASS this producer
    # may emit.
    entry = entries.get('comparison')
    m1_vacuity = vacuity('comparison')
    out['stage.m1_comparison_evidence'] = _verdict(
        E._comparison_evidence_errors(
            entry, base=base,
            record_path=str(state_path), ep_num=ep_num)
        if isinstance(entry, dict) and not m1_vacuity
        else [],
        m1_vacuity)
    # x8_claim_verification (Batch C item 12): the
    # deciding claim-binding seal re-derived for
    # release, every open entry (era deletion family
    # 6); only missing/closed text_lock is vacuity.
    entry = entries.get('text_lock')
    x8_vacuity = vacuity('text_lock')
    out['stage.x8_claim_verification'] = _verdict(
        E._claim_verification_errors(
            entry, base=base,
            record_path=str(state_path),
            ep_num=ep_num)
        if isinstance(entry, dict) and not x8_vacuity
        else [],
        x8_vacuity)
    # production_line (Batch 3): the line checklist
    # re-derived for release, every stage, every open
    # entry (era deletion family 6). A missing stage is
    # INCOMPLETE, an unticked or unevidenced item FAIL.
    if closed:
        out['stage.production_line'] = _verdict(
            [], vacuity('topic'))
    else:
        line_errors = []
        for stage in E.STAGES:
            entry = entries.get(stage)
            if isinstance(entry, dict):
                line_errors.extend(
                    E._line_checklist_errors(
                        stage, entry, base=base,
                        record_path=str(state_path),
                        ep_num=ep_num, record=record))
        all_missing = [st for st in E.STAGES
                       if not isinstance(
                           entries.get(st), dict)]
        out['stage.production_line'] = _verdict(
            line_errors,
            'stage(s) not recorded: '
            + ', '.join(all_missing)
            if all_missing else None)
    # seal_trust_bindings + adjudication_release share
    # the full_render binding run; see module docstring
    # for the exact adjudication derivation.
    scene = entries.get('scene_sample')
    full = entries.get('full_render')
    trust_errors = []
    binding_errors = []
    if isinstance(scene, dict) and not vacuity(
            'scene_sample'):
        trust_errors.extend(E._d6_machine_errors(
            scene, base=base,
            narration_sha256=E._locked_narration_sha(
                record, base),
            record_path=str(state_path),
            episode=record.get('episode'),
            already_sealed=E._entry_already_sealed(
                record, 'scene_sample', scene)))
        # The registry note names D6/D15 resolution as
        # one trust complex; D15 also keeps its own
        # advisory registry id.
        trust_errors.extend(E._d15_machine_errors(
            scene, base=base,
            record_path=str(state_path)))
    if isinstance(full, dict) and not vacuity(
            'full_render'):
        trust_errors.extend(
            E._full_render_preflight_errors(
                record, full, base))
        binding_errors = E._final_gates_binding_errors(
            full, base, record_path=str(state_path),
            already_sealed=E._entry_already_sealed(
                record, 'full_render', full))
        trust_errors.extend(binding_errors)
    trust_incomplete = vacuity('scene_sample') \
        or vacuity('full_render')
    out['stage.seal_trust_bindings'] = _verdict(
        trust_errors, trust_incomplete)
    if vacuity('full_render'):
        out['stage.adjudication_release'] = (
            'INCOMPLETE', [vacuity('full_render')])
    elif not binding_errors:
        out['stage.adjudication_release'] = ('PASS', [])
    elif any(marker in e for e in binding_errors
             for marker in _ADJUDICATION_MARKERS):
        out['stage.adjudication_release'] = (
            'FAIL', [e for e in binding_errors
                     if any(m in e for m in
                            _ADJUDICATION_MARKERS)])
    else:
        out['stage.adjudication_release'] = (
            'INCOMPLETE',
            ['the final-gates binding run refused before '
             'adjudication validation, so no released '
             'outcome was judged: '
             + '; '.join(binding_errors)])
    return out, evidence_sha


def _package_verdict(package_path):
    if package_path is None \
            or not Path(package_path).is_file():
        return ('INCOMPLETE',
                ['no publication package supplied — '
                 'titles/description/tags unjudged']), None
    data = Path(package_path).read_bytes()
    try:
        Y.parse_publication_package(
            data.decode('utf-8'))
    except (Y.UploadError, UnicodeDecodeError) as exc:
        return ('FAIL', [str(exc)]), _sha256_bytes(data)
    return ('PASS', []), _sha256_bytes(data)


def _render_verdict(inputs_path):
    if inputs_path is None \
            or not Path(inputs_path).is_dir():
        return ('INCOMPLETE',
                ['no packaged render inputs supplied — '
                 'the preflight binding is unjudged']), None
    digest = _render_inputs_digest(inputs_path)
    mod = _package_render_inputs()
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc = mod.verify_inputs(str(inputs_path))
    except Exception as exc:  # malformed tree: judged, bad
        return ('FAIL',
                [f'verify_inputs crashed on the packaged '
                 f'tree: {exc!r}']), digest
    detail = buf.getvalue().strip()
    if rc == 0:
        return ('PASS', []), digest
    return ('FAIL', [detail or 'verify_inputs refused']), \
        digest


def _caption_verdict(state_path, snapshot=None,
                     captions=None, alignment=None):
    """upload.caption_binding (tier 1, 2026-12-16;
    review 13): PASS is checked caption evidence,
    never a self-declared hash. It requires the
    final_package stage sealed, its artifact inside
    the packet (episode_state._artifact_path — an
    absolute, escaping or symlinked-out name FAILs)
    hashing to the digest the sealed state record
    binds, a caption hash bound in those verified
    bytes, the caption file itself hashing to that
    bound hash, and the SRT passing validate_srt
    against the sealed narration alignment (the
    voice entry's bound artifact, chained to the
    sealed text_lock narration — the same
    _load_alignment the upload route runs, judged
    on this run's one state snapshot). No
    final_package seal / no bound hash / caption or
    alignment input not supplied reads INCOMPLETE
    (absence is never a pass); conflicting hashes,
    a digest mismatch, caption bytes that are not
    the bound bytes, and an SRT that fails
    validation FAIL. Returns ((verdict, findings),
    final_package_sha256|None,
    captions_sha256|None, alignment_sha256|None).
    The video-duration bound and insert/read-back
    refusal stay on the upload route, which holds
    the film bytes."""
    if snapshot is None:
        snapshot = _state_snapshot(state_path)
    _evidence_sha, record, load_exc = snapshot
    if load_exc is _STATE_ABSENT:
        return ('INCOMPLETE',
                ['no episode-state record supplied — '
                 'the bound caption hash cannot be '
                 'judged']), None, None, None
    state_path = Path(state_path)
    if load_exc is not None:
        return ('FAIL',
                ['episode-state record did not load: '
                 + str(load_exc)]), None, None, None
    stages = record.get('stages', {})
    entry = stages.get('final_package') \
        if isinstance(stages, dict) else None
    if not isinstance(entry, dict):
        return ('INCOMPLETE',
                ['final_package is not sealed yet — '
                 'the tier-1 caption binding is judged '
                 'on the final seal, not the pre-final '
                 'full_render record; regenerate after '
                 'the seal']), None, None, None
    rel = entry.get('artifact', '')
    digest = entry.get('sha256', '')
    if not rel:
        return ('INCOMPLETE',
                ['sealed final_package artifact or its '
                 'bound digest is missing — the caption '
                 'binding cannot be judged']), \
            None, None, None
    try:
        artifact = E._artifact_path(
            state_path.parent, rel)
    except ValueError as exc:
        return ('FAIL',
                ['sealed final_package artifact path '
                 'is not packet-relative: '
                 + str(exc)]), None, None, None
    if not artifact.is_file() \
            or not re.fullmatch(r'[0-9a-f]{64}',
                                str(digest)):
        return ('INCOMPLETE',
                ['sealed final_package artifact or its '
                 'bound digest is missing — the caption '
                 'binding cannot be judged']), \
            None, None, None
    try:
        data = artifact.read_bytes()
    except OSError as exc:
        return ('INCOMPLETE',
                ['sealed final_package artifact could '
                 'not be read: ' + str(exc)]), \
            digest, None, None
    if _sha256_bytes(data) != digest:
        return ('FAIL',
                ['final_package artifact bytes do not '
                 'hash to the digest the sealed state '
                 'record binds — the caption hash in '
                 'unverified bytes is not evidence']), \
            digest, None, None
    try:
        doc = _strict_json_loads(data.decode('utf-8'))
        bound = Y._bound_caption_sha(doc)
    except (Y.UploadError, ValueError,
            UnicodeDecodeError) as exc:
        return ('FAIL', [str(exc)]), digest, None, None
    if not bound or not re.fullmatch(r'[0-9a-f]{64}',
                                     bound):
        return ('INCOMPLETE',
                ['sealed final_package binds no caption '
                 'hash — captions presence is '
                 'unjudged']), digest, None, None
    if not captions or not alignment \
            or not Path(captions).is_file() \
            or not Path(alignment).is_file():
        return ('INCOMPLETE',
                ['caption file and sealed narration '
                 'alignment not supplied — a bound '
                 'hash alone is not checked caption '
                 'evidence; supply --captions and '
                 '--alignment']), digest, None, None
    try:
        srt_bytes = Path(captions).read_bytes()
    except OSError as exc:
        return ('INCOMPLETE',
                ['caption file could not be read: '
                 + str(exc)]), digest, None, None
    captions_sha = _sha256_bytes(srt_bytes)
    if captions_sha != bound:
        return ('FAIL',
                ['caption file bytes do not hash to '
                 'the caption hash the sealed '
                 'final_package binds — the captions '
                 'judged are not the sealed captions']), \
            digest, captions_sha, None
    try:
        narration, word_times, alignment_sha = \
            Y._load_alignment(
                alignment, state_path, record=record)
        Y._validate_srt()(
            srt_bytes, narration, [],
            word_times=word_times)
    except (Y.UploadError, ValueError) as exc:
        return ('FAIL',
                ['captions fail validation against '
                 'the sealed narration alignment: '
                 + str(exc)]), \
            digest, captions_sha, None
    return ('PASS', []), digest, captions_sha, \
        alignment_sha

def gating_verdicts(state=None, package=None,
                    render_inputs=None, episode=None,
                    captions=None, alignment=None):
    """({rid: (verdict, findings)}, evidence dict) for
    exactly the thirteen gating ids."""
    # Reviews 11-12: one state snapshot for both the
    # stage verdicts and the caption verdict, taken
    # even when the record is absent at that moment.
    snapshot = _state_snapshot(state)
    verdicts, state_sha = _state_verdicts(
        state, episode, snapshot=snapshot)
    verdicts['upload.package_metadata'], package_sha = \
        _package_verdict(package)
    verdicts['upload.caption_binding'], \
        final_package_sha, captions_sha, \
        alignment_sha = _caption_verdict(
            state, snapshot=snapshot,
            captions=captions, alignment=alignment)
    verdicts['render.preflight_binding'], render_sha = \
        _render_verdict(render_inputs)
    evidence = {'state_sha256': state_sha,
                'package_sha256': package_sha,
                'render_inputs_sha256': render_sha,
                'final_package_sha256':
                    final_package_sha,
                'captions_sha256': captions_sha,
                'alignment_sha256': alignment_sha}
    return {rid: verdicts[rid] for rid in GATING_IDS}, \
        evidence


def verdict_document(state=None, package=None,
                     render_inputs=None, binding=None,
                     captions=None, alignment=None):
    """The bound gating_verdicts document. Binding
    {episode, inputs_sha256, tool_commit} is required
    and validated; a malformed binding raises
    ValueError and no document exists."""
    if not isinstance(binding, dict):
        raise ValueError('no packet binding supplied')
    episode = binding.get('episode')
    if isinstance(episode, bool) \
            or not isinstance(episode, int) or episode <= 0:
        raise ValueError(
            f'episode {episode!r} is not a positive int')
    if not re.fullmatch(r'[0-9a-f]{64}',
                        str(binding.get('inputs_sha256',
                                        ''))):
        raise ValueError(
            'inputs_sha256 is not a SHA-256 hex digest')
    commit = binding.get('tool_commit')
    if not isinstance(commit, str) or not commit.strip():
        raise ValueError('tool_commit is missing')
    verdicts, evidence = gating_verdicts(
        state=state, package=package,
        render_inputs=render_inputs, episode=episode,
        captions=captions, alignment=alignment)
    findings, incomplete = [], []
    for rid in GATING_IDS:
        verdict, rows = verdicts[rid]
        target = findings if verdict == 'FAIL' \
            else incomplete if verdict == 'INCOMPLETE' \
            else None
        if target is not None:
            target.extend(
                {'check_id': rid,
                 'kind': 'failure' if verdict == 'FAIL'
                 else 'incomplete',
                 'text': text} for text in rows)
    return {
        'kind': 'gating_verdicts', 'schema': 2,
        'producer': 'gating_producers.py',
        'episode': episode,
        'inputs_sha256': binding['inputs_sha256'],
        'tool_commit': commit,
        'evidence': evidence,
        'verdicts': {rid: verdicts[rid][0]
                     for rid in GATING_IDS},
        'findings': findings,
        'incomplete': incomplete,
        'unmapped': [],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--state',
                    help='episode-state.json packet record')
    ap.add_argument('--package',
                    help='publication-package.md')
    ap.add_argument('--render-inputs',
                    help='packaged render inputs tree')
    ap.add_argument('--captions',
                    help='captions.srt judged against '
                         'the sealed caption hash')
    ap.add_argument('--alignment',
                    help='sealed narration alignment '
                         'artifact')
    ap.add_argument('--episode', type=int, required=True)
    ap.add_argument('--inputs-sha256', required=True)
    ap.add_argument('--tool-commit', required=True)
    ap.add_argument('--out',
                    help='write the document here instead '
                         'of stdout')
    args = ap.parse_args(argv)
    try:
        doc = verdict_document(
            state=args.state, package=args.package,
            render_inputs=args.render_inputs,
            captions=args.captions,
            alignment=args.alignment,
            binding={'episode': args.episode,
                     'inputs_sha256': args.inputs_sha256,
                     'tool_commit': args.tool_commit})
    except ValueError as exc:
        print(f'gating producers refused: {exc}',
              file=sys.stderr)
        return 2
    text = json.dumps(doc, indent=2, sort_keys=True) + '\n'
    if args.out:
        Path(args.out).write_text(text, encoding='utf-8')
    else:
        print(text, end='')
    return 0 if all(v == 'PASS'
                    for v in doc['verdicts'].values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
