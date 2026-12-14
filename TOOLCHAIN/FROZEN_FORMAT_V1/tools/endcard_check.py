"""EndCard gate (root fix, 2026-12-04; gate repair,
2026-12-04): the episode's closing NEXT card judged
against two records the episode did not write — the
series catalogue of what is already published and the
production queue of what comes next.

ROOT CAUSE (owner catches): E11's EndCard teased the Panic
of 1907, which was already Episode 3; the defect was
flagged in writing during E12's topic prep and STILL
recurred in E14, whose card again read "THE PANIC OF 1907"
when the next unproduced topic was the Bank Holiday of
1933. Every existing check compared the card against the
episode's own design outputs, so a wrong promise passed
every gate. A lesson written as prose did not stop the
recurrence; this gate fails closed instead.

THE CHECK. A card is any shot — ANY template — whose
props carry a `card` (gate repair E2: the scan once keyed
on template == "EndCard" only, so a NEXT card under any
other template name was never seen). A NEXT card (an
EndCard template, or a card carrying a promise marker —
below) is judged in full:
  (a) ALREADY_PUBLISHED: no card field — kicker, title or
      subline (gate repair E1: the subline was never read;
      a correct title over a poisoned subline passed) —
      may name a published episode's topic or alias.
  (b) NOT_NEXT_IN_QUEUE: the card title must EQUAL the
      card_title of the queue's head — the next unproduced
      topic — in docs/series-catalogue.json.
  (b2) NOT_NEXT_IN_QUEUE, EVERY FIELD (third + fourth
      re-attacks, 2026-12-05): the queue prong once read
      the title only, so a correct title over a subline
      promising the queue's SECOND entry rendered the
      wrong future episode and passed, and a non-NEXT
      card naming a queued episode was never compared
      to the queue at all. Now EVERY rendered field of
      EVERY card is judged against the queue: a mention
      of any queued episode beyond the head — in the
      kicker, the title or the subline — fails
      NOT_NEXT_IN_QUEUE wherever it appears. Naming the
      head itself is the correct promise and never a
      violation.
  (b3) THE PROMISED TITLE ITSELF (round 5, 2026-12-05):
      (a) and (b2) police names the catalogue knows, so
      a marker-carried promise naming an INVENTED title
      matched nothing and passed. Now a title the
      marker machinery extracts from any rendered field
      must BE the effective queue head: published
      (prong (a) owns it — precedence kept),
      queued-but-not-head, and unknown titles alike
      fail NOT_NEXT_IN_QUEUE.
  (c) SELF_TEASE (gate repair E3): no NEXT-card field may
      name the in-production episode's own topic, which
      the catalogue records as `in_production` when the
      topic stage commits it — an unpopped queue head
      equal to the episode's own topic otherwise lets an
      episode tease itself and pass. The queue the card
      is judged against EXCLUDES the in-production
      episode (round 4, E-F): while E15 is in production
      its own topic still heads the recorded queue, and
      its correct promise is the NEXT entry after itself.
A non-NEXT card (a chapter card, a section card) makes no
next-promise, so prongs (a) and (b2) apply to it, over all
its fields: naming an already-published episode — or a
queued episode beyond the head — on any card is the
defect shape wherever it sits. (E14_75's PhotoCard
subline names E14's OWN topic — unpublished, in
production — and passes: prong (a) is about published
topics, the queue prong is about queued topics, and the
self-tease prong binds NEXT cards only.)

PROMISE MARKERS + RENDERED SURFACES (fourth + fifth
re-attacks, 2026-12-05): the promise wordings are a
FAMILY — NEXT, UP NEXT, COMING NEXT, COMING UP, NEXT
TIME, NEXT WEEK, IN OUR NEXT FILM and their kin
(PROMISE_MARKERS) — judged in any rendered field and
any position: as a card's kicker, opening a card field
with a separator, standing alone as a text segment, or
inline in statement/caption text after a separator from
the family {• · : / – — -} (or, for display-case kinetic
text, plain whitespace). And the scan reads what
RENDERS, not only props.card: every rendered text
surface of every shot — card fields, statement text,
captions — is scanned for a marker-carried promise
WHETHER OR NOT the shot also carries a card (a decoy
card can no longer hide the promise actually shown).

Comparisons use normalise() — case, punctuation and a
leading "THE" are not identity, and (gate repair E4)
diacritics are stripped and Cyrillic/Greek confusables
folded, so "Pánic" cannot split into "P NIC" and a
Cyrillic А cannot split "BANK" into "B NK". A value that
normalises to the EMPTY string (a punctuation-only title
or queue card_title) is INCOMPLETE, never a match — "!!!"
vs "???" once compared equal and passed. A value carrying
non-ASCII the folding cannot resolve is likewise
INCOMPLETE: the check refuses to guess what it cannot
read cleanly. The catalogue's entry shapes are validated
at load (gate repair E5): a malformed entry is a
CatalogueError — INCOMPLETE at the layer — never an
AttributeError crash mid-check.

The two sources are independent by construction: the card
literal comes from the episode's shotlist; the truth
comes from the series catalogue, which the episode's
topic stage maintains (see the catalogue's own
"maintenance" field and docs/STAGE_RULES.md, topic
stage). The preflight layer binds the catalogue's SHA-256
into its record, and the seal verifies that hash against
the canonical catalogue on main (episode_state rootfix
binding, era deletion family 4: every open entry) — a
stale or substituted catalogue
file cannot silently stand in for the record (gate
repair E3).

FAIL CLOSED: a NEXT card with a missing or unreadable
catalogue is INCOMPLETE, never a pass. A card with no
text at all makes no promise and is recorded NO_CARD —
not a violation, so lab and fixture preflights without a
series card stay green. ONE EXCEPTION (root-fix
batch 2, item 5, 2026-12-04): in a shotlist that declares
its episode identity — a real episode packet — an EndCard
shot with an empty title FAILS in the preflight layer
(run_endcard_layer): the series format's closing card is
the promise this gate exists to judge, and an untitled
card would pass it unjudged.
"""

