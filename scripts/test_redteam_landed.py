#!/usr/bin/env python3
"""Red-team landed 1 — standing tests for the escapes
proven against the landed lean-contract migration:
shared slug identity + fail-closed recompute mandate,
S6 self-waiver, X5 attestation coverage, F7 structured
triage, and the legacy-shape advisory fence."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'TOOLCHAIN/SYSTEM/scripts/python'))
sys.path.insert(0, str(
    ROOT / 'TOOLCHAIN/FROZEN_FORMAT_V1/tools'))
import episode_state as E  # noqa: E402
import episode_slug  # noqa: E402
import lean_contract as lc  # noqa: E402
import validate_shotlist as vs  # noqa: E402
import youtube_upload as Y  # noqa: E402


class SlugIdentity(unittest.TestCase):
    def test_one_parser_both_systems(self):
        for slug, want in (
                ('e18_bank-holiday', 18),
                ('e18-bank-holiday', 18),
                ('e15_bank_holiday', 15),
                ('e17', None), ('e15bank', None),
                ('bank-holiday', None), (None, None)):
            self.assertEqual(
                episode_slug.episode_number_of_slug(slug),
                want, slug)
            self.assertEqual(
                E._episode_number_of_slug(slug), want, slug)
            self.assertEqual(
                Y._episode_number_from_slug(slug), want, slug)

    def _args(self):
        return SimpleNamespace(
            release=None, verdicts=None, plan_frames=None,
            audio_master=None, repo=None, commit=None,
            video='film.mp4')

    def test_e18_underscore_slug_mandates_recompute(self):
        # The exact escape: e18_bank-holiday + an old
        # final_package_date must still mandate.
        report = {'episode': 'e18_bank-holiday',
                  'final_package_date': '2026-12-15',
                  'video_sha256': '0' * 64}
        with self.assertRaises(Y.UploadError) as cm:
            Y._release_recompute_step(self._args(), report)
        self.assertIn('mandatory', str(cm.exception))

    def test_unknown_slug_fails_closed(self):
        report = {'episode': 'bank-holiday',
                  'final_package_date': '2026-01-01',
                  'video_sha256': '0' * 64}
        with self.assertRaises(Y.UploadError):
            Y._release_recompute_step(self._args(), report)

    def test_e17_release_recompute_mandatory(self):
        # Family 5: recompute mandates every packet.
        report = {'episode': 'e17-panic-1837',
                  'final_package_date': '2026-12-10',
                  'video_sha256': '0' * 64}
        with self.assertRaises(Y.UploadError) as cm:
            Y._release_recompute_step(self._args(), report)
        self.assertIn('mandatory', str(cm.exception))


class S6SelfWaiver(unittest.TestCase):
    def _run(self, props):
        v = vs.Violations()
        shot = {'shot_id': 'E99_01', 'template': 'BarChart',
                'asset_id': 'a1', 'props': props}
        pool = {'assets': {'a1': {
            'text_block': {'numeric': True,
                           'text': 'deposits 1,200'}}}}
        # BarChart may not be a chart template name in the
        # current set; use a successor if needed.
        if shot['template'] not in vs.CHART_TEMPLATES \
                and shot['template'] not in \
                vs.SUCCESSOR_TEMPLATES:
            shot['template'] = sorted(
                vs.CHART_TEMPLATES
                | vs.SUCCESSOR_TEMPLATES)[0]
        vs.check_s6_gate(v, shot, pool)
        return v

    def test_declaration_does_not_flip_fail_to_pass(self):
        plain = self._run({})
        declared = self._run(
            {'plate_treatment': 'covers_data_area',
             'chart': {'plate_treatment':
                       'covers_data_area'}})
        self.assertTrue(plain.findings)
        self.assertEqual(
            [f['check_id'] for f in declared.findings],
            ['validator.s6_plate_over_numeric'])


class X5Attestation(unittest.TestCase):
    def test_x5_line_covered_not_attested(self):
        self.assertIn(
            'X5', E.LINE_COVERED_ATTESTATION_RULES['text_lock'])


class F7StructuredTriage(unittest.TestCase):
    SHA = 'a' * 64

    def _errors(self, tmp, triage_text, ep=18):
        triage = Path(tmp) / 'triage.json'
        triage.write_text(triage_text)
        entry = {
            'artifact': 'film.mp4', 'sha256': self.SHA,
            'date': '2026-12-20',
            'sealed_on': '2026-12-20T00:00:00+00:00',
            'cold_review': {
                'file_sha256': self.SHA,
                'routes': ['gemini-web'],
                'triage_ref': 'triage.json',
                'triage_sha256': hashlib.sha256(
                    triage_text.encode()).hexdigest()}}
        return E._cold_review_errors(
            'full_render', entry, base=tmp, ep_num=ep)

    def test_free_text_accepted_not_fixed_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            errs = self._errors(
                td,
                'Finding: the on-screen year is wrong.\n'
                'Verdict: ACCEPTED\n'
                'Disposition: NOT FIXED\n')
            self.assertTrue(
                any('free-text' in e for e in errs), errs)

    def test_accepted_without_fix_evidence_refuses(self):
        doc = {'schema': 1, 'film_sha256': self.SHA,
               'findings': [{'id': 'F1',
                             'disposition': 'ACCEPTED',
                             'fix_evidence': '',
                             'reverified_film_sha256':
                                 self.SHA}]}
        with tempfile.TemporaryDirectory() as td:
            errs = self._errors(td, json.dumps(doc))
            self.assertTrue(
                any('fix_evidence' in e for e in errs), errs)

    def test_not_fixed_disposition_refuses(self):
        doc = {'schema': 1, 'film_sha256': self.SHA,
               'findings': [{'id': 'F1',
                             'disposition': 'NOT FIXED'}]}
        with tempfile.TemporaryDirectory() as td:
            errs = self._errors(td, json.dumps(doc))
            self.assertTrue(
                any('not ACCEPTED or REJECTED' in e
                    for e in errs), errs)

    def test_structured_clean_and_rejected_pass(self):
        doc = {'schema': 1, 'film_sha256': self.SHA,
               'findings': [
                   {'id': 'F1', 'disposition': 'REJECTED',
                    'evidence': 'frame 1200 shows 1837'},
                   {'id': 'F2', 'disposition': 'ACCEPTED',
                    'fix_evidence': 're-rendered plate',
                    'reverified_film_sha256': self.SHA}]}
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(
                self._errors(td, json.dumps(doc)), [])

    def test_free_text_refused_every_open_entry(self):
        # Family 5: structured triage binds e17 too.
        with tempfile.TemporaryDirectory() as td:
            errs = self._errors(
                td, 'Finding x. Verdict: REJECTED, '
                    'evidence frame 1.\n', ep=17)
            self.assertTrue(
                any('free-text' in e for e in errs), errs)


def _validator_record(findings, section='absent',
                      marker=True, episode=18):
    record = {
        'episode': episode,
        'layers': {'validator': 'FAIL'},
        'advisory': {
            'contract': lc.LEAN_RELEASE_CONTRACT,
            'layers': {'validator': {
                'findings': findings}}}}
    if marker:
        record['record_shape'] = lc.RECORD_SHAPE_STRUCTURED
    if section != 'absent':
        record['validator'] = section
    return record


STAMPED = ('asset file missing on disk: '
           'gone (focal-face audit)')
STRUCTURED = [{'check_id': 'focal_face.face_in_frame',
               'kind': 'focal_face_advisory',
               'text': 'face leaves frame '
                       '(focal/face audit)'}]


class LegacyShapeFence(unittest.TestCase):
    def test_new_shape_string_finding_excuses_nothing(self):
        record = _validator_record(
            [STAMPED],
            section={'findings': STRUCTURED,
                     'violations': [STRUCTURED[0]['text']]})
        self.assertNotIn('validator',
                         lc.excused_layers(record))

    def test_new_shape_section_shapes_excuse_nothing(self):
        for section in ('absent', None, [],
                        {'findings': []},
                        {'findings': STRUCTURED,
                         'violations': ['other text']}):
            record = _validator_record(
                STRUCTURED, section=section)
            self.assertNotIn(
                'validator', lc.excused_layers(record),
                repr(section))

    def test_new_shape_honest_record_excused(self):
        record = _validator_record(
            STRUCTURED,
            section={'findings': STRUCTURED,
                     'violations': [STRUCTURED[0]['text']]})
        self.assertIn('validator', lc.excused_layers(record))

    def test_markerless_closed_history_unchanged(self):
        record = _validator_record(
            [STAMPED], marker=False, episode=14)
        self.assertIn('validator', lc.excused_layers(record))

    def test_zoom_incomplete_not_excused_new_shape(self):
        record = {
            'record_shape': lc.RECORD_SHAPE_STRUCTURED,
            'episode': 18,
            'layers': {'zoom_framing': 'INCOMPLETE'},
            'zoom_framing': {'status': 'INCOMPLETE',
                             'violations': []},
            'advisory': {
                'contract': lc.LEAN_RELEASE_CONTRACT,
                'layers': {'zoom_framing': {
                    'findings': ['any marking']}}}}
        self.assertNotIn('zoom_framing',
                         lc.excused_layers(record))

    def test_face_count_only_marking_not_excused(self):
        record = {
            'record_shape': lc.RECORD_SHAPE_STRUCTURED,
            'episode': 18,
            'layers': {'face_overlap': 'FAIL'},
            'face_check': {
                'status': 'FAIL',
                'violations': [{
                    'shot_id': 'E18_01', 'rule': 'overlap',
                    'frame': 10, 'detail': 'faces overlap'}],
                'shots': []},
            'advisory': {
                'contract': lc.LEAN_RELEASE_CONTRACT,
                'layers': {'face_overlap': {
                    'findings': ['same length, wrong '
                                 'content']}}}}
        self.assertNotIn('face_overlap',
                         lc.excused_layers(record))


class SixthSeventhVerdicts(unittest.TestCase):
    def test_check_verdicts_unmapped_refused(self):
        problems = lc.producer_verdict_problems({
            'check_verdicts': {},
            'unmapped': ['untagged defect']})
        self.assertTrue(any('unmapped' in p
                            for p in problems))

    def test_advisory_layer_fail_excused_only_marked(self):
        # E18 specimen: layer.face_overlap/zoom_framing FAIL
        # under a validated advisory marking is report-only
        # (lean contract); producer_verdict_problems must not
        # refuse it, and must refuse the same FAIL unmarked.
        verdicts = {rid: 'PASS'
                    for rid in lc.PRODUCER_CHECK_IDS}
        verdicts['layer.face_overlap'] = 'FAIL'
        verdicts['layer.zoom_framing'] = 'FAIL'
        record = {
            'episode': 18,
            'record_shape': lc.RECORD_SHAPE_STRUCTURED,
            'layers': {'face_overlap': 'FAIL',
                       'zoom_framing': 'FAIL'},
            'face_check': {
                'status': 'FAIL',
                'violations': [{'shot_id': 'E18_09',
                                'rule': 'area', 'frame': 67,
                                'detail': 'occluders'}],
                'shots': []},
            'zoom_framing': {
                'status': 'FAIL',
                'violations': [{'shot_id': 'E18_04',
                                'rule': 'FACE_OUT_OF_FRAME',
                                'dy': None,
                                'end_h_frac': 0.15,
                                'asset_share': 0.1}]},
            'advisory': {
                'contract': lc.LEAN_RELEASE_CONTRACT,
                'layers': {
                    'face_overlap': {'findings': [
                        'E18_09: rule area at frame 67 '
                        '\u2014 occluders']},
                    'zoom_framing': {'findings': [
                        'E18_04: rule FACE_OUT_OF_FRAME '
                        '(dy=None, end_h_frac=0.15, '
                        'asset_share=0.1)']}}},
            'check_verdicts': verdicts}
        self.assertEqual(
            lc.producer_verdict_problems(record), [])
        unmarked = dict(record)
        unmarked.pop('advisory')
        problems = lc.producer_verdict_problems(unmarked)
        # Tiering 2026-12-16: face_overlap is tier 1 and
        # still refuses unmarked; zoom_framing is demoted
        # advisory and no longer refuses the render.
        self.assertTrue(any('layer.face_overlap' in p
                            for p in problems))
        self.assertFalse(any('layer.zoom_framing' in p
                             for p in problems))

    def test_face_box_mandate_not_advisory(self):
        self.assertNotIn(
            'focal_face.face_box_shape_mandate',
            lc.ADVISORY_FINDING_CHECK_IDS)
        self.assertFalse(lc.finding_advisory_eligible({
            'check_id': 'focal_face.face_box_shape_mandate',
            'kind': 'focal_face_advisory',
            'text': 'invalid face box'}))

    def test_licence_crafted_refuse_real_pass(self):
        for lic in ('Public domain (unconfirmed)',
                    'CC BY 4.0 (fair use)',
                    'CC BY 4.0 (not for resale)'):
            self.assertIsNone(vs._license_family(lic), lic)
        for lic in (
                'CC0 (National Gallery of Art \u2014 CC0 '
                'stated on the object page)',
                'Public Domain (no known restrictions, '
                'per LOC rights advisory for FSA/OWI '
                'photographs)'):
            self.assertIsNotNone(
                vs._license_family(lic), lic)

    def test_stage_filter_never_drops_explicit_fail(self):
        # Tiering 2026-12-16: an explicit tier-1 FAIL is
        # never stage-dropped; a demoted D12 FAIL is
        # advisory at final_package, reported not deciding.
        verdicts = {rid: 'PASS'
                    for rid in lc.CHECK_REGISTRY}
        verdicts['final_gates.silence'] = 'FAIL'
        report = lc.category_report(
            verdicts, stage='scene_sample')
        self.assertEqual(
            report['categories']['render_integrity'],
            'FAIL')
        verdicts['final_gates.silence'] = 'PASS'
        verdicts['stage.d12_samples_measurement'] = 'FAIL'
        report = lc.category_report(
            verdicts, stage='final_package')
        self.assertEqual(
            report['categories']['render_integrity'],
            'PASS')
        self.assertIn('stage.d12_samples_measurement',
                      report['advisory_findings'])

    def test_flip_blockers_named(self):
        # FLIP (owner ruling 2026-12-10): every blocker
        # gained a disposition or a derived producer
        # record; the list is empty and F9/D15/F8 are
        # advisory, D12 deciding with its producer.
        self.assertEqual(lc.flip_blockers(), [])
        for rid in ('stage.f9_join_determinism',
                    'stage.d15_asset_mix_cap',
                    'stage.f8_stills_pack_review'):
            entry = lc.CHECK_REGISTRY[rid]
            self.assertEqual(entry.get('disposition'),
                             'advisory', rid)
            self.assertFalse(entry['blocks_today'], rid)
        self.assertIn('stage.d12_samples_measurement',
                      lc.GATING_PRODUCER_IDS)

    def test_v1_advisory_at_stage_record_every_episode(self):
        # Family 5: V1 count advisory at seal for
        # every open entry, e17 included.
        for ep, binds in (('e17-x', False), ('e18-x', False),
                          ('fixture', False)):
            record = {
                'stage_rules': E.RULES_MARKER, 'episode': ep,
                'stages': {'voice': {
                    'date': '2026-12-20',
                    'checks': {'synthesis_requests': 5,
                               'repair_requests': 0}}}}
            errs = [e for e in E.stage_rule_errors(
                record, 'voice') if 'K06' in e]
            self.assertEqual(bool(errs), binds, ep)

    def test_gate_proof_forgery_refuses(self):
        with self.assertRaises(Y.UploadError):
            Y._GateProof('upload', '0' * 64)

    def test_x7_line_covered_not_attested(self):
        self.assertIn(
            'X7',
            E.LINE_COVERED_ATTESTATION_RULES['text_lock'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
