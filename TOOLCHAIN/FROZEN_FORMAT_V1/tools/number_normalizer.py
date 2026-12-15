#!/usr/bin/env python3
"""FROZEN FORMAT — the shared number normalizer (v2.11, Class N).

ONE number grammar + ONE equivalence table + ONE consumption
order, consumed by word_sync_audit (same directory). Before
v2.11 each consumer kept a private copy: the former gemini_qc
(deleted, scatter-audit Batch B) parsed words to float values formatted
with `:g` (16,410,030 and 16,410,000 both rendered
`num<1.641e+07>` — item 17), folded word decimals only halfway
(items 18/19), SUMMED bare lists into single values (item 20),
and expanded every `'s` to "is" from a fixed subject list
(item 21); word_sync expanded digits to word forms from its own
tables, let a display "and" ride after ANY number word (item
22), and could not pair the bare decade forms or "1000s"
(item 24). The copies are deleted; this module is the grammar.

Canonical tokens are exact numeric VALUES (normalized
Decimal — the `:g` formatting is deleted from token
construction): "3.10" and "3.1" are the same value and fold.
A decade is a canonical token of its own (`dec<1970>`): the
surface forms "1970s", "'70s" and "the seventies" are one
decade, not a quantity. A phrase whose readings disagree
(year vs cardinal, quantity vs decade) stays an ambiguity
placeholder carrying its reading set; the consumer resolves
it jointly against the other side, exactly one shared reading
pins it, anything else surfaces — never a silent choice.

The grammar's rules (BUILD-BRIEF-v3 §1 row 8; CLASS-MAP-v2
Class N):

  * "point" fractions read as a digit SEQUENCE — each fraction
    word contributes its digit string (unit / "oh" -> one
    digit, tens / teen word -> two digits, digit token -> its
    digits): "twenty five" after "point" is .25, "ten" is
    .10 (== .1), "oh five" is .05. A leading "point" starts a
    0.x number ("point five" = 0.5).
  * "and" joins ONLY inside a number, after a hundred/scale
    word ("two hundred and fifty" = 250; "one thousand and
    five" = 1005). A bare "and" between two small numbers is
    a list boundary, never a sum: lists parse as SEQUENCES of
    values, in both tools.
  * Bare consecutive units are not one phrase ("one two" is
    the sequence 1, 2 — not 3, and not 12).
  * `'s` expands by following-word context: participle
    evidence -> "has"; progressive / adjectival / determiner
    evidence or a question-word stem -> "is"; a non-pronoun
    stem before a noun -> possessive (no expansion);
    otherwise UNDECIDABLE — the token stays unexpanded and a
    minor is recorded. Both readings are never admitted.
  * Consuming a form never eats the next token: "1000s of
    people" keeps "of" as its own token; "1000s" generates
    "thousands" as well as the decade forms.
  * Residual spoken forms stay OUT of the grammar on purpose
    (brief §3, P-5 — the table does not grow by routine
    addition): fraction words ("three quarters") are not
    folded, so they surface as findings for triage, never as
    silent passes. The no-"and" money form ("two dollars
    ninety" = 2.90, E21 round 2) IS folded in step 6: a
    cents reading (integer 1-99) directly after a currency
    unit combines, so spoken money binds as one figure.

Consumption order (declared, one for both tools):
  (1) tokenize; (2) guarded rewrites (can't/won't/shan't,
      n't/'re/'ve/'ll, the R3 `no` -> `number` guard);
  (3) `'s` resolution by following word; (4) decade forms;
  (5) number runs — longest grammatical run, ambiguity
      retained as reading sets; (6) money combine (value +
      currency unit [+ and value cents]) with the unit
      multiset tracked per side.

Public surface:
  canonical_tokens(text) -> CanonResult(tokens, ambiguous,
      minors, units) — the full-text canonicalization both
      tools diff/pair against.
  parse_number_run(tokens, i) -> {(token_str, length)} — the
      grammar over pre-tokenized words (property fixtures).
  words_for_int(n) / words_for_decimal(d) — the ONE
      value->words generator (word_sync's expansions and the
      round-trip property fixture).
  spoken_variants_for_int(n) — canonical + hundred-form +
      year-form + conjunction variants of an integer.
  decade_forms(word) / ns_variants(word) — decade and
      plural-quantity spoken forms for Ns tokens.
  contraction_forms(word, next_word, next_next) — the `'s`
      rule as spoken forms for word_sync's pairing.
  and_joins_number(forms) — the conjunction rule over a
      phrase's accumulated spoken forms.
"""
from __future__ import annotations

