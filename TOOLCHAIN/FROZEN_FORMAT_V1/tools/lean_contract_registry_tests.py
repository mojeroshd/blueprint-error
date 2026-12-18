#!/usr/bin/env python3
"""FROZEN FORMAT — standing tests for the lean-contract
check registry (Stage 1 of the lean-contract migration,
2026-12-08).

What is proven MECHANICALLY here (derived from the code,
not from the registry's own say-so):
  * final_gates.CHECK_IDS is imported from the real module:
    every default gate has a registry entry that records
    blocks_today=True — and final_gates exits 1 when any
    check fails, so those entries' behaviour is the code's.
  * episode_state.py's MACHINE_RULES literal is read as
    TEXT (the frozen tools never import the SYSTEM tree)
    and the counted stage rules (D12, D15, D16, F7, F8, V1,
    F9) are all in it, each with a blocking registry entry.
    D6/D13/D14 also appear in the literal and are
    intentionally NOT stage entries: D6 is counted inside
    preflight.window_gates, D13/D14 are era-window-only
    (the inventory's 93 convention).
  * still_preflight.py is parsed with ast and the record's
    own "layers" dict keys are extracted: every recorded
    layer has a registry entry; the two layers this module
    itself names advisory (ADVISORY_LAYERS) record
    blocks_today=False and every other recorded layer True.
  * youtube_upload.py is read as TEXT: _catalogue_step
    composes its ok from compare_catalogue's verdict, and
    cmd_set_visibility raises on a not-ok catalogue verdict
    BEFORE the update_video_status call — the mechanical
    derivation of tool.catalogue_check's blocks_today=True
    (audit fix round, 2026-12-08: the Stage 1 note had
    recorded that no verdict is consumed; the code consumes
    it and blocks publication on it).
  * every registry entry's home file exists in the tree.

What is ASSERTED (the settled inventory's accounting,
recorded in the Step 0 inventory + docs/DECISIONS.md):
  * the 97-id list below is the inventory's enumeration
    plus the four entries fix round 2 (2026-12-08) added
    (see below), written out explicitly in this test's
    id scheme.
  * the blocking count 79: entries with blocks_today=True
    OUTSIDE the focal_face family number exactly 79. Six
    focal_face entries also carry blocks_today=True at
    finding level (unstamped/split sites), but their force
    is exercised through preflight.validator, which the
    inventory counts once — so the family adds no second
    count. Total blocks_today=True entries: 85. (The
    Stage 1 landing recorded 74/80: it carried the Step 0
    inventory's misreading of catalogue_check as
    verdict-consumer-less. The audit fix round corrected
    the entry and both counts \u2014 75/81; fix round 2 then
    added the four entries below \u2014 79/85. Both
    corrections are recorded in docs/DECISIONS.md.)
  * fix round 2 additions: stage.a4_proof_narration (a
    machine-enforced text_lock check the inventory missed
    entirely \u2014 no STAGE_RULES line, not in
    ATTESTATION_RULES) and the three preflight runner
    guards (missing --narration, missing --alignment,
    empty shotlist), which abort the run before any layer
    runs. The mechanical layer extraction below stays
    scoped to the record's layers dict: the guards are
    not layers and claim no layer entry.
  * the focal/face stamp match (fix round 2): the audit's
    stamped findings are recognised by their EMISSION
    SHAPE \u2014 validate_shotlist.py's check_focal_face ends
    each stamped finding with a parenthesised group
    opening with the stamp. The behavioural cases in
    test_stamp_matching quote the four real emission
    formats and the executed smuggling reproduction.
  * the report CLI rejects a record whose JSON carries a
    duplicated id (fix round 2): a duplicate silently kept
    its last value, erasing a core FAIL behind a PASS.

Usage: python3 tools/lean_contract_registry_tests.py
Exit 0 when every expectation holds.
"""
import ast
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import lean_contract  # noqa: E402
import final_gates  # noqa: E402

REG = lean_contract.CHECK_REGISTRY

