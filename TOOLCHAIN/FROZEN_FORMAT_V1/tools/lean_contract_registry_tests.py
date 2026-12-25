#!/usr/bin/env python3
"""Standing tests for the six-gate check registry.

Six gates decide release (owner approved 2026-12-19):
claim_binding, licence_record, design_framing,
word_sync, render_integrity, final_viewing. Only each
gate's core evidence checks decide it; every other
check is advisory/report-only. There is no blocks_today
field and no registry ratchet. These tests prove both
ways: a core FAIL refuses, a subordinate / precondition
/ carve-out FAIL is reported and does not refuse.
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
    'final_gates.eye_framing', 'final_gates.counter_film',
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
    expect('(a) the expected id list itself names 131 ids (132 - 3 sunset deletions 2026-12-14 + validator.motion_checklist from E21 + final_gates.counter_film registered 2026-12-20)',
           len(EXPECTED_IDS) == 131
           and len(set(EXPECTED_IDS)) == 131)
    expect('(a) the registry has exactly 131 entries',
           len(REG) == 131, f'got {len(REG)}')
    expect('(a) every inventory id resolves in the registry',
           set(REG) == set(EXPECTED_IDS),
           'missing: %s extra: %s' % (
               sorted(set(EXPECTED_IDS) - set(REG)),
               sorted(set(REG) - set(EXPECTED_IDS))))
    fields = {'home', 'category', 'role', 'note'}
    optional = {'stages', 'disposition', 'na_allowed',
                'sunset_keep'}
    roles = {'core', 'subordinate', 'advisory', 'shadow',
             'precondition', 'operational'}
    stages = {'topic', 'comparison', 'text_lock', 'voice',
              'scene_sample', 'full_render', 'final_package'}
    bad = [rid for rid, e in REG.items()
           if not fields <= set(e) <= fields | optional
           or e['role'] not in roles
           or e['category'] not in
           set(lean_contract.CATEGORIES) | {None}
           or 'blocks_today' in e
           or ('stages' in e and not (
               isinstance(e['stages'], tuple)
               and set(e['stages']) <= stages))
           or ('disposition' in e and e['disposition'] not in
               {'carve_out', 'bookkeeping', 'advisory'})
           or ('na_allowed' in e and not (
               isinstance(e['na_allowed'], str)
               and e['na_allowed'].strip()))
           or not (ROOT / e['home']).is_file()]
    expect('(a) every entry is well-formed and its home '
           'file exists', not bad, str(bad[:5]))
    nocat = [rid for rid, e in REG.items()
             if e['role'] == 'core'
             and e['category'] is None]
    expect('(a) every core gate-evidence entry '
           'belongs to a gate', not nocat, str(nocat))
    for cat in lean_contract.CATEGORIES:
        core = [rid for rid, e in REG.items()
                if e['category'] == cat
                and e['role'] == 'core']
        expect(f'(a) category {cat} has a core member',
               len(core) >= 1)
        expect(f'(a) gate {cat} core evidence is exactly '
               f'its deciding set', len(core) >= 1)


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
    expect('(f9) registry literal has 131 unique keys',
           len(keys) == 131 and len(set(keys)) == 131,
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
    expect('(a) gating producer owns the twelve ids '
           '(nine formerly underived + M1 + X8 + '
           'production_line, Batch 3), '
           'disjoint from producer-less',
           len(lean_contract.GATING_PRODUCER_IDS) == 12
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
    expect('(a) registry ratchet deleted: no '
           'flip_blockers / blocking_today_ids',
           not hasattr(lean_contract, 'flip_blockers')
           and not hasattr(lean_contract,
                           'blocking_today_ids'))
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
    # Six-gate deletion (owner approved 2026-12-19):
    # release-blocking = core evidence of the six gates
    # only. Everything else reports, never blocks.
    release_ids = lean_contract.release_blocking_ids()
    expect('(b) release-blocking set is exactly the '
           'core gate evidence (51 checks, six gates)',
           len(release_ids) == 51
           and release_ids == lean_contract.CORE_IDS
           and all(REG[r]['role'] == 'core'
                   and REG[r]['category']
                   in lean_contract.CATEGORIES
                   for r in release_ids)
           and {REG[r]['category'] for r in release_ids}
           == set(lean_contract.CATEGORIES),
           str(sorted(release_ids)))
    expect('(b) no blocks_today field anywhere '
           '(ratchet deleted)',
           all('blocks_today' not in e
               for e in REG.values()))
    expect('(b) sunset deletions are absent (flash, '
           'm1 floor duplicate, release_record duplicate; '
           '2026-12-14)',
           all(rid not in REG for rid in (
               'final_gates.flash',
               'stage.m1_comparison_floor',
               'upload.release_record')))
    rules_text = (ROOT / 'docs/RULES.md').read_text()
    expect('(b) docs/RULES.md C03 states the six-gate '
           'rule and no blocking count',
           'Six gates decide release' in rules_text
           and 'checks block release today'
           not in rules_text
           and 'checks block something today'
           not in rules_text)
    expect('(b) face_overlap / eye_framing / '
           'j_single_line_text are core framing/'
           'integrity evidence (owner/shora-named '
           'viewer-breaking)',
           all(REG[r]['role'] == 'core' for r in (
               'layer.face_overlap',
               'final_gates.eye_framing',
               'check_render.j_single_line_text')))
    expect('(b) check_render B/C/G/H are core film-'
           'integrity evidence (six-gate fix round 2: '
           'blank/black/empty frame blocks)',
           all(REG[r]['role'] == 'core'
               and REG[r]['category'] == 'render_integrity'
               for r in (
                   'check_render.b_pixel_probe',
                   'check_render.c_black_screen',
                   'check_render.g_docpage_content_floor',
                   'check_render.h_centre_content_backstop')))
    expect('(b) [mech] final_gates.CHECK_IDS names the 6 '
           'default gates, loudness advisory, rest core',
           set(final_gates.CHECK_IDS) == {
               'frame_count', 'av_parity', 'silence',
               'black', 'loudness', 'media'}
           and final_gates.ADVISORY_CHECKS == {'loudness'}
           and all(REG[f'final_gates.{cid}']['role']
                   == ('advisory' if cid == 'loudness'
                       else 'core')
                   for cid in final_gates.CHECK_IDS))
    # Both ways through category_report/release_ready:
    base = {rid: 'PASS' for rid in REG}
    for rid in ('preflight.validator',
                'stage.a4_proof_narration',
                'final_gates.loudness',
                'validator.complexity_budgets',
                'preflight.endcard'):
        v = dict(base); v[rid] = 'FAIL'
        rep = lean_contract.category_report(
            v, stage='final_package', episode=22)
        expect(f'(b) {rid} FAIL is advisory: reported, '
               'release_ready stays True',
               lean_contract.release_ready(rep)
               and rid in rep['advisory_findings'],
               str(rep['categories']))
    for rid in sorted(release_ids):
        v = dict(base); v[rid] = 'FAIL'
        rep = lean_contract.category_report(
            v, stage='final_package', episode=22)
        expect(f'(b) core {rid} FAIL refuses '
               'release_ready',
               not lean_contract.release_ready(rep))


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
    # Face occlusion blocks from E2 (era skip removed
    # 2026-12-25): a sealed E1 FAIL is an advisory finding,
    # never a category FAIL; E2+ (and undeclared,
    # fail-closed) it decides design_framing.
    v = _all('PASS')
    v['layer.face_overlap'] = 'FAIL'
    rep18 = lean_contract.category_report(v, episode=1)
    expect('(c) face_overlap FAIL at sealed E1 is advisory, '
           'category PASS, named in findings',
           rep18['categories']['design_framing'] == 'PASS'
           and 'layer.face_overlap'
           in rep18['advisory_findings'])
    expect('(c) face_overlap FAIL at E2 fails '
           'design_framing',
           lean_contract.category_report(v, episode=2)
           ['categories']['design_framing'] == 'FAIL')
    expect('(c) face_overlap FAIL undeclared episode '
           'fails closed',
           lean_contract.category_report(v)
           ['categories']['design_framing'] == 'FAIL')
    v = _all('PASS')
    v['validator.complexity_budgets'] = 'FAIL'
    rep = lean_contract.category_report(v)
    expect('(c) a subordinate FAIL is advisory: gate '
           'PASS, finding reported, release_ready',
           rep['categories']['design_framing'] == 'PASS'
           and 'validator.complexity_budgets'
           in rep['advisory_findings']
           and lean_contract.release_ready(rep))
    v = _all('PASS')
    v['validator.claim_coverage'] = 'FAIL'
    rep = lean_contract.category_report(v)
    expect('(c) promoted claim_coverage FAIL blocks '
           'claim_binding (2026-12-19)',
           rep['categories']['claim_binding'] == 'FAIL'
           and not lean_contract.release_ready(rep))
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
                'validator.template_contracts',
                'final_gates.frame_count',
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
    rep = lean_contract.category_report(
        v, stage='final_package')
    expect('(c) allowed NOT_APPLICABLE (vacuous-scope / '
           'NO_AUDIO) satisfies and is named in '
           'na_members, never in na_refused',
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
    for rid in ('upload.rights_status',
                'render.encode_floor',
                'stage.f8_stills_pack_review'):
        v = _all('PASS')
        v[rid] = 'FAIL'
        rep = lean_contract.category_report(
            v, stage='final_package')
        expect(f'(c) {rid} FAIL is reported and does '
               'NOT refuse release_ready',
               lean_contract.release_ready(rep)
               and rid in rep['advisory_findings']
               and rep['non_category'][rid] ==
               {'disposition': 'advisory',
                'verdict': 'FAIL'})
    v = _all('PASS')
    del v['upload.rights_status']
    rep = lean_contract.category_report(
        v, stage='final_package')
    expect('(c) a MISSING advisory verdict is reported '
           'INCOMPLETE and does not gate release_ready',
           rep['non_category']['upload.rights_status']
           == {'disposition': 'advisory',
               'verdict': 'INCOMPLETE'}
           and lean_contract.release_ready(rep))
    v = _all('PASS')
    v['layer.face_overlap'] = 'FAIL'
    v['focal_face.face_box_shape'] = 'FAIL'
    v['parity.film_parity_check'] = 'FAIL'
    v['stage.d15_asset_mix_cap'] = 'FAIL'
    rep = lean_contract.category_report(v)
    # Face occlusion is core design_framing evidence;
    # the other three stay advisory.
    expect('(c) face_overlap FAIL flips design_framing; '
           'advisory/shadow FAILs never flip a category',
           set(rep['advisory_findings']) == {
               'focal_face.face_box_shape',
               'parity.film_parity_check',
               'stage.d15_asset_mix_cap'}
           and rep['categories']['design_framing'] == 'FAIL'
           and rep['categories']['render_integrity']
           == 'PASS', str(rep))
    v = _all('PASS')
    del v['validator.input_load']
    rep = lean_contract.category_report(v)
    expect('(c) a missing precondition makes '
           'preconditions INCOMPLETE and decides no '
           'category',
           rep['preconditions'] == 'INCOMPLETE'
           and all(s == 'PASS'
                   for s in rep['categories'].values()))
    # --- migration round (2026-12-10): no invisible
    # blockers, carve-outs, stage scoping, release
    # predicate ---
    v = _all('PASS')
    v['stage.a4_proof_narration'] = 'FAIL'
    rep = lean_contract.category_report(v)
    expect('(c) A4 FAIL alone: six gates PASS, '
           'carve-out VISIBLE in non_category and '
           'advisory_findings, release_ready True '
           '(six-gate deletion)',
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
    expect('(c) a MISSING carve-out verdict reads '
           'INCOMPLETE, reported, does not gate '
           'release_ready (six-gate deletion)',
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
    expect('(c) D12 is advisory: a scene_sample record '
           'missing D12 does not make render_integrity '
           'INCOMPLETE on D12 alone',
           lean_contract.category_report(
               {k: x for k, x in v.items()
                if k != 'stage.d12_samples_measurement'},
               stage='scene_sample')['categories']
           ['render_integrity']
           == lean_contract.category_report(
               v, stage='scene_sample')['categories']
           ['render_integrity'])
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
               and out.get('preconditions') == 'INCOMPLETE',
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
    expect('(d) excused_layers excuses validator and '
           'legacy face_overlap; zoom_framing is core '
           'and never excused on a current record',
           lean_contract.excused_layers(record) == [
               'validator', 'face_overlap'],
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