import re
from decimal import Decimal
from typing import NamedTuple

# ---------------------------------------------------------------------------
# The ONE equivalence table
# ---------------------------------------------------------------------------

UNITS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4,
         "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
         "fourteen": 14, "fifteen": 15, "sixteen": 16,
         "seventeen": 17, "eighteen": 18, "nineteen": 19}
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
        "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
SCALES = {"thousand": 1000, "million": 1000000,
          "billion": 1000000000}
PLURAL_SCALES = {"hundreds": 100, "thousands": 1000,
                 "millions": 1000000, "billions": 1000000000}
SCALE_WORDS = {"hundred", "thousand", "million", "billion"}
NUMBER_WORDS = set(UNITS) | set(TENS) | SCALE_WORDS
NUMBER_TAIL_WORDS = set(UNITS) | set(TENS)

ONES_WORDS = ["zero", "one", "two", "three", "four", "five",
              "six", "seven", "eight", "nine", "ten", "eleven",
              "twelve", "thirteen", "fourteen", "fifteen",
              "sixteen", "seventeen", "eighteen", "nineteen"]
TENS_WORDS = ["", "", "twenty", "thirty", "forty", "fifty",
              "sixty", "seventy", "eighty", "ninety"]

DECADE_WORDS = {1: "tens", 2: "twenties", 3: "thirties",
                4: "forties", 5: "fifties", 6: "sixties",
                7: "seventies", 8: "eighties", 9: "nineties"}
_DECADE_BY_WORD = {w: d for d, w in DECADE_WORDS.items()}

ORDINAL_WORD = {
    "one": "first", "two": "second", "three": "third",
    "five": "fifth", "eight": "eighth", "nine": "ninth",
    "twelve": "twelfth", "twenty": "twentieth",
    "thirty": "thirtieth", "forty": "fortieth",
    "fifty": "fiftieth", "sixty": "sixtieth",
    "seventy": "seventieth", "eighty": "eightieth",
    "ninety": "ninetieth", "hundred": "hundredth",
    "thousand": "thousandth", "million": "millionth",
    "billion": "billionth",
}

# Abbreviations expand to the word actually spoken (moved from
# word_sync_audit, v2.7 harvest-5 F7 — data only; the pairing
# consumer applies it; the former gemini_qc canonicalization
# did not).
ABBREV = {
    "dr": "doctor", "st": "saint", "mr": "mister",
    "mrs": "missus", "ms": "miss", "ave": "avenue",
    "blvd": "boulevard", "mt": "mount", "gen": "general",
    "sen": "senator", "rep": "representative",
    "gov": "governor", "capt": "captain", "lt": "lieutenant",
    "col": "colonel", "sgt": "sergeant", "rev": "reverend",
    "hon": "honorable", "jr": "junior", "sr": "senior",
    "vs": "versus",
}

_CURRENCY_UNITS = ("dollars", "pounds", "euros")

# ---------------------------------------------------------------------------
# Canonical token strings
# ---------------------------------------------------------------------------


def value_str(value):
    """The canonical string for a Decimal value: exact,
    exponent-free ("2400000000", "3.1", "0.25")."""
    return format(Decimal(value).normalize(), "f")


def num_token(value):
    return f"num<{value_str(value)}>"


def dec_token(decade_start):
    return f"dec<{int(decade_start)}>"


# ---------------------------------------------------------------------------
# The ONE value -> words generator
# ---------------------------------------------------------------------------


