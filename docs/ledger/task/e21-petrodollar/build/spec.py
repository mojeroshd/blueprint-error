# Episode 21 — Petrodollar: shot spec, photo-rebalance + director
# pass 2026-12-14 (owner verdicts). 81 shots, narration windows
# unchanged (part-2 re-voice cues). Real period photo/document/
# person/place base on the majority of runtime; floating icons
# deleted (no props.icons anywhere, CLAIM helper deleted);
# diagrams only connected >=3-node mechanisms over a real base
# where one exists, no dials, no 2-node chains; decorative and
# present-day-under-period-narration backdrops deleted (modern
# institutional bases labelled TODAY where the line is present).
# Chapters/transitions/hero holds: build/director-pass.md.
# Numbers/dates only from claim-ledger.csv; ranges as ranges,
# forecasts labelled CIA FORECAST.
import json
from pathlib import Path

import build_shotlist as _bs  # noqa: F401

_HERE = Path(__file__).resolve().parent
_FOCALS = json.loads((_HERE / "focals.json").read_text()) \
    if (_HERE / "focals.json").exists() else {}
PAGE_FOCAL = {"x": 0.50, "y": 0.40}


def focal_for(asset):
    return _FOCALS.get(asset, PAGE_FOCAL)


def build_spec(H):
    W_at, W_end = H.W_at, H.W_end

    # On-screen text = key claim/number/question only
    # (owner 2026-12-15), never the narration transcript.
    # Headline lands on its spoken key word.
    HEADLINES = {
        "E21_001": ("EVERY BARREL, PRICED IN DOLLARS", "barrel"),
        "E21_003": ("THE PAPER TELLS ANOTHER STORY", "story"),
        "E21_006": ("SAUDI OIL, DOLLARS ONLY", "price"),
        "E21_008": ("WHAT WAS AGREED? WHO PAID?", "agreed"),
        "E21_012": ("FOLLOW THE PAYMENT", "Follow"),
        "E21_027": ("TOO MUCH, TOO FAST", "Riyadh"),
        "E21_030": ("INVEST THE EXCESS IN AMERICA", "invest"),
        "E21_039": ("A MACHINE ON RECORD", "documented"),
        "E21_038": ("AUCTION TO CONFIDENTIALITY", "after"),
        "E21_098": ("NEVER A CONTRACT", "The"),
        "E21_040": ("THE EURODOLLAR MARKET", "river"),
        "E21_052": ("DRIVERS, HOUSEHOLDS, IMPORTERS PAID", "Drivers"),
        "E21_073": ("ADDING UP WHO PAID", "Settle"),
        "E21_042": ("SURPLUS BECAME BORROWING POWER", "E21_043", "borrowing"),
        "E21_044": ("BORROW BACK THE SAME DOLLARS", "borrow"),
        "E21_046": ("NO CONSPIRACY NEEDED", "conspiracy"),
        "E21_048": ("TIED TO U.S. CREDIT, QUIETLY", "Treasury"),
        "E21_052": ("DRIVERS, HOUSEHOLDS, IMPORTERS PAID", "Drivers"),
        "E21_053": ("TRANSFERRED BY A PRICE", "price"),
        "E21_058": ("INCENTIVES, NOT A CLAUSE", "E21_059", "incentives"),
        "E21_062": ("NO SUCH TREATY PRODUCED", "such"),  # anchor 'such' (0.62s), not 'No': headline acoustic gate binds content words >=3 chars and 'such' stamp is the first it can judge; reveal on 'No' (0.39s) landed 0.23s before it
        "E21_064": ("THREE PAPERS, NOT ONE PACT", "September"),
        "E21_066": ("SEPARATE MECHANISMS, SEPARATE PAPERS", "Separate"),
        "E21_067": ("NEATER, AND WRONG", "cleaner"),
        "E21_069": ("THE SECRECY WAS REAL", "secrecy"),
        "E21_072": ("IN THE OPEN, UNNOTICED", "hidden"),
        "E21_082": ("THE QUIET BILL: WHO PAID?", "quiet"),
        "E21_085": ("DOLLAR RESERVES SLIP", "reserve"),
        "E21_091": ("TOUCH ALL THREE, FUSE NONE", "And"),
        "E21_096": ("ONE MEASURE MOVES, ONE DOES NOT", "A"),
        "E21_100": ("IF THAT WEB FRAYS", "web"),
        "E21_102": ("FOLLOW THE INCENTIVES", "incentives"),
    }

    def KSW(asset, cues, zone="center", camera=None):
        def f(s, e):
            _h = HEADLINES[cues[0]]
            headline = _h[0]
            _cue, word = (_h[1], _h[2]) if len(_h) > 2 \
                else (cues[0], _h[1])
            r = H.ks_groups(headline,
                            [(headline, _cue, word)],
                            asset, s, e, zone=zone)
            r["props"]["statement"]["headline"] = True
            r["props"]["focal"] = focal_for(asset)
            if camera:
                r["props"]["camera"] = camera
            return r
        return f

    def KSG(asset, text, groups, zone="center"):
        def f(s, e):
            r = H.ks_groups(text, groups, asset, s, e, zone=zone)
            r["props"]["statement"]["headline"] = True
            r["props"]["focal"] = focal_for(asset)
            return r
        return f

    def NC2(asset, value, decimals, label, claim, anchor_spec,
            prefix="", unit="", kicker=None, label_at=None, camera=None):
        # Correction round 2: every anchor/reveal lands ON
        # the spoken number's onset (kind must be "at" — an
        # "end" anchor revealed at the word's end, up to
        # 1.5 s late), carries its sync word binding for the
        # validator's alignment cross-check, and the label
        # reveals WITH the number (the fixed 0.35 s early
        # label is deleted). A zero first anchor means
        # reveal the final number exactly when spoken;
        # counting only between two real spoken/sourced
        # values.
        def f(s, e):
            anchors = []
            for spec in anchor_spec:
                cue, tok, kind, val = spec[:4]
                assert kind == "at", (
                    "NC2 anchor kind must be 'at' (spoken "
                    "onset), never 'end'")
                after = spec[4] if len(spec) > 4 else -1
                dt = spec[5] if len(spec) > 5 else 0.0
                at = W_at(cue, tok, s, after)
                anchors.append({
                    "at": round(at + dt, 3), "value": val,
                    "sync": {"cue": cue, "word": tok}})
            if anchors and anchors[0]["value"] == 0:
                final = anchors[-1]
                r = H.nc(asset, value, decimals, label, None,
                         s, e, prefix=prefix, unit=unit,
                         template="NumberCard2", kicker=kicker)
                r["props"]["value"]["reveal"] = [
                    final["at"], round(final["at"] + 0.45, 3)]
                r["props"]["value"]["sync"] = final["sync"]
                r["props"]["label"]["reveal"] = [
                    final["at"], round(final["at"] + 0.45, 3)]
            else:
                r = H.nc(asset, value, decimals, label, anchors,
                         s, e, prefix=prefix, unit=unit,
                         template="NumberCard2", kicker=kicker)
                # H.nc already seats the label at the first
                # anchor; restate it so the contract is
                # visible here, not inherited silently.
                a0 = anchors[0]["at"]
                r["props"]["label"]["reveal"] = [
                    a0, round(a0 + 0.45, 3)]
            if label_at:
                # Own-word label binding (tenth audit): the
                # label reveals on its own spoken word, after
                # the number, never merely riding its onset.
                _la = round(W_at(label_at[0], label_at[1], s), 3)
                r["props"]["label"]["reveal"] = [
                    _la, round(_la + 0.05, 3)]
            _anch = r["props"]["value"].get("anchors") or []
            for _a, _spec in zip(_anch, anchor_spec):
                _a["sync"] = {"cue": _spec[0], "word": _spec[1]}
            r["props"]["value"]["claim"] = claim
            if camera:
                r["props"]["camera"] = camera
            r["props"]["focal"] = focal_for(asset)
            return r
        return f

    def PC(asset, title, subline, out_trim=0.0, title_at=0.05):
        def f(s, e):
            r = H.pc(asset, title, subline, s, e, title_at=title_at)
            if out_trim:
                r["props"]["card"]["out"] = round(e - s - out_trim, 3)
            r["props"]["focal"] = focal_for(asset)
            return r
        return f

    GENTLE = {"scaleFrom": 1.0, "scaleTo": 1.13,
              "txFrom": -1.0, "txTo": 1.0}

    def PF(asset, caption, camera=None, caption_word=None):
        def f(s, e):
            dur = round(e - s, 3)
            props = {"focal": focal_for(asset)}
            if camera:
                props["camera"] = camera
            if caption:
                at = W_at(caption_word[0], caption_word[1], s) \
                    if caption_word else 0.1
                props["caption"] = {"text": caption,
                                    "reveal": [at, round(at + 0.4, 3)],
                                    "out": dur}
            return {"template": "PhotoFull", "asset": asset,
                    "props": props}
        return f

    def QCA(asset, text, attribution, delay=0.0, zone="lower"):
        """QuoteCard over a real asset (the genuine Nixon quote)."""
        def f(s, e):
            dur = e - s
            return {"template": "QuoteCard", "asset": asset,
                    "props": {
                        "focal": focal_for(asset),
                        "quote": {"text": text, "zone": zone,
                                  "reveal": [round(0.05 + delay, 3),
                                             round(0.2 + delay, 3)],
                                  "out": round(dur, 3)},
                        "attribution": {"text": attribution,
                                        "reveal": [round(0.15 + delay, 3),
                                                   round(0.3 + delay, 3)],
                                        "out": round(dur, 3)}}}
        return f

    def bound(cue, anchor_text, s, dur):
        onset = W_at(cue, anchor_text.split()[0], s)
        return {"cue": cue, "anchor": anchor_text,
                "anchor_onset_s": onset,
                "reveal": [round(max(0.0, onset - 0.05), 3),
                           round(min(dur, onset + 1.35), 3)]}

    def CHART(tpl, asset, title, source, chart_fn, caption=None):
        def f(s, e):
            dur = round(e - s, 3)
            props = {"chart": chart_fn(s, dur)}
            if caption:
                props["caption"] = {"text": caption,
                                    "reveal": [0.1, 0.5],
                                    "out": dur}
            return H.chart(tpl, asset, props, title, source, s, e)
        return f

    def timeline(asset, title, source, axis, events,
                 milestones=None, reveal_end=6.0):
        # Round 2: each event/milestone may carry a sync
        # beat ("sync": (cue, word)); the builder emits the
        # binding + a per-element reveal at the spoken
        # onset. An element without a beat stays unbound
        # and the validator blocks it fail-closed — the
        # author must bind it or redesign the shot.
        def _bind(el, s, dur):
            el = dict(el)
            beat_ = el.pop("sync", None)
            if isinstance(beat_, tuple):
                at = round(W_at(beat_[0], beat_[1], s), 3)
                el["sync"] = {"cue": beat_[0],
                              "word": beat_[1],
                              "onset_s": at}
                # Full mechanism binding (layout A1): cue +
                # anchor + anchor_onset_s + reveal together;
                # sync alone left a partial binding (reveal
                # only) that layout refuses (E21_38/59).
                el["cue"] = beat_[0]
                el["anchor"] = beat_[2] if len(beat_) > 2 else beat_[1]
                el["anchor_onset_s"] = at
                el["reveal"] = [at, round(min(
                    dur, at + 0.7), 3)]
            return el

        def chart_fn(s, dur):
            c = {"axis": axis,
                 "events": [_bind(e, s, dur) for e in events],
                 "reveal": [0.1, min(reveal_end, 3.0, dur)],
                 "out": dur}
            if milestones:
                c["milestones"] = [_bind(m, s, dur)
                                   for m in milestones]
            return c
        return CHART("TimelineChart2", asset, title, source,
                     chart_fn)

    def line_chart(asset, title, cue, first_anchor,
                   second_anchor, reveal_end=5.7):
        def chart_fn(s, dur):
            return {"reveal": [0.1, min(reveal_end, 3.0, dur)],
                    "out": dur,
                    "points": [
                        {"label": "BEFORE", "value": 2.90,
                         "valueText": "$2.90", "claim": "C03"},
                        {"label": "JAN 1974", "value": 11.65,
                         "valueText": "$11.65",
                         "claim": "C03"}]}
        return CHART("LineChart", asset, title,
                     "Federal Reserve History · oil shock",
                     chart_fn)

    def EV(fn, camera=False, transition=None, compare=None,
           diagram=None, parallax=None):
        """Scene-as-event layer: connected >=3-node diagram,
        keyed camera push, transition_in, number comparison,
        parallax — timed inside the shot window. Floating icons
        are deleted (owner 2026-12-14); diagram node icons inside
        a node box remain. First element <=0.6s, connectors draw
        at the target node's step (early), completed diagram
        holds >=1.2s."""
        def beat(b, s):
            if isinstance(b, tuple):
                dt = b[2] if len(b) > 2 and not isinstance(
                    b[2], tuple) else 0.0
                return round(W_at(b[0], b[1], s) + dt, 3)
            return b

        def f(s, e):
            r = fn(s, e)
            dur = round(e - s, 3)
            if diagram:
                import copy as _copy
                import re as _re
                dg = _copy.deepcopy(diagram)
                assert len(dg["nodes"]) >= 3, "2-node chain deleted"
                assert dg.get("layout") != "dials", "dials deleted"
                # Sync law (owner 2026-12-15): a node reveals
                # ON its spoken word — never shifted early to
                # satisfy a deadline. Authored word beats are
                # emitted as step_anchors so the validator
                # measures element/narration sync.
                _raw_steps = dg["steps"]
                assert all(isinstance(b, tuple)
                           for b in _raw_steps), (
                    "every diagram node binds to a spoken "
                    "word beat — no None/fixed-time steps")
                assert len({(b[0], b[1].lower())
                            for b in _raw_steps}) \
                    == len(_raw_steps), (
                    "diagram anchors must be distinct — "
                    "each node on its own spoken word")
                dg["steps"] = [beat(b, s) for b in _raw_steps]
                # First node at frame 0 has no pre-onset frame
                # for the mech region proof (E21_36/E21_44
                # INCOMPLETE): floor the first step at 0.2s,
                # inside own-word sync tolerance.
                if dg["steps"] and dg["steps"][0] < 0.2:
                    dg["steps"][0] = 0.2
                dg["step_anchors"] = [
                    {"cue": b[0], "word": b[1],
                     "onset_s": round(W_at(b[0], b[1], s), 3)}
                    for b in _raw_steps]
                # Node sub timing (E21_49): a sub carrying a
                # number/word paints on ITS spoken word, not
                # the node's step. Authored as diagram
                # "sub_steps" parallel to nodes (None = sub
                # rides the node step) or as a third tuple
                # element of the step beat; emitted per node
                # as sub_at (rel s) + sub_sync {cue, word}
                # for the layout painter.
                _sub_steps = dg.pop("sub_steps", None) or [
                    b[2] if len(b) > 2
                    and isinstance(b[2], tuple) else None
                    for b in _raw_steps]
                assert len(_sub_steps) == len(dg["nodes"]), (
                    "sub_steps must parallel nodes")
                for _nd, _sb in zip(dg["nodes"], _sub_steps):
                    if _sb is not None:
                        assert isinstance(_sb, tuple), (
                            "sub beat must be (cue, word)")
                        _nd["sub_at"] = round(
                            W_at(_sb[0], _sb[1], s), 3)
                        _nd["sub_sync"] = {"cue": _sb[0],
                                           "word": _sb[1]}
                headline = dg.get("title")
                dg.setdefault("titleAt", 0.1)
                dg.setdefault("purpose", "flow")
                def _words():
                    host = (headline or "") + " " + \
                        r["props"].get("caption", {}).get("text", "")
                    return len(host.split()) + sum(
                        len(nd["text"].split())
                        + len(nd.get("sub", "").split())
                        for nd in dg["nodes"])
                if dur < 5.0 or _words() > 6 + 2.6 * dur:
                    for nd in dg["nodes"]:
                        if nd.get("sub") and not _re.search(r"\d", nd["sub"]):
                            del nd["sub"]
                            nd.pop("sub_at", None)
                            nd.pop("sub_sync", None)
                if _words() > 6 + 2.6 * dur:
                    for nd in dg["nodes"]:
                        nd.pop("sub", None)
                        nd.pop("sub_at", None)
                        nd.pop("sub_sync", None)
                for ed in dg.get("edges", []):
                    if "at" in ed:
                        ed["at"] = beat(ed["at"], s)
                    if "fray" in ed:
                        ed["fray"] = beat(ed["fray"], s)
                # Complete the connector set: chain/loop pairs at
                # the target node's step; web edges as authored
                # (must connect every node). Clamp so every draw
                # completes with >=1.2s settled hold.
                if dg.get("layout") in ("chain", "loop"):
                    edges = dg.setdefault("edges", [])
                    n_nodes = len(dg["nodes"])
                    pairs = [(i, i + 1) for i in range(n_nodes - 1)]
                    if dg["layout"] == "loop" and n_nodes > 2:
                        pairs.append((n_nodes - 1, 0))
                    for a, b in pairs:
                        if not any(ed.get("from") == a
                                   and ed.get("to") == b
                                   for ed in edges):
                            edges.append({"from": a, "to": b,
                                          "at": dg["steps"][b]})
                for ed in dg.get("edges", []):
                    floor = max(dg["steps"][ed["from"]],
                                dg["steps"][ed["to"]])
                    at = ed.get("at", floor)
                    ed["at"] = round(min(max(at, floor),
                                         max(floor, dur - 1.6)), 3)
                if "titleAt" in dg:
                    dg["titleAt"] = beat(dg["titleAt"], s)
                dg.setdefault("out", dur)
                r["props"]["diagram"] = dg
            if camera:
                r["props"]["camera_path"] = {"keys": [
                    {"at": 0.0, "scale": 1.0, "x": 0, "y": 0},
                    {"at": round(dur * 0.72, 3),
                     "scale": 1.12, "x": 2, "y": 0}]}
            if compare:
                r["props"]["compare"] = compare
            if parallax:
                r["props"]["parallax"] = parallax
            if transition:
                # Transition-overlap law (layout
                # validateTransitions): no incoming
                # text/plate/diagram element may start
                # inside the transition window — plates
                # paint 0.15s before their reveal, so
                # every reveal floors at dur+0.15.
                floor = transition["dur_s"] + 0.15
                for key in ("caption", "card", "title",
                            "chart"):
                    el = r["props"].get(key)
                    if isinstance(el, dict) and isinstance(
                            el.get("reveal"), list) \
                            and el["reveal"] \
                            and el["reveal"][0] < floor:
                        # start floors; the reveal end
                        # (and D6 hold) does not move
                        el["reveal"] = [
                            floor,
                            max(el["reveal"][-1],
                                round(floor + 0.05, 3))]
                dg = r["props"].get("diagram")
                if isinstance(dg, dict):
                    # diagram panel paints 0.2s before
                    # titleAt/first step
                    dfloor = transition["dur_s"] + 0.2
                    if dg.get("titleAt", 0) < dfloor:
                        dg["titleAt"] = dfloor
                    steps = dg.get("steps") or []
                    if steps and steps[0] < dfloor:
                        delta = round(dfloor - steps[0], 3)
                        dg["steps"] = [
                            round(x + delta, 3)
                            for x in steps]
                        for nd in dg.get("nodes") or []:
                            if "sub_at" in nd:
                                nd["sub_at"] = round(
                                    nd["sub_at"] + delta, 3)
                        for ed in dg.get("edges") or []:
                            if "at" in ed:
                                ed["at"] = round(
                                    ed["at"] + delta, 3)
                r["transition_in"] = transition
            return r
        return f

    def DG(cues, diagram, asset=None, transition=None,
           camera=None):
        """Connected-diagram event over a real base where one
        exists (asset), else matte — never a decorative backdrop."""
        host = KSW(asset, cues)
        if camera:
            _host = host
            def host(s, e, _host=_host):
                r = _host(s, e)
                r["props"]["camera"] = camera
                return r
        return EV(host, diagram=diagram,
                  transition=transition)

    def CMP(items, delta=None, transition=None, claim=None,
            title=None, asset=None):
        """Number comparison event over a real base."""
        def f(s, e):
            dur = round(e - s, 3)
            its = []
            for label, value, text, beat in items:
                at = round(W_at(beat[0], beat[1], s), 3) \
                    if isinstance(beat, tuple) else beat
                its.append({"label": label, "value": value,
                            "text": text, "at": at,
                            **({"claim": claim} if claim else {}),
                            **({"sync": {"cue": beat[0],
                                         "word": beat[1]}}
                               if isinstance(beat, tuple)
                               else {})})
            cmp_ = {"items": its, "out": dur,
                    **({"title": title} if title else {})}
            if delta:
                dat = round(W_at(delta[1][0], delta[1][1], s)
                            + (delta[1][2] if len(delta[1]) > 2 else 0.0), 3) \
                    if isinstance(delta[1], tuple) else delta[1]
                cmp_["delta"] = {
                    "text": delta[0], "at": dat,
                    **({"sync": {"cue": delta[1][0],
                                 "word": delta[1][1]}}
                       if isinstance(delta[1], tuple)
                       else {})}
            r = {"template": "NumberCard2", "asset": asset,
                 "props": {"compare": cmp_,
                           "focal": focal_for(asset)}}
            if transition:
                r["transition_in"] = transition
            return r
        return f

    def RANGE(text, label, claim, reveal_at, transition=None,
              asset=None, kicker=None, label_at=None):
        """Range shown as a range (one value), never two bars."""
        def f(s, e):
            dur = round(e - s, 3)
            at = round(W_at(reveal_at[0], reveal_at[1], s) + (reveal_at[2] if len(reveal_at) > 2 else 0.0), 3) \
                if isinstance(reveal_at, tuple) else reveal_at
            props = {"value": {"text": text, "valueText": "$3B",
                               "value": 3, "claim": claim,
                               "reveal": [at, round(at + 0.35, 3)],
                               "out": dur,
                               **({"sync": {"cue": reveal_at[0],
                                            "word": reveal_at[1]}}
                                  if isinstance(reveal_at, tuple)
                                  else {})},
                     "label": {"text": label,
                               "reveal": ([round(W_at(label_at[0], label_at[1], s), 3),
                                           round(W_at(label_at[0], label_at[1], s) + 0.7, 3)]
                                          if label_at else
                                          [at, round(at + 0.7, 3)]),
                               "out": dur},
                     "focal": focal_for(asset)}
            if kicker:
                props["kicker"] = kicker
            r = {"template": "NumberCard2", "asset": asset,
                 "props": props}
            if transition:
                r["transition_in"] = transition
            return r
        return f

    DISSOLVE = {"kind": "dissolve", "dur_s": 0.3}
    WIPE = {"kind": "wipe", "dur_s": 0.3, "dir": "left"}

    return {
        # Ch.1 The Paper (shots 1-8, cues 1-14)
        "S1": EV(KSW("tanker-1973", ['E21_001', 'E21_002'], zone="lower"), parallax={"layers":[{"file":"tanker-1973-parallax-l0.png","depth":0},{"file":"tanker-1973-parallax-l1.png","depth":1}],"move":"push","amount":0.5}),
        "S2": KSW("cable-state-196813", ['E21_003', 'E21_004'], zone="lower", camera={"scaleFrom": 1.0, "scaleTo": 1.10, "txFrom": 0.0, "txTo": 5.0, "tyFrom": 0.0, "tyTo": 3.5}),  # E21_02: no seed-drift zoom clipping the cable header; tx pins the page's left edge at frame left while pushing in, focal y 0.02 holds Message Text/Secret/State header in frame; tyTo 3.5 keeps the focal point itself in frame at scale 1.10 (geometry: lands y=-0.03 without it, +0.007 with it)
        "S3": EV(PC("jeddah-old", 'DECEMBER 1974', 'THE JEDDAH CABLE'), camera=True),
        "S4": KSW("tanks-humble-turnpike-1973", ['E21_006', 'E21_007'], zone="lower"),  # headline over Humble Oil tanks July 1973; diagram panel occluded false face
        "S5": KSW("driver-car", ['E21_008', 'E21_009'], zone="center"),  # centre plate clears driver face below (E21_05 eye hit)
        "S6": PF("gas-imported-station-1974", "OIL, FOUR TIMES THE PRICE", camera=GENTLE, caption_word=('E21_010', 'quadrupled')),  # E21_06: 59.9c pump dial + IMPORT GAS sign 1973-74, caption lands on 'quadrupled'; statement plate at any zone covered the pump/sign false-face landmarks (face-overlap landmark-eye/mouth), bottom caption clears them and the 59.9 dial; no $2.90/$11.65 preview ~76s before spoken
        "S7": PF("gas-birdseye-portland-1973", None, camera=GENTLE),  # photo event breaks the KineticStatement run (E21_07); caption dropped: bottom caption plate covered the aerial false-face mouth landmarks at every reveal delay
        "S8": DG(['E21_012'], {"layout":"loop","title":"FOLLOW THE PAYMENT","nodes":[{"text":"AMERICAN DRIVER","icon":"dollar"},{"text":"SAUDI RESERVES","icon":"barrel"},{"text":"U.S. DEBT + BANKS","icon":"bank"},{"text":"THE BILL","icon":"gavel"}],"steps":[('E21_012','driver'),('E21_012','Saudi'),('E21_012','debt'),('E21_014','bill')]}, asset="tanks-bp-gulf-arthur-kill-1973"),  # no wipe: headline lands at 0.0 on Follow, inside any transition window (layout TRANSITION-OVERLAP)
        # Ch.2 Rules That Broke (9-14, cues 15-23)
        "S9": EV(PF("nixon-faisal-2", None, camera={"scaleFrom": 1.0, "scaleTo": 1.13, "txFrom": -1.0, "txTo": 1.0, "tyFrom": 0.0, "tyTo": 2.5}), transition=DISSOLVE),
        # S10/S10B (E21 round 2): portrait own shot, quote on
        # backdrop. The quote+attribution plates over the
        # portrait covered 88% of Nixon's mouth width
        # (measured landmark-mouth 0.8812); reseating the
        # focal to clear them crops the forehead/eyes to the
        # frame top, so the quote leaves the portrait.
        "S10": PF("nixon-portrait-1972", None, camera={"scaleFrom":1.10,"scaleTo":1.0,"txFrom":1.0,"txTo":0,"tyFrom":4.5,"tyTo":0}),  # pull-back (r9 photo-motion FAIL: flat camera): face is 99% of frame height at scale 1.0 (hairline 0.028, chin 1.021, focal y 0.33), so a push-in ends cropped and any 1.10 framing crops one end; opening at 1.10 with ty +4.5 keeps hairline (0.025, validator eye-framing floor 0.02) + eyes + mouth (0.81) in frame and the chin reveals as it pulls back to the approved framing. Path 0.155, travel 0.10
        "S10B": QCA(None, '"suspend temporarily the convertibility of the dollar into gold"', 'PRESIDENT NIXON · 15 AUGUST 1971'),
        "S11": PF("connally-treasury-1971", None, camera={"scaleFrom":1.0,"scaleTo":1.10,"txFrom":-2.0,"txTo":2.0,"tyFrom":0,"tyTo":3.0}),  # push-in (r9 photo-motion FAIL: flat camera): face 0.037..0.936 at scale 1.0 (focal y 0.29); at 1.10 with ty +3 hairline lands 0.021 (validator floor 0.02), chin 1.009 (face is 99% of frame height at 1.10, so the chin touches the bottom edge at the closest point); statement plate covered Connally face. Path 0.17, travel 0.10
        "S12": EV(PF("exxon-linden-1973", "OIL, ALREADY QUOTED IN DOLLARS"), camera=True),
        "S13": PF("embargo-line", "19 OCTOBER 1973"),
        "S14": NC2("gas-pump-70s", 11.65, 2, 'PRICE OF A BARREL · JANUARY 1974', "C03", [('E21_021', 'two', 'at', 2.90), ('E21_021', 'eleven', 'at', 11.65)], prefix='$', label_at=('E21_021', 'January')),
         # matte number/diagram where base was modern/unrelated (audit 2026-12-15 eighth): S16 CIA aerial, S40 contract stock, S41 Treasury seal, S42 Zurich safe boxes, S45 millinery ledger, S47 railway cert, S48 Manhattan 1931
        # Ch.3 The Machine (15-24, cues 24-39)
        "S15": NC2("terminal-tanks-1973", 6, 0, 'BARRELS A DAY · CRUDE + PRODUCTS', "C05", [('E21_025', 'America', 'at', 0), ('E21_025', 'six', 'at', 6)], unit='M', label_at=('E21_025', 'barrels')),
        "S16": NC2("abadan-1970", 95, 0, 'OIL REVENUES · TIMES THE YEAR BEFORE', "C04", [('E21_026', 'estimated', 'at', 0), ('E21_026', 'ninety-five', 'at', 95)], prefix='$', unit='B', label_at=('E21_026', 'times')),  # Abadan refinery 1970 producer base; CIA modern aerial removed
        "S17": KSW("riyadh-palaces-al-futa-1970", ['E21_027', 'E21_028', 'E21_029'], zone="lower"),
        "S18": KSW("riyadh-palace-1974", ['E21_030'], zone="lower"),
        "S19": PF("handshake-saudi", "15 JUNE 1974 · NIXON WITH KING FAISAL"),  # caption plate clears edge face card plate covered (E21_19)
        "S20": timeline("commission-riyadh", "THE JOINT COMMISSION", "GAO ID-79-7", {"from": "1974-01", "to": "1979-01"}, [{"from": "1974-06", "to": "1978-09", "label": "PROJECT AGREEMENTS", "sync": ('E21_032', 'sixteen', 'sixteen major project agreements')}], milestones=[{"at": "1978-09", "label": "EIGHT HUNDRED MILLION", "sync": ('E21_032', 'eight', 'eight hundred million dollars')}], reveal_end=3.5),
        "S20B": PF("nixon-faisal-honor-guard-jeddah-1974", "REAL · DOCUMENTED · AUDITED · JEDDAH 1974"),
        "S21": PF("simon-carl-albert-1974", "WILLIAM SIMON · 1974", camera={"scaleFrom":1.0,"scaleTo":1.13,"txFrom":-1.0,"txTo":1.0,"tyFrom":0.0,"tyTo":3.5}),  # card plate covered face (E21_22); caption plate
        "S22": PF("yamani-1973", "PETROLEUM MINISTER YAMANI · NOVEMBER 1973", camera={"scaleFrom":1.0,"scaleTo":1.13,"txFrom":-1.0,"txTo":1.0}),
        # S23 matte: chart plate covered 13 honour-guard faces (E21_23)
        "S23": timeline(None, "SEPARATE MECHANISMS, 1974", "Declassified cables · Dec 1974 account", {"from": "1974-01", "to": "1976-01"}, [{"from": "1974-12", "to": "1975-01", "label": "DECEMBER PROTOCOL", "sync": ('E21_038', 'December', 'December came the operating protocol')}], reveal_end=1.2),
        "S23B": PF("simon-ford-patterson-wriston-1975", "AUCTION TO CONFIDENTIALITY · SIMON 1975", camera=GENTLE),  # Simon/Ford/bankers Sept 1975; NYSE 1963 relabel removed
        "S24": KSW("tugboat-houston-tanks-1973", ['E21_039'], zone="lower"),
        # Ch.4 The River Recycled (25-30, cues 40-49)
        "S25": PF("london-victoria-street-1973", "DEPOSITS, THEN LOANS · LONDON 1973", camera={"scaleFrom": 1.0, "scaleTo": 1.13, "txFrom": 1.0, "txTo": -2.5}),
        "S26": KSW("london-piccadilly-1973", ['E21_042', 'E21_043'], zone="lower"),
        "S27": KSW("bank-interior-deutsche-kiel-1973", ['E21_044'], zone="lower"),
        "S28": PF("terminal-pipelines-1973", "PAID TWICE: TERMINAL + DEBT SERVICE"),
        "S29": KSW("gas-import-1974", ['E21_046', 'E21_047'], zone="lower"),
        "S30": PF("jeddah-cable2", "THE TREASURY CHANNEL · JEDDAH"),
        # Ch.5 SEAM / The Bill (31-36, cues 50-59). S31 seam chapter
        # beat: full-frame gas photo + chapter title/key question,
        # dissolve in, 1.6s breath hold (direction.json), no diagram.
        "S31": EV(PC("gas-no-gas-lincoln-city-1973", 'THE BILL ARRIVES', 'WHO PAID FOR THE HIGHER PRICE?'), transition=DISSOLVE),
        # S32 matte: number plate covered shopper face cov 1.0 (E21_32)
        "S32": NC2("alpha-beta-1974", 12.3, 1, 'CONSUMER PRICES · YEAR', "C11", [('E21_051', 'By', 'at', 0), ('E21_051', 'twelve', 'at', 12.3)], unit='%', label_at=('E21_051', 'year'), camera={"scaleFrom":1.0,"scaleTo":1.05,"txFrom":0,"txTo":0,"tyFrom":0.0,"tyTo":2.5}),  # gentle camera keeps focal in frame, plate off mouths
        "S33": DG(['E21_052'], {"layout":"chain","title":"DRIVERS, HOUSEHOLDS, IMPORTERS PAID","nodes":[{"text":"DRIVERS","sub":"AT THE PUMP","icon":"dollar"},{"text":"HOUSEHOLDS","sub":"IN THE SHOPS","icon":"factory"},{"text":"IMPORTERS","sub":"EVERYWHERE","icon":"barrel"}],"steps":[('E21_052','Drivers'),('E21_052','households'),('E21_052','oil-importing')],"sub_steps":[('E21_052','pump'),('E21_052','shops'),('E21_052','everywhere')]}, asset="terminal-import"),
        "S34": PF("supermarket-dc-1974-b", "TRANSFERRED BY A PRICE · 1974"),
        "S35": PC("faisal-1974", 'SAUDI ARABIA GAINED', 'INTEREST · SAFETY · TIES'),
        "S36": KSW("bank-lending", ['E21_058', 'E21_059'], zone="lower"),
        # Ch.6 Separate Papers (37-41, cues 60-68)
        # S37 matte: archive-boxes = Kew War Office, irrelevant to claim
        "S37": timeline(None, "THE CLAIMED EXPIRY", "No treaty produced · separate mechanisms", {"from": "1973-01", "to": "2026-01"}, [{"from": "1974-06", "to": "2024-06", "label": "FIFTY-YEAR TERM", "sync": ('E21_061', 'fifty-year', 'fifty-year petrodollar agreement')}], milestones=[{"at": "2024-06", "label": "JUNE 2024", "sync": ('E21_061', 'June', 'June two thousand twenty-four')}]),
        "S37B": PF("jeddah-corniche", "STOP SELLING OIL? · TODAY"),  # 2024 claim line gets a present-day Jeddah base, not a 1974 pump
        "S38": DG(['E21_062', 'E21_063'], {"layout":"chain","title":"NO SUCH TREATY PRODUCED","nodes":[{"text":"FIFTY-YEAR TERM","icon":"gavel"},{"text":"NOT PRODUCED","icon":"bank"},{"text":"DOCUMENTS","sub":"WE HAVE","icon":"dollar"}],"steps":[('E21_062','fifty-year'),('E21_062','produced,'),('E21_062','documents')],"sub_steps":[None,None,('E21_062','have')]}),  # archive-stacks modern Kew removed; nodes on spoken words
        "S39": PF("riyadh-1974", "SEPTEMBER · DECEMBER · DOLLARS ONLY"),
        "S40": DG(['E21_066'], {"layout":"chain","title":"SEPARATE MECHANISMS, SEPARATE PAPERS","nodes":[{"text":"MECHANISMS","sub":"SEPARATE","icon":"bank"},{"text":"DATES","sub":"SEPARATE","icon":"gavel"},{"text":"PAPERS","sub":"SEPARATE","icon":"dollar"}],"steps":[('E21_066','Separate'),('E21_066','dates,'),('E21_066','papers.')]}),
        "S41": KSW("pump-299-1974", ['E21_067', 'E21_068'], zone="lower"),  # 29.9c pump dial 1974: system held because it paid; diagram run broken
        # Ch.7 Secrecy (42-44, cues 69-72): grouped -> hidden -> breakout
        "S42": DG(['E21_069', 'E21_070'], {"layout":"chain","purpose":"number","title":"THE SECRECY WAS REAL","nodes":[{"text":"SECRECY","sub":"WAS REAL","icon":"gavel"},{"text":"NEVER SPECIFIED","sub":"SAUDI SHARE","icon":"dollar"},{"text":"GROUPED","sub":"OTHER EXPORTERS","icon":"bank"}],"steps":[('E21_069','secrecy'),('E21_070','specified'),('E21_070','grouping')],"sub_steps":[('E21_069','real'),('E21_070','Saudi'),('E21_070','other')]}),
        "S43": NC2("treasury-asset", 116.8, 1, 'SAUDI TREASURY HOLDINGS · MARCH 2016', "C10", [('E21_071', 'out:', 'at', 0), ('E21_071', 'one', 'at', 116.8)], prefix='$', unit='B', label_at=('E21_071', 'Treasury')),
        "S44": KSW("treasury-vault", ['E21_072'], zone="lower"),
        # Ch.8 Settle the Account (45-51, cues 73-83): ledger rows
        "S45": DG(['E21_073', 'E21_074', 'E21_075', 'E21_076', 'E21_077'], {"layout":"chain","purpose":"number","title":"ADDING UP WHO PAID","nodes":[{"text":"DRIVERS","sub":"$11.65","icon":"dollar"},{"text":"HOUSEHOLDS","sub":"12.3%","icon":"factory"},{"text":"IMPORTING COUNTRY","sub":"BORROW","icon":"barrel"}],"steps":[('E21_075','driver'),('E21_076','household'),('E21_077','country')],"sub_steps":[('E21_075','eleven'),('E21_076','twelve'),('E21_077','borrow')]}, asset="gas-closed-portland-1974"),  # closed Portland station May 1974 zero-face base
        "S46": NC2("riyadh-qasr-1970", 14, 0, 'RISE IN A SINGLE YEAR', "C04", [('E21_078', 'gained?', 'at', 0), ('E21_079', 'fourteen', 'at', 14)], prefix='$', unit='B', label_at=('E21_079', 'single')),
        "S47": RANGE("$2-3B", "CONFIDENTIAL BUYER · SIX MONTHS", "C08", ('E21_080', 'two', 0.0), asset="auction-room", label_at=('E21_080', 'months')),  # London exchange floor 1977-80, securities bought there
        # S48 matte: number plate covered Simon/Ford faces (E21_48)
        "S48": NC2("tanker-chevron-hawaii-launch-1973", 800, 0, 'PROJECTS · SEPT 1978', "C07", [('E21_081', 'under', 'at', 0), ('E21_081', 'eight', 'at', 800)], prefix='$', unit='M', label_at=('E21_081', 'projects')),  # Chevron Hawaii tanker launch 1973 firm project base
        "S49": KSW("gas-station-1973", ['E21_082', 'E21_083'], zone="lower"),
        # Ch.9 Today (52-59, cues 84-97)
        "S50": EV(CHART("UnitGrid2", None, "RESERVE · 2015 TO 2025", "NY Fed Liberty Street Economics", lambda s, dur: {"total": 100, "reveal": [0.3, 5.3], "out": dur, "states": [{"highlighted": 64, "countText": "64%", "value": 64, "valueText": "64%", "claim": "C01", **bound('E21_084', "sixty-four percent", s, dur), "reveal": [2.44, 3.2]}, {"highlighted": 56, "countText": "56%", "value": 56, "valueText": "56%", "claim": "C01", **bound('E21_084', "fifty-six percent", s, dur), "reveal": [4.6, 5.3]}]})),  # settle hold: grid done by 5.3s, 1.2s still before cut (check_render mech region)
        "S51": CHART("UnitGrid2", None, "FX TRADES WITH DOLLAR · 2022", "NY Fed", lambda s, dur: {"total": 100, "reveal": [0.3, min(3.0, dur)], "out": dur, "states": [{"highlighted": 88, "countText": "88%", "value": 88, "valueText": "88%", "claim": "C02", **bound('E21_084', "eighty-eight percent", s, dur)}]}),
        "S52": DG(['E21_085', 'E21_086', 'E21_087', 'E21_088'], {"layout":"chain","purpose":"number","title":"BE PRECISE","nodes":[{"text":"RESERVE","sub":"ERODES","icon":"chartDown"},{"text":"GRIP","icon":"dollar"},{"text":"THREE THINGS","sub":"USUALLY","icon":"barrel"},{"text":"BLURRED","icon":"bank"}],"steps":[('E21_085','reserve'),('E21_086','grip'),('E21_088','three'),('E21_088','blurred')],"sub_steps":[('E21_085','erodes'),None,('E21_088','usually'),None]}, asset="river-dollars"),  # present-day dollar stacks base; nodes are the spoken words; INTO ONE sub dropped: paints 11.74, hold 0.87s < 1.2s text_hold floor
        "S53": PF("currency-exchange", "PRICED · HELD IN RESERVE · TODAY"),  # exchange board 2022; Eccles 2008 relabel removed
        "S54": DG(['E21_091', 'E21_092'], {"layout":"chain","title":"TOUCH ALL THREE, FUSE NONE","nodes":[{"text":"ASSET BOUGHT","sub":"WITH THE WINDFALL","icon":"bank"},{"text":"SURPLUS COUNTRY","icon":"dollar"},{"text":"ALL THREE","icon":"barrel"}],"steps":[('E21_091','asset'),('E21_091','surplus'),('E21_092','three,')],"sub_steps":[('E21_091','windfall'),None,None]}),  # DO NOT FUSE sub dropped: paints 6.64, hold 0.95s < 1.2s floor; title carries it
        "S55": PF("treasury-building2", "PRICING · RESERVES · INVESTMENT · TODAY"),  # Treasury Building 2017; 2007 map under today line removed
        "S56": DG(['E21_096'], {"layout":"chain","purpose":"number","title":"ONE MEASURE MOVES, ONE DOES NOT","nodes":[{"text":"OTHERS","sub":"UNTOUCHED","icon":"gavel"},{"text":"FALLING","sub":"RESERVE SHARE","icon":"chartDown"},{"text":"UNDIMINISHED","icon":"dollar"}],"steps":[('E21_096','untouched,'),('E21_096','falling'),('E21_096','undiminished')],"sub_steps":[None,('E21_096','reserve'),None]}),  # TRADING SHARE sub dropped: paints 9.80, hold 0.81s < 1.2s floor
        "S57": PF("quiet-cost2", "ONE MEASURE IS NOT THE SYSTEM · TODAY"),  # euro banknotes 2019; ECB construction 2014 removed
        # Ch.10 Echo / Next (60-64, cues 98-103)
        # S58 matte: chart plate covered 6 faces (E21_58)
        "S58": PF("gas-out-of-gas-portland-1973", "NEVER A CONTRACT · BUILT IN A CRISIS", camera={"scaleFrom":1.0,"scaleTo":1.13,"txFrom":-1.0,"txTo":1.0,"tyFrom":0.0,"tyTo":2.5}),  # out-of-gas attendants Nov 1973, crisis base
        "S58B": timeline(None, "BUILT IN A CRISIS", "CIA estimate · FRUS vol. 36", {"from": "1973-01", "to": "1975-06"}, [{"from": "1974-01", "to": "1974-12", "label": "NINETY-FIVE BILLION", "sync": ('E21_099', 'ninety-five', 'ninety-five billion dollars')}], milestones=[{"at": "1974-09", "label": "SURPLUS NEEDED", "sync": ('E21_099', 'surplus', 'surplus that needed a home')}, {"at": "1975-03", "label": "TREASURY HAPPY", "sync": ('E21_099', 'Treasury', 'Treasury happy to provide one')}], reveal_end=3.0),
        "S59": PF("import-country2", "IF THAT WEB FRAYS · TODAY", camera=GENTLE),  # container ship at terminal 2022, present-day trade web; unspoken-node diagram removed
        "S60": DG(['E21_102', 'E21_103'], {"layout":"chain","title":"FOLLOW THE INCENTIVES","nodes":[{"text":"INCENTIVES","icon":"dollar"},{"text":"MYTH","icon":"gavel"},{"text":"NEXT","sub":"TIME AND LEDGER","icon":"bank"}],"steps":[('E21_102','incentives'),('E21_102','myth.'),('E21_103','Next')],"sub_steps":[None,None,('E21_103','Time')]}),  # GOLD node cannot complete+hold before EndCard (E21_61); EndCard carries GOLD,
        "S61": lambda s, e: {"template": "EndCard", "props": {
            "card": {"kicker": "NEXT", "title": "GOLD REVALUATION",
                     "subline": "Another American fight over the value of money.",
                     "reveal": [0.05, 0.16], "out": round(e - s, 3)}}},
    }