import json
import re
import unicodedata
from pathlib import Path


class CatalogueError(Exception):
    """The series catalogue is missing or malformed — the
    check cannot run, which is INCOMPLETE, never a pass."""


# Cyrillic / Greek letters that render identically (or
# near-identically) to Latin capitals. Folded AFTER
# upper-casing, so only the capital forms are needed.
_CONFUSABLES = {
    "А": "A", "В": "B", "Е": "E", "К": "K",
    "М": "M", "Н": "H", "О": "O", "Р": "P",
    "С": "C", "Т": "T", "Х": "X",
    "Α": "A", "Β": "B", "Ε": "E", "Η": "H",
    "Ι": "I", "Κ": "K", "Μ": "M", "Ν": "N",
    "Ο": "O", "Ρ": "P", "Τ": "T", "Χ": "X",
    "Ζ": "Z",
}


# Round 6 (re-attack A): the invisible characters — soft
# hyphen (U+00AD), zero-width space (U+200B), word joiner
# (U+2060), BOM / zero-width no-break space (U+FEFF). They
# render as nothing, so no legitimate card text carries
# one; before this round they survived the fold, and a
# marker or a promised name split by one was invisible to
# every scan that read the raw text while the folded name
# comparison read a different string. The fold strips
# them at the single source, so normalise, the
# cleanliness judgement and (round 6) marker detection
# all read the same text.
#
# Round 8 (re-attack 3, N-b): the four-character list was
# the same denylist shape one level down — ZWNJ (U+200C),
# ZWJ (U+200D), U+2063, U+180E and the rest of the format
# family survived it, splitting 'NEXT' and '1907' exactly
# as the listed four had. The fold now strips by Unicode
# CATEGORY: every category-Cf (format) character, plus
# the combining grapheme joiner U+034F (category Mn,
# combining class 0, so the combining strip keeps it).
# The class is closed by the standard, not by a list
# that grows one attack at a time.


def _fold(text):
    """NFKD, combining marks stripped, confusables folded
    to Latin, invisible characters stripped — every
    Unicode format character (category Cf) and U+034F
    (round 8). Returns the folded string (not yet
    upper-cased or punctuation-normalised)."""
    s = unicodedata.normalize("NFKD", str(text))
    s = "".join(c for c in s if not unicodedata.combining(c)
                and unicodedata.category(c) != "Cf"
                and c != "\u034f")
    return "".join(_CONFUSABLES.get(c, c) for c in s)


def _clean(text):
    """True iff every letter of the folded text is plain
    ASCII — the comparison can read the value exactly.
    A value with letters the folding cannot resolve
    (other scripts, ligatures) is not clean, and a check
    over it is INCOMPLETE rather than a guess."""
    return all((not c.isalpha()) or c.isascii()
               for c in _fold(text))


def normalise(text):
    """Identity for titles: diacritics stripped and
    confusables folded, upper-case, punctuation to
    spaces, whitespace collapsed, one leading THE dropped.
    'THE PANIC OF 1907', 'Panic of 1907' and 'the panic of
    1907.' are the same title; so are 'Pánic of 1907' and
    its Cyrillic-А homoglyph twin."""
    s = _fold(text).upper()
    s = re.sub(r"[^A-Z0-9]+", " ", s)
    s = " ".join(s.split())
    if s.startswith("THE "):
        s = s[4:]
    return s


def _validate_entry(entry, where, need_topic=True):
    if not isinstance(entry, dict):
        raise CatalogueError(
            f"series catalogue {where} entry is not an "
            f"object: {entry!r}")
    if need_topic and not isinstance(entry.get("topic"),
                                     str):
        raise CatalogueError(
            f"series catalogue {where} entry carries no "
            f"string 'topic': {entry!r}")
    aliases = entry.get("aliases")
    if aliases is not None and (
            not isinstance(aliases, list)
            or any(not isinstance(a, str) for a in aliases)):
        raise CatalogueError(
            f"series catalogue {where} entry 'aliases' "
            f"must be a list of strings: {entry!r}")
    card_title = entry.get("card_title")
    if card_title is not None \
            and not isinstance(card_title, str):
        raise CatalogueError(
            f"series catalogue {where} entry 'card_title' "
            f"must be a string: {entry!r}")


def load_catalogue(path):
    p = Path(path)
    if not p.is_file():
        raise CatalogueError(
            f"series catalogue not found at {p} — a titled "
            f"EndCard cannot be certified without it")
    try:
        doc = json.loads(p.read_text())
    except (OSError, ValueError) as exc:
        raise CatalogueError(
            f"series catalogue at {p} is unreadable: {exc}")
    if not isinstance(doc, dict) \
            or not isinstance(doc.get("published"), list) \
            or not isinstance(doc.get("queue"), list):
        raise CatalogueError(
            f"series catalogue at {p} must carry 'published' "
            f"and 'queue' lists")
    # Gate repair E5: entry shapes are validated HERE, at
    # load, so a malformed entry (a null, a string, a
    # missing topic) is a CatalogueError — INCOMPLETE at
    # the layer — and can never crash assess_card.
    for entry in doc["published"]:
        _validate_entry(entry, "'published'")
    for entry in doc["queue"]:
        _validate_entry(entry, "'queue'")
    in_production = doc.get("in_production")
    if in_production is not None:
        _validate_entry(in_production, "'in_production'")
    return doc


def _published_names(catalogue):
    for entry in catalogue["published"]:
        yield entry, [entry.get("topic")] + \
            list(entry.get("aliases") or [])


def _mentions(field_norm, name_norm):
    """A normalised field MENTIONS a normalised topic
    name iff it equals it or carries it as a whole
    word-boundary phrase. Titles name their topic
    exactly, but a subline names one inside a sentence —
    "... The Panic of 1907 returns." — and gate repair
    E1's defect lived in exactly that embedding, so
    prong (a) matches mentions, not only equality."""
    return bool(name_norm) and (
        field_norm == name_norm
        or f" {name_norm} " in f" {field_norm} ")


