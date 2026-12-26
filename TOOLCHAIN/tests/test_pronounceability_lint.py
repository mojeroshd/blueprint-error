"""Programme item (d): the pronounceability lint —
advisory pre-lock findings over narration text, grounded
in E14's measured garble loci, with E12 as the word-form
control. Pre-lock the lint never fails a text: exit 0
means it ran; the findings are the recorded rewrites.
Pre-dispatch (Phase 2 section 5) the high-severity
classes block: --pre-dispatch exits 1 on them."""
import json, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'),
                str(ROOT / 'SYSTEM/scripts/python')]
import pronounceability_lint as L

FIX = ROOT / 'tests/fixtures/progd'

MANIFEST = {'figures': [
    {'exact': '$62,315,400', 'claim': 'C11', 'key': True,
     'spoken': 'sixty-two million dollars'},
    {'exact': '168,674,682.53', 'claim': 'C17',
     'key': False, 'spoken': 'more than 168 million '
                             'ounces'},
    {'exact': '$100,000,000', 'claim': 'C13', 'key': False,
     'quoted': True, 'spoken': 'one hundred million '
                               'dollars'}]}


def rules(report):
    return [(f['rule'], f['figure'])
            for f in report['findings']]


class LintShapes(unittest.TestCase):
    def test_long_digit_and_decimal_tail_flagged(self):
        text = ('## Exhibit\n\nThe Treasury bought '
                '168,674,682.53 fine ounces of silver and '
                'owed $83,042,347 in liabilities. It held '
                '158 banks\' worth of paper and 18.4 in '
                'every 100 workers idle.')
        r = L.lint_text(text)
        got = rules(r)
        self.assertIn(('long-digit-string',
                       '168,674,682.53'), got)
        self.assertIn(('decimal-tail',
                       '168,674,682.53'), got)
        self.assertIn(('long-digit-string',
                       '$83,042,347'), got)
        # small counts and word-friendly decimals are
        # not figure loci (E14's counts never garbled)
        self.assertNotIn(('long-digit-string', '18.4'),
                         got)
        self.assertEqual(r['figures_found'], 3)

    def test_season_year_phrase_flagged(self):
        text = ('## Break\n\nIn the summer of 1893 it '
                'had a fund and a custom.')
        r = L.lint_text(text)
        self.assertIn(('season-year-phrase',
                       'In the summer of 1893'), rules(r))

    def test_figure_cluster_flagged(self):
        text = ('## Ledger\n\nIt paid $62,315,400 and '
                '$41,340,181 and $1,534,516.72 in one '
                'settlement.')
        r = L.lint_text(text)
        self.assertIn('figure-cluster',
                      [f['rule'] for f in r['findings']])

    def test_word_form_text_is_clean(self):
        text = ('## Machine\n\nThe Treasury bought more '
                'than 168 million ounces of silver. In '
                'the summer of eighteen ninety-three the '
                'fund fell.')
        r = L.lint_text(text)
        self.assertEqual(r['findings'], [])


class LintMarking(unittest.TestCase):
    TEXT = ('## Exhibit\n\nThe syndicate took '
            '$62,315,400 of bonds. The Treasury bought '
            '168,674,682.53 fine ounces. Cleveland had '
            'written: "$100,000,000 has been regarded '
            'as an adequate amount." The reserve was '
            '$41,340,181.')

    def test_key_nonkey_quoted_unmarked(self):
        r = L.lint_text(self.TEXT, MANIFEST)
        got = rules(r)
        self.assertIn(('key-figure-full-read',
                       '$62,315,400'), got)
        self.assertIn(('rounding-not-applied',
                       '168,674,682.53'), got)
        # the quoted figure is noted at low severity,
        # never called for a rewrite at high severity
        quoted = [f for f in r['findings']
                  if f['figure'] == '$100,000,000'
                  and f['rule'] == 'rounding-not-applied']
        self.assertEqual(len(quoted), 1)
        self.assertEqual(quoted[0]['severity'], 'low')
        self.assertIn(('unmarked-figure',
                       '$41,340,181'), got)
        # a key figure draws no generic rewrite advice
        self.assertNotIn(('rounding-not-applied',
                          '$62,315,400'), got)
        self.assertNotIn(('long-digit-string',
                          '$62,315,400'), got)

    def test_spoken_form_missing_and_stale_key(self):
        manifest = {'figures': [
            {'exact': '$99,000,111', 'claim': 'C9',
             'key': False, 'spoken': 'about 99 million '
                                     'dollars'},
            {'exact': '$77,000,222', 'claim': 'C8',
             'key': True, 'spoken': 'seventy-seven '
                                    'million dollars'}]}
        r = L.lint_text('## Exhibit\n\nNo figures here.',
                        manifest)
        got = rules(r)
        self.assertIn(('spoken-form-missing',
                       '$99,000,111'), got)
        self.assertIn(('stale-marking', '$77,000,222'),
                      got)

    def test_rounding_declared_not_applied(self):
        manifest = {'figures': [
            {'exact': '168,674,682.53', 'claim': 'C17',
             'key': False,
             'spoken': '168,674,682.53 ounces'}]}
        r = L.lint_text('## Machine\n\nNothing numeric.',
                        manifest)
        self.assertIn(('rounding-declared-not-applied',
                       '168,674,682.53'), rules(r))

    def test_applied_rounding_is_quiet(self):
        manifest = {'figures': [
            {'exact': '168,674,682.53', 'claim': 'C17',
             'key': False,
             'spoken': 'more than 168 million ounces'}]}
        r = L.lint_text(
            '## Machine\n\nIt bought more than 168 '
            'million ounces of silver.', manifest)
        self.assertEqual(r['findings'], [])


