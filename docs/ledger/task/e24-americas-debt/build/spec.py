# Episode 24 Who Owns America's Debt spec: cues E24_001..109 exactly once + 6.5s EndCard hold.
# Owner content rules: every on-screen number carries a unit; DocPage crops are the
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
           value_text=None, transition=None):
        def f(s, e):
            dur = round(e - s, 3)
            at = 0.35 if transition else 0.1
            r = H.pc(A[sid], title, subline, s, e, title_at=at)
            r["props"]["card"]["reveal"] = [at, round(min(dur, at + reveal_s), 3)]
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
           count_from=None, label_word=None, focal=None, after_idx=-1, label_after_idx=-1, motion=True, transition=None, voff=0.0, loff=0.0, out_trim=0.0):
        # NumberCard2: final value reveals exactly when
        # spoken. count_from=(cue, word, value, text) counts
        # only between that real earlier value and the final.
        def f(s, e):
            dur = round(e - s, 3)
            at = round(min(max(W_at(cue, word, s, after_idx=after_idx)+voff,0.0),max(dur-0.05,0.0)),3)
            value = {"text": value_text, "claim": claim,
                     "reveal": [at, round(min(dur, at + 0.45), 3)],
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
                                         "txFrom": -1.0 if motion else 0.0,
                                         "txTo": 1.0 if motion else 0.0},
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


    PULL={"scaleFrom":1.13,"scaleTo":1.0,"txFrom":1.0,"txTo":-1.0}
    PANL={"scaleFrom":1.08,"scaleTo":1.08,"txFrom":2.0,"txTo":-2.0}
    PANR={"scaleFrom":1.08,"scaleTo":1.08,"txFrom":-2.0,"txTo":2.0}
    return {
        "S1": NC("S1","$2.9 BILLION","NET INTEREST PER DAY · FY2026","C01","E24_001","billion",label_word=("E24_001","interest")),
        "S2": NC("S2","1.4%","OF TOTAL DEBT HELD BY CHINA","C02","E24_002","percent",label_word=("E24_002","debt"),count_from=("E24_001","billion",2.9,"$2.9 BILLION")),
        "S3": KS("S3","WHO GETS THE CHECK?",[("WHO GETS THE CHECK?","E24_003","who")],camera=PANR),
        "S4": PF("S4","A PUBLISHED LEDGER","E24_005","ledger",camera=PULL),
        "S5": PC("S5","TREASURY · FEDERAL RESERVE","SOCIAL SECURITY ADMINISTRATION","E24_006","Treasury",camera=PANL),
        "S6": KS("S6","THE CHECK STAYS HOME",[("THE CHECK STAYS HOME","E24_009","home")],camera=GENTLE),
        "S7": DP("S7","DEBT TO THE PENNY · 18 DEC 2026","E24_011","December",band_none="own-graphic Debt to the Penny table shown whole; total row highlighted, units in every row",move="push-in"),
        "S8": NC("S8","$33.08 TRILLION","DEBT HELD BY THE PUBLIC · 81% OF TOTAL","C03","E24_013","trillion",label_word=("E24_013","public")),
        "S9": NC("S9","$7.78 TRILLION","INTRAGOVERNMENTAL · 19% OF TOTAL","C03","E24_014","trillion",label_word=("E24_014","intragovernmental"),count_from=("E24_013","trillion",33.08,"$33.08 TRILLION")),
        "S10": KS("S10","TWO KINDS OF CREDITOR",[("TWO KINDS OF CREDITOR","E24_015","creditor")],camera=PANR),
        "S11": DP("S11","TIC TABLE 5 · OCT 2026","E24_018","October",band_none="own-graphic TIC Table 5 shown whole; China and grand-total rows highlighted, billions of dollars in every row",move="pull-out",focus={"x0":0.3,"y0":0.35,"x1":0.7,"y1":0.65}),
        "S12": NC("S12","22.8%","OF TOTAL DEBT IN FOREIGN HANDS · APPROX.","C04","E24_019","percent",label_word=("E24_019","debt")),
        "S13": PC("S13","APPROXIMATE SHARES","TWO DATES, LABELLED","E24_020","approximate",camera=PULL),
        "S14": NC("S14","$1.09 TRILLION","JAPAN · 2.7% OF TOTAL DEBT","C05","E24_022","trillion",label_word=("E24_022","Japan")),
        "S15": NC("S15","$944.9 BILLION","UNITED KINGDOM · SECOND","C05","E24_023","billion",label_word=("E24_023","Kingdom"),count_from=("E24_022","trillion",1094.0,"$1,094.0 BILLION")),
        "S16": NC("S16","$558.7 BILLION","CHINA · THIRD · 1.4% OF TOTAL","C02","E24_024","billion",label_word=("E24_024","China"),count_from=("E24_023","billion",944.9,"$944.9 BILLION")),
        "S17": CHART("BarChart","S17","CHINA HOLDING, $ BILLIONS","TIC Table 5 · Oct 2025 to Oct 2026",lambda s,dur:{"bars":[{"label":"OCT 2025","value":687.7,"valueText":"$687.7 BILLION","claim":"C02"},{"label":"OCT 2026","value":558.7,"valueText":"$558.7 BILLION","claim":"C02"}],"highlight":"OCT 2026","reveal":[0.1,min(3.0,dur)],"out":dur}),
        "S18": DP("S18","TIC TABLE 5 · NOTES","E24_026","warning",band_none="own-graphic TIC custody warning shown whole; custody row highlighted",move="pan-v"),
        "S19": KS("S19","CUSTODY IS NOT OWNERSHIP",[("CUSTODY IS NOT OWNERSHIP","E24_029","custody")],camera=PANL),
        "S20": PC("S20","LONDON · BRUSSELS · CAYMAN","BOOKING CENTERS","E24_030","London",camera=PULL),
        "S21": PC("S21","BELGIUM · CAYMAN · LUXEMBOURG","BOOKED THERE, NOT NECESSARILY OWNED THERE","E24_031","Belgium",camera=PANR),
        "S22": KS("S22","A MAP, NOT A NAME TAG",[("A MAP, NOT A NAME TAG","E24_033","name")],camera=GENTLE),
        "S23": NC("S23","$3.70 TRILLION","FOREIGN OFFICIAL · 39.7% OF FOREIGN","C07","E24_035","trillion",label_word=("E24_035","official")),
        "S24": NC("S24","60%","OF FOREIGN HOLDINGS ARE PRIVATE MONEY","C07","E24_036","percent",label_word=("E24_036","private"),count_from=("E24_035","percent",39.7,"39.7%")),
        "S25": KS("S25","A PORTFOLIO, NOT A STATE",[("A PORTFOLIO, NOT A STATE","E24_038","portfolio")],camera=PANL),
        "S26": PF("S26","THE LARGEST SINGLE HOLDER?","E24_039","largest",camera=PULL),
        "S27": KS("S27","NOT JAPAN. NOT CHINA.",[("NOT JAPAN.","E24_040","Japan"),("NOT CHINA.","E24_041","China")],camera=PANR),
        "S28": PC("S28","THE FEDERAL RESERVE","LARGEST SINGLE HOLDER","E24_042","Federal",camera=GENTLE),
        "S29": DP("S29","FEDERAL RESERVE H.4.1 · 16 DEC 2026","E24_043","December",band_none="H.4.1 page crop shown whole; Treasury securities passage fills the crop, no signature or empty bottom",move="push-in"),
        "S30": NC("S30","$4.61 TRILLION","FEDERAL RESERVE · 11.3% OF TOTAL · FACE VALUE","C08","E24_043","trillion",label_word=("E24_044","percent")),
        "S31": CHART("AreaCompare","S31","FED VS JAPAN + UK + CHINA, $ TRILLIONS","H.4.1 16 Dec 2026 · TIC Oct 2026",lambda s,dur:{"before":{"label":"JAPAN+UK+CHINA","value":2.60,"valueText":"$2.60 TRILLION","claim":"C08"},"after":{"label":"FEDERAL RESERVE","value":4.61,"valueText":"$4.61 TRILLION","claim":"C08"},"reveal":[0.1,min(3.0,dur)],"out":dur}),
        "S32": PC("S32","FACE VALUE ≠ MARKET VALUE","DIFFERENT BASES, BOTH REAL","E24_047","face",camera=PULL),
        "S33": KS("S33","MIXING BASES MAKES FALSE TOTALS",[("MIXING BASES MAKES FALSE TOTALS","E24_050","mixing")],camera=PANL),
        "S34": PF("S34","THE BIGGEST BLOCK: AMERICANS","E24_051","biggest",camera=PANR),
        "S35": NC("S35","$19.1 TRILLION","DOMESTIC NON-FED · APPROX. REMAINDER","C09","E24_052","trillion",label_word=("E24_053","approximate")),
        "S36": DP("S36","FED Z.1 · Q3 2026","E24_055","quarter",band_none="Z.1 F3.2.s page shown whole; holder rows are the passage, billions of dollars",move="pull-out",focus={"x0":0.3,"y0":0.35,"x1":0.7,"y1":0.65}),
        "S37": NC("S37","29.1%","REST OF WORLD · OF $31.62 TRILLION MARKETABLE","C10","E24_056","percent",label_word=("E24_056","world")),
        "S38": NC("S38","12.6%","CENTRAL BANK · MARKET VALUE, Q3 2026","C10","E24_057","percent",label_word=("E24_057","central"),count_from=("E24_056","percent",29.1,"29.1%")),
        "S39": NC("S39","$3.48 TRILLION","MONEY MARKET FUNDS · 11.0% OF MARKETABLE","C10","E24_058","trillion",label_word=("E24_058","money")),
        "S40": NC("S40","$2.74 TRILLION","HOUSEHOLDS · 8.7% OF MARKETABLE","C10","E24_059","trillion",label_word=("E24_059","Households"),count_from=("E24_058","trillion",3.48,"$3.48 TRILLION")),
        "S41": CHART("BarChart","S41","HOLDERS, % OF MARKETABLE $31.62 TRILLION","Fed Z.1 Q3 2026 · market value",lambda s,dur:{"bars":[{"label":"MUTUAL+ETF","value":8.1,"valueText":"8.1%","claim":"C10"},{"label":"BANKS","value":5.8,"valueText":"5.8%","claim":"C10"},{"label":"STATE+LOCAL","value":5.1,"valueText":"5.1%","claim":"C10"}],"highlight":"MUTUAL+ETF","reveal":[0.1,min(3.0,dur)],"out":dur}),
        "S42": PC("S42","PENSIONS · INSURERS","SMALLER SLICES, SAME LEDGER","E24_063","Pensions",camera=PULL),
        "S43": KS("S43","RETIREMENT ACCOUNT. MONEY FUND.",[("RETIREMENT ACCOUNT.","E24_065","retirement"),("MONEY FUND.","E24_065","money")],camera=PANR),
        "S44": PC("S44","WHO GETS PAID?","THE GOVERNMENT OWING ITSELF","E24_066","nineteen",camera={"scaleFrom":1.0,"scaleTo":1.02,"txFrom":-1.0,"txTo":1.0},transition=DISSOLVE),
        "S45": NC("S45","$7.78 TRILLION","INTRAGOVERNMENTAL · 19% OF TOTAL","C03","E24_067","trillion",label_word=("E24_067","intragovernmental")),
        "S46": DP("S46","SOCIAL SECURITY · OCT 2026","E24_069","October",band_none="own-graphic SSA trust-fund table shown whole; total row highlighted, billions of dollars in every row",move="pan-h"),
        "S47": NC("S47","$2.41 TRILLION","SOCIAL SECURITY · SPECIAL ISSUES ONLY","C11","E24_069","trillion",label_word=("E24_068","Social")),
        "S48": PC("S48","MILITARY · CIVIL SERVICE","RETIREMENT FUNDS HOLD MUCH OF THE REST","E24_070","Military",camera=PANL),
        "S49": KS("S49","REAL DEBT. NO FOREIGN CALLER.",[("REAL DEBT.","E24_071","real"),("NO FOREIGN CALLER.","E24_073","foreigner")],camera=GENTLE),
        "S50": PC("S50","BENEFITS, NOT A BOND AUCTION","A PROMISE INSIDE GOVERNMENT","E24_074","benefits",camera=PULL),
        "S51": PF("S51","FOLLOW THE CHECK","E24_075","follow",camera=PANR),
        "S52": NC("S52","$1.36 TRILLION","GROSS INTEREST · FY2026","C12","E24_076","trillion",label_word=("E24_076","gross")),
        "S53": NC("S53","$217.7 BILLION","CREDITED TO GOVERNMENT TRUST FUNDS · FY2026","C12","E24_077","billion",label_word=("E24_077","trust")),
        "S54": DP("S54","MONTHLY TREASURY STATEMENT · FY2026","E24_078","net",band_none="MTS Table 9 crop shown whole; net-interest passage fills the crop, millions of dollars",move="pan-zoom"),
        "S55": NC("S55","$1.05 TRILLION","NET INTEREST · FY2026 · $2.9 BILLION PER DAY","C01","E24_078","trillion",label_word=("E24_078","net"),count_from=("E24_076","trillion",1.36,"$1.36 TRILLION")),
        "S56": CHART("AreaCompare","S56","NET INTEREST VS DEFENSE, $ BILLIONS","MTS FY2026 · Table 9",lambda s,dur:{"before":{"label":"NATIONAL DEFENSE","value":965.2,"valueText":"$965.2 BILLION","claim":"C12"},"after":{"label":"NET INTEREST","value":1051.8,"valueText":"$1,051.8 BILLION","claim":"C12"},"reveal":[0.1,min(3.0,dur)],"out":dur}),
        "S57": NC("S57","19.5%","OF $5.40 TRILLION RECEIPTS · FY2026","C12","E24_082","percent",label_word=("E24_082","receipts")),
        "S58": KS("S58","WHERE DOES THE TRILLION GO?",[("WHERE DOES THE TRILLION GO?","E24_083","Where")],camera=PANL),
        "S59": PC("S59","FOREIGN: ABOUT 28%","OF INTEREST PAID TO THE PUBLIC","E24_085","twenty-eight",camera=PULL),
        "S60": PC("S60","AMERICANS: LARGEST SHARE","RETIREMENT STATEMENTS · MONEY-FUND YIELDS","E24_086","American",camera=PANR),
        "S61": NC("S61","$10.5 BILLION","FED EARNINGS REMITTED TO TREASURY · FY2026","C13","E24_087","billion",label_word=("E24_087","remits")),
        "S62": NC("S62","$217.7 BILLION","TRUST-FUND INTEREST NEVER LEAVES GOVERNMENT","C12","E24_088","billion",label_word=("E24_088","trust")),
        "S63": KS("S63","MOSTLY AMERICANS GET PAID",[("MOSTLY AMERICANS GET PAID","E24_089","mostly")],camera=GENTLE),
        "S64": PF("S64","WHY HOLD IT? THE SAFE ASSET","E24_091","benchmark",camera=PULL),
        "S65": KS("S65","THE RISK IS THE PRICE",[("THE RISK IS THE PRICE","E24_093","price")],camera=PANL),
        "S66": DP("S66","CBO BASELINE · FEB 2026","E24_094","baseline",band_none="own-graphic CBO baseline table shown whole; percent of GDP in every row, labelled projection",move="push-in"),
        "S67": NC("S67","4.6% OF GDP","NET INTEREST, 2036 · PROJECTION","C14","E24_095","percent",label_word=("E24_095","interest"),count_from=("E24_095","percent",3.3,"3.3% OF GDP")),
        "S68": NC("S68","$1.99 TRILLION","FY2026 DEFICIT · ABOVE BASELINE PATH","C12","E24_096","trillion",label_word=("E24_096","deficit")),
        "S69": KS("S69","A WARNING LIGHT, NOT A SCHEDULE",[("A WARNING LIGHT, NOT A SCHEDULE","E24_097","warning")],camera=PANR),
        "S70": KS("S70","THE LEDGER, WHOLE",[("THE LEDGER, WHOLE","E24_098","ledger")],camera=GENTLE),
        "S71": DP("S71","DEBT TO THE PENNY · 18 DEC 2026","E24_099","December",band_none="own-graphic Debt to the Penny table shown whole; total row highlighted, units in every row",move="pull-out",focus={"x0":0.3,"y0":0.35,"x1":0.7,"y1":0.65}),
        "S72": CHART("BarChart","S72","WHO HOLDS IT, % OF $40.86 TRILLION","Debt to Penny · TIC · H.4.1 · approx. shares",lambda s,dur:{"bars":[{"label":"TRUST FUNDS","value":19,"valueText":"19%","claim":"C03"},{"label":"FOREIGN","value":22.8,"valueText":"22.8%","claim":"C04"},{"label":"FEDERAL RESERVE","value":11.3,"valueText":"11.3%","claim":"C08"},{"label":"U.S. SAVERS+FUNDS","value":46.9,"valueText":"46.9%","claim":"C09"}],"highlight":"U.S. SAVERS+FUNDS","reveal":[0.1,min(3.0,dur)],"out":dur}),
        "S73": NC("S73","$1.05 TRILLION","NET INTEREST LAST FISCAL YEAR","C01","E24_104","trillion",label_word=("E24_104","net")),
        "S74": KS("S74","AMERICA MAINLY OWES ITSELF",[("AMERICA MAINLY OWES ITSELF","E24_106","mainly")],camera=PULL),
        "S75": KS("S75","THE ACTUAL SHAPE OF THE BILL",[("THE ACTUAL SHAPE OF THE BILL","E24_108","shape")],camera=PANL),
        "S76": PC("S76","NEXT: BRETTON WOODS","1944 · THE MODERN MONEY ORDER","E24_109","Bretton",camera=GENTLE),
        "S77": lambda s,e: {"template":"EndCard","asset":None,"transition_in":DISSOLVE,"props":{"card":{"kicker":"NEXT","title":"BRETTON WOODS","reveal":[0.35,0.75],"out":round(e-s,3)}}},
    }

