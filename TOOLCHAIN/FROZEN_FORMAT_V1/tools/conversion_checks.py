#!/usr/bin/env python3
"""WS5 conversion checks (lean-contract migration, 2026-12-10).

The mechanical halves the attestation rules X5/X3/T5/V3/P2
always needed (mechanical-fact-boundary synthesis,
2026-12-09; conversion order X5, then X3, T5/V3/P2). Each
function returns (verdict, findings) with verdict in
PASS / FAIL / INCOMPLETE / NOT_APPLICABLE — absence is
never a pass: missing inputs read INCOMPLETE, never PASS.

Authority: SHADOW. These checks are registered in
lean_contract.CHECK_REGISTRY with role 'shadow' (P2:
'precondition', T5: bookkeeping) and decide nothing until
the migration flip, after E18's shadow run agrees with the
old system and each check has served its probation. The
old halves keep deciding meanwhile:

- X5: episode_state._quote_errors already checks declared
  quotes against the packet corpus, but normalised
  (case-insensitive, punctuation-folded) and corpus-wide —
  the quote's CITED source is never consulted, so a
  fabricated quote repeated anywhere in the corpus, or
  with altered wording case/punctuation, passes. The
  conversion binds each declared quote to its cited
  source, exact but for whitespace and quote-mark style.
- X3: validator claim binding covers on-screen figures;
  the pronounceability lint covers the spoken-figures
  manifest's completeness. Neither scans the narration
  text's own figures against the claim ledger — the
  missing half built here.
- T5: the EndCard layer enforces the catalogue's
  consequence at Gate 4; nothing checks the catalogue
  state itself at topic commit. Built here.
- V3: the TTS journal rows already carry model/voice/
  style; nothing judged them. Built here.
- P2: youtube_upload.verify_channel already refuses a
  wrong-channel token; the conversion is its registry
  entry + this verdict form, so the fact is reported,
  not only enforced inside the upload route.

CLI: each subcommand prints a verdict document
{"verdicts": {registry id: verdict}, "findings": [...]}
for the shadow producer to merge (merge_check_verdicts
refuses duplicates, so a shadow verdict can never
overwrite a producer verdict silently). Every
subcommand REQUIRES the packet binding --episode,
--inputs-sha256 and --tool-commit and emits it in the
document (2026-12-10): release_check binds every
verdict document to the release record, so an unbound
conversion verdict was unusable evidence — and the
deciding P2 precondition could only be declared.
"""
import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

EXPECTED_CHANNEL_ID = "UC60bHFNe0g4hlUEC1dyTdog"
CHANNEL_VOICE = "Charon"
CHANNEL_STYLE = "Investigative, conversational"

X5_ID = "stage.x5_exact_quote"
X3_ID = "stage.x3_narration_numbers"
T5_ID = "stage.t5_catalogue_maintenance"
V3_ID = "stage.v3_tts_route"
P2_ID = "stage.p2_channel_identity"


def _fold_marks(s):
    return (s.replace("\u201c", '"').replace("\u201d", '"')
             .replace("\u2018", "'").replace("\u2019", "'")
             .replace("\u2014", "--").replace("\u2013", "-"))


def _norm_ws(s):
    return re.sub(r"\s+", " ", _fold_marks(s)).strip()


def _exact_in_source(quote, source_text):
    """Quote exact in source at a quotation boundary.

    Substring alone let a fragment pass against its own
    negation ("we will" inside "we will not surrender",
    red-team landed 1): the occurrence must not be
    continued by more words of the same sentence on
    either side, unless the declared quote itself marks
    the elision with an ellipsis. Case and punctuation
    must match; whitespace and quote-mark style fold."""
    q = _norm_ws(quote)
    s = _norm_ws(source_text)
    if not q:
        return False
    lead_elided = q.startswith(("...", "\u2026"))
    tail_elided = q.endswith(("...", "\u2026"))
    start = 0
    while True:
        i = s.find(q, start)
        if i < 0:
            return False
        before = s[:i].rstrip()
        after = s[i + len(q):].lstrip()
        # Governing negation (Duck verdict): an elided
        # lead must not drop a negation governing the
        # quoted clause — "...approve the plan" inside
        # "we did not approve the plan" reverses the
        # source.
        sentence_before = re.split(
            r"[.!?;]", before)[-1].lower()
        negated = bool(re.search(
            r"\b(not|never|no|nor|without|n't)\b",
            sentence_before))
        before_ok = (lead_elided and not negated) \
            or not before or \
            before[-1] in '.!?;:\"\'\u201c\u2018('
        after_ok = tail_elided or not after \
            or q[-1] in '.!?\u201d\"' \
            or after[0] in '.!?;,\":\'\u201d\u2019)'
        if before_ok and after_ok:
            return True
        start = i + 1


def x5_exact_quote(plan, sources, on_screen_quotes=None):
    """Every declared quote exact in its CITED source.

    plan: [{text, source}]; sources: {source name: text}.
    Exact = boundary-delimited substring after whitespace
    collapse and quote-mark folding ONLY: case and
    punctuation are the quotation's wording and must
    match, and a fragment continued by its own negation
    in the source is not the quotation. A quote with no
    source named, or a source not supplied, is INCOMPLETE
    (the check could not run on it) — never a pass. An
    empty plan is NOT_APPLICABLE only when the shotlist
    carries no on-screen QuoteCard either; QuoteCards
    with an empty plan FAIL (the plan text was never
    compared with the on-screen text anywhere — the
    validator binds QuoteCard text to the locked cue,
    episode_state binds the plan to the corpus, and
    nothing bound plan to screen; red-team landed 1).
    Every on-screen quote must be declared in the plan."""
    if plan is None:
        return "INCOMPLETE", ["no quotes plan supplied"]
    if not isinstance(plan, list) or any(
            not isinstance(q, dict)
            or not isinstance(q.get("text"), str)
            or not q["text"].strip() for q in plan):
        return "INCOMPLETE", ["quotes plan is malformed"]
    on_screen = [q for q in (on_screen_quotes or [])
                 if isinstance(q, str) and q.strip()]
    if not plan:
        if on_screen:
            return "FAIL", [
                "shotlist carries on-screen QuoteCard "
                "quote(s) but the quotes plan is empty — "
                "the on-screen text binds no cited source: "
                + repr(on_screen[0][:80])]
        return "NOT_APPLICABLE", []
    findings = []
    incomplete = False
    for q in plan:
        source = q.get("source")
        if not isinstance(source, str) or not source.strip():
            incomplete = True
            findings.append(
                "declared quote names no cited source: "
                + repr(q["text"][:80]))
            continue
        text = (sources or {}).get(source)
        if text is None:
            incomplete = True
            findings.append(
                f"cited source {source!r} not supplied for "
                "quote: " + repr(q["text"][:80]))
            continue
        if not _exact_in_source(q["text"], text):
            findings.append(
                f"declared quote is not exact in its cited "
                f"source {source!r}: " + repr(q["text"][:80]))
    declared = {_norm_ws(q["text"]) for q in plan}
    for quote in on_screen:
        if _norm_ws(quote) not in declared:
            findings.append(
                "on-screen QuoteCard quote is not declared "
                "in the quotes plan, so it binds no cited "
                "source: " + repr(quote[:80]))
    if any("not exact" in f or "not declared" in f
           for f in findings):
        return "FAIL", findings
    if incomplete:
        return "INCOMPLETE", findings
    return "PASS", []