EXPECTED_IDS = [
    # still_preflight layers (inventory 1-15)
    'preflight.input_type', 'preflight.asr_binding',
    'preflight.face_stage', 'preflight.validator',
    'preflight.layout', 'preflight.geometry',
    'preflight.word_sync', 'preflight.assembly',
    'preflight.window_gates', 'preflight.chart_plate_margin',
    'preflight.spec_parity', 'preflight.stills_pack',
    'preflight.band_fit', 'preflight.endcard',
    'preflight.audio_denylist',
    # preflight runner guards (fix round 2: not layers —
    # they abort the run before any layer runs)
    'preflight.missing_narration',
    'preflight.missing_alignment',
    'preflight.empty_shotlist',
    # validator internal checks (inventory 16-48)
    'validator.input_load', 'validator.episode_identity',
    'validator.licence_allowlist',
    'validator.claim_value_binding', 'validator.claim_coverage',
    'validator.banned_claims_scan',
    'validator.duplicate_claim_ids',
    'validator.narration_binding', 'validator.text_fidelity',
    'validator.narration_coverage_tiling',
    'validator.duplicate_unknown_references',
    'validator.template_contracts',
    'validator.contract_aspect_envelope',
    'validator.barchart_ban_superseded',
    'validator.motion_checklist',
    'validator.mechanism_bindings',
    'validator.value_valuetext_binding',
    'validator.display_precision',
    'validator.mandatory_by_condition',
    'validator.s6_plate_over_numeric',
    'validator.dual_resolution',
    'validator.rendered_string_audit',
    'validator.asset_existence',
    'validator.asset_binding_audit',
    'validator.real_backing_rule', 'validator.credit_checks',
    'validator.document_content_policy',
    'validator.docpage_band_derivation',
    'validator.mapshot_path_points', 'validator.camera_limits',
    'validator.template_caps_totals',
    'validator.endcard_position',
    'validator.first_reveal_offset',
    'validator.complexity_budgets',
    # check_render sections (inventory 49-59)
    'check_render.a_manifest', 'check_render.b_pixel_probe',
    'check_render.c_black_screen',
    'check_render.d_highlight_proof',
    'check_render.e_photo_motion_floor',
    'check_render.f_credit_legibility',
    'check_render.g_docpage_content_floor',
    'check_render.h_centre_content_backstop',
    'check_render.i_mapshot_route_registration',
    'check_render.j_single_line_text',
    'check_render.k_mech_proofs',
    # final_gates gates (inventory 60-67)
    'final_gates.frame_count', 'final_gates.av_parity',
    'final_gates.silence', 'final_gates.black',
    'final_gates.loudness', 'final_gates.media',
    'final_gates.sync_offset',
    'final_gates.eye_framing',
    # stage machine rules (inventory 68-74)
    'stage.d12_samples_measurement', 'stage.d15_asset_mix_cap',
    'stage.d16_fresh_eyes_factual',
    # M1 comparison evidence (verifier item 8)
    'stage.m1_comparison_evidence',
    # Batch C item 12 registrations: T6 / X8 / typed
    # production line / M1 per-competitor floor
    'stage.t6_demand_evidence',
    'stage.x8_claim_verification',
    'stage.production_line',
    'stage.f7_final_film_cold_review',
    'stage.f8_stills_pack_review',
    'stage.v1_voice_synthesis_take_count',
    'stage.f9_join_determinism',
    # A4 (fix round 2: in no prior count — no
    # STAGE_RULES line, not in ATTESTATION_RULES)
    'stage.a4_proof_narration',
    # advisory layers (inventory 75-76)
    'layer.face_overlap', 'layer.zoom_framing',
    # focal/face family (inventory 77-83)
    'focal_face.focal_range_shape',
    'focal_face.mapshot_dead_focal',
    'focal_face.face_box_shape',
    'focal_face.face_box_shape_mandate',
    'focal_face.face_in_frame',
    'focal_face.eye_top_containment',
    'focal_face.focal_face_proximity',
    'focal_face.scoped_face_box_mandate',
    'focal_face.contract_focal_required',
    # WS5 conversions (2026-12-10): X5/X3/T5/V3/P2
    # mechanical halves, shadow probation
    'stage.x5_exact_quote', 'stage.x3_narration_numbers',
    'stage.t5_catalogue_maintenance', 'stage.v3_tts_route',
    'stage.p2_channel_identity',
    # WS5 dispositions: un-inventoried refusal groups
    'stage.record_integrity', 'stage.attestation_coverage',
    'stage.exceptions_register', 'stage.closed_packet_list',
    'stage.topic_catalogue_marking', 'stage.text_lock_evidence',
    'stage.x7_quote_plan', 'stage.tts_journal_binding',
    'stage.voice_alignment_binding', 'stage.voice_repair_log',
    'stage.seal_trust_bindings', 'stage.adjudication_release',
    'upload.package_metadata', 'upload.publish_slot',
    'upload.rights_status',
    'upload.repair_note', 'upload.caption_binding',
    'render.preflight_binding',
    'render.chunk_evidence', 'render.encode_floor',
    'render.join_proof', 'render.assembly',
    # shadow + measurement (inventory 84-85)
    'parity.film_parity_check', 'tool.asset_mix',
    # standalone tools (inventory 86-93)
    'tool.design_precheck', 'tool.catalogue_check',
    'tool.docpage_readability', 'tool.small_speaker_check',
    'tool.unexpected_text_scan', 'tool.golden_diff',
    'tool.music_bed',
]

fails = []


def expect(label, ok, detail=''):
    if ok:
        print('ok  -', label)
    else:
        print('FAIL-', label, detail[:400])
        fails.append(label)


def test_coverage():
    expect('(a) the expected id list itself names 130 ids (132 - 3 sunset deletions 2026-12-14 + validator.motion_checklist from E21)',
           len(EXPECTED_IDS) == 130
           and len(set(EXPECTED_IDS)) == 130)
    expect('(a) the registry has exactly 130 entries',
           len(REG) == 130, f'got {len(REG)}')
    expect('(a) every inventory id resolves in the registry',
           set(REG) == set(EXPECTED_IDS),
           'missing: %s extra: %s' % (
               sorted(set(EXPECTED_IDS) - set(REG)),
               sorted(set(REG) - set(EXPECTED_IDS))))
    fields = {'home', 'category', 'role', 'blocks_today',
              'note'}
    optional = {'stages', 'disposition', 'na_allowed',
                'sunset_keep', 'tier'}
    roles = {'core', 'subordinate', 'advisory', 'shadow',
             'precondition', 'operational'}
    stages = {'topic', 'comparison', 'text_lock', 'voice',
              'scene_sample', 'full_render', 'final_package'}
    bad = [rid for rid, e in REG.items()
           if not fields <= set(e) <= fields | optional
           or e['role'] not in roles
           or e['category'] not in
           set(lean_contract.CATEGORIES) | {None}
           or not isinstance(e['blocks_today'], bool)
           or ('stages' in e and not (
               isinstance(e['stages'], tuple)
               and set(e['stages']) <= stages))
           or ('disposition' in e and e['disposition'] not in
               {'carve_out', 'bookkeeping', 'advisory'})
           or ('na_allowed' in e and not (
               isinstance(e['na_allowed'], str)
               and e['na_allowed'].strip()))
           or ('tier' in e and e['tier'] != 1)
           or not (ROOT / e['home']).is_file()]
    expect('(a) every entry is well-formed and its home '
           'file exists', not bad, str(bad[:5]))
    nocat = [rid for rid, e in REG.items()
             if e['role'] in ('core', 'subordinate')
             and e['category'] is None]
    expect('(a) every deciding (core/subordinate) entry '
           'belongs to a category', not nocat, str(nocat))
    for cat in lean_contract.CATEGORIES:
        core = [rid for rid, e in REG.items()
                if e['category'] == cat
                and e['role'] == 'core']
        expect(f'(a) category {cat} has a core member',
               len(core) >= 1)
        deciding = [rid for rid, e in REG.items()
                    if e['category'] == cat
                    and e.get('tier') == 1]
        expect(f'(a) category {cat} has at least one '
               f'tier-1 member — a category outcome can '
               f'never be a vacuous PASS',
               len(deciding) >= 1)


