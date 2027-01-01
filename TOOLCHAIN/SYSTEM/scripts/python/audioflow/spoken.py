"""Deterministic English spoken-form converter (no LLM, no guessing).

Used for BOTH the owner narration export and tolerant comparison, so the
script side and the heard side are normalized by the same code. Anything that
cannot be classified with a fixed rule is returned as `unknown` (never
silently read) and must be resolved once through AUDIO_ALIASES.json.
"""
from __future__ import annotations
import re, unicodedata

VERSION = 'spoken-en@1'
ONES = ['zero','one','two','three','four','five','six','seven','eight','nine','ten','eleven','twelve',
        'thirteen','fourteen','fifteen','sixteen','seventeen','eighteen','nineteen']
TENS = ['','','twenty','thirty','forty','fifty','sixty','seventy','eighty','ninety']
SCALES = [(10**12,'trillion'),(10**9,'billion'),(10**6,'million'),(1000,'thousand')]
ORD_EXC = {'one':'first','two':'second','three':'third','five':'fifth','eight':'eighth','nine':'ninth','twelve':'twelfth'}
CURRENCY = {'$':('dollar','dollars'),'€':('euro','euros'),'£':('pound','pounds'),'¥':('yen','yen')}
SCALE_WORDS = {'thousand':'thousand','million':'million','billion':'billion','trillion':'trillion',
               'k':'thousand','m':'million','mm':'million','b':'billion','bn':'billion','t':'trillion','tn':'trillion'}
MONTHS = 'January|February|March|April|May|June|July|August|September|October|November|December|Jan\\.|Feb\\.|Mar\\.|Apr\\.|Jun\\.|Jul\\.|Aug\\.|Sep\\.|Sept\\.|Oct\\.|Nov\\.|Dec\\.'
MONTH_FULL = {m[:3].lower():m for m in ['January','February','March','April','May','June','July','August','September','October','November','December']}
TAG = re.compile(r'<[^<>]{1,40}>')
NUMBER_KINDS = {'currency','percent','year','decade','ordinal','cardinal','decimal','date'}


def two(n):
    if n < 20: return ONES[n]
    t, o = divmod(n, 10)
    return TENS[t] + ('-' + ONES[o] if o else '')

def three(n):
    h, r = divmod(n, 100)
    parts = []
    if h: parts.append(ONES[h] + ' hundred')
    if r or not h: parts.append(two(r))
    return ' '.join(parts)

def cardinal(n: int) -> str:
    if n < 0: raise ValueError('negative')
    if n >= 10**15: raise ValueError('too large')
    if n < 1000: return three(n)
    parts = []
    for value, name in SCALES:
        if n >= value:
            q, n = divmod(n, value)
            parts.append(three(q) + ' ' + name)
    if n: parts.append(three(n))
    return ' '.join(parts)

def ordinal(n: int) -> str:
    words = cardinal(n)
    head, sep, last = words.rpartition(' ')
    if '-' in last:
        a, b = last.rsplit('-', 1); last = a + '-' + ORD_EXC.get(b, b + 'th')
    elif last in ORD_EXC: last = ORD_EXC[last]
    elif last.endswith('y'): last = last[:-1] + 'ieth'
    else: last = last + 'th'
    return (head + sep + last) if head else last

def year(n: int) -> str:
    if 2000 <= n <= 2009: return 'two thousand' + ('' if n == 2000 else ' ' + ONES[n - 2000])
    hi, lo = divmod(n, 100)
    if lo == 0: return two(hi) + ' hundred'
    return two(hi) + ' ' + ('oh ' + ONES[lo] if lo < 10 else two(lo))

def decimal(text: str) -> str:
    whole, _, frac = text.partition('.')
    return cardinal(int(whole.replace(',', '') or '0')) + ' point ' + ' '.join(ONES[int(d)] for d in frac)

def amount(int_text, frac_text):
    if frac_text: return decimal(int_text + '.' + frac_text)
    return cardinal(int(int_text.replace(',', '')))

def plural_s(n_words): return n_words.endswith('y') and n_words[:-1] + 'ies' or n_words + 's'

# Ordered rules: (kind, regex, function(match) -> spoken or None for unknown)
INT = r'(?:\d{1,3}(?:,\d{3})+|\d+)'

