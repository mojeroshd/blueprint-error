# Episode 25 Bretton Woods spec: cues E25_001..117 exactly once + 6.5s EndCard hold.
# Owner content rules: every on-screen number carries a unit
# (value core + unit-first label revealing with the number;
# validator scale table has no T/TRILLION suffix, so the unit
# lives in the label, e.g. $33.08 / TRILLION DOLLARS · ...); DocPage crops are the
# readable passage itself (never signature/empty bottom); DocPage moves cycle
# push-in/pull-out/pan-v/pan-h/pan-zoom with no adjacent repeat; photo cameras
# alternate push-in/pull-out/pan-left/pan-right; NumberCards count only between
# two real spoken values.
# Helpers adapted from E22 spec.py (proven toolchain route).
# Text headline/number/name/question only; numbers reveal on
# spoken value; no count from fabricated zero; QuoteCard
# verbatim fragments only (quotes-plan.json).
import json
from pathlib import Path
_HERE=Path(__file__).resolve().parent
_FOCALS=json.loads((_HERE/"focals.json").read_text()) if (_HERE/"focals.json").exists() else {}
A=json.loads((_HERE/"pool-asset-assignment.json").read_text())
def focal_for(asset):
    return _FOCALS.get(asset,{"x":0.50,"y":0.40})
