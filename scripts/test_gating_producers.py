#!/usr/bin/env python3
"""Gating producers — standing tests (2026-12-10).

The twelve gating ids (nine formerly producer-less + M1 + X8
comparison evidence, verifier item 8) emit bound
verdicts from the existing computations. These tests
judge the producer layer: complete packet -> PASS
document release_check accepts; missing input ->
INCOMPLETE (never PASS); wrong/malformed binding ->
refused, no document; a FAIL computation -> FAIL with
its findings named.

The heavy seal computations (D12 probing, D6 trust,
final-gates binding) have their own suites; the
complete-packet PASS path patches exactly those three
error functions to clean and runs everything else for
real (record integrity, attestation coverage, A4
proof, package metadata, render-inputs verification),
so the mapping, evidence and binding are judged end
to end without re-proving the seal.
"""
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'TOOLCHAIN/SYSTEM/scripts/python'))
sys.path.insert(0, str(
    ROOT / 'TOOLCHAIN/FROZEN_FORMAT_V1/tools'))
import episode_state as E  # noqa: E402
import gating_producers as G  # noqa: E402
import lean_contract as lc  # noqa: E402
import release_check as rc  # noqa: E402
try:
    from scripts.test_episode_state import typed_line_checklist
except ImportError:
    from test_episode_state import typed_line_checklist

BINDING = {'episode': 18, 'inputs_sha256': 'a' * 64,
           'tool_commit': 'c8de212'}
PACKAGE = """# Publication package

## 1. Titles

1. ★ Recommended — "The Continental Dollar"

## 2. Thumbnails

x

## 3. Description

A description of the episode.
**Chapters**
0:00 Start

**Suggested tags:** money · history
"""


def _sha(data):
    return hashlib.sha256(data).hexdigest()


