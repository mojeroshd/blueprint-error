#!/usr/bin/env python3
"""build_corrected_asr — the toolchain corrected-ASR builder
(programme item (n), 2026-12-05): assembly-side CORRECTED ASR
for the word-sync audit (lab precedent: 'corrected master ASR
+ adjudications' — the lab's word-sync PASS ran on a corrected
stream, not the raw Whisper file).

Promoted from the per-episode make_corrected_asr.py copies
(E12/E13/E14, near-identical). The sealed voice-stage ASR
(asr-words.json) is never edited. It carries Whisper's known
artefacts, all adjudicated in the sealed voice audit (the
master speaks the locked words):
  * dropped words (no atom at all),
  * compressed digit atoms ('about $300' for four spoken words),
  * glued phrase atoms,
  * name mishears ('Aldridge' for 'Aldrich'),
  * padded/overlapping end stamps.

Derivation (deterministic; every non-obvious step logged):
  * the partition follows the SEALED TEXT (round 8,
    re-attack 4, J-NEW): the whole atom stream is expanded
    once, every cue's locked-token units are aligned to it
    in order with the same difflib matcher, and a cue's
    forms are the forms the alignment assigns to its own
    units (plus the unmatched forms stranded between
    them). The earlier time-first partition — atoms
    bucketed by start inside the cue span, with a
    half-millisecond carve-out for build_cues' rounding —
    misfiled every opening atom stamped earlier than the
    quantum (0.6 ms, 2 ms, 10 ms early all reproduced the
    theft: the atom polluted the previous cue's stream
    and its own cue's opener went wordless). Time is now
    a CHECK on the partition, never the partition itself:
    a matched form lying outside its cue's span is logged
    (out_of_span_matches), not re-bucketed;
  * each atom is expanded with the audit's OWN expand_atom and the
    even sub-slice rule (word_sync_audit.asr_form_stream semantics)
    into the global form stream;
  * locked tokens are split into alignment units on hyphens (so
    'ninety-six' can align to the forms 'ninety','six' of a digit
    atom) and aligned to the form stream with difflib — the same
    matcher build_cues.py uses;
  * a matched token takes its first unit's slice start and its last
    unit's slice end; an unmatched token (dropped by Whisper) is
    interpolated between its matched neighbours;
  * forms matching no locked token in their cue are ASR artefacts
    (mishears, paraphrase tails) and are dropped — logged.
Output: <scenes>/asr-corrected.json (same schema as the raw
file: a list of {word, start, end}) + asr-corrected-log.json.

Run: python3 -B build_corrected_asr.py --packet <packet dir>
     --scenes <runtime scenes dir> --voice <runtime voice dir>
"""
import argparse
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path

