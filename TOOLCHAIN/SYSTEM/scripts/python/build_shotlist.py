#!/usr/bin/env python3
"""build_shotlist — the toolchain shotlist builder (programme
item (n), 2026-12-05): design -> Frozen Format shotlist.

Promoted from the per-episode build_shotlist.py copies
(E12/E13/E14 — the same builder with 21–29 changed lines per
episode, every one a path, an episode constant, or a library
delta carried by the packet's spec). Window semantics are the
episodes' own: consecutive design shots split a cue at the ASR
onset of the segment's boundary word; a shot's covered cues
are either one cue, partial allowed, or several FULL cues —
the validator's narration model allows nothing else.

The episode's differences live in the packet as DATA:
build/build-spec.json carries {episode, id_prefix, fps,
total_end, endcard_hold, master_sha256}; the design itself is
the packet's spec.py (build_spec(H) + DESIGN), loaded by path.
Sources: <scenes>/cues.json (sealed voice spans),
<scenes>/asr-corrected.json (the corrected stream derived by
build_corrected_asr.py from the sealed voice-stage ASR — the
sealed file is never edited) and <scenes>/pool-src.json.
Output: <packet>/shotlist.json + <packet>/pool.json, then
validate_shotlist.py must print PASS.

Run: python3 -B build_shotlist.py --packet <packet dir>
     --scenes <runtime scenes dir> --spec <packet spec.py>
     [--build-spec <packet>/build/build-spec.json]
     [--kit <kit root>]
"""
import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

KIT_DEFAULT = Path(__file__).resolve().parents[4]


def load_build_spec(packet, explicit):
    path = Path(explicit) if explicit else packet / "build" / "build-spec.json"
    if not path.exists():
        raise SystemExit(
            f"build spec not found: {path} — the packet must carry "
            "its episode constants as data (build/build-spec.json)")
    return json.loads(path.read_text())