def _c(n): return (f"E24_{n:03d}",None,None)
DESIGN=[
 ("S1",[_c(1)]),("S2",[_c(2)]),("S3",[_c(3)]),("S4",[_c(4),_c(5)]),
 ("S5",[_c(6),_c(7)]),("S6",[_c(8),_c(9)]),("S7",[_c(10),_c(11)]),
 ("S8",[_c(12),_c(13)]),("S9",[_c(14)]),("S10",[_c(15),_c(16)]),
 ("S11",[_c(17),_c(18)]),("S12",[_c(19)]),("S13",[_c(20),_c(21)]),
 ("S14",[_c(22)]),("S15",[_c(23)]),("S16",[_c(24)]),("S17",[_c(25)]),
 ("S18",[_c(26),_c(27),_c(28)]),("S19",[_c(29)]),("S20",[_c(30)]),
 ("S21",[_c(31)]),("S22",[_c(32),_c(33)]),("S23",[_c(34),_c(35)]),
 ("S24",[_c(36)]),("S25",[_c(37),_c(38)]),("S26",[_c(39)]),
 ("S27",[_c(40),_c(41)]),("S28",[_c(42)]),("S29",[_c(43)]),
 ("S30",[_c(44)]),("S31",[_c(45),_c(46)]),("S32",[_c(47),_c(48)]),
 ("S33",[_c(49),_c(50)]),("S34",[_c(51)]),("S35",[_c(52),_c(53)]),
 ("S36",[_c(54),_c(55)]),("S37",[_c(56)]),("S38",[_c(57)]),
 ("S39",[_c(58)]),("S40",[_c(59)]),("S41",[_c(60),_c(61),_c(62)]),
 ("S42",[_c(63),_c(64)]),("S43",[_c(65)]),("S44",[_c(66)]),
 ("S45",[_c(67)]),("S46",[_c(68)]),("S47",[_c(69)]),("S48",[_c(70)]),
 ("S49",[_c(71),_c(72),_c(73)]),("S50",[_c(74)]),("S51",[_c(75)]),
 ("S52",[_c(76)]),("S53",[_c(77)]),("S54",[_c(78)]),("S55",[_c(79)]),
 ("S56",[_c(80),_c(81)]),("S57",[_c(82)]),("S58",[_c(83),_c(84)]),
 ("S59",[_c(85)]),("S60",[_c(86)]),("S61",[_c(87)]),("S62",[_c(88)]),
 ("S63",[_c(89)]),("S64",[_c(90),_c(91),_c(92)]),("S65",[_c(93)]),
 ("S66",[_c(94)]),("S67",[_c(95)]),("S68",[_c(96)]),("S69",[_c(97)]),
 ("S70",[_c(98)]),("S71",[_c(99)]),("S72",[_c(100),_c(101),_c(102),_c(103)]),
 ("S73",[_c(104)]),("S74",[_c(105),_c(106),_c(107)]),("S75",[_c(108)]),
 ("S76",[_c(109)]),("S77",[]),
]