# No optional leading/trailing space in the pattern: the
# old form consumed the separator space, so the character
# after the match was the next word's first letter and
# the identifier guard discarded prose figures wholesale.
# Neon verdict: sign is part of the figure (-15% is
# not +15%); a single-letter scale suffix must be
# attached and word-bounded ($999b binds, "$100
# Kansas" is 100, not 100,000); word scales are
# word-bounded too.
_FIGURE = re.compile(
    r"(?P<sign>-)?(?P<money>\$)?"
    r"(?P<num>\d(?:[\d,]*\d)?(?:\.\d+)?)"
    r"(?:\s?(?P<wscale>thousand|million|billion|"
    r"trillion)\b|(?P<sscale>[MBKmbk])(?![A-Za-z]))?"
    r"(?P<pct>\s?%)?")
_SCALES = {"thousand": 1e3, "million": 1e6, "billion": 1e9,
           "trillion": 1e12, "m": 1e6, "b": 1e9, "k": 1e3}


# Words that make a following bare 4-digit number a count,
# not a year ("1500 banks failed" is data; "in 1500, banks
# failed" is a date). A bare year-range number is a date
# only in a date position: after a date preposition, or
# not followed by a count noun / quantity verb.
_COUNT_NOUNS = {
    "banks", "depositors", "dollars", "ounces", "people",
    "men", "women", "workers", "soldiers", "shares",
    "notes", "coins", "acres", "miles", "tons", "pounds",
    "cents", "members", "customers", "accounts", "loans",
    "branches", "firms", "companies", "families", "homes",
    "votes", "barrels", "bushels", "deaths", "lives",
}
_DATE_PREPOSITIONS = {
    "in", "of", "by", "from", "until", "before", "after",
    "since", "during", "year",
}


def _digit_scan(text):
    """Digit figures + bare years in narration text.

    Returns (figures, years): figures are (written, value,
    decimals, scale); years are (written, value) for bare
    years in date positions. A bare year is not a figure,
    but it is not free either (verification round-2
    Batch 2): the caller accounts for it against the
    ledger or a date exemption — it used to vanish here,
    so "in 1779" needed no backing at all.

    Red-team landed 1 (executed): the old scan skipped
    almost every prose figure — the regex's leading
    optional space made the match start at the space, so
    `before` was the previous word's last letter and the
    identifier guard discarded the figure ("took 5
    million ounces", "lost 1,200 depositors", "paid 40%
    more" all read PASS against a ledger stating only
    100). `before` is now taken at the number itself.
    #-lines are NOT dropped: narration text is locked
    prose, and a figure on a #-line is still spoken
    content unless the format proves otherwise (it does
    not). Bare years (1000-2099) are dates only in a
    date position — "1500 banks failed" is a count."""
    text = re.sub(r"\]\([^)]*\)", "]", text)
    out = []
    years = []
    for m in _FIGURE.finditer(text):
        num = m.group("num")
        # A digit run fused to a letter (E17, C12, 1080p)
        # is an identifier, not a figure. The character
        # before the NUMBER (or its $), not before the
        # match's optional leading space.
        anchor = m.start("sign") if m.group("sign") \
            else m.start("money") if m.group("money") \
            else m.start("num")
        before = text[anchor - 1] if anchor else " "
        after = text[m.end():m.end() + 1]
        if before.isalnum() or before == "_" \
                or (after.isalpha()
                    and not (m.group("wscale")
                             or m.group("sscale"))):
            continue
        try:
            core = float(num.replace(",", ""))
        except ValueError:
            continue
        scale = _SCALES.get(
            (m.group("wscale") or m.group("sscale")
             or "").lower(), 1.0)
        if scale == 1.0 and not m.group("money") \
                and not m.group("pct") and "," not in num \
                and "." not in num and 1000 <= core <= 2099:
            prev_words = re.findall(
                r"[A-Za-z]+", text[:anchor].lower())
            next_words = re.findall(
                r"[A-Za-z]+", text[m.end():].lower())
            prev = prev_words[-1] if prev_words else ""
            nxt = next_words[0] if next_words else ""
            if prev in _DATE_PREPOSITIONS \
                    or nxt not in _COUNT_NOUNS:
                years.append((m.group(0).strip(), core))
                continue  # bare year in a date position
        dec = len(num.split(".")[1]) if "." in num else 0
        value = core * scale
        if m.group("sign"):
            value = -value
        out.append((m.group(0).strip(), value, dec,
                    scale))
    return out, years


def _figures_in(text):
    return _digit_scan(text)[0]


# Public name for X8's reuse (Batch C item 10): the
# narration-figure scan has one home.
figures_in = _figures_in


# ---------------------------------------------------------------
# Spelled-out figures (verification round-2 Batch 2, item 4).
# Narration is written in words for TTS, so the digit scan
# saw NOTHING in "Sixty-three million in 1778, and nearly
# as much again in 1779" — the exact E18 wrong line read
# PASS with zero figures. Number words now extract and
# bind to ledger values exactly like digit figures.
# Extraction boundary, stated: a spelled number is a
# figure when it carries a scale (hundred/thousand/
# million/billion/trillion), is a teen/tens value (>= 10),
# is a percent, or is a unit (1-9) directly before a count
# noun ("five banks", "three dollars"). A bare unit with
# no count noun ("one of them", "two of the men" — wait,
# "two men" binds) is prose, not a figure: "one" the
# pronoun must not demand a ledger row. Ordinals
# (first/second/third) are not figures. Spelled years
# ("seventeen seventy-eight") are years, accounted like
# bare digit years, never figures.
# ---------------------------------------------------------------