class Packet:
    """A synthetic complete packet: sealed state record
    with every stage, a publication
    package, and a packaged render-inputs tree whose
    preflight record binds its shotlist."""

    def __init__(self, root):
        self.root = Path(root)
        narration = b'The bank closed its doors.\n'
        film_sha = 'f' * 64
        run_record = {'gate_outcomes': [{
            'gate': 'final_gates',
            'check_id': 'final_gates:final',
            'outcome': 'PASS', 'file_sha256': film_sha}]}
        (self.root / 'run-record.json').write_text(
            json.dumps(run_record))
        triage = {'schema': 1, 'film_sha256': film_sha,
                  'findings': [{'id': 'F1',
                                'disposition': 'REJECTED',
                                'evidence': 'checked'}]}
        (self.root / 'cold-triage.json').write_text(
            json.dumps(triage))
        artifacts = {
            'topic': b'research brief\n',
            'comparison': b'comparison\n',
            'text_lock': narration,
            'voice': b'voice record\n',
            'scene_sample': b'{"deliverable": {}}\n',
            'full_render': json.dumps({
                'deliverable': {'sha256': film_sha},
                'run_record': {
                    'artifact': 'run-record.json',
                    'sha256': _sha(json.dumps(
                        run_record).encode())}}).encode(),
            'final_package': b'package\n',
        }
        stages = {}
        for i, stage in enumerate(E.STAGES):
            name = f'{stage}.txt'
            (self.root / name).write_bytes(artifacts[stage])
            entry = {
                'artifact': name,
                'sha256': _sha(artifacts[stage]),
                'date': '2026-12-10',
                'recorded_by': 'agent',
                'sealed_on': f'2026-12-10T0{i}:00:00+00:00',
                'attestations': [],
            }
            ticks = typed_line_checklist(
                self.root, stage, entry, episode=18)
            def bind(fname):
                return {'status': 'done', 'evidence': {
                    'artifact': fname,
                    'sha256': _sha((self.root / fname)
                                   .read_bytes())}}
            if stage == 'scene_sample':
                triage_bytes = (
                    'ACCEPTED\nfilm_sha256: '
                    + film_sha + '\n').encode()
                (self.root / 'triage.md').write_bytes(
                    triage_bytes)
                entry['factual_review'] = {
                    'file_sha256': entry['sha256'],
                    'routes': ['gemini-web'],
                    'triage_ref': 'triage.md',
                    'triage_sha256': _sha(triage_bytes)}
                ticks['factual_pass'] = bind('triage.md')
            if stage == 'voice':
                align_path = self.root / \
                    'line-narration-alignment.json'
                align_doc = json.loads(
                    align_path.read_text())
                align_doc['narration_sha256'] = \
                    stages['text_lock']['sha256']
                align_path.write_text(json.dumps(align_doc))
                ticks['alignment_checked'] = bind(
                    'line-narration-alignment.json')
                entry['checks'] = {
                    'synthesis_requests': 1,
                    'repair_requests': 0,
                    'tts_journal':
                        ticks['narration_two_part']['evidence'],
                    'narration_alignment':
                        ticks['alignment_checked']
                        ['evidence']}
            if stage == 'full_render':
                film_sha = entry.pop('_film_sha256')
                entry.pop('_run_record', None)
                triage['film_sha256'] = film_sha
                (self.root / 'cold-triage.json').write_text(
                    json.dumps(triage))
                entry['cold_review'] = {
                    'file_sha256': film_sha,
                    'routes': ['independent-route'],
                    'triage_ref': 'cold-triage.json',
                    'triage_sha256': _sha(
                        (self.root / 'cold-triage.json')
                        .read_bytes())}
                ticks['cold_review'] = bind(
                    'cold-triage.json')
            entry.pop('_pool_sha256', None)
            entry['line_checklist'] = ticks
            stages[stage] = entry
        # Item 20: D16 factual review binds the FILM
        # sha256, not the samples artifact.
        stages['scene_sample']['factual_review'][
            'file_sha256'] = film_sha
        _tb = ('ACCEPTED\nfilm_sha256: ' + film_sha
               + '\n').encode()
        (self.root / 'triage.md').write_bytes(_tb)
        stages['scene_sample']['factual_review'][
            'triage_sha256'] = _sha(_tb)
        self.film_sha = film_sha
        prev = None
        for stage in E.STAGES:
            stages[stage]['prev_digest'] = prev
            prev = E._entry_digest(stages[stage])
        record = {'schema': E.SCHEMA,
                  'episode': 'e18-continental-dollar',
                  'stages': stages,
                  'stage_rules': E.RULES_MARKER}
        record['state_sha256'] = E._seal(record)
        self.state = self.root / 'episode-state.json'
        self.state.write_text(json.dumps(record, indent=2))
        self.package = self.root / 'publication-package.md'
        self.package.write_text(PACKAGE)
        # Render inputs tree verify_inputs accepts.
        inputs = self.root / 'inputs'
        (inputs / 'gates').mkdir(parents=True)
        (inputs / 'project' / 'src').mkdir(parents=True)
        shotlist = json.dumps(
            {'shots': [{'shot_id': 'E18_01'}]}).encode()
        data = json.dumps({'segments': [
            {'w': 1920, 'h': 1080,
             'shots': [{'shot': {'shot_id': 'E18_01'}}]}]}
        ).encode()
        (inputs / 'gates' / 'shotlist.json').write_bytes(
            shotlist)
        # F1 (2026-12-28): verify_inputs refuses a packaged
        # shotlist without its manifest.
        (inputs / 'gates' / 'manifest.json').write_bytes(
            shotlist)
        (inputs / 'project' / 'src'
         / 'data.json').write_bytes(data)
        preflight = {
            'shotlist_sha256': _sha(shotlist),
            'data_sha256': _sha(data),
            'check_verdicts': {
                rid: 'PASS' for rid in lc.PRODUCER_CHECK_IDS},
        }
        canon = (json.dumps(preflight, sort_keys=True,
                            ensure_ascii=False, indent=2)
                 + '\n').encode()
        preflight['record_sha256'] = _sha(canon)
        (inputs / 'gates'
         / 'preflight-record.json').write_text(
            json.dumps(preflight))
        self.inputs = inputs

    def document(self, **over):
        kw = {'state': str(self.state),
              'package': str(self.package),
              'render_inputs': str(self.inputs),
              'binding': dict(BINDING)}
        kw.update(over)
        with mock.patch.object(
                E, '_d12_machine_errors', return_value=[]), \
                mock.patch.object(
                    E, '_d6_machine_errors',
                    return_value=[]), \
                mock.patch.object(
                    E, '_d15_machine_errors',
                    return_value=[]), \
                mock.patch.object(
                    E, '_full_render_preflight_errors',
                    return_value=[]), \
                mock.patch.object(
                    E, '_final_gates_binding_errors',
                    return_value=[]):
            return G.verdict_document(**kw)