# Round 7 (third re-attack): the stopwords dropped
# when a name's year is woven to the front — the same
# family the catalogue checker treats as carrying no
# identity of their own (catalogue_check
# ._TITLE_STOPWORDS).
_WOVEN_STOPWORDS = {"THE", "OF", "AND", "A", "AN",
                    "IN", "ON", "TO"}


def _name_forms(name):
    """The normalised forms a catalogue name is compared
    under (supplement S2): the name itself, and — when
    the year is an APPOSITIVE suffix ("Jekyll Island,
    1910") — the name with that year dropped. Published
    topics carry their year; card titles drop it
    ("JEKYLL ISLAND") — before this repair prong (a)
    matched nothing and only the queue prong ever fired.
    The stripped form also closes the day-after case:
    once the promised episode is itself published, its
    own NEXT card names a published topic under the
    stripped form. The strip is deliberately narrow: a
    year woven INTO the name ("Panic of 1907") is the
    name's identity, and stripping it would leave the
    fragment "PANIC OF", which mention-matches every
    other panic — the repair's own control (E14_75's
    subline, "THE PANIC OF 1893") caught exactly that.
    A topic whose short title reorders the year
    ("1907 Panic") carries it as a recorded alias in
    the catalogue instead, and flows through the same
    comparison.

    ROUND 4 (fourth re-attack, E-C/E-D): two more
    recorded-shape variants join the forms — the
    year-REORDERED form ("Crash of 1929" is also
    "1929 CRASH": the reorder is computed from the
    name's own trailing year, so it can only ever name
    this episode), and the PLURALISED form of a PANIC
    name ("The Panics of 1907"). Both are full-name
    forms matched as mentions, so ordinary prose ("the
    panics of the era") matches nothing: a form is the
    whole name, never a fragment.

    ROUND 7 (third re-attack): the reorder also joins
    in its WOVEN shape — year to the front, the base's
    stopwords dropped. "The Crime of 1873" reorders
    naturally to "1873 CRIME", but the round-4 form
    kept the base's leading article ("1873 THE
    CRIME"), a phrase nobody writes, and the
    alias-free E5 escaped prong (a) under its own
    woven name (likewise E9's "1971 CLOSING GOLD
    WINDOW"). The year anchors the woven form to
    this episode alone, so dropping stopwords cannot
    widen it onto another name — the reason the
    fragment ban (bare "CRIME") does not apply to a
    year-carrying form."""
    forms = [normalise(name)]
    tail = str(name).rstrip()
    head, sep, year = tail.rpartition(",")
    if sep and year.strip().isdigit() \
            and len(year.strip()) == 4:
        stripped = normalise(head)
        if stripped and stripped not in forms:
            forms.append(stripped)
    m = re.match(r"^(?P<base>.+?)[,\s]+(?:OF\s+)?"
                 r"(?P<year>\d{4})$", tail, re.IGNORECASE)
    if m:
        base = m.group("base")
        if base.upper().endswith(" OF"):
            base = base[:-3].rstrip()
        reordered = normalise(f"{m.group('year')} {base}")
        if reordered and reordered not in forms:
            forms.append(reordered)
        woven_base = " ".join(
            w for w in base.split()
            if normalise(w) not in _WOVEN_STOPWORDS)
        woven = normalise(f"{m.group('year')} {woven_base}")
        if woven_base and woven not in forms:
            forms.append(woven)
        # Round 6 (re-attack A): the woven-year BASE form.
        # "The Debt Payoff of 1835" also names itself
        # "DEBT PAYOFF" — an episode with no recorded
        # aliases previously escaped prong (a) entirely
        # under its own year-less name (a card reading
        # "The Debt Payoff, undone."). The base joins the
        # forms ONLY when it carries at least two words
        # after normalisation: a one-word base is the
        # fragment the S2 note refuses — "PANIC" (of
        # 1907), "CRIME" (of 1873) and "CRASH" (of 1929)
        # would mention-match ordinary prose and every
        # other panic. Across the real catalogue the rule
        # adds exactly one form: DEBT PAYOFF.
        base_form = normalise(base)
        if len(base_form.split()) >= 2 \
                and base_form not in forms:
            forms.append(base_form)
    pluralised = [re.sub(r"\bPANIC\b", "PANICS", form)
                  for form in list(forms)]
    for form in pluralised:
        if form not in forms:
            forms.append(form)
    return forms


def _raw_clean(text):
    """Supplement S8: the RAW text is clean — letters,
    digits and spaces only, once trimmed. Normalise
    strips punctuation, so "!!! THE BANK HOLIDAY ???"
    laundered into a queue match before this repair;
    a card (or queue head) whose printed text carries
    anything else is not readable exactly as printed
    and the check is INCOMPLETE."""
    trimmed = str(text).strip()
    # Audit 2026-12-11: "THE S&L CRISIS" returned
    # INCOMPLETE (ampersand) while other dropped topics
    # FAILed, and the queue's own "AMERICA'S DEBT" carries
    # an apostrophe. & and ' are legitimate printed title
    # characters; normalise still judges identity, so a
    # dropped-topic card now FAILs cleanly.
    return bool(trimmed) and all(
        ch.isascii() and (ch.isalnum() or ch in " &'")
        for ch in trimmed)


def _same_entry(entry, own_names):
    """Whether a queue entry IS one of the named topics
    (the in-production episode), under every name form."""
    forms = set()
    for n in (entry.get("topic"), entry.get("card_title")):
        if n:
            forms.update(_name_forms(n))
    own = set()
    for n in own_names:
        if n:
            own.update(_name_forms(n))
    return bool(forms & own)