_UNITS = {"zero": 0, "one": 1, "two": 2, "three": 3,
          "four": 4, "five": 5, "six": 6, "seven": 7,
          "eight": 8, "nine": 9}
_TEENS = {"ten": 10, "eleven": 11, "twelve": 12,
          "thirteen": 13, "fourteen": 14, "fifteen": 15,
          "sixteen": 16, "seventeen": 17, "eighteen": 18,
          "nineteen": 19}
_TENS = {"twenty": 20, "thirty": 30, "forty": 40,
         "fifty": 50, "sixty": 60, "seventy": 70,
         "eighty": 80, "ninety": 90}
_BIG_SCALES = {"thousand": 1e3, "million": 1e6,
               "billion": 1e9, "trillion": 1e12}
_SPELLED_COUNT_NOUNS = _COUNT_NOUNS | {
    "dollars", "cents", "percent", "years", "months",
    "days", "weeks", "hours", "minutes", "seconds",
    "times", "states", "votes", "ounces", "pounds",
    "tons", "miles", "acres", "barrels", "bushels",
    "shares", "notes", "coins", "members", "accounts",
    "loans", "branches", "firms", "companies",
    "families", "homes", "deaths", "lives", "people",
    "men", "women", "workers", "soldiers", "banks",
    "depositors", "customers", "bank", "dollar", "cent",
    "year", "month", "day", "week", "hour", "minute",
    "second", "state", "vote", "ounce", "pound", "ton",
    "mile", "acre", "barrel", "bushel", "share", "note",
    "coin", "member", "account", "loan", "branch",
    "firm", "company", "family", "home", "death", "life",
    "person", "man", "woman", "worker", "soldier",
    "depositor", "customer"}
_CENTURY_WORDS = {"fifteen": 15, "sixteen": 16,
                  "seventeen": 17, "eighteen": 18,
                  "nineteen": 19}


def _word_tokens(text):
    """[(word, start, end)] lowercased; hyphenated words
    split into adjacent tokens sharing the span edges."""
    toks = []
    for m in re.finditer(r"[A-Za-z]+(?:-[A-Za-z]+)*", text):
        pos = m.start()
        for part in m.group(0).split("-"):
            toks.append((part.lower(), pos,
                         pos + len(part)))
            pos += len(part) + 1
    return toks


def _parse_small(toks, i):
    """A <1000 group at toks[i]: (value, next_i,
    used_hundred) or None."""
    if i >= len(toks):
        return None
    word = toks[i][0]
    if word in _UNITS and _UNITS[word] > 0:
        if i + 1 < len(toks) and toks[i + 1][0] == "hundred":
            value = _UNITS[word] * 100
            j = i + 2
            if j < len(toks) and toks[j][0] == "and":
                j += 1
            rest = _parse_under100(toks, j)
            if rest is not None:
                value += rest[0]
                j = rest[1]
            return value, j, True
        return _UNITS[word], i + 1, False
    return _parse_under100(toks, i)


def _parse_under100(toks, i):
    if i >= len(toks):
        return None
    word = toks[i][0]
    if word in _TENS:
        value = _TENS[word]
        j = i + 1
        if j < len(toks) and toks[j][0] in _UNITS \
                and _UNITS[toks[j][0]] > 0:
            value += _UNITS[toks[j][0]]
            j += 1
        return value, j, False
    if word in _TEENS:
        return _TEENS[word], i + 1, False
    if word in _UNITS and _UNITS[word] > 0:
        return _UNITS[word], i + 1, False
    return None


def _parse_spelled(toks, i):
    """A spelled number at toks[i], or None.

    Returns dict(value, next_i, dec, scale, has_scale).
    Grammar: [minus] (half|quarter [a] big-scale |
    a/an (hundred|big-scale) [groups] | small groups with
    descending big scales | small point digit-words
    [big-scale]), optional percent tail."""
    j = i
    sign = 1.0
    if j < len(toks) and toks[j][0] in ("minus", "negative"):
        sign = -1.0
        j += 1
    if j >= len(toks):
        return None
    word = toks[j][0]
    if word in ("half", "quarter"):
        k = j + 1
        if k < len(toks) and toks[k][0] in ("a", "an"):
            k += 1
        if k < len(toks) and toks[k][0] in _BIG_SCALES:
            scale = _BIG_SCALES[toks[k][0]]
            frac = 0.5 if word == "half" else 0.25
            return {"value": sign * frac * scale,
                    "next_i": k + 1, "dec": 2,
                    "scale": scale, "has_scale": True}
        return None
    if word in ("a", "an"):
        k = j + 1
        if k < len(toks) and toks[k][0] == "hundred":
            value, nxt = 100, k + 1
            if nxt < len(toks) and toks[nxt][0] == "and":
                nxt += 1
            tail = _parse_under100(toks, nxt)
            if tail is not None:
                value += tail[0]
                nxt = tail[1]
            return _spelled_groups(toks, value, nxt, sign,
                                   hundred=True)
        if k < len(toks) and toks[k][0] in _BIG_SCALES:
            scale = _BIG_SCALES[toks[k][0]]
            return {"value": sign * scale, "next_i": k + 1,
                    "dec": 0, "scale": scale,
                    "has_scale": True}
        return None
    small = _parse_small(toks, j)
    if small is None:
        return None
    value, nxt, hundred = small
    # Decimal: "two point five million".
    if nxt < len(toks) and toks[nxt][0] == "point":
        digits = []
        k = nxt + 1
        while k < len(toks) and toks[k][0] in _UNITS:
            digits.append(str(_UNITS[toks[k][0]]))
            k += 1
        if digits:
            dec = len(digits)
            value = value + int("".join(digits)) / 10 ** dec
            scale = 1.0
            if k < len(toks) and toks[k][0] in _BIG_SCALES:
                scale = _BIG_SCALES[toks[k][0]]
                value *= scale
                k += 1
            return {"value": sign * value, "next_i": k,
                    "dec": dec, "scale": scale,
                    "has_scale": scale > 1.0}
    return _spelled_groups(toks, value, nxt, sign,
                           hundred=hundred)


