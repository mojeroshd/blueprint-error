"""Pronounceability lint for narration text (programme
item (d); whole-system synthesis §2d / §4, Option 1).

The two-part narration rule (one legacy whole take before E20) makes a digit-dense script a lottery:
E14 needed 13 whole takes for one clean master, and every
proven defect sat on the same few text shapes — a long
digit-form figure (the silver total 168,674,682.53 garbled
in five takes), a figure with a decimal tail read digit by
digit after the point (cents .53 heard as .25), and the
season-year phrase ("In the summer of 1893" flipped to
1894 in six of thirteen takes). E12 and E13, whose figures
run in word form in the spoken text, needed ZERO
regenerations on the same provider and the same rule. The
variable is the text, not the provider — so the fix is
text-side and lands BEFORE the first dispatch:

    python3 pronounceability_lint.py --narration FILE
        [--figures spoken-figures.json] [--report FILE]

At the Gate 2 -> Gate 3 boundary, before the text lock
seals, the lint ADVISES: its findings are recorded (the
--report JSON is the episode's artifact), exit 0 means the
lint ran, exit 2 means the lint itself could not run
(missing/malformed input). A finding is a named locus with
the rewrite it calls for; the author applies the rewrite to
the DRAFT and locks the speakable text.

PRE-DISPATCH IT BLOCKS (Phase 2 section 5): the three
high-severity text shapes E14 proved — season-year-phrase,
long-digit-string (a digit-form figure of 7+ digits) and
decimal-tail — are BLOCKING_RULES. voice_dispatch.py and
the AudioFlow synthesize() path run pre_dispatch_check() on
the text about to be sent and refuse the dispatch (nothing
journaled, no provider call) while any stands; the CLI's
--pre-dispatch flag exits 1 on them. A declared KEY figure
(spoken-figures manifest, key: true) is the deliberate
full-read locus and does not raise a long-digit-string /
decimal-tail finding, so it never blocks.

The rounding distinction (owner's spoken-figure rule,
synthesis §4 Option 1): the story's KEY figure is read in
full once; every other figure is spoken rounded while the
screen and the ledger keep the exact value. The episode
declares the distinction in a spoken-figures manifest
beside the narration claim map:

    {"figures": [{"exact": "$62,315,400", "claim": "C11",
                  "key": true,
                  "spoken": "sixty-two million, ..."},
                 {"exact": "168,674,682.53", "claim": "C17",
                  "key": false,
                  "spoken": "more than 168 million ounces"},
                 ...]}

`exact` is the figure as the ledger/screen carry it (and
as the draft text currently writes it); `spoken` is the
form the ear hears. A verbatim quotation's figure cannot
be rewritten (X5 discipline) — mark it "quoted": true and
the lint notes it instead of calling for a rewrite.

Finding classes (each grounded in the E14 journal):
  long-digit-string      a digit-form figure of 7+ digits
  decimal-tail           a long figure whose decimal tail
                         is read digit by digit (cents)
  season-year-phrase     "(in the) summer of YYYY" shape
  figure-cluster         3+ figure tokens in one sentence
  key-figure-full-read   a declared key figure standing in
                         digit form: the deliberate
                         full-read locus — pre-flight the
                         line before the full take
  rounding-not-applied   a non-key figure still standing
                         in digit-by-digit form in the
                         text: rewrite to the declared
                         spoken form before lock
  unmarked-figure        a figure token no manifest entry
                         covers (marking incomplete)
  spoken-form-missing    a non-key entry whose declared
                         spoken form is not in the text
                         either (rounding declared but
                         not findable)
  rounding-declared-not-applied
                         a non-key entry whose declared
                         spoken form itself carries the
                         exact digit string
  stale-marking          a manifest entry neither of
                         whose forms appears in the text
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

SCHEMA = 'pronounceability-lint/1'

# A figure token: a comma-grouped number (optionally with
# a decimal tail, optionally $-prefixed), a plain decimal,
# or a bare run of 7+ digits. Small counts (158 banks, 503
# suspensions) are not figure tokens — E14's journal shows
# they never garbled; the lottery lives in the long forms.
FIGURE_RE = re.compile(
    r"\$?\d{1,3}(?:,\d{3})+(?:\.\d+)?"
    r"|\$?\d+\.\d+"
    r"|\$?\d{7,}")

SEASON_YEAR_RE = re.compile(
    r"\b(?:in the )?(summer|spring|winter|autumn|fall)"
    r" of (\d{4})\b", re.IGNORECASE)

HEADING_RE = re.compile(r"^##\s+(.+?)\s*$", re.M)
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")

# The locked story format's eight sections (docs/
# STORY_FORMAT.md; X6) — the spoken body of a narration
# file is exactly these; production apparatus in the
# same file (word-count tables, notes) is not spoken.
STORY_SECTIONS = {'exhibit', 'question', 'rules',
                  'machine', 'warning', 'break', 'ledger',
                  'echo'}


def _section_name(heading):
    name = heading.strip().lower()
    if name.startswith('the '):
        name = name[4:]
    return name


def spoken_body(text):
    """The spoken body of a narration file. When the
    file carries the story format's sections, the body
    is exactly those sections (E12's narration.md keeps
    a word-count table before them — apparatus, not
    speech); otherwise, for the packet shape without
    story headings, everything from the first '## '
    heading on (the preamble is metadata); a plain
    delivery text is its own body."""
    parts = re.split(r"(?m)^(##\s+.+)$", text)
    # parts: [pre, heading, content, heading, content...]
    story = []
    for i in range(1, len(parts) - 1, 2):
        name = _section_name(parts[i][3:])
        if name in STORY_SECTIONS:
            story.append(parts[i] + parts[i + 1])
    if story:
        return '\n'.join(story)
    m = HEADING_RE.search(text)
    return text[m.start():] if m else text


def _digits(token):
    return sum(1 for ch in token if ch.isdigit())


def _fraction_digits(token):
    if '.' not in token:
        return 0
    return sum(1 for ch in token.rsplit('.', 1)[1]
               if ch.isdigit())


def _core(token):
    """The numeric core used for manifest matching:
    '$41,340,181' and '41340181' name the same figure."""
    return re.sub(r"[^0-9.]", "", token)


def digit_form(token):
    """Whether a figure token is written in a form a TTS
    engine reads digit by digit: 7+ digits, or a decimal
    tail of 2+ digits on a figure of 7+ digits total (the
    cents class). '18.4' is neither — it reads as words
    ('eighteen point four') and never garbled."""
    d = _digits(token)
    if d >= 7:
        return True
    return False


def decimal_tail(token):
    return _digits(token) >= 7 and _fraction_digits(token) >= 2


def sentences(body):
    """(section, sentence) pairs for the body's prose."""
    out = []
    section = None
    for chunk in body.split('\n\n'):
        chunk = chunk.strip()
        if not chunk:
            continue
        if chunk.startswith('## '):
            section = chunk[3:].strip()
            chunk = chunk[3 + len(section):].strip()
            if not chunk:
                continue
        flat = ' '.join(chunk.split())
        for sent in SENTENCE_SPLIT_RE.split(flat):
            sent = sent.strip()
            if sent:
                out.append((section, sent))
    return out