class GatingProducers(unittest.TestCase):
    def setUp(self):
        # Hermetic closed-packets list: the synthetic packet
        # is not a closed packet, and record_integrity must
        # not inherit the real catalogue's date state (the
        # E19 scheduled publish_at going past turned three
        # PASS expectations FAIL on 2026-12-19). An empty
        # fixture list keeps the verdict about the packet.
        self._closed_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._closed_tmp.cleanup)
        closed = Path(self._closed_tmp.name) / \
            'closed-packets.json'
        closed.write_text(json.dumps(
            {'version': 1, 'closed': []}))
        for env, value in (
                (E.TEST_SENTINEL_ENV, '1'),
                (E.CLOSED_PACKETS_ENV, str(closed))):
            old = os.environ.get(env)
            os.environ[env] = value
            self.addCleanup(
                lambda env=env, old=old:
                os.environ.pop(env, None) if old is None
                else os.environ.__setitem__(env, old))

    def test_complete_packet_all_pass_bound(self):
        with tempfile.TemporaryDirectory() as td:
            doc = Packet(td).document()
            # Family 6: X8 and the production line bind
            # the e18 packet too; the complete current-
            # shape packet passes every gating id.
            self.assertEqual(
                doc['verdicts'],
                {rid: 'PASS' for rid in G.GATING_IDS})
            self.assertEqual(doc['kind'], 'gating_verdicts')
            self.assertEqual(
                {k: doc[k] for k in BINDING}, BINDING)
            for field in ('state_sha256', 'package_sha256',
                          'render_inputs_sha256'):
                self.assertRegex(doc['evidence'][field],
                                 r'^[0-9a-f]{64}$')
            self.assertEqual(doc['findings'], [])
            self.assertEqual(doc['incomplete'], [])
            # The document round-trips the release loader.
            parsed = lc.load_verdicts_doc(json.dumps(doc))
            self.assertEqual(parsed['verdicts'],
                             doc['verdicts'])

    def test_missing_inputs_incomplete_never_pass(self):
        doc = G.verdict_document(binding=dict(BINDING))
        self.assertEqual(
            set(doc['verdicts'].values()), {'INCOMPLETE'})
        self.assertEqual(
            doc['evidence'],
            {'state_sha256': None, 'package_sha256': None,
             'render_inputs_sha256': None})
        self.assertEqual(len(doc['incomplete']), 12)

    def test_missing_package_only_its_id_incomplete(self):
        with tempfile.TemporaryDirectory() as td:
            doc = Packet(td).document(package=None)
            self.assertEqual(
                doc['verdicts']['upload.package_metadata'],
                'INCOMPLETE')
            self.assertEqual(
                doc['verdicts']['stage.record_integrity'],
                'PASS')

    def test_bad_package_fails(self):
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            bad = Path(td) / 'bad.md'
            bad.write_text('no titles here\n')
            doc = p.document(package=str(bad))
            self.assertEqual(
                doc['verdicts']['upload.package_metadata'],
                'FAIL')
            self.assertTrue(any(
                f['check_id'] == 'upload.package_metadata'
                for f in doc['findings']))

    def test_tampered_artifact_record_integrity_fails(self):
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            (Path(td) / 'topic.txt').write_bytes(b'forged\n')
            doc = p.document()
            self.assertEqual(
                doc['verdicts']['stage.record_integrity'],
                'FAIL')

    def test_attestation_line_coverage_fails(self):
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            record = json.loads(p.state.read_text())
            record['stages']['topic']['attestations'] = [
                {'rule': 'T1', 'status': 'done'}]
            # Re-chain + re-seal so ONLY coverage fails.
            prev = None
            for stage in E.STAGES:
                entry = record['stages'][stage]
                entry['prev_digest'] = prev
                prev = E._entry_digest(entry)
            record['state_sha256'] = E._seal(record)
            p.state.write_text(json.dumps(record))
            doc = p.document()
            self.assertEqual(
                doc['verdicts']
                ['stage.attestation_coverage'], 'FAIL')
            self.assertEqual(
                doc['verdicts']['stage.record_integrity'],
                'PASS')

    def test_missing_comparison_evidence_fails(self):
        # Verifier item 8: the release producer re-derives
        # M1 from the packet — artifacts deleted after the
        # comparison seal FAIL, never PASS on the seal.
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            (Path(td) / 'line-comments' / 'competitor1.json').unlink()
            doc = p.document()
            self.assertEqual(
                doc['verdicts']
                ['stage.m1_comparison_evidence'], 'FAIL')
            self.assertTrue(any(
                f['check_id']
                == 'stage.m1_comparison_evidence'
                for f in doc['findings']))
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            (Path(td) / 'line-transcripts'
             / 'competitor1.txt').unlink()
            doc = p.document()
            self.assertEqual(
                doc['verdicts']
                ['stage.m1_comparison_evidence'], 'FAIL')

    def test_wrong_binding_refuses_no_document(self):
        for bad in (None, {}, {**BINDING, 'episode': 0},
                    {**BINDING, 'inputs_sha256': 'xyz'},
                    {**BINDING, 'tool_commit': ''}):
            with self.assertRaises(ValueError):
                G.verdict_document(binding=bad)

    def test_episode_mismatch_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            with self.assertRaises(ValueError):
                p.document(binding={**BINDING, 'episode': 17})

    def test_adjudication_derivation_three_ways(self):
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            # Binding clean -> PASS (complete packet test).
            # Released-entry error -> FAIL.
            with mock.patch.object(
                    E, '_final_gates_binding_errors',
                    return_value=[
                        "stage 'full_render': released entry "
                        'check_render:a has no valid release']):
                verdicts, _ = G.gating_verdicts(
                    state=str(p.state), episode=18)
            self.assertEqual(
                verdicts['stage.adjudication_release'][0],
                'FAIL')
            # Unrelated binding error -> INCOMPLETE.
            with mock.patch.object(
                    E, '_final_gates_binding_errors',
                    return_value=[
                        "stage 'full_render': run record "
                        'signature mismatch']):
                verdicts, _ = G.gating_verdicts(
                    state=str(p.state), episode=18)
            self.assertEqual(
                verdicts['stage.adjudication_release'][0],
                'INCOMPLETE')

    def test_sample_bound_d16_fails(self):
        # Item 20: factual review bound to samples.mp4
        # (scene_sample artifact) is not release
        # evidence — D16 binds the film sha256.
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            record = json.loads(p.state.read_text())
            scene = record['stages']['scene_sample']
            scene['factual_review']['file_sha256'] = \
                scene['sha256']
            prev = None
            for stage in E.STAGES:
                entry = record['stages'][stage]
                entry['prev_digest'] = prev
                prev = E._entry_digest(entry)
            record['state_sha256'] = E._seal(record)
            p.state.write_text(json.dumps(record))
            doc = p.document()
            self.assertEqual(
                doc['verdicts']
                ['stage.d16_fresh_eyes_factual'], 'FAIL')
            self.assertTrue(any(
                'not samples.mp4' in f['text']
                for f in doc['findings']
                if f['check_id']
                == 'stage.d16_fresh_eyes_factual'))

    def test_cli_exit_zero_when_emitted_core_passes(self):
        # Item 11: _core is only ids this producer
        # emits (x8, d16); advisory FAILs in the
        # document do not force exit 1.
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            out = Path(td) / 'gating-out.json'
            with mock.patch.object(
                    E, '_d12_machine_errors',
                    return_value=[]), \
                    mock.patch.object(
                        E, '_d6_machine_errors',
                        return_value=[]), \
                    mock.patch.object(
                        E, '_d15_machine_errors',
                        return_value=[]), \
                    mock.patch.object(
                        E, '_full_render_preflight_errors',
                        return_value=[]), \
                    mock.patch.object(
                        E, '_final_gates_binding_errors',
                        return_value=[]):
                rc_main = G.main([
                    '--state', str(p.state),
                    '--package', str(p.package),
                    '--render-inputs', str(p.inputs),
                    '--episode', '18',
                    '--inputs-sha256', 'a' * 64,
                    '--tool-commit', 'c8de212',
                    '--out', str(out)])
            doc = json.loads(out.read_text())
            self.assertEqual(
                doc['verdicts']
                ['stage.x8_claim_verification'], 'PASS')
            self.assertEqual(
                doc['verdicts']
                ['stage.d16_fresh_eyes_factual'], 'PASS')
            self.assertEqual(rc_main, 0)

    def test_producer_document_releases(self):
        """End to end: producer document + generic +
        conversion documents -> release_check ok."""
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            doc = p.document()
            root = Path(td)
            gating = root / 'gating-verdicts.json'
            gating.write_text(json.dumps(doc))
            film = root / 'film.mp4'
            film.write_bytes(b'film bytes')
            audio = root / 'master.m4a'
            audio.write_bytes(b'audio bytes')
            film_sha = _sha(b'film bytes')
            release = {
                **BINDING, 'owner': {'by': 'Saeed'},
                'film': {'sha256': film_sha, 'duration_s': 604.587},
                'cutter': {'by': 'agent'},
                'cold_pass': {'verdict': 'PASS',
                              'film_sha256': film_sha,
                              'reviewed_sha256': film_sha,
                              'reviewed_duration_s': 604.587,
                              'by': 'Gemini QC'},
                'owner_view': {'approved': True,
                               'film_sha256': film_sha,
                               'by': 'Saeed',
                               'owner_message':
                                   'تاییده، اسکجول کن',
                               'date': '2026-12-10'},
                'final_gates': {
                    'plan_frames': 18138,
                    'eye_shotlist': 'shotlist.json',
                    'eye_pool': 'pool.json',
                    'audio_master_sha256': _sha(
                        b'audio bytes')}}
            rp = root / 'release.json'
            rp.write_text(json.dumps(release))
            (root / 'shotlist.json').write_text(
                '{"shots": []}')
            (root / 'pool.json').write_text(
                '{"assets": {}}')
            generic, conversion, sections = {}, {}, {}
            preflight = {}
            for rid, entry in lc.CHECK_REGISTRY.items():
                if entry['role'] in ('core', 'subordinate',
                                     'precondition') \
                        or entry.get('disposition') \
                        == 'carve_out':
                    if rid.startswith('final_gates.') \
                            or rid in lc.GATING_PRODUCER_IDS:
                        continue
                    if rid in lc.CONVERSION_PRODUCER_IDS:
                        conversion[rid] = 'PASS'
                    elif rid in lc.CHECK_RENDER_PRODUCER_IDS:
                        # Flip: only the outcomes document
                        # is evidence for check_render.
                        sec = rid.split('.')[1] \
                            .split('_')[0].upper()
                        sections[sec] = {'outcome': 'PASS'}
                    elif rid.split('.')[0] in (
                            'validator', 'preflight',
                            'layer', 'focal_face'):
                        preflight[rid] = 'PASS'
                    else:
                        generic[rid] = 'PASS'
            gp = root / 'verdicts.json'
            gp.write_text(json.dumps(
                {**BINDING, 'verdicts': generic,
                 'findings': [], 'incomplete': [],
                 'unmapped': []}))
            cp = root / 'conversion-verdicts.json'
            cp.write_text(json.dumps(
                {**BINDING, 'kind': 'conversion_verdicts',
                 'schema': 1,
                 'evidence': {
                     'judged_sha256': hashlib.sha256(
                         b'episode-state.json\0'
                         + (root / 'episode-state.json')
                         .read_bytes() + b'\0').hexdigest(),
                     'judged_inputs': [{
                         'path': 'episode-state.json',
                         'sha256': doc['evidence']
                         ['state_sha256']}]},
                 'verdicts': conversion,
                 'findings': [], 'incomplete': [],
                 'unmapped': []}))
            pre = {**BINDING,
                   'check_verdicts': preflight,
                   'shotlist_sha256': _sha(
                       (root / 'shotlist.json')
                       .read_bytes()),
                   'pool_sha256': _sha(
                       (root / 'pool.json')
                       .read_bytes()),
                   'findings': [], 'incomplete': [],
                   'unmapped': []}
            pre['record_sha256'] = _sha(
                (json.dumps(pre, sort_keys=True,
                            ensure_ascii=False, indent=2)
                 + '\n').encode())
            pp = root / 'preflight-verdicts.json'
            pp.write_text(json.dumps(pre))

            def runner(snapshot, plan_frames,
                       audio_master=None, spec=None):
                return {'verdicts': {
                            rid: 'PASS'
                            for rid in rc.FINAL_GATES_IDS},
                        'exit_code': 0,
                        'file_sha256': film_sha, 'output': ''}
            crp = root / 'check-render.json'
            crp.write_text(json.dumps(
                {**BINDING, 'tool': 'check_render',
                 'overall': 'PASS', 'exit_code': 0,
                 'artifact_sha256': {'film.mp4': film_sha},
                 'sections': sections}))
            result = rc.release_check(
                rp, film, [gating, gp, cp, crp, pp],
                18138,
                audio_master=str(audio),
                final_gates_runner=runner,
                _allow_uncommitted_for_tests=True)
            self.assertTrue(result['ok'])