def assess_card(card, catalogue):
    """Judge one card against the catalogue. `card` is
    {kicker, title, subline, is_next} — find_cards builds
    it; a bare {title} dict is judged as a NEXT card (the
    assessor's subject is the closing promise). A card
    carrying is_closing (find_cards marks the last
    card-bearing shot's cards) is judged as a promise
    surface even when it is not a NEXT card (round 7,
    prong (b4)). Returns {state: PASS/FAIL/INCOMPLETE,
    violations, matched_published, matched_field,
    matched_queue, expected_title, reason}."""
    violations = []
    matched = None
    matched_field = None
    matched_queue = None
    fields = [(name, card.get(name))
              for name in ("kicker", "title", "subline")
              if card.get(name)
              and str(card.get(name)).strip()]
    # Round 6 (re-attack A): the mention prongs also
    # judge the JOINED field — the present fields read
    # as one rendered whole, in (kicker, title, subline)
    # order. A published name split across the title /
    # subline boundary ("THE PANIC" / "OF 1907") matched
    # no single field and escaped (a), (b2) and (c)
    # alike; the joined text is what the viewer reads.
    # The equality prong and (b3) do NOT read it — the
    # title alone is the promise's identity there.
    if len(fields) >= 2:
        fields = fields + [(
            "joined", " ".join(str(t) for _n, t in fields))]
    is_next = card.get("is_next", True)
    # Round 4, E-F: the queue the promise is judged
    # against EXCLUDES the in-production episode — while
    # an episode is in production its own topic still
    # heads the recorded queue, and its correct promise
    # is the next entry after itself.
    in_production = catalogue.get("in_production") or {}
    own_names = [in_production.get("card_title"),
                 in_production.get("topic")]
    queue = catalogue["queue"]
    if any(own_names):
        effective_queue = [e for e in queue
                           if not _same_entry(e, own_names)]
    else:
        effective_queue = list(queue)
    # Gate repair E4: a judged value the folding cannot
    # read cleanly makes the whole check INCOMPLETE.
    for _name, text in fields:
        if not _clean(text):
            return {"state": "INCOMPLETE",
                    "violations": violations,
                    "matched_published": matched,
                    "matched_field": matched_field,
                    "matched_queue": matched_queue,
                    "expected_title": None,
                    "reason": f"card {_name} carries letters "
                              f"the title folding cannot "
                              f"resolve — the check cannot "
                              f"read it cleanly"}
    # (a) ALREADY_PUBLISHED — every field of every card,
    # matched as a mention (a topic named inside a
    # subline's sentence counts, not only an exact title),
    # under every form of the published name (the year-
    # stripped form included, supplement S2).
    for name, text in fields:
        want = normalise(text)
        if not want:
            continue
        for entry, names in _published_names(catalogue):
            if any(n and any(_mentions(want, form)
                             for form in _name_forms(n))
                   for n in names):
                matched = entry.get("n")
                matched_field = name
                violations.append("ALREADY_PUBLISHED")
                break
        if matched is not None:
            break
    # (b2) NOT_NEXT_IN_QUEUE, every field (third +
    # fourth re-attacks): any field of any card naming
    # a queued episode BEYOND the (effective) head
    # promises the wrong future episode wherever it
    # renders. The NEXT card's title is exempt here —
    # the equality prong below owns it. Naming the
    # head is the correct promise, never a violation.
    for name, text in fields:
        if is_next and name == "title":
            continue
        want = normalise(text)
        if not want:
            continue
        hit = None
        for entry in effective_queue[1:]:
            names = [entry.get("topic"),
                     entry.get("card_title")] + \
                list(entry.get("aliases") or [])
            if any(n and any(_mentions(want, form)
                             for form in _name_forms(n))
                   for n in names):
                hit = entry
                break
        if hit is not None and name == "joined" \
                and is_next:
            # Round 6: the joined field exists to catch a
            # name SPLIT across fields. When the title
            # alone already names this entry, the hit is
            # the title's own — the equality prong below
            # owns a NEXT card's title, and reporting it
            # here too would double-count one promise.
            t_want = normalise(card.get("title") or "")
            names = [hit.get("topic"),
                     hit.get("card_title")] + \
                list(hit.get("aliases") or [])
            if t_want and any(
                    n and any(_mentions(t_want, form)
                              for form in _name_forms(n))
                    for n in names):
                hit = None
        if hit is not None:
            matched_queue = hit.get("topic")
            if matched_field is None:
                matched_field = name
            violations.append("NOT_NEXT_IN_QUEUE")
            break
    # (b3) THE PROMISED TITLE ITSELF (round 5): prongs
    # (a) and (b2) police names the catalogue KNOWS —
    # a marker-carried promise naming an INVENTED
    # title matched nothing and passed ('Next: THE
    # GLASS STEAGALL ACT' in a subline under a correct
    # title). The marker machinery's extraction is the
    # trigger: a title it extracts from ANY rendered
    # field must BE the effective queue head — under
    # the head's name forms — whether it is published
    # (prong (a) owns those; its precedence is kept by
    # skipping them here), queued-but-not-head (b2
    # usually names it too), or unknown to the
    # catalogue entirely. Judged only when an
    # effective head exists to BE; an empty effective
    # queue is the INCOMPLETE paths' case below.
    head_forms = set()
    published_forms = set()
    if effective_queue:
        head0 = effective_queue[0]
        for n in (head0.get("topic"),
                  head0.get("card_title")):
            if n:
                head_forms.update(_name_forms(n))
        for _entry, names in _published_names(catalogue):
            for n in names:
                if n:
                    published_forms.update(_name_forms(n))
        for name, text in fields:
            if name == "joined":
                # (b3) reads real fields only: on the
                # joined text the extractor would take
                # the head title plus the subline as one
                # "promised title" and refuse every
                # legitimate card (round 6).
                continue
            for promised in _promised_titles(text):
                pn = normalise(promised)
                if not pn:
                    continue
                if any(_mentions(pn, form)
                       or _mentions(form, pn)
                       for form in published_forms):
                    continue
                if pn in head_forms:
                    continue
                if "NOT_NEXT_IN_QUEUE" not in violations:
                    violations.append("NOT_NEXT_IN_QUEUE")
                if matched_field is None:
                    matched_field = name
    # (b4) THE CLOSING SURFACE (round 7): (b3) triggers
    # on the marker machinery's extraction, so a BARE
    # invented title on a non-NEXT card extracted
    # nothing and passed ('THE GLASS STEAGALL ACT' as
    # a PhotoCard's whole title) — while the same
    # words behind a marker failed. A card in the
    # CLOSING position — the episode's last card
    # surface, find_cards marks it is_closing — is a
    # promise surface whatever its template: the last
    # title the viewer reads is the episode's closing
    # word, and a title standing there must BE the
    # effective queue head, marker or no marker.
    # Mid-episode cards keep their treatment — a bare
    # unknown title there is content for the factual
    # pass, not a queue promise. Published names are
    # skipped here: prong (a) owns them and has
    # already run on this field.
    if not is_next and card.get("is_closing") \
            and effective_queue:
        closing_title = card.get("title")
        if closing_title and normalise(closing_title):
            pn = normalise(closing_title)
            if not any(_mentions(pn, form)
                       or _mentions(form, pn)
                       for form in published_forms) \
                    and pn not in head_forms \
                    and "NOT_NEXT_IN_QUEUE" not in violations:
                violations.append("NOT_NEXT_IN_QUEUE")
                if matched_field is None:
                    matched_field = "title"
    if not is_next:
        return {"state": "FAIL" if violations else "PASS",
                "violations": violations,
                "matched_published": matched,
                "matched_field": matched_field,
                "matched_queue": matched_queue,
                "expected_title": None, "reason": None}
    # (c) SELF_TEASE — a NEXT card naming the episode's
    # own in-production topic (gate repair E3).
    if any(own_names):
        for _name, text in fields:
            want = normalise(text)
            if want and any(
                    n and any(_mentions(want, form)
                              for form in _name_forms(n))
                    for n in own_names):
                violations.append("SELF_TEASE")
                break
    # A NEXT card whose title normalises to nothing (or
    # which has no title at all) makes a promise the queue
    # prong cannot read — INCOMPLETE, never a match (gate
    # repair E4). Prong (a) has already run: a false title
    # hiding in the subline FAILs above, not here.
    title = card.get("title")
    if not title or not normalise(title):
        return {"state": "FAIL" if violations
                else "INCOMPLETE",
                "violations": violations,
                "matched_published": matched,
                "matched_field": matched_field,
                "matched_queue": matched_queue,
                "expected_title": None,
                "reason": None if violations else
                "the NEXT card carries no readable title — "
                "its promise cannot be checked against "
                "the queue"}
    # Supplement S8: the RAW title must be clean printed
    # text. Normalise strips punctuation, so a dirty
    # title laundered into a queue match; a title that
    # is not letters/digits/spaces exactly as printed
    # cannot be certified as the promise the viewer
    # reads — INCOMPLETE. (Prong (a) has already run: a
    # published name on a dirty card still FAILs above.)
    if not _raw_clean(title):
        return {"state": "FAIL" if violations
                else "INCOMPLETE",
                "violations": violations,
                "matched_published": matched,
                "matched_field": matched_field,
                "matched_queue": matched_queue,
                "expected_title": None,
                "reason": None if violations else
                "the NEXT card's raw title carries "
                "characters beyond letters, digits and "
                "spaces — the promise must be checkable "
                "exactly as printed"}
    if not effective_queue:
        return {"state": "INCOMPLETE",
                "violations": violations,
                "matched_published": matched,
                "matched_field": matched_field,
                "matched_queue": matched_queue,
                "expected_title": None,
                "reason": "catalogue queue is empty (once "
                          "the in-production episode is "
                          "excluded) — no next topic exists "
                          "to promise"}
    head = effective_queue[0]
    expected = head.get("card_title") or head.get("topic")
    if not head.get("card_title"):
        return {"state": "INCOMPLETE",
                "violations": violations,
                "matched_published": matched,
                "matched_field": matched_field,
                "matched_queue": matched_queue,
                "expected_title": expected,
                "reason": "queue head carries no card_title — "
                          "the catalogue is incomplete"}
    if not _clean(expected) or not normalise(expected) \
            or not _raw_clean(expected):
        return {"state": "INCOMPLETE",
                "violations": violations,
                "matched_published": matched,
                "matched_field": matched_field,
                "matched_queue": matched_queue,
                "expected_title": expected,
                "reason": "queue head card_title cannot be "
                          "read cleanly (unresolvable letters, "
                          "punctuation only, or characters "
                          "beyond letters/digits/spaces as "
                          "printed) — an empty or laundered "
                          "normalisation is never a match"}
    if normalise(expected) != normalise(title):
        violations.append("NOT_NEXT_IN_QUEUE")
    return {"state": "FAIL" if violations else "PASS",
            "violations": violations,
            "matched_published": matched,
            "matched_field": matched_field,
            "matched_queue": matched_queue,
            "expected_title": expected, "reason": None}