GENTLE={"scaleFrom":1.0,"scaleTo":1.13,"txFrom":-1.0,"txTo":1.0}
DISSOLVE={"kind":"dissolve","dur_s":0.2}
def build_spec(H):
    W_at = H.W_at

    def reveal(cue, word, s, dur, span=0.45):
        at = round(min(max(W_at(cue, word, s), 0.0), max(dur - 0.05, 0.0)), 3)
        return [at, round(min(dur, at + span), 3)]

    def bound(cue, anchor, s, dur):
        # Full mechanism binding (E21): cue+anchor+onset+reveal.
        at = round(W_at(cue, anchor.split()[0], s), 3)
        return {"cue": cue, "anchor": anchor, "anchor_onset_s": at,
                "sync": {"cue": cue, "word": anchor.split()[0],
                         "onset_s": at},
                "reveal": [at, round(min(dur, at + 0.7), 3)]}

    def PF(sid, caption, cue, word, transition=None,
           camera=None, focal=None):
        def f(s, e):
            dur = round(e - s, 3)
            props = {"focal": focal or focal_for(A[sid]),
                         "camera": camera or GENTLE}
            if caption:
                # Dissolve-in: caption reveals after the
                # 0.3 s transition window (layout
                # TRANSITION-OVERLAP).
                rev = [0.5, 0.9] if transition else [0.1, 0.5]
                props["caption"] = {"text": caption,
                                    "reveal": rev,
                                    "out": dur}
            r = {"template": "PhotoFull", "asset": A[sid], "props": props}
            if transition:
                r["transition_in"] = transition
            return r
        return f

    def PC(sid, title, subline, cue, word, claim=None,
           focal=None, camera=None, reveal_s=0.7, anchor=None,
           value_text=None, transition=None, out_trim=0.0):
        def f(s, e):
            dur = round(e - s, 3)
            at = 0.35 if transition else 0.1
            if claim:
                at = round(min(max(W_at(cue, word, s), 0.1), max(dur - 0.5, 0.1)), 3)
            r = H.pc(A[sid], title, subline, s, e, title_at=at)
            r["props"]["card"]["reveal"] = [at, round(min(dur, at + reveal_s), 3)]
            if out_trim: r["props"]["card"]["out"] = round(dur - out_trim, 3)
            r["props"]["focal"] = focal or focal_for(A[sid])
            r["props"]["camera"] = camera or GENTLE
            if anchor:
                r["props"]["card"]["anchor"] = anchor
            if claim:
                r["props"]["card"]["claim"] = claim
            if value_text:
                r["props"]["card"]["valueText"] = value_text
                if value_text.upper().startswith("UNDER"):
                    r["props"]["card"]["label"] = "UNDER"
            if transition:
                r["transition_in"] = transition
            return r
        return f

    def DP(sid, caption, cue, word, passage=None, band_none=None,
           move=None, crop=None, focus=None, transition=None, out_trim=0.0):
        if move is None:
            move = "push-in"
        # DocPage caption = the document's own name only.
        # passage=[first,last] measured line indices (builder
        # derives the band via measure_text_block --passage;
        # never authored geometry). band_none names why no
        # printed line is banded (certificate/handwriting/
        # own-graphic table shown whole).
        def f(s, e):
            dur = round(e - s, 3)
            r = {"template": "DocPage", "asset": A[sid],
                 "props": {"caption": {
                     "text": caption,
                     "reveal": [0.35, 0.75] if transition else [0.1, 0.5],
                     "out": round(dur-out_trim,3)},
                     "camera_move": move}}
            if transition:
                r["transition_in"] = transition
            if focus:
                r["props"]["focus"] = focus
            elif not passage:
                # centred push-in focus (validator centre rule)
                r["props"]["focus"] = {"x0": 0.15, "y0": 0.25,
                                       "x1": 0.85, "y1": 0.75}
            if crop:
                r["props"]["crop"] = crop
            if passage:
                r["props_extra_passage"] = {"lines": list(passage)}
            elif band_none:
                r["props_extra_band_none"] = band_none
            return r
        return f

    def KS(sid, text, groups, zone="lower", claim=None, transition=None, focal=None, camera=None, offsets=None):
        # groups: [(group_text, cue, spoken_word)] — each
        # headline group lands on its spoken word.
        def f(s, e):
            r = H.ks_groups(text, groups, A.get(sid), s, e, zone=zone)
            r["props"]["statement"]["headline"] = True
            if claim: r["props"]["statement"]["claim"] = claim
            r["props"]["focal"] = focal or focal_for(A.get(sid))
            r["props"]["camera"] = camera or {"scaleFrom": 1.0,
                                    "scaleTo": 1.05,
                                    "txFrom": -0.5, "txTo": 0.5}
            if offsets:
                for g,o in zip(r["props"]["statement"]["groups"],offsets):
                    g["at"] = round(g["at"]+o,3)
            if transition:
                r["transition_in"] = transition
                r["props"]["statement"]["reveal"] = [transition["dur_s"] + 0.25, transition["dur_s"] + 0.5]
                for g in r["props"]["statement"]["groups"]:
                    g["at"] = round(max(g["at"], transition["dur_s"] + 0.25), 3)
            return r
        return f

    def NC(sid, value_text, label, claim, cue, word,
           count_from=None, label_word=None, focal=None, after_idx=-1, label_after_idx=-1, motion=True, transition=None, voff=0.0, loff=0.0, out_trim=0.0, ty=0.0, vspan=0.45, tx=0.0):
        # NumberCard2: final value reveals exactly when
        # spoken. count_from=(cue, word, value, text) counts
        # only between that real earlier value and the final.
        def f(s, e):
            dur = round(e - s, 3)
            at = round(min(max(W_at(cue, word, s, after_idx=after_idx)+voff,0.0),max(dur-0.05,0.0)),3)
            value = {"text": value_text, "claim": claim,
                     "reveal": [at, round(min(dur, at + vspan), 3)],
                     "out": round(dur-out_trim,3), "sync": {"cue": cue, "word": word}}
            if count_from:
                c0, w0, v0, _t0 = count_from
                a0 = reveal(c0, w0, s, dur)[0]
                value["count"] = True
                value["anchors"] = [
                    {"at": a0, "value": v0,
                     "sync": {"cue": c0, "word": w0}},
                    {"at": at, "value": _num(value_text),
                     "sync": {"cue": cue, "word": word}}]
            r = {"template": "NumberCard2", "asset": A.get(sid),
                    "props": {"value": value,
                              "label": {"text": label,
                                        "reveal": (lambda a:[a,round(min(dur,a+0.45),3)])(round(min(max(W_at(label_word[0],label_word[1],s,after_idx=label_after_idx)+loff,0.0),max(dur-0.05,0.0)),3)) if label_word else value["reveal"],
                                        "out": round(dur-out_trim,3)},
                              "focal": focal or focal_for(A.get(sid)),
                              "camera": {"scaleFrom": 1.0,
                                         "scaleTo": 1.13 if motion else 1.0,
                                         "txFrom": (-1.0 + tx) if motion else tx,
                                         "txTo": (1.0 + tx) if motion else tx,
                                         "tyFrom": ty, "tyTo": ty},
                              **({"camera_path": {"keys": [
                                  {"at": 0, "scale": 1.0, "x": 0, "y": 0},
                                  {"at": dur, "scale": 1.13, "x": 1, "y": 0}]}} if motion else {})}}
            if transition:
                r["transition_in"] = transition
                lab = r["props"]["label"]
                if lab["reveal"][0] < 0.35:
                    lab["reveal"] = [0.35, round(min(dur, 0.8), 3)]
            return r
        return f

    def _num(text):
        import re
        m = re.search(r"[\d,]+(?:\.\d+)?", text)
        return float(m.group(0).replace(",", "")) if m else 0

    def CHART(tpl, sid, title, source, chart_fn,
              transition=None):
        def f(s, e):
            dur = round(e - s, 3)
            r = H.chart(tpl, A.get(sid),
                        {"chart": chart_fn(s, dur)},
                        title, source, s, e)
            if transition:
                r["transition_in"] = transition
            return r
        return f

    def timeline(sid, title, source, axis, events, milestones=None):
        def chart_fn(s, dur):
            def _b(ev):
                ev = dict(ev)
                cue, anchor = ev.pop("cue"), ev.pop("anchor")
                at = round(max(0.0, W_at(cue, anchor.split()[0], s)) + ev.pop("reveal_offset", 0), 3)
                ev.update({"cue": cue, "anchor": anchor,
                           "anchor_onset_s": at,
                           "sync": {"cue": cue,
                                    "word": anchor.split()[0],
                                    "onset_s": at},
                           "reveal": [at, round(min(dur, at + 0.7), 3)]})
                return ev
            c = {"axis": axis, "reveal": [0.1, min(3.0, dur)],
                 "out": dur, "events": [_b(e) for e in events]}
            if milestones:
                c["milestones"] = [_b(m) for m in milestones]
            return c
        return CHART("TimelineChart2", sid, title, source, chart_fn)

    def MAP(sid, label, cue, word, points, camera=None,
            path_reveal_s=2.0):
        def f(s, e):
            dur = round(e - s, 3)
            at = 0.1
            props = {"path": {"points": points},
                    "pathWindow": {"reveal": [0.05, min(dur, path_reveal_s)],
                                   "out": dur}}
            if camera:
                props["camera"] = camera
            if label:
                props["label"] = {
                    "text": label,
                    "reveal": [at, round(min(dur, at + 0.4), 3)],
                    "out": dur}
            return {"template": "MapShot", "asset": A[sid],
                    "props": props}
        return f
    def QC(sid, text, attribution, cue, word):
        def f(s,e):
            dur=round(e-s,3)
            return {"template":"QuoteCard","asset":A[sid],"props":{
                "focal":focal_for(A[sid]),"camera":GENTLE,
                "quote":{"text":text,"zone":"lower","reveal":reveal(cue,word,s,dur,0.4),"out":dur},
                "attribution":{"text":attribution,"reveal":reveal(cue,word,s,dur,0.4),"out":dur}}}
        return f
    def UG(sid,title,source,total,highlighted,count_text,claim):
        return CHART("UnitGrid2",sid,title,source,lambda s,dur:{
            "total":total,"highlighted":highlighted,"countText":count_text,
            "claim":claim,"reveal":[0.1,min(3.0,dur)],"out":dur})
    def DONUT(sid,title,source,segments,total,highlight):
        return CHART("ShareDonut2",sid,title,source,lambda s,dur:{
            "segments":segments,"total":total,"highlight":highlight,
            "reveal":[0.1,min(3.0,dur)],"out":dur})


    STILL={"scaleFrom":1.0,"scaleTo":1.02,"txFrom":0.0,"txTo":0.0}
    PULL={"scaleFrom":1.13,"scaleTo":1.0,"txFrom":1.0,"txTo":-1.0}
    PANL={"scaleFrom":1.12,"scaleTo":1.12,"txFrom":6.0,"txTo":-6.0}
    PANR={"scaleFrom":1.12,"scaleTo":1.12,"txFrom":-6.0,"txTo":6.0}
    return {
        "S1": NC("S1","$35","PER OUNCE OF GOLD","C05","E25_001","thirty-five",label_word=("E25_001","gold"),voff=-0.36),
        "S2": KS("S2","EVERY CURRENCY HUNG FROM THE DOLLAR",[("EVERY CURRENCY HUNG FROM THE DOLLAR","E25_002","currency")],camera=PANR),
        "S3": PC("S3","27 YEARS","THE INSTITUTIONS STILL STAND","E25_003","twenty-seven",camera=PULL,claim="C26",value_text="27"),
        "S4": KS("S4","WHO WROTE IT? WHO ENFORCED IT?",[("WHO WROTE IT?","E25_005","who"),("WHO ENFORCED IT?","E25_005","enforce")],camera=PANL),
        "S5": PF("S5","MOUNT WASHINGTON HOTEL · 1944","E25_006","hotel",camera=GENTLE),
        "S6": NC("S6","44","NATIONS · WAR NOT OVER","C01","E25_007","forty-four",label_word=("E25_007","nations"),voff=-0.33),
        "S7": PF("S7","NORMANDY · WEEKS EARLIER","E25_008","Normandy",camera=PULL),
        "S8": KS("S8","PLANNING THE PEACE",[("PLANNING THE PEACE","E25_010","planning")],camera={"scaleFrom":1.12,"scaleTo":1.12,"txFrom":-6.0,"txTo":6.0,"tyFrom":0.0,"tyTo":0.0}),
        "S9": PC("S9","THE OLD GOLD STANDARD","COLLAPSED AFTER WORLD WAR I","E25_011","gold",camera=PANL),
        "S10": KS("S10","DEVALUE. BLOCK TRADE. DEEPEN.",[("DEVALUE.","E25_012","devalued"),("BLOCK TRADE.","E25_012","barriers"),("DEEPEN.","E25_012","Depression")],camera=STILL),
        "S11": KS("S11","ALONE, EVERYBODY LOSES",[("ALONE, EVERYBODY LOSES","E25_013","lesson")],camera=PULL),
        "S12": PC("S12","RULES WRITTEN DOWN","BEFORE THE SHOOTING STOPPED","E25_014","rules",camera=PANR),
        "S13": PC("S13","TWO MEN · TWO DESIGNS","KEYNES VS WHITE","E25_015","Two",camera={"scaleFrom":1.0,"scaleTo":1.0,"txFrom":0.0,"txTo":0.0}),
        "S14": PC("S14","JOHN MAYNARD KEYNES","BRITISH TREASURY ADVISER","E25_016","Keynes",camera=STILL),
        "S15": NC("S15","$26","BILLION DOLLARS · BANCOR","C09","E25_017","twenty-six",label_word=("E25_017","bancor"),voff=-1.05,vspan=0.35,motion=False),
        "S16": KS("S16","SURPLUS COUNTRIES FACE PRESSURE TOO",[("SURPLUS COUNTRIES FACE PRESSURE TOO","E25_018","surplus")],camera=PULL),
        "S17": PC("S17","HARRY DEXTER WHITE","UNITED STATES TREASURY","E25_019","White",camera=PANR),
        "S18": PC("S18","$5 BILLION","PAID-IN FUND · WHITE PLAN","E25_019","five",claim="C10",value_text="$5",camera=PANR),
        "S19": KS("S19","NO WORLD CURRENCY. NO OVERDRAFT.",[("NO WORLD CURRENCY.","E25_020","world"),("NO OVERDRAFT.","E25_021","overdraft")],camera=PANL),
        "S20": CHART("BarChart","S20","TWO PLANS, $ BILLIONS","Keynes Clearing Union vs White Fund · NBER",lambda s,dur:{"bars":[{"label":"KEYNES","value":26,"valueText":"$26","claim":"C09"},{"label":"WHITE","value":5,"valueText":"$5","claim":"C10"}],"highlight":"WHITE","reveal":[0.1,min(3.0,dur)],"out":dur}),
        "S21": KS("S21","THAT GAP IS THE NEGOTIATION",[("THAT GAP IS THE NEGOTIATION","E25_024","gap")],camera=GENTLE),
        "S22": PC("S22","1-22 JULY 1944","MOUNT WASHINGTON HOTEL","E25_025","July",camera=PULL,claim="C01",value_text="1944"),
        "S23": PC("S23","HENRY MORGENTHAU","TREASURY SECRETARY · PRESIDED","E25_026","Morgenthau",camera=STILL),
        "S24": PC("S24","WHITE: THE FUND","INTERNATIONAL MONETARY FUND","E25_027","White",camera={"scaleFrom":1.0,"scaleTo":1.02,"txFrom":0.0,"txTo":0.0,"tyFrom":-8.0,"tyTo":-8.0}),
        "S25": PC("S25","KEYNES: THE BANK","RECONSTRUCTION AND DEVELOPMENT","E25_028","Keynes",camera=STILL),
        "S26": KS("S26","SIGNED AT BRETTON WOODS",[("SIGNED AT BRETTON WOODS","E25_029","signed")],camera=GENTLE),
        "S27": NC("S27","1%","BAND AROUND THE AGREED RATE","C05","E25_031","one",label_word=("E25_031","agreed"),voff=-0.55),
        "S28": NC("S28","$35","PER OUNCE · DOLLAR FIXED TO GOLD","C05","E25_032","thirty-five",label_word=("E25_032","ounce"),voff=-0.37),
        "S29": KS("S29","EVERY CURRENCY. THE DOLLAR. GOLD.",[("EVERY CURRENCY.","E25_033","currency"),("THE DOLLAR.","E25_034","dollar"),("GOLD.","E25_034","gold")],camera=PULL),
        "S30": KS("S30","ONE PROMISE HELD THE STRUCTURE",[("ONE PROMISE HELD THE STRUCTURE","E25_035","promise")],camera=PANR),
        "S31": PC("S31","CAPITAL CONTROLS KEPT","TRADE MOVES · FLIGHT DOES NOT","E25_037","capital",camera=PANL,out_trim=0.3),
        "S32": KS("S32","FUNDAMENTAL DISEQUILIBRIUM",[("FUNDAMENTAL DISEQUILIBRIUM","E25_039","fundamental")],camera=GENTLE),
        "S33": KS("S33","FIXED, BUT ADJUSTABLE",[("FIXED, BUT ADJUSTABLE","E25_040","Fixed")],camera=PULL),
        "S34": PC("S34","STABILITY · ESCAPE VALVE · ANCHOR","EACH PIECE ANSWERED A FAILURE","E25_042","Stability",camera=PANR),
        "S35": PC("S35","$8.8 BILLION","INITIAL QUOTAS · IMF","E25_045","eight",claim="C12",value_text="$8.8",reveal_s=0.15,camera=PANL),
        "S36": CHART("BarChart","S36","INITIAL QUOTAS, $ BILLIONS","IMF Articles Schedule A · 1944",lambda s,dur:{"bars":[{"label":"USA","value":2.75,"valueText":"$2.75","claim":"C12"},{"label":"BRITAIN","value":1.3,"valueText":"$1.3","claim":"C12"}],"highlight":"USA","reveal":[0.1,min(3.0,dur)],"out":dur}),
        "S37": NC("S37","$10","BILLION DOLLARS · BANK","C13","E25_048","ten",label_word=("E25_048","billion"),loff=-0.57,motion=False),
        "S38": KS("S38","VOTING POWER TRACKED THE QUOTAS",[("VOTING POWER TRACKED THE QUOTAS","E25_049","Voting")],camera=PANR),
        "S39": KS("S39","NOT CONSPIRACY. ARITHMETIC.",[("NOT CONSPIRACY.","E25_050","conspiracy"),("ARITHMETIC.","E25_051","arithmetic")],camera=GENTLE),
        "S40": PC("S40","ABOUT TWO THIRDS OF THE GOLD","UNITED STATES · END OF THE WAR","E25_052","thirds",camera={"scaleFrom":1.0,"scaleTo":1.02,"txFrom":0.0,"txTo":0.0,"tyFrom":4.0,"tyTo":4.0}),
        "S41": KS("S41","KEYNES: THE ARGUMENT. WHITE: THE GOLD.",[("KEYNES: THE ARGUMENT.","E25_053","Keynes"),("WHITE: THE GOLD.","E25_054","White")],camera=PANR),
        "S42": PC("S42","ONLY ONE COUNTRY COULD FUND IT","THE DESIGN LOOKED LIKE WHITE'S","E25_055","design",camera=PANL),
        "S43": PC("S43","THE FIRST TEST","THIRTY-SEVEN DAYS · 1947","E25_056","part",camera=GENTLE,transition=DISSOLVE),
        "S44": PC("S44","$3.75 BILLION","LOAN TO BRITAIN · 1945","E25_058","three",claim="C15",value_text="$3.75",camera=PANR),
        "S45": PC("S45","15 JULY 1947","CONVERTIBILITY DEADLINE","E25_059","deadline",camera={"scaleFrom":1.0,"scaleTo":1.0,"txFrom":0.0,"txTo":0.0}),
        "S46": KS("S46","BRITAIN OPENED THE WINDOW",[("BRITAIN OPENED THE WINDOW","E25_060","Britain")],camera=PANR),
        "S47": NC("S47","$1","BILLION LOST · ONE MONTH","C16","E25_062","one",label_word=("E25_062","lost"),voff=0.0,motion=False),
        "S48": PC("S48","37 DAYS","THEN SUSPENDED · AUGUST 1947","E25_063","thirty-seven",claim="C16",value_text="37",camera=PANL),
        "S49": PC("S49","$4.03 PER POUND","THEN $2.80 IN 1949","E25_064","four",claim="C17",value_text="$4.03",camera=PANR),
        "S50": KS("S50","EVERYONE WANTED THE OTHER CURRENCY",[("EVERYONE WANTED THE OTHER CURRENCY","E25_065","lesson")],camera=PANL),
        "S51": KS("S51","RULES, YES. DOLLARS, NO.",[("RULES, YES.","E25_066","designed"),("DOLLARS, NO.","E25_067","created")],camera=GENTLE),
        "S52": PC("S52","THE MISSING PIECE","AMERICAN AID","E25_068","missing",camera=PULL),
        "S53": PC("S53","$4.03 PER POUND","DEFEND WITHIN 1%","E25_070","four",claim="C17",value_text="$4.03",camera=PANL,out_trim=0.6),
        "S54": PC("S54","SELL POUNDS? BUY POUNDS.","WITH DOLLAR RESERVES","E25_072","traders",camera=PANR),
        "S55": KS("S55","DEFENDING A PRICE QUOTED IN DOLLARS",[("DEFENDING A PRICE QUOTED IN DOLLARS","E25_074","defending")],camera=PANL),
        "S56": KS("S56","WHERE WOULD THE DOLLARS COME FROM?",[("WHERE WOULD THE DOLLARS COME FROM?","E25_075","where")],camera=GENTLE),
        "S57": NC("S57","$8.8","BILLION DOLLARS · FUND TOTAL","C12","E25_076","eight",label_word=("E25_076","billion"),voff=-0.48,loff=-0.72),
        "S58": KS("S58","THE DOLLAR SHORTAGE BROKE THE TEST",[("THE DOLLAR SHORTAGE BROKE THE TEST","E25_077","shortage")],camera=PULL),
        "S59": PC("S59","1958: CONVERTIBLE AT LAST","THE SYSTEM FULLY FUNCTIONAL","E25_078","system",camera=PANR),
        "S60": PC("S60","STABLE RATES · EXPANDING TRADE","RECONSTRUCTION","E25_079","worked",camera=PANL),
        "S61": KS("S61","MORE TRADE NEEDED MORE DOLLARS",[("MORE TRADE NEEDED MORE DOLLARS","E25_081","trade")],camera=GENTLE),
        "S62": KS("S62","MORE CLAIMS. SAME GOLD.",[("MORE CLAIMS.","E25_084","successful"),("SAME GOLD.","E25_084","claims")],camera=STILL),
        "S63": PC("S63","DE GAULLE DEMANDED GOLD","FRANCE CASHED ITS DOLLARS","E25_086","France",camera=PANR),
        "S64": NC("S64","$35","PER OUNCE · GOLD POOL","C05","E25_087","thirty-five",label_word=("E25_087","pool"),voff=-0.76),
        "S65": KS("S65","TIME, NOT ARITHMETIC",[("TIME, NOT ARITHMETIC","E25_088","bought")],camera=PANL),
        "S66": PC("S66","15 AUGUST 1971","NIXON CLOSES THE GOLD WINDOW","E25_090","August",camera=GENTLE),
        "S67": KS("S67","THE PROMISE WAS WITHDRAWN",[("THE PROMISE WAS WITHDRAWN","E25_091","promise")],camera=STILL,zone="lower"),
        "S68": PC("S68","SMITHSONIAN · DECEMBER 1971","NEW PRICES, SAME IDEA","E25_092","December",camera=PANR),
        "S69": KS("S69","BY 1973, FLOATING",[("BY 1973, FLOATING","E25_093","major")],camera=PANL),
        "S70": PC("S70","THE SURVIVORS","IMF STILL LENDS · QUOTAS GOVERN","E25_095","look",camera=GENTLE),
        "S71": KS("S71","THE WORLD BANK STILL EXISTS",[("THE WORLD BANK STILL EXISTS","E25_097","World")],camera=PANR),
        "S72": PC("S72","THE DOLLAR STILL AT THE CENTER","CUT LOOSE FROM GOLD · 50+ YEARS","E25_098","dollar",camera={"scaleFrom":1.0,"scaleTo":1.08,"txFrom":0.0,"txTo":0.0,"tyFrom":0.0,"tyTo":0.0}),
        "S73": PC("S73","$13.14 TRILLION","RESERVES · Q4 2025","E25_099","thirteen",claim="C19",value_text="$13.14",camera=PANR),
        "S74": CHART("BarChart","S74","RESERVE SHARES, % - Q4 2025","IMF COFER - Q4 2025",lambda s,dur:{"bars":[{"label":"DOLLAR","value":56.77,"valueText":"56.77%","claim":"C19"},{"label":"EURO","value":20.25,"valueText":"20.25%","claim":"C19"},{"label":"RENMINBI","value":1.95,"valueText":"1.95%","claim":"C19"}],"highlight":"DOLLAR","reveal":[0.1,min(3.0,dur)],"out":dur}),
        "S75": KS("S75","NO RIVAL HAS REPLACED IT",[("NO RIVAL HAS REPLACED IT","E25_103","honest")],camera={"scaleFrom":1.0,"scaleTo":1.08,"txFrom":0.0,"txTo":0.0,"tyFrom":0.0,"tyTo":7.0}),
        "S76": KS("S76","THE PEG DIED. THE FRAMEWORK LIVED.",[("THE PEG DIED.","E25_104","peg"),("THE FRAMEWORK LIVED.","E25_105","architecture")],camera=PANL),
        "S77": PC("S77","MONEY IN, VOICE OUT","THE QUOTA IDEA STILL GOVERNS","E25_107","quota",camera=PANR),
        "S78": PC("S78","CHINA: SECOND ECONOMY","QUOTA FAR BELOW THAT WEIGHT","E25_108","China",camera=GENTLE),
        "S79": KS("S79","ENOUGH SHARE TO BLOCK",[("ENOUGH SHARE TO BLOCK","E25_109","retains")],camera=PULL),
        "S80": KS("S80","DECIDED IN THE HOTEL",[("DECIDED IN THE HOTEL","E25_111","decided")],camera=PANL),
        "S81": KS("S81","NO GOLD STANDARD. NO PLOT.",[("NO GOLD STANDARD.","E25_113","gold"),("NO PLOT.","E25_113","plot")],camera=PANR),
        "S82": NC("S82","$35","PER OUNCE - A WRITTEN PROMISE","C05","E25_114","thirty-five",label_word=("E25_114","ounce"),voff=0.3,motion=False),
        "S83": PC("S83","27 YEARS - 80+ YEARS","INSTITUTIONS REMAIN","E25_115","twenty-seven",camera=GENTLE,claim="C26",value_text="27"),
        "S84": PC("S84","$13 BILLION","MARSHALL PLAN · 1948","E25_117","thirteen",claim="C25",value_text="$13",camera=GENTLE),
        "S85": lambda s,e: {"template":"EndCard","asset":None,"transition_in":DISSOLVE,"props":{"card":{"kicker":"NEXT","title":"MARSHALL PLAN","reveal":[0.35,0.75],"out":round(e-s,3)}}},
    }

