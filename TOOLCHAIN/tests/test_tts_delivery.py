"""Phase 2 section 5, item 2: TTS delivery normalization and
the blocking pre-dispatch text door. The locked text keeps its
exact digits/spelling; only the request text is converted
(audioflow.spoken + AUDIO_ALIASES.json), quotation marks and
pause tags survive, and the pronounceability lint's
high-severity classes block before anything is journaled or
sent. A fake sender only — no provider is ever called."""
import hashlib, json, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'),
                str(ROOT / 'SYSTEM/scripts/python')]
import voice_dispatch as D
import pronounceability_lint as L
import front_text
from audioflow import spoken as S
from audioflow import workflow as W
from audioflow.core import Blocked
from phase1_audio_helpers import wav

LOCKED = ('He wrote, "We lost $4,200 in 1893." <short pause> '
          'Dr. Smith closed 12 banks.')


def spec(delivery, **extra):
    part = {'part': 1, 'delivery': delivery, 'chars': len(delivery),
            'words': len(delivery.split()), 'style': 'plain'}
    # Episode 1: the sealed single-part era (two parts from E2;
    # these fixtures exercise the text door, not the part plan).
    return {'episode': 1, 'model': 'gemini-synthetic',
            'voice': 'Synthetic', 'max_characters_per_request': 16000,
            'parts': [part], **extra}


class DeliveryText(unittest.TestCase):
    def test_numbers_and_aliases_spoken_quotes_and_pauses_kept(self):
        out = S.tts_delivery(LOCKED, S.channel_aliases())
        self.assertEqual(out['unknown'], [])
        self.assertEqual(
            out['text'],
            'He wrote, "We lost four thousand two hundred dollars in '
            'eighteen ninety-three." <short pause> Doctor Smith closed '
            'twelve banks.')
        self.assertIn('"', out['text'])
        self.assertIn('<short pause>', out['text'])

    def test_blueprint_error_domain_aliases_are_spoken(self):
        # Phase 2B: the channel's investigating agencies and
        # engineering units are read by their spoken forms; the
        # locked text keeps the written forms.
        locked = ('The NTSB and NASA blamed one O-ring at 1,000 psi; '
                  'the CSB, FAA and NIST agreed on the BOP and SRB.')
        out = S.tts_delivery(locked, S.channel_aliases())
        for spoken in ('N T S B', 'Nasa', 'O ring', 'P S I', 'C S B',
                       'F A A', 'Nist', 'B O P', 'S R B'):
            self.assertIn(spoken, out['text'])
        for written in ('NTSB', 'O-ring', 'psi', 'BOP'):
            self.assertNotIn(written, out['text'])
        self.assertEqual(out['unknown'], [])

    def test_unknown_form_is_reported_never_read(self):
        out = S.tts_delivery('Prices rose 1790-1795.', S.channel_aliases())
        self.assertEqual(len(out['unknown']), 1)
        self.assertTrue(out['unknown'][0]['original'].startswith('1790-1795'))
        self.assertNotIn('seventeen', out['text'])

    def test_project_alias_overrides_channel(self):
        aliases = S.channel_aliases(
            {'aliases': {'1790-1795': 'seventeen ninety to ninety-five'}})
        out = S.tts_delivery('Prices rose 1790-1795.', aliases)
        self.assertEqual(out['unknown'], [])
        self.assertIn('seventeen ninety to ninety-five', out['text'])


