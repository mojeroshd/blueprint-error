#!/usr/bin/env python3
"""v2.11 Batch 5 (Class M3, item c) — the sealed narration
alignment artifact: producer + verifier.

WHY THIS EXISTS. word_sync_audit pairs a shotlist's
statement words against the ASR atom file it is handed —
the same atoms the cue builders consumed. A stale cue whose
atoms were corrupted together with it still agrees with
itself perfectly (items 25/37's common mode): the audit's
only reference was the thing under audit. This artifact is
the independent reference: the episode's alignment between
the LOCKED narration and the ASR stream, computed once at
the voice stage from the two seal-bound inputs and
hash-chained to both, so a later audit can cross-validate
against something the cue builder cannot rewrite.

THE ARTIFACT (schema narration-alignment/1):
  narration_sha256 — sha256 of the locked narration file's
    BYTES. This is the same value the episode seal binds:
    Batch 2's seal recomputes the text_lock stage's
    narration binding from the artifact file, so the
    alignment's narration hash must equal the sealed
    record's text_lock sha256 (verify --episode-state
    checks exactly that).
  asr_sha256 — sha256 of the ASR atom file's bytes.
  tokens — the narration's canonical token stream (Batch
    3's ONE normalizer is the only grammar), each token
    carrying: the narration words it consumed (`words`),
    the ASR atom span it aligned to (atom_first/atom_last,
    onset/end), or nulls when the token has no counterpart
    in the stream (an ASR mishear, a narration edit) —
    unmatched tokens are RECORDED, never silently dropped.
  atoms — the sealed stream's atom table (start/end per
    atom), so consumers can resolve spans without
    re-reading the stream the artifact is checked against.
  alignment_sha256 — sha256 of the artifact's own
    canonical bytes (the record minus this field).

"Sealed" means exactly this hash chain: artifact → both
input files → (via narration_sha256) the episode seal.
Binding the artifact's OWN hash into episode_state is the
Batch 8-F integration point (episode_state's check set is
Batch 2's surface and is not edited here); F cannot be
accepted until this deliverable's gate passes (the brief's
gate split — see the batch-05 ledger).

GRAMMAR DISCIPLINE. Tokenization and canonicalization are
the shared normalizer's, called — never copied. Spans are
recovered by REPLAY: canonical_tokens over growing word
prefixes; a canonical token's span is the word range over
which it completes (a money unit that leaves the stream
unchanged extends the previous token's span — the absorb
rule). The replay's output stream is asserted equal to
canonical_tokens(full text) on every build; a divergence
refuses the build rather than sealing a wrong artifact.

CLI (check_runner status vocabulary, exit 0/1/3):
  build  --narration F --asr F --out F
  verify --narration F --asr F --alignment F
         [--episode-state F]
"""
import argparse
import difflib
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCHEMA = "narration-alignment/1"


def _normalizer():
    sibling = HERE / "number_normalizer.py"
    if sibling.is_file():
        spec = importlib.util.spec_from_file_location(
            "number_normalizer", sibling)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    import number_normalizer
    return number_normalizer


nn = _normalizer()


def _acoustic():
    sibling = HERE / "acoustic_onsets.py"
    if sibling.is_file():
        spec = importlib.util.spec_from_file_location(
            "acoustic_onsets", sibling)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    import acoustic_onsets
    return acoustic_onsets


_ACOUSTIC = None


def _refine(onset_abs, end_abs, silences):
    global _ACOUSTIC
    if _ACOUSTIC is None:
        _ACOUSTIC = _acoustic()
    return _ACOUSTIC.refine_onset(
        onset_abs, end_abs, silences)


def canonical_spans(words):
    """[(canonical_token, first_word_idx, last_word_idx)]
    for a word list, by prefix replay over the ONE
    normalizer (see the module docstring). Also consumed by
    word_sync_audit's alignment cross-validation to group
    paired display tokens into canonical tokens."""
    spans = []
    prev = []
    for k in range(1, len(words) + 1):
        cur = list(nn.canonical_tokens(
            " ".join(words[:k])).tokens)
        if cur == prev:
            # The new word was absorbed into the last token
            # (a money unit completing a combine).
            if spans:
                spans[-1][2] = k - 1
            continue
        c = 0
        while c < min(len(prev), len(cur)) and prev[c] == cur[c]:
            c += 1
        boundary = spans[c - 1][2] + 1 if c > 0 else 0
        spans = spans[:c] + [[tok, boundary, k - 1]
                             for tok in cur[c:]]
        prev = cur
    return [(tok, a, b) for tok, a, b in spans]