class LintCli(unittest.TestCase):
    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'n.md'
            p.write_text('## Exhibit\n\nIt owed '
                         '$83,042,347 in liabilities.')
            # findings exist; the lint still exits 0 —
            # advisory, never a failure of the text
            self.assertEqual(
                L.main(['--narration', str(p)]), 0)
            self.assertEqual(
                L.main(['--narration',
                        str(Path(td) / 'absent.md')]), 2)
            bad = Path(td) / 'bad.json'
            bad.write_text('{"figures": [{"exact": 1}]}')
            self.assertEqual(
                L.main(['--narration', str(p),
                        '--figures', str(bad)]), 2)


class LintPreDispatch(unittest.TestCase):
    """Phase 2 section 5: season-year-phrase, 7+ digit
    strings and decimal tails are the high-severity
    classes, and they block a TTS dispatch."""

    def test_seven_digit_figure_is_high_severity(self):
        r = L.lint_text('## Exhibit\n\nIt owed $8,304,234.')
        sev = {f['rule']: f['severity'] for f in r['findings']}
        self.assertEqual(sev['long-digit-string'], 'high')
        self.assertEqual(len(L.blocking_findings(r)), 1)

    def test_key_figure_never_blocks(self):
        _r, blocking = L.pre_dispatch_check(
            'The syndicate took $62,315,400 of bonds.', MANIFEST)
        self.assertEqual(blocking, [])

    def test_low_and_medium_findings_never_block(self):
        r = L.lint_text('## Ledger\n\nIt paid 1.5 and 2.5 and '
                        '3.5 in one go.')
        self.assertIn('figure-cluster',
                      [f['rule'] for f in r['findings']])
        self.assertEqual(L.blocking_findings(r), [])

    def test_cli_pre_dispatch_exit_codes(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'n.md'
            p.write_text('## Break\n\nIn the summer of 1893 it fell.')
            self.assertEqual(L.main(['--narration', str(p)]), 0)
            self.assertEqual(
                L.main(['--narration', str(p), '--pre-dispatch']), 1)
            p.write_text('## Break\n\nIn the summer of eighteen '
                         'ninety-three it fell.')
            self.assertEqual(
                L.main(['--narration', str(p), '--pre-dispatch']), 0)


class E14Proof(unittest.TestCase):
    """The lint over E14's actual locked text + the
    manifest the episode would have declared: every
    locus that actually garbled across the 13 takes is
    flagged, and the marking covers every figure."""

    @classmethod
    def setUpClass(cls):
        cls.text = (FIX / 'e14-narration.md').read_text()
        cls.manifest = L.load_manifest(
            FIX / 'e14-spoken-figures.json')
        cls.report = L.lint_text(cls.text, cls.manifest)
        cls.got = rules(cls.report)

    def test_all_six_measured_loci_flagged(self):
        got = self.got
        # the silver total (main, r1, r3, r7, r8, r10)
        self.assertIn(('long-digit-string',
                       '168,674,682.53'), got)
        self.assertIn(('decimal-tail',
                       '168,674,682.53'), got)
        # the July 1894 reserve (r1)
        self.assertIn(('long-digit-string',
                       '$64,873,024.06'), got)
        self.assertIn(('decimal-tail',
                       '$64,873,024.06'), got)
        # the liabilities (r2, r6, r8, r9)
        self.assertIn(('long-digit-string',
                       '$83,042,347'), got)
        # the February bonds (r4, r10)
        self.assertIn(('long-digit-string',
                       '$58,633,295.71'), got)
        self.assertIn(('decimal-tail',
                       '$58,633,295.71'), got)
        # the key figure's dropped group (r11)
        self.assertIn(('key-figure-full-read',
                       '$62,315,400'), got)
        # the season-year flip (r3, r4, r5, r6, r9, r10)
        self.assertIn(('season-year-phrase',
                       'In the summer of 1893'), got)

    def test_every_garbled_figure_was_called_for_rewrite(self):
        for fig in ('168,674,682.53', '$64,873,024.06',
                    '$83,042,347', '$58,633,295.71'):
            self.assertIn(('rounding-not-applied', fig),
                          self.got)

    def test_marking_is_complete(self):
        self.assertEqual(self.report['figures_found'],
                         31)
        bad = [f for f in self.report['findings']
               if f['rule'] in ('unmarked-figure',
                                'stale-marking',
                                'spoken-form-missing',
                                'rounding-declared-not-'
                                'applied')]
        self.assertEqual(bad, [])

    def test_e12_control_is_clean(self):
        text = (FIX / 'e12-narration.md').read_text()
        r = L.lint_text(text)
        self.assertEqual(r['figures_found'], 0)
        self.assertEqual(r['findings'], [])


if __name__ == '__main__':
    unittest.main()