def _spelled_groups(toks, value, nxt, sign, hundred=False):
    """Descending big-scale groups after a first small
    group: "sixty-three million", "one million two
    hundred thousand", "five hundred"."""
    total = 0.0
    last_scale = None
    scale_used = 1.0
    has_scale = hundred
    while True:
        if nxt < len(toks) and toks[nxt][0] in _BIG_SCALES:
            scale = _BIG_SCALES[toks[nxt][0]]
            if last_scale is not None and scale >= last_scale:
                break
            total += value * scale
            if scale_used == 1.0:
                scale_used = scale
            has_scale = True
            last_scale = scale
            nxt += 1
            if nxt < len(toks) and toks[nxt][0] == "and":
                nxt += 1
            small = _parse_small(toks, nxt)
            if small is None:
                value = None
                break
            value, nxt, hund = small
            has_scale = has_scale or hund
            continue
        total += value
        break
    return {"value": sign * total, "next_i": nxt,
            "dec": 0, "scale": scale_used,
            "has_scale": has_scale}


def _spelled_year(toks, i):
    """A spelled year at toks[i]: (value, next_i) or
    None. "seventeen seventy-eight", "nineteen oh five",
    "eighteen hundred" (not before a count noun), and
    "twenty twenty-six" in a date position."""
    if i >= len(toks):
        return None
    word = toks[i][0]
    prev = toks[i - 1][0] if i else ""
    nxt_word = lambda k: toks[k][0] if k < len(toks) \
        else ""
    if word in _CENTURY_WORDS:
        century = _CENTURY_WORDS[word] * 100
        rest = nxt_word(i + 1)
        if rest in ("oh", "zero") \
                and nxt_word(i + 2) in _UNITS:
            return century + _UNITS[nxt_word(i + 2)], i + 3
        if rest == "hundred" \
                and nxt_word(i + 2) not in \
                _SPELLED_COUNT_NOUNS:
            return century, i + 2
        under = _parse_under100(toks, i + 1)
        if under is not None and under[0] >= 10 \
                and nxt_word(under[1]) not in _BIG_SCALES \
                and nxt_word(under[1]) != "hundred":
            return century + under[0], under[1]
        return None
    if word == "twenty":
        # "twenty twenty-six" is not a quantity parse
        # (two adjacent figures); it is a year unless a
        # count noun/scale makes it data.
        under = _parse_under100(toks, i + 1)
        if under is not None and 10 <= under[0] <= 99 \
                and nxt_word(under[1]) not in \
                _SPELLED_COUNT_NOUNS \
                and nxt_word(under[1]) not in _BIG_SCALES:
            return 2000 + under[0], under[1]
    return None


def _spelled_scan(text):
    """(figures, years) spelled out in words; figure
    tuples match the digit scan's shape."""
    text = re.sub(r"\]\([^)]*\)", "]", text)
    toks = _word_tokens(text)
    figures = []
    years = []
    i = 0
    while i < len(toks):
        year = _spelled_year(toks, i)
        if year is not None:
            value, nxt = year
            years.append((text[toks[i][1]:toks[nxt - 1][2]],
                          float(value)))
            i = nxt
            continue
        parsed = _parse_spelled(toks, i)
        if parsed is None:
            i += 1
            continue
        nxt = parsed["next_i"]
        percent = nxt < len(toks) \
            and toks[nxt][0] == "percent"
        if percent:
            nxt += 1
        following = toks[nxt][0] if nxt < len(toks) else ""
        is_figure = parsed["has_scale"] or percent \
            or abs(parsed["value"]) >= 10 \
            or following in _SPELLED_COUNT_NOUNS
        if is_figure:
            figures.append((
                text[toks[i][1]:toks[nxt - 1][2]],
                parsed["value"], parsed["dec"],
                parsed["scale"]))
            i = nxt
        else:
            i += 1
    return figures, years


def spelled_figures_in(text):
    """Spelled-out figures: (written, value, dec, scale)."""
    return _spelled_scan(text)[0]


def years_in(text):
    """Bare years, digit or spelled, in date positions:
    (written, value). Each must be accounted for — a
    ledger claim stating it, or a date exemption."""
    return _digit_scan(text)[1] + _spelled_scan(text)[1]