# The promise-marker family (fourth + fifth + seventh
# re-attacks — NEXT EPISODE is the seventh's E-H): a
# closing promise is worded many ways, and the gate
# judges the WORDING, not one spelling of it. Longest
# first — the inline alternation must prefer "UP NEXT"
# over "NEXT", "NEXT TIME" over "NEXT".
PROMISE_MARKERS = (
    "IN OUR NEXT FILM", "IN THE NEXT EPISODE",
    "IN OUR NEXT VIDEO", "IN OUR NEXT EPISODE",
    "COMING NEXT", "COMING UP", "COMING SOON",
    "NEXT TIME", "NEXT WEEK", "UP NEXT", "NEXT UP",
    "NEXT EPISODE", "NEXT FILM", "NEXT")
_MARKER_SET = frozenset(PROMISE_MARKERS)
_MARKER_ALT = "|".join(
    (chr(92) + "s+").join(re.escape(w) for w in m.split(" "))
    for m in sorted(PROMISE_MARKERS, key=len, reverse=True))
#: A marker + separator + remainder, anywhere in a line
#: (fifth re-attack, W1: the separator family includes
#: the bullet • and the middle dot ·, not only the
#: colon). Group 2 is the separator: when it carries no
#: separator CHARACTER the join is plain whitespace and
#: the caller applies the display-case discipline.
#: Round 8 (re-attack 3, N6/N7): the family gains the
#: right-pointing guillemet » and the arrow → — both are
#: printed NEXT separators in the wild, and sentence-case
#: text behind them was read as prose before this round.
_NEXT_INLINE = re.compile(
    r"(?<![A-Za-z])(" + _MARKER_ALT + r")"
    r"(\s*[•·:/–—-›|»→]\s*|\s+)"
    r"(\S.*)$", re.IGNORECASE)