def _canonical_bytes(obj):
    return json.dumps(obj, sort_keys=True,
                      separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def build_alignment(narration_bytes, asr_bytes):
    """The artifact dict (without alignment_sha256) from
    the two input files' bytes."""
    narration_text = narration_bytes.decode("utf-8")
    asr_doc = json.loads(asr_bytes.decode("utf-8"))
    atoms = asr_doc["words"] if isinstance(asr_doc, dict) \
        else asr_doc
    narration_words = narration_text.split()
    asr_words = [str(a["word"]) for a in atoms]
    n_spans = canonical_spans(narration_words)
    a_spans = canonical_spans(asr_words)
    # The replay must reproduce the canonical streams
    # exactly — a divergence means the span recovery (not
    # the grammar) is wrong; refuse rather than seal it.
    if [t for t, _, _ in n_spans] != list(
            nn.canonical_tokens(narration_text).tokens):
        raise ValueError("narration span replay diverges "
                         "from canonical_tokens")
    if [t for t, _, _ in a_spans] != list(
            nn.canonical_tokens(" ".join(asr_words)).tokens):
        raise ValueError("ASR span replay diverges from "
                         "canonical_tokens")
    matched = {}
    sm = difflib.SequenceMatcher(
        a=[t for t, _, _ in n_spans],
        b=[t for t, _, _ in a_spans], autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                matched[i1 + k] = j1 + k
    tokens = []
    for i, (tok, w0, w1) in enumerate(n_spans):
        rec = {"token": tok,
               "words": narration_words[w0:w1 + 1],
               "atom_first": None, "atom_last": None,
               "onset": None, "end": None}
        j = matched.get(i)
        if j is not None:
            _, a0, a1 = a_spans[j]
            rec["atom_first"] = a0
            rec["atom_last"] = a1
            rec["onset"] = float(atoms[a0]["start"])
            rec["end"] = float(atoms[a1]["end"])
        tokens.append(rec)
    return {
        "schema": SCHEMA,
        "narration_sha256": hashlib.sha256(
            narration_bytes).hexdigest(),
        "asr_sha256": hashlib.sha256(asr_bytes).hexdigest(),
        "token_count": len(tokens),
        "atom_count": len(atoms),
        "atoms": [{"start": float(a["start"]),
                   "end": float(a["end"])} for a in atoms],
        "tokens": tokens,
    }


def seal(artifact):
    """The artifact with its self-hash field added."""
    out = dict(artifact)
    out["alignment_sha256"] = hashlib.sha256(
        _canonical_bytes(artifact)).hexdigest()
    return out


def artifact_problems(art):
    """Internal-consistency problems of an artifact dict
    (self-hash, counts) — the checks a consumer can run
    without the input files."""
    problems = []
    if not isinstance(art, dict) or art.get("schema") != SCHEMA:
        return [f"not a {SCHEMA} record"]
    body = {k: v for k, v in art.items()
            if k != "alignment_sha256"}
    want = hashlib.sha256(_canonical_bytes(body)).hexdigest()
    if art.get("alignment_sha256") != want:
        problems.append(
            "alignment_sha256 does not match the record's "
            "own contents (the record was edited after "
            "sealing)")
    if art.get("token_count") != len(art.get("tokens") or []):
        problems.append("token_count disagrees with tokens")
    if art.get("atom_count") != len(art.get("atoms") or []):
        problems.append("atom_count disagrees with atoms")
    return problems


def verify_alignment(narration_bytes, asr_bytes, art,
                     episode_state=None):
    """Full verification: internal consistency + both input
    hashes + complete re-derivation from the inputs + the
    optional seal binding. Returns a problem list (empty =
    verified)."""
    problems = artifact_problems(art)
    if problems:
        return problems
    if art["narration_sha256"] != hashlib.sha256(
            narration_bytes).hexdigest():
        problems.append(
            "narration_sha256 does not match the narration "
            "file (the narration was edited after sealing, "
            "or this alignment belongs to another cut)")
    if art["asr_sha256"] != hashlib.sha256(
            asr_bytes).hexdigest():
        problems.append(
            "asr_sha256 does not match the ASR file (the "
            "stream was replaced after sealing)")
    if problems:
        return problems
    try:
        rebuilt = build_alignment(narration_bytes, asr_bytes)
    except (ValueError, KeyError, TypeError) as e:
        return [f"re-derivation failed: {e}"]
    if rebuilt != {k: v for k, v in art.items()
                   if k != "alignment_sha256"}:
        problems.append(
            "the record's tokens do not re-derive from its "
            "sealed inputs (a token, span or onset was "
            "edited after sealing)")
    if episode_state is not None:
        sealed = ((episode_state.get("stages") or {})
                  .get("text_lock") or {}).get("sha256")
        if sealed != art["narration_sha256"]:
            problems.append(
                "the episode seal's text_lock binding "
                f"({sealed}) does not equal the alignment's "
                f"narration_sha256 ({art['narration_sha256']})")
    return problems


# --- element bindings (correction round 2, slice A) -----
# Cherry-picked from the first forwarded coding answer
# (executed 25/25 patched vs 9/25 pristine) after
# reproducing the hole here: word_sync_audit judged only
# statement words, so a diagram node with step_anchor None,
# an unbound TimelineChart2 element and a number revealing
# off its spoken onset all passed that layer with zero
# violations, with or without a cue sheet. The validator
# catches these, but word-sync is a named blocking layer in
# still_preflight — a layer that cannot see the defect must
# not report PASS over it. This function is the alignment
# side of the binding (token resolution lives with the
# alignment artifact); word_sync_audit.audit wires it in.
# Fail-closed: bindable elements (from E21) with no cue
# sheet or no alignment are a problem, never a skip.
# Reveal/step times are SHOT-RELATIVE only — an
# absolute-frame reveal that would be "correct" in the
# other frame blocks here and in the validator (no _off
# dual-frame resolution anywhere).
ELEMENT_BINDING_FROM_EPISODE = 21
ELEMENT_SYNC_TOL_S = 0.25
_BIND_STOPWORDS = frozenset({
    "the", "a", "an", "and", "or", "of", "to", "in", "on",
    "at", "by", "for", "with", "from", "that", "this",
    "it", "its", "was", "were", "are", "is", "be", "been",
    "as", "into", "over", "under", "after", "before",
    "about", "than", "then", "them", "they", "their",
    "there", "when", "what", "where", "who", "how", "why",
    "did", "not", "no"})


def _bind_norm(word):
    import re as _re
    return _re.sub(r"[^a-z0-9%$.'-]", "",
                   str(word or "").lower()).strip(".'-")


def _content_stem(word):
    # Same stem rule as validate_shotlist._content_stem
    # (own-word binding, tenth audit).
    w = _bind_norm(word)
    if len(w) > 4 and w.endswith("ies"):
        w = w[:-3] + "y"
    for suf in ("ing", "ed", "es"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            w = w[:-len(suf)]
            break
    else:
        if len(w) > 4 and w.endswith("s"):
            w = w[:-1]
    if len(w) > 6 and w.endswith("er"):
        w = w[:-2]
    return w


def _own_word_onsets(shot, tokens, text, silences=None):
    import re as _re
    want = {_content_stem(w) for w in _re.findall(
        r"[a-z]{3,}", str(text or "").lower())
        if w not in _BIND_STOPWORDS}
    if not want:
        return []
    lo = shot.get("start") or 0.0
    hi = shot.get("end") or 0.0
    out = []
    for t in tokens:
        onset = t.get("onset")
        if not isinstance(onset, (int, float)) \
                or not (lo - 0.05 <= onset < hi + 0.05):
            continue
        forms = [t.get("token")] + list(t.get("words") or [])
        spoken = {_content_stem(tok) for f in forms
                  for tok in _re.findall(
                      r"[a-z]+", str(f or "").lower())}
        if spoken & want:
            # Judged onset is the ACOUSTIC onset when the
            # master's silences are supplied: a stamp in
            # the pause before the word is not its onset.
            if silences:
                onset = _refine(float(onset),
                                t.get("end"), silences)
            out.append(float(onset) - lo)
    return sorted(set(out))


def _ep_num(shot_id):
    import re as _re
    m = _re.match(r"E(\d+)_", str(shot_id or ""))
    return int(m.group(1)) if m else None


def _bindable(shot):
    props = shot.get("props") or {}
    if props.get("diagram"):
        return True
    if shot.get("template") in ("TimelineChart2",
                                "UnitGrid2"):
        return True
    val = props.get("value") or {}
    if val.get("sync") or val.get("anchors"):
        return True
    compare = props.get("compare") or {}
    if compare.get("items") or compare.get("delta"):
        return True
    return False


def _word_onset_rel(shot, tokens, word):
    """Shot-relative alignment onset of `word`, or
    (None, hole_window) for an untimed token bounded by
    timed neighbours, or (None, None) when not spoken in
    the shot. Absolute onsets are converted exactly once,
    here; reveal times are never tried in both frames."""
    want = _bind_norm(word)
    if not want:
        return None, None
    lo = shot.get("start") or 0.0
    hi = shot.get("end") or 0.0
    hole = None
    for i, t in enumerate(tokens):
        forms = {_bind_norm(t.get("token"))}
        for w in t.get("words") or []:
            # Whole-word forms only: a hyphen part is not
            # the word ('eight' must not match the
            # 'seventy-eight' token — E21_21 false onset).
            forms.add(_bind_norm(w))
        if want not in forms:
            continue
        onset = t.get("onset")
        if isinstance(onset, (int, float)):
            if lo - 0.05 <= onset < hi + 0.05:
                # Shared-atom token: onset is the atom
                # start; the word is bounded by the atom
                # span (window), not timed at its start.
                if i > 0 and t.get("atom_first") is not None \
                        and tokens[i - 1].get("atom_first") \
                        == t.get("atom_first") \
                        and isinstance(t.get("end"),
                                       (int, float)):
                    return None, (float(onset) - lo,
                                  float(t["end"]) - lo)
                return float(onset) - lo, None
            continue
        prev_on = next_on = None
        for u in reversed(tokens[:i]):
            if isinstance(u.get("onset"), (int, float)):
                prev_on = float(u["onset"])
                break
        for u in tokens[i + 1:]:
            if isinstance(u.get("onset"), (int, float)):
                next_on = float(u["onset"])
                break
        if prev_on is not None and next_on is not None \
                and lo - 0.05 <= prev_on \
                and next_on < hi + 0.5:
            hole = (prev_on - lo, next_on - lo)
    return None, hole


_FIGURE_SCALES = {"": 1.0, "%": 1.0, "X": 1.0, "K": 1e3,
                  "M": 1e6, "B": 1e9, "THOUSAND": 1e3,
                  "MILLION": 1e6, "BILLION": 1e9}


def _display_figure(value, text):
    """(base_value, tolerance) of a displayed figure at the
    scale its text declares ('6M' -> 6e6, '$2-3B' -> its
    upper bound), mirroring validate_shotlist.
    _display_base_value. (None, None) when unreadable."""
    import re as _re
    if isinstance(text, str) and text.strip():
        rng = _re.match(
            r"^\$?\s*([\d,]+(?:\.\d+)?)\s*[-\u2013]\s*"
            r"\$?\s*([\d,]+(?:\.\d+)?)\s*([%MkKBxX]?)$",
            text.strip())
        if rng:
            scale = _FIGURE_SCALES.get(rng.group(3).upper())
            if scale is None:
                return None, None
            dec = len(rng.group(2).split(".")[1]) \
                if "." in rng.group(2) else 0
            return (float(rng.group(2).replace(",", ""))
                    * scale,
                    0.51 * (10 ** (-dec)) * scale + 1e-9)
        m = _re.match(
            r"^-?\$?\s*([\d,]+(?:\.\d+)?)\s*"
            r"(%|M|B|K|X|MILLION|BILLION|THOUSAND)?$",
            text.strip(), _re.IGNORECASE)
        if m:
            scale = _FIGURE_SCALES.get(
                (m.group(2) or "").upper())
            if scale is None:
                return None, None
            dec = len(m.group(1).split(".")[1]) \
                if "." in m.group(1) else 0
            sign = -1.0 if text.strip().startswith("-") \
                else 1.0  # CR08: validator parity
            return (sign * float(m.group(1).replace(",", ""))
                    * scale,
                    0.51 * (10 ** (-dec)) * scale + 1e-9)
    if isinstance(value, (int, float)) \
            and not isinstance(value, bool):
        return float(value), 0.51 + 1e-9
    return None, None


def _range_lower_figure(text):
    """(core, scaled) lower bound of a range text, or None;
    mirrors validate_shotlist._range_lower_value."""
    import re as _re
    if not isinstance(text, str):
        return None
    rng = _re.match(
        r"^\$?\s*([\d,]+(?:\.\d+)?)\s*[-–]\s*"
        r"\$?\s*([\d,]+(?:\.\d+)?)\s*([%MkKBxX]?)$",
        text.strip())
    if not rng:
        return None
    scale = _FIGURE_SCALES.get(rng.group(3).upper())
    if scale is None:
        return None
    core = float(rng.group(1).replace(",", ""))
    return core, core * scale


def _figure_spoken(shot, tokens, base, tol):
    """True when a num<> alignment token in the shot speaks
    base±tol. The E21 hook compare ($2.90/$11.65 on
    'suddenly', neither spoken in the shot) is the defect:
    claim designation never substitutes for the viewer
    having heard the number."""
    if base is None:
        return False
    lo = shot.get("start") or 0.0
    hi = shot.get("end") or 0.0
    for t in tokens:
        onset = t.get("onset")
        tok = str(t.get("token") or "")
        if not isinstance(onset, (int, float)) \
                or not (lo - 0.05 <= onset < hi + 0.05) \
                or not (tok.startswith("num<")
                        and tok.endswith(">")):
            continue
        try:
            if abs(float(tok[4:-1]) - base) <= tol:
                return True
        except ValueError:
            continue
    return False


_MONTH_NAMES = {
    "january": 1, "jan": 1, "february": 2, "feb": 2,
    "march": 3, "mar": 3, "april": 4, "apr": 4, "may": 5,
    "june": 6, "jun": 6, "july": 7, "jul": 7,
    "august": 8, "aug": 8, "september": 9, "sept": 9,
    "sep": 9, "october": 10, "oct": 10, "november": 11,
    "nov": 11, "december": 12, "dec": 12}
_YEAR_ONES = {"zero": 0, "oh": 0, "one": 1, "two": 2,
              "three": 3, "four": 4, "five": 5, "six": 6,
              "seven": 7, "eight": 8, "nine": 9, "ten": 10,
              "eleven": 11, "twelve": 12, "thirteen": 13,
              "fourteen": 14, "fifteen": 15, "sixteen": 16,
              "seventeen": 17, "eighteen": 18, "nineteen": 19}
_YEAR_TENS = {"twenty": 20, "thirty": 30, "forty": 40,
              "fifty": 50, "sixty": 60, "seventy": 70,
              "eighty": 80, "ninety": 90}


def _spoken_year(words, i):
    """(year, words_consumed) spoken at words[i:]
    ('nineteen seventy-four', 'two thousand twenty-four',
    'twenty twenty-four'), or None. A bare tens-ones pair
    ('twenty-four') is a day, never a year; the consumed
    span stops 'two thousand twenty-four' re-parsing its
    tail as the year 2004."""
    def tail(j, bare_ones=True):
        # (0-99 value, words consumed): tens[-ones] | ones
        # | oh-ones.
        if j >= len(words):
            return None
        w = words[j]
        if w in _YEAR_TENS:
            v = _YEAR_TENS[w]
            if j + 1 < len(words) and words[j + 1] in \
                    _YEAR_ONES and _YEAR_ONES[words[j + 1]] < 10:
                return v + _YEAR_ONES[words[j + 1]], 2
            return v, 1
        if w in ("oh", "zero") and j + 1 < len(words) \
                and words[j + 1] in _YEAR_ONES:
            return _YEAR_ONES[words[j + 1]], 2
        if bare_ones and w in _YEAR_ONES:
            return _YEAR_ONES[w], 1
        return None
    if i >= len(words):
        return None
    if words[i] == "two" and i + 1 < len(words) \
            and words[i + 1] == "thousand":
        j = i + 2
        if j < len(words) and words[j] == "and":
            j += 1
        t = tail(j)
        if t is not None:
            return 2000 + t[0], (j - i) + t[1]
        return 2000, 2
    if words[i] in ("nineteen", "twenty"):
        t = tail(i + 1, bare_ones=False)
        if t is not None:
            return ((1900 if words[i] == "nineteen"
                     else 2000) + t[0], 1 + t[1])
    return None


def _timeline_encoded_date(label, anchor):
    """(YYYY-MM, problem) encoded by a timeline element's
    label+anchor, or (None, None) when they do not jointly
    encode a month AND a year. E21_40: milestone at
    1974-06 labelled 'JUNE TWENTY-FOUR' anchored 'June two
    thousand twenty-four' painted a 2024 date at the 1974
    position — reveal timing was judged, date geometry
    never was."""
    import re as _re2
    months, years = set(), set()
    for text in (label, anchor):
        words = _re2.findall(r"[a-z]+", str(text or "").lower())
        for w in words:
            if w in _MONTH_NAMES:
                months.add(_MONTH_NAMES[w])
        for m in _re2.finditer(r"\b(1[5-9]\d\d|20\d\d)\b",
                               str(text or "")):
            years.add(int(m.group(1)))
        # CR18: a numeric YYYY-MM label names its month too.
        for m in _re2.finditer(
                r"\b(?:1[5-9]\d\d|20\d\d)-(0[1-9]|1[0-2])\b",
                str(text or "")):
            months.add(int(m.group(1)))
        i = 0
        while i < len(words):
            y = _spoken_year(words, i)
            if y is not None:
                years.add(y[0])
                i += y[1]
            else:
                i += 1
    if len(months) > 1 or len(years) > 1:
        return None, (f"label/anchor encode conflicting "
                      f"months {sorted(months)} / years "
                      f"{sorted(years)}")
    if months and years:
        return (f"{next(iter(years)):04d}-"
                f"{next(iter(months)):02d}"), None
    return None, None



def _spoken_number_windows(shot, tokens, base, tol,
                           silences=None):
    """[(onset_rel, window_or_None)] for spoken num tokens
    matching base±tol; shared-atom tokens carry their atom
    span as a window (validate_shotlist mirror)."""
    lo = shot.get("start") or 0.0
    hi = shot.get("end") or 0.0
    out = []
    for i, t in enumerate(tokens):
        onset = t.get("onset")
        tok = str(t.get("token") or "")
        if not isinstance(onset, (int, float)) \
                or not (lo - 0.05 <= onset < hi + 0.05) \
                or not (tok.startswith("num<")
                        and tok.endswith(">")):
            continue
        try:
            if abs(float(tok[4:-1]) - base) > tol:
                continue
        except ValueError:
            continue
        if silences is not None:  # CR09: acoustic onset
            onset = _refine(float(onset), t.get("end"),
                            silences)
        rel = float(onset) - lo
        window = None
        if i > 0 and t.get("atom_first") is not None \
                and tokens[i - 1].get("atom_first") \
                == t.get("atom_first") \
                and isinstance(t.get("end"), (int, float)):
            window = (rel, float(t["end"]) - lo)
        out.append((rel, window))
    return out


def _diagram_sub_problems(sid, i, node, step, shot, tokens,
                          cue_ends, tol, silences=None,
                          stats=None):
    """Diagram node sub judged on its own window
    (validate_shotlist._judge_diagram_sub mirror): sub_at
    + sub_sync {cue, word, onset_s} when present, else at
    the step. Numeric sub vs spoken number onset/window
    midpoint; qualitative sub vs its own spoken word; a
    sub never spoken in the shot blocks."""
    import re as _re
    problems = []
    sub = node.get("sub")
    sub_at = node.get("sub_at")
    sub_sync = node.get("sub_sync")
    if not sub:
        if sub_at is not None or sub_sync is not None:
            problems.append(
                f"{sid}: diagram node {i} carries "
                f"sub_at/sub_sync but no sub")
        return problems
    if sub_sync is not None and sub_at is None:
        problems.append(
            f"{sid}: diagram node {i} sub {sub!r} carries "
            f"sub_sync but no sub_at — emit both")
        return problems
    if stats is not None and sub_at is not None:
        stats["element_reveals"] = \
            stats.get("element_reveals", 0) + 1

    def _counted():  # CR09/CR11: after the measured check
        if stats is not None and sub_at is not None \
                and silences is not None:
            stats["acoustic_checked"] = \
                stats.get("acoustic_checked", 0) + 1
    figure_only = bool(_re.match(
        r"^\$?\s*[\d,]+(?:\.\d+)?\s*(?:[-\u2013]\s*"
        r"\$?\s*[\d,]+(?:\.\d+)?\s*)?[%MkKBxX]?$",
        str(sub).strip()))
    if sub_at is not None:
        if not isinstance(sub_at, (int, float)) or \
                isinstance(sub_at, bool):
            return [f"{sid}: diagram node {i} sub_at "
                    f"{sub_at!r} is not a shot-relative "
                    f"time"]
        at = float(sub_at)
        if at < float(step) - 1e-6:  # order, not sync (CR05)
            problems.append(
                f"{sid}: diagram node {i} sub {sub!r} "
                f"paints at {at:.2f}s, before its node "
                f"at {float(step):.2f}s")
        if not isinstance(sub_sync, dict) or \
                not sub_sync.get("word"):
            problems.append(
                f"{sid}: diagram node {i} sub {sub!r} "
                f"has sub_at {at:.2f}s but no sub_sync "
                f"{{cue, word, onset_s}} binding — every "
                f"sub reveals on its own spoken word, "
                f"never unbound")
        else:
            word = sub_sync["word"]
            cue = sub_sync.get("cue")
            narr = shot.get("narration") or {}
            shot_cues = list(narr.get("cue_ids") or [])
            if narr.get("cue_id") is not None:
                shot_cues.append(narr["cue_id"])
            if cue is not None and shot_cues and \
                    cue not in shot_cues:
                problems.append(
                    f"{sid}: diagram node {i} sub_sync "
                    f"cue {cue!r} is not one of this "
                    f"shot's cues {shot_cues} — borrowed "
                    f"anchor")
            if cue is not None and cue_ends is not None \
                    and cue not in cue_ends:
                problems.append(
                    f"{sid}: diagram node {i} sub_sync "
                    f"cue {cue!r} does not resolve "
                    f"against the cue sheet")
            onset, hole = _word_onset_rel(
                shot, tokens, str(word).split()[0])
            if onset is None and hole is None:
                problems.append(
                    f"{sid}: diagram node {i} sub_sync "
                    f"word {word!r} is not spoken in "
                    f"this shot (alignment) — borrowed "
                    f"anchor")
            elif onset is not None and abs(at - onset) \
                    > tol + 1e-6 and not figure_only:
                problems.append(
                    f"{sid}: diagram node {i} sub "
                    f"{sub!r} paints at {at:.2f}s, "
                    f"sub_sync word {word!r} spoken at "
                    f"{onset:.2f}s (alignment)")
            elif hole is not None and abs(
                    at - (hole[0] + hole[1]) / 2) \
                    > tol + 1e-6 and abs(at - hole[0]) \
                    > tol + 1e-6:
                problems.append(
                    f"{sid}: diagram node {i} sub "
                    f"{sub!r} paints at {at:.2f}s "
                    f"outside the alignment hole bound "
                    f"[{hole[0]:.2f}, {hole[1]:.2f}]s "
                    f"for sub_sync word {word!r}")
            declared = sub_sync.get("onset_s")
            if onset is not None and isinstance(
                    declared, (int, float)) and abs(
                    float(declared) - onset) > tol + 1e-6:
                problems.append(
                    f"{sid}: diagram node {i} sub_sync "
                    f"declared onset_s "
                    f"{float(declared):.2f}s disagrees "
                    f"with alignment onset {onset:.2f}s "
                    f"for {word!r}")
    else:
        at = float(step)
    if figure_only:
        base, ftol = _display_figure(None, str(sub))
        spoken = _spoken_number_windows(
            shot, tokens, base, ftol, silences=silences) \
            if base is not None else []
        if not spoken:
            problems.append(
                f"{sid}: diagram node {i} numeric sub "
                f"{sub!r} is not spoken in this shot "
                f"(alignment) — a number the viewer "
                f"reads before hearing it")
            return problems

        def _dist(entry):
            onset, window = entry
            cands = [onset]
            if window is not None:
                cands.append((window[0] + window[1]) / 2)
            return min(abs(at - c) for c in cands)
        best = min(spoken, key=_dist)
        _counted()
        if _dist(best) > tol + 1e-6:
            onset, window = best
            where = (f"spoken number window "
                     f"[{window[0]:.2f}, {window[1]:.2f}]s"
                     if window is not None else
                     f"spoken number onset {onset:.2f}s")
            problems.append(
                f"{sid}: diagram node {i} numeric sub "
                f"{sub!r} paints at {at:.2f}s, {where} "
                f"— the sub reveals when its number is "
                f"spoken (sub_at/sub_sync), not with "
                f"the node title")
        return problems
    own = _own_word_onsets(shot, tokens, sub,
                           silences=silences)
    if not own:
        problems.append(
            f"{sid}: diagram node {i} sub {sub!r} has no "
            f"content word spoken in this shot — its "
            f"reveal binds nothing the viewer hears; "
            f"reword the sub to spoken words or drop it")
    elif _counted() or min(abs(at - o) for o in own) \
            > tol + 1e-6:
        problems.append(
            f"{sid}: diagram node {i} sub {sub!r} paints "
            f"at {at:.2f}s, off its own spoken word "
            f"(onsets {[round(o, 2) for o in own]}s) — "
            f"the sub reveals on its own word "
            f"(sub_at/sub_sync), not with the node title")
    return problems


def _word_onset_rel_full(shot, tokens, word):
    """(onset_rel, hole, end_abs) — _word_onset_rel plus
    the matched token's absolute end, which acoustic
    refinement needs as the stamped span's end."""
    want = _bind_norm(word)
    if not want:
        return None, None, None
    lo = shot.get("start") or 0.0
    hi = shot.get("end") or 0.0
    for i, t in enumerate(tokens):
        forms = {_bind_norm(t.get("token"))}
        for w in t.get("words") or []:
            forms.add(_bind_norm(w))
        if want not in forms:
            continue
        onset = t.get("onset")
        if isinstance(onset, (int, float)) \
                and lo - 0.05 <= onset < hi + 0.05:
            if i > 0 and t.get("atom_first") is not None \
                    and tokens[i - 1].get("atom_first") \
                    == t.get("atom_first"):
                onset_rel, hole = _word_onset_rel(
                    shot, tokens, word)
                return onset_rel, hole, t.get("end")
            return float(onset) - lo, None, t.get("end")
    onset_rel, hole = _word_onset_rel(shot, tokens, word)
    return onset_rel, hole, None


def element_binding_problems(shotlist, alignment,
                             cue_ends=None,
                             tol=ELEMENT_SYNC_TOL_S,
                             silences=None, stats=None):
    """Element/narration binding problems for E21+ shots:
    diagram step_anchors (never None, distinct own
    non-stopword, step within tol of the alignment onset),
    TimelineChart2/UnitGrid2 elements and number/compare
    sync bindings (present, cue resolves against the cue
    sheet and the shot's own cues, word spoken in the
    shot, shot-relative reveal within tol). Displayed
    figures must also be spoken in the shot. When the
    master's measured silences are supplied, every judged
    onset is refined to its acoustic onset and counted in
    stats["acoustic_checked"] (one per element reveal);
    stats["element_reveals"] counts judged reveals either
    way, so a caller can fail closed when silences were
    measured but nothing was acoustically checked."""
    shots = (shotlist or {}).get("shots") or []
    judged = [s for s in shots
              if (_ep_num(s.get("shot_id")) or 0)
              >= ELEMENT_BINDING_FROM_EPISODE
              and _bindable(s)]
    if not judged:
        return []
    problems = []
    if cue_ends is None:
        problems.append(
            "element bindings present on "
            f"{len(judged)} shot(s) but no cue sheet "
            "supplied — sync cues cannot resolve; "
            "fail-closed, never skipped")
    tokens = []
    if isinstance(alignment, dict):
        tokens = [t for t in alignment.get("tokens") or []
                  if isinstance(t, dict)]
    if not tokens:
        problems.append(
            "element bindings present on "
            f"{len(judged)} shot(s) but no narration "
            "alignment supplied — onsets cannot be "
            "cross-checked; fail-closed, never skipped")
        return problems

    def judge(sid, what, at, sync, shot, declared=None):
        word = (sync or {}).get("word") if isinstance(
            sync, dict) else None
        cue = (sync or {}).get("cue") if isinstance(
            sync, dict) else None
        if not word:
            problems.append(
                f"{sid}: {what} carries no sync binding — "
                f"every element binds to its spoken word "
                f"(fail-closed from E21)")
            return
        narr = shot.get("narration") or {}
        shot_cues = list(narr.get("cue_ids") or [])
        if narr.get("cue_id") is not None:
            shot_cues.append(narr["cue_id"])
        if cue is not None and shot_cues \
                and cue not in shot_cues:
            problems.append(
                f"{sid}: {what} sync cue {cue!r} is not "
                f"one of this shot's cues {shot_cues} — "
                f"borrowed anchor")
        if cue is not None and cue_ends is not None \
                and cue not in cue_ends:
            problems.append(
                f"{sid}: {what} sync cue {cue!r} does not "
                f"resolve against the cue sheet")
        onset, hole, end_abs = _word_onset_rel_full(
            shot, tokens, str(word).split()[0])
        if onset is None and hole is None:
            problems.append(
                f"{sid}: {what} sync word {word!r} is not "
                f"spoken in this shot (alignment) — "
                f"borrowed anchor")
            return
        if not isinstance(at, (int, float)) \
                or isinstance(at, bool):
            problems.append(
                f"{sid}: {what} has no shot-relative "
                f"reveal/step time — sync unmeasurable")
            return
        if stats is not None:
            stats["element_reveals"] = \
                stats.get("element_reveals", 0) + 1
        stamped_onset = onset
        if onset is not None and silences is not None:
            # CR11: a measured master with no pauses ([])
            # is still a measurement; count the check.
            # Acoustic onset: the stamp may sit in the
            # measured pause before the word (lib-2.16);
            # the reveal is judged against when the word
            # is actually heard, and counted.
            lo = shot.get("start") or 0.0
            onset = _refine(onset + lo, end_abs,
                            silences) - lo
            if stats is not None:
                stats["acoustic_checked"] = \
                    stats.get("acoustic_checked", 0) + 1
        if onset is not None and abs(float(at) - onset) \
                > tol + 1e-6:
            _ac = (f" (acoustic onset; ASR stamp "
                   f"{stamped_onset:.2f}s sits in the "
                   f"measured pause before it)"
                   if silences and onset != stamped_onset
                   else "")
            problems.append(
                f"{sid}: {what} reveals at "
                f"{float(at):.2f}s (shot-relative), sync "
                f"word {word!r} spoken at {onset:.2f}s — "
                f"offset {float(at) - onset:+.2f}s "
                f"(tolerance {tol}s){_ac}")
        if hole is not None and not (
                abs(float(at) - (hole[0] + hole[1]) / 2)
                <= tol + 1e-6):
            problems.append(
                f"{sid}: {what} reveals at "
                f"{float(at):.2f}s outside the alignment "
                f"hole bound [{hole[0]:.2f}, "
                f"{hole[1]:.2f}]s for {word!r} — an unknown "
                f"onset inside a span is judged at the span "
                f"midpoint +/- {tol}s, never at the span end "
                f"+ tolerance (tenth audit: E21_51)")
        if onset is not None and isinstance(
                declared, (int, float)) and abs(
                float(declared) - onset) > tol + 1e-6 \
                and abs(float(declared)
                        - stamped_onset) > tol + 1e-6:
            problems.append(
                f"{sid}: {what} declared onset "
                f"{float(declared):.2f}s disagrees with "
                f"alignment onset {stamped_onset:.2f}s — "
                f"self-reported onsets are cross-checked")

    for shot in judged:
        sid = shot.get("shot_id")
        props = shot.get("props") or {}
        dg = props.get("diagram") or {}
        if dg:
            steps = dg.get("steps")
            anchors = dg.get("step_anchors")
            if not isinstance(steps, list) or not steps:
                problems.append(
                    f"{sid}: diagram carries no steps — "
                    f"element sync unmeasurable")
            elif not isinstance(anchors, list):
                problems.append(
                    f"{sid}: diagram step_anchors missing "
                    f"— every node binds to its spoken word")
            else:
                if len(anchors) != len(steps):
                    problems.append(
                        f"{sid}: diagram steps/"
                        f"step_anchors length mismatch "
                        f"({len(steps)}/{len(anchors)})")
                seen = {}
                for i, anch in enumerate(anchors):
                    if anch is None or not isinstance(
                            anch, dict):
                        problems.append(
                            f"{sid}: diagram node {i} "
                            f"step_anchor is None — every "
                            f"node reveals on its own "
                            f"spoken word, never unbound")
                        continue
                    word = anch.get("word")
                    if not word or _bind_norm(word) in \
                            _BIND_STOPWORDS or len(
                            _bind_norm(word)) < 3:
                        problems.append(
                            f"{sid}: diagram node {i} "
                            f"anchor word {word!r} is a "
                            f"stopword/short word")
                        continue
                    key = (anch.get("cue"),
                           _bind_norm(word))
                    if key in seen:
                        problems.append(
                            f"{sid}: diagram nodes "
                            f"{seen[key]} and {i} share "
                            f"anchor {word!r} — duplicate/"
                            f"borrowed anchor")
                    else:
                        seen[key] = i
                    if i < len(steps):
                        judge(sid, f"diagram node {i}",
                              steps[i], anch, shot,
                              declared=anch.get("onset_s"))
                        nodes = dg.get("nodes") or []
                        node = nodes[i] if i < len(nodes) \
                            else None
                        if isinstance(node, dict) and \
                                isinstance(steps[i],
                                           (int, float)):
                            # Text and sub judged
                            # separately (E21 visual
                            # round): the old combined
                            # min let E21_49's $11.65 sub
                            # paint on 'driver'.
                            node_text = " ".join(
                                str(node.get(k) or "")
                                for k in ("text", "label",
                                          "title"))
                            own = _own_word_onsets(
                                shot, tokens, node_text,
                                silences=silences)
                            if not own or min(
                                    abs(float(steps[i]) - o)
                                    for o in own) > tol + 1e-6:
                                problems.append(
                                    f"{sid}: diagram node "
                                    f"{i} {node_text.strip()!r} "
                                    f"reveals off its own "
                                    f"spoken word (onsets "
                                    f"{[round(o, 2) for o in own]}s)"
                                    f" — node text binds "
                                    f"to alignment, not the "
                                    f"chosen anchor or its "
                                    f"sub's word")
                            problems.extend(
                                _diagram_sub_problems(
                                    sid, i, node, steps[i],
                                    shot, tokens, cue_ends,
                                    tol, silences=silences,
                                    stats=stats))
        tpl = shot.get("template")
        if tpl in ("TimelineChart2", "UnitGrid2"):
            chart = props.get("chart") or {}
            if tpl == "TimelineChart2":
                elements = [("event", i, e) for i, e in
                            enumerate(chart.get("events")
                                      or [])] + \
                           [("milestone", i, e)
                            for i, e in enumerate(
                                chart.get("milestones")
                                or [])]
            else:
                elements = [("state", i, e) for i, e in
                            enumerate(chart.get("states")
                                      or [])]
                if not elements and chart.get(
                        "highlighted") is not None:
                    elements = [("state", 0, chart)]
            if not elements:
                problems.append(
                    f"{sid}: {tpl} carries no elements — "
                    f"element sync unmeasurable")
            for kind, i, el in elements:
                if not isinstance(el, dict):
                    continue
                sync = el.get("sync") if isinstance(
                    el.get("sync"), dict) else None
                if sync is None and el.get("anchor"):
                    sync = {"word": el["anchor"]}
                reveal = el.get("reveal") or []
                label = el.get("label") or el.get(
                    "countText") or ""
                if tpl == "TimelineChart2":
                    _enc, _dprob = _timeline_encoded_date(
                        label, el.get("anchor") or
                        (sync or {}).get("word"))
                    # CR19: layout places an event bar by `from`
                    # and a milestone by `at` (layout.mjs evT/miles).
                    _placed = el.get("from") if kind == "event" \
                        else el.get("at")
                    if _dprob:
                        problems.append(
                            f"{sid}: {tpl} {kind} {i} "
                            f"({label!r}) {_dprob} — the "
                            f"painted date must be one date")
                    elif _enc and _placed != _enc:
                        problems.append(
                            f"{sid}: {tpl} {kind} {i} "
                            f"({label!r}) is placed at "
                            f"{_placed!r} but its label/"
                            f"anchor encode {_enc} — "
                            f"timeline date geometry: a "
                            f"milestone paints at the date "
                            f"it names")
                judge(sid, f"{tpl} {kind} {i} ({label!r})",
                      reveal[0] if reveal else None,
                      sync, shot,
                      declared=(sync or {}).get(
                          "onset_s",
                          el.get("anchor_onset_s")))
        val = props.get("value") or {}

        def spoken_check(what, base, tol, sync=None,
                         range_lower=None):
            if base is None or tol is None:
                # Opus PR8: unreadable figure reports,
                # never crashes formatting {base:g}.
                problems.append(
                    f"{sid}: {what} carries no readable "
                    f"figure — an unbound number cannot "
                    f"reveal")
                return
            # CR16: a sync word that is a word of a spoken
            # number must belong to THIS figure's token (or
            # its range's lower bound), never another one.
            w = _bind_norm(str((sync or {}).get("word") or "")
                           .split()[0] if isinstance(sync, dict)
                           and sync.get("word") else "")
            lo, hi = shot.get("start") or 0.0, shot.get("end") or 0.0
            al = [t for t in tokens if isinstance(t.get("onset"),
                  (int, float)) and lo - 0.05 <= t["onset"] < hi + 0.05]

            def nv(t):
                k = str(t.get("token") or "")
                try:
                    return float(k[4:-1]) if k.startswith("num<") else None
                except ValueError:
                    return None
            own, anyn = set(), set()
            for k, t in enumerate(al):
                ws = {_bind_norm(x) for x in t.get("words") or []}
                if nv(t) is not None:
                    anyn |= ws
                if base is not None and nv(t) is not None \
                        and abs(nv(t) - base) <= tol:
                    own |= ws
                    for j in (k - 1, k - 2):  # range lower bound
                        # Opus PR8 mirror: preceding number
                        # only via to/through connector or as
                        # the displayed range's own lower
                        # bound; adjacency/"and" is another
                        # number.
                        pv = nv(al[j]) if j >= 0 else None
                        if pv is None or pv >= base:
                            continue
                        conn = j == k - 2 and al[k - 1].get(
                            "token") in ("to", "through")
                        own_b = range_lower is not None and any(
                            abs(pv - b) <= max(tol, 0.51)
                            for b in range_lower)
                        if conn or own_b:
                            own |= {_bind_norm(x) for x in
                                    al[j].get("words") or []}
            if w and w in anyn and w not in own:
                problems.append(
                    f"{sid}: {what} sync word {w!r} belongs to a "
                    f"different spoken number than {base:g}")
            if base is not None and not _figure_spoken(
                    shot, tokens, base, tol):
                problems.append(
                    f"{sid}: {what} value {base:g} is not "
                    f"spoken in this shot (alignment) — a "
                    f"displayed number reveals only in a "
                    f"shot that speaks it, never early on "
                    f"a sync/mention word (claim "
                    f"designation is not spoken evidence)")

        if val.get("anchors"):
            _card_base, _card_tol = _display_figure(
                val.get("value"),
                val.get("text") or val.get("valueText"))
            for i, anch in enumerate(val["anchors"]):
                if isinstance(anch, dict):
                    judge(sid, f"counter anchor {i}",
                          anch.get("at"), anch.get("sync"),
                          shot)
                    _a_base, _a_tol = _display_figure(
                        anch.get("value"),
                        val.get("text")
                        or val.get("valueText"))
                    if _a_base is not None and \
                            isinstance(anch.get("value"),
                                       (int, float)) and \
                            _card_base is not None:
                        # Anchor values are display-scale
                        # cores when the card text carries
                        # a unit (6M anchors would be 6).
                        import re as _re
                        _m = _re.search(
                            r"(%|M|B|K|X|MILLION|BILLION|"
                            r"THOUSAND)$",
                            str(val.get("text") or "")
                            .strip(), _re.IGNORECASE)
                        _scale = _FIGURE_SCALES.get(
                            (_m.group(1) if _m else "")
                            .upper(), 1.0)
                        _a_base = float(
                            anch["value"]) * _scale
                        _a_tol = _card_tol
                    spoken_check(
                        f"counter anchor {i}", _a_base,
                        _a_tol, anch.get("sync"),
                        range_lower=_range_lower_figure(
                            val.get("text")
                            or val.get("valueText")))
        elif val.get("sync"):
            reveal = val.get("reveal") or []
            judge(sid, "value reveal",
                  reveal[0] if reveal else None,
                  val.get("sync"), shot)
            _v_base, _v_tol = _display_figure(
                val.get("value"),
                val.get("text") or val.get("valueText"))
            spoken_check(
                "value reveal", _v_base, _v_tol,
                val.get("sync"),
                range_lower=_range_lower_figure(
                    val.get("text") or val.get("valueText")))
        compare = props.get("compare") or {}
        for i, item in enumerate(compare.get("items")
                                 or []):
            if isinstance(item, dict):
                judge(sid, f"compare item {i}",
                      item.get("at"), item.get("sync"),
                      shot)
                _c_base, _c_tol = _display_figure(
                    item.get("value"), item.get("text"))
                spoken_check(
                    f"compare item {i} "
                    f"({item.get('label')!r})",
                    _c_base, _c_tol, item.get("sync"),
                    range_lower=_range_lower_figure(
                        item.get("text")))
        label = props.get("label") or {}
        if label.get("text") and val:
            lab_reveal = label.get("reveal") or []
            own = _own_word_onsets(shot, tokens,
                                   label["text"],
                                   silences=silences)
            if not lab_reveal or not own or min(
                    abs(float(lab_reveal[0]) - o)
                    for o in own) > tol + 1e-6:
                problems.append(
                    f"{sid}: value label {label['text']!r} "
                    f"reveals off its own spoken word "
                    f"(onsets {[round(o, 2) for o in own]}s)"
                    f" — label reveal binds the label's "
                    f"spoken word")
        delta = compare.get("delta") or {}
        if delta.get("text"):
            judge(sid, "compare delta", delta.get("at"),
                  delta.get("sync"), shot)
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Sealed narration alignment (v2.11 M3).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("build")
    p.add_argument("--narration", required=True)
    p.add_argument("--asr", required=True)
    p.add_argument("--out", required=True)
    p = sub.add_parser("verify")
    p.add_argument("--narration", required=True)
    p.add_argument("--asr", required=True)
    p.add_argument("--alignment", required=True)
    p.add_argument("--episode-state", default=None)
    args = ap.parse_args(argv)
    try:
        narration_bytes = Path(args.narration).read_bytes()
        asr_bytes = Path(args.asr).read_bytes()
    except OSError as e:
        print(f"INCOMPLETE — input unreadable: {e}")
        return 3
    if args.cmd == "build":
        try:
            art = seal(build_alignment(narration_bytes,
                                       asr_bytes))
        except (ValueError, KeyError, TypeError) as e:
            print(f"INCOMPLETE — alignment cannot be "
                  f"derived: {e}")
            return 3
        Path(args.out).write_bytes(
            json.dumps(art, indent=1, sort_keys=True,
                       ensure_ascii=False).encode("utf-8")
            + b"\n")
        matched = sum(1 for t in art["tokens"]
                      if t["atom_first"] is not None)
        print(f"sealed alignment: {art['token_count']} "
              f"narration tokens ({matched} matched to the "
              f"ASR stream), narration sha256 "
              f"{art['narration_sha256'][:12]}…, asr sha256 "
              f"{art['asr_sha256'][:12]}… -> {args.out}")
        print("PASS")
        return 0
    try:
        art = json.loads(Path(args.alignment).read_bytes()
                         .decode("utf-8"))
    except (OSError, ValueError) as e:
        print(f"INCOMPLETE — alignment record unreadable: {e}")
        return 3
    episode_state = None
    if args.episode_state:
        try:
            episode_state = json.loads(
                Path(args.episode_state).read_bytes()
                .decode("utf-8"))
        except (OSError, ValueError) as e:
            print(f"INCOMPLETE — episode state unreadable: {e}")
            return 3
    problems = verify_alignment(narration_bytes, asr_bytes,
                                art, episode_state)
    if problems:
        print(f"FAIL — {len(problems)} problem(s):")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("PASS — the alignment re-derives from its sealed "
          "inputs and matches the record")
    return 0


if __name__ == "__main__":
    sys.exit(main())