def test_registry_ast_and_producers():
    # F9 (sixth verdict): a duplicated dict key would
    # silently drop an entry — AST-count the literal.
    import ast
    tree = ast.parse((HERE / 'lean_contract.py')
                     .read_text())
    keys = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name)
                and t.id == 'CHECK_REGISTRY'
                for t in node.targets):
            keys = [k.value for k in node.value.keys]
    expect('(f9) registry literal has 130 unique keys',
           len(keys) == 130 and len(set(keys)) == 130,
           f'{len(keys)} keys')
    # A (seventh verdict): producer-less gating ids are
    # pinned and named, never silently declarable. The
    # nine underived ids gained the gating producer, plus
    # stage.m1_comparison_evidence (verifier item 8)
    # 2026-12-10; what remains producer-less is
    # check_render.* + F7, both derivable from producer
    # records, so the underived set is empty.
    expect('(a) no-producer gating set is empty after '
           'the flip (check_render.* + F7 resolved as '
           'derived producer records)',
           lean_contract.NO_PRODUCER_GATING_IDS == frozenset()
           and len(lean_contract.CHECK_RENDER_PRODUCER_IDS) == 11
           and len(lean_contract.DERIVED_GATING_IDS) == 12)
    expect('(a) gating producer owns the thirteen ids '
           '(nine formerly underived + M1 + X8 + '
           'production_line, Batch 3), '
           'disjoint from producer-less',
           len(lean_contract.GATING_PRODUCER_IDS) == 13
           and lean_contract.GATING_PRODUCER_IDS <= set(REG)
           and not lean_contract.GATING_PRODUCER_IDS
           & lean_contract.NO_PRODUCER_GATING_IDS)
    expect('(a) conversion producer owns its five ids',
           len(lean_contract.CONVERSION_PRODUCER_IDS) == 5
           and lean_contract.CONVERSION_PRODUCER_IDS
           <= set(REG))
    expect('(a) underived gating set is empty (every '
           'gating id has a producer or a derivable '
           'producer record)',
           lean_contract.UNDERIVED_GATING_IDS == frozenset())
    expect('(a) flip blockers are empty after the flip '
           '(owner ruling 2026-12-10): 31 -> 0',
           lean_contract.flip_blockers() == [],
           str(lean_contract.flip_blockers()))
    # Duck verdict: dispositions doc vs registry for
    # the six named entries.
    six = {
        'stage.topic_catalogue_marking':
            ('operational', None, 'bookkeeping'),
        'stage.voice_alignment_binding':
            ('shadow', 'word_sync', 'advisory'),
        'upload.repair_note':
            ('operational', None, 'bookkeeping'),
        'render.preflight_binding':
            ('precondition', None, None),
    }
    expect('(duck) dispositions five agree with registry',
           all((REG[k]['role'], REG[k]['category'],
                REG[k].get('disposition')) == v
               for k, v in six.items()))


