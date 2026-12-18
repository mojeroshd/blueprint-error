"""Packaging blocking at the topic seal; previous
distribution advisory (owner decoupling 2026-12-18):
from Episode 21 the topic station refuses without
packaging, but missing previous-episode 48h
analytics never blocks topic/text_lock/narration.
The advisory record validator still refuses forged
records when one is produced. E20 grandfathered."""
import hashlib
import datetime
import os
from unittest.mock import patch
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'TOOLCHAIN/SYSTEM/scripts/python'))
import episode_state as E  # noqa: E402


def tick(packet, name, raw):
    if not isinstance(raw, bytes):
        raw = (json.dumps(raw) + '\n').encode()
    (packet / name).write_bytes(raw)
    return {'status': 'done', 'evidence': {
        'artifact': name,
        'sha256': hashlib.sha256(raw).hexdigest()}}


PACKAGING = (b'Query: greenbacks\nTitle: "What Were Greenbacks?"\n'
             b'Thumbnail: YouTube Thumbnail, towering greenback banknote close-up, gold coins falling, dramatic light\n'
             b'Hook: So who paid for the other '
             b'sixty-five dollars?\n')


def distribution(**over):
    doc = {'schema': 'timeledger.distribution-48h.v1',
           'previous_episode': 19,
           'measured_at': '2026-12-21',
           'metrics': {'impressions': 1000, 'ctr': 4.2,
                       'views': 42, 'subs': 1},
           'previous_published_at': '2026-12-19',
           'shorts': ['https://www.youtube.com/shorts/-WEq_lGPDq8'],
           'seeding': ['https://www.reddit.com/r/EconomicHistory/comments/1yg7kbk/x/']}
    doc.update(over)
    return doc


def sealed_ana(doc, video_id='V7eh9OKzb54', episode=None):
    ana = {'schema': 'timeledger.analytics-checkpoint.v2',
           'producer': 'scripts/analytics_checkpoint.py',
           'provenance': 'youtube_analytics_api+studio_read',
           'observed_at': doc['measured_at'],
           'episode': doc['previous_episode'] if episode is None else episode,
           'video_id': video_id, 'metrics': doc['metrics'],
           'queries': {'focus_video': {'status': 'ok'}}}
    ana['producer_record'] = {
        'tool': 'scripts/analytics_checkpoint.py', 'version': '1',
        'inputs': {'video_id': video_id, 'checkpoint_day': 2},
        'payload_sha256': hashlib.sha256(json.dumps(
            ana, sort_keys=True).encode()).hexdigest()}
    return json.dumps(ana).encode()

def dist_tick(packet, doc=None):
    doc = doc or distribution()
    ana = sealed_ana(doc)
    doc['analytics_sha256'] = hashlib.sha256(ana).hexdigest()
    seed = ('\n'.join(doc['seeding'])+'\n').encode()
    files=[]
    for name,raw in [('distribution-48h.json',(json.dumps(doc)+'\n').encode()),('analytics-48h.json',ana),('seeding-permalinks.txt',seed)]:
        (packet/name).write_bytes(raw)
        files.append({'artifact':name,'sha256':hashlib.sha256(raw).hexdigest()})
    return {'status':'done','evidence':files}

