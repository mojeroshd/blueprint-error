#!/usr/bin/env python3
"""Word-sync audit — Frozen Format pilot iteration -03 (fail-closed).

For every KineticStatement shot in word-by-word mode, compares each
word's recorded reveal time (`statement.words[i].at`, shot-relative)
against the word's spoken onset in the ASR word timings of the sealed
narration master. A word may reveal at its onset, never meaningfully
before it (owner ruling: words appearing before they are spoken is
NOT correct) and not meaningfully after it.

Tolerances come from src/limits.json `gates`:
  word_sync_early_tolerance_s (default 0.05) — reveal may precede the
    ASR onset by at most this much (ASR onset jitter);
  word_sync_late_tolerance_s (default 0.20) — reveal may lag the onset
    by at most this much.

Matching: display tokens are paired with ASR atoms in order inside the
shot's episode window. Normalization lowercases and strips everything
non-alphanumeric, so punctuation variants pair (`it:` == `it,`). A
display token may consume several ASR atoms (`brand-new` == `brand` +
`new`, `tenpenny` == `ten` + `penny`). An ASR numeral atom expands to
word forms (`30%` -> `thirty`, `percent`); the first sub-token pairs
at the atom's onset, later sub-tokens of the same atom are
continuations and must fall inside the atom's span. A pure-punctuation
display token (an em dash) is unspoken: its `at` must equal the
previous token's `at`.

Library v2.5 (post-E9 fix build; shora 2026-11-24): three pairing
classes the v2.4 auditor could not express, each of which false-failed
E9's correct shotlist (94 pairings, zero real timing violations):
  (iv) SYMMETRIC DIGIT EXPANSION — a display digit token (`1944`,
       `$42.22`, `15`) expands with the SAME expand_atom used for ASR
       atoms, so a digit token pairs against the ASR's digit atom (or
       its spoken word atoms) form-for-form. A wrong digit against
       speech (`1944` displayed, `1945` spoken) still fails: the
       expanded forms differ.
  (v) GLUED ATOM SPLITTING — an ASR atom whose text contains spaces
       (`to $40`, `at $35.`) is split into sub-words BEFORE pairing,
       each sub-word carrying an evenly divided slice of the atom's
       span — the exact split the episode build performs when it
       derives display `at` values from the same atoms. A display
       token timed from a different split falls outside its
       sub-word's span and still fails.
  (vi) ADJUDICATED SPELLING VARIANTS — a display token may pair with
       a differently-spelled ASR form (`defences` vs `defenses`,
       `Connally` vs `connolly`) ONLY when the exact normalized pair
       is recorded in the episode's voice-stage adjudication record
       (--adjudications JSON: {"variants": [{"display": ..., "asr":
       ...}]}). There is no general allowlist: a variant with no
       record — or a pair the record does not name — still fails.
       The record is consumed by hash (the CLI prints its SHA-256;
       still_preflight binds it into the preflight record), so a
       record cannot be edited silently after the fact.

Also checks TOKEN INTEGRITY (one data entry per rendered token — the
-02 B6_C3 bug: a `certificates" —` entry containing a space shifted
every later word by one render slot and left the last token, `not.`,
timed by a silent fallback at 0) and CROSS-SHOT STALENESS (no shot's
last element `out` may extend past the next shot's first spoken word
+ 0.05 s — the stale-card class).

Run on the -02 shot list this audit MUST FAIL (B6_C3). Run on a
correct list it passes. Exit 0 = clean, 1 = violations.

Usage:
  word_sync_audit.py SHOTLIST.json --asr ASR_WORDS.json [--limits PATH]
                     [--adjudications VOICE_ADJUDICATIONS.json]
ASR file shape: {"words": [{"word": str, "start": s, "end": s}, ...]}
in EPISODE-absolute seconds; shot times in the list are also
episode-absolute (`start`), word `at` values are shot-relative.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_LIMITS = HERE.parent / "src" / "limits.json"
DEFAULT_SPEC = HERE.parent / "src" / "deliverable-spec.json"

# On-screen statement cap (owner 2026-12-15, correction
# round 2): a key-claim headline is at most 8 words — E21's
# longest fixed headline is 6 — headline:true or not. This
# is the ONE home of the cap; validate_shotlist reads it
# from here. A headline is judged on cap + narration
# overlap/run + group timing inside the shot; it is never
# exempt from judgement (the round-1 exemption is deleted).
STATEMENT_WORD_CAP = 8
_HEADLINE_STOPWORDS = frozenset({
    "the", "a", "an", "and", "or", "of", "to", "in", "on",
    "at", "by", "for", "with", "from", "that", "this",
    "it", "its", "was", "were", "are", "is", "not", "no",
    "did", "who", "how", "why", "what", "where", "when"})

# The ONE number grammar (v2.11, Class N): the tables, the
# value->words generator, the decade/ordinal forms and the
# conjunction rule live in number_normalizer.py. The private copies that stood here (the ONES/TENS
# tables, num_words' body, _DECADE_WORDS, _ORDINAL_WORD,
# _ABBREV, _conjunction_form) are DELETED — items 21/22/24
# are their defect record. What remains are delegating
# aliases under the established public names
# (validate_shotlist and narration_assembly consume num_words
# and expand_variants from this module).

_NORMALIZER = None

_ACOUSTIC = None


def _acoustic():
    """The acoustic-onset module (lib-2.16): loaded by file
    location and cached, exactly as _normalizer below —
    a copy of this module exec'd away from its home (the
    pinning suite's mutation harness) resolves the ONE
    acoustic_onsets.py through the import system instead,
    never a second copy."""
    global _ACOUSTIC
    if _ACOUSTIC is None:
        sibling = HERE / "acoustic_onsets.py"
        if sibling.is_file():
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "acoustic_onsets", sibling)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            _ACOUSTIC = mod
        else:
            import acoustic_onsets
            _ACOUSTIC = acoustic_onsets
    return _ACOUSTIC


def _normalizer():
    """The shared number normalizer (v2.11, Class N): loaded
    by file location and cached — every consumer resolves
    the ONE number_normalizer.py file. When this module has
    been copied away from its home (the pinning suite's
    mutation harness execs a mutated copy from a temp dir),
    the sibling file is absent and the ONE module resolves
    through the import system instead — never a second
    copy."""
    global _NORMALIZER
    if _NORMALIZER is None:
        sibling = HERE / "number_normalizer.py"
        if sibling.is_file():
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "number_normalizer", sibling)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            _NORMALIZER = mod
        else:
            import number_normalizer
            _NORMALIZER = number_normalizer
    return _NORMALIZER


nn = _normalizer()

_ALIGNMENT_TOOL = None


def _alignment_tool():
    """The sealed narration alignment tool (v2.11, Class
    M3): loaded by file location and cached, like the
    normalizer — consumed only when --alignment is given,
    so the default audit path never depends on it."""
    global _ALIGNMENT_TOOL
    if _ALIGNMENT_TOOL is None:
        sibling = HERE / "narration_alignment.py"
        if sibling.is_file():
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "narration_alignment", sibling)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            _ALIGNMENT_TOOL = mod
        else:
            import narration_alignment
            _ALIGNMENT_TOOL = narration_alignment
    return _ALIGNMENT_TOOL


def _scan_cross_shot_accounting(violations, shots,
                                scan_notes):
    """v2.11 (Class F): cross-shot accounting for the
    full-consumption scan. pair_shot's scan is deliberately
    per-shot and unconditional — the boundary exemption is
    deleted, so a form starting inside a shot and consumed
    by nothing IS charged there. At the EPISODE level,
    though, a charged form has three possible owners,
    decided by where its MIDPOINT falls (the module's
    straddle doctrine, the same rule the cross-shot
    staleness check and the alignment coverage use):
      - midpoint inside THIS shot's span: this shot's
        omission — the charge stands;
      - midpoint inside a NON-statement shot's span:
        document/photo/chart shots carry narration without
        displaying words, so the form is carried speech
        word_sync never demanded of any display — the
        charge is withdrawn;
      - midpoint inside ANOTHER statement shot's span: the
        charge stands UNLESS that shot's pairing actually
        consumed the form (the E9_52 shape — the next
        shot's first word, stamped a hair before the cut):
        the word IS shown on screen, one shot later.
    A sub-atom tail (item 23) is consumed by no shot, and
    its charge stands wherever it lands; a word omitted
    deep inside a shot is in its own midpoint span and
    stands. The E10 corpus is the evidence for the two
    withdrawals: 14 boundary forms, 8 consumed by the next
    statement shot, 6 carried by the following
    document/chart shot — and no genuine omission among
    them. Fully rescued shots lose the violation;
    partially rescued shots keep one naming only the
    unrescued forms."""
    if not scan_notes:
        return violations
    paired_ids = {n["sid"] for n in scan_notes}
    consumed = {n["sid"]: n["consumed"] for n in scan_notes}

    def owner_of(mid):
        for s in shots:
            if s["start"] <= mid < s["end"]:
                return s
        return None

    drop = set()
    replace = {}
    for note in scan_notes:
        forms = note["leftover_forms"]
        if not forms:
            continue
        sid = note["sid"]
        kept = []
        for f, astart, aend in forms:
            mid = (astart + aend) / 2
            owner = owner_of(mid)
            if owner is None or owner.get("shot_id") == sid:
                kept.append(f)
                continue
            oid = owner.get("shot_id")
            if oid not in paired_ids:
                continue  # carried by a non-statement shot
            if any(abs(astart - c) < 1e-6
                   for c in consumed.get(oid, ())):
                continue  # shown by the owning shot
            kept.append(f)
        if len(kept) == len(forms):
            continue
        msg = (f"{sid}: spoken forms not shown on screen: "
               f"{' '.join(f for f, *_ in forms)!r} "
               f"(speech the statement omits)")
        for idx, v in enumerate(violations):
            if v == msg:
                if kept:
                    replace[idx] = (
                        f"{sid}: spoken forms not shown on "
                        f"screen: {' '.join(kept)!r} "
                        f"(speech the statement omits)")
                else:
                    drop.add(idx)
                break
    return [replace.get(i, v)
            for i, v in enumerate(violations) if i not in drop]


def _alignment_cross_check(paired_by_shot, alignment,
                           late_tol, early_tol):
    """v2.11 (Class M3, item c; Class F, item 25):
    cross-validate the audit's own pairings against the
    SEALED narration alignment — the reference the cue
    builder cannot rewrite. The paired display tokens are
    grouped into canonical tokens by the alignment tool's
    replay (the ONE normalizer is the only grammar).

    Batch 5's form matched the episode's whole paired
    stream against the sealed stream with a DP that
    skipped narration tokens at cost 1 and reported
    nothing for them — necessary there, because statements
    excerpt the narration, but it left the common-mode
    hole item 25 names: a word the cue AND its Whisper
    atoms omitted together was skipped in silence, so the
    check consumed the very atoms it was built from.

    Class F closes it by changing the domain, not the
    matcher: the validation runs PER SHOT over the WHOLE
    shot's coverage (addendum-sol #2). For every audited
    statement shot, the sealed tokens whose onsets fall
    inside the shot's span are its coverage, and the
    shot's paired canonical tokens must account for ALL
    of them, in order, with agreeing onsets:
      - a sealed coverage token with no paired counterpart
        is omitted speech — it fails however perfectly the
        cue and the atoms agree with each other (the
        independence fixture; the stale-EARLY cue, whose
        sealed coverage runs past the statement's end);
      - a paired token with no sealed counterpart inside
        the shot, or whose paired onset disagrees with the
        sealed onset, is a stale cue in the other direction
        (stale-LATE) or a wrong narration cut.
    Sealed tokens outside every audited shot's span —
    speech carried by document/quote shots — are not
    word_sync's coverage and are skipped by construction;
    the per-shot domain is what makes the accounting
    exact. The matcher stays an onset-guided monotone DP
    (narration repeats phrases; a text-only matcher aligns
    a repeated block to its first occurrence and
    manufactures onset disagreements — the E10 corpus
    run's 'to' at 79.11s vs the sealed 52.48s).

    Coverage ownership is by the token's MIDPOINT, the
    module's own straddle doctrine (the cross-shot
    staleness check picks the next shot's first word the
    same way, harvest-5 F15): a word stamped a few
    hundredths before a frame-quantized cut but ending
    substantively inside the next shot IS the next shot's
    word, and a word merely ending at the cut is the
    current shot's last word. The E10 corpus run is the
    evidence: onset ownership flags 8 boundary tokens in
    5 shots (a sentence's first word stamped 0.01 s before
    its shot's start; the next sentence's first word
    0.007 s before this shot's end), every one owned
    cleanly by midpoint — except one: E10_46's "One" is a
    0.02 s point stamp whose midpoint lands 0.0008 s
    before its shot's start. So each shot's matchable set
    is its core (midpoints inside the span) PLUS a fringe
    of early_tol beyond each edge — the audit's own
    frame-slop tolerance, the same allowance the pairing's
    start edge runs on. Fringe membership only lets a
    shot's pairing account for its own straddling words;
    an omission is charged solely to a token's CORE owner,
    and even then it is withdrawn when an adjacent audited
    shot's display actually paired the token (the word is
    on screen; the boundary, not the display, was
    ambiguous). A token omitted deep inside a shot — the
    independence shape — has no such rescue."""
    na = _alignment_tool()
    a_tokens = alignment.get("tokens") \
        if isinstance(alignment, dict) else None
    if not isinstance(a_tokens, list):
        # Fail closed with a named violation, never a crash:
        # a sealed alignment without its token list cannot
        # cross-check anything (absence is never a pass).
        return ["sealed alignment: record carries no tokens "
                "list — the alignment cross-check cannot run"]

    def midpoint(t):
        return (t["onset"] + t["end"]) / 2

    # First pass: match every shot against its demanded set
    # (core + fringe), recording which sealed tokens (by
    # global index) each shot accounted for.
    per_shot = []
    for shot, paired in paired_by_shot:
        spans = na.canonical_spans([t for t, _ in paired])
        stream = [(tok, paired[i0][1])
                  for tok, i0, _i1 in spans]
        core = [gi for gi, t in enumerate(a_tokens)
                if t.get("onset") is not None
                and shot["start"] <= midpoint(t) < shot["end"]]
        fringe = [gi for gi, t in enumerate(a_tokens)
                  if t.get("onset") is not None
                  and (shot["start"] - early_tol <= midpoint(t)
                       < shot["start"]
                       or shot["end"] <= midpoint(t)
                       < shot["end"] + early_tol)]
        demanded = sorted(core + fringe)
        sealed = [a_tokens[gi] for gi in demanded]
        s_stream = [t["token"] for t in sealed]
        n, m = len(stream), len(s_stream)
        SKIP_A, BAD_ONSET, SKIP_S = 1, 50, 100
        INF = float("inf")

        def match_cost(i, j):
            if stream[i][0] != s_stream[j]:
                return INF
            onset, sealed_onset = stream[i][1], \
                sealed[j].get("onset")
            if onset is None or sealed_onset is None:
                return 0
            return 0 if abs(onset - sealed_onset) \
                <= late_tol + 1e-9 else BAD_ONSET

        dp = [[0] * (m + 1) for _ in range(n + 1)]
        for j in range(1, m + 1):
            dp[0][j] = j * SKIP_A
        for i in range(1, n + 1):
            dp[i][0] = i * SKIP_S
            for j in range(1, m + 1):
                dp[i][j] = min(
                    dp[i][j - 1] + SKIP_A,
                    dp[i - 1][j] + SKIP_S,
                    dp[i - 1][j - 1] + match_cost(i - 1, j - 1))
        matched = {}
        bad_onset = set()
        i, j = n, m
        while i > 0 or j > 0:
            if i > 0 and j > 0 \
                    and match_cost(i - 1, j - 1) != INF \
                    and dp[i][j] == dp[i - 1][j - 1] \
                    + match_cost(i - 1, j - 1):
                matched[i - 1] = j - 1
                if match_cost(i - 1, j - 1) == BAD_ONSET:
                    bad_onset.add(i - 1)
                i, j = i - 1, j - 1
            elif j > 0 and dp[i][j] == dp[i][j - 1] + SKIP_A:
                j -= 1
            elif i > 0:
                i -= 1
            else:
                j -= 1
        per_shot.append({
            "shot": shot, "stream": stream, "demanded": demanded,
            "sealed": sealed, "core": set(core),
            "matched": matched, "bad_onset": bad_onset,
            "accounted": {demanded[jj] for jj in matched.values()},
        })
    # Second pass: report, with the adjacent-shot rescue for
    # core omissions.
    problems = []
    for k, rec in enumerate(per_shot):
        shot = rec["shot"]
        sid = shot.get("shot_id", "?")
        neighbours = set()
        if k > 0:
            neighbours |= per_shot[k - 1]["accounted"]
        if k + 1 < len(per_shot):
            neighbours |= per_shot[k + 1]["accounted"]
        matched_local = set(rec["matched"].values())
        for jj, gi in enumerate(rec["demanded"]):
            if jj in matched_local or gi not in rec["core"]:
                continue
            if gi in neighbours:
                continue
            t = rec["sealed"][jj]
            problems.append(
                f"{sid}: sealed alignment: narration "
                f"word {t['token']!r} spoken at "
                f"{t['onset']:.2f}s inside this shot is "
                f"not shown — a cue or atom stream "
                f"omitting it proves nothing against "
                f"the sealed alignment (v2.11, Class F, "
                f"item 25)")
        for i, (tok, onset) in enumerate(rec["stream"]):
            jj = rec["matched"].get(i)
            if jj is None:
                problems.append(
                    f"{sid}: sealed alignment: statement "
                    f"token {i} {tok!r} does not match the "
                    f"sealed narration alignment's coverage "
                    f"of this shot (stale shotlist or wrong "
                    f"narration cut)")
            elif i in rec["bad_onset"]:
                problems.append(
                    f"{sid}: sealed alignment: token "
                    f"{tok!r} paired at onset {onset:.2f}s "
                    f"disagrees with the sealed narration "
                    f"alignment's onset "
                    f"{rec['sealed'][jj].get('onset'):.2f}s")
    return problems

ONES = nn.ONES_WORDS
TENS = nn.TENS_WORDS
_NUMBER_WORDS = nn.NUMBER_WORDS
_NUMBER_TAIL_WORDS = nn.NUMBER_TAIL_WORDS


def num_words(n: int) -> list[str]:
    """Spoken word forms for a non-negative integer — the
    shared normalizer's generator (v2.11, Class N), kept
    under its established name: validate_shotlist builds
    its number-word set from this function, and the v2.6
    uniform-recursion fix (a display "$12,500" expands to
    the full spoken form at any magnitude) lives in the
    generator itself."""
    return nn.words_for_int(n)


def canonical_sequence(text):
    """The shared normalizer's canonical token stream for a
    text (the Class N parity surface)."""
    return nn.canonical_tokens(text)


# Cyrillic -> Latin transliteration (v2.7, harvest-5 F10 /
# harvest-6 RT-08): a non-Latin display token must normalise to a
# COMPARABLE form, never to '' — the v2.6 norm kept only
# [a-z0-9'], so "привет" emptied and failed as unspoken while
# "НЕТ" emptied and silently RODE the previous word (a false
# PASS in one direction, a false FAIL in the other). With
# transliteration, "привет" pairs with the ASR's "privet" (the
# designed spoken case) and an unspoken "НЕТ" is a real token
# that fails pairing on its own merits.
_CYRILLIC = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e",
    "ё": "e", "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k",
    "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "у": "u", "ф": "f", "х": "h", "ц": "ts",
    "ч": "ch", "ш": "sh", "щ": "shch", "ъ": "", "ы": "y", "ь": "",
    "э": "e", "ю": "yu", "я": "ya",
}


def norm(s: str) -> str:
    """Token identity form. v2.6 (red-team A2): the apostrophe is
    SIGNIFICANT — the v2.5 form stripped it, so "We'll" and "Well"
    (and "it's"/"its", "they're"/"their") normalised to the same
    string and a script typo paired clean against different
    speech. Curly apostrophes fold to straight ones first (a
    representation difference between the two pipelines, not an
    identity difference — the L393 symmetry rule).

    v2.7 (harvest-5 F9/F10, harvest-6 RT-08): Unicode-aware —
    accented letters fold to their base letter ("café" -> "cafe",
    the ASR's own form) instead of being stripped ("caf"), and
    Cyrillic transliterates to Latin; any other script's letters
    survive as themselves. A token carrying letters therefore
    never normalises to '' again."""
    import unicodedata
    s = s.lower().replace("’", "'").replace("‘", "'")
    # Compose before transliterating (CR PR #8 review
    # 6431424242): decomposed й (и + U+0306) must reach
    # the Cyrillic map as й -> y, not lose its breve to
    # the accent strip below and read as и -> i.
    s = unicodedata.normalize("NFC", s)
    s = "".join(_CYRILLIC.get(c, c) for c in s)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return "".join(c for c in s if c.isalnum() or c == "'")


def headline_tokens(text) -> list[str]:
    """Normalised headline/ASR tokens, in order (CR PR
    #8 review 6430401364): pieces split on anything
    that is not a letter/digit (an internal apostrophe
    stays), each piece through norm — CAFÉ -> cafe,
    matching the ASR's own form. The ASCII
    [a-z0-9']+ tokenisation this replaces turned
    CAFÉ into "caf", so a spoken-but-mistimed
    accented headline matched no ASR word, dropped
    from the coverage denominator as "unspoken", and
    word-sync PASSed on the remaining groups. This
    is the ONE headline tokenisation: the anchor
    matcher, the diagram-title matcher, the
    transcript-overlap check and still_preflight's
    spoken-in-shot exemption all read it.

    Combining marks are stripped BEFORE splitting
    (CR PR #8 review 6431004957): canonically
    equivalent decomposed text (RE + U+0301 + SERVE)
    split at the combining accent into ["re",
    "serve"] while composed RÉSERVE gave ["reserve"],
    so a spoken-but-mistimed accented group failed
    headline matching and dropped from the coverage
    denominator. Word separators survive the strip,
    so token boundaries are unchanged.

    Cyrillic transliterates BEFORE that strip (CR PR
    #8 review 6431424242): NFD decomposes Й into
    И + breve, so stripping first turned КРАЙ into
    "krai" and it never matched the ASR's "kray".
    Composing first also folds a decomposed й back
    to the letter the map knows."""
    import unicodedata
    composed = unicodedata.normalize(
        "NFC", str(text or "").lower())
    transliterated = "".join(
        _CYRILLIC.get(c, c) for c in composed)
    decomposed = unicodedata.normalize(
        "NFD", transliterated)
    stripped = "".join(
        c for c in decomposed
        if not unicodedata.combining(c))
    return [norm(piece) for piece in re.findall(
        r"[^\W_]+(?:'[^\W_]+)*", stripped,
        flags=re.UNICODE)]


def headline_content_words(text) -> set[str]:
    """Content words of a headline/title text: the
    normalised tokens of length >= 3 that are not
    stopwords — the set anchor matching binds to."""
    return {w for w in headline_tokens(text)
            if len(w) >= 3
            and w not in _HEADLINE_STOPWORDS}


def expand_atom(word: str, nxt: str = None,
                nxt2: str = None) -> list[str]:
    """Atom or display token -> spoken word forms (normalized).

    ONE expansion shared by the ASR side and the display side
    (v2.5 symmetric digit pairing): a leading `$` and trailing
    sentence punctuation are stripped for the numeric test, so
    `$42.22`, `42.22` and the ASR atom `$42.22` all expand alike;
    the decimal part expands as `point` + digit words, so a wrong
    decimal digit against speech still differs and fails.

    v2.11 (Class N): the forms come from the shared
    normalizer — decades (incl. the bare '70s/'60s forms and
    "1000s", item 24), ordinals, and contractions, whose 's
    expands by following-word context (nxt / nxt2 — the next
    display token, or the next ASR atom part; item 21). An
    undecidable 's returns the identity form: it pairs by
    identity only, never by both readings."""
    core = word.strip()
    if core.startswith("$"):
        core = core[1:]
    core = core.rstrip(".,;:!?")
    lowered = core.lower()
    m_ord = re.fullmatch(r"(\d+)(st|nd|rd|th)", lowered)
    if m_ord:
        return nn.ordinal_forms(int(m_ord.group(1)))
    if nn.ns_value(lowered) is not None:
        return [norm(w) for w in nn.ns_variants(lowered)[0]]
    if "'" in lowered:
        forms = nn.contraction_forms(lowered, nxt, nxt2)
        if forms is not None:
            return [norm(w) for w in forms]
        return [norm(word)]
    if norm(word) in nn.ABBREV:
        return [nn.ABBREV[norm(word)]]
    m = re.fullmatch(r"(\d[\d,]*)(\.\d+)?(%)?", core)
    if m and core[0].isdigit():
        from decimal import Decimal
        value = Decimal(core.rstrip("%").replace(",", ""))
        forms = [norm(w) for w in nn.words_for_decimal(value)]
        if m.group(3):
            forms.append("percent")
        return forms
    return [norm(word)]


def expand_variants(word: str, nxt: str = None,
                    nxt2: str = None) -> list[list[str]]:
    """Every legitimate spoken expansion of a display token
    (v2.7, harvest-6 F-5 / RT-09). The canonical form comes
    first; the hundred-form, year-form and conjunction form
    follow where they apply — all generated by the shared
    normalizer (v2.11, Class N), including the decade and
    plural forms of Ns tokens ("1000s" generates "thousands"
    as well as the decade forms) and the identity form of a
    contraction (an ASR atom may carry the contraction
    itself). Pairing accepts ANY variant — all are things a
    narrator actually says — and a failure advances the
    cursor by the SHORTEST variant, so a genuinely wrong
    number costs exactly one violation instead of eating the
    following words (the v2.6 cascade)."""
    variants = [expand_atom(word, nxt, nxt2)]
    core = word.strip()
    if core.startswith("$"):
        core = core[1:]
    core = core.rstrip(".,;:!?%")
    lowered = core.lower()
    ns = nn.ns_variants(lowered)
    if ns is not None:
        for form in ns:
            form = [norm(w) for w in form]
            if form not in variants:
                variants.append(form)
        return variants
    if "'" in lowered \
            and nn.contraction_forms(lowered, nxt, nxt2) is not None:
        identity = [norm(word)]
        if identity not in variants:
            variants.append(identity)
        return variants
    if re.fullmatch(r"\d[\d,]*", core):
        n = int(core.replace(",", ""))
        for form in nn.spoken_variants_for_int(n):
            form = [norm(w) for w in form]
            if form not in variants:
                variants.append(form)
    return variants


def asr_form_stream(win_words):
    """ASR atoms in the window -> flat spoken-form stream.

    Each entry: (form, span_start, span_end, sub_index, n_sub) where
    the span is the (sub-)atom's OWN slice of time. Glued multi-word
    atoms are split on whitespace first, the atom's span divided
    evenly across its parts — the build's own split rule, so a
    display `at` derived from that split lands on the same slice the
    auditor reconstructs (v2.5 class (v)).
    """
    parts_all = []
    for w in win_words:
        parts = w["word"].split()
        if not parts:
            continue
        step = (w["end"] - w["start"]) / len(parts)
        for k, part in enumerate(parts):
            parts_all.append((part, w["start"] + k * step,
                              w["start"] + (k + 1) * step))
    forms = []
    for idx, (part, p_start, p_end) in enumerate(parts_all):
        # v2.11 (Class N): each part expands with the NEXT
        # parts as its following-word context — the shared
        # normalizer's 's rule decides from them, exactly as
        # the display side decides from the next tokens.
        nxt = parts_all[idx + 1][0] if idx + 1 < len(parts_all) \
            else None
        nxt2 = parts_all[idx + 2][0] if idx + 2 < len(parts_all) \
            else None
        fs = expand_atom(part, nxt, nxt2)
        for j, f in enumerate(fs):
            forms.append((f, p_start, p_end, j, len(fs)))
    return forms


def _spelling_variant(d, a):
    """Same word, variant spelling: shared initial and
    edit distance within a third of the longer form
    (cheque/check, organised/organized). Gold/Silver
    fails both."""
    if not d or not a or d[0] != a[0]:
        return False
    # Levenshtein, bounded small inputs.
    prev = list(range(len(a) + 1))
    for i, cd in enumerate(d, 1):
        cur = [i]
        for j, ca in enumerate(a, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                           prev[j - 1]
                           + (cd != ca)))
        prev = cur
    return prev[-1] <= max(2, max(len(d), len(a)) // 3)


def load_adjudications(path):
    """Load a voice-stage adjudication record (v2.5 class (vi)).

    Returns (variant_pairs, sha256_hex): variant_pairs is a set of
    (display_norm, asr_norm) tuples. The file's hash is returned so
    callers can bind the exact record they consumed. A malformed
    record raises ValueError — the audit fails closed rather than
    guessing at a record it cannot parse.
    """
    import hashlib
    raw = Path(path).read_bytes()
    doc = json.loads(raw.decode("utf-8"))
    # Seventh verdict E: the sidecar was a self-waiver —
    # any pair (Gold<->Silver) erased a violation. The
    # record must name its owner and bind the narration
    # it adjudicates, and a variant must be a spelling
    # variant of the same word, never a different word.
    import re as _re
    if not (isinstance(doc.get("owner"), str)
            and doc["owner"].strip()):
        raise ValueError(
            f"adjudication record {path}: names no owner "
            "— an anonymous sidecar cannot adjudicate a "
            "core check")
    if not _re.fullmatch(r"[0-9a-f]{64}",
                         str(doc.get("narration_sha256",
                                     ""))):
        raise ValueError(
            f"adjudication record {path}: carries no "
            "narration_sha256 binding — adjudication "
            "must bind the narration it judges")
    pairs = set()
    for v in doc.get("variants") or []:
        d, a = norm(str(v["display"])), norm(str(v["asr"]))
        if not d or not a or d == a:
            raise ValueError(
                f"adjudication record {path}: bad variant entry {v!r}")
        if not _spelling_variant(d, a):
            raise ValueError(
                f"adjudication record {path}: {d!r} and "
                f"{a!r} are different words, not spelling "
                "variants — adjudication cannot rename "
                "the narration")
        pairs.add((d, a))
    if not pairs:
        raise ValueError(
            f"adjudication record {path}: no variants recorded")
    return pairs, hashlib.sha256(raw).hexdigest()


def pair_shot(shot, asr_words, variants=frozenset()):
    """The 3-value pairing (the established caller contract).
    The incompletes pair_shot_full reports are dropped here;
    audit() uses the full form. (v2.11, Class F: the
    terminal carry no longer routes to the incomplete
    channel — the flush is unconditional, a problem — so
    nothing a caller must see is dropped any more.)"""
    pairs, problems, entries, _incomplete = pair_shot_full(
        shot, asr_words, variants)
    return pairs, problems, entries


def pair_shot_full(shot, asr_words, variants=frozenset()):
    pairs, problems, entries, incomplete, _lf = \
        _pair_shot_full_impl(shot, asr_words, variants)
    return pairs, problems, entries, incomplete


def _pair_shot_full_impl(shot, asr_words, variants=frozenset()):
    """Pair display tokens with ASR onsets.

    Returns (pairs, problems, token_entries): pairs = list of dicts
    per display token {token, onset (episode-abs or None),
    continuation (bool), atom_end, failed}; problems = list of
    strings; token_entries = the words[] entries aligned 1:1 with
    the statement's tokens. `variants` is the set of adjudicated
    (display_norm, asr_norm) spelling pairs from the episode's
    voice-stage adjudication record (v2.5 class (vi)); empty by
    default — an unrecorded variant never pairs.

    v2.7 changes (harvest-5 F5/F8/F10/F13, harvest-6 RT-02/F-5):
    entry-only punctuation RIDES the previous token by design (it
    is separated before the integrity check, not counted as a
    token); the ASR window selects atoms by span OVERLAP and
    drops the previous shot's tail forms; numeric tokens pair
    against every legitimate spoken variant; and every spoken
    form starting inside the shot must be consumed — a leftover
    is a violation, not silence.

    The impl additionally returns the leftover forms as
    (form, start, end) tuples: audit() runs a cross-shot
    accounting pass over them (a form another shot's
    display consumed, or one carried by a non-statement
    shot's span, is not this shot's omission — see
    _scan_cross_shot_accounting). pair_shot_full keeps the
    established 4-value contract for every other caller.
    """
    st = shot["props"]["statement"]
    tokens = st["text"].split()
    entries = st["words"]
    problems = []
    incomplete = []
    token_entries = []
    riders = []
    k = 0
    integrity_ok = True
    for t in tokens:
        if k < len(entries) and entries[k]["text"] == t:
            token_entries.append(entries[k])
            k += 1
            continue
        # Entry-only punctuation between here and the token's own
        # entry rides the previous token (F10): allowed only when
        # it carries no letters/digits of its own.
        while (k < len(entries) and norm(entries[k]["text"]) == ""
               and entries[k]["text"] != t):
            riders.append((len(token_entries) - 1, entries[k]))
            k += 1
        if k < len(entries) and entries[k]["text"] == t:
            token_entries.append(entries[k])
            k += 1
            continue
        integrity_ok = False
        break
    if integrity_ok:
        while k < len(entries) and norm(entries[k]["text"]) == "":
            riders.append((len(token_entries) - 1, entries[k]))
            k += 1
        if k != len(entries):
            integrity_ok = False
    if not integrity_ok:
        problems.append(
            f"token integrity: words[] entries do not align with the "
            f"{len(tokens)} rendered tokens")
        return [], problems, [], incomplete, []
    for prev_i, r in riders:
        if prev_i < 0 or abs(r["at"] - token_entries[prev_i]["at"]) > 0.05:
            problems.append(
                f"token integrity: entry-only punctuation {r['text']!r} "
                f"at {r['at']} does not ride the previous word")
    win = [w for w in asr_words
           if w["end"] > shot["start"] - 0.1
           and w["start"] <= shot["end"] + 0.5]
    forms = asr_form_stream(win)
    # The previous shot's tail: a leading form that ENDS at or
    # before this shot starts AND began before the window edge
    # is the previous shot's speech (F13's overlap window admits
    # it; it is dropped, never paired or counted as a leftover).
    # A form beginning inside the window edge may be this shot's
    # own first word, stamped a few frames before the cut
    # (E9_52's "The", 0.087 s early) and is kept.
    while forms and forms[0][2] <= shot["start"] \
            and forms[0][1] < shot["start"] - 0.1:
        forms.pop(0)
    # A leading form that starts before the shot and cannot
    # begin the first spoken token's match is the previous
    # shot's last word straddling the cut (E9_47's "ounce"
    # before "On the ...") — dropped. One that CAN begin the
    # match is this shot's own first word (F13's "vault") and
    # stays. "Can begin" uses the pairing's own semantics: the
    # form must be a prefix of the token's identity form (or
    # the head of a numeric variant's expansion).
    first_idx = next((ix for ix, t in enumerate(tokens) if norm(t)),
                     None)
    first_tok = tokens[first_idx] if first_idx is not None else None
    if first_tok is not None:
        nt0 = norm(first_tok)
        fc1 = tokens[first_idx + 1] if first_idx + 1 < len(tokens) \
            else None
        fc2 = tokens[first_idx + 2] if first_idx + 2 < len(tokens) \
            else None
        if expand_atom(first_tok, fc1, fc2) != [nt0]:
            heads = {v[0] for v in expand_variants(first_tok, fc1, fc2)
                     if v}
            can_start = lambda f: f in heads or any(
                "".join(v).startswith(f)
                for v in expand_variants(first_tok, fc1, fc2))
        else:
            can_start = lambda f: nt0.startswith(f)
        while forms and forms[0][1] < shot["start"] \
                and not can_start(forms[0][0]):
            forms.pop(0)
    # Currency-unit spans (v2.7): Whisper folds the spoken unit
    # into the symbol — the atom "$35." is spoken "thirty-five
    # DOLLARS", and its expansion carries no 'dollars' form. A
    # display 'dollars' token after the amount pairs against
    # the $ atom itself; a spoken 'dollars' form after a $
    # amount is the amount's own unit. Spans of $-bearing ASR
    # parts are collected so either direction is recognised.
    _UNIT_WORDS = {"$": ("dollar", "dollars"),
                   "£": ("pound", "pounds"),
                   "€": ("euro", "euros")}
    dollar_spans = []
    for w in win:
        parts = w["word"].split()
        if not parts:
            continue
        step = (w["end"] - w["start"]) / len(parts)
        for k, part in enumerate(parts):
            for sym, units in _UNIT_WORDS.items():
                if sym in part:
                    dollar_spans.append(
                        (w["start"] + k * step,
                         w["start"] + (k + 1) * step, units))
    pairs = []
    cur = 0
    carry = None  # remainder of a form split across two tokens
    pending_unit = None  # (onset, atom_end, unit words)
    for i, tok in enumerate(tokens):
        nt = norm(tok)
        if nt == "":
            pairs.append({"token": tok, "onset": None, "continuation": False,
                          "atom_end": None, "frac": 0.0})
            continue
        if pending_unit is not None and nt in pending_unit[2]:
            pairs.append({"token": tok, "onset": pending_unit[0],
                          "continuation": True,
                          "atom_end": pending_unit[1], "frac": 1.0,
                          "unit": True})
            pending_unit = None
            continue
        pending_unit = None
        _nxt_raw = tokens[i + 1] if i + 1 < len(tokens) else None
        _nxt2_raw = tokens[i + 2] if i + 2 < len(tokens) else None
        expected = expand_atom(tok, _nxt_raw, _nxt2_raw)
        digits = re.sub(r"\D", "", tok)
        pure_int = bool(digits) and "." not in tok and "%" not in tok
        if expected != [nt] or (pure_int and nt == digits):
            # Numeric/currency display token (v2.5 class (iv)): the
            # next ASR forms must equal one of the token's legitimate
            # spoken expansions exactly — form-for-form, so a wrong
            # digit against speech fails here (v2.7: hundred-form
            # and year-form variants count as legitimate speech).
            matched = None
            # Digit-string identity: an ASR digit atom ("11-615")
            # and the display's digit token ("11615") are the
            # same number written two ways — the digits ARE the
            # check (a wrong digit differs exactly).
            if pure_int and cur < len(forms) \
                    and forms[cur][0] == digits:
                matched = (forms[cur:cur + 1],)
            for variant in (expand_variants(tok, _nxt_raw, _nxt2_raw)
                            if not matched else []):
                # Form-for-form first; then by concatenation —
                # an ASR atom like "twenty-nine." expands to the
                # single form "twentynine", the same speech as
                # the variant's [twenty, nine] (harvest-6 RT-09).
                window = forms[cur:cur + len(variant)]
                if window and [f for f, *_ in window] == variant:
                    matched = (window,)
                    break
                target = "".join(variant)
                acc = ""
                k = cur
                while k < len(forms) and len(acc) < len(target):
                    acc += forms[k][0]
                    k += 1
                if acc == target and k > cur:
                    matched = (forms[cur:k],)
                    break
            if matched:
                (window,) = matched
                f0 = window[0]
                pairs.append({"token": tok, "onset": f0[1],
                              "continuation": f0[3] > 0,
                              "atom_end": window[-1][2],
                              "frac": (f0[3] / f0[4]) if f0[4] else 0.0})
                cur += len(window)
                # Currency unit: a following spoken unit form is
                # this amount's own word; a following display
                # unit token pairs against this atom.
                units = None
                for sym, u in _UNIT_WORDS.items():
                    if sym in tok:
                        units = u
                if units is None:
                    for ds, de, u in dollar_spans:
                        if f0[1] < de and window[-1][2] > ds:
                            units = u
                            break
                if units is not None:
                    if cur < len(forms) \
                            and forms[cur][0] in units:
                        cur += 1
                    else:
                        pending_unit = (f0[1], window[-1][2], units)
            else:
                window = forms[cur:cur + len(expected)]
                got = [f for f, *_ in window]
                problems.append(
                    f"token {i} {tok!r}: no ASR match in window "
                    f"(got {''.join(got)!r})")
                pairs.append({"token": tok, "onset": None,
                              "continuation": False, "atom_end": None,
                              "frac": 0.0, "failed": True})
                # Advance by the SHORTEST legitimate variant: the
                # spoken number's own length, so the failure cannot
                # eat the words after it (harvest-6 F-5 cascade).
                cur += max(1, min(len(v) for v in expand_variants(
                    tok, _nxt_raw, _nxt2_raw)))
            continue
        def _accumulate(start, use_carry):
            """Accumulate forms from `start` toward nt. Returns
            (acc, onset, atom_end, continuation, frac, end_j,
            new_carry). Split-form remainders carry in/out."""
            a = ""
            on = None
            ae = None
            cont = False
            fr = 0.0
            c = carry if use_carry else None
            jj = start
            last_f = None
            while len(a) < len(nt):
                if c is not None:
                    f, astart, aend, sub, n_sub, cfrac = c
                    c = None
                elif jj < len(forms):
                    f, astart, aend, sub, n_sub = forms[jj]
                    cfrac = 0.0
                    jj += 1
                else:
                    break
                if on is None:
                    on = astart
                    cont = sub > 0
                    # A token consuming a split form's remainder
                    # is spoken where the remainder sits in it.
                    fr = cfrac if cfrac else \
                        ((sub / n_sub) if n_sub else 0.0)
                a += f
                ae = aend
                last_f = (f, astart, aend, sub, n_sub)
            if a != nt and last_f is not None \
                    and a.startswith(nt) \
                    and len(a) - len(last_f[0]) < len(nt):
                # One ASR form spans this token and the next
                # (the hyphenated atom "once-mighty" against
                # the display's two tokens "once" "mighty"):
                # this token consumes the form's head; its
                # remainder carries over.
                f, astart, aend, sub, n_sub = last_f
                head = len(nt) - (len(a) - len(f))
                c = (f[head:], astart, aend, sub, n_sub,
                     head / len(f) if f else 0.0)
                a = nt
            return a, on, ae, cont, fr, jj, c

        # British-conjunction ride (v2.10, lab F-SYNC-2): a
        # display "and" INSIDE a number phrase ("seven hundred
        # and two") whose ASR side folded the number into one
        # atom ("$702" -> seven/hundred/two) has no form of its
        # own to pair with — the conjunction is part of the
        # number's spoken form, not a separate word (the same
        # semantics the validator's A3 applies via
        # _strip_num_and). The token rides the number: it pairs
        # against the number atom with the slice fraction of the
        # form that follows it, consuming no form. The ride is
        # refused unless the phrase is genuinely mid-number —
        # a paired number word (or numeric token) before, a
        # number tail word after, and the next ASR form a number
        # form that is not itself an explicit "and" (an explicit
        # ASR "and" pairs through the normal path below).
        #
        # v2.11 (Class N, item 22): the v2.10 guard accepted ANY
        # number word before the "and", so a display "one and
        # two" (a LIST) rode clean against ASR "one two" — the
        # conjunction was never checked. The ride now requires
        # the shared normalizer's rule (and_joins_number): the
        # phrase accumulated before the "and" must contain a
        # hundred or a scale word — "two hundred and fifty"
        # rides, "one and two" fails pairing.
        if nt == "and" and carry is None and pairs \
                and not pairs[-1].get("failed") \
                and pairs[-1]["onset"] is not None and i > 0:
            _nxt_tok = next((t for t in tokens[i + 1:]
                             if norm(t)), None)
            # The phrase accumulated before the "and", as
            # spoken forms: walk back over number words; a
            # digit/decade token at the phrase's head
            # contributes its canonical spoken forms.
            _phrase = []
            _j = i - 1
            while _j >= 0 and norm(tokens[_j]) in _NUMBER_WORDS:
                _phrase.append(norm(tokens[_j]))
                _j -= 1
            if _j >= 0:
                _head = expand_atom(
                    tokens[_j],
                    tokens[_j + 1] if _j + 1 < len(tokens) else None)
                if _head != [norm(tokens[_j])] \
                        and any(c.isdigit() for c in tokens[_j]):
                    _phrase.extend(_head)
            if nn.and_joins_number(_phrase) \
                    and _nxt_tok is not None \
                    and norm(_nxt_tok) in _NUMBER_TAIL_WORDS \
                    and cur < len(forms) \
                    and forms[cur][0] != "and" \
                    and forms[cur][0] in _NUMBER_WORDS:
                _f = forms[cur]
                pairs.append({
                    "token": tok, "onset": pairs[-1]["onset"],
                    "continuation": True,
                    "atom_end": pairs[-1]["atom_end"],
                    "frac": (_f[3] / _f[4]) if _f[4] else 0.0,
                    "conjunction": True})
                continue
        entry_carry = carry
        cur0 = cur
        acc, onset, atom_end, continuation, frac, j, carry = \
            _accumulate(cur, True)
        if acc != nt:
            # Resync (v2.7): a local ASR transposition — atoms
            # whose stamps overlap swapping their stream order
            # (E9_32's "William" stamped before "of") — costs
            # ONE violation naming the skipped forms, not the
            # rest of the shot. The shot still fails; the
            # pairing re-aligns so later tokens are judged on
            # their own merits. The correction route is A5.
            resynced = False
            for p in range(cur + 1, min(cur + 4, len(forms))):
                a2, on2, ae2, cont2, fr2, j2, c2 = \
                    _accumulate(p, False)
                if a2 == nt:
                    skipped = [forms[x][0]
                               for x in range(cur, p)]
                    problems.append(
                        f"token {i} {tok!r}: ASR forms out of "
                        f"order — skipped {' '.join(skipped)!r} "
                        f"to pair (stamp noise; correct via "
                        f"the A5 record)")
                    pairs.append({"token": tok, "onset": on2,
                                  "continuation": cont2,
                                  "atom_end": ae2, "frac": fr2,
                                  "resynced": True})
                    cur = j2
                    carry = c2
                    resynced = True
                    break
            if resynced:
                continue
        if acc != nt:
            # Adjudicated spelling variant (v2.5 class (vi)): the
            # token may pair with the SINGLE next ASR form when the
            # exact pair is in the voice-stage record. Nothing else
            # is tolerated — no fuzzy matching, no allowlist.
            if entry_carry is None and cur < len(forms) \
                    and (nt, forms[cur][0]) in variants:
                f, astart, aend, sub, n_sub = forms[cur]
                pairs.append({"token": tok, "onset": astart,
                              "continuation": sub > 0, "atom_end": aend,
                              "frac": (sub / n_sub) if n_sub else 0.0,
                              "variant": forms[cur][0]})
                cur += 1
                continue
            problems.append(
                f"token {i} {tok!r}: no ASR match in window (got {acc!r})")
            pairs.append({"token": tok, "onset": None, "continuation": False,
                          "atom_end": None, "frac": 0.0, "failed": True})
            # If the NEXT spoken token matches at the entry
            # cursor, the forms there are that token's — consume
            # nothing, so one bad token cannot drag the rest of
            # the shot out of alignment.
            nxt_tok = next((t for t in tokens[i + 1:]
                            if norm(t)), None)
            cur = j
            if nxt_tok is not None:
                a3 = ""
                k3 = cur0
                nt3 = norm(nxt_tok)
                while k3 < len(forms) and len(a3) < len(nt3):
                    a3 += forms[k3][0]
                    k3 += 1
                if a3 == nt3:
                    cur = cur0
            carry = None
            continue
        cur = j
        pairs.append({"token": tok, "onset": onset,
                      "continuation": continuation, "atom_end": atom_end,
                      "frac": frac,
                      "split": entry_carry is not None})
        if onset is not None:
            for ds, de, u in dollar_spans:
                if onset < de and (atom_end or 0) > ds:
                    pending_unit = (onset, atom_end, u)
                    break
    # Split-form carry flush (v2.9, harvest-7 audit-3 #7 /
    # audit-5 D-3): a display token that consumed only the
    # HEAD of a spoken form ("bank" against "bankers",
    # "could" against "couldn't") leaves the remainder in
    # `carry` for the next token — but when the shot ENDS
    # there is no next token, and the unconsumed remainder
    # was never reported: the terminal-prefix shape passed.
    # The leftover scan below cannot see it (the form itself
    # was consumed). A remainder whose atom ends inside the
    # shot is speech the display truncated.
    #
    # v2.10 (harvest-8 F1): the v2.9 flush keyed on the atom's
    # END sitting within 0.05 s of the shot end — but Whisper
    # atom ends are PADDED (the stamp model this module
    # documents), so the common case, an atom ending past the
    # shot end, passed silently: ML.ai's repro (shot 0–6 s
    # showing "The bank", atom bankers 1.0–6.2) reported zero
    # problems while the 5.9 s end fired. The v2.10 verdict
    # keyed on the atom's START: the atom began inside the
    # shot and its head was consumed by this shot's own
    # pairing, so the word is this shot's speech however far
    # its padded end runs.
    #
    # v2.11 (Class F, item 26; adjudication §14): the flush
    # is now UNCONDITIONAL. The v2.10 start-key still left
    # one silent shape (stream6 F4): an atom starting exactly
    # AT the shot end (6.0–6.49 against shot_end 6.0) never
    # flushed — with both start and end >= shot_end, no
    # `< shot_end` test can ever fire (reply-9's arithmetic,
    # accepted in §14). Batch 1's interim disposition routed
    # that shape to the INCOMPLETE channel (Class M1, F-36),
    # where the 3-value pair_shot contract drops it from
    # every caller's view; §14 supersedes it (CE-8F-1): this
    # shot's display consumed the form's head and the
    # remainder is shown by no shot, wherever the atom
    # starts — a pending carry at shot end is a FINDING.
    if carry is not None:
        _rem, _astart, _aend = carry[0], carry[1], carry[2]
        problems.append(
            f"spoken form not fully shown: the display "
            f"ends mid-word — the remainder {_rem!r} of "
            f"the form ending at {_aend:.2f}s is never "
            f"shown (v2.9, harvest-7 audit-3 #7; v2.11 "
            f"Class F, item 26: the flush is unconditional)")
    # Full consumption (harvest-5 F5, harvest-6 RT-02): every
    # spoken form that STARTS inside this shot must have been
    # consumed by a display token.
    #
    # v2.11 (Class F, items 23/25; adjudication §14): the
    # boundary exemption is DELETED, not refined, and the
    # D7 cap is rescoped to the shared cue's own atoms.
    # Two exemptions used to scope this scan, both written
    # for one narrow situation and both applied shot-wide:
    # (i) forms starting within the last 0.1 s of the
    # reference end were "boundary words" and never
    # leftovers — but a sub-atom tail is exactly such a
    # form: Hark F13's "bank"+"ers", the tail atom starting
    # 0.08 s before the cut, rode it to a silent pass. Five
    # red-team voices established that no refined exemption
    # (proximity, continuation FORM) closes the shape —
    # "ers" IS a continuation form — so the exemption is
    # gone: words match whole atoms or they are findings,
    # and true ASR noise at a boundary is a triage judgment,
    # not a silent pass (the class map's named residual).
    # (ii) The scan's reference end was min(cue_end,
    # shot_end) (v2.10, lab F-SYNC-3's D7 rule), so a cue
    # end inside the shot truncated the WHOLE scan: cue_end
    # 3.0 silenced four omitted words at 3.5–5.2 s
    # (stream4 F2 / stream6 F5). The scan now runs to the
    # SHOT END unconditionally — a cue end earlier than the
    # shot end caps nothing. What survives of D7 is its
    # shared-cue scope: for a cue SHARED across a split
    # (E9_49/E9_50 share cue E9_104, whose span ends with
    # the second shot), the cue's own atoms starting at or
    # after this shot's end are the next shot's portion and
    # were never this shot's leftovers — the shot end is
    # the cap for them, and the cue end extends nothing.
    # The cue sheet's authority over the scan is deleted
    # with the cap: shot["cue_end"] is no longer read here
    # (cue authority is replaced by the sealed-alignment
    # cross-validation in audit()).
    leftover_forms = [(f, astart, aend)
                      for f, astart, aend, *_ in forms[cur:]
                      if astart < shot["end"]]
    leftover = [f for f, *_ in leftover_forms]
    if leftover:
        problems.append(
            f"spoken forms not shown on screen: "
            f"{' '.join(leftover)!r} (speech the statement omits)")
    return pairs, problems, token_entries, incomplete, \
        leftover_forms


STAMP_TOLERANCE_S = 0.10


def check_asr_stamps(asr_words):
    """ASR stamp sanity (v2.7 Group A2).

    Scope, set by the real data: Groq Whisper atom ENDS are
    padded and routinely overlap or invert against neighbours
    (E9's sealed stream: a 1.78 s "canceled." whose span contains
    the next atom whole; glued phrase atoms ending seconds after
    the words that follow them), so no end-order or overlap rule
    can run on real data. What the sealed stream DOES guarantee
    is start order: 1,442 atoms, zero start regressions. This
    check enforces exactly that invariant, plus per-atom sanity
    (end >= start): an array whose starts regress by more than
    the tolerance is not in spoken order — the file is corrupt
    or rotated and is corrected (A5) or re-acquired, never
    paired around.

    The subtle E9 class (four starts stamped ~0.5 s early, array
    locally consistent) is NOT separable from Whisper noise by
    stamp geometry — the defect pair (had/who: start diff 0.24,
    end diff 0.14) is geometrically identical to a noise pair in
    the same sealed file (behind/tied: 0.18 / 0.40). That class
    is carried by the narration-binding gates instead: A1
    (assembly takes word ORDER from the locked narration) and
    A3 (the build-time fidelity gate). Recorded in the v2.7
    build record as a brief deviation with this evidence.
    """
    problems = []
    prev = None
    for i, w in enumerate(asr_words):
        if w["end"] < w["start"] - 1e-9:
            problems.append(
                f"atom {i} {w['word']!r}: end {w['end']:.3f} before its "
                f"own start {w['start']:.3f}")
        if prev is not None \
                and w["start"] < prev["start"] - STAMP_TOLERANCE_S:
            problems.append(
                f"atom {i} {w['word']!r}: start {w['start']:.3f} "
                f"regresses {prev['start'] - w['start']:.2f}s behind "
                f"the previous atom {prev['word']!r} "
                f"(start {prev['start']:.3f}) — array not in "
                f"spoken order")
        prev = w
    return problems


def load_timing_corrections(path, asr_file_sha256):
    """Load a hash-bound ASR timing-correction record (v2.7 A5).

    The record names the RAW asr file by sha256 and lists, per
    correction, the atom's index, word, old_start (and old_end
    when the end moved) and the corrected values. Every claim is
    verified against the raw atoms before anything is applied —
    a record that does not match the file it names fails closed.
    Returns (corrections, record_sha256)."""
    import hashlib
    raw = Path(path).read_bytes()
    doc = json.loads(raw.decode("utf-8"))
    if doc.get("asr_sha256") != asr_file_sha256:
        raise ValueError(
            f"timing-correction record {path}: asr_sha256 "
            f"{doc.get('asr_sha256')!r} does not match the ASR file "
            f"it was applied to ({asr_file_sha256})")
    corrections = doc.get("corrections") or []
    if not corrections:
        raise ValueError(
            f"timing-correction record {path}: no corrections recorded")
    return corrections, hashlib.sha256(raw).hexdigest()


def apply_timing_corrections(asr_words, corrections):
    """Apply a verified correction record: stamps are set to the
    recorded values (each old value must match the raw atom
    exactly) and corrected atoms take their start-sorted
    positions — the two operations E9's record documents."""
    words = [dict(w) for w in asr_words]
    # v2.9 (harvest-7 audit-3 #13): validate EVERY correction
    # against the RAW atoms first, then apply. The v2.7 loop
    # validated each "old" value against the already-mutated
    # atom, so a chained second correction (1.0 -> 1.5 ->
    # 1.9) validated against the first correction's output;
    # and nothing rejected two corrections for one atom.
    seen_idx = set()
    for c in corrections:
        i = c["index"]
        if i in seen_idx:
            raise ValueError(
                f"duplicate correction for atom {i} — one atom "
                f"takes one correction, validated against the "
                f"raw atom (v2.9, harvest-7 audit-3 #13)")
        seen_idx.add(i)
        if not (0 <= i < len(words)):
            raise ValueError(f"correction index {i} out of range")
        atom = words[i]
        if atom["word"] != c["word"] \
                or abs(atom["start"] - c["old_start"]) > 1e-6 \
                or ("old_end" in c
                    and abs(atom["end"] - c["old_end"]) > 1e-6):
            raise ValueError(
                f"correction for atom {i} {c['word']!r} does not "
                f"match the raw atom {atom!r}")
    touched = set()
    for c in corrections:
        i = c["index"]
        atom = words[i]
        atom["start"] = c["new_start"]
        if "new_end" in c:
            atom["end"] = c["new_end"]
        touched.add(i)
    out = []
    moved = sorted((words[i] for i in touched),
                   key=lambda w: w["start"])
    mi = 0
    for i, w in enumerate(words):
        if i in touched:
            continue
        while mi < len(moved) and moved[mi]["start"] < w["start"]:
            out.append(moved[mi])
            mi += 1
        out.append(w)
    out.extend(moved[mi:])
    return out


def element_outs(shot):
    outs = []
    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get("out"), (int, float)):
                outs.append(o["out"])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(shot["props"])
    return outs


def cue_end_map(cues_doc):
    """{cue id: span_end} from a cue sheet ({"spans": [...]}).

    v2.10 (lab F-SYNC-3): the full-consumption boundary
    exemption in pair_shot is measured from each shot's last
    cue end when the caller can supply it."""
    out = {}
    for s in (cues_doc or {}).get("spans") or []:
        if s.get("id") is not None and s.get("span_end") is not None:
            out[s["id"]] = float(s["span_end"])
    return out


def _shot_cue_end(shot, cue_ends):
    narr = shot.get("narration") or {}
    ids = list(narr.get("cue_ids") or [])
    if narr.get("cue_id") is not None:
        ids.append(narr["cue_id"])
    ends = [cue_ends[i] for i in ids if i in cue_ends]
    return max(ends) if ends else None


# A headline group is word-bound only when a spoken content
# word's [stamp, acoustic onset] interval comes within this
# many seconds of the group's reveal time.
HEADLINE_ANCHOR_TOL_S = 0.25

# layout.mjs HERO_DIAGRAM_HOSTS: templates whose event
# layer paints a hero diagram (and its title).
HERO_DIAGRAM_HOSTS = frozenset({
    "PhotoFull", "PhotoCard", "KineticStatement",
    "QuoteCard"})


def headline_group_anchor(group, shot_start, asr_words,
                          silences=None):
    """The spoken anchor for one headline group, or None.

    Returns (word_start, word_end, distance_s) for the
    closest ASR content word shared with the group text
    whose [stamp, acoustic onset] interval (shot-relative)
    is within HEADLINE_ANCHOR_TOL_S of the group's `at`;
    None when no spoken word anchors the group — such a
    group is not word-bound, the audit does not judge it
    acoustically and does not count it as checked.

    This is the ONE anchor-matching rule: audit() below
    judges through it and still_preflight's bindable-reveal
    count excludes unanchored headline groups through it,
    so the judged count and the coverage denominator
    cannot drift apart (CR, PR #8 review 6425046859)."""
    if not isinstance(group, dict):
        return None
    at = group.get("at")
    if not isinstance(at, (int, float)) \
            or not isinstance(shot_start, (int, float)):
        return None
    group_words = headline_content_words(
        group.get("text"))
    if not group_words:
        return None
    cand = None
    for word in asr_words or []:
        if not isinstance(word, dict):
            continue
        start = word.get("start")
        if not isinstance(start, (int, float)):
            continue
        forms = headline_tokens(word.get("word"))
        if not (group_words & set(forms)):
            continue
        rel = start - shot_start
        # Match against [stamp, acoustic onset] (CR06): a
        # group moved toward (or onto) the measured onset
        # stays bound and judged.
        hi = rel if silences is None else (
            _acoustic().refine_onset(
                start, word.get("end"), silences)
            - shot_start)
        dist = 0.0 if rel <= at <= hi else \
            min(abs(rel - at), abs(hi - at))
        if dist <= HEADLINE_ANCHOR_TOL_S and (
                cand is None or dist < cand[2]):
            cand = (start, word.get("end"), dist)
    return cand


def audit(shotlist, asr_words, early_tol, late_tol,
          variants=frozenset(), cue_ends=None, alignment=None,
          silences=None):
    violations = []
    stats = {"words_mode_shots": 0, "words_checked": 0, "variant_pairs": 0,
             "groups_mode_shots": 0, "groups_checked": 0,
             # lib-2.16: pairs whose reveal was also judged
             # against the master audio's measured pauses
             # (only counted when silences are supplied).
             "acoustic_checked": 0,
             # Element/headline reveals judged (the
             # bindable-reveal denominator still_preflight
             # fails closed on when silences were measured
             # but acoustic_checked stayed 0).
             "element_reveals": 0,
             "headline_reveals": 0,
             # v2.11 (Class M1, F-36): pairing outcomes that
             # could not be derived (terminal split-form
             # carries) — consumers must treat a non-empty
             # list as INCOMPLETE, never as a pass.
             "incomplete": []}

    def _spoken_onset(pair, count=True):
        # lib-2.16 (owner-found on E14): when the caller
        # supplies the master WAV's measured silences, the
        # spoken onset a reveal is judged against is the
        # word's ACOUSTIC onset, not its ASR stamp — Whisper
        # stamps post-pause words at the pause's start (up
        # to ~0.95 s early on E14), and an audit judged
        # against the stamps alone certifies the reference's
        # own error. narration_assembly refines identically,
        # so a correctly assembled schedule and this audit
        # agree by construction.
        if silences is None or pair.get("onset") is None:
            return pair.get("onset")
        # count=False for a statement a diagram host
        # suppresses (layout.mjs heroDiagramElements
        # removes it): its pairing/timing is still judged
        # for text fidelity, but it paints no pixels, so
        # it is not an acoustic reveal and must not
        # increment the coverage numerator — still_
        # preflight's denominator excludes it in every
        # statement mode, and counting it here let a
        # hidden group offset an unchecked painted reveal
        # (CR PR #8 review 6430044715; the headline branch
        # already excluded suppressed groups, the
        # non-headline groups/words branches did not).
        if count:
            stats["acoustic_checked"] += 1
        return _acoustic().refine_onset(
            pair["onset"], pair.get("atom_end"), silences)

    for p in check_asr_stamps(asr_words):
        violations.append(f"ASR stamps: {p}")
    shots = sorted(shotlist["shots"], key=lambda s: s["start"])
    # v2.11 (Class M3; Class F): every successful pairing,
    # grouped by shot, for the sealed-alignment
    # cross-validation over each shot's whole coverage.
    paired_by_shot = []
    # v2.11 (Class F): per-shot scan notes for the
    # cross-shot leftover accounting pass.
    scan_notes = []
    if cue_ends:
        # v2.10 (lab F-SYNC-3) bound each shot's cue end for
        # pair_shot's boundary exemption; v2.11 (Class F)
        # deleted that exemption and the cue sheet's
        # authority over the scan with it — the binding is
        # kept (callers pass the sheet; the bound value is
        # part of the shot record other layers read), but
        # word_sync's scan no longer consumes it.
        bound = []
        for s in shots:
            ce = _shot_cue_end(s, cue_ends)
            bound.append({**s, "cue_end": ce}
                         if ce is not None else s)
        shots = bound
    # Item 18 pre-scan (v2.9): how many statements of each
    # mode the DATA holds, counted independently of the
    # audit branches below (see the liveness guard at the
    # end of this function).
    groups_seen = 0
    words_seen = 0
    for _s in shots:
        _st = (_s.get("props") or {}).get("statement") or {}
        if _s.get("template") == "KineticStatement":
            if _st.get("groups") and not _st.get("words"):
                groups_seen += 1
            if _st.get("words"):
                words_seen += 1

    def _judge_diagram_title(shot):
        # Painted diagram titles are judged on every
        # painting host (CR PR #8 review 6431424242):
        # layout.mjs heroDiagramElements paints
        # diagram.title on PhotoFull | PhotoCard |
        # KineticStatement | QuoteCard hosts carrying a
        # diagram layout, and the KineticStatement
        # headline-groups shape was judged before that
        # scope existed. Judging only the latter left a
        # PhotoFull title reveal unmeasured. Hosts with
        # no headline groups anchor at the shot start:
        # an explicit titleAt is the headline-first
        # framing (early side exempt, late side bound
        # below), an absent/null titleAt is the painter
        # default and must bind to measured speech.
        # still_preflight's bindable-reveal count mirrors
        # this scope and anchor rule exactly.
        sid = shot["shot_id"]
        st = (shot.get("props") or {}).get(
            "statement") or {}
        # A diagram host paints diagram.title, not the
        # statement (layout.mjs heroDiagramElements):
        # the painted title must not lead the headline
        # anchor the statement groups declare.
        _dg = (shot["props"] or {}).get("diagram") or {}
        _headline_groups = (
            shot.get("template") == "KineticStatement"
            and st.get("headline") and st.get("groups")
            and not st.get("words"))
        _hero_host = (
            shot.get("template") in HERO_DIAGRAM_HOSTS
            and _dg.get("layout") is not None)
        if _dg.get("title") and (_hero_host
                                 or _headline_groups):
            # Resolve titleAt like layout.mjs
            # resolveBeat(dg.titleAt ?? 0.1): absent/
            # null paints at the 0.1 default, a
            # {word: i} beat is that word's at, a
            # number is itself. The raw value must
            # never reach a float comparison (CR11).
            _raw_ta = _dg.get("titleAt")
            _explicit_ta = _raw_ta is not None
            _ta = 0.1
            _ta_ok = True
            if isinstance(_raw_ta, dict):
                _twords = (shot["props"] or {}).get(
                    "words") or st.get("words") or []
                _wi = _raw_ta.get("word")
                if isinstance(_wi, int) \
                        and not isinstance(_wi, bool) \
                        and 0 <= _wi < len(_twords) \
                        and isinstance(
                            _twords[_wi].get("at"),
                            (int, float)):
                    _ta = float(_twords[_wi]["at"])
                else:
                    _ta_ok = False
            elif isinstance(_raw_ta, (int, float)) \
                    and not isinstance(_raw_ta, bool):
                _ta = float(_raw_ta)
            elif _raw_ta is not None:
                _ta_ok = False
            _ats = [g.get("at", 0)
                    for g in st.get("groups") or []
                    if isinstance(g, dict)
                    and isinstance(g.get("at", 0),
                           (int, float))
                    and not isinstance(
                        g.get("at", 0), bool)]
            _anc = (min(_ats)
                    if st.get("headline") and _ats
                    and not st.get("words")
                    else 0.0)
            if not _ta_ok:
                violations.append(
                    f"{sid}: painted diagram title "
                    f"{_dg['title']!r} titleAt "
                    f"{_raw_ta!r} does not resolve "
                    f"to a reveal time (resolveBeat "
                    f"forms: seconds, {{word: i}}, "
                    f"null)")
            else:
                # Measured binding (CR12): earliest
                # spoken onset of a title content
                # word inside this shot, acoustic-
                # refined when silences were
                # measured — never the declared
                # anchor alone.
                _tset = headline_content_words(
                    _dg["title"])
                _tseq = headline_tokens(_dg["title"])
                _meas = None
                _spoken = []  # (token, rel onset), in order
                for _w in sorted(
                        asr_words,
                        key=lambda w: w.get("start")
                        if isinstance(w.get("start"),
                                      (int, float))
                        else float("inf")):
                    _start = _w.get("start")
                    if not isinstance(_start,
                                      (int, float)) \
                            or not (shot["start"] - 0.05
                                    <= _start
                                    < shot["end"] + 0.05):
                        continue
                    _forms = headline_tokens(
                        _w.get("word"))
                    if not _forms:
                        continue
                    _on = _start
                    if silences is not None:
                        _on = _acoustic().refine_onset(
                            _start, _w.get("end"),
                            silences)
                    _rel = max(0.0, _on - shot["start"])
                    _spoken.extend(
                        (f, _rel) for f in _forms)
                    if _tset & set(_forms) and (
                            _meas is None
                            or _rel < _meas):
                        _meas = _rel
                # The title phrase's own onset (CR PR #8
                # review 6432180098, Major): the longest
                # ordered run of the title's tokens
                # spoken consecutively (stopwords
                # included — 'who paid' is the spoken
                # run of 'ADDING UP WHO PAID' — with at
                # least one content token in the run,
                # and at least two tokens when the
                # title has two, so one incidental
                # shared word never binds the late
                # check), earliest among longest.
                # The early side below keeps the earliest
                # any-content-word onset (_meas); only
                # the late side binds to the phrase run.
                _run = None
                _best_len = 0
                for _i in range(len(_spoken)):
                    for _j in range(len(_tseq)):
                        _k = 0
                        while (_i + _k < len(_spoken)
                               and _j + _k < len(_tseq)
                               and _spoken[_i + _k][0]
                               == _tseq[_j + _k]):
                            _k += 1
                        if not any(
                                len(t) >= 3 and t not in
                                _HEADLINE_STOPWORDS
                                for t in _tseq[_j:_j + _k]):
                            continue
                        if _k > _best_len or (
                                _k == _best_len and _k
                                and (_run is None
                                     or _spoken[_i][1]
                                     < _run)):
                            _best_len = _k
                            _run = _spoken[_i][1]
                if _best_len < min(2, len(_tseq)):
                    _run = None
                # Counted only when actually judged
                # below (bound claim / painter
                # default): an unjudged headline-
                # first title must not offset an
                # unchecked reveal in the coverage
                # total (CR8 coverage count).
                _judged_title = (
                    _anc > 0.1 + early_tol
                    or not _explicit_ta)
                if _meas is not None and _judged_title:
                    stats["headline_reveals"] += 1
                    if silences is not None:
                        stats["acoustic_checked"] += 1
                # A declared anchor past the painter
                # default claims the headline is
                # bound to speech; that claim must
                # be corroborated by the measured
                # onset. An explicit titleAt with
                # the anchor at shot start is the
                # authored headline-first framing
                # (layout.mjs): its EARLY side is not
                # re-judged against later speech. But
                # no measured title-word onset at all
                # is INCOMPLETE in every shape (CR PR
                # #8 review 6432180098): an explicit
                # titleAt with no headline anchor and
                # no measured onset previously passed
                # with no entry — absence of a check
                # is a failure, never a pass. This
                # changes the E21 result if that
                # sealed packet is ever re-judged:
                # its explicit-titleAt titles with no
                # measured title word in the shot now
                # record INCOMPLETE instead of
                # passing silently (the sealed E21
                # packet/film themselves are not
                # touched by this change).
                _bound_claim = _anc > 0.1 + early_tol
                if _ta < _anc - early_tol - 1e-9:
                    violations.append(
                        f"{sid}: painted diagram title "
                        f"{_dg['title']!r} reveals at "
                        f"{_ta:.2f}s, "
                        f"{_anc - _ta:.2f}s BEFORE "
                        f"its headline anchor "
                        f"{_anc:.2f}s (the statement "
                        f"is not painted)")
                elif _meas is not None and (
                        _bound_claim
                        or not _explicit_ta) and \
                        _ta < _meas - early_tol - 1e-9:
                    violations.append(
                        f"{sid}: painted diagram title "
                        f"{_dg['title']!r} reveals at "
                        f"{_ta:.2f}s, "
                        f"{_meas - _ta:.2f}s BEFORE "
                        f"its title words' measured "
                        f"spoken onset {_meas:.2f}s "
                        f"(declared anchor "
                        f"{_anc:.2f}s is not measured "
                        f"evidence)")
                elif _meas is None:
                    stats["incomplete"].append(
                        f"{sid}: painted diagram "
                        f"title {_dg['title']!r} "
                        f"reveals at {_ta:.2f}s with "
                        f"no measured title-word "
                        f"onset in the shot to bind "
                        f"it ({'declared anchor ' + format(_anc, '.2f') + 's uncorroborated' if _bound_claim else 'titleAt absent/null painter default' if not _explicit_ta else 'explicit titleAt with no headline anchor and no measured onset'})"
                        f" — INCOMPLETE, never a "
                        f"pass on declaration alone")
                # An explicit titleAt is an authored
                # reveal claim on the late side too
                # (CR PR #8 review 6431424242): past
                # the late tolerance after the title
                # PHRASE's measured onset it rejects,
                # even in the headline-first shape
                # whose early side is exempt. The late
                # side binds to the ordered phrase run
                # (_run), never to the earliest
                # incidental content word (review
                # 6432180098, Major: 'payment' spoken
                # before 'FOLLOW PAYMENT' made a
                # correctly timed title fail late);
                # with no ordered run measured, a
                # would-be-late title is INCOMPLETE
                # for the late judgement rather than
                # judged on one shared word. Counting
                # is unchanged: a judged title already
                # counts above, an exempt one stays
                # out of both sides of the coverage
                # ratio and this entry alone blocks.
                if _explicit_ta and _meas is not None \
                        and _ta > _meas + late_tol + 1e-9:
                    if _run is None:
                        stats["incomplete"].append(
                            f"{sid}: painted diagram "
                            f"title {_dg['title']!r} "
                            f"reveals at {_ta:.2f}s, "
                            f"past the late tolerance "
                            f"after its earliest "
                            f"measured title word "
                            f"{_meas:.2f}s, but no "
                            f"ordered title-phrase run "
                            f"is measured in the shot "
                            f"to bind the late "
                            f"judgement — INCOMPLETE, "
                            f"never judged on one "
                            f"shared word")
                    elif _ta > _run + late_tol + 1e-9:
                        violations.append(
                            f"{sid}: painted diagram "
                            f"title {_dg['title']!r} "
                            f"reveals at {_ta:.2f}s, "
                            f"{_ta - _run:.2f}s AFTER "
                            f"its title phrase's "
                            f"measured spoken onset "
                            f"{_run:.2f}s (explicit "
                            f"titleAt past the late "
                            f"tolerance)")
    for shot in shots:
        _judge_diagram_title(shot)
        st = (shot["props"] or {}).get("statement") or {}
        if shot["template"] == "KineticStatement" and st.get("groups") \
                and not st.get("words"):
            # Groups-mode statements (v2.7, harvest-6 RT-01): the
            # text is bound to speech by the same pairing, and each
            # GROUP's onset is checked against the spoken onset of
            # its first token. v2.6 audited words-mode only, so a
            # groups statement could contradict the narration and
            # sit seconds early with every gate green.
            stats["groups_mode_shots"] += 1
            sid = shot["shot_id"]
            # Headline judgement (correction round 2): a
            # headline is not a transcript, so it is not
            # speech-paired word by word — but it is NOT
            # exempt. It must fit the statement cap, its
            # groups must land inside the shot, and it must
            # not reproduce the narration (content-word
            # overlap >=60% with >=7 words or a >=7-word
            # verbatim run against the ASR words spoken in
            # this shot). A transcript sentence wearing
            # headline:true blocks here and in the validator.
            if st.get("headline"):
                stats["groups_checked"] += len(st["groups"])
                _text = st.get("text") or ""
                _words = _text.split()
                if len(_words) > STATEMENT_WORD_CAP:
                    violations.append(
                        f"{sid}: headline statement is "
                        f"{len(_words)} words (cap "
                        f"{STATEMENT_WORD_CAP}) — key claim/"
                        f"question only, never a narration "
                        f"transcript")
                _dur = shot.get("duration_s") or (
                    (shot.get("end") or 0)
                    - (shot.get("start") or 0))
                for _g in st["groups"]:
                    _at = _g.get("at")
                    if not isinstance(_at, (int, float)) \
                            or not (0 <= _at <= _dur):
                        violations.append(
                            f"{sid}: headline group "
                            f"{_g.get('text')!r} at {_at} "
                            f"outside shot duration "
                            f"{_dur:.2f}s")
                # A diagram host suppresses the statement
                # (layout.mjs heroDiagramElements removes
                # it; the diagram title is the painted
                # headline, judged above): its groups paint
                # no pixels, so they are neither judged nor
                # counted acoustic_checked here — counting
                # an anchored hidden group would offset an
                # unchecked painted reveal in the coverage
                # total, and still_preflight's denominator
                # excludes them for the same reason (CR
                # PR #8 review 6429625073).
                _stmt_suppressed = (
                    ((shot["props"] or {}).get("diagram")
                     or {}).get("layout") is not None)
                # Headline reveals are acoustic-checked
                # too (E21 visual round): a headline group
                # bound to a spoken content word (its stamp
                # within sync tolerance of the group time)
                # must not reveal in the measured pause
                # before that word. The headline branch
                # previously skipped acoustic judging
                # entirely, so a stamp-in-pause headline
                # passed unmeasured. A headline with no
                # spoken anchor word near its group time is
                # not word-bound and is not counted.
                for _g in ([] if _stmt_suppressed
                           else st["groups"]):
                    _at = _g.get("at")
                    if not isinstance(_at, (int, float)):
                        continue
                    # The ONE anchor rule (also the
                    # bindable-reveal denominator's):
                    # headline_group_anchor above.
                    _cand = headline_group_anchor(
                        _g, shot["start"], asr_words,
                        silences)
                    if _cand is None:
                        continue
                    stats["headline_reveals"] += 1
                    # The authored reveal is judged on
                    # BOTH sides against the measured
                    # spoken onset (CR PR #8 review
                    # 6431424242): the early-only check let
                    # a group revealing past the late
                    # tolerance count as acoustic_checked,
                    # and with no measured silences nothing
                    # was judged at all. This verifies the
                    # authored reveal time — the renderer's
                    # paint input — against measured speech;
                    # it is not rendered-frame evidence, and
                    # acoustic_checked counts it only when
                    # the onset is the acoustic one (the
                    # stamp alone never counts). Rendered
                    # paint timing is judged on the final
                    # film's frames by the frame checks.
                    if silences is not None:
                        stats["acoustic_checked"] += 1
                        _onset_rel = max(
                            0.0,
                            _acoustic().refine_onset(
                                _cand[0], _cand[1],
                                silences)
                            - shot["start"])
                        _onset_kind = "acoustic onset"
                    else:
                        _onset_rel = max(
                            0.0,
                            _cand[0] - shot["start"])
                        _onset_kind = "spoken onset"
                    if _at < _onset_rel - early_tol - 1e-9:
                        violations.append(
                            f"{sid}: headline group "
                            f"{_g.get('text')!r} "
                            f"reveals at {_at:.2f}s, "
                            f"{_onset_rel - _at:.2f}s "
                            f"BEFORE its spoken "
                            f"word's {_onset_kind} "
                            f"{_onset_rel:.2f}s (ASR "
                            f"stamp "
                            f"{_cand[0] - shot['start']:.2f}s"
                            + (" sits in the measured "
                               "pause before it)"
                               if silences is not None
                               else ")"))
                    elif _at > _onset_rel + late_tol + 1e-9:
                        violations.append(
                            f"{sid}: headline group "
                            f"{_g.get('text')!r} "
                            f"reveals at {_at:.2f}s, "
                            f"{_at - _onset_rel:.2f}s "
                            f"AFTER its spoken "
                            f"word's {_onset_kind} "
                            f"{_onset_rel:.2f}s")
                _a = headline_tokens(_text)
                _b = []
                for _w in asr_words:
                    _start = _w.get("start")
                    if isinstance(_start, (int, float)) \
                            and shot["start"] - 0.05 \
                            <= _start < shot["end"] + 0.05:
                        _b.extend(headline_tokens(
                            _w.get("word")))
                _ac = {w for w in _a if len(w) >= 3
                       and w not in _HEADLINE_STOPWORDS}
                _bc = {w for w in _b if len(w) >= 3
                       and w not in _HEADLINE_STOPWORDS}
                _overlap = (len(_ac & _bc) / len(_ac)
                            if _ac else 0.0)
                _run = 0
                for _i in range(len(_a)):
                    for _j in range(len(_b)):
                        _k = 0
                        while _i + _k < len(_a) \
                                and _j + _k < len(_b) \
                                and _a[_i + _k] == _b[_j + _k]:
                            _k += 1
                        _run = max(_run, _k)
                _em = re.match(r"E(\d+)[_-]", sid)
                _ep_open = _em is None or int(_em.group(1)) >= 21
                # A diagram host with diagram.layout does
                # not paint the statement (layout.mjs
                # heroDiagramElements removes it; the
                # diagram title is the painted headline,
                # judged above). The transcript check
                # judges painted text only (CR10).
                _suppressed = ((shot["props"] or {}).get(
                    "diagram") or {}).get("layout") is not None
                if not _suppressed and (
                        (_overlap >= 0.60 and (
                        len(_words) >= 7 or _run >= 7)) \
                        or ((_overlap == 1.0 or not _ac)
                            and len(_words) >= 4
                            and _run >= 4
                            and _ep_open)):
                    # Second leg: 4-5 word 100%-verbatim
                    # headline/question is a transcript
                    # (E21_02); mirror of
                    # text_overlap_report, same scope:
                    # E21+ or unidentified ids (CR23).
                    violations.append(
                        f"{sid}: headline reproduces the "
                        f"narration ({_overlap:.0%} content-"
                        f"word overlap, verbatim run {_run}) "
                        f"— a transcript sentence, not a "
                        f"headline")
                continue
            tokens = st["text"].split()
            entries = []
            tiling_ok = True
            pos = 0
            for g in st["groups"]:
                for t in g["text"].split():
                    if pos >= len(tokens) or tokens[pos] != t:
                        tiling_ok = False
                    entries.append({"text": t, "at": g["at"]})
                    pos += 1
            if not tiling_ok or pos != len(tokens):
                violations.append(
                    f"{sid}: groups do not tile the statement text")
                continue
            fake = dict(shot)
            fake["props"] = {"statement": {"text": st["text"],
                                           "words": entries}}
            pairs, problems, _te, _inc, _lf = \
                _pair_shot_full_impl(fake, asr_words, variants)
            paired_by_shot.append(
                (shot, [(p["token"], p["onset"]) for p in pairs
                        if not p.get("failed")]))
            scan_notes.append({
                "sid": shot["shot_id"], "leftover_forms": _lf,
                "consumed": {p["onset"] for p in pairs
                             if p["onset"] is not None
                             and not p.get("failed")}})
            stats["variant_pairs"] += sum(
                1 for p in pairs if p.get("variant"))
            for p in problems:
                violations.append(f"{sid}: {p}")
            for p in _inc:
                stats["incomplete"].append(f"{sid}: {p}")
            gi = 0
            _suppressed = (((shot["props"] or {})
                            .get("diagram") or {})
                           .get("layout") is not None)
            for g in st["groups"]:
                first = pairs[gi] if gi < len(pairs) else None
                gi += len(g["text"].split())
                if first is None or first.get("failed") \
                        or first["onset"] is None:
                    continue
                stats["groups_checked"] += 1
                _on = _spoken_onset(
                    first, count=not _suppressed)
                rel = max(0.0, _on - shot["start"])
                _ac = (f" (acoustic onset; the ASR stamp "
                       f"{first['onset'] - shot['start']:.2f}s "
                       f"sits in the measured pause before it "
                       f"— lib-2.16)"
                       if silences is not None
                       and _on != first["onset"] else "")
                at = g["at"]
                if at < rel - early_tol - 1e-9:
                    violations.append(
                        f"{sid}: group {g['text']!r} reveals at {at:.2f}s, "
                        f"{rel - at:.2f}s BEFORE its spoken onset {rel:.2f}s{_ac}")
                elif at > rel + late_tol + 1e-9:
                    violations.append(
                        f"{sid}: group {g['text']!r} reveals at {at:.2f}s, "
                        f"{at - rel:.2f}s AFTER its spoken onset {rel:.2f}s")
            continue
        if shot["template"] == "KineticStatement" and st.get("words"):
            stats["words_mode_shots"] += 1
            sid = shot["shot_id"]
            pairs, problems, entries, _inc, _lf = \
                _pair_shot_full_impl(shot, asr_words, variants)
            paired_by_shot.append(
                (shot, [(p["token"], p["onset"]) for p in pairs
                        if not p.get("failed")]))
            scan_notes.append({
                "sid": sid, "leftover_forms": _lf,
                "consumed": {p["onset"] for p in pairs
                             if p["onset"] is not None
                             and not p.get("failed")}})
            stats["variant_pairs"] += sum(
                1 for p in pairs if p.get("variant"))
            for p in problems:
                violations.append(f"{sid}: {p}")
            for p in _inc:
                stats["incomplete"].append(f"{sid}: {p}")
            # v2.7 (harvest-5 F8): timing checks run for every
            # pairable word even when a sibling token failed —
            # v2.6 skipped the whole shot on any pairing problem,
            # so one bad token silenced the shot's timing defects.
            prev_at = None
            _suppressed = (((shot["props"] or {})
                            .get("diagram") or {})
                           .get("layout") is not None)
            for i, (pair, e) in enumerate(zip(pairs, entries)):
                at = e["at"]
                if pair.get("failed"):
                    continue
                if pair["onset"] is None:
                    # unspoken punctuation token: rides the previous word
                    if prev_at is None or abs(at - prev_at) > 0.05:
                        violations.append(
                            f"{sid}: unspoken token {pair['token']!r} at {at:.2f}s "
                            f"does not ride the previous word ({prev_at})")
                    continue
                stats["words_checked"] += 1
                # A word straddling the cut (harvest-5 F13) starts
                # before this shot exists; its effective onset
                # here is the shot's own start — it cannot reveal
                # before the shot does.
                _on = _spoken_onset(
                    pair, count=not _suppressed)
                rel = max(0.0, _on - shot["start"])
                _ac = (f" (acoustic onset; the ASR stamp "
                       f"{pair['onset'] - shot['start']:.2f}s "
                       f"sits in the measured pause before it "
                       f"— lib-2.16)"
                       if silences is not None
                       and _on != pair["onset"] else "")
                if pair["continuation"] or pair.get("split"):
                    # v2.7 (harvest-5 F12): a continuation's reveal
                    # deadline keys to when its own sub-form STARTS
                    # being spoken (slice start + late tolerance),
                    # exactly as a first form's deadline keys to its
                    # onset — v2.6 keyed it to the atom's END, so a
                    # reveal 1.15 s into a number spoken at ~0.5 s
                    # passed. It may reveal as early as its atom's
                    # onset (the number shown as a unit).
                    slice_rel = rel + pair["frac"] * (
                        pair["atom_end"] - _on)
                    if not (rel - early_tol - 1e-9 <= at
                            <= slice_rel + late_tol + 1e-9):
                        violations.append(
                            f"{sid}: word {i} {pair['token']!r} at {at:.2f}s "
                            f"outside its continuation window "
                            f"[{rel - early_tol:.2f}, "
                            f"{slice_rel + late_tol:.2f}] (atom onset "
                            f"{rel:.2f}s, sub-form at {slice_rel:.2f}s)")
                elif at < rel - early_tol - 1e-9:
                    violations.append(
                        f"{sid}: word {i} {pair['token']!r} reveals at {at:.2f}s, "
                        f"{rel - at:.2f}s BEFORE its spoken onset {rel:.2f}s{_ac}")
                elif at > rel + late_tol + 1e-9:
                    violations.append(
                        f"{sid}: word {i} {pair['token']!r} reveals at {at:.2f}s, "
                        f"{at - rel:.2f}s AFTER its spoken onset {rel:.2f}s")
                prev_at = at
    # Cross-shot staleness: no element may outlive the next shot's
    # first spoken word.
    for idx, shot in enumerate(shots[:-1]):
        nxt = shots[idx + 1]
        outs = element_outs(shot)
        if not outs:
            continue
        last_out = shot["start"] + max(outs)
        first_next = None
        for w in asr_words:
            # v2.7 (harvest-5 F15): the next shot's first spoken
            # word is chosen by SPAN — a word straddling the cut
            # (starts before it, ends substantively inside the
            # next shot) is that shot's first word; v2.6 required
            # a start at or after the cut and so let elements
            # outlive it. A word merely ENDING at the cut is the
            # current shot's last word, not a straddler (E9's
            # "over." ends 0.0005 s past the E9_45/46 cut).
            if w["start"] < shot["start"]:
                continue
            if w["start"] >= nxt["start"] - 0.05 \
                    or (w["start"] < nxt["start"]
                        and (w["start"] + w["end"]) / 2 > nxt["start"]):
                first_next = w["start"]
                break
        if first_next is not None and last_out > first_next + 0.05 + 1e-9:
            violations.append(
                f"{shot['shot_id']}: last element out at {last_out:.2f}s extends "
                f"{last_out - first_next:.2f}s past the next shot's first spoken "
                f"word at {first_next:.2f}s (stale element)")
    # Checker-liveness guard (v2.9, item 18; audit-5 D-2):
    # the seen counts come from a pre-scan of the raw data,
    # independent of the branches above. If a mode's branch
    # ran for fewer shots than the data holds, the audit
    # silently checked nothing for the rest — that is a
    # checker failure, reported as a violation, never a
    # silent success (the RT-01 groups-mode shape).
    stats["groups_mode_seen"] = groups_seen
    stats["words_mode_seen"] = words_seen
    if groups_seen > stats["groups_mode_shots"]:
        violations.append(
            f"word-sync checker failure: {groups_seen} "
            f"groups-mode statement(s) in the data but only "
            f"{stats['groups_mode_shots']} audited — a mode "
            f"that checks nothing must not report success "
            f"(v2.9, item 18)")
    if words_seen > stats["words_mode_shots"]:
        violations.append(
            f"word-sync checker failure: {words_seen} "
            f"words-mode statement(s) in the data but only "
            f"{stats['words_mode_shots']} audited — a mode "
            f"that checks nothing must not report success "
            f"(v2.9, item 18)")
    # v2.11 (Class F): the cross-shot accounting pass over
    # the scan's leftover charges (midpoint ownership;
    # consumption and carried-speech withdrawals).
    violations = _scan_cross_shot_accounting(
        violations, shots, scan_notes)
    # Element bindings (correction round 2): diagram/
    # timeline/unitgrid/number/compare sync bindings are
    # judged here too, via narration_alignment — this layer
    # previously saw only statement words and reported PASS
    # over unbound elements. Fail-closed without cue sheet
    # or alignment when bindable elements are present.
    _eb = _alignment_tool().element_binding_problems(
        {"shots": shots}, alignment, cue_ends=cue_ends,
        silences=silences, stats=stats)
    stats["element_binding_violations"] = len(_eb)
    violations.extend(_eb)
    if alignment is not None:
        # v2.11 (Class M3, item c; Class F, item 25): the
        # sealed-alignment cross-validation, per shot over
        # the whole shot's coverage — its own gate in the
        # brief's gate split; violations name the sealed
        # alignment as their source.
        xa = _alignment_cross_check(paired_by_shot, alignment,
                                    late_tol, early_tol)
        stats["alignment_violations"] = len(xa)
        violations.extend(xa)
    return violations, stats


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shotlist")
    ap.add_argument("--asr", required=True)
    ap.add_argument("--limits", default=str(DEFAULT_LIMITS))
    ap.add_argument("--spec", default=str(DEFAULT_SPEC))
    ap.add_argument("--adjudications", default=None,
                    help="voice-stage adjudication record (JSON) naming "
                         "the spelling variants this episode's voice "
                         "stage adjudicated; variants pair ONLY when "
                         "recorded here (v2.5 class (vi))")
    ap.add_argument("--timing-corrections", default=None,
                    help="hash-bound ASR timing-correction record "
                         "(JSON, v2.7 A5): consumed ONLY when the raw "
                         "stream fails the stamp sanity check; every "
                         "recorded old value must match the raw atom")
    ap.add_argument("--cues", default=None,
                    help="cue sheet (JSON, {spans: [...]}) the shots' "
                         "narration cue ids resolve against. v2.10 "
                         "(lab F-SYNC-3) measured the full-consumption "
                         "boundary exemption from each shot's last "
                         "cue end; v2.11 (Class F) deleted that "
                         "exemption and the cue sheet's authority "
                         "over the scan — the sheet is still parsed "
                         "and fail-closed here because other layers "
                         "bind it, but word_sync's scan runs to the "
                         "shot end unconditionally")
    ap.add_argument("--alignment", default=None,
                    help="sealed narration alignment record "
                         "(narration-alignment/1, v2.11 Class M3): "
                         "the audit cross-validates its pairings "
                         "against the alignment sealed at the voice "
                         "stage from the locked narration and this "
                         "ASR stream; the audited stream must be "
                         "the very stream the alignment binds")
    args = ap.parse_args()
    limits = json.loads(Path(args.limits).read_text(encoding="utf-8"))
    # v2.11 Batch 13 (W5): the word-sync tolerances live in
    # the ONE deliverable spec; hard reads, fail closed.
    sys.path.insert(0, str(Path(__file__).resolve()
                           .parent))
    import deliverable_spec
    _spec = deliverable_spec.load_spec(args.spec)
    early = _spec["word_sync"]["early_tolerance_s"]
    late = _spec["word_sync"]["late_tolerance_s"]
    shotlist = json.loads(Path(args.shotlist).read_text(encoding="utf-8"))
    import hashlib
    asr_raw = Path(args.asr).read_bytes()
    asr_sha = hashlib.sha256(asr_raw).hexdigest()
    asr_doc = json.loads(asr_raw.decode("utf-8"))
    asr = asr_doc["words"] if isinstance(asr_doc, dict) else asr_doc
    stamp_problems = check_asr_stamps(asr)
    if stamp_problems and not args.timing_corrections:
        print(f"FAIL — ASR stamp sanity: {len(stamp_problems)} "
              f"problem(s) in {args.asr} (sha256 {asr_sha}); the "
              f"stream is not in spoken order and will not be "
              f"paired around:")
        for p in stamp_problems:
            print(f"  - {p}")
        return 1
    if args.timing_corrections:
        if not stamp_problems:
            print("FAIL — a timing-correction record was supplied "
                  "but the raw ASR stream passes the stamp sanity "
                  "check; an unneeded record is not consumed")
            return 1
        try:
            corrections, rec_sha = load_timing_corrections(
                args.timing_corrections, asr_sha)
            asr = apply_timing_corrections(asr, corrections)
        except (ValueError, KeyError, TypeError,
                json.JSONDecodeError) as e:
            print(f"FAIL — timing-correction record unusable: {e}")
            return 1
        remaining = check_asr_stamps(asr)
        if remaining:
            print(f"FAIL — ASR stamp sanity still fails after the "
                  f"recorded corrections ({len(remaining)} "
                  f"problem(s)):")
            for p in remaining:
                print(f"  - {p}")
            return 1
        print(f"timing corrections: {len(corrections)} atom(s) from "
              f"{args.timing_corrections} (sha256 {rec_sha}) applied "
              f"to ASR sha256 {asr_sha}; corrected stream passes "
              f"the stamp sanity check")
    variants = frozenset()
    if args.adjudications:
        try:
            variants, adj_sha = load_adjudications(args.adjudications)
        except (ValueError, KeyError, TypeError,
                json.JSONDecodeError) as e:
            print(f"FAIL — adjudication record unusable: {e}")
            return 1
        print(f"adjudications: {len(variants)} variant pair(s) from "
              f"{args.adjudications} (sha256 {adj_sha})")
    cue_ends = None
    if args.cues:
        try:
            cue_ends = cue_end_map(json.loads(
                Path(args.cues).read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError) as e:
            print(f"FAIL — cue sheet unusable: {e}")
            return 1
        if not cue_ends:
            print(f"FAIL — cue sheet {args.cues} carries no usable "
                  f"spans; refusing to guess cue ends")
            return 1
        print(f"cue ends: {len(cue_ends)} cue(s) from {args.cues}; "
              f"the full-consumption exemption is measured from "
              f"each shot's last cue end (v2.10, lab F-SYNC-3)")
    alignment = None
    if args.alignment:
        try:
            alignment = json.loads(Path(args.alignment).read_text(
                encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"FAIL — sealed alignment record unusable: {e}")
            return 1
        na = _alignment_tool()
        problems = na.artifact_problems(alignment)
        if problems:
            print("FAIL — sealed alignment record unusable: "
                  + "; ".join(problems))
            return 1
        if alignment.get("asr_sha256") != asr_sha:
            print(f"FAIL — the audited ASR stream (sha256 "
                  f"{asr_sha}) is not the stream the sealed "
                  f"narration alignment binds (sha256 "
                  f"{alignment.get('asr_sha256')}); a cue "
                  f"validated by agreement with its own atoms "
                  f"proves nothing against the sealed alignment")
            return 1
        print(f"sealed alignment: {args.alignment} binds "
              f"narration sha256 "
              f"{alignment.get('narration_sha256')} to this "
              f"ASR stream; pairings cross-validated against it")
    violations, stats = audit(shotlist, asr, early, late, variants,
                              cue_ends=cue_ends,
                              alignment=alignment)
    print(f"word-sync audit: {stats['words_mode_shots']} words-mode shots, "
          f"{stats['words_checked']} words checked "
          f"({stats['variant_pairs']} adjudicated variant pair(s), "
          f"tolerances -{early:.2f}/+{late:.2f} s); "
          f"{stats['groups_mode_shots']} groups-mode shots, "
          f"{stats['groups_checked']} groups checked")
    if violations:
        print(f"FAIL — {len(violations)} violation(s):")
        for v in violations:
            print(f"  - {v}")
        return 1
    if stats["incomplete"]:
        # v2.11 (Class M1, F-36): pairings that could not be
        # derived — the audit is INCOMPLETE, exit 3, never a
        # PASS over an underivable pairing.
        print(f"INCOMPLETE — {len(stats['incomplete'])} "
              f"pairing(s) could not be derived:")
        for v in stats["incomplete"]:
            print(f"  - {v}")
        return 3
    print("PASS — every word reveals at its spoken onset; no stale elements")
    return 0


if __name__ == "__main__":
    sys.exit(main())