_COMPARISON = re.compile(
    r"\b(?:nearly|almost|about|roughly|just)?\s*"
    r"as (?:much|many) again\b"
    r"|\b(?:nearly|almost|about|roughly)?\s*"
    r"(?:twice|double|triple|half) as (?:much|many)\b"
    r"|\b\w+ times as (?:much|many)\b"
    r"|\b(?:doubled|tripled|halved)\b"
    # Audit 2026-12-11 (ninth voice): bare "more" after a
    # scaled figure ("ninety-nine million more") is a
    # relative comparison the recognizer missed — the
    # numeric mismatch was enforced, the relational
    # meaning was not.
    r"|\b(?:hundred|thousand|million|billion|trillion)"
    r"\s+more\b"
    r"|\b\d[\d,.]*\s+more\b"
    # Red-team 2026-12-11: relative phrasings that crossed
    # the recognizer unaccounted — "half again as much",
    # "a third/quarter more", "rose by ninety-nine
    # million", "sixty-three million dollars more",
    # "more than sixty-three million", "quadrupled",
    # "three times larger", "one-third larger", "fifty
    # percent higher". Each is a claim about two figures.
    r"|\bhalf again as (?:much|many)\b"
    r"|\b(?:a|one)[-\s](?:half|third|quarter|fifth|sixth|"
    r"seventh|eighth|ninth|tenth)\s+"
    r"(?:more|larger|greater|higher|bigger|smaller|"
    r"lower|less)\b"
    r"|\b(?:rose|fell|grew|increased|decreased|dropped|"
    r"climbed|jumped|shrank|declined|gained|lost|"
    r"risen|fallen|grown)\s+by\s+"
    r"(?:[\w-]+\s+){0,2}(?:hundred|thousand|million|"
    r"billion|trillion|percent)\b"
    r"|\b(?:rose|fell|grew|increased|decreased|dropped|"
    r"climbed|jumped|shrank|declined|gained|lost)\s+by\s+"
    r"\d[\d,.]*\s*(?:%|percent)?\b"
    r"|\b(?:hundred|thousand|million|billion|trillion)"
    r"\s+(?:dollars\s+)?(?:more|less|fewer)\b"
    r"|\bmore than\s+(?:[\w-]+\s+)?"
    r"(?:hundred|thousand|million|billion|trillion)\b"
    r"|\bmore than\s+\d[\d,.]*\b"
    r"|\b(?:quadrupled|quintupled|sextupled)\b"
    r"|\b\w+\s+times\s+(?:larger|greater|higher|bigger|"
    r"more|smaller|lower|less)\b"
    r"|\b(?:[\w-]+\s+)?percent\s+"
    r"(?:higher|larger|greater|bigger|lower|smaller|"
    r"more|less)\b"
    r"|\b\d[\d,.]*\s*%\s+"
    r"(?:higher|larger|greater|bigger|lower|smaller|"
    r"more|less)\b"
    # Red-team 2026-12-11 (second report): "another
    # ninety-nine million", "an extra ninety-nine
    # million", "grew fivefold", "ninety-nine million
    # on top of that".
    r"|\b(?:another|an extra|extra)\s+(?:[\w-]+\s+)?"
    r"(?:hundred|thousand|million|billion|trillion)\b"
    r"|\b(?:another|an extra|extra)\s+\d[\d,.]*\b"
    r"|\b(?:two|three|four|five|six|seven|eight|nine|"
    r"ten|hundred)fold\b"
    r"|\b(?:hundred|thousand|million|billion|trillion)"
    r"\s+on top of that\b"
    r"|\b\d[\d,.]*\s+on top of that\b"
    # Red-team round 2: delta-frame phrasings that still
    # escaped — nearly double, up by half, fell short by
    # X, X shy of, two-thirds of, for every dollar, less
    # than/over/above X, cut in half, surged by X, X
    # higher/beyond/added, rose by roughly X, 1.5x.
    # A figure in a delta frame is a delta claim.
    r"|\b(?:nearly|almost|close to|just under|just over)"
    r"\s+(?:double|twice|triple|half)\b"
    r"|\b(?:up|down)\s+by\s+(?:half|a third|a quarter|"
    r"two[-\s]thirds)\b"
    r"|\bfell short(?: of that| of it)?\s+by\s+"
    r"(?:[\w-]+\s+){0,2}"
    r"(?:hundred|thousand|million|billion|trillion)\b"
    r"|\bfell short\s+by\s+\d[\d,.]*\b"
    r"|\b(?:hundred|thousand|million|billion|trillion)"
    r"\s+shy of\b"
    r"|\b\d[\d,.]*\s+shy of\b"
    r"|\b(?:two|three|four|five|six|seven|eight|nine)"
    r"[-\s](?:thirds|quarters|fifths|sixths|sevenths|"
    r"eighths|ninths|tenths)\s+of\b"
    r"|\bfor every\s+(?:dollar|cent|pound)\b"
    r"|\b(?:less than|over|above|below|under)\s+"
    r"(?:[\w-]+\s+){0,2}"
    r"(?:hundred|thousand|million|billion|trillion)\b"
    r"|\b(?:less than|over|above|below|under)\s+"
    r"\d[\d,.]*\s*(?:hundred|thousand|million|"
    r"billion|trillion)?\b"
    r"|\bcut in half\b"
    r"|\b(?:surged|swelled|ballooned|soared|plunged|"
    r"tumbled|slumped|expanded|contracted)\s+by\s+"
    r"(?:[\w-]+\s+){0,2}"
    r"(?:hundred|thousand|million|billion|trillion|"
    r"percent)\b"
    r"|\b(?:surged|swelled|ballooned|soared|plunged|"
    r"tumbled|slumped)\s+by\s+\d[\d,.]*\b"
    r"|\b(?:hundred|thousand|million|billion|trillion)"
    r"\s+(?:higher|greater|beyond|added|above|below)\b"
    r"|\b(?:hundred|thousand|million|billion|trillion)"
    r"\s+(?:had been|was|were)\s+added\b"
    r"|\b\d[\d,.]*\s*(?:million|billion|thousand)?\s+"
    r"(?:higher|greater|beyond)\b"
    r"|\b(?:rose|fell|grew|increased|decreased|dropped|"
    r"climbed|jumped)\s+by\s+"
    r"(?:roughly|some|about|nearly|almost|around)\s+"
    r"(?:[\w-]+\s+){0,2}"
    r"(?:hundred|thousand|million|billion|trillion)\b"
    r"|\b\d+(?:\.\d+)?\s*x\s+(?:that|as much|the)\b"
    r"|\bup\s+by\s+(?:[\w-]+\s+){0,2}"
    r"(?:hundred|thousand|million|billion|trillion)\b")


def comparisons_in(text):
    """Relative-comparison phrases ("nearly as much
    again", "twice as much", "doubled"): a comparison is
    a factual claim about two figures and must be
    accounted in the ledger, not floated past the figure
    scan — the E18 wrong-1779 line hid inside one."""
    return [re.sub(r"\s+", " ", m.group(0)).strip()
            for m in _COMPARISON.finditer(text.lower())]


def _matches(value, dec, scale, candidates):
    """Value binds a candidate at its own displayed
    precision: tolerance is half a unit of the last
    displayed digit at the declared scale (the anchor
    matcher's discipline)."""
    tol = 0.51 * (10 ** (-dec)) * scale + 1e-9
    # Duck verdict: displayed-precision tolerance alone
    # binds "$2 billion" to 1.6e9 (20% off). A narration
    # rounding that coarse must be a DECLARED spoken
    # figure; direct binding caps at 1% relative.
    if scale > 1.0:
        tol = min(tol, 0.01 * abs(value) + 1e-9)
    return any(abs(value - c) <= tol for c in candidates)