def _currency(m):
    sym, i, f, scale = m.group('sym'), m.group('int'), m.group('frac'), m.group('scale')
    one, many = CURRENCY[sym]
    if scale:
        return amount(i, f) + ' ' + SCALE_WORDS[scale.lower()] + ' ' + many
    if f is None:
        n = int(i.replace(',', ''))
        return cardinal(n) + ' ' + (one if n == 1 else many)
    if len(f) == 2 and sym == '$':
        n, c = int(i.replace(',', '')), int(f)
        out = cardinal(n) + ' ' + (one if n == 1 else many)
        return out + (' and ' + cardinal(c) + (' cent' if c == 1 else ' cents') if c else '')
    return None  # e.g. $4.5 without scale, €1.234: ambiguous reading

def _date(m):
    month = MONTH_FULL[m.group('mon')[:3].lower()]
    day = int(m.group('day'))
    if not 1 <= day <= 31: return None
    out = month + ' ' + ordinal(day)
    if m.group('yr'): out += (',' if ',' in m.group(0) else '') + ' ' + year(int(m.group('yr')))
    return out

def _cardinal(m):
    t = m.group(0)
    if len(t) > 1 and t[0] == '0' and ',' not in t: return None   # 007, 01: no guess
    return cardinal(int(t.replace(',', '')))

def _year(m):
    n = int(m.group(0))
    return year(n) if 1100 <= n <= 2099 else cardinal(n)

RULES = [
    ('unknown', re.compile(r'[+\-−]\s?[$€£¥]\s?\d|[$€£¥]\s?[+\-−]\d'), lambda m: None),  # signed money
    ('currency', re.compile(r'(?P<sym>[$€£¥])\s?(?P<int>' + INT + r')(?:\.(?P<frac>\d+))?(?:\s?(?P<scale>thousand|million|billion|trillion|bn|tn|mm|[kmbt])\b)?', re.I), _currency),
    ('date', re.compile(r'\b(?P<mon>' + MONTHS + r')\s(?P<day>\d{1,2})(?:st|nd|rd|th)?\b(?:,?\s(?P<yr>1[1-9]\d\d|20\d\d)\b)?'), _date),
    ('percent', re.compile(r'(?<![\w.])(?P<n>' + INT + r'(?:\.\d+)?)\s?(?:%|percent\b)'), lambda m: (decimal(m.group('n')) if '.' in m.group('n') else cardinal(int(m.group('n').replace(',', '')))) + ' percent'),
    ('decade', re.compile(r'(?<![\w.])(1[1-9]|20)(\d)0s\b'), lambda m: (two(int(m.group(1))) + ' ' + plural_s(TENS[int(m.group(2))]) if m.group(2) != '0' else (two(int(m.group(1))) + ' hundreds' if m.group(1) != '20' else 'two thousands'))),
    ('ordinal', re.compile(r'(?<![\w.])(\d+)(?:st|nd|rd|th)\b'), lambda m: ordinal(int(m.group(1)))),
    ('unknown', re.compile(r'(?<![\w.])\d[\d,.]*\s?[-–—/:x×]\s?\d[\d,.]*'), lambda m: None),   # ranges, ratios, times, fractions
    ('decimal', re.compile(r'(?<![\w.,])' + INT + r'\.\d+(?![\d.])'), lambda m: decimal(m.group(0).replace(',', ''))),
    ('cardinal', re.compile(r'(?<![\w.,])\d{1,3}(?:,\d{3})+(?![\d,]*\d)'), _cardinal),
    ('year', re.compile(r'(?<![\w.,$€£¥])\d{4}(?![\w.,]\d|\w)'), _year),
    ('cardinal', re.compile(r'(?<![\w.,])\d+(?![\w]|[.,]\d)'), _cardinal),
]

def suggest(text):
    """Suggested reading for an unknown form (never applied automatically)."""
    t = text.strip()
    m = re.fullmatch(r'(\d+)\s?[-–—]\s?(\d+)', t)
    if m:
        a, b = int(m[1]), int(m[2])
        f = year if all(1100 <= x <= 2099 for x in (a, b)) else cardinal
        return f(a) + ' to ' + f(b)
    m = re.fullmatch(r'(\d+)/(\d+)', t)
    if m: return cardinal(int(m[1])) + ' out of ' + cardinal(int(m[2]))
    m = re.fullmatch(r'(\d{1,2}):(\d{2})', t)
    if m: return cardinal(int(m[1])) + ('' if m[2] == '00' else ' ' + (('oh ' + ONES[int(m[2])]) if int(m[2]) < 10 else two(int(m[2]))))
    m = re.fullmatch(r'([$€£¥])(\d+)\.(\d+)', t)
    if m: return decimal(m[2] + '.' + m[3]) + ' ' + CURRENCY[m[1]][1]
    digits = re.sub(r'\d+', lambda x: cardinal(int(x.group(0))), t)
    return digits