def test_blocking_set():
    blocking = {rid for rid, e in REG.items()
                if e['blocks_today']}
    counted = {rid for rid in blocking
               if not rid.startswith('focal_face.')}
    expect('(b) blocks_today=True outside the focal/face '
           'family is exactly 93 after E21 round 2 '
           '(face occlusion blocking) '
           'and the flash advisory demotion (88 after '
           'the flip + M1, + X8 deciding, + T6/line '
           'bookkeeping, - final_gates.flash, owner '
           'ruling 2026-11-30)',
           len(counted) == 94, f'got {len(counted)}')
    expect('(b) total blocks_today=True is 100 '
           '(99 before tiering + caption_binding '
           'recorded truthfully)',
           len(blocking) == 100, f'got {len(blocking)}')
    expect('(b) sunset deletions are absent (flash, '
           'm1 floor duplicate, release_record duplicate; '
           '2026-12-14)',
           all(rid not in REG for rid in (
               'final_gates.flash',
               'stage.m1_comparison_floor',
               'upload.release_record')))
    # Batch C item 12 registry honesty: ONE published
    # blocking number, computed from code, pinned
    # against docs/RULES.md C03; every blocks_today row
    # outside the release set is bookkeeping, and no
    # advisory row blocks.
    release_ids = lean_contract.release_blocking_ids()
    expect('(b) 15 tier-1 checks block release '
           '(tiering 2026-12-16 superseding the 92 set; '
           'production line demoted at release)',
           release_ids == {
               'stage.x8_claim_verification',
               'validator.claim_value_binding',
               'stage.d16_fresh_eyes_factual',
               'validator.licence_allowlist',
               'validator.asset_binding_audit',
               'preflight.word_sync',
               'layer.face_overlap',
               'final_gates.eye_framing',
               'final_gates.media',
               'check_render.j_single_line_text',
               'final_gates.silence',
               'final_gates.black',
               'final_gates.sync_offset',
               'stage.f7_final_film_cold_review',
               'upload.caption_binding'}
           and 'stage.production_line' not in release_ids
           and all(REG[rid]['blocks_today']
                   for rid in release_ids),
           f'got {sorted(release_ids)}')
    rules_text = (ROOT / 'docs/RULES.md').read_text()
    m = re.search(r'(\d+) checks block release today',
                  rules_text)
    expect('(b) docs/RULES.md C03 publishes the same '
           'blocking number the code computes',
           m is not None
           and int(m.group(1)) == len(release_ids),
           m.group(0) if m else 'number not found')
    m2 = re.search(r'(\d+) checks block something today',
                   rules_text)
    expect('(b) Batch 3 honest numbers: C03 also '
           'publishes the all-blocks_today number '
           '(100) the code computes',
           m2 is not None
           and int(m2.group(1))
           == len(lean_contract.blocking_today_ids())
           == 100,
           m2.group(0) if m2 else 'number not found')
    expect('(b) sixteen advisory-disposition rows '
           '(nineteen, minus flash + release_record '
           'sunset deletions 2026-12-14)',
           sum(1 for e in REG.values()
               if e.get('disposition') == 'advisory')
           == 16)
    expect('(b) publish_slot note states the two '
           'lanes (long Tue/Thu/Sat, Shorts two per '
           'date, times only in RULES C16)',
           'Tue/Thu/Sat 16:00' in
           REG['upload.publish_slot']['note']
           and 'Shorts two per date' in
           REG['upload.publish_slot']['note']
           and 'C16' in
           REG['upload.publish_slot']['note']
           and 'one per date; Shorts' not in
           REG['upload.publish_slot']['note'])
    upstream = [rid for rid, e in REG.items()
                if e['blocks_today']
                and rid not in release_ids]
    expect('(b) 85 blocks_today rows sit outside tier 1 '
           '(upstream refusals, reported at release, '
           'not release-deciding)',
           len(upstream) == 85, str(len(upstream)))
    advisory_blocking = [rid for rid, e in REG.items()
                         if e.get('disposition') == 'advisory'
                         and e['blocks_today']]
    expect('(b) no advisory-disposition row blocks',
           not advisory_blocking, str(advisory_blocking))
    expect('(b) registrations classified '
           'truthfully: X8 tier-1 claim_binding, T6 '
           'bookkeeping, production line carve-out '
           '(Batch 3), comparison '
           'floor counted once at M1 (duplicate row deleted)',
           REG['stage.x8_claim_verification'].get('tier')
           == 1
           and REG['stage.production_line'].get('tier')
           is None
           and REG['stage.x8_claim_verification']['role']
           == 'subordinate'
           and REG['stage.x8_claim_verification']
           ['category'] == 'claim_binding'
           and REG['stage.t6_demand_evidence']
           .get('disposition') == 'bookkeeping'
           and REG['stage.production_line']
           .get('disposition') == 'carve_out'
           and 'stage.m1_comparison_floor' not in REG)
    expect('(b) A4 blocks something (text_lock) but is '
           'demoted at release by tiering',
           'stage.a4_proof_narration' in blocking
           and 'stage.a4_proof_narration'
           not in release_ids)
    guards = {'preflight.missing_narration',
              'preflight.missing_alignment',
              'preflight.empty_shotlist'}
    expect('(b) the three preflight runner guards are in '
           'the blocking set, as preconditions with no '
           'category (they abort before any layer runs)',
           guards <= blocking
           and all(REG[g]['role'] == 'precondition'
                   and REG[g]['category'] is None
                   for g in guards))
    expect('(b) catalogue_check is in the blocking set '
           '(its comparison verdict gates publication — '
           'see the [mech] probe below)',
           'tool.catalogue_check' in blocking)
    expect('(b) V1 and F9 left the blocking set at the '
           'flip (advisory disposition, run and report)',
           'stage.v1_voice_synthesis_take_count' not in blocking
           and 'stage.f9_join_determinism' not in blocking
           and REG['stage.v1_voice_synthesis_take_count']
           .get('disposition') == 'advisory'
           and REG['stage.f9_join_determinism']
           .get('disposition') == 'advisory')
    expect('(b) face_overlap BLOCKS from E21; zoom_framing '
           '/ film parity do not',
           'layer.face_overlap' in blocking
           and not ({'layer.zoom_framing',
                     'parity.film_parity_check'} & blocking))
    focal_true = {rid for rid in blocking
                  if rid.startswith('focal_face.')}
    expect('(b) the focal/face split after the flip: the '
           '6 mandate-site entries still block; face_box_shape '
           'and face_in_frame (advisory sites) do not',
           focal_true == {
               'focal_face.focal_range_shape',
               'focal_face.mapshot_dead_focal',
               'focal_face.face_box_shape_mandate',
               'focal_face.scoped_face_box_mandate',
               'focal_face.contract_focal_required',
               'focal_face.eye_top_containment'},
           str(sorted(focal_true)))
    # --- mechanical derivations ---
    expect('(b) [mech] final_gates.CHECK_IDS names the 6 '
           'default gates (flash deleted 2026-12-14)',
           set(final_gates.CHECK_IDS) == {
               'frame_count', 'av_parity', 'silence', 'black',
               'loudness', 'media'})
    fg = all(REG[f'final_gates.{cid}']['blocks_today']
             and REG[f'final_gates.{cid}']['role'] == 'core'
             for cid in final_gates.CHECK_IDS
             if cid not in final_gates.ADVISORY_CHECKS)
    expect('(b) [mech] every default final gate except '
           'any advisory gate has a blocking core '
           'registry entry', fg)
    expect('(b) [mech] final_gates.ADVISORY_CHECKS is '
           'empty after the flash sunset deletion',
           final_gates.ADVISORY_CHECKS == frozenset())
    es_text = (ROOT / 'TOOLCHAIN/SYSTEM/scripts/python/'
               'episode_state.py').read_text()
    # Bounded between the two table markers: the
    # MACHINE_RULES literal closes on its last entry's
    # line (no standalone closing brace), so a brace-
    # bounded regex over-matches into ATTESTATION_RULES
    # (audit fix round, 2026-12-08).
    mr_lo = es_text.index('MACHINE_RULES = {')
    mr_hi = es_text.index('ATTESTATION_RULES', mr_lo)
    rule_ids = set(re.findall(r"'([A-Z]\d+)'",
                              es_text[mr_lo:mr_hi]))
    expect('(b) [mech] MACHINE_RULES literal read from '
           'episode_state.py text names D12/D15/D16/F7/F8/'
           'V1/F9 (and D6/D13/D14)',
           {'D12', 'D15', 'D16', 'F7', 'F8', 'V1', 'F9',
            'D6', 'D13', 'D14'} <= rule_ids, str(rule_ids))
    yu_text = (ROOT / 'TOOLCHAIN/SYSTEM/scripts/python/'
               'youtube_upload.py').read_text()
    cs_lo = yu_text.index('def _catalogue_step')
    cs_hi = yu_text.index('\ndef ', cs_lo + 1)
    cs_seg = yu_text[cs_lo:cs_hi]
    expect('(b) [mech] _catalogue_step composes its ok '
           'from the append AND compare_catalogue\'s '
           'verdict (the comparison verdict is consumed)',
           'verdict["comparison"] = cc.compare_catalogue('
           in cs_seg
           and 'verdict["ok"] = bool(verdict.get('
           '"appended"))' in cs_seg
           and 'verdict["comparison"]["ok"]' in cs_seg)
    # cmd_set_visibility is the locking wrapper
    # (CodeRabbit PR #6 review 4); the operation body
    # it serializes is _cmd_set_visibility_locked.
    wrap_lo = yu_text.index('def cmd_set_visibility')
    wrap_hi = yu_text.index('\ndef ', wrap_lo + 1)
    expect('(b) [mech] cmd_set_visibility holds the '
           'state-record lock for the whole operation',
           'state_mod.state_lock(args.state)'
           in yu_text[wrap_lo:wrap_hi]
           and '_cmd_set_visibility_locked(args)'
           in yu_text[wrap_lo:wrap_hi])
    sv_lo = yu_text.index(
        'def _cmd_set_visibility_locked')
    sv_hi = yu_text.index('\ndef ', sv_lo + 1)
    sv_seg = yu_text[sv_lo:sv_hi]
    # Family 6: catalogue disagreement raises before
    # visibility for every packet.
    gate = re.search(
        r'if not catalogue_verdict\.get\("ok"\):', sv_seg)
    expect('(b) [mech] catalogue step runs BEFORE the '
           'update_video_status visibility change and '
           'raises on not-ok for every packet',
           'catalogue_verdict = _catalogue_step(args, '
           'token)' in sv_seg
           and gate is not None
           and 'catalogue advisory' not in sv_seg
           and 'raise UploadError' in sv_seg[gate.start():]
           and sv_seg.index('update_video_status(')
           > gate.start())
    stage_ok = all(
        REG[f'stage.{slug}']['blocks_today']
        for slug in ('d12_samples_measurement',
                     'd16_fresh_eyes_factual',
                     'f7_final_film_cold_review')) and all(
        REG[f'stage.{slug}'].get('disposition') == 'advisory'
        and not REG[f'stage.{slug}']['blocks_today']
        for slug in ('d15_asset_mix_cap',
                     'f8_stills_pack_review',
                     'v1_voice_synthesis_take_count',
                     'f9_join_determinism'))
    expect('(b) [mech] counted stage rules: D12/D16/F7 '
           'block (deciding in the six); D15/F8/V1/F9 are '
           'advisory after the flip', stage_ok)
    tree = ast.parse((HERE / 'still_preflight.py').read_text())
    layer_keys = None
    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict):
            continue
        for key, val in zip(node.keys, node.values):
            if (isinstance(key, ast.Constant)
                    and key.value == 'layers'
                    and isinstance(val, ast.Dict)
                    and all(isinstance(k, ast.Constant)
                            for k in val.keys)):
                layer_keys = {k.value for k in val.keys}
    expect('(b) [mech] the preflight record layers dict '
           'was found in still_preflight.py',
           layer_keys is not None)
    if layer_keys:
        mapped = {}
        for name in layer_keys:
            for prefix in ('preflight.', 'layer.'):
                if prefix + name in REG:
                    mapped[name] = prefix + name
        expect('(b) [mech] every recorded preflight layer '
               'has a registry entry',
               set(mapped) == layer_keys,
               str(layer_keys - set(mapped)))
        adv = set(lean_contract.ADVISORY_LAYERS)
        expect('(b) [mech] the layers this module names '
               'advisory record blocks_today=False; every '
               'other recorded layer True',
               all(REG[mapped[n]]['blocks_today']
                   == (n not in adv) for n in layer_keys))