class SixGateClusterEProductionLine(unittest.TestCase):
    """Fix round 2, cluster E: the production_line
    consumer splits core/advisory with the seal's
    classifier — advisory line errors release and are
    reported; images_licences errors refuse."""

    def setUp(self):
        # Same hermetic closed-packets list as
        # GatingProducers.setUp.
        self._closed_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._closed_tmp.cleanup)
        closed = Path(self._closed_tmp.name) / \
            'closed-packets.json'
        closed.write_text(json.dumps(
            {'version': 1, 'closed': []}))
        for env, value in (
                (E.TEST_SENTINEL_ENV, '1'),
                (E.CLOSED_PACKETS_ENV, str(closed))):
            old = os.environ.get(env)
            os.environ[env] = value
            self.addCleanup(
                lambda env=env, old=old:
                os.environ.pop(env, None) if old is None
                else os.environ.__setitem__(env, old))

    def _mutate_tick(self, packet, stage, item):
        record = json.loads(packet.state.read_text())
        tick = record['stages'][stage][
            'line_checklist'][item]
        tick['evidence']['sha256'] = '0' * 64
        prev = None
        for st in E.STAGES:
            entry = record['stages'][st]
            entry['prev_digest'] = prev
            prev = E._entry_digest(entry)
        record['state_sha256'] = E._seal(record)
        packet.state.write_text(json.dumps(record))

    def test_advisory_line_item_releases_and_reports(
            self):
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            self._mutate_tick(p, 'comparison', 'title')
            doc = p.document()
            self.assertEqual(
                doc['verdicts']['stage.production_line'],
                'PASS')
            self.assertTrue(any(
                row['check_id']
                == 'stage.production_line'
                and 'item title' in row['text']
                for row in doc['advisory']), doc['advisory'])
            self.assertFalse(any(
                row['check_id']
                == 'stage.production_line'
                for row in doc['findings']),
                doc['findings'])
            # Still a document release_check accepts,
            # advisory rows intact under 'advisory'
            # (round 3 #21 producer side).
            parsed = lc.load_verdicts_doc(
                json.dumps(doc))
            self.assertEqual(parsed['advisory'],
                             doc['advisory'])

    def test_images_licences_line_item_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            self._mutate_tick(
                p, 'scene_sample', 'images_licences')
            doc = p.document()
            self.assertEqual(
                doc['verdicts']['stage.production_line'],
                'FAIL')
            self.assertTrue(any(
                row['check_id']
                == 'stage.production_line'
                and 'images_licences' in row['text']
                for row in doc['findings']),
                doc['findings'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