_SEPARATOR_CHARS = "•·:/–—-›|»→"


def _marker_form(text):
    """The normalised promise marker a whole segment /
    line / kicker carries, or None."""
    n = normalise(text)
    return n if n in _MARKER_SET else None


def _display_case(text):
    """Display-case kinetic text: at least three letters,
    at least 60% of them upper-case (after folding).
    The whitespace-separator form fires only on this —
    'NEXT THE PANIC OF 1907' is a rendered promise;
    'Next morning, the chain…' is prose."""
    letters = [c for c in _fold(str(text)) if c.isalpha()]
    if len(letters) < 3:
        return False
    upper = sum(1 for c in letters if c.isupper())
    return upper / len(letters) >= 0.6


def _separator_ok(sep, remainder):
    """A separator CHARACTER always joins a marker to
    its promise; plain whitespace joins only when the
    remainder is display-case kinetic text."""
    if any(ch in sep for ch in _SEPARATOR_CHARS):
        return True
    return _display_case(remainder)


#: Round 8 (re-attack 3, N8): the COMMA form — a marker
#: joined to its promise by a comma alone ('Next time,
#: the Glass-Steagall Act.'). On loose surfaces the comma
#: form stays known-name-only (find_weak_next_cards —
#: prose lives there), but on a CARD FIELD the comma form
#: with a TITLE-CASED remainder is a promise the (b3)
#: prong must judge: before this round an invented title
#: behind a comma extracted nothing and passed. The
#: title-case discipline is what separates the promise
#: from prose: 'the auditors arrived' extracts nothing.
_NEXT_COMMA = re.compile(
    r"(?<![A-Za-z])(" + _MARKER_ALT + r")"
    r"\s*,\s*(\S.*)$", re.IGNORECASE)
_SMALL_WORDS = {"the", "of", "a", "an", "and", "or",
                "to", "in", "on", "for"}


def _title_cased(text):
    """Whether a comma-form remainder reads as a TITLE:
    at least two words, at least one content word (not a
    small function word), and every content word that
    carries a letter capitalised. 'the Glass-Steagall
    Act' qualifies; 'the auditors arrived' and 'the
    chain held' are prose and do not."""
    words = [w for w in re.split(
        r"\s+", str(text).strip().strip(".!?")) if w]
    if len(words) < 2:
        return False
    content = []
    for w in words:
        letters = [c for c in w if c.isalpha()]
        if not letters:
            continue
        if w.lower().strip(".,;:") in _SMALL_WORDS:
            continue
        content.append(letters[0])
    return bool(content) and all(c.isupper()
                                 for c in content)


def _marker_in_field(text):
    """(marker, remainder) when a card field OPENS with
    a promise marker + separator — 'NEXT TIME: THE
    BLACK FRIDAY' as a title, 'COMING NEXT' as a whole
    kicker — else None. A whole-field marker (no
    remainder) returns (marker, None).

    Round 6: detection runs on the FOLDED text. The
    name comparison always folded (homoglyphs, and now
    the stripped invisibles); marker detection read the
    raw string, so a marker split by a soft hyphen or
    written with a Greek Nu was no marker at all while
    the name it carried still folded to a catalogue
    name — the two halves of the gate read different
    texts. The fold preserves case and punctuation, so
    the display-case discipline is unaffected."""
    s = _fold(str(text)).strip()
    whole = _marker_form(s)
    if whole:
        return whole, None
    m = _NEXT_INLINE.match(s)
    if m and _separator_ok(m.group(2), m.group(3)):
        return normalise(m.group(1)), m.group(3).strip()
    # Round 8: the comma form at a field's opening, under
    # the title-case discipline ('Next time, The
    # Glass-Steagall Act' is a next-card; 'Next time, the
    # auditors arrived' is prose).
    m = _NEXT_COMMA.match(s)
    if m and _title_cased(m.group(2)):
        return normalise(m.group(1)), m.group(2).strip()
    return None


def _promised_titles(text):
    """Every promised title the marker machinery
    extracts from ONE rendered field (round 5): the
    remainder of a field-opening marker
    (_marker_in_field) and of every inline marker
    (_NEXT_INLINE under the separator discipline —
    the same extraction _loose_next_card performs on
    loose text surfaces, applied to card fields, which
    the loose scan skips). Text the extractor treats
    as no-title extracts nothing: a whole-field marker
    carries no remainder, and a marker joined by plain
    whitespace to non-display-case text ('Next
    morning, the chain…') is prose, not a promise."""
    out = []
    mk = _marker_in_field(text)
    if mk and mk[1]:
        out.append(mk[1])
    if _marker_form(text):
        # A field that IS a bare marker promises no title:
        # the inline scan below would otherwise re-read
        # the marker's own tail as its remainder ('NEXT
        # EPISODE' -> 'EPISODE', 'NEXT TIME' -> 'TIME')
        # and (b3) would refuse the marker itself.
        return out
    for m in _NEXT_INLINE.finditer(_fold(str(text))):
        if _separator_ok(m.group(2), m.group(3)):
            rem = m.group(3).strip()
            if rem and rem not in out:
                out.append(rem)
    # Round 8: the comma form anywhere in the field,
    # under the same title-case discipline — an invented
    # title behind a comma on a NEXT card's field is
    # judged by (b3) like any other extracted promise.
    for m in _NEXT_COMMA.finditer(_fold(str(text))):
        rem = m.group(2).strip()
        if rem and _title_cased(rem) and rem not in out:
            out.append(rem)
    return out


