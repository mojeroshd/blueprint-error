# Episode 21 — Petrodollar: shot spec, red-team fix 2026-12-13.
# 81 shots, sealed narration windows unchanged. Fake QuoteCards,
# decorative/off-period/repeat backdrops deleted: abstract lines are
# asset-free animated diagrams (DG) or number comparisons (CMP) on
# matte; only the genuine Nixon quote (S11) remains a QuoteCard.
# Real period photos kept once each. Numbers/dates only from
# claim-ledger.csv C01-C13; ranges shown as ranges, forecasts labelled.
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

    def KSW(asset, cues, zone="center"):
        def f(s, e):
            r = H.ks_words2(cues, asset, s, e, zone=zone)
            r["props"]["focal"] = focal_for(asset)
            return r
        return f

    def KSG(asset, text, groups, zone="center"):
        def f(s, e):
            r = H.ks_groups(text, groups, asset, s, e, zone=zone)
            r["props"]["focal"] = focal_for(asset)
            return r
        return f

    def NC2(asset, value, decimals, label, claim, anchor_spec,
            prefix="", unit="", label_at=0.35):
        def f(s, e):
            anchors = []
            for spec in anchor_spec:
                cue, tok, kind, val = spec[:4]
                after = spec[4] if len(spec) > 4 else -1
                dt = spec[5] if len(spec) > 5 else 0.0
                at = (W_at(cue, tok, s, after) if kind == "at"
                      else W_end(cue, tok, s, after))
                anchors.append({"at": round(at + dt, 3), "value": val})
            r = H.nc(asset, value, decimals, label, anchors, s, e,
                     prefix=prefix, unit=unit, template="NumberCard2")
            r["props"]["value"]["claim"] = claim
            if asset is None:
                r["props"]["label"]["reveal"] = [label_at, label_at + 0.7]
            r["props"]["focal"] = focal_for(asset)
            return r
        return f

    def PC(asset, title, subline, out_trim=0.0):
        def f(s, e):
            r = H.pc(asset, title, subline, s, e, title_at=0.05)
            if out_trim:
                r["props"]["card"]["out"] = round(e - s - out_trim, 3)
            r["props"]["focal"] = focal_for(asset)
            return r
        return f

    def PF(asset, caption):
        def f(s, e):
            dur = round(e - s, 3)
            return {"template": "PhotoFull", "asset": asset,
                    "props": {"focal": focal_for(asset),
                              "caption": {"text": caption,
                                          "reveal": [0.55, 1.2],
                                          "out": dur}}}
        return f

    def QC(text, attribution, reveal_end=0.2):
        def f(s, e):
            dur = e - s
            return {"template": "QuoteCard", "asset": None,
                    "props": {
                        "quote": {"text": text,
                                  "reveal": [0.05, reveal_end],
                                  "out": round(dur, 3)},
                        "attribution": {"text": attribution,
                                        "reveal": [0.15, 0.3],
                                        "out": round(dur, 3)}}}
        return f

    def QCA(asset, text, attribution, delay=0.0):
        """QuoteCard over a real asset (contract: asset optional;
        layout paints PhotoBg + plates, EventLayer on top)."""
        def f(s, e):
            dur = e - s
            return {"template": "QuoteCard", "asset": asset,
                    "props": {
                        "focal": focal_for(asset),
                        "quote": {"text": text,
                                  "reveal": [round(0.05 + delay, 3),
                                             round(0.2 + delay, 3)],
                                  "out": round(dur, 3)},
                        "attribution": {"text": attribution,
                                        "reveal": [round(0.15 + delay, 3),
                                                   round(0.3 + delay, 3)],
                                        "out": round(dur, 3)}}}
        return f

    def bound(cue, anchor_text, s, dur):
        """Mechanism binding for one spoken chart element."""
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
                                    "reveal": [0.55, 1.2],
                                    "out": dur}
            return H.chart(tpl, asset, props, title, source, s, e)
        return f

    def MAP(asset, label, points, path_reveal):
        def f(s, e):
            dur = round(e - s, 3)
            return {"template": "MapShot", "asset": asset,
                    "props": {
                        "label": {"text": label,
                                  "reveal": [0.3, 1.0],
                                  "out": dur},
                        "path": {"points": points},
                        "pathWindow": {"reveal": path_reveal,
                                       "out": dur}}}
        return f

    def timeline(asset, title, source, axis, events,
                 milestones=None, reveal_end=6.0):
        def chart_fn(s, dur):
            c = {"axis": axis, "events": events,
                 "reveal": [0.4, min(reveal_end, dur)],
                 "out": dur}
            if milestones:
                c["milestones"] = milestones
            return c
        return CHART("TimelineChart2", asset, title, source,
                     chart_fn)

    def line_chart(asset, title, cue, first_anchor,
                   second_anchor, reveal_end=5.7):
        def chart_fn(s, dur):
            return {"reveal": [0.4, min(reveal_end, dur)],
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

    def EV(fn, icons=None, camera=False, transition=None,
           compare=None, diagram=None, parallax=None):
        """Scene-as-event layer (owner order 2026-12-13):
        animated SVG icons, keyed camera push, transition_in,
        number comparison, hero diagram — optional props on
        existing templates, timed inside the shot window.
        Icon/diagram beats may be (cue, token) or
        (cue, token, dt) for word anchoring via W_at."""
        def beat(b, s):
            if isinstance(b, tuple):
                dt = b[2] if len(b) > 2 else 0.0
                return round(W_at(b[0], b[1], s) + dt, 3)
            return b

        def f(s, e):
            r = fn(s, e)
            dur = round(e - s, 3)
            if icons:
                r["props"]["icons"] = [
                    {"name": n, "at": beat(at, s), "x": x, "y": y,
                     "size": 104,
                     "out": dur}
                    for n, at, x, y, lab in icons]
            if diagram:
                import copy as _copy
                import re as _re
                dg = _copy.deepcopy(diagram)
                dg["steps"] = [beat(b, s) for b in dg["steps"]]
                # READABLE DIAGRAM REDESIGN (owner ruling 2026-12-14,
                # DANGER AND OPPORTUNITY): no statement bar + title +
                # boxes + sublabels competing. One short headline
                # (the diagram title becomes the statement), nodes
                # reveal one at a time on narration words, sublabels
                # only where the reading budget allows, completed
                # diagram holds >=1.2s. A 3-node chain under 3.4s
                # cannot be read: it becomes first->last, two nodes.
                headline = dg.get("title")
                if dur < 3.4 and dg.get("layout") == "chain" \
                        and len(dg["nodes"]) == 3:
                    dg["nodes"] = [dg["nodes"][0], dg["nodes"][2]]
                    dg["steps"] = [dg["steps"][0],
                                   max(dg["steps"][2], 0.9)]
                    dg["edges"] = [{"from": 0, "to": 1,
                                    "at": dg["steps"][1]}]
                # One element at a time: >=0.45s between reveals,
                # last reveal early enough to complete + hold.
                for i in range(1, len(dg["steps"])):
                    dg["steps"][i] = max(dg["steps"][i],
                                         round(dg["steps"][i-1] + 0.45, 3))
                cap = dur - 1.9
                if dg["steps"] and dg["steps"][-1] > cap:
                    shift = dg["steps"][-1] - cap
                    dg["steps"] = [round(max(0.05, x - shift), 3)
                                   for x in dg["steps"]]
                    for i in range(1, len(dg["steps"])):
                        dg["steps"][i] = max(
                            dg["steps"][i],
                            round(dg["steps"][i-1] + 0.45, 3))
                # Headline paints as the diagram title; layout
                # suppresses the narration statement bar beside a
                # diagram (statement prop stays for fidelity/sync).
                # Reading budget (layout refuses over it): drop
                # gloss sublabels first, keep dated/numbered subs.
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
                if _words() > 6 + 2.6 * dur:
                    for nd in dg["nodes"]:
                        nd.pop("sub", None)
                for ed in dg.get("edges", []):
                    if "at" in ed:
                        ed["at"] = beat(ed["at"], s)
                    if "fray" in ed:
                        ed["fray"] = beat(ed["fray"], s)
                # Connector completion + completion hold (owner-found
                # E21_02/E21_08/E21_10): a partial explicit edge list
                # left nodes unconnected, and late edge beats flashed
                # at the cut. Complete chain/loop connectors at the
                # target node's step; clamp every edge beat so the
                # draw completes with >=1.2s settled hold (layout
                # refuses otherwise).
                if dg.get("layout") in ("chain", "loop"):
                    edges = dg.setdefault("edges", [])
                    n_nodes = len(dg["nodes"])
                    pairs = [(i, i + 1) for i in range(n_nodes - 1)]
                    if dg["layout"] == "loop" and n_nodes > 2:
                        pairs.append((n_nodes - 1, 0))
                    for a, b in pairs:
                        if not any(ed.get("from") == a and ed.get("to") == b
                                   for ed in edges):
                            edges.append({"from": a, "to": b,
                                          "at": dg["steps"][b]})
                    for ed in edges:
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
                r["transition_in"] = transition
            return r
        return f

    def DG(cues, diagram, transition=None):
        """Asset-free diagram event: narration words reveal over an
        animated diagram on matte — no decorative backdrop."""
        return EV(KSW(None, cues), diagram=diagram, transition=transition)

    def CMP(items, delta=None, transition=None, claim=None, title=None):
        """Asset-free number comparison event."""
        def f(s, e):
            dur = round(e - s, 3)
            its = []
            for label, value, text, beat in items:
                at = round(W_at(beat[0], beat[1], s), 3) if isinstance(beat, tuple) else beat
                its.append({"label": label, "value": value, "text": text, "at": at, **({"claim": claim} if claim else {})})
            cmp_ = {"items": its, "out": dur, **({"title": title} if title else {})}
            if delta:
                dat = round(W_at(delta[1][0], delta[1][1], s) + (delta[1][2] if len(delta[1]) > 2 else 0.0), 3) if isinstance(delta[1], tuple) else delta[1]
                cmp_["delta"] = {"text": delta[0], "at": dat}
            r = {"template": "NumberCard2", "asset": None,
                 "props": {"compare": cmp_}}
            if transition:
                r["transition_in"] = transition
            return r
        return f

    def RANGE(text, label, claim, reveal_at, transition=None):
        """Range shown as a range (one value), never two bars."""
        def f(s, e):
            dur = round(e - s, 3)
            at = round(W_at(reveal_at[0], reveal_at[1], s), 3) if isinstance(reveal_at, tuple) else reveal_at
            r = {"template": "NumberCard2", "asset": None,
                 "props": {"value": {"text": text, "valueText": "$3B", "value": 3, "claim": claim,
                                     "reveal": [at, round(at + 0.35, 3)], "out": dur},
                           "label": {"text": label, "reveal": [0.5, 1.2], "out": dur},
                           "focal": PAGE_FOCAL}}
            if transition:
                r["transition_in"] = transition
            return r
        return f

    return {

        "S1": EV(KSW("tanker-1973", ['E21_001', 'E21_002'], zone="lower"), icons=[("barrel",0.6,0.14,0.15,"OIL"),("dollar",3.2,0.86,0.15,"DOLLARS")], parallax={"layers":[{"file":"tanker-1973-parallax-l0.png","depth":0},{"file":"tanker-1973-parallax-l1.png","depth":1}],"move":"push","amount":0.5}),
        "S2": DG(['E21_003', 'E21_004'], {"layout":"chain","title":"NOW LOOK AT THE PAPER","nodes":[{"text":"THE STORY","sub":"WHAT YOU HEARD","icon":"dollar"},{"text":"THE PAPER","sub":"DECEMBER 1974 CABLE","icon":"gavel"},{"text":"DECEMBER 1974","sub":"THE CABLE DATE","icon":"gavel"}],"steps":[('E21_003','story'),('E21_004','paper.'),('E21_004','paper.',0.3)],"edges":[{"from":0,"to":1,"at":('E21_004','paper.')}]}),
        "S3": EV(PC("jeddah-old", 'DECEMBER 1974', 'THE JEDDAH CABLE'), camera=True),
        "S4": DG(['E21_006', 'E21_007'], {"layout":"chain","title":"ONE CABLE, TWO LEGS","nodes":[{"text":"PRICED IN DOLLARS","sub":"SAUDI DECISION","icon":"barrel"},{"text":"TREASURY BUYING","sub":"CONFIDENTIAL","icon":"bank"},{"text":"NO TREATY","sub":"EVER PRODUCED","icon":"gavel"}],"steps":[('E21_006','price'),('E21_007','cable,'),('E21_007','treaty')],"edges":[{"from":0,"to":1,"at":('E21_007','cable,')},{"from":1,"to":2,"at":('E21_007','treaty')}]}),
        "S5": DG(['E21_008', 'E21_009'], {"layout":"chain","title":"WHO PAID?","nodes":[{"text":"WHAT WAS AGREED?","sub":"THE PAPER","icon":"gavel"},{"text":"WHO PAID?","sub":"THE LEDGER","icon":"dollar"},{"text":"WHO GAINED?","sub":"THE OTHER SIDE","icon":"bank"}],"steps":[('E21_008','agreed,'),('E21_008','paid'),('E21_008','paid',0.3)],"edges":[{"from":0,"to":1,"at":('E21_008','paid')}]}),
        "S6": CMP([("BEFORE", 2.90, "$2.90", 0.5), ("JAN 1974", 11.65, "$11.65", ('E21_010','quadrupled'))], delta=("ABOUT 4x THE BARREL", ('E21_010','quadrupled',1.4)), transition={"kind":"wipe","dur_s":0.3,"dir":"left"}, claim="C03", title="THE PRICE OF A BARREL"),
        "S7": DG(['E21_011'], {"layout":"chain","title":"WHERE DID IT GO?","nodes":[{"text":"THAT RIVER","sub":"WHERE NEXT?","icon":"dollar"},{"text":"MADE SAFER","sub":"WHOSE PATH?","icon":"bank"},{"text":"HIGHER PRICES","sub":"WEAKER CURRENCY","icon":"barrel"}],"steps":[('E21_011','river'),('E21_011','safer'),('E21_011','prices')],"edges":[{"from":0,"to":1,"at":('E21_011','safer')},{"from":1,"to":2,"at":('E21_011','prices')}]}),
        "S8": DG(['E21_012'], {"layout":"loop","title":"FOLLOW THE PAYMENT","nodes":[{"text":"AMERICAN DRIVER","sub":"PAYS FOR FUEL","icon":"dollar"},{"text":"SAUDI RESERVES","sub":"RECEIVES DOLLARS","icon":"barrel"},{"text":"U.S. DEBT + BANKS","sub":"DOLLARS RETURN","icon":"bank"}],"steps":[('E21_012','driver'),('E21_012','Saudi'),('E21_012','debt')]}),
        "S9": DG(['E21_013', 'E21_014'], {"layout":"loop","title":"THAT LOOP IS THE PETRODOLLAR","nodes":[{"text":"DRIVERS","sub":"PAY AT THE PUMP","icon":"dollar"},{"text":"EXPORTERS","sub":"GET THE SURPLUS","icon":"barrel"},{"text":"TREASURY + BANKS","sub":"DOLLARS RETURN","icon":"bank"},{"text":"THE BILL","sub":"DID NOT LAND EVENLY","icon":"gavel"}],"steps":[('E21_013','loop,'),('E21_013','petrodollar.'),('E21_014','ledger:'),('E21_014','gainers,')]}),
        "S10": DG(['E21_015'], {"layout":"chain","title":"THE RULES THAT BROKE","nodes":[{"text":"GOLD LINK","sub":"THE OLD RULE","icon":"gavel"},{"text":"1971","sub":"IT BREAKS","icon":"chartDown","claim":"C12"},{"text":"FLOATING DOLLAR","sub":"NO GOLD ANCHOR","icon":"dollar"}],"steps":[('E21_015','rules'),('E21_015','broke.'),('E21_015','broke.',0.3)],"edges":[{"from":0,"to":1,"at":('E21_015','broke.')}]}),
        "S11": EV(QCA(None, '"suspend temporarily the convertibility of the dollar into gold"', 'PRESIDENT NIXON · 15 AUGUST 1971', delay=0.45), icons=[("gavel",('E21_016','directed'),0.14,0.15,"DIRECTED"),("dollar",('E21_016','dollar'),0.86,0.15,"DOLLAR")], transition={"kind":"wipe","dur_s":0.3,"dir":"left"}),
        "S12": EV(KSG(None, "Temporary became permanent. Foreign governments could no longer swap dollars for gold at a fixed price, so the dollar's value rested on what people would accept for it.", [("Temporary became permanent.", 'E21_017', 'Temporary'), ("Foreign governments could no longer swap dollars for gold at a fixed price, so the dollar's value rested on what people would accept for it.", 'E21_018', 'Foreign')]), diagram= {"layout":"chain","title":"TEMPORARY BECAME PERMANENT","nodes":[{"text":"DOLLARS FOR GOLD","sub":"FIXED PRICE","icon":"dollar"},{"text":"NO LONGER","sub":"VALUE = ACCEPTANCE","icon":"chartDown"},{"text":"ACCEPTANCE","sub":"VALUE BY USE","icon":"bank"}],"steps":[('E21_017','Temporary'),('E21_018','longer'),('E21_018','longer',0.3)],"edges":[{"from":0,"to":1,"at":('E21_018','longer')}]}),
        "S13": EV(PF("exxon-linden-1973", "OIL, ALREADY QUOTED IN DOLLARS"), camera=True, transition={"kind":"wipe","dur_s":0.3,"dir":"left"}),
        "S14": NC2(None, 2.2, 1, '19 OCT 1973 · EMERGENCY AID REQUEST TO ISRAEL', "C03", [('E21_020', 'asked', 'at', 0), ('E21_020', 'billion', 'end', 2.2)], prefix='$', unit='B'),
        "S15": EV(line_chart(None, "THE PRICE OF A BARREL",
                          'E21_021', "from two dollars ninety",
                          "eleven dollars sixty-five")),
        "S16": DG(['E21_022', 'E21_023'], {"layout":"chain","title":"MARCH 1974","nodes":[{"text":"EMBARGO LIFTED","sub":"THAT MARCH","icon":"gavel"},{"text":"THE HIGHER PRICE","sub":"STAYED","icon":"barrel"},{"text":"DRIVERS PAY","sub":"AT THE PUMP","icon":"dollar"}],"steps":[('E21_022','lifted'),('E21_023','price'),('E21_023','price',0.3)],"edges":[{"from":0,"to":1,"at":('E21_023','price')}]}),
        "S17": EV(KSW("terminal-import", ['E21_024']), icons=[("barrel",0.1,0.14,0.15,"IMPORTS"),("dollar",0.5,0.86,0.15,"REVENUES")], camera=True),
        "S18": NC2("terminal-tanks-1973", 6, 0, 'MILLION BARRELS A DAY · CRUDE + PRODUCTS', "C05", [('E21_025', 'America', 'at', 0), ('E21_025', 'million', 'end', 6)], unit='M'),
        "S19": EV(NC2(None, 95, 0, 'CIA FORECAST · PRODUCER OIL REVENUES 1974', "C04", [('E21_026', 'estimated', 'at', 0), ('E21_026', 'billion', 'end', 95)], prefix='$', unit='B', label_at=0.5), transition={"kind":"dissolve","dur_s":0.3}),
        "S20": EV(KSW("riyadh-surplus2", ['E21_027', 'E21_028']), icons=[("dollar",('E21_028','surplus'),0.14,0.15,"SURPLUS"),("bank",('E21_028','earning'),0.86,0.15,"EARNING")], camera=True),
        "S21": DG(['E21_029'], {"layout":"chain","title":"DANGER AND OPPORTUNITY","nodes":[{"text":"THE SURPLUS","sub":"LOOKING FOR A HOME","icon":"dollar"},{"text":"WASHINGTON","sub":"SEES THE OPENING","icon":"bank"},{"text":"TREASURY BUYER","sub":"THE OPENING","icon":"bank"}],"steps":[('E21_029','danger'),('E21_029','opportunity.'),('E21_029','opportunity.',0.3)],"edges":[{"from":0,"to":1,"at":('E21_029','opportunity.')}]}),
        "S22": DG(['E21_030'], {"layout":"chain","title":"INTERNAL US TELEGRAM · SPRING 1974","nodes":[{"text":"EXCESS EARNINGS","sub":"THE SURPLUS","icon":"dollar"},{"text":"INVEST IN US","sub":"THE ASK","icon":"bank"},{"text":"INTEREST","sub":"EARNING WHILE HELD","icon":"dollar"}],"steps":[('E21_030','Saudis'),('E21_030','United'),('E21_030','United',0.3)],"edges":[{"from":0,"to":1,"at":('E21_030','United')}]}),
        "S23": PC("handshake-saudi", '15 JULY 1974', 'NIXON WITH KING FAISAL'),
        "S24": timeline(
            "commission-riyadh", "THE JOINT COMMISSION",
            "GAO ID-79-7",
            {"from": "1974-01", "to": "1979-01"},
            [{"from": "1974-06", "to": "1974-07",
              "label": "JUNE 1974 · FOUNDED"},
             ],
            milestones=[{"at": "1974-06", "label": "JUNE 1974 · FOUNDED"},
                        {"at": "1978-09", "label": "16 PROJECTS · SEPT 1978", "claim": "C07"}],
            reveal_end=3.5),
        "S25": DG(['E21_033', 'E21_034'], {"layout":"chain","title":"REAL, DOCUMENTED, AUDITED","nodes":[{"text":"JOINT COMMISSION","sub":"COOPERATION","icon":"bank"},{"text":"NOT A TREATY","sub":"NO PRICING CLAUSE","icon":"gavel"},{"text":"AUDITED","sub":"PROJECTS ON RECORD","icon":"bank"}],"steps":[('E21_033','commission'),('E21_034','not'),('E21_034','not',0.3)],"edges":[{"from":0,"to":1,"at":('E21_034','not')}]}),
        "S26": DG(['E21_035'], {"layout":"chain","title":"NEGOTIATED SEPARATELY","nodes":[{"text":"THE MONEY LEG","sub":"SEPARATE TRACK","icon":"dollar"},{"text":"JEDDAH","sub":"JULY 1974","icon":"bank"},{"text":"CONFIDENTIAL","sub":"KEPT QUIET","icon":"gavel"}],"steps":[0.3,1.2,1.9],"edges":[{"from":0,"to":1,"at":('E21_035','separately.')}]}),
        "S27": EV(KSW("jeddah-motorcade-1974", ['E21_036']), diagram={"layout":"chain","title":"SIMON FLIES TO JEDDAH · JULY 1974","nodes":[{"text":"WILLIAM SIMON","sub":"TREASURY","icon":"bank"},{"text":"JEDDAH","sub":"THE ASK","icon":"gavel"},{"text":"SAUDI FUNDS","sub":"INTO U.S. SECURITIES","icon":"dollar"}],"steps":[('E21_036','Simon,'),('E21_036','Jeddah'),('E21_036','commitment')],"edges":[{"from":0,"to":1,"at":('E21_036','Jeddah')},{"from":1,"to":2,"at":('E21_036','commitment')}]}),
        "S28": RANGE("$2-3B", "TREASURY SECURITIES · SIX MONTHS · 6 SEPT 1974", "C08", ('E21_037','between'), transition={"kind":"wipe","dur_s":0.3,"dir":"left"}),
        "S29": timeline(
            None, "SEPARATE MECHANISMS, 1974",
            "Declassified cables · Dec 1974 account",
            {"from": "1974-01", "to": "1975-03"},
            [{"from": "1974-06", "to": "1974-07",
              "label": "JUNE"},
             {"from": "1974-09", "to": "1974-10",
              "label": "SEPT"},
             {"from": "1974-12", "to": "1975-01",
              "label": "DEC"}],
            milestones=[{"at": "1974-12", "label": "CONFIDENTIAL"}]),
        "S30": DG(['E21_039'], {"layout":"chain","title":"THE DOCUMENTED MACHINE","nodes":[{"text":"OIL IN DOLLARS","sub":"PRICING","icon":"barrel"},{"text":"SURPLUS PARKED","sub":"DOLLAR ASSETS","icon":"bank"},{"text":"KEPT QUIET","sub":"CONFIDENTIAL","icon":"gavel"}],"steps":[('E21_039','priced'),('E21_039','parked'),('E21_039','quiet.')],"edges":[{"from":0,"to":1,"at":('E21_039','parked')},{"from":1,"to":2,"at":('E21_039','quiet.')}]}),
        "S31": EV(PF("london-1973", "THE EURODOLLAR MARKET"), camera=True, diagram={"layout":"chain","title":"DEPOSITS, THEN LOANS","nodes":[{"text":"EXPORTERS","sub":"OIL REVENUE","icon":"barrel"},{"text":"GLOBAL BANKS","sub":"DEPOSITS","icon":"bank"},{"text":"IMPORTERS","sub":"BORROW TO PAY","icon":"factory"}],"steps":[('E21_040','river,'),('E21_041','deposits'),('E21_041','lent')],"edges":[{"from":0,"to":1,"at":('E21_041','deposits')},{"from":2,"to":0,"at":('E21_041','oil')},{"from":1,"to":2,"at":('E21_041','lent')}]}),
        "S32": DG(['E21_042'], {"layout":"chain","title":"RARELY MAKES THE POSTERS","nodes":[{"text":"EURODOLLAR","sub":"THE MARKET","icon":"bank"},{"text":"THE SPREAD","sub":"BANKS' MARGIN","icon":"dollar"},{"text":"BORROWERS","sub":"PAY THE SPREAD","icon":"factory"}],"steps":[('E21_042','part'),('E21_042','posters.'),('E21_042','posters.',0.3)],"edges":[{"from":0,"to":1,"at":('E21_042','posters.')}]}),
        "S33": DG(['E21_043'], {"layout":"chain","title":"SURPLUS BECOMES BORROWING","nodes":[{"text":"EXPORTER SURPLUS","sub":"DEPOSITS","icon":"barrel"},{"text":"BANKS","sub":"EARN A SPREAD","icon":"bank"},{"text":"IMPORTER LOANS","sub":"CAN BORROW","icon":"dollar"}],"steps":[0.3,2.5,4.5],"edges":[{"from":0,"to":1,"at":2.5},{"from":1,"to":2,"at":4.5}]}),
        "S34": DG(['E21_044'], {"layout":"chain","title":"BORROW IT BACK, AT INTEREST","nodes":[{"text":"PAID FOR FUEL","sub":"DOLLARS OUT","icon":"barrel"},{"text":"BORROWED BACK","sub":"AT INTEREST","icon":"bank"},{"text":"INTEREST PAID","sub":"TO THE BANKS","icon":"dollar"}],"steps":[0.3,2.5,3.2],"edges":[{"from":0,"to":1,"at":2.5},{"from":1,"to":2,"at":3.2}]}),
        "S35": EV(KSW("terminal-pipelines-1973", ['E21_045']), icons=[("barrel",0.5,0.14,0.15,"TERMINAL"),("dollar",3.0,0.86,0.15,"DEBT")], camera=True),
        "S36": DG(['E21_046', 'E21_047'], {"layout":"chain","title":"NO CONSPIRACY NEEDED","nodes":[{"text":"A CURRENCY IN USE","sub":"EVERYWHERE","icon":"dollar"},{"text":"BANKS RECYCLE","sub":"WILLING","icon":"bank"},{"text":"NO ALTERNATIVE","sub":"THE BORROWERS","icon":"gavel"}],"steps":[('E21_047','currency'),('E21_047','banks'),('E21_047','alternative.')],"edges":[{"from":0,"to":1,"at":('E21_047','banks')},{"from":1,"to":2,"at":('E21_047','alternative.')}]}),
        "S37": DG(['E21_048'], {"layout":"chain","title":"THE TREASURY CHANNEL","nodes":[{"text":"LARGEST EXPORTER","sub":"TIED DIRECTLY","icon":"barrel"},{"text":"U.S. CREDIT","sub":"QUIETLY, BY DESIGN","icon":"bank"},{"text":"CONFIDENTIAL","sub":"BY DESIGN","icon":"gavel"}],"steps":[('E21_048','Treasury'),('E21_048','credit'),('E21_048','credit',0.3)],"edges":[{"from":0,"to":1,"at":('E21_048','credit')}]}),
        "S38": DG(['E21_049'], {"layout":"chain","title":"THE BANK CHANNEL","nodes":[{"text":"BANKS","sub":"SPREAD THE COST","icon":"bank"},{"text":"EVERYONE ELSE","sub":"BORROWERS PAY","icon":"dollar"},{"text":"INTEREST","sub":"ADDED COST","icon":"dollar"}],"steps":[('E21_049','bank'),('E21_049','everyone'),('E21_049','everyone',0.3)],"edges":[{"from":0,"to":1,"at":('E21_049','everyone')}]}),
        "S39": DG(['E21_050'], {"layout":"chain","title":"THE BILL ARRIVES","nodes":[{"text":"IMPORTED FUEL","sub":"PRICED IN DOLLARS","icon":"barrel"},{"text":"HOUSEHOLDS","sub":"PAY MORE","icon":"dollar"},{"text":"PRICES RISE","sub":"EVERYWHERE","icon":"chartUp"}],"steps":[0.3,2.0,2.7],"edges":[{"from":0,"to":1,"at":2.0},{"from":1,"to":2,"at":2.7}]}),
        "S40": NC2(None, 12.3, 1, 'US CONSUMER PRICES · DEC 1974 · YEAR-ON-YEAR', "C11", [('E21_051', 'By', 'at', 0), ('E21_051', 'three', 'end', 12.3)], unit='%'),
        "S41": DG(['E21_052'], {"layout":"chain","title":"WHO PAID","nodes":[{"text":"DRIVERS","sub":"AT THE PUMP","icon":"dollar"},{"text":"HOUSEHOLDS","sub":"IN THE SHOPS","icon":"factory"},{"text":"IMPORTERS","sub":"LARGER IMPORT BILL","icon":"barrel"}],"steps":[('E21_052','Drivers'),('E21_052','households'),('E21_052','countries')],"edges":[{"from":0,"to":1,"at":('E21_052','households')},{"from":1,"to":2,"at":('E21_052','countries')}]}),
        "S42": DG(['E21_053'], {"layout":"chain","title":"TRANSFERRED BY A PRICE","nodes":[{"text":"EXPORTERS GAIN","sub":"HIGHER PRICE","icon":"barrel"},{"text":"IMPORTERS PAY","sub":"NOT A TREATY","icon":"dollar"},{"text":"NO TREATY","sub":"JUST A PRICE","icon":"gavel"}],"steps":[('E21_053','gain'),('E21_053','cost,'),('E21_053','cost,',0.3)],"edges":[{"from":0,"to":1,"at":('E21_053','cost,')}]}),
        "S43": DG(['E21_054', 'E21_055'], {"layout":"chain","title":"WHO STOOD IN THE PATH","nodes":[{"text":"DEPOSITS IN","sub":"AMERICAN BANKS","icon":"bank"},{"text":"LENT ONWARD","sub":"TO BORROWERS","icon":"dollar"}],"steps":[('E21_055','deposits'),('E21_055','lent')],"edges":[{"from":0,"to":1,"at":('E21_055','lent')}]}),
        "S44": DG(['E21_056'], {"layout":"chain","title":"A LARGE, QUIET BUYER","nodes":[{"text":"SAUDI SURPLUS","sub":"SEEKING SAFETY","icon":"dollar"},{"text":"U.S. TREASURY","sub":"BOUGHT QUIETLY","icon":"bank"},{"text":"INTEREST-BEARING","sub":"SAFETY + RETURN","icon":"dollar"}],"steps":[('E21_056','Treasury'),('E21_056','buyer'),('E21_056','buyer',0.3)],"edges":[{"from":0,"to":1,"at":('E21_056','buyer')}]}),
        "S45": DG(['E21_057'], {"layout":"dials","title":"WHAT SAUDI ARABIA GAINED","nodes":[{"text":"INTEREST","sub":"ON THE SURPLUS","icon":"dollar"},{"text":"SAFETY","sub":"DOLLAR ASSETS","icon":"bank"},{"text":"TECH + ARMS","sub":"DEEPENING TIES","icon":"gavel"}],"steps":[('E21_057','interest,'),('E21_057','safety,'),('E21_057','technology')],"edges":[]}),
        "S46": DG(['E21_058', 'E21_059'], {"layout":"web","title":"NO CLAUSE REQUIRED","nodes":[{"text":"EXPORTERS","sub":"EARN MORE","icon":"barrel"},{"text":"TREASURY","sub":"FUNDS ITSELF","icon":"bank"},{"text":"BANKS","sub":"EARN THE SPREAD","icon":"dollar"},{"text":"IMPORTERS","sub":"NO ALTERNATIVE","icon":"factory"}],"steps":[('E21_059','incentives,'),('E21_059','party'),('E21_059','table'),('E21_059','one.')],"edges":[{"from":0,"to":1},{"from":1,"to":2},{"from":2,"to":3},{"from":3,"to":0}]}),
        "S47": timeline(
            None, "THE CLAIMED EXPIRY",
            "No treaty produced · separate mechanisms",
            {"from": "1973-01", "to": "2026-01"},
            [{"from": "1974-06", "to": "2024-06",
              "label": "CLAIMED TERM"}],
            milestones=[{"at": "2024-06",
                         "label": "JUNE 2024"}]),
        "S48": DG(['E21_062'], {"layout":"chain","title":"NO SUCH TREATY PRODUCED","nodes":[{"text":"CLAIMED 50 YEARS","sub":"JUNE 2024 POSTS","icon":"gavel"},{"text":"THE DOCUMENTS","sub":"NO SUCH TERM","icon":"bank"},{"text":"NO EXPIRY","sub":"NOTHING TO EXPIRE","icon":"gavel"}],"steps":[('E21_062','fifty-year'),('E21_062','produced,'),('E21_062','produced,',0.3)],"edges":[{"from":0,"to":1,"at":('E21_062','produced,')}]}),
        "S49": DG(['E21_063'], {"layout":"chain","title":"SEPARATE MECHANISMS · 1","nodes":[{"text":"JUNE 1974","sub":"JOINT COMMISSION","icon":"bank"},{"text":"COOPERATION","sub":"NOT PRICING","icon":"gavel"}],"steps":[('E21_063','June'),('E21_063','cooperation.')],"edges":[{"from":0,"to":1,"at":('E21_063','cooperation.')}]}),
        "S50": DG(['E21_064'], {"layout":"chain","title":"SEPARATE MECHANISMS · 2","nodes":[{"text":"SEPTEMBER 1974","sub":"THE DECISION","icon":"gavel"},{"text":"TREASURY SECURITIES","sub":"$2-3B IN SIX MONTHS","icon":"bank"}],"steps":[('E21_064','September'),('E21_064','Treasury')],"edges":[{"from":0,"to":1,"at":('E21_064','Treasury')}]}),
        "S51": DG(['E21_065'], {"layout":"chain","title":"SEPARATE MECHANISMS · 3","nodes":[{"text":"DECEMBER 1974","sub":"CONFIDENTIAL","icon":"bank"},{"text":"DOLLARS ONLY","sub":"NOTED BESIDE IT","icon":"barrel"}],"steps":[('E21_065','December'),('E21_065','pricing')],"edges":[{"from":0,"to":1,"at":('E21_065','pricing')}]}),
        "S52": DG(['E21_066'], {"layout":"dials","title":"SEPARATE MECHANISMS, SEPARATE PAPERS","nodes":[{"text":"JUNE","sub":"COMMISSION","icon":"bank"},{"text":"SEPTEMBER","sub":"TREASURIES","icon":"dollar"},{"text":"DECEMBER","sub":"PROTOCOL","icon":"gavel"}],"steps":[('E21_066','Separate'),('E21_066','dates,'),('E21_066','papers.')],"edges":[]}),
        "S53": EV(KSG(None, "Collapse them into one secret pact and the story gets cleaner and falser. Keep them separate and a harder truth appears: the system held because it paid the people inside it.", [("Collapse them into one secret pact and the story gets cleaner and falser.", 'E21_067', 'Collapse'), ("Keep them separate and a harder truth appears:", 'E21_068', 'Keep'), ("the system held because it paid the people inside it.", 'E21_068', 'the')]), diagram={"layout":"chain","title":"KEEP THEM SEPARATE","nodes":[{"text":"ONE SECRET PACT","sub":"CLEANER AND FALSER","icon":"gavel"},{"text":"SEPARATE PAPERS","sub":"PAID INSIDERS","icon":"bank"}],"steps":[('E21_067','Collapse'),('E21_068','Keep')],"edges":[{"from":0,"to":1,"at":('E21_068','Keep')}]}),
        "S54": DG(['E21_069'], {"layout":"chain","title":"THE SECRECY WAS REAL","nodes":[{"text":"GROUPED DATA","sub":"EXPORTERS LUMPED","icon":"bank"},{"text":"SAUDI SHARE","sub":"NEVER SPECIFIED","icon":"gavel"}],"steps":[0.3,1.2],"edges":[{"from":0,"to":1,"at":('E21_069','real.')}]}),
        "S55": timeline(
            None, "GROUPED, NEVER SPECIFIED",
            "Treasury data · FOIA breakout 2016",
            {"from": "1974-01", "to": "2017-01"},
            [{"from": "1974-01", "to": "2016-03",
              "label": "GROUPED"},
            ],
            milestones=[{"at": "1974-01", "label": "RELEASE BEGINS"},
                        {"at": "2016-03", "label": "MARCH 2016"}]),
        "S56": NC2(None, 116.8, 1, 'SAUDI TREASURY HOLDINGS · MARCH 2016', "C10", [('E21_071', 'out:', 'at', 0), ('E21_071', 'billion', 'end', 116.8)], prefix='$', unit='B'),
        "S57": DG(['E21_072'], {"layout":"chain","title":"HIDDEN IN PLAIN SIGHT","nodes":[{"text":"CUSTODY ACCOUNT","sub":"FOR DECADES","icon":"bank"},{"text":"OVER FORTY YEARS","sub":"UNTIL MARCH 2016","icon":"gavel"}],"steps":[('E21_072','custody'),('E21_072','forty')],"edges":[{"from":0,"to":1,"at":('E21_072','forty')}]}),
        "S58": DG(['E21_073', 'E21_074'], {"layout":"chain","title":"SETTLE THE ACCOUNT","nodes":[{"text":"WHO PAID?","sub":"DRIVERS","icon":"dollar"},{"text":"WHO GAINED?","sub":"EXPORTERS","icon":"bank"},{"text":"THE LEDGER","sub":"SETTLED IN FULL","icon":"bank"}],"steps":[('E21_073','Settle'),('E21_074','paid?'),('E21_074','paid?',0.3)],"edges":[{"from":0,"to":1,"at":('E21_074','paid?')}]}),
        "S59": line_chart(None, "WHO PAID · CRUDE OIL $/BARREL",
                          'E21_075', "two dollars ninety",
                          "eleven dollars sixty-five",
                          reveal_end=3.0),
        "S60": NC2(None, 12.3, 1, 'US CONSUMER PRICES · YEAR-ON-YEAR', "C11", [('E21_076', 'The', 'at', 0), ('E21_076', 'three', 'end', 12.3)], unit='%'),
        "S61": DG(['E21_077'], {"layout":"chain","title":"EVERY OIL-IMPORTING COUNTRY","nodes":[{"text":"EARN OR BORROW","sub":"DOLLARS FIRST","icon":"dollar"},{"text":"BUY FUEL","sub":"PRICED IN DOLLARS","icon":"barrel"},{"text":"INSURANCE","sub":"HOLD DOLLARS","icon":"bank"}],"steps":[('E21_077','earn'),('E21_077','buy'),('E21_077','buy',0.3)],"edges":[{"from":0,"to":1,"at":('E21_077','buy')}]}),
        "S62": NC2(None, 14, 0, 'CIA FORECAST · SAUDI RECEIPTS 1974', "C04", [('E21_078', 'gained?', 'at', 0), ('E21_079', 'billion', 'end', 14)], prefix='$', unit='B'),
        "S63": RANGE("$2-3B", "CONFIDENTIAL BUYER · SIX MONTHS", "C08", 0.5, transition={"kind":"dissolve","dur_s":0.3}),
        "S64": NC2(None, 800, 0, 'PROJECT AGREEMENTS · BY SEPT 1978', "C07", [('E21_081', 'under', 'at', 0), ('E21_081', 'million', 'end', 800)], prefix='$', unit='M'),
        "S65": DG(['E21_082', 'E21_083'], {"layout":"chain","title":"THE QUIET COST","nodes":[{"text":"NOT YOUR CURRENCY","sub":"PRICED ELSEWHERE","icon":"barrel"},{"text":"HOLD DOLLARS","sub":"AS INSURANCE","icon":"dollar"},{"text":"DEPENDENCE","sub":"THE QUIET COST","icon":"gavel"}],"steps":[('E21_083','currency'),('E21_083','insurance.'),('E21_083','insurance.',0.3)],"edges":[{"from":0,"to":1,"at":('E21_083','insurance.')}]}),
        "S66": CHART(
            "UnitGrid2", None,
            "RESERVE SHARE · 2015 TO 2025",
            "NY Fed Liberty Street Economics",
            lambda s, dur: {
                "total": 100, "reveal": [0.4, min(5.0, dur)],
                "out": dur,
                "states": [
                    {"highlighted": 64, "countText": "64%",
                     "value": 64, "valueText": "64%",
                     "claim": "C01",
                     **bound('E21_084', "sixty-four percent",
                             s, dur)},
                    {"highlighted": 56, "countText": "56%",
                     "value": 56, "valueText": "56%",
                     "claim": "C01",
                     **bound('E21_084', "fifty-six percent",
                             s, dur)}]}),
        "S67": CHART(
            "UnitGrid2", None,
            "FX TRADES WITH DOLLAR · 2022", "NY Fed",
            lambda s, dur: {
                "total": 100, "reveal": [0.3, min(3.0, dur)],
                "out": dur,
                "states": [
                    {"highlighted": 88, "countText": "88%",
                     "value": 88, "valueText": "88%",
                     "claim": "C02"}]}),
        "S68": DG(['E21_085', 'E21_086', 'E21_087'], {"layout":"dials","title":"TWO DIALS, TWO STORIES","nodes":[{"text":"RESERVE SHARE","sub":"ERODES","icon":"chartDown"},{"text":"TRANSACTION GRIP","sub":"DOES NOT","icon":"dollar"}],"steps":[('E21_085','erodes.'),('E21_086','grip')],"edges":[]}),
        "S69": DG(['E21_088'], {"layout":"dials","title":"BE PRECISE","nodes":[{"text":"PRICING","sub":"ONE THING","icon":"barrel"},{"text":"RESERVES","sub":"ANOTHER","icon":"dollar"},{"text":"TREASURIES","sub":"A THIRD","icon":"bank"}],"steps":[('E21_088','three'),('E21_088','different'),('E21_088','blurred')],"edges":[]}),
        "S70": DG(['E21_089'], {"layout":"chain","title":"PRICED IN DOLLARS","nodes":[{"text":"A BARREL","sub":"THE UNIT","icon":"barrel"},{"text":"DOLLAR PRICE","sub":"THE CONVENTION","icon":"dollar"},{"text":"CONVENTION","sub":"NOT A LAW","icon":"gavel"}],"steps":[('E21_089','currency'),('E21_089','priced'),('E21_089','priced',0.3)],"edges":[{"from":0,"to":1,"at":('E21_089','priced')}]}),
        "S71": DG(['E21_090'], {"layout":"chain","title":"HELD IN RESERVE","nodes":[{"text":"CENTRAL BANK","sub":"HOLDS RESERVES","icon":"bank"},{"text":"DOLLAR SHARE","sub":"INSURANCE","icon":"dollar"},{"text":"INSURANCE","sub":"HELD, NOT SPENT","icon":"bank"}],"steps":[('E21_090','currency'),('E21_090','reserve.'),('E21_090','reserve.',0.3)],"edges":[{"from":0,"to":1,"at":('E21_090','reserve.')}]}),
        "S72": EV(KSW("treasury-asset", ['E21_091']), diagram={"layout":"chain","title":"THE ASSET BOUGHT","nodes":[{"text":"WINDFALL","sub":"SURPLUS DOLLARS","icon":"dollar"},{"text":"TREASURY ASSET","sub":"INTEREST-BEARING","icon":"bank"},{"text":"INTEREST","sub":"PAID TO HOLD","icon":"dollar"}],"steps":[('E21_091','asset'),('E21_091','windfall.'),('E21_091','windfall.',0.3)],"edges":[{"from":0,"to":1,"at":('E21_091','windfall.')}]}),
        "S73": DG(['E21_092'], {"layout":"dials","title":"TOUCH ALL THREE, FUSE NONE","nodes":[{"text":"PRICING","sub":"TOUCHED","icon":"barrel"},{"text":"RESERVES","sub":"TOUCHED","icon":"dollar"},{"text":"TREASURIES","sub":"TOUCHED","icon":"bank"}],"steps":[('E21_092','touch'),('E21_092','three,'),('E21_092','fuse')],"edges":[]}),
        "S74": EV(KSG(None, "Pricing is a convention. Reserves are insurance. Treasury holdings are an investment.", [("Pricing is a convention.", 'E21_093', 'Pricing'), ("Reserves are insurance.", 'E21_094', 'Reserves'), ("Treasury holdings are an investment.", 'E21_095', 'Treasury')]), diagram= {"layout":"dials","title":"THREE DIFFERENT THINGS","nodes":[{"text":"PRICING","sub":"A CONVENTION","icon":"barrel"},{"text":"RESERVES","sub":"INSURANCE","icon":"dollar"},{"text":"TREASURIES","sub":"AN INVESTMENT","icon":"bank"}],"steps":[('E21_093','Pricing'),('E21_094','Reserves'),('E21_095','Treasury')],"edges":[]}),
        "S75": DG(['E21_096'], {"layout":"dials","title":"ONE DIAL MOVES, ONE DOES NOT","nodes":[{"text":"RESERVE SHARE","sub":"FALLING","icon":"chartDown"},{"text":"DAILY TRADING","sub":"UNDIMINISHED","icon":"dollar"}],"steps":[('E21_096','falling'),('E21_096','undiminished')],"edges":[]}),
        "S76": DG(['E21_097'], {"layout":"chain","title":"ONE DIAL IS NOT THE SYSTEM","nodes":[{"text":"A HEADLINE","sub":"ONE DIAL","icon":"gavel"},{"text":"AN ANALYSIS","sub":"ALL THREE DIALS","icon":"bank"}],"steps":[('E21_097','headline,'),('E21_097','analysis.')],"edges":[{"from":0,"to":1,"at":('E21_097','analysis.')}]}),
        "S77": EV(timeline(
            None, "BUILT IN A CRISIS",
            "CIA estimate · FRUS vol. 36",
            {"from": "1973-01", "to": "1975-06"},
            [{"from": "1973-10", "to": "1973-11",
              "label": "OCT 1973"},
             {"from": "1974-01", "to": "1974-02",
              "label": "JAN 1974 · $11.65", "claim": "C03"},
             {"from": "1974-06", "to": "1974-07",
              "label": "JUNE"},
             {"from": "1974-12", "to": "1975-01",
              "label": "DEC"}],
            milestones=[{"at": "1974-06",
                         "label": "1974 · $95B FORECAST",
                         "claim": "C04"}],
            reveal_end=8.0)),
        "S78": DG(['E21_100', 'E21_101'], {"layout":"web","title":"IF THAT WEB FRAYS","nodes":[{"text":"EXPORTERS","sub":"SELL THE OIL","icon":"barrel"},{"text":"TREASURY","sub":"SELL THE BONDS","icon":"gavel"},{"text":"BANKS","sub":"RECYCLE DOLLARS","icon":"bank"},{"text":"IMPORTERS","sub":"BORROW TO PAY","icon":"factory"},{"text":"DRIVERS","sub":"PAY AT THE PUMP","icon":"dollar"}],"steps":[('E21_100','web'),('E21_100','anniversary.'),('E21_101','holding'),('E21_101','stops'),('E21_101','paying')],"edges":[{"from":0,"to":2},{"from":1,"to":2},{"from":2,"to":3},{"from":4,"to":3},{"from":3,"to":0,"at":('E21_101','holding'),"fray":('E21_101','stops')}]}),
        "S79": DG(['E21_102'], {"layout":"chain","title":"WATCH THE INCENTIVES","nodes":[{"text":"INCENTIVES","sub":"WHAT HOLDS IT","icon":"dollar"},{"text":"NOT THE MYTH","sub":"NO EXPIRY DATE","icon":"gavel"},{"text":"WATCH PAYOFFS","sub":"WHO STILL GAINS","icon":"bank"}],"steps":[0.3,1.2,1.9],"edges":[{"from":0,"to":1,"at":('E21_102','myth.')}]}),
        "S80": DG(['E21_103'], {"layout":"chain","title":"GOLD REVALUATION","nodes":[{"text":"AMERICA GOLD","sub":"ON THE BOOKS","icon":"bank"},{"text":"GOLD REVALUATION","sub":"THE QUESTION","icon":"dollar"},{"text":"WHO GETS PAID","sub":"WHO PAYS","icon":"gavel"}],"steps":[0.3,1.2,2.2],"edges":[{"from":0,"to":1,"at":1.2},{"from":1,"to":2,"at":2.2}]}),
        "S81": lambda s, e: {"template": "EndCard", "props": {
            "card": {"kicker": "NEXT", "title": "GOLD REVALUATION",
                     "subline": "Another American fight over the value of money.",
                     "reveal": [0.05, 0.16], "out": round(e - s, 3)}}},
    }


def _c(n):
    return (f"E21_{n:03d}", None, None)


def _t(n, idx):
    return (f"E21_{n:03d}", "tok", idx)


DESIGN = [
    ("S1", [_c(1), _c(2)]), ("S2", [_c(3), _c(4)]), ("S3", [_c(5)]),
    ("S4", [_c(6), _c(7)]), ("S5", [_c(8), _c(9)]), ("S6", [_c(10)]),
    ("S7", [_c(11)]), ("S8", [_c(12)]), ("S9", [_c(13), _c(14)]),
    ("S10", [_c(15)]), ("S11", [_c(16)]), ("S12", [_c(17), _c(18)]),
    ("S13", [_c(19)]), ("S14", [_c(20)]), ("S15", [_c(21)]),
    ("S16", [_c(22), _c(23)]), ("S17", [_c(24)]), ("S18", [_c(25)]),
    ("S19", [_c(26)]), ("S20", [_c(27), _c(28)]), ("S21", [_c(29)]),
    ("S22", [_c(30)]), ("S23", [_c(31)]), ("S24", [_c(32)]),
    ("S25", [_c(33), _c(34)]), ("S26", [_c(35)]), ("S27", [_c(36)]),
    ("S28", [_c(37)]), ("S29", [_c(38)]), ("S30", [_c(39)]),
    ("S31", [_c(40), _c(41)]), ("S32", [_c(42)]), ("S33", [_c(43)]),
    ("S34", [_c(44)]), ("S35", [_c(45)]), ("S36", [_c(46), _c(47)]),
    ("S37", [_c(48)]), ("S38", [_c(49)]), ("S39", [_c(50)]),
    ("S40", [_c(51)]), ("S41", [_c(52)]), ("S42", [_c(53)]),
    ("S43", [_c(54), _c(55)]), ("S44", [_c(56)]), ("S45", [_c(57)]),
    ("S46", [_c(58), _c(59)]), ("S47", [_c(60), _c(61)]),
    ("S48", [_c(62)]), ("S49", [_c(63)]), ("S50", [_c(64)]),
    ("S51", [_c(65)]), ("S52", [_c(66)]), ("S53", [_c(67), _c(68)]),
    ("S54", [_c(69)]), ("S55", [_c(70)]), ("S56", [_c(71)]),
    ("S57", [_c(72)]), ("S58", [_c(73), _c(74)]), ("S59", [_c(75)]),
    ("S60", [_c(76)]), ("S61", [_c(77)]), ("S62", [_c(78), _c(79)]),
    ("S63", [_c(80)]), ("S64", [_c(81)]), ("S65", [_c(82), _c(83)]),
    ("S66", [_t(84, 0)]), ("S67", [_t(84, 23)]), ("S68", [_c(85), _c(86), _c(87)]),
    ("S69", [_c(88)]), ("S70", [_c(89)]), ("S71", [_c(90)]),
    ("S72", [_c(91)]), ("S73", [_c(92)]),
    ("S74", [_c(93), _c(94), _c(95)]), ("S75", [_c(96)]),
    ("S76", [_c(97)]), ("S77", [_c(98), _c(99)]),
    ("S78", [_c(100), _c(101)]), ("S79", [_c(102)]),
    ("S80", [_c(103)]), ("S81", []),
]
