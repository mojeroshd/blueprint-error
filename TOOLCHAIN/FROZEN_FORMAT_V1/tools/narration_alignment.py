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
ELEMENT_BINDING_FROM_EPISODE = 2  # era skip removed 2026-12-25: binds from E2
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


def _own_word_onsets(shot, tokens, text):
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


def element_binding_problems(shotlist, alignment,
                             cue_ends=None,
                             tol=ELEMENT_SYNC_TOL_S):
    """Element/narration binding problems for E21+ shots:
    diagram step_anchors (never None, distinct own
    non-stopword, step within tol of the alignment onset),
    TimelineChart2/UnitGrid2 elements and number/compare
    sync bindings (present, cue resolves against the cue
    sheet and the shot's own cues, word spoken in the
    shot, shot-relative reveal within tol). Value sourcing
    (claim/spoken number) stays the validator's job."""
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
                f"(fail-closed from E2)")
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
        onset, hole = _word_onset_rel(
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
        if onset is not None and abs(float(at) - onset) \
                > tol + 1e-6:
            problems.append(
                f"{sid}: {what} reveals at "
                f"{float(at):.2f}s (shot-relative), sync "
                f"word {word!r} spoken at {onset:.2f}s — "
                f"offset {float(at) - onset:+.2f}s "
                f"(tolerance {tol}s)")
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
                float(declared) - onset) > tol + 1e-6:
            problems.append(
                f"{sid}: {what} declared onset "
                f"{float(declared):.2f}s disagrees with "
                f"alignment onset {onset:.2f}s — "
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
                            node_text = " ".join(
                                str(node.get(k) or "")
                                for k in ("text", "sub",
                                          "label", "title"))
                            own = _own_word_onsets(
                                shot, tokens, node_text)
                            if not own or min(
                                    abs(float(steps[i]) - o)
                                    for o in own) > tol + 1e-6:
                                problems.append(
                                    f"{sid}: diagram node "
                                    f"{i} {node_text.strip()!r} "
                                    f"reveals off its own "
                                    f"spoken word (onsets "
                                    f"{[round(o, 2) for o in own]}s)"
                                    f" — node content binds "
                                    f"to alignment, not the "
                                    f"chosen anchor")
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
                judge(sid, f"{tpl} {kind} {i} ({label!r})",
                      reveal[0] if reveal else None,
                      sync, shot,
                      declared=(sync or {}).get(
                          "onset_s",
                          el.get("anchor_onset_s")))
        val = props.get("value") or {}
        if val.get("anchors"):
            for i, anch in enumerate(val["anchors"]):
                if isinstance(anch, dict):
                    judge(sid, f"counter anchor {i}",
                          anch.get("at"), anch.get("sync"),
                          shot)
        elif val.get("sync"):
            reveal = val.get("reveal") or []
            judge(sid, "value reveal",
                  reveal[0] if reveal else None,
                  val.get("sync"), shot)
        compare = props.get("compare") or {}
        for i, item in enumerate(compare.get("items")
                                 or []):
            if isinstance(item, dict):
                judge(sid, f"compare item {i}",
                      item.get("at"), item.get("sync"),
                      shot)
        label = props.get("label") or {}
        if label.get("text") and val:
            lab_reveal = label.get("reveal") or []
            own = _own_word_onsets(shot, tokens,
                                   label["text"])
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