def _prop_strings(node, out, skip=frozenset()):
    """Every string value under a props subtree,
    skipping the subtrees rooted at `skip` keys."""
    if isinstance(node, str):
        out.append(node)
    elif isinstance(node, dict):
        for key, val in node.items():
            if key in skip:
                continue
            _prop_strings(val, out, skip)
    elif isinstance(node, list):
        for val in node:
            _prop_strings(val, out, skip)


#: Prop keys that never reach the screen as text
#: (round 8, re-attack 3, N-c): declarations, geometry,
#: timing — the same set the validator's production-note
#: scan skips (validate_shotlist.STRING_SKIP_KEYS).
#: 'band_none' is the proven member: contracts.json
#: records it as 'a declaration, not a visual prop —
#: the layout ignores it', yet the loose scan read it
#: as a rendered surface, so a decoy promise planted
#: there ('NEXT: <the correct head>') was judged INSTEAD
#: of the caption the viewer actually sees, and the
#: shot's one loose-card slot was spent on the decoy.
_NON_RENDERED_KEYS = frozenset({
    "band_none", "asset_override", "band", "focus",
    "crop", "camera", "focal", "path", "bandWindow",
    "pathWindow", "reveal", "words", "groups", "anchors",
    "zone", "side", "anchor", "docAspect"})


def _title_text(text):
    """An extracted promise title with its SENTENCE
    punctuation removed: a promise extracted from a
    sentence ('Next time, the Black Friday.') carries
    the sentence's terminal period, which is not part
    of the title as printed — the S8 raw-title check
    judges titles, not sentence terminators. (Card
    FIELDS are not stripped: a title standing in a
    field is judged exactly as printed.)"""
    t = str(text).strip().rstrip(".!?").strip()
    # Channel prefix form: "Next, on Time and Ledger: TITLE"
    if ":" in t:
        head, _, tail = t.partition(":")
        if "time and ledger" in head.lower() and tail.strip():
            t = tail.strip().rstrip(".!?").strip()
    return t


def _loose_next_card(shot):
    """ROUND-3 P4, extended round 4 — a promise carried
    on a RENDERED TEXT SURFACE outside a props.card
    dict: statement text, a DocPage caption, any string
    the shot renders. The scan runs whether or not the
    shot also carries a card (fourth re-attack, E-B: a
    decoy card hid the promise actually shown). Forms:
    a marker inline in any position after a separator
    ('UP NEXT: …', 'NEXT • …', display-case 'NEXT …'),
    a marker standing alone as a segment (segments
    split on newlines and ' / ', any position), or a
    marker standing alone as a line with the title on
    the following lines. The shapes stay narrow — a
    marker must stand alone or carry a separator — so
    prose ('Next morning, the chain…') never fires.
    Returns the card dict or None."""
    props = shot.get("props") or {}
    strings = []
    for key, val in props.items():
        if key == "card" or key in _NON_RENDERED_KEYS:
            continue
        _prop_strings(val, strings, _NON_RENDERED_KEYS)
    for text in strings:
        # Round 6: the loose scan reads the FOLDED text,
        # like every other marker scan — a soft hyphen
        # inside the marker or the promised name no
        # longer splits it for this surface alone.
        lines = [ln for ln in _fold(str(text)).split("\n")]
        for i, line in enumerate(lines):
            for m in _NEXT_INLINE.finditer(line):
                if not _separator_ok(m.group(2),
                                     m.group(3)):
                    continue
                return {"shot_id": shot.get("shot_id"),
                        "template": shot.get("template"),
                        "kicker": normalise(m.group(1)),
                        "title": _title_text(m.group(3)),
                        "subline": None, "is_next": True}
            segs = [s.strip() for s in line.split(" / ")
                    if s.strip()]
            for j, seg in enumerate(segs):
                mk = _marker_form(seg)
                if mk and j + 1 < len(segs):
                    return {"shot_id": shot.get("shot_id"),
                            "template": shot.get("template"),
                            "kicker": mk,
                            "title": _title_text(segs[j + 1]),
                            "subline": " / ".join(segs[j + 2:])
                            or None,
                            "is_next": True}
            mk = _marker_form(line)
            if mk and i + 1 < len(lines) \
                    and lines[i + 1].strip():
                rest = [ln.strip() for ln in lines[i + 1:]
                        if ln.strip()]
                return {"shot_id": shot.get("shot_id"),
                        "template": shot.get("template"),
                        "kicker": mk,
                        "title": _title_text(rest[0]),
                        "subline": " / ".join(rest[1:])
                        or None,
                        "is_next": True}
    return None


def loose_card_shot_ids(shotlist):
    """The shot ids the strong loose scan produces a
    card for (round 6: the adapter's weak-card merge
    skips these — one loose card per shot, as the
    strong scan itself guarantees)."""
    return {shot.get("shot_id")
            for shot in shotlist.get("shots", [])
            if _loose_next_card(shot) is not None}