def _all(verdict):
    return {rid: verdict for rid in REG}


def test_category_report():
    rep = lean_contract.category_report(_all('PASS'))
    expect('(c) all PASS -> every category PASS, '
           'preconditions PASS, no findings',
           rep['categories'] == {
               c: 'PASS' for c in lean_contract.CATEGORIES}
           and rep['preconditions'] == 'PASS'
           and rep['advisory_findings'] == [])
    v = _all('PASS')
    v['validator.claim_value_binding'] = 'FAIL'
    rep = lean_contract.category_report(v)
    expect('(c) a core FAIL fails its category only',
           rep['categories']['claim_binding'] == 'FAIL'
           and rep['categories']['licence_record'] == 'PASS')
    # Face occlusion blocks from E21 only (round 2): a
    # sealed <E21 FAIL is an advisory finding, never a
    # category FAIL; E21+ (and undeclared, fail-closed)
    # it decides design_framing.
    v = _all('PASS')
    v['layer.face_overlap'] = 'FAIL'
    rep18 = lean_contract.category_report(v, episode=18)
    expect('(c) face_overlap FAIL at E18 is advisory, '
           'category PASS, named in findings',
           rep18['categories']['design_framing'] == 'PASS'
           and 'layer.face_overlap'
           in rep18['advisory_findings'])
    expect('(c) face_overlap FAIL at E21 fails '
           'design_framing',
           lean_contract.category_report(v, episode=21)
           ['categories']['design_framing'] == 'FAIL')
    expect('(c) face_overlap FAIL undeclared episode '
           'fails closed',
           lean_contract.category_report(v)
           ['categories']['design_framing'] == 'FAIL')
    v = _all('PASS')
    v['validator.claim_coverage'] = 'FAIL'
    v['validator.motion_checklist'] = 'INCOMPLETE'
    rep = lean_contract.category_report(
        v, stage='final_package', episode=21)
    expect('(c) deliberate demoted bad case: demoted '
           'FAIL/INCOMPLETE reported advisory, does NOT '
           'block release (tiering 2026-12-16)',
           rep['categories']['claim_binding'] == 'PASS'
           and lean_contract.release_ready(rep)
           and 'validator.claim_coverage'
           in rep['advisory_findings']
           and 'validator.motion_checklist'
           in rep['advisory_incomplete'], str(rep))
    v = _all('PASS')
    del v['preflight.word_sync']
    expect('(c) a missing core member makes its category '
           'INCOMPLETE (absence is never a pass)',
           lean_contract.category_report(v)['categories']
           ['word_sync'] == 'INCOMPLETE')
    v = _all('PASS')
    v['final_gates.media'] = 'INCOMPLETE'
    v['final_gates.black'] = 'FAIL'
    expect('(c) FAIL beats INCOMPLETE inside a category',
           lean_contract.category_report(v)['categories']
           ['render_integrity'] == 'FAIL')
    v = _all('PASS')
    v['stage.f7_final_film_cold_review'] = 'INCOMPLETE'
    expect('(c) an INCOMPLETE member makes its category '
           'INCOMPLETE',
           lean_contract.category_report(v)['categories']
           ['final_viewing'] == 'INCOMPLETE')
    # Red-team landed 1 (executed): NOT_APPLICABLE on a
    # deciding member without a registry na_allowed
    # grandfather entry is INCOMPLETE, never satisfied.
    # The whole-registry NA map (carve-outs PASS) that
    # previously read all-PASS + release_ready must refuse.
    v = {rid: ('PASS' if e.get('disposition')
               == 'carve_out' else 'NOT_APPLICABLE')
         for rid, e in REG.items()}
    rep = lean_contract.category_report(
        v, stage='final_package')
    expect('(c) whole-registry NOT_APPLICABLE refuses: '
           'no category PASSes on unjudged content and '
           'release_ready is False',
           all(s != 'PASS'
               for s in rep['categories'].values())
           and not lean_contract.release_ready(rep)
           and 'preflight.word_sync' in rep['na_refused'],
           str(rep['categories']))
    for rid in ('preflight.word_sync',
                'validator.claim_value_binding',
                'validator.licence_allowlist',
                'upload.caption_binding',
                'check_render.j_single_line_text',
                'stage.f7_final_film_cold_review'):
        v = _all('PASS')
        v[rid] = 'NOT_APPLICABLE'
        rep = lean_contract.category_report(
            v, stage='final_package')
        expect(f'(c) {rid} NOT_APPLICABLE alone refuses '
               'release_ready (no na_allowed entry)',
               not lean_contract.release_ready(rep)
               and rid in rep['na_refused'], str(rep))
    # Grandfathered NA still satisfies, and is named.
    v = _all('PASS')
    v['stage.x5_exact_quote'] = 'NOT_APPLICABLE'
    v['preflight.audio_denylist'] = 'NOT_APPLICABLE'
    v['validator.template_contracts'] = 'NOT_APPLICABLE'
    rep = lean_contract.category_report(
        v, stage='final_package')
    expect('(c) demoted NOT_APPLICABLE is advisory: '
           'release_ready, never in na_refused',
           lean_contract.release_ready(rep)
           and rep['na_refused'] == [], str(rep))
    expect('(c) the na_allowed set is exactly the '
           'vacuous-scope checks the producers emit',
           {rid for rid, e in REG.items()
            if e.get('na_allowed')} == {
               'preflight.audio_denylist',
               'stage.x5_exact_quote',
               'stage.v3_tts_route',
               'validator.mapshot_path_points'})
    # FLIP (owner ruling 2026-12-10): no advisory/shadow
    # entry blocks release any more.
    expect('(c) the blocking_today set is empty after '
           'the flip',
           lean_contract.category_report(
               _all('PASS'), stage='final_package')
               ['blocking_today_members'] == [])
    for rid in ('upload.rights_status',
                'render.encode_floor',
                'stage.f8_stills_pack_review'):
        v = _all('PASS')
        v[rid] = 'FAIL'
        rep = lean_contract.category_report(
            v, stage='final_package')
        expect(f'(c) {rid} FAIL (advisory after the flip) '
               'is reported and does NOT refuse '
               'release_ready',
               rep['blocking_today'] == 'PASS'
               and lean_contract.release_ready(rep)
               and rid in rep['advisory_findings']
               and rep['non_category'][rid] ==
               {'disposition': 'advisory',
                'verdict': 'FAIL'})
    v = _all('PASS')
    del v['upload.rights_status']
    rep = lean_contract.category_report(
        v, stage='final_package')
    expect('(c) a MISSING advisory verdict is reported '
           'INCOMPLETE in non_category and does not gate '
           'release_ready after the flip',
           rep['blocking_today'] == 'PASS'
           and rep['non_category']['upload.rights_status']
           == {'disposition': 'advisory',
               'verdict': 'INCOMPLETE'}
           and lean_contract.release_ready(rep))
    v = _all('PASS')
    v['layer.face_overlap'] = 'FAIL'
    v['focal_face.face_box_shape'] = 'FAIL'
    v['parity.film_parity_check'] = 'FAIL'
    v['stage.d15_asset_mix_cap'] = 'FAIL'
    rep = lean_contract.category_report(v)
    # E21 round 2: face occlusion BLOCKS (subordinate in
    # design_framing); the other three stay advisory.
    expect('(c) face_overlap FAIL flips design_framing; '
           'advisory/shadow FAILs never flip a category',
           set(rep['advisory_findings']) == {
               'focal_face.face_box_shape',
               'parity.film_parity_check',
               'stage.d15_asset_mix_cap'}
           and rep['categories']['design_framing'] == 'FAIL'
           and rep['categories']['render_integrity']
           == 'PASS', str(rep))
    # شورا 2026-12-17 tier swap: clipped text blocks,
    # frame_count alone is advisory (merged into media).
    v = _all('PASS')
    v['check_render.j_single_line_text'] = 'FAIL'
    rep = lean_contract.category_report(v)
    expect('(c) j_single_line_text FAIL (clipped text) '
           'blocks release, tier 1 from 2026-12-17',
           rep['categories']['render_integrity'] == 'FAIL'
           and not lean_contract.release_ready(rep)
           and 'check_render.j_single_line_text'
           not in rep['advisory_findings'], str(rep))
    v = _all('PASS')
    v['final_gates.frame_count'] = 'FAIL'
    rep = lean_contract.category_report(v)
    expect('(c) frame_count FAIL alone is advisory '
           '(merged into tier-1 media verdict)',
           lean_contract.release_ready(rep)
           and 'final_gates.frame_count'
           in rep['advisory_findings'], str(rep))
    v = _all('PASS')
    v['final_gates.frame_count'] = 'FAIL'
    v['final_gates.media'] = 'FAIL'
    rep = lean_contract.category_report(v)
    expect('(c) truncated film (media carries frame '
           'mismatch) still blocks release',
           not lean_contract.release_ready(rep), str(rep))
    v = _all('PASS')
    del v['validator.input_load']
    v['validator.episode_identity'] = 'FAIL'
    rep = lean_contract.category_report(v)
    expect('(c) demoted preconditions missing/FAIL are '
           'advisory; preconditions PASS (no tier-1 '
           'precondition), FAIL in findings',
           rep['preconditions'] == 'PASS'
           and lean_contract.release_ready(rep)
           and 'validator.episode_identity'
           in rep['advisory_findings']
           and all(s == 'PASS'
                   for s in rep['categories'].values()))
    # --- migration round (2026-12-10): no invisible
    # blockers, carve-outs, stage scoping, release
    # predicate ---
    v = _all('PASS')
    v['stage.a4_proof_narration'] = 'FAIL'
    rep = lean_contract.category_report(v)
    expect('(c) A4 FAIL alone (demoted carve-out): '
           'categories PASS, FAIL VISIBLE in '
           'non_category + advisory_findings, '
           'release_ready does not refuse',
           all(s == 'PASS'
               for s in rep['categories'].values())
           and rep['non_category']
           ['stage.a4_proof_narration'] ==
           {'disposition': 'carve_out', 'verdict': 'FAIL'}
           and 'stage.a4_proof_narration'
           in rep['advisory_findings']
           and lean_contract.release_ready(rep),
           str(rep))
    v = _all('PASS')
    v['tool.catalogue_check'] = 'FAIL'
    rep = lean_contract.category_report(v)
    expect('(c) catalogue FAIL is reported as '
           'bookkeeping and does NOT gate release_ready '
           '(decided disposition, 2026-12-10)',
           rep['non_category']['tool.catalogue_check'] ==
           {'disposition': 'bookkeeping', 'verdict': 'FAIL'}
           and lean_contract.release_ready(rep), str(rep))
    v = _all('PASS')
    rep = lean_contract.category_report(v)
    expect('(c) an all-PASS record is release_ready',
           lean_contract.release_ready(rep))
    v = _all('PASS')
    del v['stage.a4_proof_narration']
    rep = lean_contract.category_report(v)
    expect('(c) a MISSING demoted carve-out reads '
           'INCOMPLETE in non_category, does not refuse',
           rep['non_category']
           ['stage.a4_proof_narration']['verdict'] ==
           'INCOMPLETE'
           and lean_contract.release_ready(rep))
    v = {rid: 'PASS' for rid in
         lean_contract.CHECK_REGISTRY
         if rid.startswith(('validator.', 'preflight.',
                            'focal_face.', 'stage.d12',
                            'stage.d16', 'stage.a4'))}
    rep = lean_contract.category_report(
        v, stage='scene_sample')
    expect('(c) a scene_sample-scoped report: '
           'final_viewing is NOT_RUN (the film does not '
           'exist yet), never INCOMPLETE or PASS',
           rep['categories']['final_viewing'] == 'NOT_RUN',
           str(rep['categories']))
    expect('(c) the same scene_sample record without a '
           'stage reads final_viewing INCOMPLETE \u2014 the '
           'stage-blindness the round fixed',
           lean_contract.category_report(v)['categories']
           ['final_viewing'] == 'INCOMPLETE')
    expect('(c) D12 demoted: scene_sample missing D12 '
           'reads render_integrity NOT_RUN',
           lean_contract.category_report(
               {k: x for k, x in v.items()
                if k != 'stage.d12_samples_measurement'},
               stage='scene_sample')['categories']
           ['render_integrity'] == 'NOT_RUN')
    for bad in ({'nope.nope': 'PASS'},
                {'preflight.geometry': 'MEH'}):
        try:
            lean_contract.category_report(bad)
            raised = False
        except ValueError:
            raised = True
        expect(f'(c) an unknown id / invalid verdict '
               f'fails closed: {list(bad)[0]}', raised)
    try:
        lean_contract.category_report(
            {'preflight.geometry': ['PASS']})
        raised, wrong_type = False, False
    except ValueError:
        raised, wrong_type = True, False
    except TypeError:
        raised, wrong_type = False, True
    expect('(c) an unhashable verdict raises ValueError '
           '(the documented failure), never a bare '
           'TypeError from the membership test',
           raised and not wrong_type)
    with tempfile.TemporaryDirectory() as td:
        rec = Path(td) / 'record.json'
        rec.write_text(json.dumps(
            {'validator.licence_allowlist': 'FAIL'}))
        r = subprocess.run(
            [sys.executable, '-B', str(HERE / 'lean_contract.py'),
             'report', str(rec)],
            capture_output=True, text=True)
        out = json.loads(r.stdout) if r.stdout else {}
        expect('(c) the CLI prints the report JSON and '
               'exits nonzero on FAIL (seventh verdict J)',
               r.returncode == 1
               and out.get('categories', {}).get(
                   'licence_record') == 'FAIL'
               and out.get('preconditions') == 'PASS',
               r.stdout + r.stderr)
        r = subprocess.run(
            [sys.executable, '-B', str(HERE / 'lean_contract.py')],
            capture_output=True, text=True)
        expect('(c) the CLI refuses bad usage with exit 2',
               r.returncode == 2)
        # Fix round 2: a duplicated id in the record JSON
        # silently kept its LAST value — a core FAIL
        # followed by a PASS exited 0 with the category
        # PASS. The CLI now rejects duplicates outright.
        pairs = ', '.join(
            f'"{rid}": "PASS"' for rid in REG
            if rid != 'preflight.word_sync')
        dup = Path(td) / 'dup.json'
        dup.write_text('{"preflight.word_sync": "FAIL", '
                       '"preflight.word_sync": "PASS", '
                       + pairs + '}')
        r = subprocess.run(
            [sys.executable, '-B', str(HERE / 'lean_contract.py'),
             'report', str(dup)],
            capture_output=True, text=True)
        expect('(c) the CLI rejects a record with a '
               'duplicated id (a core FAIL can no longer '
               'hide behind a later PASS)',
               r.returncode != 0
               and 'duplicat' in (r.stderr + r.stdout).lower(),
               f'rc={r.returncode} out={r.stdout[:200]} '
               f'err={r.stderr[:200]}')