def _c(n): return (f"E25_{n:03d}",None,None)
DESIGN=[
 ("S1",[_c(1)]),("S2",[("E25_002","word","hang")]),("S3",[("E25_003","word","promise"),_c(4)]),("S4",[_c(5)]),
 ("S5",[_c(6)]),("S6",[_c(7)]),("S7",[_c(8)]),("S8",[_c(9),_c(10)]),
 ("S9",[_c(11)]),("S10",[_c(12)]),("S11",[_c(13)]),("S12",[("E25_013","word","loses"),_c(14)]),
 ("S13",[_c(15)]),("S14",[_c(16)]),("S15",[_c(17)]),("S16",[("E25_018","word","pressure")]),
 ("S17",[("E25_019","word","White")]),("S18",[("E25_019","word","fund")]),("S19",[_c(20),_c(21),_c(22)]),("S20",[_c(23)]),
 ("S21",[_c(24)]),("S22",[_c(25)]),("S23",[_c(26)]),("S24",[_c(27)]),
 ("S25",[_c(28)]),("S26",[_c(29),_c(30)]),("S27",[_c(31)]),("S28",[_c(32)]),
 ("S29",[_c(33),_c(34)]),("S30",[_c(35),_c(36)]),("S31",[_c(37),_c(38)]),("S32",[_c(39)]),
 ("S33",[_c(40),_c(41)]),("S34",[_c(42),_c(43),_c(44)]),("S35",[_c(45)]),("S36",[("E25_046","word","subscribed"),_c(47)]),
 ("S37",[_c(48)]),("S38",[_c(49)]),("S39",[_c(50),_c(51)]),("S40",[_c(52)]),
 ("S41",[_c(53),_c(54)]),("S42",[_c(55)]),("S43",[_c(56),_c(57)]),("S44",[_c(58)]),
 ("S45",[_c(59)]),("S46",[("E25_060","word","opened"),_c(61)]),("S47",[_c(62)]),("S48",[("E25_063","word","days")]),
 ("S49",[_c(64)]),("S50",[_c(65)]),("S51",[_c(66),_c(67)]),("S52",[_c(68)]),
 ("S53",[_c(69),_c(70),_c(71)]),("S54",[_c(72),_c(73)]),("S55",[_c(74)]),("S56",[_c(75)]),
 ("S57",[_c(76)]),("S58",[_c(77)]),("S59",[_c(78)]),("S60",[_c(79),_c(80)]),
 ("S61",[_c(81),_c(82),_c(83)]),("S62",[_c(84),_c(85)]),("S63",[_c(86)]),("S64",[_c(87),_c(88)]),
 ("S65",[_c(89)]),("S66",[_c(90)]),("S67",[_c(91)]),("S68",[_c(92)]),
 ("S69",[_c(93),_c(94)]),
 ("S70",[_c(95),_c(96)]),("S71",[_c(97)]),("S72",[_c(98)]),("S73",[_c(99)]),
 ("S74",[("E25_100","word","share"),_c(101),_c(102)]),("S75",[_c(103)]),("S76",[_c(104),_c(105),_c(106)]),
 ("S77",[_c(107)]),("S78",[_c(108)]),("S79",[_c(109),_c(110)]),("S80",[_c(111),_c(112)]),
 ("S81",[_c(113)]),("S82",[_c(114)]),("S83",[_c(115),_c(116)]),("S84",[_c(117)]),
 ("S85",[]),
]