def find_weak_next_cards(shotlist, catalogue):
    """Round 6 (re-attack A): the COMMA-joined tease on a
    loose surface — 'Next time, the Panic of 1907.' The
    strong scans require a separator CHARACTER or
    display-case kinetic text, so a comma-joined marker
    in ordinary sentence case extracted nothing and the
    promise passed unjudged. A comma is a WEAK
    separator: it extracts a card ONLY when the
    remainder mentions a name the catalogue knows
    (published, queued or in production, under every
    derived form) — then the ordinary prongs judge it.
    Prose after the same marker ('Next time, the
    auditors arrived.') names nothing and extracts
    nothing, so narration keeps its verdicts. One card
    per shot; the caller merges these only for shots
    the strong scans produced no loose card for."""
    forms = []
    entries = (list(catalogue.get("published", []))
               + list(catalogue.get("queue", [])))
    if catalogue.get("in_production"):
        entries.append(catalogue["in_production"])
    for entry in entries:
        names = [entry.get("topic"),
                 entry.get("card_title")] + list(
                     entry.get("aliases") or [])
        for n in names:
            if n:
                forms.extend(_name_forms(n))
    cards = []
    markers = sorted(PROMISE_MARKERS, key=len,
                     reverse=True)
    for shot in shotlist.get("shots", []):
        props = shot.get("props") or {}
        strings = []
        for key, val in props.items():
            if key == "card" or key in _NON_RENDERED_KEYS:
                continue
            _prop_strings(val, strings, _NON_RENDERED_KEYS)
        hit = None
        for text in strings:
            folded = _fold(str(text))
            upper = folded.upper()
            for marker in markers:
                start = 0
                while hit is None:
                    idx = upper.find(marker + ",", start)
                    if idx < 0:
                        break
                    if idx > 0 and upper[idx - 1].isalpha():
                        start = idx + 1
                        continue
                    remainder = folded[
                        idx + len(marker) + 1:].strip()
                    rn = normalise(remainder)
                    if rn and any(_mentions(rn, form)
                                  for form in forms):
                        hit = {
                            "shot_id": shot.get("shot_id"),
                            "template": shot.get("template"),
                            "kicker": marker,
                            "title": _title_text(remainder),
                            "subline": None, "is_next": True}
                    start = idx + 1
                if hit:
                    break
            if hit:
                break
        if hit:
            cards.append(hit)
    return cards


def find_dead_field_promises(shotlist):
    """Round 8 (re-attack 3, N-c): a promise planted in
    a field that never renders. 'band_none' is a
    DECLARATION, not a visual prop (src/contracts.json:
    'the layout ignores it') — its legitimate value is a
    prose reason ('the page is a table; no passage is
    read'). A promise marker standing in it is refused
    in its own right (the adapter records
    DEAD_FIELD_PROMISE): the field cannot carry the
    promise to any viewer, and its presence is exactly
    the decoy shape — before this round the loose scan
    judged the decoy and never reached the rendered
    caption behind it. Returns one card per offending
    shot, marked dead_field='band_none'."""
    out = []
    for shot in shotlist.get("shots", []):
        texts = []

        def walk(node):
            if isinstance(node, dict):
                for key, val in node.items():
                    if key == "band_none":
                        _prop_strings(val, texts)
                    else:
                        walk(val)
            elif isinstance(node, list):
                for val in node:
                    walk(val)

        walk(shot.get("props") or {})
        for text in texts:
            promised = _promised_titles(text)
            mk = _marker_in_field(text)
            if not promised and not mk \
                    and not _marker_form(text):
                continue
            out.append({
                "shot_id": shot.get("shot_id"),
                "template": shot.get("template"),
                "kicker": mk[0] if mk else None,
                "title": promised[0] if promised
                else str(text).strip(),
                "subline": None, "is_next": True,
                "dead_field": "band_none"})
            break
    return out


def find_cards(shotlist):
    """Every card in the shotlist, on ANY template (gate
    repair E2): [{shot_id, template, kicker, title,
    subline, is_next}] for shots whose props carry a card
    with any readable text, PLUS every marker-carried
    promise found on the shot's other rendered text
    surfaces (round 4, E-B — the surfaces are scanned
    whether or not a card exists), plus the count of
    EndCard shots carrying no judged text at all. A card
    is a NEXT card iff its template is "EndCard" or it
    carries a promise marker (PROMISE_MARKERS) in any
    field: as the whole kicker, opening the kicker, or
    opening the title — in which case the promise is
    the remainder after the marker (fifth re-attack,
    W2: 'COMING NEXT' as a kicker marks the card as a
    next-card regardless of template).

    Round 7: every card also carries `is_closing` —
    True for the cards of the LAST card-bearing shot
    in the shotlist. The closing position is a promise
    surface whatever template stands there (assess
    prong (b4)); position is judged on the strong
    scans' cards in shot order, the same order the
    viewer meets them."""
    cards, untitled = [], 0
    card_shots = []
    for shot_idx, shot in enumerate(
            shotlist.get("shots", [])):
        props = shot.get("props") or {}
        card = props.get("card")
        found = False
        if isinstance(card, dict):
            texts = {}
            for name in ("kicker", "title", "subline"):
                value = card.get(name)
                if value and str(value).strip():
                    texts[name] = str(value)
            if texts:
                found = True
                is_next = shot.get("template") == "EndCard"
                kicker = texts.get("kicker")
                title = texts.get("title")
                if kicker:
                    mk = _marker_in_field(kicker)
                    if mk:
                        is_next = True
                if title:
                    mk = _marker_in_field(title)
                    if mk:
                        is_next = True
                        if not kicker:
                            kicker = mk[0]
                        if mk[1]:
                            title = mk[1]
                cards.append({
                    "shot_id": shot.get("shot_id"),
                    "template": shot.get("template"),
                    "kicker": kicker,
                    "title": title,
                    "subline": texts.get("subline"),
                    "is_next": is_next})
                card_shots.append(shot_idx)
        loose = _loose_next_card(shot)
        if loose is not None:
            found = True
            cards.append(loose)
            card_shots.append(shot_idx)
        if not found and shot.get("template") == "EndCard":
            untitled += 1
    if card_shots:
        last = card_shots[-1]
        for card, idx in zip(cards, card_shots):
            card["is_closing"] = idx == last
    return cards, untitled


def find_endcards(shotlist):
    """Back-compat view of find_cards: the titled NEXT
    cards ([{shot_id, title}]) plus the untitled count."""
    cards, untitled = find_cards(shotlist)
    titled = [{"shot_id": c["shot_id"], "title": c["title"]}
              for c in cards
              if c["is_next"] and c["title"]]
    return titled, untitled