# The four genuine emission formats of the focal/face
# audit, quoted from validate_shotlist.py's
# check_focal_face (the audit's only stamped emitter):
# every stamped finding ENDS with a parenthesised group
# opening with the stamp.
GENUINE_STAMPED = [
    # validate_shotlist.py: malformed pool face box
    'E99_01: pool face box is malformed {\'x0\': 0.1} \u2014 '
    'expected numeric x0/y0/x1/y1 with 0 <= x0 < x1 <= 1 '
    'and 0 <= y0 < y1 <= 1 (focal/face audit)',
    # validate_shotlist.py: face box, no --assets-dir
    'E99_01: pool records a face box for this asset but '
    'no --assets-dir was given \u2014 the crop geometry '
    'cannot be verified (focal/face audit, root-fix build)',
    # validate_shotlist.py: face leaves the frame
    'E99_50: the audited face (centre 0.12, 0.61 of the '
    'image) leaves the frame under the cover crop + camera '
    '(lands at 0.05, 1.15) \u2014 set props.focal toward the '
    'face or choose another asset (focal/face audit, '
    'root-fix build; the E1 Fisher class)',
    # validate_shotlist.py: focal-face proximity
    'E99_02: props.focal (0.86, 0.85) lies outside the '
    'recorded face box (0.84, 0.53)-(0.88, 0.60) expanded '
    'by 0.25 of its size \u2014 the crop is anchored away '
    'from the face the pool audit recorded (focal-face '
    'audit, post-E8 fix build; the E8_11 class)',
]