def words_for_int(n):
    """Spoken word forms for a non-negative integer (canonical:
    no conjunction). Uniform recursion through the scales —
    the successor of word_sync's num_words, output-identical."""
    n = int(n)
    if n < 20:
        return [ONES_WORDS[n]]
    if n < 100:
        t, r = divmod(n, 10)
        return [TENS_WORDS[t]] + ([ONES_WORDS[r]] if r else [])
    if n < 1000:
        h, r = divmod(n, 100)
        out = [ONES_WORDS[h], "hundred"]
        return out + (words_for_int(r) if r else [])
    for scale, name in ((10 ** 9, "billion"), (10 ** 6, "million"),
                        (10 ** 3, "thousand")):
        if n >= scale:
            q, r = divmod(n, scale)
            out = words_for_int(q) + [name]
            return out + (words_for_int(r) if r else [])
    raise AssertionError(f"words_for_int: unhandled {n}")


def words_for_decimal(value):
    """Spoken forms for a Decimal: integer words + "point" +
    one digit word per fractional digit (the representation's
    own digits — 3.10 speaks its trailing zero)."""
    s = format(Decimal(value), "f")
    if "." not in s:
        return words_for_int(int(s))
    head, frac = s.split(".")
    return (words_for_int(int(head)) + ["point"]
            + [ONES_WORDS[int(d)] for d in frac])


def conjunction_variant(forms):
    """The British-conjunction variant: 'and' after the last
    hundred/scale word when a smaller group follows."""
    out = list(forms)
    for i in range(len(out) - 2, -1, -1):
        if out[i] in SCALE_WORDS:
            return out[:i + 1] + ["and"] + out[i + 1:]
    return out