def _alias_matches(text, aliases):
    out = []
    for key in sorted(aliases, key=len, reverse=True):
        for m in re.finditer(r'(?<!\w)' + re.escape(key) + r'(?!\w)', text, flags=re.I):
            out.append((m.start(), m.end(), aliases[key], 'alias'))
    return out

def convert(text, aliases=None):
    """Return {'pieces': [(spoken, start, end, kind)], 'spoken', 'readings', 'unknown'}.

    Pieces cover the whole input in order; non-number text passes through.
    """
    aliases = aliases or {}
    hits = _alias_matches(text, aliases)
    taken = []
    def free(a, b): return all(b <= x or a >= y for x, y, *_ in taken)
    for a, b, v, k in sorted(hits, key=lambda h: (h[0], -(h[1] - h[0]))):
        if free(a, b): taken.append((a, b, v, k))
    for kind, rx, fn in RULES:
        for m in rx.finditer(text):
            a, b = m.span()
            if not free(a, b): continue
            try: spoken = fn(m)
            except (ValueError, KeyError, IndexError): spoken = None
            taken.append((a, b, spoken, kind if spoken is not None else 'unknown'))
    taken.sort()
    pieces, readings, unknown, pos = [], [], [], 0
    for a, b, spoken, kind in taken:
        if a > pos: pieces.append((text[pos:a], pos, a, 'text'))
        original = text[a:b]
        if kind == 'unknown' or spoken is None:
            unknown.append({'original': original, 'start': a, 'end': b, 'suggested_reading': suggest(original)})
            pieces.append((original, a, b, 'unknown'))
        else:
            readings.append({'original': original, 'spoken': spoken, 'kind': kind, 'start': a, 'end': b})
            pieces.append((spoken, a, b, kind))
        pos = b
    if pos < len(text): pieces.append((text[pos:], pos, len(text), 'text'))
    # Residual digits inside passthrough text (e.g. "COVID-19", "W2", "3D") are unknown.
    final = []
    for p in pieces:
        if p[3] == 'text':
            for m in re.finditer(r'\S*\d\S*', p[0]):
                core = m.group(0).strip('.,;:!?()"\'')
                if not core: continue
                s = p[1] + m.start() + m.group(0).find(core)
                unknown.append({'original': core, 'start': s, 'end': s + len(core), 'suggested_reading': suggest(core)})
        final.append(p)
    unknown.sort(key=lambda u: u['start'])
    return {'pieces': final, 'spoken': ''.join(p[0] for p in final), 'readings': readings, 'unknown': unknown}

def _fold(s):
    s = unicodedata.normalize('NFKC', s).casefold()
    s = TAG.sub(' ', s)
    s = s.replace('&', ' and ')
    s = re.sub(r"['’`´]", '', s)              # apostrophes: don't -> dont
    s = re.sub(r'[-–—_/]', ' ', s)             # hyphens split compounds
    s = ''.join(c if (c.isalnum() or c.isspace()) else ' ' for c in s)
    return s.split()

def compare_tokens(text, aliases=None):
    """Normalized comparison tokens with source spans: [(token, start, end, kind)]."""
    aliases=dict(aliases or {})
    aliases.setdefault('WWI','World War I')
    for m in re.finditer(r'\b(?:a|one) hundred\b',text,re.I):aliases.setdefault(m[0],'one hundred')
    for m in re.finditer(r'\b(\d{1,2})[:.](\d{2})(?=\s+[ap]\.?m\.?)',text,re.I):
        if int(m[1])<=23 and int(m[2])<=59:aliases.setdefault(m[0],cardinal(int(m[1]))+' '+cardinal(int(m[2])))
    for m in re.finditer(r'\$0\.(\d{2})\b',text):aliases.setdefault(m[0],cardinal(int(m[1]))+' cents')
    out = []
    for spoken, a, b, kind in convert(text, aliases)['pieces']:
        if kind == 'text':
            for m in re.finditer(r'<[^<>]{1,40}>|\S+', spoken):
                if TAG.fullmatch(m.group(0)): continue
                for tok in _fold(m.group(0)):
                    out.append((tok, a + m.start(), a + m.end(), 'text'))
        else:
            for tok in _fold(spoken):
                out.append((tok, a, b, kind))
    return out

def load_aliases(*docs):
    """Merge alias documents in order (later overrides earlier)."""
    merged = {}
    for d in docs:
        if not d: continue
        table = d.get('aliases', d) if isinstance(d, dict) else {}
        for k, v in table.items():
            if k.startswith('_'): continue
            if not isinstance(k, str) or not k.strip() or not isinstance(v, str) or not v.strip():
                raise ValueError('AUDIO_ALIASES entries must map nonempty text to nonempty spoken text')
            merged[k] = v
    return merged

