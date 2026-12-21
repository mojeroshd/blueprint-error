# Episode 23 Fort Knox rebuild spec: 79 shots, DESIGN tiles
# cues E23_001..105 exactly once + 6.5s EndCard hold.
# Helpers adapted from E22 spec.py (proven toolchain route).
# Text headline/number/name/question only; numbers reveal on
# spoken value; no count from fabricated zero; QuoteCard
# verbatim fragments only (quotes-plan.json).
import json
from pathlib import Path
import build_shotlist as _bs  # noqa: F401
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

    return {
        "S1": KS("S1","AUDITED. NOBODY COUNTS IN PUBLIC.",[("AUDITED.","E23_001","audited"),("NOBODY COUNTS IN PUBLIC.","E23_002","Nobody")]),
        "S2": DP("S2","OIG-CA-11-007","E23_003","documents",band_none="testimony page shown whole; documents prove each"),
        "S3": PF("S3",None,"E23_004","Bessent",focal={"x":0.5,"y":0.4}),
        "S4": KS("S4","“I HAVEN'T.”",[("“I HAVEN'T.”","E23_005","haven't")]),
        "S5": QC("S5","all gold is present and accounted for","SCOTT BESSENT · JULY 2026","E23_007","all"),
        "S6": PF("S6","WHAT DOES THE AUDIT CHECK?","E23_008","what"),
        "S7": PC("S7","VISIT","SAW GOLD","E23_010","visit"),
        "S8": PF("S8","COUNT = EVERY BAR","E23_011","count",focal={"x":0.5,"y":0.05},camera={"scaleFrom":1.0,"scaleTo":1.05,"txFrom":-1.0,"txTo":1.0}),
        "S9": PC("S9","AUDIT = ?","WHO STANDS AT THE DOOR?","E23_012","audit"),
        "S10": DP("S10","30 NOV 2026","E23_015","Treasury",band_none="own-graphic status-report table shown whole; all location rows incl FRB display and coin lines, rows rounded, total exact",move="pull-out",crop={"x0":0.0,"y0":0.28,"x1":1.0,"y1":1.0},focus={"x0":0.30,"y0":0.38,"x1":0.70,"y1":0.56}),
        "S11": NC("S11","56.3%","OF GOVERNMENT GOLD","C03","E23_016","fifty-six",label_word=("E23_016","gold"),voff=-0.77),
        # S12 sync word "at": forty-two sits inside the shared
        # ASR atom "at $42.22" (alignment hole, no onset), so
        # its reveal could never be acoustically checked
        # (preflight 39/40). "at" carries the atom onset; the
        # number lands as forty-two is spoken.
        "S12": NC("S12","$42.22","FIXED BY LAW","C04","E23_017","at",label_word=("E23_017","law"),transition=DISSOLVE),
        "S13": PC("S13","NOT THE PRICE","THE PROOF","E23_019","not"),
        "S14": PF("S14",None,"E23_021","Trump",focal={"x":0.51,"y":0.45}),
        "S15": QC("S15","We do an audit every year","BESSENT · FEB 2025","E23_022","We"),
        "S16": KS("S16","GOLD OR PAPER?",[("GOLD OR PAPER?","E23_025","gold")]),
        "S17": DP("S17","ANNUAL REPORT FY1953","E23_026","fifty-three",band_none="FY1953 report page shown whole; no single printed line banded"),
        "S18": NC("S18","3","OF 22 COMPARTMENTS","C06","E23_028","three",label_word=("E23_028","compartments")),
        "S19": NC("S19","88,000","BARS","C06","E23_029","eighty-eight",label_word=("E23_029","bars")),
        "S20": DP("S20","ANNUAL REPORT FY1953","E23_030","counted",band_none="report crop shown whole; exact-agreement passage is the crop"),
        "S21": NC("S21","9,000","BARS","C06","E23_031","nine",label_word=("E23_031","bars")),
        "S22": NC("S22","26","BARS ASSAYED AT RANDOM","C06","E23_032","twenty-six",label_word=("E23_032","assayed"),transition=DISSOLVE,loff=-0.10),
        "S23": NC("S23","1","IN EVERY TEN OUNCES","C06","E23_033","one",label_word=("E23_033","ten"),voff=-0.34),
        "S24": PC("S24","1974","CONGRESS AND PRESS INSIDE","E23_034","seventy-four",anchor="top"),
        "S25": QC("S25","“It is there.”","IN 1974","E23_036","It"),
        "S26": PC("S26","3 OF 13","SECRETLY CHOSEN","E23_038","secretly",claim="C08",value_text="3",anchor="top"),
        "S27": NC("S27","91,604","BARS","C08","E23_039","ninety-one",label_word=("E23_039","bars"),loff=-0.74),
        "S28": DP("S28","GAO FOD-75-10","E23_040","weighed",band_none="GAO page crop shown whole; melts and assay passage is the crop"),
        "S29": PC("S29","GAO FOD-75-10","CYCLICAL INVENTORY","E23_041","recommended",anchor="top"),
        "S30": DP("S30","GAO FOD-75-10","E23_044","Nobody",band_none="appendix recapitulation table crop shown whole",move="pull-out",crop={"x0":0.08,"y0":0.20,"x1":0.96,"y1":0.46},focus={"x0":0.3,"y0":0.35,"x1":0.7,"y1":0.65}),
        "S31": PC("S31","TWICE","A FRACTION, COUNTED EXACT","E23_045","Twice"),
        "S32": KS("S32","SEALED DOORS. UNOPENED COMPARTMENTS?",[("SEALED DOORS.","E23_046","sealed"),("UNOPENED COMPARTMENTS?","E23_047","compartments")],transition=DISSOLVE,offsets=[0.24,0]),
        "S33": PC("S33","SEALED, NOT COUNTED","THE CONTINUING AUDIT","E23_047","yet",focal={"x":0.516,"y":0.02},camera={"scaleFrom":1.0,"scaleTo":1.02,"txFrom":-1.0,"txTo":1.0},transition=DISSOLVE),
        "S34": KS("S34","COMMITTEE CONTINUING AUDIT",[("COMMITTEE","E23_049","Committee"),("CONTINUING AUDIT","E23_049","Continuing")]),
        "S35": DP("S35","OIG-87-42","E23_050","auditors",band_none="OIG background page shown whole; auditor institutions named in narration",transition=DISSOLVE),
        "S36": PC("S36","OFFICIAL JOINT SEAL","SEALED COMPARTMENT","E23_051","Official",anchor="top"),
        "S37": NC("S37","97%","OF MINT-HELD GOLD","C11","E23_052","ninety-seven",label_word=("E23_052","Mint"),loff=-0.41),
        "S38": NC("S38","92%","OF ALL GOVERNMENT GOLD","C12","E23_053","ninety-two",label_word=("E23_055","government-owned"),voff=-0.34,out_trim=0.15),
        "S39": PC("S39","FEDERAL RESERVE BANK OF NEW YORK","NOT IN THE AUDITED 92%","E23_055","Federal"),
        "S40": DP("S40","30 SEP 1986","E23_057","denominator",band_none="own-graphic 1986 audited split shown whole; 97 percent Mint-held, 92 percent all government, FRB New York not in audited share",move="pull-out",crop={"x0":0.0,"y0":0.0,"x1":1.0,"y1":1.0},focus={"x0":0.3,"y0":0.35,"x1":0.7,"y1":0.65}),
        "S41": KS("S41","INVENTORYING CONTINUED",[("INVENTORYING CONTINUED","E23_058","inventorying")],transition=DISSOLVE),
        "S42": PC("S42","OFFICIAL JOINT SEAL","TAPE AND WAX","E23_059","seal"),
        "S43": DP("S43","OFFICIAL JOINT SEAL","E23_061","records",band_none="seal document crop shown whole; recorded bars weight ounces",out_trim=0.12),
        "S44": KS("S44","THREE OFFICES",[("THREE OFFICES","E23_062","three")]),
        "S45": KS("S45","THREE OFFICES. NO SINGLE CHAIN HOLDER",[("THREE OFFICES.","E23_063","three"),("NO SINGLE CHAIN HOLDER","E23_064","single")],focal={"x":0.5,"y":0.68}),
        "S46": DP("S46","OIG-CA-11-007","E23_065","Tampering",band_none="seal footnote crop shown whole"),
        "S47": KS("S47","PROVE NOBODY INSIDE",[("PROVE NOBODY INSIDE","E23_067","prove")]),
        "S48": DP("S48","OIG-CA-11-007","E23_068","Inspector",band_none="testimony page shown whole; Inspector General since 1993 passage",transition=DISSOLVE),
        "S49": PC("S49","OIG-CA-11-007","PHYSICAL OBSERVATION","E23_069","opening",anchor="top"),
        "S50": KS("S50","DRILLED SAMPLES. INDEPENDENT LAB.",[("DRILLED SAMPLES.","E23_070","drilled"),("INDEPENDENT LAB.","E23_070","independent")]),
        "S51": NC("S51","$75,000,000","OF GOLD","C14","E23_071","seventy-five",label_word=("E23_071","gold")),
        "S52": PC("S52","UNDER $4,000","PROJECTED DIFFERENCE","E23_071","projected",claim="C14",value_text="UNDER $4,000",anchor="top",transition=DISSOLVE),
        "S53": MAP("S53","42 COMPARTMENTS · 3 SITES","E23_072","forty-two",[[0.345,0.3913],[0.656,0.459],[0.852,0.3313]],camera={"scaleFrom":1.0,"scaleTo":1.08,"txFrom":0.0,"txTo":0.0},path_reveal_s=4.5),
        "S54": PC("S54","OIG-CA-11-007","NO MOVEMENT SINCE 2008","E23_073","eleven",anchor="top",transition=DISSOLVE),
        "S55": PC("S55","OIG-CA-11-007","SEAL INSPECTION","E23_075","inspecting",anchor="top"),
        "S56": KS("S56","NO EXCEPTIONS",[("NO EXCEPTIONS","E23_076","exceptions")]),
        "S57": KS("S57","DOUBLE-BARRIER SEAL. TWO CUTS.",[("DOUBLE-BARRIER SEAL.","E23_077","double-barrier"),("TWO CUTS.","E23_077","two")],offsets=[0,0.12]),
        "S58": PC("S58","WITNESSED AT FORT KNOX","SEPTEMBER 2010","E23_078","witnessed",anchor="top",camera={"scaleFrom":1.0,"scaleTo":1.05,"txFrom":-0.5,"txTo":0.5}),
        "S59": DP("S59","OIG-CA-11-007","E23_080","outside",band_none="testimony crop shown whole; outside firm passage"),
        "S60": KS("S60","STATEMENTS, NOT BARS",[("STATEMENTS, NOT BARS","E23_082","statements")]),
        "S61": DP("S61","OIG-27-017","E23_083","latest",band_none="latest report cover shown whole"),
        "S62": PC("S62","245,262,897.04","OUNCES","E23_084","two",claim="C18",value_text="245,262,897.04",anchor="top"),
        "S63": PC("S63","ALL THREE SITES","NOT FORT KNOX ALONE","E23_085","three",transition=DISSOLVE),
        "S64": DP("S64","OIG-27-017","E23_086","report",band_none="auditor opinion page shown whole"),
        "S65": KS("S65","SEAL CARRIES PROOF",[("SEAL CARRIES PROOF","E23_090","seal")]),
        "S66": PC("S66","TRANSPARENCY ACT","HOUSE THEN SENATE","E23_092","Transparency",transition=DISSOLVE),
        "S67": DP("S67","H.R. 3795","E23_092","would",band_none="bill page shown whole; nine months every five years text"),
        "S68": PC("S68","S. 3218","ENCUMBRANCES","E23_092","including",anchor="top"),
        "S69": KS("S69","NEITHER IS LAW",[("NEITHER IS LAW","E23_093","neither")],transition=DISSOLVE),
        "S70": DP("S70","OIG-CA-11-007","E23_094","eleven",band_none="testimony first page shown whole; redundant passage"),
        "S71": KS("S71","SEAL = ANSWER",[("SEAL = ANSWER","E23_096","seal")]),
        "S72": DP("S72","30 NOV 2026","E23_097","documents",band_none="own-graphic locations table shown whole, identical rows to S10; bottom row unclipped",move="pull-out",crop={"x0":0.0,"y0":0.28,"x1":1.0,"y1":1.0},focus={"x0":0.30,"y0":0.38,"x1":0.70,"y1":0.56},transition=DISSOLVE),
        "S73": KS("S73","NO EVIDENCE",[("NO EVIDENCE","E23_098","evidence")]),
        "S74": KS("S74","EVERY SAMPLE MATCHED THE RECORDS",[("EVERY SAMPLE MATCHED THE RECORDS","E23_099","sample")],transition=DISSOLVE),
        "S75": PF("S75","NO PUBLIC COUNT","E23_100","independent"),
        "S76": PC("S76","COUNTS · SEALS · AUDITS","THE CHAIN","E23_101","chain"),
        "S77": KS("S77","AUDITED. NOBODY COUNTS IN PUBLIC.",[("AUDITED.","E23_102","audited"),("NOBODY COUNTS IN PUBLIC.","E23_103","Nobody")],transition=DISSOLVE,offsets=[0,0.32]),
        "S78": PC("S78","WHO OWNS AMERICA'S DEBT?","NEXT","E23_105","who"),
        "S79": lambda s,e: {"template":"EndCard","asset":None,"transition_in":DISSOLVE,"props":{"card":{"kicker":"NEXT","title":"AMERICA'S DEBT","reveal":[0.35,0.75],"out":round(e-s,3)}}},
    }