class DispatchDoor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)
        self.sent = []

    def fake(self, delivery, cfg, key):
        self.sent.append(delivery)
        return wav(1)

    def test_provider_receives_spoken_form_locked_text_kept(self):
        sp = spec(LOCKED)
        before = json.dumps(sp, sort_keys=True)
        D.dispatch(self.work, sp, 1, 'main', send=self.fake)
        self.assertEqual(json.dumps(sp, sort_keys=True), before)
        self.assertEqual(len(self.sent), 1)
        self.assertIn('four thousand two hundred dollars', self.sent[0])
        self.assertIn('"We lost', self.sent[0])
        self.assertIn('<short pause>', self.sent[0])
        self.assertNotIn('1893', self.sent[0])
        row = D.journal_rows(self.work)[0]
        self.assertEqual(row['status'], 'DISPATCH')
        self.assertEqual(row['locked_delivery_sha256'],
                         hashlib.sha256(LOCKED.encode()).hexdigest())
        self.assertEqual(row['delivery_sha256'],
                         hashlib.sha256(self.sent[0].encode()).hexdigest())
        self.assertNotEqual(row['locked_delivery_sha256'],
                            row['delivery_sha256'])
        self.assertEqual(row['normalization'], S.DELIVERY_VERSION)
        self.assertGreater(row['spoken_readings'], 0)

    def assertBlocked(self, delivery, rule, **extra):
        with self.assertRaises(D.DispatchRefused) as caught:
            D.dispatch(self.work, spec(delivery, **extra), 1, 'main',
                       send=self.fake)
        self.assertIn(rule, str(caught.exception))
        self.assertEqual(self.sent, [])
        self.assertEqual(D.journal_rows(self.work), [])

    def test_season_year_phrase_blocks_before_journal(self):
        self.assertBlocked('In the summer of 1893 the fund fell.',
                           'season-year-phrase')

    def test_seven_digit_string_blocks(self):
        self.assertBlocked('The bank owed $8,304,234 that week.',
                           'long-digit-string')

    def test_decimal_tail_blocks(self):
        self.assertBlocked('It bought 168,674,682.53 ounces.',
                           'decimal-tail')

    def test_dry_run_applies_the_same_door(self):
        with self.assertRaises(D.DispatchRefused):
            D.dispatch(self.work, spec('In the winter of 1907 it broke.'),
                       1, 'main', send=self.fake, dry_run=True)
        out = D.dispatch(self.work, spec(LOCKED), 1, 'main',
                         send=self.fake, dry_run=True)
        self.assertEqual(out['status'], 'DRY_RUN')
        self.assertEqual(self.sent, [])

    def test_declared_key_figure_passes_and_is_spoken_in_words(self):
        manifest = {'figures': [{'exact': '$62,315,400', 'claim': 'C11',
                                 'key': True,
                                 'spoken': 'sixty-two million dollars'}]}
        D.dispatch(self.work, spec('The syndicate took $62,315,400.',
                                   spoken_figures=manifest),
                   1, 'main', send=self.fake)
        self.assertIn('sixty-two million three hundred fifteen thousand '
                      'four hundred dollars', self.sent[0])

    def test_manifest_file_in_work_dir_is_read(self):
        (self.work / 'spoken-figures.json').write_text(json.dumps(
            {'figures': [{'exact': '$62,315,400', 'key': True,
                          'spoken': 'sixty-two million dollars'}]}))
        D.dispatch(self.work, spec('The syndicate took $62,315,400.'),
                   1, 'main', send=self.fake)
        self.assertEqual(len(self.sent), 1)

    def test_unresolved_form_refuses_until_aliased(self):
        self.assertBlocked('Prices rose 1790-1795.', 'unresolved spoken')
        (self.work / 'AUDIO_ALIASES.json').write_text(json.dumps(
            {'aliases': {'1790-1795': 'seventeen ninety to ninety-five'}}))
        D.dispatch(self.work, spec('Prices rose 1790-1795.'), 1, 'main',
                   send=self.fake)
        self.assertIn('seventeen ninety to ninety-five', self.sent[0])


class WorkflowDoor(unittest.TestCase):
    def test_workflow_delivery_text_normalizes_and_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            project = {'root': Path(td)}
            self.assertIn('eighteen ninety-three',
                          W.tts_delivery_text(project, 'It was 1893.'))
            with self.assertRaisesRegex(Blocked, 'season-year-phrase'):
                W.tts_delivery_text(project, 'In the fall of 1929 it broke.')
            with self.assertRaisesRegex(Blocked, 'Unresolved spoken'):
                W.tts_delivery_text(project, 'From 1790-1795.')
            (Path(td) / 'AUDIO_ALIASES.json').write_text(json.dumps(
                {'aliases': {'1790-1795': 'seventeen ninety to ninety-five'}}))
            self.assertIn('seventeen ninety to ninety-five',
                          W.tts_delivery_text(project, 'From 1790-1795.'))


class LintBlockingClasses(unittest.TestCase):
    def test_high_severity_classes_block_others_advise(self):
        text = ('## Exhibit\n\nIn the summer of 1893 it owed $8,304,234 '
                'and bought 168,674,682.53 ounces, $1,534,516 more.')
        _r, blocking = L.pre_dispatch_check(text)
        self.assertEqual({f['rule'] for f in blocking},
                         {'season-year-phrase', 'long-digit-string',
                          'decimal-tail'})
        self.assertNotIn('figure-cluster', {f['rule'] for f in blocking})
        self.assertTrue(all(f['severity'] == 'high' for f in blocking))
        _r, none = L.pre_dispatch_check('More than eight million dollars.')
        self.assertEqual(none, [])


class CleanKeepsPauseTags(unittest.TestCase):
    def test_pause_tags_survive_other_tags_stripped(self):
        got = front_text.clean('A <short pause> b <laugh> c [long pause] '
                               'd [sigh] e <Medium Pause> f <whispers> g.')
        self.assertEqual(got, 'A <short pause> b c <long pause> d e '
                              '<medium pause> f g.')

    def test_exact_digits_and_spelling_kept_in_locked_text(self):
        self.assertEqual(front_text.clean('It cost $4,200 in 1893.'),
                         'It cost $4,200 in 1893.')


if __name__ == '__main__':
    unittest.main()