def extract_figures(body):
    """Every figure token in the body, with its sentence."""
    found = []
    for section, sent in sentences(body):
        for m in FIGURE_RE.finditer(sent):
            found.append({
                'text': m.group(),
                'core': _core(m.group()),
                'digits': _digits(m.group()),
                'section': section,
                'sentence': sent})
    return found


def _finding(rule, severity, figure, section, sentence,
             advice):
    return {'rule': rule, 'severity': severity,
            'figure': figure, 'section': section,
            'sentence': sentence, 'advice': advice}


def lint_text(text, manifest=None):
    """Lint one narration text. `manifest` is the parsed
    spoken-figures manifest ({'figures': [...]}) or None.
    Returns the report dict; findings are advice, never a
    verdict on the text."""
    body = spoken_body(text)
    figures = extract_figures(body)
    findings = []
    by_core = {}
    if manifest is not None:
        for e in manifest['figures']:
            by_core.setdefault(_core(e['exact']), e)
    # --- text-shape findings (no manifest needed) ---
    for fig in figures:
        entry = by_core.get(fig['core'])
        if entry is not None and entry.get('key'):
            # the declared key figure's digit form is
            # deliberate; the key-figure-full-read finding
            # below carries the locus — the generic
            # rewrite advice would be noise on it
            continue
        if digit_form(fig['text']):
            findings.append(_finding(
                'long-digit-string',
                # 7+ digits is the high-severity class
                # (Phase 2 section 5: blocking pre-dispatch)
                'high',
                fig['text'], fig['section'], fig['sentence'],
                'a digit-form figure of ' + str(fig['digits']) +
                ' digits is a measured TTS garble locus (E14); '
                'if this figure is not the story\'s key figure, '
                'rewrite it in rounded word form before lock — '
                'the exact value stays on screen and in the '
                'ledger'))
        if decimal_tail(fig['text']):
            findings.append(_finding(
                'decimal-tail',
                'high',
                fig['text'], fig['section'], fig['sentence'],
                'the decimal tail is read digit by digit and '
                'garbles independently of the integer part '
                '(E14: cents .53 heard as .25); a non-key '
                'figure loses the tail in speech — round it'))
    for section, sent in sentences(body):
        for m in SEASON_YEAR_RE.finditer(sent):
            findings.append(_finding(
                'season-year-phrase', 'high',
                m.group(), section, sent,
                'the season-of-year phrase is a measured flip '
                'locus (E14: "summer of 1893" heard as 1894 '
                'in six of thirteen takes); re-anchor the '
                'year in the sentence (repeat it in plain '
                'year form nearby, or restructure so the '
                'year is not carried by the season phrase '
                'alone) and pre-flight the line'))
        toks = FIGURE_RE.findall(sent)
        if len(toks) >= 3:
            findings.append(_finding(
                'figure-cluster', 'low',
                ', '.join(toks), section, sent,
                'three or more figure tokens in one sentence '
                'stack the garble risk on a single breath; '
                'consider splitting the sentence when the '
                'figures are rewritten'))
    # --- rounding-distinction findings (manifest) ---
    if manifest is not None:
        entries = manifest['figures']
        seen_cores = set()
        for fig in figures:
            entry = by_core.get(fig['core'])
            if entry is None:
                findings.append(_finding(
                    'unmarked-figure', 'medium',
                    fig['text'], fig['section'],
                    fig['sentence'],
                    'no spoken-figures manifest entry covers '
                    'this figure; mark every figure key or '
                    'non-key before lock so the rounding '
                    'distinction is complete'))
                continue
            seen_cores.add(fig['core'])
            if entry.get('key'):
                findings.append(_finding(
                    'key-figure-full-read', 'medium',
                    fig['text'], fig['section'],
                    fig['sentence'],
                    'the story\'s key figure, read in full '
                    'once — this is the deliberate full-read '
                    'locus and the highest-value line in the '
                    'script: run the 10-20 second '
                    'pronunciation pre-flight on it before '
                    'committing to the full take'))
            elif digit_form(fig['text']) or \
                    decimal_tail(fig['text']):
                if entry.get('quoted'):
                    findings.append(_finding(
                        'rounding-not-applied', 'low',
                        fig['text'], fig['section'],
                        fig['sentence'],
                        'a non-key figure in digit form, but '
                        'it stands inside a verbatim '
                        'quotation and cannot be rewritten '
                        '(X5); noted, not called for '
                        'rewrite — pre-flight the line'))
                else:
                    findings.append(_finding(
                        'rounding-not-applied', 'high'
                        if fig['digits'] >= 9 else 'medium',
                        fig['text'], fig['section'],
                        fig['sentence'],
                        'a NON-key figure still standing in '
                        'digit-by-digit form; rewrite it to '
                        'its declared spoken form ("' +
                        entry['spoken'] + '") before lock — '
                        'the exact value (' + entry['exact'] +
                        ', claim ' + str(entry.get('claim')) +
                        ') stays on screen and in the ledger'))
        flat = ' '.join(body.split()).lower()
        for e in entries:
            core = _core(e['exact'])
            spoken = ' '.join(str(e['spoken']).split()).lower()
            if core and core in _core(e['spoken']):
                findings.append(_finding(
                    'rounding-declared-not-applied', 'medium',
                    e['exact'], None, None,
                    'the declared spoken form itself '
                    'carries the exact digit string; a '
                    'rounding that keeps the digits is not '
                    'a rounding'))
            if core in seen_cores:
                continue
            if spoken and spoken in flat:
                continue  # rounded in text, as declared
            if e.get('key'):
                findings.append(_finding(
                    'stale-marking', 'low',
                    e['exact'], None, None,
                    'a declared KEY figure whose exact '
                    'form does not stand in the text; the '
                    'marking is stale or the figure was '
                    'cut — reconcile the manifest with '
                    'the text'))
            else:
                findings.append(_finding(
                    'spoken-form-missing', 'medium',
                    e['exact'], None, None,
                    'a non-key figure whose exact form is '
                    'not in the text, but whose declared '
                    'spoken form is not findable either; '
                    'the rounding must be the words the '
                    'narration actually speaks'))
    by_rule = {}
    for f in findings:
        by_rule[f['rule']] = by_rule.get(f['rule'], 0) + 1
    return {
        'schema': SCHEMA,
        'narration_sha256': hashlib.sha256(
            text.encode('utf-8')).hexdigest(),
        'figures_found': len(figures),
        'marking': ('declared' if manifest is not None
                    else 'absent — the rounding distinction '
                           'cannot be checked'),
        'findings': findings,
        'by_rule': by_rule}