def load_spec_module(spec_path):
    # Older episode specs re-import the builder by name; register
    # this module under that name first so the import resolves to
    # the toolchain implementation, never to a packet copy.
    sys.modules.setdefault("build_shotlist", sys.modules[__name__])
    spec = importlib.util.spec_from_file_location("episode_spec", spec_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build(packet, scenes, spec_path, bspec, kit):
    fps = int(bspec.get("fps", 30))
    total_end = float(bspec["total_end"])
    # Fix batch 1 (2026-11-25): the silent EndCard plays after
    # the final cue's span end — a designed hold (mirrors E8's
    # EndCard duration). The narrated timeline still ends at
    # total_end.
    endcard_hold = float(bspec.get("endcard_hold", 6.5))
    total_with_card = total_end + endcard_hold
    master_sha = bspec["master_sha256"]
    episode = bspec["episode"]
    prefix = bspec["id_prefix"]
    # Frozen band measurer (v2.11 Class I): banded DocPages record
    # props.band_derived produced by this tool's --passage mode.
    measurer = (kit / "TOOLCHAIN/FROZEN_FORMAT_V1/tools"
                / "measure_text_block.py")

    cues = {s["id"]: s for s in
            json.loads((scenes / "cues.json").read_text())["spans"]}
    cue_order = list(cues.keys())
    # The voice-stage ASR is SEALED (packet asr-words.json ==
    # runtime voice copy); the assembly reads the CORRECTED
    # stream derived from it by build_corrected_asr.py (the
    # sealed file is never edited; derivation log:
    # scenes/asr-corrected-log.json).
    _asr_raw = json.loads((scenes / "asr-corrected.json").read_text())
    asr = {"words": _asr_raw["words"] if isinstance(_asr_raw, dict) else _asr_raw}
    _pool_list = json.loads((scenes / "pool-src.json").read_text())["assets"]
    pool_src = {e["asset_id"]: e for e in _pool_list}
    for _e in pool_src.values():
        _e["src"] = str(scenes / _e["src"])  # absolute: a spec's
        # focal helper may re-import this module

    spec_mod = load_spec_module(spec_path)
    build_spec, DESIGN = spec_mod.build_spec, spec_mod.DESIGN

    # ---------- ASR word index per cue ----------
    def norm(w):
        return re.sub(r"[^a-z0-9%$]", "", w.lower())

    # ASR stamp corrections: the sealed voice-stage file is
    # never edited; the compensation tables are empty — the
    # builder reads the corrected stream.
    ASR_DROP = set()
    ASR_RETIME = {}

    words_by_cue = {}
    for w in asr["words"]:
        owner = cue_order[0]
        for cid in cue_order:
            if cues[cid]["span_start"] <= w["start"] + 0.05:
                owner = cid
        # Assembly-side ASR corrections (declared beside
        # DISPLAY_FIX below; the sealed voice-stage file is
        # never edited).
        _key = (owner, w["word"], round(w["start"], 3))
        if _key in ASR_DROP:
            continue
        if _key in ASR_RETIME:
            w = dict(w, start=ASR_RETIME[_key])
        words_by_cue.setdefault(owner, []).append(w)
    for c in words_by_cue:
        words_by_cue[c].sort(key=lambda w: w["start"])

    # E10 assembly-side ASR normalization: the final master's
    # Whisper stream contains multi-word atoms ("about $6.6",
    # "than $9.8"). Split them into per-word entries with
    # proportional timing so the word_onset/word_end lookups see
    # the same stream _words_for builds for statement alignment.
    # The sealed voice-stage file is not edited.
    for c in list(words_by_cue):
        split = []
        for w in words_by_cue[c]:
            parts = w["word"].split()
            if len(parts) <= 1:
                split.append(w)
                continue
            step = (w["end"] - w["start"]) / len(parts)
            for k, part in enumerate(parts):
                split.append({"word": part, "start": w["start"] + k * step,
                              "end": w["start"] + (k + 1) * step})
        words_by_cue[c] = split

    # Sealed alignment onsets are the timing authority the
    # validator cross-checks (E21 round 2): the corrected ASR
    # stream interpolates number words up to 0.47s early, so a
    # reveal bound to its stamp lands before the spoken word.
    _align_tokens = []
    _align_path = packet / "narration-alignment.json"
    if _align_path.exists():
        try:
            _align_tokens = json.loads(
                _align_path.read_text()).get("tokens") or []
        except (OSError, ValueError):
            _align_tokens = []

    def _alignment_onset(cue, token, occurrence,
                         toks_end_fallback=None):
        want = norm(token)
        cs, ce = cues[cue]["span_start"], cues[cue]["span_end"]
        seen = 0
        for idx, tok in enumerate(_align_tokens):
            onset = tok.get("onset")
            if not isinstance(onset, (int, float)):
                continue
            if not (cs - 0.05 <= onset < ce + 0.05):
                continue
            forms = set()
            for w in tok.get("words") or []:
                forms.add(norm(w))
            if want in forms:
                if seen == occurrence:
                    # Shared-atom token ("from $2.90" is one
                    # ASR atom): the alignment onset is the
                    # atom start, a window bound, not the
                    # word's onset — fall back to the
                    # corrected ASR word stamp, which the
                    # gate judges inside the atom window.
                    if idx > 0 and tok.get("atom_first") \
                            is not None and _align_tokens[
                                idx - 1].get("atom_first") \
                            == tok.get("atom_first"):
                        return None
                    end = tok.get("end")
                    return (float(onset),
                            float(end) if isinstance(
                                end, (int, float))
                            else toks_end_fallback)
                seen += 1
        return None

    def word_onset(cue, token, after_idx=-1):
        # (onset, index, end): the end is the stamped span's
        # end, which acoustic refinement needs — W_at used
        # to pass the INDEX as stamped_end, so refine_onset
        # saw a span ending near time zero and never
        # refined any reveal out of a measured pause.
        toks = words_by_cue[cue]
        want = norm(token)
        for i in range(after_idx + 1, len(toks)):
            if norm(toks[i]["word"]) == want:
                occurrence = sum(
                    1 for t2 in toks[:i]
                    if norm(t2["word"]) == want)
                aligned = _alignment_onset(
                    cue, token, occurrence,
                    toks[i].get("end"))
                if aligned is not None:
                    return aligned[0], i, aligned[1]
                return toks[i]["start"], i, toks[i].get("end")
        raise KeyError(f"{cue}: word {token!r} not found after {after_idx}")

    def word_end(cue, token, after_idx=-1):
        toks = words_by_cue[cue]
        want = norm(token)
        for i in range(after_idx + 1, len(toks)):
            if norm(toks[i]["word"]) == want:
                return toks[i]["end"], i
        raise KeyError(f"{cue}: word {token!r} not found")

    def _words_for(cue_list, start, end):
        toks = []
        for cue in cue_list:
            toks += [w for w in words_by_cue[cue]
                     if start - 0.02 <= w["start"] < end - 0.02]
        toks.sort(key=lambda w: w["start"])
        dedup = []
        for w in toks:
            if dedup and norm(w["word"]) == norm(dedup[-1]["word"]) \
                    and w["start"] - dedup[-1]["start"] < 1.0:
                continue
            dedup.append(w)
        out = []
        for w in dedup:
            parts = w["word"].split()
            if len(parts) <= 1:
                out.append(w)
                continue
            step = (w["end"] - w["start"]) / len(parts)
            for k, p in enumerate(parts):
                out.append({"word": p, "start": w["start"] + k * step,
                            "end": w["start"] + (k + 1) * step})
        return out

    # Acoustic onsets (lib-2.16): ASR stamps can sit in the pause
    # before speech; kinetic reveals bind to measured speech onset.
    _silences = []
    _wav = scenes.parent / "voice" / "narration-master.wav"
    if _wav.exists():
        sys.path.insert(0, str(kit / "TOOLCHAIN/FROZEN_FORMAT_V1/tools"))
        try:
            import acoustic_onsets as _ao
            _silences = _ao.silence_intervals_from_wav(_wav)
        except Exception:
            _silences = []
    def _refine(onset, end=None):
        if not _silences or onset is None:
            return onset
        return _ao.refine_onset(onset, end if end is not None else onset + 0.5, _silences)
    _align_cache = {}

    def _cue_alignment(cue):
        if cue in _align_cache:
            return _align_cache[cue]
        import difflib
        cs, ce = cues[cue]["span_start"], cues[cue]["span_end"]
        asr_w = _words_for([cue], cs - 0.02, ce + 0.5)
        locked = cues[cue]["text"].split()
        sm = difflib.SequenceMatcher(a=[norm(t) for t in locked],
                                     b=[norm(w["word"]) for w in asr_w],
                                     autojunk=False)
        times = [None] * len(locked)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag in ("equal", "replace"):
                for k in range(min(i2 - i1, j2 - j1)):
                    times[i1 + k] = _refine(asr_w[j1 + k]["start"], asr_w[j1 + k].get("end"))
        last = None
        for i in range(len(locked)):
            if times[i] is None:
                times[i] = last
            else:
                last = times[i]
        nxt = None
        for i in range(len(locked) - 1, -1, -1):
            if times[i] is None:
                times[i] = nxt
            else:
                nxt = times[i]
        out = (locked, times)
        _align_cache[cue] = out
        return out

    def token_onset(cue, idx):
        locked, times = _cue_alignment(cue)
        t = times[idx]
        assert t is not None, f"{cue} token {idx} has no timing"
        return t

    def ks_words_seg(slices, asset, start, end, zone="center"):
        # KineticStatement over token slices of cues: [(cue, i0, i1)].
        # Displayed words are the locked tokens of the slices, timed
        # by the whole-cue alignment. Used for the one narration
        # sentence that exceeds the 40-word statement cap on its own
        # (E10_069).
        words = []
        prev = 0.0
        texts = []
        for cue, i0, i1 in slices:
            locked, times = _cue_alignment(cue)
            seg = locked[i0:i1]
            texts.append(" ".join(seg))
            for t, tm in zip(seg, times[i0:i1]):
                at = max(0.0, (tm if tm is not None else start) - start)
                at = max(at, prev)
                prev = at
                words.append({"text": t, "at": round(at, 3)})
        return {"template": "KineticStatement", "asset": asset,
                "props": {"statement": {"text": " ".join(texts),
                                        "words": words,
                                        "zone": zone,
                                        "out": round(end - start, 3)}}}

    # ---------- design segment boundaries ----------
    seg_cursor = {}

    def seg_start(cue, mode, word, is_first_seg_of_cue):
        if is_first_seg_of_cue:
            return cues[cue]["span_start"]
        if mode == "tok":
            return token_onset(cue, word)
        onset, idx, _end = word_onset(cue, word, seg_cursor.get(cue, -1))
        seg_cursor[cue] = idx
        return onset

    cue_first_seg_shot = {}
    for sid, segs in DESIGN:
        for (cue, mode, word) in segs:
            if cue not in cue_first_seg_shot:
                cue_first_seg_shot[cue] = sid

    design_start = {}
    for sid, segs in DESIGN:
        if not segs:
            # the silent EndCard: starts where the narrated
            # timeline ends
            design_start[sid] = total_end
            continue
        cue, mode, word = segs[0]
        design_start[sid] = seg_start(cue, mode, word,
                                      cue_first_seg_shot[cue] == sid)

    # Window boundaries are the RAW design starts (word onsets /
    # cue span boundaries at full float precision), NOT frame-
    # quantized: the frozen validator tiles shot segments against
    # the raw cue spans within 0.02 s, and the frozen assembly
    # layer (v2.11, boundary exemption deleted) flags any spoken
    # atom that starts before its non-owning shot's end. A
    # quantized boundary cannot satisfy both — round() landed up
    # to 7 ms after the next atom (17 assembly failures), floor()
    # up to 33 ms before the span boundary (validator tiling
    # failures on the split cues). The exact onset satisfies both
    # by construction; frame quantization belongs to the render
    # (prep_project's data.json), not to the shotlist.
    frozen_windows = []
    for i, (sid, segs) in enumerate(DESIGN):
        start = design_start[sid]
        end = design_start[DESIGN[i + 1][0]] if i + 1 < len(DESIGN) \
            else total_with_card
        frozen_windows.append((sid, start, end))

    assert abs(frozen_windows[0][1]) < 0.02 \
        and abs(frozen_windows[-1][2] - total_with_card) < 0.02
    for (g1, s1, e1), (g2, s2, e2) in zip(frozen_windows,
                                         frozen_windows[1:]):
        assert abs(e1 - s2) < 0.02, (g1, g2, e1, s2)

    def cue_segments(start, end):
        out = []
        for cid in cue_order:
            cs, ce = cues[cid]["span_start"], cues[cid]["span_end"]
            lo, hi = max(start, cs), min(end, ce)
            if hi - lo > 0.005:
                out.append({"cue_id": cid, "start": round(lo, 4),
                            "end": round(hi, 4)})
        return out

    # ---------- props helpers ----------
    def W_at(cue, token, shot_start, after_idx=-1):
        onset, _idx, end = word_onset(cue, token, after_idx)
        return round(_refine(onset, end) - shot_start, 3)

    def W_end(cue, token, shot_start, after_idx=-1):
        e, _ = word_end(cue, token, after_idx)
        return round(e - shot_start, 3)

    DISPLAY_FIX = {}

    # (The assembly-side ASR correction tables ASR_DROP /
    # ASR_RETIME are declared above the words_by_cue
    # construction, where they apply.)

    def _disp(w):
        return DISPLAY_FIX.get(w.lower(), w)

    def ks_words(cue, asset, start, end, zone="center"):
        return ks_words2([cue], asset, start, end, zone)

    def ks_words2(cue_list, asset, start, end, zone="center"):
        # v2.7 A3 doctrine, applied at assembly: the DISPLAYED
        # words are the locked narration's tokens, verbatim (case
        # and punctuation included); ASR atoms supply timings
        # only, aligned token-by-token with difflib on normalized
        # forms. (The E9-era assembly displayed ASR tokens with a
        # spelling-fix table; v2.9's validator caught the residue
        # — an ASR title-cased 'Company,' against the locked
        # 'company,' at S19 — so the display now comes from the
        # lock.)
        import difflib
        asr_w = _words_for(cue_list, start, end)
        locked = []
        for cue in cue_list:
            locked += cues[cue]["text"].split()
        sm = difflib.SequenceMatcher(a=[norm(t) for t in locked],
                                     b=[norm(w["word"]) for w in asr_w],
                                     autojunk=False)
        times = [None] * len(locked)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag in ("equal", "replace"):
                for k in range(min(i2 - i1, j2 - j1)):
                    times[i1 + k] = _refine(asr_w[j1 + k]["start"], asr_w[j1 + k].get("end"))
        last = None
        for i in range(len(locked)):
            if times[i] is None:
                times[i] = last
            else:
                last = times[i]
        nxt = None
        for i in range(len(locked) - 1, -1, -1):
            if times[i] is None:
                times[i] = nxt
            else:
                nxt = times[i]
        words = []
        prev = 0.0
        for t, tm in zip(locked, times):
            at = max(0.0, (tm if tm is not None else start) - start)
            at = max(at, prev)
            prev = at
            words.append({"text": t, "at": round(at, 3)})
        text = " ".join(locked)
        return {"template": "KineticStatement", "asset": asset,
                "props": {"statement": {"text": text, "words": words,
                                        "zone": zone,
                                        "out": round(end - start, 3)}}}

    def ks_groups(text, groups, asset, start, end, zone="center"):
        dur = round(end - start, 3)
        gs = []
        for g in groups:
            t, c, w = g[0], g[1], g[2]
            if len(g) > 3:
                _, ai, _e = word_onset(c, g[3])
                at = W_at(c, w, start, after_idx=ai)
            else:
                at = W_at(c, w, start)
            gs.append({"text": t, "at": min(max(at, 0.0), dur)})
        return {"template": "KineticStatement", "asset": asset,
                "props": {"statement": {"text": text, "groups": gs,
                                        "zone": zone,
                                        "reveal": [0.05, 0.9],
                                        "out": dur}}}

    def pc(asset, title, subline, start, end, title_at=0.35):
        card = {"title": title, "reveal": [title_at, title_at + 0.7],
                "out": round(end - start, 3)}
        if subline:
            card["subline"] = subline
        return {"template": "PhotoCard", "asset": asset,
                "props": {"card": card}}

    def pf(asset):
        return {"template": "PhotoFull", "asset": asset, "props": {}}

    def nc(asset, value, decimals, label, anchors, start, end,
           kicker=None, prefix="", unit="", template="NumberCard"):
        dur = round(end - start, 3)
        if anchors is None:
            vprops = {"text": (prefix + ("{:,." + str(decimals) + "f}").format(value) + unit),
                      "reveal": [0.5, 1.7], "out": dur}
        else:
            anchors = [{"at": min(max(a["at"], 0.0), dur),
                        "value": a["value"]} for a in anchors]
            vprops = {"text": (prefix + ("{:,." + str(decimals) + "f}").format(value) + unit),
                      "count": True, "anchors": anchors, "out": dur}
        if anchors is None:
            label_reveal = [0.3, 1.0]
        else:
            a0 = min(max(anchors[0]["at"], 0.0), dur)
            label_reveal = [a0, min(a0 + 0.7, dur)]
        props = {"value": vprops,
                 "label": {"text": label, "reveal": label_reveal,
                           "out": dur}}
        if kicker:
            props["kicker"] = kicker
        return {"template": template, "asset": asset, "props": props}

    def anchors_for(cue, w_from, w_to, v_from, v_to, start,
                    final_onset=False):
        a1 = W_at(cue, w_from, start)
        a2 = W_at(cue, w_to, start) if final_onset else W_end(cue, w_to, start)
        return [{"at": a1, "value": v_from}, {"at": a2, "value": v_to}]

    def qc(text, attribution, start, end):
        props = {"quote": {"text": text, "reveal": [0.3, 1.1],
                           "out": round(end - start, 3)}}
        if attribution:
            props["attribution"] = {"text": attribution,
                                    "reveal": [1.2, 1.8],
                                    "out": round(end - start, 3)}
        return {"template": "QuoteCard", "asset": None, "props": props}

    def chart(tpl, asset, chart_props, title, source, start, end):
        p = dict(chart_props)
        p["source"] = source
        if title:
            p["title"] = {"text": title, "reveal": [0.1, 0.4],
                          "out": round(end - start, 3)}
        return {"template": tpl, "asset": asset, "props": p}

    # ---------- assembly ----------
    # The helpers are bound onto H after the class body: inside a
    # nested class body, a name assigned there shadows the
    # enclosing function's same-named local on the right-hand
    # side (the module-level original relied on globals).
    class H:
        pass

    H.cue_text = staticmethod(lambda cid: cues[cid]["text"])
    H.ks_words = staticmethod(ks_words)
    H.ks_groups = staticmethod(ks_groups)
    H.ks_words_seg = staticmethod(ks_words_seg)
    H.ks_words2 = staticmethod(ks_words2)
    H.pc = staticmethod(pc)
    H.pf = staticmethod(pf)
    H.nc = staticmethod(nc)
    H.qc = staticmethod(qc)
    H.chart = staticmethod(chart)
    H.anchors_for = staticmethod(anchors_for)
    H.W_at = staticmethod(W_at)
    H.W_end = staticmethod(W_end)

    SPEC = build_spec(H)

    shots = []
    used_assets = []
    for _wi, (sid, start, end) in enumerate(frozen_windows):
        fn = SPEC.get(sid)
        assert fn, f"no spec for {sid}"
        built = fn(start, end)
        segs = cue_segments(start, end)
        touched = [sg for sg in segs if sg["end"] - sg["start"] > 0.05]
        full = [sg["cue_id"] for sg in touched
                if abs(sg["start"] - cues[sg["cue_id"]]["span_start"]) < 0.02
                and abs(sg["end"] - cues[sg["cue_id"]]["span_end"]) < 0.02]
        if len(touched) == 1:
            narration = {"cue_id": touched[0]["cue_id"]}
        elif touched:
            # A shot may end mid-cue at a token split while
            # carrying earlier whole cues (E21 S37); declare
            # every cue it touches — tiling is judged from
            # the shot window, not declaration fullness.
            narration = {"cue_ids": [sg["cue_id"] for sg in touched]}
        elif not touched and built["template"] == "EndCard" \
                and sid == DESIGN[-1][0]:
            # the silent EndCard: the field is present (the
            # template contract requires complete data) with an
            # empty cue list
            narration = {"cue_ids": []}
        else:
            raise AssertionError(f"{sid}: cannot declare narration for {touched}")
        shot = {"shot_id": f"{prefix}_{_wi + 1:02d}", "start": start,
                "end": end,
                "duration_s": round(end - start, 3),
                "narration": narration,
                "template": built["template"], "props": built["props"]}
        if built.get("transition_in"):
            shot["transition_in"] = built["transition_in"]
        if built.get("asset"):
            shot["asset_id"] = built["asset"]
            shot["asset"] = {"file": built["asset"] + Path(pool_src[built["asset"]]["src"]).suffix.lower()}
            if built["template"] not in ("MoneyFlow", "BarChart", "LineChart", "WaterfallChart",
                                         "SlopeChart", "AreaCompare", "ShareDonut",
                                         "TimeBreakdown", "UnitGrid", "TimelineChart",
                                         "DualLineChart", "AnimatedLineChart",
                                         "MoneyFlow2", "DualLineChart2", "TimelineChart2",
                                         "ShareDonut2", "UnitGrid2", "SlopeChart2",
                                         "TimeBreakdown2", "WaterfallChart2"):
                shot["credit"] = pool_src[built["asset"]]["credit"]
            used_assets.append(built["asset"])
            # Protected eye/mouth zones (E21 round 2): the
            # pool-src face records (measured by
            # enumerate_backing, landmarks included) become
            # props.faces so layout refuses any plate over
            # eyes/mouth at build time. Zone box per face =
            # landmark extent (eyes+mouth) padded by 10% of
            # face width — chin/neck may sit under a plate,
            # eyes/mouth may not. No faces measured -> no
            # prop (the face gate's require-face rule judges
            # portrait/quote/name absence separately).
            _faces = pool_src[built["asset"]].get("faces") or []
            if _faces and built["template"] not in (
                    "EndCard", "UnitGrid2"):
                from PIL import Image as _ImF
                _fw, _fh = _ImF.open(
                    pool_src[built["asset"]]["src"]).size
                _boxes = []
                for _f in _faces:
                    _lm = _f.get("landmarks") or {}
                    _pts = [_lm[k] for k in (
                        "right_eye", "left_eye",
                        "right_mouth", "left_mouth")
                        if k in _lm]
                    if _pts:
                        _pad = 0.10 * (_f["x1"] - _f["x0"])
                        _boxes.append({
                            "x0": round(max(0.0, min(
                                q[0] for q in _pts) - _pad), 4),
                            "y0": round(max(0.0, min(
                                q[1] for q in _pts) - _pad), 4),
                            "x1": round(min(1.0, max(
                                q[0] for q in _pts) + _pad), 4),
                            "y1": round(min(1.0, max(
                                q[1] for q in _pts) + _pad), 4)})
                    else:
                        _boxes.append({k: _f[k] for k in
                                       ("x0", "y0", "x1", "y1")})
                shot["props"]["faces"] = {
                    "aspect": round(_fw / _fh, 4),
                    "boxes": _boxes}
        if built["template"] == "DocPage" and built.get("asset"):
            from PIL import Image as _Im
            _w, _h = _Im.open(pool_src[built["asset"]]["src"]).size
            shot["props"]["docAspect"] = round(_w / _h, 4)
        bn = built.get("props_extra_band_none")
        if bn:
            shot["props"]["band_none"] = bn
        pg = built.get("props_extra_passage")
        if pg:
            # v2.11 Class I: the shot names only the passage; the
            # band record is produced by the frozen measurer, never
            # authored. A derivation the measurer cannot construct
            # fails the build loudly (INCOMPLETE) — the author then
            # chooses a presentation from the approved set.
            import subprocess as _sp
            _r = _sp.run([sys.executable, "-B", str(measurer),
                          pool_src[built["asset"]]["src"],
                          "--passage", f"{pg['lines'][0]},{pg['lines'][1]}"],
                         capture_output=True, text=True)
            if _r.returncode != 0:
                raise SystemExit(
                    f"{sid}: band derivation INCOMPLETE for "
                    f"{built['asset']} passage {pg['lines']}: "
                    f"{(_r.stdout + _r.stderr).strip()[:300]}")
            shot["props"]["passage"] = pg
            shot["props"]["band_derived"] = json.loads(_r.stdout)
        # E8/E9 convention: a document-class asset shown without a
        # highlight band carries the standard band_none declaration.
        if (built.get("asset") and not shot["props"].get("band")
                and not shot["props"].get("band_none")
                and not shot["props"].get("band_derived")
                and pool_src[built["asset"]].get("content_class") == "document"):
            shot["props"]["band_none"] = (
                "document shown as texture under the episode's own "
                "typography; no specific printed line of it is spoken")
        shots.append(shot)

    from collections import Counter
    dup = [a for a, n in Counter(used_assets).items() if n > 1]
    unused = [a for a in pool_src if a not in used_assets]
    print("shots:", len(shots), "| assets used:", len(used_assets),
          "| DUP ASSETS:", dup)
    print("UNUSED POOL ASSETS:", unused)

    pool = {"assets": {}}
    for aid, e in pool_src.items():
        ext = Path(e["src"]).suffix.lower()
        pool["assets"][aid] = {"file": f"{aid}{ext}", "verdict": e["verdict"],
                               "audit_verdict": e["audit_verdict"],
                               "identity_as_read": e["identity_as_read"],
                               "narration_line": e["narration_line"],
                               "credit": e["credit"],
                               "content_class": e["content_class"]}
        # license_provenance/source_page_url carry through: the
        # production line's images_licences tick (E19+) judges
        # pool.json itself and requires a real provenance
        # locator per asset (D4) — dropping it here made the
        # built pool unsealable. period_justification is
        # deliberately not carried: free text never waives
        # the period gap (audit 2026-12-15).
        for opt in ("license", "license_provenance",
                    "source_page_url", "face", "face_none",
                    "faces", "subject", "depicted_period",
                    "line_year", "present_day_line",
                    "source_year", "source_date_text",
                    "text_block"):
            if opt in e:
                pool["assets"][aid][opt] = e[opt]
    (packet / "pool.json").write_text(json.dumps(pool, indent=1))
    (packet / "shotlist.json").write_text(json.dumps(
        {"episode": episode, "fps": fps, "master_sha256": master_sha,
         "shots": shots}, indent=1))
    print("wrote shotlist.json + pool.json")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--packet", required=True, type=Path)
    ap.add_argument("--scenes", required=True, type=Path)
    ap.add_argument("--spec", required=True, type=Path,
                    help="the packet's spec.py (build_spec + DESIGN)")
    ap.add_argument("--build-spec", type=Path, default=None)
    ap.add_argument("--kit", type=Path, default=KIT_DEFAULT,
                    help="kit root (measure_text_block.py lives under it)")
    a = ap.parse_args(argv)
    bspec = load_build_spec(a.packet, a.build_spec)
    build(a.packet, a.scenes, a.spec, bspec, a.kit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