def x3_narration_numbers(narration, ledger_values,
                         spoken_figures=None,
                         comparisons=None,
                         accounted_years=None):
    """Every figure in the narration binds the claim
    ledger, directly or through a declared rounding
    whose exact value the ledger states.

    ledger_values: iterable of numbers the ledger states/
    designates. spoken_figures: manifest entries
    {exact, spoken, ...} — a narration figure equal to a
    declared spoken rounding binds only when that entry's
    exact value itself binds the ledger (a rounding of an
    unsourced number is still unsourced). Figures are
    digit AND spelled-out (verification round-2 Batch 2:
    narration is written in words for TTS, and the digit
    scan alone read the E18 wrong line as zero figures).
    comparisons: declared relative-comparison phrases
    accounted in the ledger; when supplied (X8 always
    supplies it), an undeclared comparison phrase fails.
    accounted_years: year values a ledger claim states or
    a date exemption covers; when supplied, a bare year
    in a date position that binds neither fails. The
    shadow CLI supplies ledger years; comparisons stay
    X8-judged because only the claim-verification
    artifact can name the accounting claim."""
    if narration is None or not str(narration).strip():
        return "INCOMPLETE", ["no narration supplied"]
    if ledger_values is None:
        return "INCOMPLETE", ["no claim ledger supplied"]
    candidates = [float(v) for v in ledger_values]
    figures = _figures_in(narration) \
        + spelled_figures_in(narration)
    years = years_in(narration) \
        if accounted_years is not None else []
    phrases = comparisons_in(narration) \
        if comparisons is not None else []
    if not candidates and (figures or years or phrases):
        return "INCOMPLETE", ["claim ledger states no values"]
    declared = []
    for entry in spoken_figures or []:
        if not isinstance(entry, dict):
            continue
        exact = entry.get("exact")
        spoken = entry.get("spoken")
        if isinstance(exact, (int, float)) \
                and isinstance(spoken, (int, float)) \
                and _matches(float(exact), 6, 1.0,
                             candidates):
            declared.append(float(spoken))
    findings = []
    for written, value, dec, scale in figures:
        if _matches(value, dec, scale, candidates) \
                or _matches(value, dec, scale, declared):
            continue
        findings.append(
            f"narration figure {written!r} binds no claim "
            "ledger value and no declared rounding of one")
    accounted = {float(y) for y in (accounted_years or [])}
    seen_years = set()
    for written, value in years:
        if value in seen_years:
            continue
        seen_years.add(value)
        if value in accounted or value in candidates:
            continue
        findings.append(
            f"narration year {written!r} is accounted by "
            "no claim-ledger claim and no date exemption")
    declared_phrases = {
        re.sub(r"\s+", " ", str(p)).strip().lower()
        for p in (comparisons or [])}
    for phrase in phrases:
        if phrase in declared_phrases:
            continue
        findings.append(
            f"narration comparison {phrase!r} is not "
            "accounted in the claim ledger — a relative "
            "claim about two figures needs its own "
            "verified ledger claim")
    return ("FAIL", findings) if findings else ("PASS", [])


def ledger_values_from_csv(text):
    """Numbers a claim-ledger.csv states: the claim_value
    column when present (designated values), else every
    number in the claim column. Source-column figures are
    never the row's own assertion."""
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)
    # Duck verdict: when the ledger carries a
    # claim_value column, ONLY designated values are
    # candidates — every digit token in every claim
    # cell (bare years included) made narration
    # "2,000 troops died" bind a "founded in 2000" row.
    designated = "claim_value" in (reader.fieldnames
                                   or [])
    values = []
    for row in rows:
        if designated:
            cell = (row.get("claim_value") or "").strip()
            if not cell:
                continue
        else:
            cell = (row.get("claim") or "")
        # Real ledgers carry unquoted commas inside
        # figures; DictReader parks the overflow under
        # the None key — it is part of the same cell.
        overflow = row.get(None) or []
        if overflow and (not designated or all(
                re.fullmatch(r"\d[\d.]*", part.strip())
                for part in overflow)):
            # Numeric overflow is the figure's own commas;
            # prose overflow is claim-cell pollution.
            cell = cell + "," + ",".join(overflow)
        # Neon: overflow columns polluted the designated
        # cell with claim-prose fragments; a designated
        # cell stands alone.
        for _w, value, _d, _s in _figures_in(cell):
            values.append(value)
        # A ledger claim written in words designates the
        # same value ("sixty-three million" in the claim
        # cell binds the narration's spelled figure).
        for _w, value, _d, _s in spelled_figures_in(cell):
            values.append(value)
        # Bare designated values the figure scan reads as
        # years (a count of 1837) still designate — but
        # only from a claim_value cell; a bare year in
        # claim prose is a date, not a candidate.
        if not designated:
            continue
        # Bare tokens only when the cell carries no
        # scale/money/percent figure — otherwise the
        # raw findall injected the unscaled 2.5 beside
        # 2.5e9 and "$2.5" bound "$2.5 billion" (Neon).
        if re.search(r"\$|%|\b(thousand|million|billion|"
                     r"trillion)\b|[MBKmbk](?![A-Za-z])",
                     cell):
            continue
        for tok in re.findall(r"-?\d[\d,]*(?:\.\d+)?",
                              cell):
            try:
                values.append(float(tok.replace(",", "")))
            except ValueError:
                pass
    return sorted(set(values))


def ledger_years_from_csv(text):
    """Years the claim ledger itself states, in the claim
    (or claim_value) cells of rows not removed/banned/
    rejected — a narration year one of those claims
    states is accounted; a year only a removed claim
    mentioned is not."""
    reader = csv.DictReader(io.StringIO(text))
    years = set()
    for row in reader:
        status = (row.get("status") or "").strip().casefold()
        if status in ("removed", "banned", "rejected"):
            continue
        for field in ("claim", "claim_value"):
            cell = row.get(field) or ""
            for _w, value in years_in(cell):
                years.add(value)
    return sorted(years)


def figure_year_pairing_problems(narration, ledger_text):
    """Figure+year pairing (external audit 2026-12-18):
    set-membership binding let a narration swap two
    claims' years — every figure and every year was
    individually accounted, both statements false. In a
    sentence stating exactly one ledger year, every
    ledger-bound figure must co-occur with that year in
    one ledger row. Multi-year sentences are skipped
    (cross pairs are legitimate there), so a swap inside
    one multi-year sentence, or within one multi-fact
    row, remains a residual the factual pass owns.
    Returns [(written_figure, year)] problems."""
    rows = []
    for row in csv.DictReader(io.StringIO(ledger_text)):
        status = (row.get("status") or "").strip().casefold()
        if status in ("removed", "banned", "rejected"):
            continue
        values, years = [], set()
        for field in ("claim", "claim_value"):
            cell = row.get(field) or ""
            overflow = row.get(None) or []
            if field == "claim" and overflow:
                cell = cell + "," + ",".join(overflow)
            values += [v for _w, v, _d, _s
                       in _figures_in(cell)]
            values += [v for _w, v, _d, _s
                       in spelled_figures_in(cell)]
            years |= {v for _w, v in years_in(cell)}
            for tok in re.findall(
                    r"-?\d[\d,]*(?:\.\d+)?", cell):
                try:
                    values.append(
                        float(tok.replace(",", "")))
                except ValueError:
                    pass
        rows.append((values, years))
    if not rows:
        return []
    all_values = [v for values, _y in rows for v in values]
    all_years = set().union(*(y for _v, y in rows))
    text = re.sub(r"^#.*$", "", narration, flags=re.M)
    problems = []
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        years = {v for _w, v in years_in(sentence)} \
            & all_years
        if len(years) != 1:
            continue
        year = next(iter(years))
        figures = _figures_in(sentence) \
            + spelled_figures_in(sentence)
        for written, value, dec, scale in figures:
            if value == year:
                continue
            if not _matches(value, dec, scale, all_values):
                continue
            if not any(year in row_years and _matches(
                    value, dec, scale, row_values)
                    for row_values, row_years in rows):
                problems.append((written, year))
    return problems