def spoken_variants_for_int(n):
    """Every legitimate spoken expansion of an integer value:
    canonical first, then the hundred-form ("thirteen
    hundred"), the year-form ("nineteen twenty-nine") and the
    conjunction form, where they apply."""
    n = int(n)
    variants = [words_for_int(n)]
    if 1100 <= n <= 9999 and n % 100 == 0:
        hundred = words_for_int(n // 100) + ["hundred"]
        if hundred not in variants:
            variants.append(hundred)
    if 1100 <= n <= 2099:
        hi, lo = divmod(n, 100)
        if lo:
            year = words_for_int(hi) + words_for_int(lo)
            if year not in variants:
                variants.append(year)
    conj = conjunction_variant(variants[0])
    if conj != variants[0] and conj not in variants:
        variants.append(conj)
    return variants


def ordinal_forms(n):
    words = words_for_int(n)
    last = words[-1]
    words[-1] = ORDINAL_WORD.get(last, last + "th")
    return words


# ---------------------------------------------------------------------------
# Decades and Ns tokens
# ---------------------------------------------------------------------------

_NS_RE = re.compile(r"'?(\d[\d,]*)s")
_DIGITS_RE = re.compile(r"\$?\d[\d,]*(?:\.\d+)?")


def _ns_value(word):
    """The integer of an Ns token ("1970s" -> 1970, "'70s" -> 70),
    or None when the token is not an Ns form."""
    m = _NS_RE.fullmatch(word)
    if not m:
        return None
    return int(m.group(1).replace(",", ""))


def ns_value(word):
    """Public: the integer of an Ns token, or None."""
    return _ns_value(word)


def _decade_start(value):
    """The decade a value names: a 2-digit form is a 1900s
    decade ("'70s" -> 1970); longer forms floor to their own
    decade (1970s -> 1970, 1000s -> 1000)."""
    if value < 100:
        return 1900 + value - value % 10
    return value - value % 10


def decade_word_forms(decade_start):
    """Spoken forms of a decade: the century-pair form
    ("nineteen seventies") and the bare form ("seventies" —
    '1970s' spoken "the seventies" is clean, item 24). The
    round-century decades have their own shapes: the 1000s
    are "ten hundreds", the 2000s "two thousands"."""
    decade_start = int(decade_start)
    if decade_start == 2000:
        return [["two", "thousands"]]
    century, tens = divmod(decade_start, 100)
    if tens == 0:
        return [words_for_int(century) + ["hundreds"]]
    word = DECADE_WORDS[tens // 10]
    return [words_for_int(century) + [word], [word]]


def decade_canonical(word):
    """The canonical spoken form of an Ns token AS a decade:
    "1970s" -> ["nineteen", "seventies"], "'70s" ->
    ["seventies"], "1000s" -> ["ten", "hundreds"]."""
    value = _ns_value(word)
    if value is None:
        return None
    if value < 100:
        tens = (value % 100) // 10
        if tens in DECADE_WORDS:
            return [DECADE_WORDS[tens]]
        return None
    return decade_word_forms(_decade_start(value))[0]


def ns_variants(word):
    """Every legitimate spoken expansion of an Ns display
    token: the decade's canonical form first (a decade token
    is spoken as its decade), then the quantity's forms, the
    plural-scale form where the value is a round scale
    ("1000s" generates "thousands"), and the remaining
    decade forms."""
    value = _ns_value(word)
    if value is None:
        return None
    variants = []
    canonical = decade_canonical(word)
    if canonical is not None:
        variants.append(canonical)
    quantity = value if value >= 100 else _decade_start(value)
    for form in spoken_variants_for_int(quantity):
        if form not in variants:
            variants.append(form)
    plural = {100: "hundreds", 1000: "thousands",
              1000000: "millions", 1000000000: "billions"}
    if value in plural and [plural[value]] not in variants:
        variants.append([plural[value]])
    for form in decade_word_forms(_decade_start(value)):
        if form not in variants:
            variants.append(form)
    return variants


# ---------------------------------------------------------------------------
# The 's rule (item 21)
# ---------------------------------------------------------------------------

_PARTICIPLES = {
    "been", "gone", "done", "seen", "made", "taken", "given",
    "known", "shown", "become", "begun", "broken", "brought",
    "built", "bought", "caught", "chosen", "come", "cut",
    "dealt", "drawn", "driven", "eaten", "fallen", "felt",
    "found", "forgotten", "got", "gotten", "grown", "heard",
    "held", "hidden", "kept", "laid", "led", "left", "lost",
    "meant", "met", "paid", "put", "read", "ridden", "risen",
    "run", "said", "sent", "set", "shaken", "sold", "spoken",
    "spent", "stood", "stolen", "struck", "sung", "swept",
    "taught", "told", "torn", "thought", "thrown",
    "understood", "woken", "won", "worn", "written",
}
_ADJECTIVE_ED = {
    "tired", "worried", "pleased", "surprised", "interested",
    "excited", "bored", "scared", "married", "retired",
    "convinced", "satisfied", "amazed", "shocked", "concerned",
    "delighted", "disappointed", "embarrassed", "exhausted",
    "frightened", "relieved", "used",
}
_QUESTION_STEMS = {"where", "what", "who", "when", "why",
                   "how", "there", "here", "that"}
_PRONOUN_STEMS = _QUESTION_STEMS | {"it", "he", "she"}
_AUX_WORDS = {"is", "was", "has", "have", "had", "will",
              "would", "can", "could", "shall", "should", "may",
              "might", "must", "being", "been", "are", "were",
              "do", "does", "did"}
_ADVERBS = {"very", "so", "quite", "now", "then", "too",
            "just", "also", "not", "never", "always"}
_IS_EVIDENCE = {"the", "a", "an", "this", "that", "these",
                "those", "my", "his", "her", "its", "our",
                "their", "your"}


def expand_s(stem, next_word, next_next=None):
    """The 's rule: expand by following-word context.

    Returns "is", "has", "possessive" (no expansion — the
    token is a possessive), or None for UNDECIDABLE: the
    caller keeps the token unexpanded and records a minor;
    both readings are never admitted (an admitted-both rule
    would let a real is/has swap pass)."""
    stem = (stem or "").lower()
    nxt = (next_word or "").lower() or None
    nxt2 = (next_next or "").lower() or None
    if nxt is None:
        return None
    if nxt in ("been", "gone"):
        # The perfect-aspect markers: "it's been" is never
        # "it is been", and the brief's fixture pins "he's
        # gone" to "has".
        return "has"
    if nxt in _PARTICIPLES:
        # A participle after a question stem is the passive
        # ("what's written" = what is written); before a
        # passive agent ("by") it is "is"; with an object
        # following it is the perfect ("he's taken the
        # ledger" = has); standing alone it is undecidable.
        if stem in _QUESTION_STEMS or nxt2 == "by":
            return "is"
        if nxt2 is not None and nxt2 not in _ADVERBS \
                and nxt2 not in _AUX_WORDS:
            return "has"
        return None
    if nxt.endswith("ed"):
        if nxt in _ADJECTIVE_ED:
            return "is"
        # A regular participle with an object following is
        # "has" ("he's finished the count"); at phrase end it
        # is genuinely undecidable ("he's finished.").
        if nxt2 is not None and nxt2 not in _ADVERBS \
                and nxt2 not in _AUX_WORDS:
            return "has"
        return None
    if nxt.endswith("ing"):
        return "is"
    if stem in _QUESTION_STEMS:
        return "is"
    if stem in _PRONOUN_STEMS:
        return "is"
    # Non-pronoun stem: an auxiliary / determiner / adverb
    # following means the 's is a verb ("the bank's now
    # closed" is contrived; "John's here" is not); anything
    # else is a possessive before its noun ("John's book").
    if nxt in _AUX_WORDS or nxt in _ADVERBS or nxt in _IS_EVIDENCE:
        return "is"
    return "possessive"


def contraction_forms(word, next_word=None, next_next=None):
    """Spoken forms of a contraction token for the pairing
    consumer. Returns a list of forms, or None when the 's is
    UNDECIDABLE (the caller pairs by identity only). A
    possessive returns the token's own identity form."""
    w = (word or "").lower().replace("’", "'")
    if w == "let's":
        return ["let", "us"]
    m = re.fullmatch(r"(.+)'s", w)
    if m:
        decision = expand_s(m.group(1), next_word, next_next)
        if decision in ("is", "has"):
            return [m.group(1), decision]
        if decision == "possessive":
            return [w]
        return None
    if w.endswith("n't") and len(w) > 3:
        return [w[:-3], "not"] if w not in ("can't", "won't") \
            else (["cannot"] if w == "can't" else ["will", "not"])
    for suffix, exp in (("'re", "are"), ("'ve", "have"),
                        ("'ll", "will")):
        if w.endswith(suffix):
            return [w[:-len(suffix)], exp]
    return None


# ---------------------------------------------------------------------------
# The conjunction rule (items 20/22)
# ---------------------------------------------------------------------------


def and_joins_number(forms):
    """True when a display "and" after the accumulated spoken
    `forms` of a number phrase is INSIDE the number: the
    phrase so far contains a hundred/scale word. A bare unit
    or tens before "and" is a list boundary — the "and" is a
    word of its own and must pair/speak for itself."""
    return any(f in SCALE_WORDS for f in forms)


# ---------------------------------------------------------------------------
# The grammar: readings over a token list
# ---------------------------------------------------------------------------


def _small(tokens, j):
    """A sub-100 number word group at j: (value, length)."""
    n = len(tokens)
    if j < n and tokens[j] in TENS:
        v = TENS[tokens[j]]
        if j + 1 < n and tokens[j + 1] in UNITS \
                and UNITS[tokens[j + 1]] < 10:
            return v + UNITS[tokens[j + 1]], 2
        return v, 1
    if j < n and tokens[j] in UNITS:
        return UNITS[tokens[j]], 1
    if j < n and tokens[j] in ("a", "an") and j + 1 < n \
            and (tokens[j + 1] == "hundred"
                 or tokens[j + 1] in SCALES):
        return 1, 1
    return None, 0


def _fraction_digits(tokens, j):
    """A "point" fraction at j, read as a digit SEQUENCE:
    (digit_string, end). Each word contributes its digit
    string — unit/"oh" one digit, tens/teen word two digits,
    a digit token its digits."""
    digits = ""
    n = len(tokens)
    while j < n:
        t = tokens[j]
        if t == "oh":
            digits += "0"
        elif t in UNITS and UNITS[t] < 10:
            digits += str(UNITS[t])
        elif t in UNITS:  # ten..nineteen: two digits
            digits += str(UNITS[t])
        elif t in TENS:
            digits += str(TENS[t] // 10)
        elif re.fullmatch(r"\d+", t):
            digits += t
        else:
            break
        j += 1
    return digits, j


def _scale_at(tokens, j):
    """(multiplier, length) for a scale word at j — "hundred"
    included, plural forms read as their singular value."""
    if j < len(tokens):
        t = tokens[j]
        if t == "hundred":
            return 100, 1
        if t in SCALES:
            return SCALES[t], 1
        if t in PLURAL_SCALES:
            return PLURAL_SCALES[t], 1
    return None, 0


def _group(tokens, j):
    """A sub-1000 group at j: small [hundred [and] small].
    Returns (value, end_j, used_hundred) or None. The "and"
    is consumed only directly after "hundred"."""
    small, ln = _small(tokens, j)
    if small is None:
        return None
    k = j + ln
    value, used_hundred = small, False
    if k < len(tokens) and tokens[k] == "hundred":
        value = small * 100
        used_hundred = True
        k += 1
        m = k
        if m < len(tokens) and tokens[m] == "and":
            m += 1
        small2, ln2 = _small(tokens, m)
        if small2 is not None:
            value += small2
            k = m + ln2
    return value, k, used_hundred


def _cardinal(tokens, i):
    """The cardinal parse of a word-headed phrase at i:
    (Decimal value, length, used_scale) or None. Groups join
    only through scale words; "and" joins only after a
    hundred (inside a group) or a scale word."""
    g = _group(tokens, i)
    if g is None:
        return None
    cur, j, used_scale = g
    total = 0
    while True:
        mult, ln = _scale_at(tokens, j)
        if mult is None or mult == 100:
            break
        total += cur * mult
        used_scale = True
        j += ln
        cur = 0
        k = j
        if k < len(tokens) and tokens[k] == "and":
            k += 1  # 'and' after a scale word, inside the number
        g2 = _group(tokens, k)
        if g2 is not None:
            cur, j = g2[0], g2[1]
        else:
            break  # a trailing 'and' is not consumed
    return Decimal(total + cur), j - i, used_scale


def parse_number_run(tokens, i):
    """All readings of a number phrase at tokens[i], as a set
    of (canonical_token, length). The readings disagreeing is
    information: the caller keeps the set as an ambiguity
    rather than choosing. An empty set means tokens[i] does
    not start a number."""
    n = len(tokens)
    out = set()
    if i >= n:
        return out
    tok = tokens[i]

    # Ns token: a quantity and/or a decade (item 24). A
    # 2-digit form's quantity reading is its 1900s year
    # ("'70s" never means seventy).
    ns = _ns_value(tok)
    if ns is not None:
        quantity = ns if ns >= 100 else _decade_start(ns)
        out.add((num_token(quantity), 1))
        out.add((dec_token(_decade_start(ns)), 1))
        return out

    # Bare decade word ("seventies"): the 1900s decade of its
    # tens (the fixture default — '1970s' spoken "the
    # seventies" is clean).
    if tok in _DECADE_BY_WORD:
        out.add((dec_token(1900 + _DECADE_BY_WORD[tok] * 10), 1))
        return out

    # A standalone plural scale is a quantity ("thousands").
    if tok in PLURAL_SCALES:
        out.add((num_token(PLURAL_SCALES[tok]), 1))
        return out

    # Digit-headed token.
    if _DIGITS_RE.fullmatch(tok):
        raw = tok.lstrip("$").replace(",", "")
        value = Decimal(raw)
        j = i + 1
        if "." not in raw and j < n and tokens[j] == "point":
            frac, k = _fraction_digits(tokens, j + 1)
            if frac:
                value = Decimal(f"{raw}.{frac}")
                j = k
        while True:
            mult, ln = _scale_at(tokens, j)
            if mult is None:
                break
            value *= mult
            j += ln
        out.add((num_token(value), j - i))
        return out

    # A leading "point" starts a 0.x number (item 19).
    if tok == "point":
        frac, k = _fraction_digits(tokens, i + 1)
        if frac:
            out.add((num_token(Decimal(f"0.{frac}")), k - i))
        return out

    if tok not in UNITS and tok not in TENS \
            and tok not in ("a", "an"):
        return out

    # Decade compound: a pair word + a decade word
    # ("nineteen seventies" -> dec<1970>).
    small, ln = _small(tokens, i)
    if small is not None and i + ln < n \
            and tokens[i + ln] in _DECADE_BY_WORD:
        decade = small * 100 + _DECADE_BY_WORD[tokens[i + ln]] * 10
        out.add((dec_token(decade), ln + 1))

    # Cardinal (with an optional "point" tail).
    card = _cardinal(tokens, i)
    if card is not None:
        value, length, _used_scale = card
        j = i + length
        if j < n and tokens[j] == "point":
            frac, k = _fraction_digits(tokens, j + 1)
            if frac:
                dec_value = Decimal(f"{int(value)}.{frac}")
                while True:
                    mult, ln2 = _scale_at(tokens, k)
                    if mult is None:
                        break
                    dec_value *= mult
                    k += ln2
                out.add((num_token(dec_value), k - i))
                return out
        out.add((num_token(value), length))

    # Year reading: exactly two smalls, no scale consumed
    # ("nineteen seventy-one" = 1971; "nineteen oh five" =
    # 1905). Offered beside the sequence reading — the two
    # smalls as separate values is the caller's max-length
    # fallback, so the ambiguity is retained, not chosen.
    if small is not None and 11 <= small <= 99:
        j = i + ln
        b, lb = _small(tokens, j)
        if b is None and j + 1 < n and tokens[j] == "oh" \
                and tokens[j + 1] in UNITS \
                and UNITS[tokens[j + 1]] < 10:
            b, lb = UNITS[tokens[j + 1]], 2
        if b is not None and 1100 <= small * 100 + b <= 2099:
            out.add((num_token(small * 100 + b), ln + lb))
    return out


# ---------------------------------------------------------------------------
# Full-text canonicalization — the ONE consumption order
# ---------------------------------------------------------------------------

_TOKEN_RE = re.compile(
    r"'?\d{2,}s\b|\$?\d[\d,]*(?:\.\d+)?|[a-z0-9]+(?:'[a-z]+)?")


def tokenize(text):
    """Raw tokens of a text (case preserved; consumers lower
    as their step requires)."""
    return _TOKEN_RE.findall(text.replace("’", "'"))


class CanonResult(NamedTuple):
    tokens: list          # canonical token strings
    ambiguous: list       # [(index, frozenset of token strings)]
    minors: list          # [(index, form, reason)] — triage minors
    units: dict           # currency unit -> count, per side


def canonical_tokens(text):
    """Canonicalize a text (script or transcript) into the
    token stream both tools compare. See the module docstring
    for the declared consumption order."""
    text = text.lower().replace("’", "'")
    # Step 2's irregular contractions first — the generic n't
    # rule turns "can't" into "ca" + "not", a stem that
    # matches nothing (v2.9, harvest-7 audit-4 F4).
    text = re.sub(r"\bcan't\b", "cannot", text)
    text = re.sub(r"\bwon't\b", "will not", text)
    text = re.sub(r"\bshan't\b", "shall not", text)
    text = re.sub(r"\blet's\b", "let us", text)
    text = re.sub(r"n't\b", " not", text)
    text = re.sub(r"'re\b", " are", text)
    text = re.sub(r"'ve\b", " have", text)
    text = re.sub(r"'ll\b", " will", text)
    raw = _TOKEN_RE.findall(text)
    # R3: 'no' is 'number' only when a digit follows — an
    # unguarded expansion would delete a negation.
    raw = ["number" if t == "no" and k + 1 < len(raw)
           and re.fullmatch(r"\$?\d[\d,]*", raw[k + 1]) else t
           for k, t in enumerate(raw)]
    # Step 3: 's resolution by following-word context.
    minors = []
    expanded = []
    for k, t in enumerate(raw):
        m = re.fullmatch(r"(.+)'s", t)
        if not m:
            expanded.append(t)
            continue
        nxt = raw[k + 1] if k + 1 < len(raw) else None
        nxt2 = raw[k + 2] if k + 2 < len(raw) else None
        decision = expand_s(m.group(1), nxt, nxt2)
        if decision in ("is", "has"):
            expanded.extend([m.group(1), decision])
        elif decision == "possessive":
            expanded.append(t)
        else:
            expanded.append(t)
            minors.append((len(expanded) - 1, t,
                           "undecidable 's (is/has)"))
    # Steps 4-5: decades and number runs.
    out, ambiguous = [], []
    units = {}
    i = 0
    while i < len(expanded):
        readings = parse_number_run(expanded, i)
        if not readings:
            out.append(expanded[i])
            i += 1
            continue
        lengths = {ln for _, ln in readings}
        length = max(lengths)
        values = {v for v, ln in readings if ln == length}
        j = i + length
        dollar_sign = expanded[i].startswith("$")
        if dollar_sign:
            units["dollars"] = units.get("dollars", 0) + 1
        # Step 6: money combine — NUM dollars [and NUM cents]
        # becomes one decimal NUM (the unit is tracked in the
        # multiset, so a unit swap stays visible).
        if len(values) == 1 and next(iter(values)).startswith("num<") \
                and j < len(expanded) \
                and expanded[j] in _CURRENCY_UNITS:
            if not dollar_sign:
                units[expanded[j]] = units.get(expanded[j], 0) + 1
            value = Decimal(next(iter(values))[4:-1])
            k = j + 1
            # No-"and" money form (E21 round 2): "two dollars
            # ninety" / "eleven dollars sixty-five" — an
            # integer cents reading 1-99 directly after the
            # unit combines into the decimal figure. Guarded:
            # the dollars value is integral and the token
            # after the cents run is not a scale/unit word
            # that would start a separate quantity.
            if value == value.to_integral_value() \
                    and k < len(expanded) \
                    and expanded[k] != "and":
                r2 = {(v, ln) for v, ln
                      in parse_number_run(expanded, k)
                      if v.startswith("num<")}
                for cents_tok, ln2 in sorted(r2):
                    cents = Decimal(cents_tok[4:-1])
                    after = (expanded[k + ln2]
                             if k + ln2 < len(expanded)
                             else None)
                    if cents == cents.to_integral_value() \
                            and 1 <= cents <= 99 \
                            and after not in (
                                "hundred", "thousand",
                                "million", "billion",
                                "trillion", "dollars",
                                "cents", "percent",
                                "point"):
                        value = value + cents / 100
                        k = k + ln2
                        break
            if k + 2 < len(expanded) and expanded[k] == "and":
                r2 = parse_number_run(expanded, k + 1)
                r2 = {(v, ln) for v, ln in r2
                      if v.startswith("num<")
                      and k + 1 + ln < len(expanded)
                      and expanded[k + 1 + ln] == "cents"}
                if r2:
                    cents_tok, ln2 = next(iter(r2))
                    value = value + Decimal(cents_tok[4:-1]) / 100
                    k = k + 1 + ln2 + 1
            out.append(num_token(value))
            i = k
            continue
        if len(values) == 1:
            out.append(next(iter(values)))
        else:
            ambiguous.append((len(out), frozenset(values)))
            out.append(f"num<?{len(ambiguous) - 1}>")
        i = j
    return CanonResult(out, ambiguous, minors, units)