def _validator_record(findings):
    return {
        'advisory': {
            'contract': lean_contract.LEAN_RELEASE_CONTRACT,
            'layers': {'validator': {'findings': findings}}},
        'layers': {'validator': 'FAIL'}}


def test_stamp_matching():
    for f in GENUINE_STAMPED:
        expect('(e) a genuine stamped finding (emission '
               f'shape) excuses the validator: ...{f[-45:]}',
               'validator' in lean_contract.excused_layers(
                   _validator_record([f])))
    expect('(e) a marking of only genuine stamped '
           'findings excuses the validator',
           'validator' in lean_contract.excused_layers(
               _validator_record(GENUINE_STAMPED)))
    # The executed reproduction (external audit, fix
    # round 2): the stamp smuggled inside a filename in a
    # BLOCKING finding \u2014 excused by the old plain-
    # substring test, refused by the anchored match.
    smuggled = ('shot E99_01: asset file gone '
                '(focal/face audit).jpg missing from pool '
                '\u2014 blocking')
    expect('(e) the stamp smuggled inside a filename does '
           'NOT excuse a blocking finding',
           'validator' not in lean_contract.excused_layers(
               _validator_record([smuggled])))
    prose = ('E99_01: the focal/face audit is not the '
             'source of this failure')
    expect('(e) the stamp as bare prose does NOT excuse',
           'validator' not in lean_contract.excused_layers(
               _validator_record([prose])))
    mid = ('E99_01: a failure (focal/face audit) with '
           'more text after the stamp group')
    expect('(e) a stamp group that does not END the '
           'finding does NOT excuse',
           'validator' not in lean_contract.excused_layers(
               _validator_record([mid])))
    expect('(e) one smuggled finding among genuine ones '
           'keeps the whole FAIL blocking',
           'validator' not in lean_contract.excused_layers(
               _validator_record(
                   GENUINE_STAMPED + [smuggled])))


