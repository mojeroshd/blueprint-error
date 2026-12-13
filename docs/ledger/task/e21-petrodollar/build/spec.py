# Episode 21 — Petrodollar: shot spec, rebuilt 2026-12-13
# (owner motion-graphics order). 81 shots, windows/cues
# unchanged from the sealed narration; every asset used
# once. Mix: KineticStatement 31, motion/data-viz 19
# (TimelineChart2 7, MapShot 3, LineChart 2, UnitGrid2 2,
# AreaCompare 1, hero diagrams 4: S9 loop, S31 chain,
# S74 dials, S78 web), NumberCard2 10, QuoteCard 13,
# PhotoCard 5, PhotoFull 6,
# EndCard 1. Decorative/literal-metaphor stock removed
# (spiderweb, frayed rope, chess, gauges, Potsdam, ...);
# abstract lines with no honest numeric decomposition are
# QuoteCard typography, never invented quantities (the
# premium sample's $81B decomposition is false and unused:
# a $14B rise is not a component of the $95B total).
# Numbers/dates only from claim-ledger.csv C01-C13;
# ShareDonut2/TimeBreakdown2 were dropped at validation:
# their derived complements (87.7, 36, 44) cannot
# claim-bind to a ledger row, so S60 stays NumberCard2
# and S68 QuoteCard (mapping fallback; motion 15/81).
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
            prefix="", unit=""):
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
                                          "reveal": [0.4, 1.1],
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
                                    "reveal": [0.4, 1.1],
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
           compare=None, diagram=None):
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
                dg = _copy.deepcopy(diagram)
                dg["steps"] = [beat(b, s) for b in dg["steps"]]
                for ed in dg.get("edges", []):
                    if "at" in ed:
                        ed["at"] = beat(ed["at"], s)
                    if "fray" in ed:
                        ed["fray"] = beat(ed["fray"], s)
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
            if transition:
                r["transition_in"] = transition
            return r
        return f

    return {

        "S1": EV(KSW("tanker-1973", ['E21_001', 'E21_002']), icons=[("barrel",0.6,0.14,0.15,"OIL"),("dollar",3.2,0.86,0.15,"DOLLARS")], camera=True),
        "S2": QC('"Now look at the paper."', 'THE PAPER'),
        "S3": EV(PC("jeddah-old", 'DECEMBER 1974', 'THE JEDDAH CABLE'), camera=True),
        "S4": EV(KSW("jeddah-cable2", ['E21_006', 'E21_007']), icons=[("barrel",('E21_006','oil'),0.14,0.15,"OIL"),("dollar",('E21_006','dollars.'),0.86,0.15,"DOLLARS")], camera=True),
        "S5": KSW("ledger-book", ['E21_008', 'E21_009']),
        "S6": EV(KSW("abadan-1970", ['E21_010']), icons=[("barrel",0.5,0.14,0.15,"OIL"),("dollar",2.4,0.86,0.15,"DOLLARS")], camera=True),
        "S7": KSW("gas-queue-1974", ['E21_011']),
        "S8": MAP("map-world", "FOLLOW THE PAYMENT",
                  [[0.195, 0.29], [0.64, 0.36], [0.215, 0.27]],
                  [0.5, 3.5]),
        "S9": EV(PF("securities-paper", "THAT LOOP IS THE PETRODOLLAR"), camera=True, diagram={"layout":"loop","title":"THE PETRODOLLAR LOOP","nodes":[{"text":"OIL","sub":"PRICED IN DOLLARS","icon":"barrel"},{"text":"DOLLARS","sub":"PAID TO EXPORTERS","icon":"dollar"},{"text":"U.S. BONDS","sub":"THE SURPLUS PARKS","icon":"bank"},{"text":"SECURITY","sub":"THE GUARANTEE","icon":"gavel"}],"steps":[('E21_013','loop,'),('E21_013','petrodollar.'),('E21_014','ledger:'),('E21_014','gainers,')]}),
        "S10": QC('"the rules that broke."', 'THE RULES'),
        "S11": EV(QCA("gold-bars2", '"suspend temporarily the convertibility of the dollar into gold"', 'PRESIDENT NIXON · 15 AUGUST 1971', delay=0.45), icons=[("gavel",('E21_016','directed'),0.14,0.15,"DIRECTED"),("dollar",('E21_016','dollar'),0.86,0.15,"DOLLAR")], camera=True, transition={"kind":"wipe","dur_s":0.3,"dir":"left"}),
        "S12": PC("gold-bars", 'TEMPORARY', 'BECAME PERMANENT'),
        "S13": EV(PF("exxon-linden-1973", "OIL, ALREADY QUOTED IN DOLLARS"), camera=True, transition={"kind":"wipe","dur_s":0.3,"dir":"left"}),
        "S14": NC2("congress-capitol", 2.2, 1, 'EMERGENCY AID TO ISRAEL · DOLLARS', "C03", [('E21_020', 'asked', 'at', 0), ('E21_020', 'billion', 'end', 2.2)], prefix='$', unit='B'),
        "S15": EV(line_chart("gas-import-1974", "THE PRICE OF A BARREL",
                          'E21_021', "from two dollars ninety",
                          "eleven dollars sixty-five")),
        "S16": KSW("embargo-line", ['E21_022', 'E21_023']),
        "S17": QC('"watch the machine turn."', 'THE MACHINE', reveal_end=0.12),
        "S18": NC2("terminal-tanks-1973", 6, 0, 'US OIL IMPORTS · BARRELS A DAY', "C05", [('E21_025', 'America', 'at', 0), ('E21_025', 'million', 'end', 6)], unit='M'),
        "S19": EV(NC2("cia-building", 95, 0, 'PRODUCER OIL REVENUES 1974 · DOLLARS', "C04", [('E21_026', 'estimated', 'at', 0), ('E21_026', 'billion', 'end', 95)], prefix='$', unit='B'), icons=[("dollar",6.8,0.86,0.15,"1974")]),
        "S20": EV(KSW("riyadh-surplus2", ['E21_027', 'E21_028']), icons=[("dollar",('E21_028','surplus'),0.14,0.15,"SURPLUS"),("bank",('E21_028','earning'),0.86,0.15,"EARNING")], camera=True),
        "S21": KSW("treasury-building", ['E21_029']),
        "S22": QC('"we would like the Saudis to invest a substantial part of their excess earnings in the United States."', 'INTERNAL US TELEGRAM · SPRING 1974'),
        "S23": PC("handshake-saudi", '15 JULY 1974', 'NIXON WITH KING FAISAL · RIASA PALACE'),
        "S24": timeline(
            "commission-riyadh", "THE JOINT COMMISSION",
            "GAO ID-79-7",
            {"from": "1974-01", "to": "1979-01"},
            [{"from": "1974-06", "to": "1974-07",
              "label": "JUNE 1974 · FOUNDED"},
             {"from": "1974-06", "to": "1978-09",
              "label": "16 PROJECTS · $800M", "claim": "C07"}],
            milestones=[{"at": "1974-06", "label": "JUNE 1974"},
                        {"at": "1978-09", "label": "SEPT 1978"}],
            reveal_end=3.5),
        "S25": QC('"It is not an oil-pricing treaty."', 'THE JOINT COMMISSION'),
        "S26": KSW("separate-papers", ['E21_035']),
        "S27": MAP("map-saudi", "JEDDAH · JULY 1974",
                   [[0.06, 0.38], [0.14, 0.50]], [0.5, 4.0]),
        "S28": EV(NC2("yamani", 3, 0, 'TREASURY SECURITIES · SIX MONTHS', "C08", [('E21_037', 'between', 'at', 2), ('E21_037', 'billion', 'end', 3)], prefix='$', unit='B')),
        "S29": timeline(
            "jeddah-motorcade-1974", "SEPARATE MECHANISMS, 1974",
            "Declassified cables · Dec 1974 account",
            {"from": "1974-01", "to": "1975-03"},
            [{"from": "1974-06", "to": "1974-07",
              "label": "JUNE · COMMISSION"},
             {"from": "1974-09", "to": "1974-10",
              "label": "SEPT · TREASURIES"},
             {"from": "1974-12", "to": "1975-01",
              "label": "DEC · PROTOCOL"}],
            milestones=[{"at": "1974-12", "label": "CONFIDENTIAL"}]),
        "S30": MAP("map-world2", "JEDDAH TO NEW YORK",
                   [[0.585, 0.365], [0.27, 0.29]], [0.5, 4.5]),
        "S31": EV(PF("london-1973", "THE EURODOLLAR MARKET"), camera=True, diagram={"layout":"chain","title":"DEPOSITS, THEN LOANS","nodes":[{"text":"EXPORTERS","sub":"OIL REVENUE","icon":"barrel"},{"text":"LONDON BANKS","sub":"EURODOLLAR DEPOSITS","icon":"bank"},{"text":"IMPORTERS","sub":"BORROW TO PAY","icon":"factory"}],"steps":[('E21_040','river,'),('E21_041','deposits'),('E21_041','lent')],"edges":[{"from":0,"to":1,"at":('E21_041','deposits')},{"from":1,"to":2,"at":('E21_041','lent')},{"from":2,"to":0,"at":('E21_041','oil')}]}),
        "S32": EV(KSW("london-bank-1973", ['E21_042']), icons=[("bank",0.4,0.86,0.15,"LONDON")], camera=True),
        "S33": KSW("bank-lending", ['E21_043']),
        "S34": EV(KSW("london-borrow2", ['E21_044']), icons=[("bank",('E21_044','borrow'),0.14,0.15,"BORROW"),("barrel",('E21_044','paid'),0.86,0.15,"FUEL")], camera=True),
        "S35": EV(KSW("terminal-pipelines-1973", ['E21_045']), icons=[("barrel",0.5,0.14,0.15,"TERMINAL"),("dollar",3.0,0.86,0.15,"DEBT")], camera=True),
        "S36": EV(KSW("london-incentives2", ['E21_046', 'E21_047']), icons=[("dollar",('E21_047','currency'),0.14,0.15,"CURRENCY"),("bank",('E21_047','banks'),0.86,0.15,"BANKS")], camera=True),
        "S37": KSW("treasury-gain", ['E21_048']),
        "S38": KSW("banks-firms", ['E21_049']),
        "S39": EV(KSW("import-gas-1974", ['E21_050']), camera=True),
        "S40": NC2("supermarket-1974", 12.3, 1, 'US CONSUMER PRICES · DECEMBER 1974 · YEAR', "C11", [('E21_051', 'By', 'at', 0), ('E21_051', 'three', 'end', 12.3)], unit='%'),
        "S41": KSW("pump-driver", ['E21_052']),
        "S42": KSW("driver-car", ['E21_053']),
        "S43": QC('"American banks took deposits and lent the money onward."', 'WHO STOOD IN THE PATH'),
        "S44": PF("treasury-buyer", "THE TREASURY'S QUIET BUYER"),
        "S45": EV(PF("riyadh-1974", "RIYADH, 1974"), camera=True),
        "S46": QC('"It required incentives, and every party at the table had one."', 'NO CLAUSE REQUIRED'),
        "S47": timeline(
            "middle-east-oil-map", "THE CLAIMED EXPIRY",
            "No treaty produced · separate mechanisms",
            {"from": "1973-01", "to": "2026-01"},
            [{"from": "1974-06", "to": "2024-06",
              "label": "CLAIMED TERM"},
             {"from": "1985-01", "to": "2010-01",
              "label": "NO TREATY PRODUCED"},
             {"from": "2010-01", "to": "2024-06",
              "label": "POSTS CLAIM EXPIRY"}],
            milestones=[{"at": "2024-06",
                         "label": "JUNE 2024"}]),
        "S48": NC2("nixon-faisal-2", 50, 0, 'CLAIMED TREATY TERM · YEARS · NEVER PRODUCED', "C13", [('E21_062', 'fifty-year', 'at', 0), ('E21_062', 'produced,', 'end', 50)]),
        "S49": QC('"The June 1974 commission was about economic cooperation."', 'SEPARATE MECHANISMS'),
        "S50": EV(KSW("treasury-sep", ['E21_064']), icons=[("bank",0.4,0.86,0.15,"TREASURIES")], camera=True),
        "S51": QC('"The December protocol was about confidential purchases and, noted beside it, pricing Saudi oil only in dollars."', 'SEPARATE MECHANISMS · 3'),
        "S52": timeline(
            "archive-stacks", "SEPARATE MECHANISMS",
            "1974 documents",
            {"from": "1974-01", "to": "1975-03"},
            [{"from": "1974-06", "to": "1974-07",
              "label": "JUNE · COMMISSION"},
             {"from": "1974-09", "to": "1974-10",
              "label": "SEPT · TREASURIES"},
             {"from": "1974-12", "to": "1975-01",
              "label": "DEC · PROTOCOL"}],
            reveal_end=2.0),
        "S53": EV(KSG("separate-system2", "Collapse them into one secret pact and the story gets cleaner and falser. Keep them separate and a harder truth appears: the system held because it paid the people inside it.", [("Collapse them into one secret pact and the story gets cleaner and falser.", 'E21_067', 'Collapse'), ("Keep them separate and a harder truth appears:", 'E21_068', 'Keep'), ("the system held because it paid the people inside it.", 'E21_068', 'the')]), icons=[("bank",('E21_068','system'),0.14,0.84,"SYSTEM"),("dollar",('E21_068','paid'),0.86,0.84,"PAID")], camera=True),
        "S54": PC("custody-vault", 'THE SECRECY', 'WAS REAL'),
        "S55": timeline(
            "foia-paper", "GROUPED, NEVER SPECIFIED",
            "Treasury data · FOIA breakout 2016",
            {"from": "1974-01", "to": "2017-01"},
            [{"from": "1974-01", "to": "2016-03",
              "label": "GROUPED WITH EXPORTERS"},
             {"from": "1974-01", "to": "1975-01",
              "label": "DATA RELEASE BEGINS"}],
            milestones=[{"at": "2016-03", "label": "MARCH 2016"}]),
        "S56": NC2("treasury-vault", 116.8, 1, 'SAUDI TREASURY HOLDINGS · MARCH 2016', "C10", [('E21_071', 'out:', 'at', 0), ('E21_071', 'billion', 'end', 116.8)], prefix='$', unit='B'),
        "S57": timeline(
            "archive-boxes", "HIDDEN IN PLAIN SIGHT",
            "FOIA breakout · March 2016",
            {"from": "1974-01", "to": "2017-01"},
            [{"from": "1974-01", "to": "2016-03",
              "label": "OVER FORTY YEARS"},
             {"from": "1974-01", "to": "1975-01",
              "label": "GROUPED DATA"}],
            milestones=[{"at": "2016-03",
                         "label": "$116.8B REVEALED",
                         "claim": "C10"}],
            reveal_end=3.0),
        "S58": KSW("ledger-settle2", ['E21_073', 'E21_074']),
        "S59": line_chart("gas-pump2", "WHO PAID · THE DRIVER",
                          'E21_075', "two dollars ninety",
                          "eleven dollars sixty-five",
                          reveal_end=3.0),
        "S60": NC2("food-shop2", 12.3, 1, 'HOUSEHOLD PRICES · RISE IN A YEAR', "C11", [('E21_076', 'The', 'at', 0), ('E21_076', 'three', 'end', 12.3)], unit='%'),
        "S61": EV(KSW("terminal-import", ['E21_077']), icons=[("barrel",0.5,0.14,0.15,"FUEL"),("dollar",2.6,0.86,0.15,"DOLLARS")], camera=True),
        "S62": NC2("riyadh-palace-1974", 14, 0, 'SAUDI RECEIPTS RISE 1974 · DOLLARS', "C04", [('E21_078', 'gained?', 'at', 0), ('E21_079', 'billion', 'end', 14)], prefix='$', unit='B'),
        "S63": CHART(
            "AreaCompare", "treasury-building2",
            "WHO GAINED · THE TREASURY",
            "State Dept cable · Sept 1974",
            lambda s, dur: {
                "reveal": [0.4, min(4.5, dur)], "out": dur,
                "before": {"label": "LOW END",
                           "value": 2,
                           "valueText": "$2B", "claim": "C08"},
                "after": {"label": "HIGH END",
                          "value": 3,
                          "valueText": "$3B",
                          "claim": "C08"}},
            caption="SIX MONTHS OF TREASURY BUYING"),
        "S64": NC2("banks-firms2", 800, 0, 'JOINT COMMISSION CONTRACTS · DOLLARS', "C07", [('E21_081', 'under', 'at', 0), ('E21_081', 'million', 'end', 800)], prefix='$', unit='M'),
        "S65": EV(KSW("import-cost2", ['E21_082', 'E21_083']), icons=[("barrel",('E21_083','oil'),0.14,0.15,"OIL"),("dollar",('E21_083','dollars'),0.86,0.15,"DOLLARS")], camera=True),
        "S66": CHART(
            "UnitGrid2", "fed-building",
            "DOLLAR SHARE OF RESERVES",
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
            "UnitGrid2", "auction-room2",
            "FX TRADES WITH THE DOLLAR", "NY Fed · 2022",
            lambda s, dur: {
                "total": 100, "reveal": [0.3, min(3.0, dur)],
                "out": dur,
                "states": [
                    {"highlighted": 88, "countText": "88%",
                     "value": 88, "valueText": "88%",
                     "claim": "C02"}]}),
        "S68": EV(KSW("fed-stake2", ['E21_085', 'E21_086', 'E21_087']), icons=[("chartDown",('E21_085','erodes.'),0.14,0.15,"ERODES"),("dollar",('E21_086','grip'),0.86,0.15,"GRIP")], camera=True),
        "S69": QC('"three different things are usually blurred into one."', 'BE PRECISE'),
        "S70": EV(KSW("pump-299-1974", ['E21_089']), icons=[("barrel",0.4,0.86,0.15,"DOLLARS")], camera=True),
        "S71": PF("reserves-insurance", "HELD IN RESERVE"),
        "S72": EV(KSW("treasury-asset", ['E21_091']), icons=[("dollar",0.4,0.86,0.15,"ASSET")], camera=True),
        "S73": QC('"touch all three, but they do not fuse them."', 'THE 1974 DOCUMENTS'),
        "S74": EV(QC('"Pricing is a convention. Reserves are insurance. Treasury holdings are an investment."', 'THREE DIFFERENT THINGS'), diagram={"layout":"dials","nodes":[{"text":"PRICING","sub":"A CONVENTION","icon":"barrel"},{"text":"RESERVES","sub":"INSURANCE","icon":"dollar"},{"text":"TREASURIES","sub":"AN INVESTMENT","icon":"bank"}],"steps":[('E21_093','Pricing'),('E21_094','Reserves'),('E21_095','Treasury')],"edges":[]}),
        "S75": EV(KSW("fed-nibble2", ['E21_096']), icons=[("chartDown",('E21_096','falling'),0.14,0.15,"FALLING"),("dollar",('E21_096','currency'),0.86,0.15,"TRADING")], camera=True),
        "S76": QC('"selling you a headline, not an analysis."', 'ONE DIAL IS NOT THE SYSTEM'),
        "S77": EV(timeline(
            "gas-station-1973", "BUILT IN A CRISIS",
            "CIA estimate · FRUS vol. 36",
            {"from": "1973-01", "to": "1975-06"},
            [{"from": "1973-10", "to": "1973-11",
              "label": "OCT 1973 · EMBARGO"},
             {"from": "1974-01", "to": "1974-02",
              "label": "JAN 1974 · $11.65", "claim": "C03"},
             {"from": "1974-06", "to": "1974-07",
              "label": "JUNE · COMMISSION"},
             {"from": "1974-12", "to": "1975-01",
              "label": "DEC · PROTOCOL"}],
            milestones=[{"at": "1974-06",
                         "label": "$95B TO EXPORTERS",
                         "claim": "C04"}],
            reveal_end=8.0)),
        "S78": EV(QC('"It will fray when holding dollars stops paying the people who hold them."', 'WATCH THE INCENTIVES'), diagram={"layout":"web","nodes":[{"text":"EXPORTERS","sub":"SELLS THE OIL","icon":"barrel"},{"text":"TREASURY","sub":"SELLS THE BONDS","icon":"gavel"},{"text":"BANKS","sub":"RECYCLES DOLLARS","icon":"bank"},{"text":"IMPORTERS","sub":"BORROWS TO PAY","icon":"factory"},{"text":"DRIVERS","sub":"PAYS AT THE PUMP","icon":"dollar"}],"steps":[('E21_100','web'),('E21_100','anniversary.'),('E21_101','holding'),('E21_101','stops'),('E21_101','paying')],"edges":[{"from":0,"to":2},{"from":1,"to":2},{"from":2,"to":3},{"from":4,"to":3},{"from":3,"to":0,"at":('E21_101','holding'),"fray":('E21_101','stops')}]}),
        "S79": KSW("gold-next", ['E21_102']),
        "S80": PC("gold-next2", 'GOLD REVALUATION', 'NEXT EPISODE'),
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