def _c(n):
    return (f"E21_{n:03d}", None, None)


def _t(n, idx):
    return (f"E21_{n:03d}", "tok", idx)




def _c(n):
    return (f"E21_{n:03d}", None, None)


def _t(n, idx):
    return (f"E21_{n:03d}", "tok", idx)

DESIGN = [
    ("S1", [_c(1), _c(2)]), ("S2", [_c(3), _c(4)]), ("S3", [_c(5)]),
    ("S4", [_c(6), _c(7)]), ("S5", [_c(8), _c(9)]), ("S6", [_c(10)]),
    ("S7", [_c(11)]), ("S8", [_c(12), _c(13), _c(14)]),
    ("S9", [_c(15)]), ("S10", [_t(16, 0)]), ("S10B", [_t(16, 18)]),
    ("S11", [_c(17), _c(18)]),
    ("S12", [_c(19)]), ("S13", [_c(20)]), ("S14", [_c(21), _c(22), _c(23)]),
    ("S15", [_c(24), _c(25)]), ("S16", [_c(26)]),
    ("S17", [_c(27), _c(28), _c(29)]), ("S18", [_c(30)]),
    ("S19", [_c(31)]), ("S20", [_c(32)]), ("S20B", [_c(33), _c(34), _c(35)]),
    ("S21", [_c(36)]), ("S22", [_c(37)]), ("S23", [_t(38, 0)]), ("S23B", [_t(38, 6)]),
    ("S24", [_c(39)]), ("S25", [_c(40), _c(41)]),
    ("S26", [_c(42), _c(43)]), ("S27", [_c(44)]), ("S28", [_c(45)]),
    ("S29", [_c(46), _c(47)]), ("S30", [_c(48)]),
    ("S31", [_c(49)]), ("S32", [_c(50), _c(51)]), ("S33", [_c(52)]),
    ("S34", [_c(53), _c(54), _c(55)]), ("S35", [_c(56), _c(57)]),
    ("S36", [_c(58), _c(59)]), ("S37", [_c(60), _t(61, 0)]), ("S37B", [_t(61, 13)]),
    ("S38", [_c(62), _c(63)]), ("S39", [_c(64), _c(65)]),
    ("S40", [_c(66)]), ("S41", [_c(67), _c(68)]),
    ("S42", [_c(69), _c(70)]), ("S43", [_c(71)]), ("S44", [_c(72)]),
    ("S45", [_c(73), _c(74), _c(75), _c(76), _c(77)]), ("S46", [_c(78), _c(79)]), ("S47", [_c(80)]),
    ("S48", [_c(81), _t(82, 0)]), ("S49", [_t(82, 1), _c(83)]),
    ("S50", [_t(84, 0)]), ("S51", [_t(84, 23)]),
    ("S52", [_c(85), _c(86), _c(87), _c(88)]),
    ("S53", [_c(89), _c(90)]), ("S54", [_c(91), _c(92)]),
    ("S55", [_c(93), _c(94), _c(95)]), ("S56", [_c(96)]),
    ("S57", [_c(97)]), ("S58", [_c(98), _t(99, 0)]), ("S58B", [_t(99, 5)]),
    ("S59", [_c(100), _c(101)]), ("S60", [_c(102), _c(103)]),
    ("S61", []),
]