# Phase 2 section 5: the TTS delivery text. The locked script
# keeps its exact digits and spelling (it is the hash-bound
# record the claims, captions and word-sync read); only the
# text SENT to the TTS provider is converted, by the same
# deterministic rules and the same AUDIO_ALIASES.json the
# comparison side uses. Passthrough text is untouched, so
# quotation marks (inflection cues) and the allowlisted pause
# tags (<short pause>, <medium pause>, <long pause>) reach the
# provider exactly as written. A form no fixed rule or alias
# can read is returned in `unknown`; callers refuse to send
# it (never silently read) until AUDIO_ALIASES.json resolves
# it once.
DELIVERY_VERSION = VERSION + '+tts-delivery@2'

# Narration normalization before TTS (broadcast standard, owner order
# 2026-12-31). Runs on the delivery text only (the locked script keeps
# its exact form):
#   * a slash number pair "11/12" (a member or node label) is spoken as
#     its hyphen form "11-12" -> "eleven-twelve", never "eleven out of
#     twelve" or "eleven slash twelve"; a three-part date (3/15/2018)
#     and a simple fraction 1/2..1/9 are left to the fixed rules and
#     aliases;
#   * an ambiguous technical abbreviation is expanded from the
#     maintained table (AUDIO_ALIASES.json "abbreviations", a
#     case-sensitive whole token).
SLASH_PAIR = re.compile(r'(?<![\w/])(\d{1,3})/(\d{1,3})(?![\w/])')

def _slash_pair(m):
    a, b = int(m.group(1)), int(m.group(2))
    if a == 1 and 2 <= b <= 9 and len(m.group(2)) == 1:
        return m.group(0)   # 1/2 .. 1/9: a fraction, not a label
    return cardinal(a) + '-' + cardinal(b)

def normalize_narration(text, abbreviations=None):
    """(text, readings) — slash number pairs spoken as their hyphen
    label and table abbreviations expanded, in one left-to-right
    pass; each change is recorded as a reading."""
    readings = []
    def _pair(m):
        out = _slash_pair(m)
        if out != m.group(0):
            readings.append({'original': m.group(0), 'spoken': out, 'kind': 'slash-pair'})
        return out
    text = SLASH_PAIR.sub(_pair, text)
    for key in sorted(abbreviations or {}, key=len, reverse=True):
        rx = re.compile(r'(?<![\w/])' + re.escape(key) + (r'(?!\w)' if key[-1].isalnum() else ''))
        def _abbr(m, key=key):
            readings.append({'original': m.group(0), 'spoken': abbreviations[key], 'kind': 'abbreviation'})
            return abbreviations[key]
        text = rx.sub(_abbr, text)
    return text, readings

def channel_abbreviations(*extra_docs):
    """The maintained abbreviation table: the channel
    AUDIO_ALIASES.json "abbreviations", then each later document's."""
    import json
    from pathlib import Path
    path = (Path(__file__).resolve().parents[3] / 'config' / 'shared'
            / 'AUDIO_ALIASES.json')
    docs = [json.loads(path.read_text(encoding='utf-8'))] if path.is_file() else []
    table = {}
    for d in [*docs, *extra_docs]:
        for k, v in ((d or {}).get('abbreviations') or {}).items():
            if not isinstance(k, str) or not k.strip() or not isinstance(v, str) or not v.strip():
                raise ValueError('abbreviations entries must map nonempty text to nonempty spoken text')
            table[k] = v
    return table

def tts_delivery(text, aliases=None, abbreviations=None):
    """{'text', 'readings', 'unknown', 'version'} for one
    locked text: `text` is what the TTS provider receives.
    `abbreviations` defaults to the channel table."""
    if not isinstance(text, str):
        raise TypeError('TTS delivery text must be a string')
    if abbreviations is None:
        abbreviations = channel_abbreviations()
    text, pre = normalize_narration(text, abbreviations)
    result = convert(text, aliases)
    result['readings'] = pre + result['readings']
    return {'text': result['spoken'], 'readings': result['readings'],
            'unknown': result['unknown'], 'version': DELIVERY_VERSION}

def channel_aliases(*extra_docs):
    """The channel AUDIO_ALIASES.json (kit config) merged
    with any later documents (a project's own aliases win)."""
    import json
    from pathlib import Path
    path = (Path(__file__).resolve().parents[3] / 'config' / 'shared'
            / 'AUDIO_ALIASES.json')
    docs = [json.loads(path.read_text(encoding='utf-8'))] if path.is_file() else []
    return load_aliases(*docs, *extra_docs)
