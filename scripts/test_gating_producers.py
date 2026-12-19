#!/usr/bin/env python3
"""Gating producers — standing tests (2026-12-10).

The thirteen gating ids (nine formerly producer-less + M1 + X8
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
        # Review 13: the caption verdict judges real
        # caption bytes against the sealed alignment,
        # so the complete packet carries both.
        srt = (b'1\n00:00:00,000 --> 00:00:02,500\n'
               b'The bank closed its doors.\n')
        self.captions = self.root / 'captions.srt'
        self.captions.write_bytes(srt)
        self.alignment = self.root / \
            'line-narration-alignment.json'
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
            'final_package': json.dumps({
                'captions': {
                    'file_sha256': _sha(srt)}}).encode(),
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
                (self.root / 'triage.md').write_bytes(
                    b'ACCEPTED\n')
                entry['factual_review'] = {
                    'file_sha256': entry['sha256'],
                    'routes': ['gemini-web'],
                    'triage_ref': 'triage.md',
                    'triage_sha256': _sha(b'ACCEPTED\n')}
                ticks['factual_pass'] = bind('triage.md')
            if stage == 'voice':
                # A real narration-alignment/1 artifact
                # over the fixture narration, built by
                # the alignment module itself (review
                # 13: the caption verdict validates the
                # SRT against this sealed alignment).
                import importlib.util
                tool = ROOT / 'TOOLCHAIN' / \
                    'FROZEN_FORMAT_V1' / 'tools' / \
                    'narration_alignment.py'
                spec = importlib.util \
                    .spec_from_file_location(
                        'narration_alignment_fixture',
                        tool)
                na = importlib.util.module_from_spec(
                    spec)
                spec.loader.exec_module(na)
                words = narration.decode() \
                    .replace('.', ' ').split()
                asr = {'words': [
                    {'word': w, 'start': i * 0.5,
                     'end': i * 0.5 + 0.5}
                    for i, w in enumerate(words)]}
                align_doc = na.seal(na.build_alignment(
                    narration,
                    json.dumps(asr).encode()))
                self.alignment.write_text(
                    json.dumps(align_doc))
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
              'captions': str(self.captions),
              'alignment': str(self.alignment),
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
            self.assertEqual(doc['schema'], 2)
            self.assertEqual(
                {k: doc[k] for k in BINDING}, BINDING)
            for field in ('state_sha256', 'package_sha256',
                          'render_inputs_sha256',
                          'final_package_sha256',
                          'captions_sha256',
                          'alignment_sha256'):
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
             'render_inputs_sha256': None,
             'final_package_sha256': None,
             'captions_sha256': None,
             'alignment_sha256': None})
        self.assertEqual(len(doc['incomplete']), 13)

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

    def test_caption_pass_needs_verified_final_seal(self):
        # Tampered final_package artifact (caption hash
        # added after sealing, digest unchanged): FAIL,
        # never PASS from unverified bytes.
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            (Path(td) / 'final_package.txt').write_text(
                json.dumps({'captions': {
                    'file_sha256': 'd' * 64}}))
            doc = p.document()
            self.assertEqual(
                doc['verdicts']['upload.caption_binding'],
                'FAIL')
        # No final_package seal yet: INCOMPLETE even
        # though full_render exists — the tier-1 verdict
        # attests the final seal only.
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            record = json.loads(p.state.read_text())
            del record['stages']['final_package']
            record['state_sha256'] = E._seal(record)
            p.state.write_text(json.dumps(record))
            doc = p.document()
            self.assertEqual(
                doc['verdicts']['upload.caption_binding'],
                'INCOMPLETE')
            self.assertIsNone(
                doc['evidence']['final_package_sha256'])

    def test_one_state_snapshot_for_all_verdicts(self):
        # Review 11 major: stage verdicts, caption
        # verdict and both evidence hashes describe ONE
        # read of the state record — the file is read
        # exactly once and never re-loaded per verdict.
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            real_read = Path.read_bytes
            reads = []
            def counting_read(self):
                if self == p.state:
                    reads.append(1)
                return real_read(self)
            with mock.patch.object(
                    Path, 'read_bytes', counting_read), \
                    mock.patch.object(
                        E, 'load',
                        side_effect=AssertionError(
                            'state re-loaded per verdict')):
                doc = p.document()
            self.assertEqual(len(reads), 1)
            self.assertEqual(
                doc['evidence']['state_sha256'],
                _sha(p.state.read_bytes()))
            self.assertEqual(
                doc['verdicts']['upload.caption_binding'],
                'PASS')

    def test_absent_snapshot_stays_incomplete(self):
        # Review 12: the snapshot is taken once even
        # when the record is absent; a record appearing
        # right after must not flip the caption verdict
        # to PASS against a different record than the
        # stage verdicts judged.
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            missing = Path(td) / 'late-state.json'
            real_package = G._package_verdict
            def appear_then_package(path):
                # The record lands after the snapshot /
                # stage verdicts, before the caption
                # verdict — the exact review-12 race.
                missing.write_bytes(p.state.read_bytes())
                return real_package(path)
            with mock.patch.object(
                    G, '_package_verdict',
                    appear_then_package):
                verdicts, evidence = G.gating_verdicts(
                    state=str(missing), episode=18)
            self.assertEqual(
                verdicts['upload.caption_binding'][0],
                'INCOMPLETE')
            self.assertEqual(
                verdicts['stage.record_integrity'][0],
                'INCOMPLETE')
            self.assertIsNone(evidence['state_sha256'])
            self.assertIsNone(
                evidence['final_package_sha256'])

    def test_duplicate_caption_key_fails(self):
        # Review 12: duplicate JSON keys in the sealed
        # final_package refuse before the caption
        # conflict check — last-value-wins must not
        # hide a second binding.
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            dup = ('{"captions": {"file_sha256": "'
                   + 'c' * 64 + '"}, "captions": '
                   '{"file_sha256": "' + 'd' * 64
                   + '"}}').encode()
            (Path(td) / 'final_package.txt').write_bytes(dup)
            record = json.loads(p.state.read_text())
            record['stages']['final_package']['sha256'] = \
                _sha(dup)
            record['state_sha256'] = E._seal(record)
            p.state.write_text(json.dumps(record))
            doc = p.document()
            self.assertEqual(
                doc['verdicts']['upload.caption_binding'],
                'FAIL')

    def test_caption_pass_needs_caption_bytes(self):
        # Review 13: a bound hash alone never PASSes —
        # without the caption file and sealed alignment
        # the verdict is INCOMPLETE, and caption bytes
        # that are not the bound bytes FAIL.
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            doc = p.document(captions=None,
                             alignment=None)
            self.assertEqual(
                doc['verdicts']['upload.caption_binding'],
                'INCOMPLETE')
            self.assertIsNone(
                doc['evidence']['captions_sha256'])
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            swapped = Path(td) / 'swapped.srt'
            swapped.write_bytes(
                b'1\n00:00:00,000 --> 00:00:02,500\n'
                b'The bank opened its doors.\n')
            doc = p.document(captions=str(swapped))
            self.assertEqual(
                doc['verdicts']['upload.caption_binding'],
                'FAIL')
        # Bound bytes whose SRT does not validate
        # against the sealed alignment FAIL too: seal
        # a desynced SRT's hash into final_package.
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            desynced = (
                b'1\n00:00:05,000 --> 00:00:07,500\n'
                b'The bank closed its doors.\n')
            p.captions.write_bytes(desynced)
            final = json.dumps({'captions': {
                'file_sha256': _sha(desynced)}}).encode()
            (Path(td) / 'final_package.txt') \
                .write_bytes(final)
            record = json.loads(p.state.read_text())
            record['stages']['final_package']['sha256'] \
                = _sha(final)
            record['state_sha256'] = E._seal(record)
            p.state.write_text(json.dumps(record))
            doc = p.document()
            self.assertEqual(
                doc['verdicts']['upload.caption_binding'],
                'FAIL')

    def test_caption_artifact_outside_packet_fails(self):
        # Review 13: the sealed final_package artifact
        # name is validated packet-relative before any
        # bytes are read — an escaping name FAILs even
        # when the outside bytes hash to the bound
        # digest and bind a caption hash.
        with tempfile.TemporaryDirectory() as td:
            p = Packet(td)
            outside = Path(td).parent / \
                f'outside-final-{os.getpid()}.json'
            doc_bytes = json.dumps({'captions': {
                'file_sha256': _sha(
                    p.captions.read_bytes())}}).encode()
            outside.write_bytes(doc_bytes)
            try:
                record = json.loads(p.state.read_text())
                entry = record['stages']['final_package']
                entry['artifact'] = '../' + outside.name
                entry['sha256'] = _sha(doc_bytes)
                record['state_sha256'] = E._seal(record)
                p.state.write_text(json.dumps(record))
                doc = p.document()
                self.assertEqual(
                    doc['verdicts']
                    ['upload.caption_binding'], 'FAIL')
            finally:
                outside.unlink()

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
                    'plan_frames': 100,
                    'audio_master_sha256': _sha(
                        b'audio bytes')}}
            rp = root / 'release.json'
            rp.write_text(json.dumps(release))
            generic, conversion, sections = {}, {}, {}
            for rid, entry in lc.CHECK_REGISTRY.items():
                if entry['role'] in ('core', 'subordinate',
                                     'precondition') \
                        or entry.get('disposition') \
                        == 'carve_out' \
                        or (entry['blocks_today']
                            and not entry.get(
                                'disposition')):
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
                 'schema': 1, 'verdicts': conversion,
                 'findings': [], 'incomplete': [],
                 'unmapped': []}))

            def runner(snapshot, plan_frames,
                       audio_master=None, spec=None):
                return {'verdicts': {
                            rid: 'PASS'
                            for rid in rc.FINAL_GATES_IDS},
                        'exit_code': 0,
                        'file_sha256': film_sha, 'output': ''}
            # Review 12: the expected digest is hashed
            # independently from the fixture artifact,
            # never sourced from the producer's own
            # evidence (self-judging proves nothing).
            expected_final_sha = _sha(
                (root / 'final_package.txt').read_bytes())
            self.assertEqual(
                doc['evidence']['final_package_sha256'],
                expected_final_sha)
            crp = root / 'check-render.json'
            crp.write_text(json.dumps(
                {**BINDING, 'tool': 'check_render',
                 'sections': sections}))
            result = rc.release_check(
                rp, film, [gating, gp, cp, crp], 100,
                audio_master=str(audio),
                final_gates_runner=runner,
                final_package_sha256=expected_final_sha,
                _allow_uncommitted_for_tests=True)
            self.assertTrue(result['ok'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