def _c(n): return (f"E23_{n:03d}",None,None)
def _t(n,idx): return (f"E23_{n:03d}","tok",idx)
DESIGN=[
 ("S1",[_c(1),_c(2)]),("S2",[_c(3)]),("S3",[_c(4)]),("S4",[_c(5),_c(6)]),
 ("S5",[_c(7)]),("S6",[_c(8)]),("S7",[_c(9),_c(10)]),("S8",[_c(11)]),
 ("S9",[_c(12),_c(13)]),("S10",[_c(14),_c(15)]),("S11",[_c(16)]),
 ("S12",[_c(17)]),("S13",[_c(18),_c(19),_c(20)]),("S14",[_c(21)]),
 ("S15",[_c(22),_c(23)]),("S16",[_c(24),_c(25)]),("S17",[_c(26),_c(27)]),
 ("S18",[_c(28)]),("S19",[_c(29)]),("S20",[_c(30)]),("S21",[_c(31)]),
 ("S22",[_c(32)]),("S23",[_c(33)]),("S24",[_c(34),_c(35)]),("S25",[_c(36)]),
 ("S26",[_c(37),_c(38)]),("S27",[_c(39)]),("S28",[_c(40)]),
 ("S29",[_c(41),_c(42)]),("S30",[_c(43),_c(44)]),("S31",[_c(45)]),
 ("S32",[_c(46),_t(47,0)]),("S33",[_t(47,12),_t(48,0)]),("S34",[_t(48,5),_c(49)]),
 ("S35",[_c(50)]),("S36",[_c(51)]),("S37",[_c(52)]),("S38",[_c(53),_c(54),_t(55,0)]),("S39",[_t(55,14),_c(56)]),("S40",[_c(57)]),("S41",[_c(58)]),
 ("S42",[_c(59),_c(60)]),("S43",[_c(61)]),("S44",[_c(62)]),
 ("S45",[_c(63),_c(64)]),("S46",[_c(65)]),("S47",[_c(66),_c(67)]),
 ("S48",[_c(68)]),("S49",[_c(69)]),("S50",[_c(70)]),
 ("S51",[_t(71,0)]),("S52",[_t(71,18)]),("S53",[_c(72)]),("S54",[_c(73)]),
 ("S55",[_c(74),_c(75)]),("S56",[_c(76)]),("S57",[_c(77)]),
 ("S58",[_c(78),_c(79)]),("S59",[_c(80)]),("S60",[_c(81),_c(82)]),
 ("S61",[_c(83)]),("S62",[_c(84)]),("S63",[_c(85)]),("S64",[_c(86),_c(87)]),
 ("S65",[_c(88),_c(89),_c(90)]),("S66",[_c(91),_t(92,0)]),
 ("S67",[_t(92,20)]),("S68",[_t(92,48)]),("S69",[_c(93)]),("S70",[_c(94)]),
 ("S71",[_c(95),_c(96)]),("S72",[_c(97)]),("S73",[_c(98)]),("S74",[_c(99)]),
 ("S75",[_c(100)]),("S76",[_c(101)]),("S77",[_c(102),_c(103),_c(104)]),
 ("S78",[_c(105)]),("S79",[]),
]