# The high-severity classes that block a TTS dispatch
# (Phase 2 section 5). Every other finding stays advice.
BLOCKING_RULES = ('season-year-phrase', 'long-digit-string',
                  'decimal-tail')


def blocking_findings(report):
    """The report's findings that block a dispatch: a
    BLOCKING_RULES class at high severity."""
    return [f for f in report['findings']
            if f['rule'] in BLOCKING_RULES
            and f['severity'] == 'high']


def pre_dispatch_check(text, manifest=None):
    """Lint the exact text about to be dispatched to TTS.
    Returns (report, blocking): an empty `blocking` list
    means the dispatch may proceed."""
    report = lint_text(text, manifest)
    return report, blocking_findings(report)


def describe_blocking(blocking):
    return '; '.join(
        f"{f['rule']}: {f['figure']!r}" for f in blocking[:5]) + (
        f' (+{len(blocking) - 5} more)' if len(blocking) > 5
        else '')


def render_report(report):
    lines = ['pronounceability lint (' + report['schema'] +
             ') — findings are rewrites to make before lock; '
             'high-severity ' + '/'.join(BLOCKING_RULES) +
             ' findings block a TTS dispatch',
             'figures found: ' + str(report['figures_found']) +
             '; marking: ' + report['marking']]
    if not report['findings']:
        lines.append('no findings — the text carries no '
                     'measured garble locus')
    for f in report['findings']:
        lines.append(
            '- [' + f['severity'] + '] ' + f['rule'] + ': ' +
            f['figure'] +
            (' (' + f['section'] + ')' if f['section']
             else '') + ' — ' + f['advice'])
    return '\n'.join(lines)