def _norm_topic(s):
    s = re.sub(r"[^a-z0-9 ]", " ", str(s).lower())
    s = re.sub(r"\s+", " ", s).strip()
    return re.sub(r"^the ", "", s)


def t5_catalogue(catalogue, topic, phase="committed"):
    """Catalogue state at topic commit / publication.

    committed: the episode's topic has left the queue and
    is not already published (a duplicate topic is the
    defect T5 maintenance prevents). published: the topic
    stands in `published` and not in the queue. Queue and
    published must never overlap, in either phase."""
    if not isinstance(catalogue, dict) \
            or not isinstance(catalogue.get("queue"), list) \
            or not isinstance(catalogue.get("published"),
                              list):
        return "INCOMPLETE", ["catalogue is malformed"]
    if not isinstance(topic, str) or not topic.strip():
        return "INCOMPLETE", ["no episode topic supplied"]
    want = _norm_topic(topic)
    if not want:
        return "INCOMPLETE", ["episode topic normalises "
                              "to empty"]
    # Neon: non-dict entries and empty-normalised
    # topics were silently skipped.
    for section in ("queue", "published"):
        for entry in catalogue[section]:
            if not isinstance(entry, dict) \
                    or not _norm_topic(
                        entry.get("topic", "")):
                return "INCOMPLETE", [
                    f"catalogue {section} carries a "
                    "malformed/empty topic entry"]
    queue = {_norm_topic(q.get("topic", ""))
             for q in catalogue["queue"]}
    published = set()
    for p in catalogue["published"]:
        published.add(_norm_topic(p.get("topic", "")))
        for alias in p.get("aliases") or []:
            if _norm_topic(alias):
                published.add(_norm_topic(alias))
    findings = []
    # Seventh verdict J: a reworded duplicate topic
    # passed exact-match. Token containment against
    # published topics with a shared number token is
    # a duplicate.
    want_tokens = set(want.split())
    for pub in published:
        pub_tokens = set(pub.split())
        if not want_tokens or not pub_tokens \
                or want == pub:
            continue
        smaller = min(len(want_tokens), len(pub_tokens))
        shared = want_tokens & pub_tokens
        if smaller >= 3 and len(shared) >= 0.8 * smaller \
                and any(tok.isdigit() for tok in shared):
            findings.append(
                f"topic {topic!r} is a reworded duplicate "
                f"of published {pub!r}")
    overlap = queue & published
    if overlap:
        findings.append(
            "catalogue queue and published overlap: "
            + ", ".join(sorted(overlap)))
    if phase == "committed":
        if want in queue:
            findings.append(
                f"committed topic {topic!r} still stands "
                "in the catalogue queue (T5 maintenance "
                "not done)")
        if want in published:
            findings.append(
                f"committed topic {topic!r} is already "
                "published — a duplicate episode")
    elif phase == "published":
        if want not in published:
            findings.append(
                f"published topic {topic!r} is not in the "
                "catalogue published list")
        if want in queue:
            findings.append(
                f"published topic {topic!r} still stands "
                "in the catalogue queue")
    else:
        return "INCOMPLETE", [f"unknown phase {phase!r}"]
    return ("FAIL", findings) if findings else ("PASS", [])


def v3_tts_route(journal_rows, alignment_route=None,
                 owner_manual=False,
                 owner_manual_evidence=None):
    """The narration route is the channel route: Gemini
    TTS, Charon, the settled style, groq_whisper
    alignment — or an EXPLICIT owner-manual alternative
    (NOT_APPLICABLE, named), never a silent fallback.
    Journal DISPATCH rows carry model/voice/style; rows
    without them cannot prove the route (INCOMPLETE)."""
    if owner_manual:
        ev = owner_manual_evidence
        if not (isinstance(ev, dict)
                and isinstance(ev.get("by"), str)
                and ev["by"].strip()
                and re.fullmatch(
                    r"[0-9a-f]{64}",
                    str(ev.get("narration_sha256", "")))):
            return "INCOMPLETE", [
                "owner-manual route declared without "
                "evidence {by, narration_sha256} — a "
                "flag is not evidence (seventh verdict J)"]
        return "NOT_APPLICABLE", [
            "owner-manual audio declared as the explicit "
            "alternative, evidence bound to narration "
            + ev["narration_sha256"][:12]]
    if not journal_rows:
        return "INCOMPLETE", ["no TTS journal rows supplied"]
    findings = []
    incomplete = False
    dispatches = [r for r in journal_rows
                  if isinstance(r, dict)
                  and r.get("status") == "DISPATCH"]
    if not dispatches:
        return "INCOMPLETE", [
            "TTS journal carries no DISPATCH rows — the "
            "route is unprovable"]
    for row in dispatches:
        model, voice, style = (row.get("model"),
                               row.get("voice"),
                               row.get("style"))
        if not model or not voice or style is None:
            incomplete = True
            findings.append(
                "TTS journal dispatch row lacks "
                "model/voice/style — route unprovable")
            continue
        if not re.fullmatch(r"gemini-[\w.-]+-tts", str(model)):
            findings.append(
                f"TTS model {model!r} is not the Gemini "
                "TTS route")
        if voice != CHANNEL_VOICE:
            findings.append(
                f"TTS voice {voice!r} is not the channel "
                f"voice {CHANNEL_VOICE!r}")
        if style != CHANNEL_STYLE:
            findings.append(
                f"TTS style {style!r} is not the settled "
                f"style {CHANNEL_STYLE!r}")
    if alignment_route is None:
        # Duck verdict: an unrecorded alignment route
        # read PASS; its absence is INCOMPLETE.
        incomplete = True
        findings.append(
            "alignment route not recorded — the "
            "groq_whisper half of the route is unproven")
    elif alignment_route != "groq_whisper":
        findings.append(
            f"alignment route {alignment_route!r} is not "
            "groq_whisper")
    if any("is not" in f for f in findings):
        return "FAIL", findings
    if incomplete:
        return "INCOMPLETE", findings
    return "PASS", []