KIT_DEFAULT = Path(__file__).resolve().parents[4]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--packet", required=True, type=Path)
    ap.add_argument("--scenes", required=True, type=Path)
    ap.add_argument("--voice", required=True, type=Path)
    ap.add_argument("--kit", type=Path, default=KIT_DEFAULT,
                    help="kit root (word_sync_audit.py lives under it)")
    a = ap.parse_args(argv)
    packet, scenes, voice = a.packet, a.scenes, a.voice

    spec = importlib.util.spec_from_file_location(
        "wsa", a.kit / "TOOLCHAIN/FROZEN_FORMAT_V1/tools/word_sync_audit.py")
    wsa = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(wsa)
    norm = wsa.norm

    raw_bytes = (voice / "asr-words.json").read_bytes()
    raw = json.loads(raw_bytes)
    if isinstance(raw, dict): raw = raw["words"]  # E23 sealed ASR is {words:[...]}; upstream tool assumes list (production-blocking crash 2026-12-20, freeze: packet-local copy, no toolchain change)
    raw_sha = hashlib.sha256(raw_bytes).hexdigest()

    # Item-9 cross-check (v2.12): the stream this corrected ASR
    # derives from must be byte-identical to the stream the voice
    # stage sealed into narration-alignment.json. The E11/E12
    # defect was a scene-side stream silently differing from the
    # sealed one; fail loudly here.
    alignment = json.loads((packet / "narration-alignment.json").read_text())
    assert raw_sha == alignment["asr_sha256"], (
        f"ITEM-9 CROSS-CHECK FAILED: raw ASR sha {raw_sha} != sealed "
        f"alignment asr_sha256 {alignment['asr_sha256']}")
    print(f"item-9 cross-check PASS: raw ASR sha256 == sealed alignment "
          f"asr_sha256 ({raw_sha})")
    cues = json.loads((scenes / "cues.json").read_text())["spans"]

    def expand_atoms(atoms):
        """The global form stream: every atom expanded
        with the audit's expand_atom and the even
        sub-slice rule, in stream order."""
        out = []
        for w in atoms:
            parts = w["word"].split()
            if not parts:
                continue
            step = (w["end"] - w["start"]) / len(parts)
            for k, part in enumerate(parts):
                ps = w["start"] + k * step
                pe = w["start"] + (k + 1) * step
                for f in wsa.expand_atom(part):
                    if f:
                        out.append((f, ps, pe))
        return out

    all_forms = expand_atoms(raw)

    # Per-cue alignment units (token_index, unit_norm) —
    # the same construction the per-cue matcher used.
    cue_units = []
    for c in cues:
        tokens = [t for t in c["text"].split() if norm(t)]
        units = []
        for ti, t in enumerate(tokens):
            for u in norm(t).split("-") if "-" in t else [norm(t)]:
                if u:
                    units.append((ti, u))
        cue_units.append(units)

    # ONE alignment of the whole unit stream against the
    # whole form stream (round 8): atoms are consumed in
    # order against each cue's own token list, so an
    # opening atom stamped early — by the rounding
    # quantum or by ten times it — still lands on its own
    # cue's unit.
    global_units = []       # (cue_index, unit_text)
    for ci, units in enumerate(cue_units):
        for _ti, u in units:
            global_units.append((ci, u))
    un_global = [u for _ci, u in global_units]
    fn_global = [f[0] for f in all_forms]
    sm_global = difflib.SequenceMatcher(a=un_global,
                                        b=fn_global,
                                        autojunk=False)
    unit_form_global = [None] * len(global_units)
    for tag, i1, i2, j1, j2 in sm_global.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                unit_form_global[i1 + k] = j1 + k

    # Each cue's form slice: from its first matched form
    # to just past its last (unmatched forms stranded
    # inside stay the cue's dropped artefacts); a cue
    # with no match takes the gap between its neighbours;
    # forms outside every slice fall to the first/last
    # cue, as the time partition's out-of-range rule did.
    matched_at = {}
    pos = 0
    for ci, units in enumerate(cue_units):
        idxs = [unit_form_global[pos + k]
                for k in range(len(units))]
        matched_at[ci] = [j for j in idxs if j is not None]
        pos += len(units)
    slices = []
    prev_hi = 0
    for ci in range(len(cues)):
        m = matched_at[ci]
        if m:
            lo, hi = min(m), max(m) + 1
        else:
            nxt = None
            for cj in range(ci + 1, len(cues)):
                if matched_at[cj]:
                    nxt = min(matched_at[cj])
                    break
            lo = prev_hi
            hi = nxt if nxt is not None else len(all_forms)
        slices.append((lo, hi))
        prev_hi = hi
    if slices:
        lo0, hi0 = slices[0]
        slices[0] = (0, hi0)
        loN, hiN = slices[-1]
        slices[-1] = (loN, len(all_forms))

    log = {"raw_asr_sha256": raw_sha,
           "sealed_alignment_asr_sha256": alignment["asr_sha256"],
           "item9_crosscheck": "PASS",
           "dropped_forms": [],
           "out_of_span_matches": [],
           "interpolated_tokens": [], "matched_tokens": 0, "tokens": 0}
    corrected = []

    unit_pos = 0
    for ci, c in enumerate(cues):
        tokens = [t for t in c["text"].split() if norm(t)]
        units = cue_units[ci]
        lo, hi = slices[ci]
        forms = all_forms[lo:hi]
        unit_form = []
        for k in range(len(units)):
            j = unit_form_global[unit_pos + k]
            unit_form.append(j - lo if j is not None
                             else None)
        unit_pos += len(units)
        # time as a CHECK: a matched form outside its
        # cue's span is logged, never re-bucketed.
        for k, j in enumerate(unit_form):
            if j is not None:
                ps = forms[j][1]
                if ps < c["span_start"] or ps >= c["span_end"]:
                    log["out_of_span_matches"].append(
                        {"cue": c["id"], "form": forms[j][0],
                         "at": round(ps, 3)})
        fn = [f[0] for f in forms]
        matched_forms = {j for j in unit_form if j is not None}
        for j, f in enumerate(forms):
            if j not in matched_forms:
                log["dropped_forms"].append(
                    {"cue": c["id"], "form": f[0], "at": round(f[1], 3)})
        # per-token stamps from its units
        stamps = []
        ui = 0
        for ti, t in enumerate(tokens):
            my = []
            while ui < len(units) and units[ui][0] == ti:
                my.append(unit_form[ui])
                ui += 1
            got = [forms[j] for j in my if j is not None]
            if got:
                stamps.append((got[0][1], got[-1][2]))
                log["matched_tokens"] += 1
            else:
                stamps.append(None)
                log["interpolated_tokens"].append({"cue": c["id"], "token": t})
            log["tokens"] += 1
        # interpolate stamp-less tokens between matched neighbours
        prev_start = c["span_start"]
        prev_end = c["span_start"]
        idx = 0
        while idx < len(tokens):
            if stamps[idx] is not None:
                prev_start = stamps[idx][0]
                prev_end = stamps[idx][1]
                idx += 1
                continue
            run = idx
            while run < len(tokens) and stamps[run] is None:
                run += 1
            next_start = stamps[run][0] if run < len(tokens) else c["span_end"]
            n = run - idx
            lo = prev_end
            if next_start - lo < 0.09 * n:
                # zero-gap seam (Whisper merged the phrase tail into
                # the boundary atom): borrow the run's time from the
                # tail of the preceding matched token's span, so the
                # interpolated tokens land strictly inside this cue
                # instead of collapsing onto its end boundary
                lo = max(prev_start + 0.05, next_start - 0.09 * n)
            step = (next_start - lo) / n if n else 0.0
            for m in range(idx, run):
                s0 = lo + (m - idx) * step
                stamps[m] = (s0, s0 + step)
            idx = run
        for t, (s0, e0) in zip(tokens, stamps):
            corrected.append({"word": t, "start": round(s0, 4),
                              "end": round(e0, 4)})

    # Whisper's padded atoms overlap; clamp starts to be
    # non-regressing (the audit's stamp invariant), ends floored
    # at the start.
    prev = 0.0
    for e in corrected:
        e["start"] = max(e["start"], prev)
        e["end"] = max(e["end"], e["start"])
        prev = e["start"]

    # Clamp each atom's end at the next atom's start, so the
    # corrected stream TILES instead of overlapping (E12
    # preflight, 2026-12-01: a padded end crossing the next cue's
    # span start read as the next shot's first spoken word).
    # Trimming a padded tail to the next word's onset matches
    # what a listener hears; starts are untouched, so every
    # onset-derived window is stable.
    for i in range(len(corrected) - 1):
        corrected[i]["end"] = min(corrected[i]["end"],
                                  corrected[i + 1]["start"])
        corrected[i]["end"] = max(corrected[i]["end"],
                                  corrected[i]["start"])

    scenes.mkdir(parents=True, exist_ok=True)
    (scenes / "asr-corrected.json").write_text(json.dumps(corrected, indent=1))
    log["entries"] = len(corrected)
    log["raw_entries"] = len(raw)
    (scenes / "asr-corrected-log.json").write_text(json.dumps(log, indent=1))
    print(f"corrected ASR: {len(corrected)} entries from {len(raw)} raw atoms; "
          f"{log['matched_tokens']}/{log['tokens']} tokens matched, "
          f"{len(log['interpolated_tokens'])} interpolated, "
          f"{len(log['dropped_forms'])} dropped forms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