def load_manifest(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    figs = data.get('figures') if isinstance(data, dict) \
        else None
    if not isinstance(figs, list):
        raise ValueError('the spoken-figures manifest must '
                         'be a JSON object with a "figures" '
                         'list')
    for e in figs:
        if not isinstance(e, dict) \
                or not isinstance(e.get('exact'), str) \
                or not isinstance(e.get('spoken'), str) \
                or not isinstance(e.get('key'), bool):
            raise ValueError('each manifest entry must '
                             'carry exact (string), spoken '
                             '(string) and key (boolean)')
    return data


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog='pronounceability_lint',
        description='Pronounceability lint for narration '
                    'text (programme item (d)). Exit 0 = the '
                    'lint ran; pre-lock findings are advice. '
                    'With --pre-dispatch, high-severity '
                    'blocking findings exit 1.')
    ap.add_argument('--narration', required=True,
                    help='the narration text (narration.md '
                         'or a plain delivery text)')
    ap.add_argument('--figures',
                    help='the spoken-figures manifest JSON '
                         '(the key/non-key rounding '
                         'distinction)')
    ap.add_argument('--report',
                    help='write the findings report JSON '
                         'here (the recorded artifact)')
    ap.add_argument('--pre-dispatch', action='store_true',
                    help='the TTS pre-dispatch form: exit 1 '
                         'when a blocking high-severity '
                         'finding (season-year-phrase, '
                         'long-digit-string, decimal-tail) '
                         'stands')
    a = ap.parse_args(argv)
    try:
        text = Path(a.narration).read_text(encoding='utf-8')
        manifest = load_manifest(a.figures) if a.figures \
            else None
    except (OSError, ValueError) as exc:
        print('LINT COULD NOT RUN: ' + str(exc))
        return 2
    report = lint_text(text, manifest)
    if a.report:
        Path(a.report).write_text(
            json.dumps(report, indent=1, ensure_ascii=False) +
            '\n', encoding='utf-8')
    print(render_report(report))
    if a.pre_dispatch:
        blocking = blocking_findings(report)
        if blocking:
            print('PRE-DISPATCH BLOCKED: ' +
                  describe_blocking(blocking))
            return 1
        print('PRE-DISPATCH CLEAR: no blocking finding')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