class TopicDistributionBlocking(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.packet = Path(self.temp.name)
        # Fixture clock/catalogue: E19 published 2026-12-19,
        # measured 2026-12-21 (the real seal moment for E21).
        cat = {'published': [{'n': 19, 'publish_date': '2026-12-19',
                              'video_id': 'V7eh9OKzb54'}],
               'scheduled': []}
        for target, value in (
                ('_series_catalogue', lambda: cat),
                ('_today_utc', lambda: datetime.date(2026, 12, 21))):
            patcher = patch.object(E, target, value)
            patcher.start(); self.addCleanup(patcher.stop)

    def errors(self, checklist, ep_num):
        entry = {'line_checklist': checklist}
        return E._line_checklist_errors(
            'topic', entry, base=self.packet,
            ep_num=ep_num, record={'episode': 'e%d-x' % ep_num,
                                   'stages': {}})

    def dist_problems(self, checklist, ep_num=21):
        tick_ = checklist['previous_distribution']
        ev = tick_['evidence']
        bindings = ev if isinstance(ev, list) else [ev]
        evidences = [(b['artifact'],
                      (self.packet / b['artifact']).read_bytes())
                     for b in bindings]
        return E._producer_problems(
            'previous_distribution', evidences, {}, None,
            ep_num, {})

    def legacy_ticks(self):
        # demand/catalogue ticks are judged by their own
        # validators; here only the new items' presence
        # matters, so waive-shaped placeholders are not
        # used — bind real files and filter errors to
        # the new items.
        return {}

    def new_item_errors(self, checklist, ep_num):
        return [e for e in self.errors(checklist, ep_num)
                if 'packaging' in e
                or 'previous_distribution' in e]

    def test_e21_topic_refuses_without_packaging_only(self):
        errs = self.new_item_errors({}, 21)
        self.assertTrue(any('packaging' in e and 'unticked' in e
                            for e in errs), errs)
        # Bad case (owner 2026-12-18): missing 48h
        # analytics must NOT block.
        self.assertFalse(any('previous_distribution' in e
                             for e in errs), errs)
        self.assertNotIn('previous_distribution',
                         E.line_items_for('topic', 22))
        self.assertIn('previous_distribution',
                      E.LINE_ADVISORY_ITEMS['topic'])

    def test_missing_analytics_does_not_block_topic(self):
        checklist = {'packaging': tick(
            self.packet, 'packaging.md', PACKAGING)}
        self.assertEqual(
            self.new_item_errors(checklist, 22), [])

    def test_legacy_distribution_tick_still_readable(self):
        checklist = {
            'packaging': tick(self.packet, 'packaging.md',
                              PACKAGING),
            'previous_distribution': dist_tick(self.packet)}
        self.assertEqual(
            self.new_item_errors(checklist, 21), [])

    def test_forged_advisory_tick_refuses_at_seal(self):
        # Validate-if-present (Opus finding): absence is
        # advisory, but a forged previous_distribution
        # tick in the checklist must refuse at the seal
        # path, not sail through unvalidated.
        doc = distribution(metrics={'impressions': 999999,
                                    'ctr': 99.0,
                                    'views': 999999,
                                    'subs': 9999})
        checklist = {
            'packaging': tick(self.packet, 'packaging.md',
                              PACKAGING),
            'previous_distribution': tick(
                self.packet, 'distribution-48h.json', doc)}
        errs = self.new_item_errors(checklist, 21)
        self.assertTrue(
            any('previous_distribution' in e for e in errs),
            errs)
        # Waived-shaped advisory tick also refuses: the
        # item cannot be waived, only omitted or proven.
        checklist['previous_distribution'] = {
            'status': 'waived', 'register': 'FAKE-ROW'}
        errs = self.new_item_errors(checklist, 21)
        self.assertTrue(
            any('previous_distribution' in e
                and 'cannot be waived' in e for e in errs),
            errs)

    def test_e20_grandfathered(self):
        self.assertEqual(
            E.line_items_for('topic', 20),
            ('demand_evidence', 'catalogue_updated'))
        errs = self.new_item_errors({}, 20)
        self.assertEqual(errs, [])

    def test_e21_full_new_items_pass(self):
        checklist = {
            'packaging': tick(self.packet, 'packaging.md',
                              PACKAGING),
            'previous_distribution': dist_tick(self.packet)}
        self.assertEqual(
            self.new_item_errors(checklist, 21), [])

    def test_self_waiver_refuses(self):
        doc = distribution(metrics=None)
        del doc['metrics'], doc['measured_at']
        doc['not_yet_48h_waiver'] = {
            'not_yet_48h': True, 'date': '2026-12-20',
            'reason': 'previous episode published '
                      'yesterday; 48h row not yet due'}
        errs = E._producer_problems('previous_distribution',[('distribution-48h.json',json.dumps(doc).encode())],{},None,21,{})
        self.assertTrue(any('self waiver' in e for e in errs),errs)

    def test_not_yet_published_waiver_refuses(self):
        # Deliberate-violation standing test: self-waivers
        # were deleted (merged main); a waiver naming a
        # scheduled, not-yet-published episode (the old E21
        # case: E20 scheduled 2026-12-22) must REFUSE —
        # record real 48h metrics of the most recent
        # published episode instead.
        doc = distribution(
            previous_published_at='2026-12-22')
        del doc['metrics'], doc['measured_at']
        doc['not_yet_48h_waiver'] = {
            'not_yet_48h': True, 'date': '2026-12-12',
            'reason': 'previous episode scheduled '
                      '2026-12-22, not yet published'}
        checklist = {
            'packaging': tick(self.packet, 'packaging.md',
                              PACKAGING),
            'previous_distribution': tick(
                self.packet, 'distribution-48h.json', doc)}
        errs = self.dist_problems(checklist)
        self.assertTrue(any('self waiver' in e for e in errs),
                        errs)
        doc['not_yet_48h_waiver']['date'] = '2026-11-01'
        errs = E._producer_problems(
            'previous_distribution',
            [('distribution-48h.json',
              json.dumps(doc).encode())], {}, None, 21, {})
        self.assertTrue(any('self waiver' in e for e in errs),
                        errs)

    def test_missing_metrics_and_waiver_refuses(self):
        doc = distribution()
        del doc['metrics']
        errs = E._producer_problems(
            'previous_distribution',
            [('distribution-48h.json',
              json.dumps(doc).encode())], {}, None, 21, {})
        self.assertTrue(any('metrics required' in e
                            for e in errs), errs)

    def test_missing_shorts_or_seeding_refuses(self):
        for key in ('shorts', 'seeding'):
            doc = distribution(**{key: []})
            errs = E._producer_problems(
                'previous_distribution',
                [('distribution-48h.json',
                  json.dumps(doc).encode())], {}, None, 21, {})
            self.assertTrue(any(key in e for e in errs),
                            (key, errs))

    def test_wrong_previous_episode_refuses(self):
        doc = distribution(previous_episode=18)
        errs = E._producer_problems(
            'previous_distribution',
            [('distribution-48h.json',
              json.dumps(doc).encode())], {}, None, 21, {})
        self.assertTrue(any('most recent' in e
                            for e in errs), errs)

    def test_packaging_shell_refuses(self):
        errs = E._producer_problems(
            'packaging',
            [('packaging.md', b'Title: X\n')], {}, None, 21, {})
        self.assertTrue(any('Thumbnail' in e for e in errs),
                        errs)
        self.assertTrue(any('Hook' in e for e in errs), errs)

    def test_bypasses_refuse(self):
        cases = [
            distribution(measured_at='not-a-date'),
            distribution(metrics={'impressions': 1, 'ctr': 101, 'views': 1, 'subs': 0}),
            distribution(metrics={'impressions': float('inf'), 'ctr': 1, 'views': 1, 'subs': 0}),
            distribution(shorts=['free text']),
            distribution(seeding=['reddit']),
            distribution(measured_at='2026-12-20'),
        ]
        for doc in cases:
            errs = E._producer_problems('previous_distribution', [('distribution-48h.json', json.dumps(doc).encode())], {}, None, 21, {})
            self.assertTrue(errs, doc)
        doc = distribution(metrics=None)
        del doc['metrics'], doc['measured_at']
        doc['not_yet_48h_waiver'] = {'not_yet_48h': True, 'date': '2026-12-25', 'reason': 'too late for a waiver row'}
        errs = E._producer_problems('previous_distribution', [('distribution-48h.json', json.dumps(doc).encode())], {}, None, 21, {})
        self.assertTrue(any('self waiver' in e for e in errs), errs)
        errs = E._producer_problems('packaging', [('packaging.md', b'Title: Short\nThumbnail: YouTube Thumbnail x\nHook: So who paid for the other sixty-five dollars?\n')], {}, None, 21, {})
        self.assertTrue(any('Title' in e for e in errs), errs)
        self.assertTrue(any('Thumbnail' in e for e in errs), errs)
        self.assertFalse(E._is_source_locator('https://en.wikipedia.org/'))
        self.assertTrue(E._is_source_locator('https://en.wikipedia.org/wiki/Greenback'))
        self.assertTrue(E._line_checklist_errors('topic', {'line_checklist': {}}, base=self.packet, ep_num=None, record={}, record_path='docs/ledger/task/volcker/episode-state.json'))

    def test_catalogue_binding_refuses(self):
        # Fabricated publish date / wrong analytics video refuse
        for over in ({'previous_published_at': '2026-12-10'},):
            checklist = {'packaging': tick(self.packet, 'packaging.md', PACKAGING),
                         'previous_distribution': dist_tick(self.packet, distribution(**over))}
            self.assertTrue(any('catalogue' in e for e in self.dist_problems(checklist)), over)
        doc = distribution(); ana = sealed_ana(doc, video_id='9NvsTbzycdQ', episode=19)
        doc['analytics_sha256'] = hashlib.sha256(ana).hexdigest()
        seed = ('\n'.join(doc['seeding'])+'\n').encode(); files=[]
        for name,raw in [('distribution-48h.json',(json.dumps(doc)+'\n').encode()),('analytics-48h.json',ana),('seeding-permalinks.txt',seed)]:
            (self.packet/name).write_bytes(raw); files.append({'artifact':name,'sha256':hashlib.sha256(raw).hexdigest()})
        checklist = {'packaging': tick(self.packet, 'packaging.md', PACKAGING),
                     'previous_distribution': {'status':'done','evidence':files}}
        self.assertTrue(any('video_id' in e for e in self.dist_problems(checklist)))
    def test_packaging_query_vs_brief_refuses(self):
        errs = E._producer_problems('packaging', [('packaging.md', PACKAGING)],
            {'demand_evidence': {'query': 'petrodollar'}}, None, 21, {})
        self.assertTrue(any('topic brief' in e for e in errs), errs)
    def test_scheduled_previous_and_future_measured_refuse(self):
        # E19 only scheduled in catalogue -> no 48h metrics exist
        with patch.object(E, '_series_catalogue', lambda: {
                'published': [], 'scheduled': [
                    {'n': 19, 'publish_date': '2026-12-19',
                     'video_id': 'V7eh9OKzb54'}]}):
            checklist = {'packaging': tick(self.packet, 'packaging.md', PACKAGING),
                         'previous_distribution': dist_tick(self.packet)}
            self.assertTrue(any('not published' in e for e in self.dist_problems(checklist)))
        # measured_at in the future refuses
        with patch.object(E, '_today_utc', lambda: datetime.date(2026, 12, 12)):
            checklist = {'packaging': tick(self.packet, 'packaging.md', PACKAGING),
                         'previous_distribution': dist_tick(self.packet)}
            self.assertTrue(any('future' in e for e in self.dist_problems(checklist)))
    def test_self_authored_analytics_refuses(self):
        doc = distribution()
        ana = json.dumps({'episode': 19, 'video_id': 'V7eh9OKzb54', 'metrics': doc['metrics']}).encode()
        doc['analytics_sha256'] = hashlib.sha256(ana).hexdigest()
        seed = ('\n'.join(doc['seeding'])+'\n').encode(); files=[]
        for name,raw in [('distribution-48h.json',(json.dumps(doc)+'\n').encode()),('analytics-48h.json',ana),('seeding-permalinks.txt',seed)]:
            (self.packet/name).write_bytes(raw); files.append({'artifact':name,'sha256':hashlib.sha256(raw).hexdigest()})
        checklist = {'packaging': tick(self.packet, 'packaging.md', PACKAGING),
                     'previous_distribution': {'status':'done','evidence':files}}
        self.assertTrue(any('producer record' in e for e in self.dist_problems(checklist)))
    def test_buffered_schedule_does_not_deadlock(self):
        # Audit 2026-12-13: E17-E20 scheduled, E16 latest
        # published; E21 topic must accept E16's 48h row,
        # not demand unpublished E19.
        cat = {'published': [{'n': 16, 'publish_date': '2026-12-12',
                              'video_id': 'RkHlOVcKutA'}],
               'scheduled': [{'n': n} for n in (17, 18, 19, 20)]}
        doc = distribution(previous_episode=16,
                           measured_at='2026-12-14',
                           previous_published_at='2026-12-12',
                           shorts=['https://www.youtube.com/shorts/dJpSDRZwaoI'])
        # registry lookup is real-file; stub by episode check
        # only via errors not naming previous_episode anchor
        with patch.object(E, '_series_catalogue', lambda: cat), \
                patch.object(E, '_today_utc',
                             lambda: datetime.date(2026, 12, 14)):
            ana = sealed_ana(doc, video_id='RkHlOVcKutA')
            doc['analytics_sha256'] = hashlib.sha256(ana).hexdigest()
            seed = ('\n'.join(doc['seeding']) + '\n').encode()
            files = []
            for name, raw in [('distribution-48h.json', (json.dumps(doc) + '\n').encode()),
                              ('analytics-48h.json', ana),
                              ('seeding-permalinks.txt', seed)]:
                (self.packet / name).write_bytes(raw)
                files.append({'artifact': name,
                              'sha256': hashlib.sha256(raw).hexdigest()})
            checklist = {'packaging': tick(self.packet, 'packaging.md', PACKAGING),
                         'previous_distribution': {'status': 'done', 'evidence': files}}
            errs = self.dist_problems(checklist)
            self.assertFalse(any('most recent' in e for e in errs), errs)
            self.assertFalse(any('producer record' in e for e in errs), errs)
    def test_forged_provenance_string_refuses(self):
        doc = distribution()
        ana = json.dumps({'schema': 'timeledger.analytics-checkpoint.v2',
                          'producer': 'scripts/analytics_checkpoint.py',
                          'provenance': 'hand-typed-fake',
                          'observed_at': doc['measured_at'], 'episode': 19,
                          'video_id': 'V7eh9OKzb54',
                          'metrics': doc['metrics']}).encode()
        doc['analytics_sha256'] = hashlib.sha256(ana).hexdigest()
        seed = ('\n'.join(doc['seeding']) + '\n').encode(); files = []
        for name, raw in [('distribution-48h.json', (json.dumps(doc) + '\n').encode()),
                          ('analytics-48h.json', ana),
                          ('seeding-permalinks.txt', seed)]:
            (self.packet / name).write_bytes(raw)
            files.append({'artifact': name, 'sha256': hashlib.sha256(raw).hexdigest()})
        checklist = {'packaging': tick(self.packet, 'packaging.md', PACKAGING),
                     'previous_distribution': {'status': 'done', 'evidence': files}}
        self.assertTrue(any('producer record' in e
                            for e in self.dist_problems(checklist)))
    def test_register_override_without_sentinel_ignored(self):
        with patch.dict(os.environ, {E.REGISTER_ENV: '/tmp/fake-register.json'}):
            os.environ.pop(E.TEST_SENTINEL_ENV, None)
            self.assertNotEqual(str(E._register_path()), '/tmp/fake-register.json')


if __name__ == '__main__':
    unittest.main()