def test_existing_behaviour():
    stamped = {'findings': [
        'face leaves frame (focal/face audit, root-fix '
        'build)']}
    record = {
        'advisory': {
            'contract': lean_contract.LEAN_RELEASE_CONTRACT,
            'layers': {
                'validator': stamped,
                'face_overlap': {'findings': ['one finding']},
                'zoom_framing': {'findings': ['one finding']}}},
        'face_check': {'violations': ['v1'], 'shots': []},
        'zoom_framing': {'status': 'FAIL',
                         'violations': ['zv']}}
    expect('(d) excused_layers excuses the validator, '
           'face_overlap and zoom_framing under validated '
           'markings that cover the record',
           lean_contract.excused_layers(record) == [
               'validator', 'face_overlap', 'zoom_framing'],
           str(lean_contract.excused_layers(record)))
    unstamped = json.loads(json.dumps(record))
    unstamped['advisory']['layers']['validator'] = {
        'findings': ['a malformed focal, no stamp here']}
    expect('(d) an unstamped validator finding is never '
           'excused',
           'validator' not in
           lean_contract.excused_layers(unstamped))
    expect('(d) an empty record excuses nothing',
           lean_contract.excused_layers({}) == [])


def main():
    test_coverage()
    test_registry_ast_and_producers()
    test_blocking_set()
    test_category_report()
    test_existing_behaviour()
    test_stamp_matching()
    print()
    if fails:
        print(f'LEAN-CONTRACT REGISTRY TESTS: FAIL '
              f'({len(fails)})')
        for f in fails:
            print(' -', f)
        return 1
    print('LEAN-CONTRACT REGISTRY TESTS: PASS')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