def p2_channel_identity(channel_ids):
    """The upload token sees exactly Time And Ledger.
    The verdict form of youtube_upload.verify_channel,
    which keeps enforcing it inside the upload route."""
    if channel_ids is None:
        return "INCOMPLETE", ["channels.list not run"]
    if list(channel_ids) == [EXPECTED_CHANNEL_ID]:
        return "PASS", []
    return "FAIL", [
        f"token is bound to channel(s) {list(channel_ids)}, "
        f"not Time And Ledger ({EXPECTED_CHANNEL_ID})"]


def _binding_problems(binding):
    if not isinstance(binding, dict):
        return "no packet binding supplied"
    episode = binding.get("episode")
    if isinstance(episode, bool) \
            or not isinstance(episode, int) or episode <= 0:
        return f"episode {episode!r} is not a positive int"
    if not re.fullmatch(r"[0-9a-f]{64}",
                        str(binding.get("inputs_sha256", ""))):
        return "inputs_sha256 is not a SHA-256 hex digest"
    commit = binding.get("tool_commit")
    if not isinstance(commit, str) or not commit.strip():
        return "tool_commit is missing"
    return None


def _emit(rid, verdict, findings, binding=None):
    """Emit the exact verdict-document schema
    load_verdicts_doc accepts (Neon: the old shape was
    rejected on every run), carrying the packet binding
    {episode, inputs_sha256, tool_commit} release_check
    requires of every verdict document. Findings are
    structured rows under the check's own id;
    INCOMPLETE findings ride the incomplete channel.
    A missing/malformed binding refuses emission: an
    unbound verdict document is declaration, not
    evidence."""
    rows = [{"check_id": rid,
             "kind": "incomplete"
             if verdict == "INCOMPLETE" else "failure",
             "text": str(f)} for f in findings]
    doc = {
        "kind": "conversion_verdicts", "schema": 1,
        "verdicts": {rid: verdict},
        "findings": rows if verdict == "FAIL" else [],
        "incomplete": rows if verdict == "INCOMPLETE"
        else [],
        "unmapped": [],
    }
    problem = _binding_problems(binding)
    if problem:
        raise ValueError(
            "conversion verdict refused: " + problem
            + " — every verdict document binds "
            "{episode, inputs_sha256, tool_commit}")
    doc.update({k: binding[k] for k in
                ("episode", "inputs_sha256", "tool_commit")})
    print(json.dumps(doc, indent=2, sort_keys=True))
    return 0 if verdict in ("PASS", "NOT_APPLICABLE") else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    bound = argparse.ArgumentParser(add_help=False)
    bound.add_argument("--episode", type=int, required=True,
                       help="episode number the verdict "
                            "binds")
    bound.add_argument("--inputs-sha256", required=True,
                       help="packet inputs SHA-256 the "
                            "release record binds")
    bound.add_argument("--tool-commit", required=True,
                       help="toolchain commit the release "
                            "record binds")

    p = sub.add_parser("x5", parents=[bound])
    p.add_argument("--plan", required=True)
    p.add_argument("--source", action="append", default=[],
                   help="NAME=PATH (repeatable)")
    p.add_argument("--shotlist",
                   help="shotlist JSON: on-screen QuoteCard "
                        "quotes must be declared in the plan")

    p = sub.add_parser("x3", parents=[bound])
    p.add_argument("--narration", required=True)
    p.add_argument("--ledger", required=True)
    p.add_argument("--spoken-figures")

    p = sub.add_parser("t5", parents=[bound])
    p.add_argument("--catalogue", required=True)
    p.add_argument("--topic", required=True)
    p.add_argument("--phase", default="committed",
                   choices=("committed", "published"))

    p = sub.add_parser("v3", parents=[bound])
    p.add_argument("--journal", required=True)
    p.add_argument("--alignment-route")
    p.add_argument("--owner-manual", action="store_true")
    p.add_argument("--owner-manual-evidence",
                   help="JSON {by, narration_sha256}")

    p = sub.add_parser("p2", parents=[bound])
    p.add_argument("--channels-response", required=True,
                   help="channels.list API response JSON; "
                        "a typed channel id proves "
                        "nothing (seventh verdict J)")

    args = ap.parse_args(argv)
    binding = {"episode": args.episode,
               "inputs_sha256": args.inputs_sha256,
               "tool_commit": args.tool_commit}
    problem = _binding_problems(binding)
    if problem:
        ap.error("packet binding refused: " + problem)
    if args.cmd == "x5":
        plan = json.loads(Path(args.plan).read_text(
            encoding="utf-8"))
        sources = {}
        for spec in args.source:
            name, _, path = spec.partition("=")
            sources[name] = Path(path).read_text(
                encoding="utf-8", errors="ignore")
        on_screen = None
        if args.shotlist:
            doc = json.loads(Path(args.shotlist).read_text(
                encoding="utf-8"))
            on_screen = [
                ((s.get("props") or {}).get("quote") or {})
                .get("text")
                for s in doc.get("shots") or []
                if isinstance(s, dict)
                and s.get("template") == "QuoteCard"]
        return _emit(X5_ID, *x5_exact_quote(
            plan, sources, on_screen_quotes=on_screen), binding=binding)
    if args.cmd == "x3":
        spoken = None
        if args.spoken_figures:
            doc = json.loads(Path(
                args.spoken_figures).read_text(
                    encoding="utf-8"))
            spoken = doc.get("figures", doc) \
                if isinstance(doc, dict) else doc
        ledger_text = Path(args.ledger).read_text(
            encoding="utf-8")
        return _emit(X3_ID, *x3_narration_numbers(
            Path(args.narration).read_text(encoding="utf-8"),
            ledger_values_from_csv(ledger_text),
            spoken,
            accounted_years=ledger_years_from_csv(
                ledger_text)), binding=binding)
    if args.cmd == "t5":
        return _emit(T5_ID, *t5_catalogue(
            json.loads(Path(args.catalogue).read_text(
                encoding="utf-8")),
            args.topic, args.phase), binding=binding)
    if args.cmd == "v3":
        rows = [json.loads(ln) for ln in Path(args.journal)
                .read_text(encoding="utf-8").splitlines()
                if ln.strip()]
        ev = json.loads(args.owner_manual_evidence) \
            if args.owner_manual_evidence else None
        return _emit(V3_ID, *v3_tts_route(
            rows, args.alignment_route, args.owner_manual,
            owner_manual_evidence=ev), binding=binding)
    if args.cmd == "p2":
        doc = json.loads(Path(
            args.channels_response).read_text(
                encoding="utf-8"))
        ids = [item.get("id") for item in
               doc.get("items") or []
               if isinstance(item, dict)]
        return _emit(P2_ID, *p2_channel_identity(
            ids or None), binding=binding)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
